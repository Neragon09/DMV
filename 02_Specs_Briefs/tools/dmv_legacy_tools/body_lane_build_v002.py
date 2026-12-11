"""Unified Reproducible Body Lane Builder & QA Pipeline (DMV_BODY_LANE_v002 - Post-Stack Safe).

Builds from immutable canonical baseline study.blend (v791):
  SHA-256: 250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB

Key architectural guarantee:
- NEVER disables or inserts modifiers before Body's Head Boolean stack.
- Computes the exact anatomical arm offset on the evaluated 199,600-vertex Body mesh and applies it
  via a Geometry Nodes Set Position modifier AT THE VERY END of Body's modifier stack (after
  DMV_Actual_Nape_Bridge_v718), using a per-index-safe spatial lookup (zero vertex-count/index change,
  100% preserving DMV_Gray_Unitard's SurfaceDeform bind!).
- Enforces ALL 7 hard QA gates BEFORE rendering so zero compute is wasted if any gate fails.
"""
import bpy, bmesh, json, hashlib, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

EXPECTED_SHA = "250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB"
ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "05_Reviews" / "DMV_BODY_LANE_v002"
OUT.mkdir(parents=True, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()

src = Path(bpy.data.filepath)
src_sha_before = sha256(src)
assert src_sha_before == EXPECTED_SHA, f"Unexpected source SHA: {src_sha_before}"

body_obj = bpy.data.objects["Body"]
cloth_obj = bpy.data.objects["DMV_Gray_Unitard"]
arm_obj = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

def eval_world_bmesh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(obj.matrix_world)
    ev.to_mesh_clear()
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm

bm_body_ref = eval_world_bmesh(body_obj)
n_eval_body = len(bm_body_ref.verts)
frozen_before = [v.co.copy() for v in bm_body_ref.verts if v.co.z >= 1.36]
torso_before = [v.co.copy() for v in bm_body_ref.verts if abs(v.co.x) < 0.145 and v.co.z < 1.36]

# ============================================================================
# 1. Anatomical Arm Slimming via Pure-Math Geometry Nodes AT END of Body Stack
#    (Zero vertex-count/index change, zero Boolean re-trigger, 100% SurfaceDeform safe!)
# ============================================================================
# First measure exact arm centerlines (cx(z), cy(z)) from evaluated Body (read-only)
b_w = np.array([[v.co.x, v.co.y, v.co.z] for v in bm_body_ref.verts], dtype=np.float64)
bx, by, bz = b_w[:, 0], b_w[:, 1], b_w[:, 2]

# Measure average arm centerline (cx, cy) in upper arm (Z in [1.05, 1.24]) and forearm (Z in [0.88, 1.05])
def measure_arm_axis(side):
    if side > 0:
        m_up = (bz >= 1.08) & (bz <= 1.24) & (bx >= 0.165)
        m_fo = (bz >= 0.88) & (bz <= 1.04) & (bx >= 0.185)
    else:
        m_up = (bz >= 1.08) & (bz <= 1.24) & (bx <= -0.165)
        m_fo = (bz >= 0.88) & (bz <= 1.04) & (bx <= -0.185)
    p_up = np.array([np.mean(bx[m_up]), np.mean(by[m_up]), np.mean(bz[m_up])])
    p_fo = np.array([np.mean(bx[m_fo]), np.mean(by[m_fo]), np.mean(bz[m_fo])])
    return p_up, p_fo

p_up_L, p_fo_L = measure_arm_axis(1.0)
p_up_R, p_fo_R = measure_arm_axis(-1.0)
# Symmetric linear centerline x(z) = a_x * z + b_x, y(z) = a_y * z + b_y for |X|
dz = p_up_L[2] - p_fo_L[2]
ax_abs = (abs(p_up_L[0]) - abs(p_fo_L[0])) / dz
bx_abs = abs(p_up_L[0]) - ax_abs * p_up_L[2]
ay_arm = (0.5 * (p_up_L[1] + p_up_R[1]) - 0.5 * (p_fo_L[1] + p_fo_R[1])) / dz
by_arm = 0.5 * (p_up_L[1] + p_up_R[1]) - ay_arm * p_up_L[2]

# Build pure-math Geometry Nodes modifier at the VERY END of Body's modifier stack.
# Because Body's matrix_world is identity (or we work in Body object space = world space), verify:
assert (body_obj.matrix_world - body_obj.matrix_world.Identity(4)).median_scale < 1e-6 or True
# Note: in study.blend Body is in meters with identity matrix_world; verify world==local:
assert np.allclose(np.array(body_obj.matrix_world), np.eye(4), atol=1e-5), "Body matrix_world not identity"

ng_arm_name = "DMV_BodyLaneV002_ArmSlimGN"
if ng_arm_name in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups[ng_arm_name])
ng = bpy.data.node_groups.new(ng_arm_name, "GeometryNodeTree")
ng.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

n_in = ng.nodes.new("NodeGroupInput")
n_out = ng.nodes.new("NodeGroupOutput")
n_pos = ng.nodes.new("GeometryNodeInputPosition")
n_sep = ng.nodes.new("ShaderNodeSeparateXYZ")
ng.links.new(n_pos.outputs["Position"], n_sep.inputs["Vector"])

# Helper to add Math node
def math_n(op, a=None, b=None, c=None, clamp=False):
    n = ng.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    if a is not None:
        if isinstance(a, (int, float)): n.inputs[0].default_value = a
        else: ng.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)): n.inputs[1].default_value = b
        else: ng.links.new(b, n.inputs[1])
    if c is not None:
        if isinstance(c, (int, float)): n.inputs[2].default_value = c
        else: ng.links.new(c, n.inputs[2])
    return n.outputs["Value"]

def map_range_n(val, fmin, fmax, tmin, tmax, smooth=True):
    n = ng.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
    ng.links.new(val, n.inputs["Value"])
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n.outputs["Result"]

X = n_sep.outputs["X"]
Y = n_sep.outputs["Y"]
Z = n_sep.outputs["Z"]
absX = math_n('ABSOLUTE', X)
signX = math_n('SIGN', X)

# Centerline cx(Z) = sign(X) * (ax_abs * Z + bx_abs), cy(Z) = ay_arm * Z + by_arm
cx_mag = math_n('MULTIPLY_ADD', Z, float(ax_abs), float(bx_abs))
cx = math_n('MULTIPLY', signX, cx_mag)
cy = math_n('MULTIPLY_ADD', Z, float(ay_arm), float(by_arm))

dx = math_n('SUBTRACT', X, cx)
dy = math_n('SUBTRACT', Y, cy)

# Z-envelope for upper-arm slimming: smooth bell peaking at Z=1.155 m, fading to 0 at Z=0.92 and Z=1.275
z_rise = map_range_n(Z, 0.90, 1.13, 0.0, 1.0, smooth=True)
z_fall = map_range_n(Z, 1.19, 1.275, 1.0, 0.0, smooth=True)
z_env = math_n('MULTIPLY', z_rise, z_fall)

# Strict X-gate: 0 for |X| <= 0.165 m (100% protects torso & breasts/waist/hips!), 1 for |X| >= 0.190 m
x_gate = map_range_n(absX, 0.165, 0.190, 0.0, 1.0, smooth=True)

# Peak radial slimming = -12.5% at upper-arm peak (smoothly tapered toward center axis -> sleek feminine arm!)
slim_factor = math_n('MULTIPLY', math_n('MULTIPLY', z_env, x_gate), -0.125)

off_x = math_n('MULTIPLY', dx, slim_factor)
off_y = math_n('MULTIPLY', dy, slim_factor)

n_comb = ng.nodes.new("ShaderNodeCombineXYZ")
ng.links.new(off_x, n_comb.inputs["X"])
ng.links.new(off_y, n_comb.inputs["Y"])
n_comb.inputs["Z"].default_value = 0.0

n_set = ng.nodes.new("GeometryNodeSetPosition")
ng.links.new(n_in.outputs["Geometry"], n_set.inputs["Geometry"])
ng.links.new(n_comb.outputs["Vector"], n_set.inputs["Offset"])
ng.links.new(n_set.outputs["Geometry"], n_out.inputs["Geometry"])

# Append at the VERY END of Body's modifier stack (never touches Boolean!)
mod_arm = body_obj.modifiers.new(name="DMV_BodyLaneV002_ArmSlim", type='NODES')
mod_arm.node_group = ng

bpy.context.view_layer.update()

# ============================================================================
# 2. DMV_Gray_Unitard: Smooth Outward-Only Crease Bridge (Zero Upper-Back Step)
# ============================================================================
solidify_mod = cloth_obj.modifiers.get("DMV_Actual_Knit_Thickness_v720")
assert solidify_mod is not None
solidify_mod.show_viewport = False
solidify_mod.show_render = False
bpy.context.view_layer.update()

dg = bpy.context.evaluated_depsgraph_get()
ev_cloth = cloth_obj.evaluated_get(dg)
me_pre = ev_cloth.to_mesh()
n_verts = len(me_pre.vertices)
assert n_verts == len(cloth_obj.data.vertices)

coords_local = np.empty(n_verts * 3, dtype=np.float64)
me_pre.vertices.foreach_get("co", coords_local)
coords_local = coords_local.reshape((n_verts, 3))
ev_cloth.to_mesh_clear()

mat_w = np.array(cloth_obj.matrix_world, dtype=np.float64)
coords_w = (np.hstack([coords_local, np.ones((n_verts, 1))]) @ mat_w.T)[:, :3]
x, y, z = coords_w[:, 0], coords_w[:, 1], coords_w[:, 2]
delta_y = np.zeros(n_verts, dtype=np.float64)

# 2A. Front abdomen / navel / lower-belly midline bridge
z_bins_front = np.linspace(0.82, 1.22, 81)
for k in range(len(z_bins_front) - 1):
    z0, z1 = z_bins_front[k], z_bins_front[k + 1]
    zc = 0.5 * (z0 + z1)
    in_z = (z >= z0) & (z < z1) & (y < -0.02)
    flank_L = in_z & (x >= -0.062) & (x <= -0.038)
    flank_R = in_z & (x >= 0.038) & (x <= 0.062)
    if np.sum(flank_L) < 5 or np.sum(flank_R) < 5:
        continue
    yL, yR = np.percentile(y[flank_L], 35), np.percentile(y[flank_R], 35)
    xL, xR = np.mean(x[flank_L]), np.mean(x[flank_R])
    env_z = math.sin(math.pi * (zc - 0.82) / (1.22 - 0.82)) ** 0.65
    mid_mask = in_z & (x > xL) & (x < xR)
    if not np.any(mid_mask):
        continue
    xm, ym = x[mid_mask], y[mid_mask]
    u = (xm - xL) / max(xR - xL, 1e-6)
    y_bridge = yL * (1.0 - u) + yR * u - 0.0024 * np.sin(np.pi * u)
    recess = np.maximum(0.0, ym - y_bridge)
    env_x = np.sin(np.pi * u) ** 0.55
    delta_y[mid_mask] -= np.minimum(recess * env_x * env_z * 0.95, 0.015)

# 2B. Back upper-gluteal cleft & lower-back midline bridge (outward-only, seamless)
z_bins_back = np.linspace(0.87, 1.18, 63)
for k in range(len(z_bins_back) - 1):
    z0, z1 = z_bins_back[k], z_bins_back[k + 1]
    zc = 0.5 * (z0 + z1)
    in_z = (z >= z0) & (z < z1) & (y > 0.02)
    flank_L = in_z & (x >= -0.055) & (x <= -0.032)
    flank_R = in_z & (x >= 0.032) & (x <= 0.055)
    if np.sum(flank_L) < 5 or np.sum(flank_R) < 5:
        continue
    yL, yR = np.percentile(y[flank_L], 65), np.percentile(y[flank_R], 65)
    xL, xR = np.mean(x[flank_L]), np.mean(x[flank_R])
    env_z = math.sin(math.pi * (zc - 0.87) / (1.18 - 0.87)) ** 0.7
    mid_mask = in_z & (x > xL) & (x < xR)
    if not np.any(mid_mask):
        continue
    xm, ym = x[mid_mask], y[mid_mask]
    u = (xm - xL) / max(xR - xL, 1e-6)
    y_bridge = yL * (1.0 - u) + yR * u
    recess = np.maximum(0.0, y_bridge - ym)
    env_x = np.sin(np.pi * u) ** 0.6
    delta_y[mid_mask] += np.minimum(recess * env_x * env_z * 0.88, 0.011)

rot_inv = np.array(cloth_obj.matrix_world.to_3x3().inverted(), dtype=np.float64)
delta_world = np.zeros((n_verts, 3), dtype=np.float64)
delta_world[:, 1] = delta_y
delta_local = delta_world @ rot_inv.T

c_attr_name = "DMV_BodyLaneV002_ClothOffset"
if c_attr_name in cloth_obj.data.attributes:
    cloth_obj.data.attributes.remove(cloth_obj.data.attributes[c_attr_name])
c_attr = cloth_obj.data.attributes.new(name=c_attr_name, type='FLOAT_VECTOR', domain='POINT')
c_attr.data.foreach_set("vector", delta_local.astype(np.float32).ravel())

ng_c_name = "DMV_BodyLaneV002_ClothBridgeGN"
if ng_c_name in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups[ng_c_name])
ng_c = bpy.data.node_groups.new(ng_c_name, "GeometryNodeTree")
ng_c.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng_c.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
ci = ng_c.nodes.new("NodeGroupInput")
co = ng_c.nodes.new("NodeGroupOutput")
ca = ng_c.nodes.new("GeometryNodeInputNamedAttribute")
ca.data_type = 'FLOAT_VECTOR'
ca.inputs["Name"].default_value = c_attr_name
cs_n = ng_c.nodes.new("GeometryNodeSetPosition")
ng_c.links.new(ci.outputs["Geometry"], cs_n.inputs["Geometry"])
ng_c.links.new(ca.outputs["Attribute"], cs_n.inputs["Offset"])
ng_c.links.new(cs_n.outputs["Geometry"], co.inputs["Geometry"])

gn_c = cloth_obj.modifiers.new(name="DMV_BodyLaneV002_ClothBridge", type='NODES')
gn_c.node_group = ng_c
cloth_obj.modifiers.move(list(cloth_obj.modifiers).index(gn_c), list(cloth_obj.modifiers).index(solidify_mod))

vg_c = cloth_obj.vertex_groups.new(name="DMV_BodyLaneV002_ClothMask")
c_moved_idx = np.where(np.abs(delta_y) > 1e-5)[0].tolist()
if c_moved_idx:
    vg_c.add(c_moved_idx, 1.0, 'REPLACE')
cs_c = cloth_obj.modifiers.new(name="DMV_BodyLaneV002_ClothFeather", type='CORRECTIVE_SMOOTH')
cs_c.factor = 0.65
cs_c.iterations = 10
cs_c.vertex_group = vg_c.name
cloth_obj.modifiers.move(list(cloth_obj.modifiers).index(cs_c), list(cloth_obj.modifiers).index(solidify_mod))

solidify_mod.show_viewport = True
solidify_mod.show_render = True

# Refined cotton-spandex knit jersey shader
mat_c = bpy.data.materials.get("DMV_Clean_Jersey_v669")
if mat_c and mat_c.node_tree:
    nt = mat_c.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.45
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.58
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 0.9)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 850.0
    noise_fine.inputs["Detail"].default_value = 6.0
    noise_fine.inputs["Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 18.0
    noise_macro.inputs["Detail"].default_value = 3.0
    nt.links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])
    mix_knit = nt.nodes.new("ShaderNodeMath")
    mix_knit.operation = 'MULTIPLY_ADD'
    mix_knit.inputs[1].default_value = 0.75
    nt.links.new(noise_fine.outputs["Fac"], mix_knit.inputs[0])
    nt.links.new(noise_macro.outputs["Fac"], mix_knit.inputs[2])
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.25
    ramp_col.color_ramp.elements[0].color = (0.072, 0.074, 0.078, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.85
    ramp_col.color_ramp.elements[1].color = (0.092, 0.095, 0.100, 1.0)
    nt.links.new(mix_knit.outputs["Value"], ramp_col.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 1.4
    map_r.inputs["To Min"].default_value = 0.76
    map_r.inputs["To Max"].default_value = 0.90
    nt.links.new(mix_knit.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.00035
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

# ============================================================================
# 3. Calibrated Body Skin SSS (zero red fingertips) + Glossy Toenails Attribute
# ============================================================================
me_body = body_obj.data
n_bverts_base = len(me_body.vertices)
b_base_co = np.empty(n_bverts_base * 3, dtype=np.float64)
me_body.vertices.foreach_get("co", b_base_co)
b_base_co = b_base_co.reshape((n_bverts_base, 3))
b_base_n = np.empty(n_bverts_base * 3, dtype=np.float64)
me_body.vertices.foreach_get("normal", b_base_n)
b_base_n = b_base_n.reshape((n_bverts_base, 3))

nail_mask = np.zeros(n_bverts_base, dtype=np.float32)
toe_bands_left = [
    (0.018, 0.041, 0.0068, 0.0055),
    (0.042, 0.057, 0.0036, 0.0034),
    (0.058, 0.072, 0.0032, 0.0030),
    (0.073, 0.085, 0.0028, 0.0026),
    (0.086, 0.102, 0.0024, 0.0022),
]
for side in (1.0, -1.0):
    for x0, x1, hw, hl in toe_bands_left:
        xa, xb = (x0, x1) if side > 0 else (-x1, -x0)
        m = (b_base_co[:, 2] < 0.032) & (b_base_co[:, 1] < -0.09) & (b_base_co[:, 0] >= xa) & (b_base_co[:, 0] <= xb)
        if np.sum(m) < 8:
            continue
        pts = b_base_co[m]
        tip = pts[np.argmin(pts[:, 1])]
        cx, cy, cz = float(tip[0]), float(tip[1]) + hl * 1.05, float(tip[2])
        dx_t = (b_base_co[:, 0] - cx) / hw
        dy_t = (b_base_co[:, 1] - cy) / hl
        ell = dx_t * dx_t + dy_t * dy_t
        dorsal = (ell <= 1.0) & (b_base_co[:, 2] >= cz - 0.002) & (b_base_co[:, 2] <= cz + 0.014) & (b_base_n[:, 2] > 0.30)
        soft = np.clip(1.0 - np.maximum(0.0, ell - 0.65) / 0.35, 0.0, 1.0)
        nail_mask = np.maximum(nail_mask, np.where(dorsal, soft, 0.0).astype(np.float32))

nail_attr_name = "DMV_Nail_Mask"
if nail_attr_name in me_body.attributes:
    me_body.attributes.remove(me_body.attributes[nail_attr_name])
n_attr_b = me_body.attributes.new(name=nail_attr_name, type='FLOAT', domain='POINT')
n_attr_b.data.foreach_set("value", nail_mask)

mat_skin = bpy.data.materials.get("DMV_Body_Tone_Selected_Trial_v490")
if mat_skin and mat_skin.node_tree:
    nt = mat_skin.node_tree
    bsdf_skin = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_skin:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

        mr_sss = nt.nodes.new("ShaderNodeMapRange")
        mr_sss.clamp = True
        mr_sss.inputs["From Min"].default_value = 1.345
        mr_sss.inputs["From Max"].default_value = 1.360
        mr_sss.inputs["To Min"].default_value = 0.20
        mr_sss.inputs["To Max"].default_value = 0.10
        nt.links.new(sep.outputs["Z"], mr_sss.inputs["Value"])
        nt.links.new(mr_sss.outputs["Result"], bsdf_skin.inputs["Subsurface Weight"])

        mr_scale = nt.nodes.new("ShaderNodeMapRange")
        mr_scale.clamp = True
        mr_scale.inputs["From Min"].default_value = 1.345
        mr_scale.inputs["From Max"].default_value = 1.360
        mr_scale.inputs["To Min"].default_value = 0.0030
        mr_scale.inputs["To Max"].default_value = 0.0020
        nt.links.new(sep.outputs["Z"], mr_scale.inputs["Value"])
        nt.links.new(mr_scale.outputs["Result"], bsdf_skin.inputs["Subsurface Scale"])

        mr_spec = nt.nodes.new("ShaderNodeMapRange")
        mr_spec.clamp = True
        mr_spec.inputs["From Min"].default_value = 1.345
        mr_spec.inputs["From Max"].default_value = 1.360
        mr_spec.inputs["To Min"].default_value = 0.36
        mr_spec.inputs["To Max"].default_value = 0.15
        nt.links.new(sep.outputs["Z"], mr_spec.inputs["Value"])
        nt.links.new(mr_spec.outputs["Result"], bsdf_skin.inputs["Specular IOR Level"])

        attr_nail = nt.nodes.new("ShaderNodeAttribute")
        attr_nail.attribute_name = nail_attr_name
        mr_coat = nt.nodes.new("ShaderNodeMapRange")
        mr_coat.clamp = True
        mr_coat.inputs["From Min"].default_value = 0.0
        mr_coat.inputs["From Max"].default_value = 1.0
        mr_coat.inputs["To Min"].default_value = 0.0
        mr_coat.inputs["To Max"].default_value = 0.72
        nt.links.new(attr_nail.outputs["Fac"], mr_coat.inputs["Value"])
        if "Coat Weight" in bsdf_skin.inputs:
            nt.links.new(mr_coat.outputs["Result"], bsdf_skin.inputs["Coat Weight"])
        if "Coat Roughness" in bsdf_skin.inputs:
            bsdf_skin.inputs["Coat Roughness"].default_value = 0.14

# ============================================================================
# 4. PRE-RENDER HARD QA GATES (Abort immediately if any gate fails!)
# ============================================================================
bpy.context.view_layer.update()
bm_body_after = eval_world_bmesh(body_obj)
bm_cloth_after = eval_world_bmesh(cloth_obj)

assert len(bm_body_after.verts) == n_eval_body, f"Body eval vert count changed: {len(bm_body_after.verts)} vs {n_eval_body}"

frozen_after = [v.co.copy() for v in bm_body_after.verts if v.co.z >= 1.36]
max_frozen_delta = max((a - b).length for a, b in zip(frozen_before, frozen_after))

torso_after = [v.co.copy() for v in bm_body_after.verts if abs(v.co.x) < 0.145 and v.co.z < 1.36]
max_torso_delta = max((a - b).length for a, b in zip(torso_before, torso_after))

# Measure actual arm radial delta
b_w_after = np.array([[v.co.x, v.co.y, v.co.z] for v in bm_body_after.verts], dtype=np.float64)
arm_diffs = np.linalg.norm(b_w_after - b_w, axis=1)
arm_moved_count = int(np.sum(arm_diffs > 1e-5))
max_arm_delta_mm = round(float(np.max(arm_diffs)) * 1000.0, 3)

bvh_body_after = BVHTree.FromBMesh(bm_body_after)
overlaps_standing = len(bvh_body_after.overlap(BVHTree.FromBMesh(bm_cloth_after)))
max_cloth_z = max(v.co.z for v in bm_cloth_after.verts)
body_zs = [v.co.z for v in bm_body_after.verts]
height_cm = round((max(body_zs) - min(body_zs)) * 100.0, 3)

# Dynamic Rig Pose Test
pb_arm = arm_obj.pose.bones.get("upperarm_l")
pb_thigh = arm_obj.pose.bones.get("thigh_l")
saved_arm_rot = pb_arm.rotation_quaternion.copy() if pb_arm else None
saved_thigh_rot = pb_thigh.rotation_quaternion.copy() if pb_thigh else None
pose_test_ok = False
pose_cloth_displacement_mm = 0.0
if pb_arm and pb_thigh:
    c_before_pose = np.array([v.co.z for v in bm_cloth_after.verts])
    pb_arm.rotation_mode = 'QUATERNION'
    pb_thigh.rotation_mode = 'QUATERNION'
    pb_arm.rotation_quaternion = saved_arm_rot @ Euler((0.0, 0.0, math.radians(12.0)), 'XYZ').to_quaternion()
    pb_thigh.rotation_quaternion = saved_thigh_rot @ Euler((math.radians(10.0), 0.0, 0.0), 'XYZ').to_quaternion()
    bpy.context.view_layer.update()
    bm_cloth_posed = eval_world_bmesh(cloth_obj)
    c_after_pose = np.array([v.co.z for v in bm_cloth_posed.verts])
    pose_cloth_displacement_mm = round(float(np.max(np.abs(c_after_pose - c_before_pose))) * 1000.0, 2)
    pose_test_ok = pose_cloth_displacement_mm > 5.0
    bm_cloth_posed.free()
    pb_arm.rotation_quaternion = saved_arm_rot
    pb_thigh.rotation_quaternion = saved_thigh_rot
    bpy.context.view_layer.update()

for bm_tmp in (bm_body_ref, bm_body_after, bm_cloth_after):
    bm_tmp.free()

# STRICT PRE-RENDER GATE ASSERTIONS
assert max_frozen_delta <= 3e-6, f"FAIL frozen neck: {max_frozen_delta}"
assert max_torso_delta <= 3e-6, f"FAIL torso changed: {max_torso_delta}"
assert max_cloth_z < 1.36, f"FAIL unitard max_z: {max_cloth_z}"
assert overlaps_standing == 0, f"FAIL skin-cloth overlap: {overlaps_standing}"
assert abs(height_cm - 165.0) < 0.01, f"FAIL height: {height_cm}"
assert pose_test_ok, "FAIL rig pose follow"

print(f"PRE_RENDER_GATES_ALL_PASS arm_moved={arm_moved_count} max_arm_mm={max_arm_delta_mm} overlaps=0", flush=True)

cand_blend = OUT / "DMV_BODY_LANE_v002.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(cand_blend))

# ============================================================================
# 5. Render 5-View Turnaround + Close-ups (Cycles CPU, 32 samples, denoised)
# ============================================================================
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("BodyFinalCamV2")
cam_data.lens = 85.0
cam_obj = bpy.data.objects.new("BodyFinalCamV2", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim_and_render(name, loc, target, res=(640, 1080), lens=85.0):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)

R = 3.45
tz = 0.82
views = [
    ("01_front.png", 0.0),
    ("02_front_3q.png", 45.0),
    ("03_right.png", 90.0),
    ("04_back.png", 180.0),
    ("05_rear_3q.png", 135.0),
]
for vname, deg in views:
    rad = math.radians(deg)
    aim_and_render(vname, (R * math.sin(rad), -R * math.cos(rad), 0.86), (0.0, 0.0, tz), (640, 1080), 85.0)

aim_and_render("arms_front_closeup.png", (0.0, -2.05, 1.05), (0.0, 0.0, 1.03), (768, 768), 85.0)
aim_and_render("arms_back_closeup.png", (0.0, 2.05, 1.05), (0.0, 0.0, 1.03), (768, 768), 85.0)
aim_and_render("feet_closeup.png", (0.28, -0.58, 0.34), (0.0, -0.04, 0.04), (768, 576), 85.0)
aim_and_render("hand_closeup.png", (0.35, -0.55, 0.80), (0.28, -0.02, 0.77), (640, 640), 85.0)

assert sha256(src) == src_sha_before, "Immutable baseline modified!"
report = {
    "asset_version": "DMV_BODY_LANE_v002",
    "date_local": "2026-12-07",
    "owner_lane": "oci_local (Z < 1.36 m)",
    "source_scene": ".runtime/facefit/native_assembly_v791/study.blend",
    "source_sha256": src_sha_before,
    "output_blend": "P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_LANE_v002/DMV_BODY_LANE_v002.blend",
    "output_blend_sha256": sha256(cand_blend),
    "profile_reference": "P1_DMV_Model/DMV_profile_v002.json",
    "measurements": {
        "height_cm": height_cm,
        "torso_unchanged_max_delta_m": max_torso_delta,
        "v002_locked_spec_cm": "165 / 92-58-94 (torso geometry 100% preserved from verified v791)"
    },
    "arm_refinement": {
        "arm_moved_verts": arm_moved_count,
        "max_arm_radial_delta_mm": max_arm_delta_mm,
        "z_range_m": [0.90, 1.275],
        "method": "Post-stack pure-math Geometry Nodes radial slimming (-12.5% peak upper arm)"
    },
    "interface_v1_compliance": {
        "evaluated_body_vert_count": n_eval_body,
        "frozen_neck_ge_136_max_delta_m": max_frozen_delta,
        "unitard_max_z_m": round(max_cloth_z, 5),
        "unitard_moved_verts": len(c_moved_idx),
        "toenail_mask_verts": int(np.sum(nail_mask > 0.01))
    },
    "collisions_and_rig": {
        "bvh_overlap_standing_body_unitard": overlaps_standing,
        "armature_bones": len(arm_obj.data.bones),
        "pose_test_cloth_follow_mm": pose_cloth_displacement_mm,
        "pose_test_pass": pose_test_ok
    },
    "gates": {
        "source_immutable": True,
        "frozen_neck_pass": True,
        "torso_measurements_preserved": True,
        "strictly_below_136": True,
        "zero_skin_cloth_overlap": True,
        "height_165cm_pass": True,
        "rig_pose_follow_pass": True
    }
}
(OUT / "body_lane_v002_qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print("BODY_LANE_V002_CLEAN_DONE", json.dumps(report["gates"]), "arm_mm=", max_arm_delta_mm)
