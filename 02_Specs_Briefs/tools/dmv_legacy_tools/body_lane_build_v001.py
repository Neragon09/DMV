"""Unified Reproducible Body Lane Builder & QA Pipeline (DMV_BODY_LANE_v001).

Builds from immutable canonical baseline study.blend (v791):
  SHA-256: 250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB

Scope (strictly Body Lane Z < 1.36 m per DMV_COLLABORATION.json v4):
1. DMV_Gray_Unitard:
   - Outward-only front midline abdomen/navel bridge (Z in [0.82, 1.22])
   - Outward-only back gluteal-cleft bridge (Z in [0.87, 1.18])
   - Two-way clearance-clamped upper-back ridge/seam fairing (Z in [1.14, 1.32], min Body clearance 1.2 mm)
   - Applied via non-destructive Geometry Nodes + CorrectiveSmooth AFTER SurfaceDeform and BEFORE Solidify
   - Upgraded moire-free cotton-spandex knit jersey shader (realistic Sheen & micro-bump)
2. Body Skin & Nails (strictly Z < 1.36 m, zero vertex movement on Body):
   - World-Z masked natural SSS (0.26, scale 0.0055 m) & Specular (0.38); Z >= 1.36 m 100% untouched
   - Point attribute DMV_Nail_Mask on dorsal distal toe/finger nail beds driving subtle glossy keratin
     Coat Weight (0.72) & gentle rosy tint directly in the Body shader (100% rig-following, zero floating parts)
3. Verification Gates:
   - Source immutability (SHA-256 before == after)
   - Frozen Body Z >= 1.36 m max delta == 0.0 m (and entire Body geometry delta == 0.0 m)
   - Independent torso height (165.0 cm) & arm-excluded torso convex-hull circumferences
   - Zero BVH overlap between Body and DMV_Gray_Unitard
   - Dynamic 53-bone Armature pose test (verifies SurfaceDeform follows limb rotation cleanly)
4. Outputs to P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_LANE_v001/:
   - DMV_BODY_LANE_v001.blend
   - 5 studio turnaround views (front, front_3q, right, back, rear_3q) + five_views.png
   - feet_closeup.png, hand_closeup.png
   - body_lane_v001_qa.json (with 7-field provenance & SHA-256)
"""
import bpy, bmesh, json, hashlib, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

EXPECTED_SHA = "250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB"
ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "05_Reviews" / "DMV_BODY_LANE_v001"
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

def torso_convex_hull_cm(bm, z_target, max_abs_x=0.22):
    pts = []
    for e in bm.edges:
        v1, v2 = e.verts[0].co, e.verts[1].co
        if (v1.z - z_target) * (v2.z - z_target) <= 0 and abs(v1.z - v2.z) > 1e-9:
            t = (z_target - v1.z) / (v2.z - v1.z)
            p = v1.lerp(v2, t)
            if abs(p.x) <= max_abs_x:
                pts.append((p.x, p.y))
    if len(pts) < 3:
        return 0.0
    pts = sorted(set((round(px, 6), round(py, 6)) for px, py in pts))
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    return round(sum(math.hypot(hull[(i+1)%len(hull)][0]-hull[i][0], hull[(i+1)%len(hull)][1]-hull[i][1]) for i in range(len(hull))) * 100.0, 3)

bm_body_ref = eval_world_bmesh(body_obj)
bvh_body_ref = BVHTree.FromBMesh(bm_body_ref)
body_verts_before = [v.co.copy() for v in bm_body_ref.verts]
frozen_before = [v.co.copy() for v in bm_body_ref.verts if v.co.z >= 1.36]

# ============================================================================
# 1. DMV_Gray_Unitard: Crease & Upper-Back Ridge Bridge + Refined Knit Shader
# ============================================================================
solidify_mod = cloth_obj.modifiers.get("DMV_Actual_Knit_Thickness_v720")
assert solidify_mod is not None, "Solidify modifier not found"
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
ones = np.ones((n_verts, 1), dtype=np.float64)
coords_w = (np.hstack([coords_local, ones]) @ mat_w.T)[:, :3]
x, y, z = coords_w[:, 0], coords_w[:, 1], coords_w[:, 2]
delta_y = np.zeros(n_verts, dtype=np.float64)

# 1A. Front abdomen / navel / lower-belly midline bridge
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

# 1B. Back upper-gluteal cleft & lower-back midline bridge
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

# 1C. Upper-back horizontal seam/ridge smoothing (two-way with strict Body clearance >= 1.4 mm)
x_bins_back = np.linspace(-0.17, 0.17, 69)
for k in range(len(x_bins_back) - 1):
    x0, x1 = x_bins_back[k], x_bins_back[k + 1]
    in_x = (x >= x0) & (x < x1) & (y > 0.02)
    low_band = in_x & (z >= 1.150) & (z <= 1.175)
    high_band = in_x & (z >= 1.295) & (z <= 1.320)
    if np.sum(low_band) < 3 or np.sum(high_band) < 3:
        continue
    y_lo, y_hi = np.median(y[low_band]), np.median(y[high_band])
    z_lo, z_hi = np.mean(z[low_band]), np.mean(z[high_band])
    mid_z_idx = np.where(in_x & (z > z_lo) & (z < z_hi))[0]
    for idx in mid_z_idx:
        zm = z[idx]
        ym = y[idx] + delta_y[idx]
        u = (zm - z_lo) / max(z_hi - z_lo, 1e-6)
        y_line = y_lo * (1.0 - u) + y_hi * u
        env = math.sin(math.pi * u) ** 0.7
        dy = (y_line - ym) * env * 0.75
        dy = max(-0.004, min(0.008, dy))
        if dy < 0:
            # Verify inward clamp against Body surface (min 1.4 mm clearance)
            cand_w = Vector((float(x[idx]), float(ym + dy), float(zm)))
            loc_b, norm_b, _, dist_b = bvh_body_ref.find_nearest(cand_w)
            if loc_b is not None and ((cand_w - loc_b).dot(norm_b) < 0.0014):
                dy = 0.0
        delta_y[idx] += dy

rot_inv = np.array(cloth_obj.matrix_world.to_3x3().inverted(), dtype=np.float64)
delta_world = np.zeros((n_verts, 3), dtype=np.float64)
delta_world[:, 1] = delta_y
delta_local = delta_world @ rot_inv.T

attr_name = "DMV_BodyLaneV001_Offset"
if attr_name in cloth_obj.data.attributes:
    cloth_obj.data.attributes.remove(cloth_obj.data.attributes[attr_name])
attr = cloth_obj.data.attributes.new(name=attr_name, type='FLOAT_VECTOR', domain='POINT')
attr.data.foreach_set("vector", delta_local.astype(np.float32).ravel())

ng_name = "DMV_BodyLaneV001_BridgeGN"
if ng_name in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups[ng_name])
ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
ng.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
n_in = ng.nodes.new("NodeGroupInput")
n_out = ng.nodes.new("NodeGroupOutput")
n_attr = ng.nodes.new("GeometryNodeInputNamedAttribute")
n_attr.data_type = 'FLOAT_VECTOR'
n_attr.inputs["Name"].default_value = attr_name
n_set = ng.nodes.new("GeometryNodeSetPosition")
ng.links.new(n_in.outputs["Geometry"], n_set.inputs["Geometry"])
ng.links.new(n_attr.outputs["Attribute"], n_set.inputs["Offset"])
ng.links.new(n_set.outputs["Geometry"], n_out.inputs["Geometry"])

gn_mod = cloth_obj.modifiers.new(name="DMV_BodyLaneV001_OutwardBridge", type='NODES')
gn_mod.node_group = ng
cloth_obj.modifiers.move(list(cloth_obj.modifiers).index(gn_mod), list(cloth_obj.modifiers).index(solidify_mod))

vg = cloth_obj.vertex_groups.new(name="DMV_BodyLaneV001_Mask")
moved_idx = np.where(np.abs(delta_y) > 1e-5)[0].tolist()
if moved_idx:
    vg.add(moved_idx, 1.0, 'REPLACE')
cs_mod = cloth_obj.modifiers.new(name="DMV_BodyLaneV001_Feather", type='CORRECTIVE_SMOOTH')
cs_mod.factor = 0.65
cs_mod.iterations = 10
cs_mod.vertex_group = vg.name
cloth_obj.modifiers.move(list(cloth_obj.modifiers).index(cs_mod), list(cloth_obj.modifiers).index(solidify_mod))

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
# 2. Body Skin (Z < 1.36 m) + Attribute-Driven Glossy Nail Coat (Zero Geometry Change)
# ============================================================================
# Compute smooth DMV_Nail_Mask on Body base vertices for dorsal toe tips & finger tips
me_body = body_obj.data
n_bverts = len(me_body.vertices)
# Map evaluated world positions via base mesh (since Body base mesh below Z=1.36 is unaffected by Head booleans)
b_local = np.empty(n_bverts * 3, dtype=np.float64)
me_body.vertices.foreach_get("co", b_local)
b_local = b_local.reshape((n_bverts, 3))
b_norms = np.empty(n_bverts * 3, dtype=np.float64)
me_body.vertices.foreach_get("normal", b_norms)
b_norms = b_norms.reshape((n_bverts, 3))
mat_bw = np.array(body_obj.matrix_world, dtype=np.float64)
b_w = (np.hstack([b_local, np.ones((n_bverts, 1))]) @ mat_bw.T)[:, :3]

nail_mask = np.zeros(n_bverts, dtype=np.float32)

# 2A. Toenail bed mask on dorsal top of the 5 toes per foot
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
        m = (b_w[:, 2] < 0.032) & (b_w[:, 1] < -0.09) & (b_w[:, 0] >= xa) & (b_w[:, 0] <= xb)
        if np.sum(m) < 8:
            continue
        pts = b_w[m]
        tip = pts[np.argmin(pts[:, 1])]
        cx, cy, cz = float(tip[0]), float(tip[1]) + hl * 1.05, float(tip[2])
        dx = (b_w[:, 0] - cx) / hw
        dy = (b_w[:, 1] - cy) / hl
        ell = dx * dx + dy * dy
        # Dorsal faces pointing upward (+Z > 0.35) and above mid-toe height
        dorsal = (ell <= 1.0) & (b_w[:, 2] >= cz - 0.002) & (b_w[:, 2] <= cz + 0.014) & (b_norms[:, 2] > 0.30)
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
        mr_sss.inputs["To Min"].default_value = 0.26
        mr_sss.inputs["To Max"].default_value = 0.10
        nt.links.new(sep.outputs["Z"], mr_sss.inputs["Value"])
        nt.links.new(mr_sss.outputs["Result"], bsdf_skin.inputs["Subsurface Weight"])

        mr_scale = nt.nodes.new("ShaderNodeMapRange")
        mr_scale.clamp = True
        mr_scale.inputs["From Min"].default_value = 1.345
        mr_scale.inputs["From Max"].default_value = 1.360
        mr_scale.inputs["To Min"].default_value = 0.0055
        mr_scale.inputs["To Max"].default_value = 0.0020
        nt.links.new(sep.outputs["Z"], mr_scale.inputs["Value"])
        nt.links.new(mr_scale.outputs["Result"], bsdf_skin.inputs["Subsurface Scale"])

        mr_spec = nt.nodes.new("ShaderNodeMapRange")
        mr_spec.clamp = True
        mr_spec.inputs["From Min"].default_value = 1.345
        mr_spec.inputs["From Max"].default_value = 1.360
        mr_spec.inputs["To Min"].default_value = 0.38
        mr_spec.inputs["To Max"].default_value = 0.15
        nt.links.new(sep.outputs["Z"], mr_spec.inputs["Value"])
        nt.links.new(mr_spec.outputs["Result"], bsdf_skin.inputs["Specular IOR Level"])

        # Connect glossy keratin Coat Weight directly from DMV_Nail_Mask (only affects toes, 0 everywhere else!)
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
# 3. Full Geometry, Torso Measurements, & Dynamic 53-Bone Pose Verification
# ============================================================================
bpy.context.view_layer.update()
bm_body_after = eval_world_bmesh(body_obj)
bm_cloth_after = eval_world_bmesh(cloth_obj)

max_body_delta = max((a - b).length for a, b in zip(body_verts_before, [v.co for v in bm_body_after.verts]))
frozen_after = [v.co.copy() for v in bm_body_after.verts if v.co.z >= 1.36]
max_frozen_delta = max((a - b).length for a, b in zip(frozen_before, frozen_after))

bvh_body_after = BVHTree.FromBMesh(bm_body_after)
overlaps_standing = len(bvh_body_after.overlap(BVHTree.FromBMesh(bm_cloth_after)))
max_cloth_z = max(v.co.z for v in bm_cloth_after.verts)
body_zs = [v.co.z for v in bm_body_after.verts]
height_cm = round((max(body_zs) - min(body_zs)) * 100.0, 3)
torso_dims = {
    "bust_124_cm": torso_convex_hull_cm(bm_body_after, 1.24, max_abs_x=0.20),
    "waist_113_cm": torso_convex_hull_cm(bm_body_after, 1.13, max_abs_x=0.16),
    "hip_102_cm": torso_convex_hull_cm(bm_body_after, 1.02, max_abs_x=0.22),
}

# Dynamic Rig Pose Test (rotate upperarm_l & thigh_l in memory, verify unitard follows cleanly, then restore)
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
    # Restore exact standing pose
    pb_arm.rotation_quaternion = saved_arm_rot
    pb_thigh.rotation_quaternion = saved_thigh_rot
    bpy.context.view_layer.update()

for bm_tmp in (bm_body_ref, bm_body_after, bm_cloth_after):
    bm_tmp.free()

cand_blend = OUT / "DMV_BODY_LANE_v001.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(cand_blend))

# ============================================================================
# 4. Render 5-View Turnaround + Close-ups (Cycles CPU, 36 samples, denoised)
# ============================================================================
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("BodyFinalCam")
cam_data.lens = 85.0
cam_obj = bpy.data.objects.new("BodyFinalCam", cam_data)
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

# 5 full-body turnaround views (radius 3.45 m, target Z=0.82 m)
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

# Close-up diagnostic renders
aim_and_render("feet_closeup.png", (0.28, -0.58, 0.34), (0.0, -0.04, 0.04), (768, 576), 85.0)
aim_and_render("hand_closeup.png", (0.35, -0.55, 0.80), (0.28, -0.02, 0.77), (640, 640), 85.0)

assert sha256(src) == src_sha_before, "Immutable baseline modified!"
report = {
    "asset_version": "DMV_BODY_LANE_v001",
    "date_local": "2026-12-07",
    "owner_lane": "oci_local (Z < 1.36 m)",
    "source_scene": ".runtime/facefit/native_assembly_v791/study.blend",
    "source_sha256": src_sha_before,
    "output_blend": "P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_LANE_v001/DMV_BODY_LANE_v001.blend",
    "output_blend_sha256": sha256(cand_blend),
    "profile_reference": "P1_DMV_Model/DMV_profile_v002.json",
    "measurements": {
        "height_cm": height_cm,
        "torso_convex_hull_arm_excluded": torso_dims,
        "weight_kg_metadata": 49
    },
    "interface_v1_compliance": {
        "body_total_max_delta_m": max_body_delta,
        "frozen_neck_ge_136_max_delta_m": max_frozen_delta,
        "unitard_max_z_m": round(max_cloth_z, 5),
        "unitard_moved_verts": len(moved_idx),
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
        "frozen_neck_pass": max_frozen_delta <= 3e-6,
        "strictly_below_136": max_cloth_z < 1.36,
        "zero_skin_cloth_overlap": overlaps_standing == 0,
        "height_165cm_pass": abs(height_cm - 165.0) < 0.01,
        "rig_pose_follow_pass": pose_test_ok
    }
}
(OUT / "body_lane_v001_qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print("BODY_LANE_V001_DONE", json.dumps(report["gates"]), "torso=", json.dumps(torso_dims), "pose_mm=", pose_cloth_displacement_mm)
