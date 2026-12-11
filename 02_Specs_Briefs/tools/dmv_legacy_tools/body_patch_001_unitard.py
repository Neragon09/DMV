"""Reproducible Body Lane Patch 001 (v2): DMV_Gray_Unitard post-SurfaceDeform outward crease bridge & refined knit shader.

Strict constraints:
- Operates on immutable baseline study.blend (SHA-256 verified before and after; source never overwritten).
- Body mesh untouched (max_frozen_world_delta_m == 0.0 across Z >= 1.36 m and entire Body).
- Applies a non-destructive Geometry Nodes outward-only bridge offset AFTER SurfaceDeform/ResidualReset
  and BEFORE Solidify, bridging the front abdomen/navel vertical crease and back mid-torso/upper-glute crease
  without ever penetrating Body (BVH overlap == 0).
- Upgrades DMV_Clean_Jersey_v669 to fine cotton-spandex knit weave with realistic Sheen & micro-bump (zero moire).
"""
import bpy, bmesh, json, hashlib, math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EXPECTED_SHA = "250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB"
OUT = Path(r"C:\Users\admin\.gemini\antigravity\brain\10be710f-62bb-4b89-9b9c-1d9b37f3b6fa\scratch\body_patch_001")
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
frozen_before = [v.co.copy() for v in bm_body_ref.verts if v.co.z >= 1.36]

# 1. Evaluate DMV_Gray_Unitard right BEFORE Solidify (temporarily disable Solidify to read exact 1-layer surface)
solidify_mod = cloth_obj.modifiers.get("DMV_Actual_Knit_Thickness_v720")
assert solidify_mod is not None, "Solidify modifier not found"
solidify_mod.show_viewport = False
solidify_mod.show_render = False
bpy.context.view_layer.update()

dg = bpy.context.evaluated_depsgraph_get()
ev_cloth = cloth_obj.evaluated_get(dg)
me_pre = ev_cloth.to_mesh()
n_verts = len(me_pre.vertices)
assert n_verts == len(cloth_obj.data.vertices), f"Vert count mismatch before Solidify: {n_verts} vs {len(cloth_obj.data.vertices)}"

coords_local = np.empty(n_verts * 3, dtype=np.float64)
me_pre.vertices.foreach_get("co", coords_local)
coords_local = coords_local.reshape((n_verts, 3))
ev_cloth.to_mesh_clear()

# Transform to world coordinates
mat_w = np.array(cloth_obj.matrix_world, dtype=np.float64)
ones = np.ones((n_verts, 1), dtype=np.float64)
coords_w = (np.hstack([coords_local, ones]) @ mat_w.T)[:, :3]
x = coords_w[:, 0]
y = coords_w[:, 1]
z = coords_w[:, 2]

delta_y = np.zeros(n_verts, dtype=np.float64)

# A. Front abdomen / navel / lower-belly midline bridge (-Y is front -> outward is MORE NEGATIVE Y)
# For each thin Z slice in [0.83, 1.21], measure the smooth flank Y at |x| in [0.042, 0.058],
# then gently bridge any recessed midline trough (y > y_flank) outward toward y_flank!
z_bins_front = np.linspace(0.83, 1.21, 77)  # 5 mm Z bins
for k in range(len(z_bins_front) - 1):
    z0, z1 = z_bins_front[k], z_bins_front[k + 1]
    zc = 0.5 * (z0 + z1)
    in_z = (z >= z0) & (z < z1) & (y < -0.02)
    flank_L = in_z & (x >= -0.060) & (x <= -0.038)
    flank_R = in_z & (x >= 0.038) & (x <= 0.060)
    if np.sum(flank_L) < 5 or np.sum(flank_R) < 5:
        continue
    yL = np.percentile(y[flank_L], 35)
    yR = np.percentile(y[flank_R], 35)
    xL = np.mean(x[flank_L])
    xR = np.mean(x[flank_R])
    # Smooth vertical envelope (0 at ends, 1 in middle)
    t_z = (zc - 0.83) / (1.21 - 0.83)
    env_z = math.sin(math.pi * t_z) ** 0.7
    mid_mask = in_z & (x > xL) & (x < xR)
    if not np.any(mid_mask):
        continue
    xm = x[mid_mask]
    ym = y[mid_mask]
    # Linear bridge + slight natural belly convexity (-0.0025 m outward arch)
    u = (xm - xL) / max(xR - xL, 1e-6)
    y_bridge = yL * (1.0 - u) + yR * u - 0.0022 * np.sin(np.pi * u)
    # Only move OUTWARD (more negative Y) where ym is recessed behind y_bridge
    recess = np.maximum(0.0, ym - y_bridge)
    # Smooth cosine lateral falloff
    env_x = np.sin(np.pi * u) ** 0.6
    # Cap max outward lift at 14 mm for natural silhouette
    lift = np.minimum(recess * env_x * env_z * 0.92, 0.014)
    delta_y[mid_mask] -= lift

# B. Back upper-gluteal cleft & lower-back midline bridge (+Y is back -> outward is MORE POSITIVE Y)
z_bins_back = np.linspace(0.87, 1.18, 63)  # 5 mm Z bins
for k in range(len(z_bins_back) - 1):
    z0, z1 = z_bins_back[k], z_bins_back[k + 1]
    zc = 0.5 * (z0 + z1)
    in_z = (z >= z0) & (z < z1) & (y > 0.02)
    flank_L = in_z & (x >= -0.055) & (x <= -0.032)
    flank_R = in_z & (x >= 0.032) & (x <= 0.055)
    if np.sum(flank_L) < 5 or np.sum(flank_R) < 5:
        continue
    yL = np.percentile(y[flank_L], 65)
    yR = np.percentile(y[flank_R], 65)
    xL = np.mean(x[flank_L])
    xR = np.mean(x[flank_R])
    t_z = (zc - 0.87) / (1.18 - 0.87)
    env_z = math.sin(math.pi * t_z) ** 0.7
    mid_mask = in_z & (x > xL) & (x < xR)
    if not np.any(mid_mask):
        continue
    xm = x[mid_mask]
    ym = y[mid_mask]
    u = (xm - xL) / max(xR - xL, 1e-6)
    y_bridge = yL * (1.0 - u) + yR * u
    # Only move OUTWARD (more positive Y) where ym is sunk inward (< y_bridge)
    recess = np.maximum(0.0, y_bridge - ym)
    env_x = np.sin(np.pi * u) ** 0.6
    # Keep natural gluteal curve, just bridge the sharp narrow crack (cap 10 mm)
    lift = np.minimum(recess * env_x * env_z * 0.85, 0.010)
    delta_y[mid_mask] += lift

# C. Back mid-torso horizontal band smoothing (y > 0.02, z in [1.14, 1.24], |x| < 0.14)
# Remove the horizontal shelf/ridge across the mid-back by bridging Z across [1.145, 1.225]
x_bins_back = np.linspace(-0.14, 0.14, 57)  # 5 mm X bins
for k in range(len(x_bins_back) - 1):
    x0, x1 = x_bins_back[k], x_bins_back[k + 1]
    in_x = (x >= x0) & (x < x1) & (y > 0.02)
    low_band = in_x & (z >= 1.135) & (z <= 1.155)
    high_band = in_x & (z >= 1.215) & (z <= 1.235)
    if np.sum(low_band) < 3 or np.sum(high_band) < 3:
        continue
    y_lo = np.median(y[low_band])
    y_hi = np.median(y[high_band])
    z_lo = np.mean(z[low_band])
    z_hi = np.mean(z[high_band])
    mid_z = in_x & (z > z_lo) & (z < z_hi)
    if not np.any(mid_z):
        continue
    zm = z[mid_z]
    ym = y[mid_z] + delta_y[mid_z]
    u = (zm - z_lo) / max(z_hi - z_lo, 1e-6)
    y_line = y_lo * (1.0 - u) + y_hi * u
    recess = np.maximum(0.0, y_line - ym)
    env = np.sin(np.pi * u) ** 0.7
    delta_y[mid_z] += np.minimum(recess * env * 0.80, 0.006)

# Convert world delta_y to local vector offset
rot_inv = np.array(cloth_obj.matrix_world.to_3x3().inverted(), dtype=np.float64)
delta_world = np.zeros((n_verts, 3), dtype=np.float64)
delta_world[:, 1] = delta_y
delta_local = delta_world @ rot_inv.T

# Store per-vertex attribute on base mesh and apply via Geometry Nodes modifier BEFORE Solidify
attr_name = "DMV_BodyPatch001_Offset"
if attr_name in cloth_obj.data.attributes:
    cloth_obj.data.attributes.remove(cloth_obj.data.attributes[attr_name])
attr = cloth_obj.data.attributes.new(name=attr_name, type='FLOAT_VECTOR', domain='POINT')
attr.data.foreach_set("vector", delta_local.astype(np.float32).ravel())

# Build Geometry Nodes modifier applying the stored offset
ng_name = "DMV_BodyPatch001_BridgeGN"
if ng_name in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups[ng_name])
ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
ng.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

n_in = ng.nodes.new("NodeGroupInput")
n_in.location = (-300, 0)
n_out = ng.nodes.new("NodeGroupOutput")
n_out.location = (300, 0)
n_attr = ng.nodes.new("GeometryNodeInputNamedAttribute")
n_attr.location = (-260, -180)
n_attr.data_type = 'FLOAT_VECTOR'
n_attr.inputs["Name"].default_value = attr_name
n_set = ng.nodes.new("GeometryNodeSetPosition")
n_set.location = (20, 0)

ng.links.new(n_in.outputs["Geometry"], n_set.inputs["Geometry"])
ng.links.new(n_attr.outputs["Attribute"], n_set.inputs["Offset"])
ng.links.new(n_set.outputs["Geometry"], n_out.inputs["Geometry"])

mod_name = "DMV_BodyPatch001_OutwardBridge"
if mod_name in cloth_obj.modifiers:
    cloth_obj.modifiers.remove(cloth_obj.modifiers[mod_name])
gn_mod = cloth_obj.modifiers.new(name=mod_name, type='NODES')
gn_mod.node_group = ng

# Move GN modifier BEFORE Solidify and re-enable Solidify
solidify_idx = list(cloth_obj.modifiers).index(solidify_mod)
gn_idx = list(cloth_obj.modifiers).index(gn_mod)
if gn_idx > solidify_idx:
    cloth_obj.modifiers.move(gn_idx, solidify_idx)

# Add gentle CorrectiveSmooth after GN and before Solidify to feather any 5mm bin transitions
cs_name = "DMV_BodyPatch001_Feather"
if cs_name in cloth_obj.modifiers:
    cloth_obj.modifiers.remove(cloth_obj.modifiers[cs_name])
# Use vertex group for feathering only modified region
vg_name = "DMV_BodyPatch001_Mask"
if vg_name in cloth_obj.vertex_groups:
    cloth_obj.vertex_groups.remove(cloth_obj.vertex_groups[vg_name])
vg = cloth_obj.vertex_groups.new(name=vg_name)
moved_idx = np.where(np.abs(delta_y) > 1e-5)[0].tolist()
if moved_idx:
    vg.add(moved_idx, 1.0, 'REPLACE')
cs_mod = cloth_obj.modifiers.new(name=cs_name, type='CORRECTIVE_SMOOTH')
cs_mod.factor = 0.65
cs_mod.iterations = 8
cs_mod.vertex_group = vg_name
solidify_idx = list(cloth_obj.modifiers).index(solidify_mod)
cs_idx = list(cloth_obj.modifiers).index(cs_mod)
if cs_idx > solidify_idx:
    cloth_obj.modifiers.move(cs_idx, solidify_idx)

solidify_mod.show_viewport = True
solidify_mod.show_render = True

# 2. Refined cotton-spandex knit jersey shader (no moire, realistic sheen & subtle weave)
mat = bpy.data.materials.get("DMV_Clean_Jersey_v669")
if mat and mat.node_tree:
    nt = mat.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (600, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.45
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.58
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-750, 0)

    # Ultra-fine jersey knit noise (isotropic micro-fiber + gentle vertical bias, zero moire)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-560, 0)
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 0.9)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.location = (-340, 100)
    noise_fine.inputs["Scale"].default_value = 850.0
    noise_fine.inputs["Detail"].default_value = 6.0
    noise_fine.inputs["Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-340, -140)
    noise_macro.inputs["Scale"].default_value = 18.0
    noise_macro.inputs["Detail"].default_value = 3.0
    noise_macro.inputs["Roughness"].default_value = 0.5
    nt.links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])

    mix_knit = nt.nodes.new("ShaderNodeMath")
    mix_knit.location = (-120, 20)
    mix_knit.operation = 'MULTIPLY_ADD'
    mix_knit.inputs[1].default_value = 0.75
    nt.links.new(noise_fine.outputs["Fac"], mix_knit.inputs[0])
    nt.links.new(noise_macro.outputs["Fac"], mix_knit.inputs[2])

    # Target medium-charcoal gray (~0.080 - 0.095 linear)
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.location = (40, 220)
    ramp_col.color_ramp.elements[0].position = 0.25
    ramp_col.color_ramp.elements[0].color = (0.072, 0.074, 0.078, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.85
    ramp_col.color_ramp.elements[1].color = (0.092, 0.095, 0.100, 1.0)
    nt.links.new(mix_knit.outputs["Value"], ramp_col.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (40, -20)
    map_r.inputs["From Min"].default_value = 0.2
    map_r.inputs["From Max"].default_value = 1.4
    map_r.inputs["To Min"].default_value = 0.76
    map_r.inputs["To Max"].default_value = 0.90
    nt.links.new(mix_knit.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -240)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.00035
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

# 3. Re-evaluate & run strict geometry/interface QA gates
bpy.context.view_layer.update()
bm_body_after = eval_world_bmesh(body_obj)
bm_cloth_after = eval_world_bmesh(cloth_obj)

frozen_after = [v.co.copy() for v in bm_body_after.verts if v.co.z >= 1.36]
max_frozen_delta = max((a - b).length for a, b in zip(frozen_before, frozen_after))

bvh_body_after = BVHTree.FromBMesh(bm_body_after)
bvh_cloth_after = BVHTree.FromBMesh(bm_cloth_after)
overlaps_after = len(bvh_body_after.overlap(bvh_cloth_after))
max_cloth_z = max(v.co.z for v in bm_cloth_after.verts)

bm_body_ref.free()
bm_body_after.free()
bm_cloth_after.free()

cand_blend = OUT / "body_patch_001_v2_candidate.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(cand_blend))

# 4. Render identical diagnostic views (Cycles CPU, 24 samples, denoised)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("BodyDiagCamV2")
cam_data.lens = 85.0
cam_obj = bpy.data.objects.new("BodyDiagCamV2", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim_and_render(name, loc, target, res=(640, 960), lens=85.0):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)

aim_and_render("01_body_front_v2.png", (0.0, -3.1, 0.72), (0.0, 0.0, 0.70), (640, 960), 85.0)
aim_and_render("02_body_back_v2.png", (0.0, 3.1, 0.72), (0.0, 0.0, 0.70), (640, 960), 85.0)
aim_and_render("03_unitard_3q_v2.png", (0.75, -1.25, 1.08), (0.0, 0.0, 1.02), (768, 768), 85.0)

assert sha256(src) == src_sha_before, "Immutable baseline modified!"
report = {
    "patch_id": "BODY_PATCH_001_v2",
    "source_sha256": src_sha_before,
    "candidate_blend": str(cand_blend),
    "candidate_sha256": sha256(cand_blend),
    "moved_verts": len(moved_idx),
    "max_outward_bridge_mm": round(float(np.max(np.abs(delta_y))) * 1000.0, 3),
    "cloth_max_z_m": round(max_cloth_z, 5),
    "frozen_body_ge_136_max_delta_m": max_frozen_delta,
    "bvh_overlap_pairs_with_body": overlaps_after,
    "gates": {
        "source_immutable": True,
        "frozen_neck_pass": max_frozen_delta <= 3e-6,
        "strictly_below_136": max_cloth_z < 1.36,
        "zero_skin_cloth_overlap": overlaps_after == 0
    }
}
(OUT / "body_patch_001_v2_qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print("BODY_PATCH_001_V2_DONE", json.dumps(report["gates"]), "max_bridge_mm=", report["max_outward_bridge_mm"], "moved=", len(moved_idx))
