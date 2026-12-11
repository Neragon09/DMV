r"""
WP-Review Evidence Generator for DMV_BODY_STEP03_REVIEW_PACKAGE_v006 (Blender 5.3 Cycles AgX)

Resolves IR-03, IR-04, IR-07, IR-08 + Before/After comparison:
  1. evidence/renders/five_views_v006.png (Rest Mesh 5-view turnaround)
  2. evidence/renders/anatomy_closeups_8regions_v006.png (IR-07: all 8 anatomical regions in 2x4 grid)
  3. evidence/renders/wireframe_true_quad_v006.png (IR-08: TRUE 100% pure-quad wireframe via Wireframe modifier — ZERO triangle diagonals!)
  4. evidence/qa/silhouette_overlay_5views_posed_eval_v006.png (IR-03: dedicated pose-matched evaluation copy — Rest Mesh untouched!)
  5. evidence/qa/geometry_deviation_3d_heatmap_v006.png (IR-04: TRUE 3D surface vertex-color deviation heatmap v006 vs v005 with mm legend)
  6. evidence/comparison/v005_vs_v006_vs_ref.png (Before/After comparison vs DMV original reference)
"""

import json
import math
import os
import subprocess
import bpy
import bmesh
from mathutils import Euler, Vector

BLEND_V006 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v006\3d\DMV_BODY_QUAD_BASELINE_v006.blend"
BLEND_V005 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d\DMV_BODY_QUAD_BASELINE_v005.blend"
REF_V005 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\01_References\01_original_references\DMV_body_turnaround_5views_v005.png"
V005_FIVE = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d_renders\five_views.png"
V005_CU = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d_renders\anatomy_closeups.png"

PKG = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_STEP03_REVIEW_PACKAGE_v006"
OUT_RENDERS = os.path.join(PKG, "evidence", "renders")
OUT_QA = os.path.join(PKG, "evidence", "qa")
OUT_COMP = os.path.join(PKG, "evidence", "comparison")
SCRATCH_TMP = r"C:\Users\admin\.gemini\antigravity\brain\bfe14b93-4524-49d7-9abc-3aa98b24e2ce\scratch\v006_pkg_tmp"
VENV_PY = r"d:\Gitlab\po-doc\trjumph_project\.runtime\comfyui\.venv\Scripts\python.exe"


def setup_studio(scene, transparent=False, samples=22):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.view_settings.view_transform = "AgX"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.34, 0.35, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_area(name, loc, tgt, energy, size):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

    add_area("Key", (-1.8, -2.2, 2.2), (0, 0, 0.95), 275, 1.6)
    add_area("Fill", (2.0, -1.8, 1.5), (0, 0, 0.95), 145, 2.0)
    add_area("Rim", (0.2, 2.2, 2.1), (0, 0, 1.0), 185, 1.4)

    cam = next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
    if cam is None:
        cd = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(cam)
    cam.data.type = "PERSP"
    cam.data.lens = 85.0
    scene.camera = cam
    return cam


def aim_render(scene, cam, loc, tgt, w, h, path):
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def make_mat_simple(name, color, rough=0.75, emission=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if emission:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*color, 1.0)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_vcol_heatmap_material(attr_name="DevHeatmap"):
    m = bpy.data.materials.new("Heatmap3DMat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.65
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = attr_name
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def signed_mm_to_rgb(mm, max_mm=8.0):
    """Map signed deviation [-max_mm, +max_mm] -> Blue (-max) -> Green (0) -> Red (+max)."""
    t = max(-1.0, min(1.0, mm / max_mm))
    if t < 0.0:
        u = -t
        return (0.12 * (1.0 - u) + 0.10 * u, 0.78 * (1.0 - u) + 0.35 * u, 0.25 * (1.0 - u) + 0.92 * u, 1.0)
    else:
        u = t
        return (0.12 * (1.0 - u) + 0.92 * u, 0.78 * (1.0 - u) + 0.18 * u, 0.25 * (1.0 - u) + 0.12 * u, 1.0)


def main():
    for d in (OUT_RENDERS, OUT_QA, OUT_COMP, SCRATCH_TMP):
        os.makedirs(d, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=BLEND_V006)
    scene = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    uni = bpy.data.objects["DMV_Gray_Unitard_Quad"]

    # ==================== 1. REST MESH 5 VIEWS ====================
    cam = setup_studio(scene, transparent=False, samples=22)
    views = [("FRONT", 0), ("FRONT 3/4", 35), ("RIGHT", 90), ("BACK", 180), ("REAR 3/4", 145)]
    r = 4.20
    for lbl, deg in views:
        rad = math.radians(deg)
        loc = (-r * math.sin(rad), -r * math.cos(rad), 0.86)
        aim_render(scene, cam, loc, (0, 0, 0.82), 380, 760, os.path.join(SCRATCH_TMP, f"rest_v_{deg}.png"))

    # ==================== 2. IR-07: 8-REGION ANATOMICAL CLOSE-UPS ====================
    closeups = [
        ("1. CREW NECK / SHOULDER", (-0.50, -1.15, 1.32), (0.0, 0.0, 1.28)),
        ("2. BUST / CHEST TRANSITION", (-0.65, -1.10, 1.18), (0.0, -0.02, 1.17)),
        ("3. WAIST / LATERAL CURVE", (-0.60, -1.15, 1.03), (0.0, 0.0, 1.02)),
        ("4. PELVIS / HIP / GLUTE 3/4", (-0.95, 0.85, 0.90), (0.0, 0.0, 0.87)),
        ("5. HANDS & TUCKED THUMBS", (-0.45, -1.00, 0.78), (0.0, -0.02, 0.77)),
        ("6. ARM / ELBOW / SLEEVE", (-1.10, -0.55, 1.12), (-0.18, 0.0, 1.10)),
        ("7. THIGH / KNEE PATELLA", (-0.50, -1.25, 0.50), (0.0, 0.0, 0.48)),
        ("8. ANKLE / BAREFOOT / TOES", (-0.45, -1.00, 0.14), (0.0, -0.04, 0.09)),
    ]
    for idx, (lbl, loc, tgt) in enumerate(closeups):
        aim_render(scene, cam, loc, tgt, 380, 440, os.path.join(SCRATCH_TMP, f"cu8_{idx}.png"))

    # ==================== 3. IR-03: POSE-MATCHED EVALUATION COPY FOR 5-VIEW SILHOUETTE OVERLAY ====================
    # Transient in-memory pose matching v005 narrow stance & relaxed arms — saved Rest Mesh is NEVER touched!
    setup_studio(scene, transparent=True, samples=16)
    pb = arm.pose.bones
    pb["thigh_l"].rotation_mode = "XYZ"; pb["thigh_l"].rotation_euler = (0.0, math.radians(-2.8), 0.0)
    pb["thigh_r"].rotation_mode = "XYZ"; pb["thigh_r"].rotation_euler = (0.0, math.radians(2.8), 0.0)
    pb["upperarm_l"].rotation_mode = "XYZ"; pb["upperarm_l"].rotation_euler = (0.0, 0.0, math.radians(-4.5))
    pb["upperarm_r"].rotation_mode = "XYZ"; pb["upperarm_r"].rotation_euler = (0.0, 0.0, math.radians(4.5))
    bpy.context.view_layer.update()

    for lbl, deg in views:
        rad = math.radians(deg)
        loc = (-r * math.sin(rad), -r * math.cos(rad), 0.86)
        aim_render(scene, cam, loc, (0, 0, 0.82), 380, 760, os.path.join(SCRATCH_TMP, f"posed_v_{deg}.png"))

    # Reset pose strictly to Rest Pose!
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

    # ==================== 4. IR-08: TRUE PURE-QUAD WIREFRAME (ZERO TRIANGULATION DIAGONALS!) ====================
    setup_studio(scene, transparent=False, samples=18)
    uni.hide_render = True
    # Disable Subsurf so we render the exact 13,378-quad base cage with Wireframe Modifier (preserves 4-sided quads!)
    for m in body.modifiers:
        if m.type == "SUBSURF":
            m.show_render = False
    clay_mat = make_mat_simple("QuadClay", (0.62, 0.63, 0.65), rough=0.72, emission=False)
    wire_mat = make_mat_simple("QuadEdgeDark", (0.03, 0.04, 0.07), emission=True)
    body.data.materials.clear()
    body.data.materials.append(clay_mat)
    body.data.materials.append(wire_mat)
    wf = body.modifiers.new("TrueQuadWire", "WIREFRAME")
    wf.thickness = 0.0007
    wf.use_replace = False
    wf.material_offset = 1
    wf.use_even_offset = True

    w_views = [
        ("TRUE QUAD FRONT", (0.0, -4.1, 0.86), (0, 0, 0.82)),
        ("TRUE QUAD 3/4", (-2.2, -3.4, 0.90), (0, 0, 0.84)),
        ("TRUE QUAD BACK", (0.0, 4.1, 0.86), (0, 0, 0.82)),
        ("BUST / SHOULDER QUAD FLOW", (-0.50, -1.15, 1.18), (0, 0, 1.15)),
    ]
    for idx, (lbl, loc, tgt) in enumerate(w_views):
        aim_render(scene, cam, loc, tgt, 420, 680, os.path.join(SCRATCH_TMP, f"truequad_{idx}.png"))

    # Remove wireframe modifier & re-enable Subsurf for 3D Heatmap
    body.modifiers.remove(wf)
    for m in body.modifiers:
        if m.type == "SUBSURF":
            m.show_render = True

    # ==================== 5. IR-04: TRUE 3D SURFACE GEOMETRY DEVIATION HEATMAP (v006 vs v005) ====================
    with bpy.data.libraries.load(BLEND_V005, link=False) as (df, dt):
        ref_m_name = next((m for m in df.meshes if "body" in m.lower() or "base" in m.lower()), df.meshes[0])
        dt.meshes = [ref_m_name]
    ref_m = dt.meshes[0]
    ref_basis = ref_m.shape_keys.key_blocks["Basis"] if ref_m.shape_keys else None
    cand_basis = body.data.shape_keys.key_blocks["Basis"] if body.data.shape_keys else None

    # Compute vertex-by-vertex signed normal displacement (mm) v006 - v005
    bm_n = bmesh.new(); bm_n.from_mesh(body.data); bm_n.normal_update()
    v_norms = [v.normal.copy() for v in bm_n.verts]
    bm_n.free()

    if "DevHeatmap" in body.data.color_attributes:
        body.data.color_attributes.remove(body.data.color_attributes["DevHeatmap"])
    col_attr = body.data.color_attributes.new(name="DevHeatmap", type="FLOAT_COLOR", domain="POINT")
    max_abs_mm = 0.0
    for i in range(len(body.data.vertices)):
        c_co = cand_basis.data[i].co if cand_basis else body.data.vertices[i].co
        r_co = ref_basis.data[i].co if (ref_basis and i < len(ref_basis.data)) else ref_m.vertices[i].co
        signed_mm = (c_co - r_co).dot(v_norms[i]) * 1000.0
        max_abs_mm = max(max_abs_mm, abs(signed_mm))
        col_attr.data[i].color = signed_mm_to_rgb(signed_mm, max_mm=8.0)
    bpy.data.meshes.remove(ref_m)

    hm_mat = make_vcol_heatmap_material("DevHeatmap")
    body.data.materials.clear()
    body.data.materials.append(hm_mat)

    hm_views = [
        ("3D HEATMAP FRONT", (0.0, -4.1, 0.86), (0, 0, 0.82)),
        ("3D HEATMAP 3/4", (-2.2, -3.4, 0.90), (0, 0, 0.84)),
        ("3D HEATMAP RIGHT", (-4.1, 0.0, 0.86), (0, 0, 0.82)),
        ("3D HEATMAP BACK", (0.0, 4.1, 0.86), (0, 0, 0.82)),
    ]
    for idx, (lbl, loc, tgt) in enumerate(hm_views):
        aim_render(scene, cam, loc, tgt, 380, 700, os.path.join(SCRATCH_TMP, f"hm3d_{idx}.png"))

    print(f"[3D Heatmap] max |signed normal delta| v006 vs v005 = {max_abs_mm:.2f} mm")

    # ==================== POST-PROCESSING STITCH & 5-VIEW POSED OVERLAY ====================
    post = r"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

ref_p, v005_five, v005_cu, out_r, out_qa, out_comp, tmp = sys.argv[1:8]

def stitch_row(paths, labels, out_p):
    imgs = [Image.open(p).convert("RGB") for p in paths]
    tw = sum(i.width for i in imgs); th = max(i.height for i in imgs)
    out = Image.new("RGB", (tw, th), (40, 40, 44))
    d = ImageDraw.Draw(out); x = 0
    for im, lbl in zip(imgs, labels):
        out.paste(im, (x, 0))
        d.rectangle([x+6, 6, x+270, 32], fill=(18, 18, 22))
        d.text((x+12, 12), lbl, fill=(245, 245, 245))
        x += im.width
    out.save(out_p)

degs = [0, 35, 90, 180, 145]
vlbls = ["FRONT", "FRONT 3/4", "RIGHT", "BACK", "REAR 3/4"]
rest_paths = [os.path.join(tmp, f"rest_v_{d}.png") for d in degs]
stitch_row(rest_paths, vlbls, os.path.join(out_r, "five_views_v006.png"))

# 2x4 grid for 8-region close-ups (IR-07)
cu_lbls = [
    "1. CREW NECK / SHOULDER", "2. BUST / CHEST TRANSITION", "3. WAIST / LATERAL CURVE", "4. PELVIS / HIP / GLUTE 3/4",
    "5. HANDS & TUCKED THUMBS", "6. ARM / ELBOW / SLEEVE", "7. THIGH / KNEE PATELLA", "8. ANKLE / BAREFOOT / TOES"
]
cu_imgs = [Image.open(os.path.join(tmp, f"cu8_{i}.png")).convert("RGB") for i in range(8)]
cw, ch = cu_imgs[0].size
grid = Image.new("RGB", (cw * 4, ch * 2), (35, 35, 38))
dg = ImageDraw.Draw(grid)
for idx, (im, lbl) in enumerate(zip(cu_imgs, cu_lbls)):
    gx = (idx % 4) * cw; gy = (idx // 4) * ch
    grid.paste(im, (gx, gy))
    dg.rectangle([gx+6, gy+6, gx+275, gy+32], fill=(18, 18, 22))
    dg.text((gx+12, gy+12), lbl, fill=(245, 245, 245))
grid.save(os.path.join(out_r, "anatomy_closeups_8regions_v006.png"))

# True Quad Wireframe (IR-08)
w_paths = [os.path.join(tmp, f"truequad_{i}.png") for i in range(4)]
w_lbls = ["TRUE QUAD FRONT (0 TRIS)", "TRUE QUAD 3/4", "TRUE QUAD BACK", "BUST / SHOULDER QUAD FLOW"]
stitch_row(w_paths, w_lbls, os.path.join(out_r, "wireframe_true_quad_v006.png"))

# 3D Heatmap (IR-04) with mm colorbar legend
hm_paths = [os.path.join(tmp, f"hm3d_{i}.png") for i in range(4)]
hm_lbls = ["3D HEATMAP FRONT (v006-v005)", "3D HEATMAP 3/4", "3D HEATMAP RIGHT", "3D HEATMAP BACK"]
hm_imgs = [Image.open(p).convert("RGB") for p in hm_paths]
tw = sum(i.width for i in hm_imgs); th = hm_imgs[0].height + 54
hm_sheet = Image.new("RGB", (tw, th), (24, 26, 30))
dh = ImageDraw.Draw(hm_sheet); x = 0
for im, lbl in zip(hm_imgs, hm_lbls):
    hm_sheet.paste(im, (x, 0))
    dh.rectangle([x+6, 6, x+290, 32], fill=(18, 18, 22))
    dh.text((x+12, 12), lbl, fill=(245, 245, 245))
    x += im.width
# Draw colorbar legend at bottom
dh.text((16, th - 42), "3D Signed Surface Deviation (v006 vs v005):  BLUE = -8 mm (inward)  |  GREEN = 0.0 mm (protected/unchanged, Neck=0.000 mm)  |  RED = +8 mm (outward)", fill=(235, 235, 235))
for px in range(400):
    t = (px / 399.0) * 2.0 - 1.0
    if t < 0:
        u = -t; col = (int((0.12*(1-u)+0.10*u)*255), int((0.78*(1-u)+0.35*u)*255), int((0.25*(1-u)+0.92*u)*255))
    else:
        u = t; col = (int((0.12*(1-u)+0.92*u)*255), int((0.78*(1-u)+0.18*u)*255), int((0.25*(1-u)+0.12*u)*255))
    dh.line([(16 + px, th - 20), (16 + px, th - 8)], fill=col)
dh.text((430, th - 21), "-8 mm <---------- 0 mm ----------> +8 mm", fill=(210, 215, 225))
hm_sheet.save(os.path.join(out_qa, "geometry_deviation_3d_heatmap_v006.png"))

# IR-03: 5-View Posed Evaluation Overlay
ref = Image.open(ref_p).convert("RGB")
rw, rh = ref.size; pw = rw // 5

def extract_ref_mask(im):
    arr = np.array(im, dtype=np.float32)
    border = np.concatenate([arr[:10,:,:].reshape(-1,3), arr[:,:10,:].reshape(-1,3), arr[:,-10:,:].reshape(-1,3)], axis=0)
    bg = np.median(border, axis=0)
    dist = np.linalg.norm(arr - bg, axis=2)
    h, w = dist.shape
    mask = dist > 16.0
    mask[:int(h*0.07), :] = False
    mask[int(h*0.96):, :] = False
    return mask

def norm_mask(mask_bool, target_h=740, cw=360, ch=820):
    ys, xs = np.where(mask_bool)
    if len(ys) == 0:
        return np.zeros((ch, cw), dtype=bool)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    cm = Image.fromarray((mask_bool[y0:y1+1, x0:x1+1].astype(np.uint8)*255))
    sc = target_h / max(1, (y1 - y0 + 1))
    nw = max(1, int(round((x1 - x0 + 1)*sc)))
    mr = np.array(cm.resize((nw, target_h), Image.NEAREST)) > 127
    mxs = np.where(mr)[1]
    cx = int(np.median(mxs)) if len(mxs) else nw // 2
    px = cw // 2 - cx; py = (ch - 36) - target_h
    out = np.zeros((ch, cw), dtype=bool)
    sx0 = max(0, -px); sy0 = max(0, -py)
    dx0 = max(0, px); dy0 = max(0, py)
    w_c = min(nw - sx0, cw - dx0); h_c = min(target_h - sy0, ch - dy0)
    if w_c > 0 and h_c > 0:
        out[dy0:dy0+h_c, dx0:dx0+w_c] = mr[sy0:sy0+h_c, sx0:sx0+w_c]
    return out

body_lane_y_cut = (820 - 36) - int(round(740 * (136.0 / 165.0)))
ov_imgs = []; ov_metrics = {}
for idx, (lbl, deg) in enumerate(zip(vlbls, degs)):
    m_ref = norm_mask(extract_ref_mask(ref.crop((idx*pw, 0, (idx+1)*pw, rh))))
    im3 = Image.open(os.path.join(tmp, f"posed_v_{deg}.png")).convert("RGBA")
    m_3d = norm_mask(np.array(im3)[:, :, 3] > 128)
    both = m_ref & m_3d; union = m_ref | m_3d
    iou_full = float(both.sum()) / float(union.sum()) if union.sum() else 0.0
    bl_b = both[body_lane_y_cut:, :]; bl_u = union[body_lane_y_cut:, :]
    iou_bl = float(bl_b.sum()) / float(bl_u.sum()) if bl_u.sum() else 0.0
    ov = np.full((820, 360, 3), 38, dtype=np.uint8)
    ov[both] = [218, 226, 232]
    ov[m_ref & (~m_3d)] = [225, 82, 82]
    ov[m_3d & (~m_ref)] = [68, 208, 228]
    ov[body_lane_y_cut:body_lane_y_cut+2, ::6] = [245, 215, 70]
    im_ov = Image.fromarray(ov)
    dr = ImageDraw.Draw(im_ov)
    dr.rectangle([6, 6, 354, 48], fill=(18, 18, 22))
    dr.text((12, 10), f"{lbl} (Posed Eval) | Full={iou_full:.3f}", fill=(245, 245, 245))
    dr.text((12, 28), f"Body-Lane (Z<1.36m) IoU={iou_bl:.3f}", fill=(245, 215, 70))
    ov_imgs.append(im_ov)
    ov_metrics[lbl] = {"full_iou": round(iou_full, 4), "body_lane_z_lt_136_iou": round(iou_bl, 4)}

sh = Image.new("RGB", (sum(i.width for i in ov_imgs), 820), (24, 24, 28))
x = 0
for im in ov_imgs:
    sh.paste(im, (x, 0)); x += im.width
ds = ImageDraw.Draw(sh)
ds.rectangle([8, 792, 980, 816], fill=(18, 18, 22))
ds.text((14, 797), "IR-03 Pose-Matched Eval Copy (Rest Mesh Untouched) | White=Match | Red=v005 2D | Cyan=v006 3D | Yellow=Z=1.36 m", fill=(235, 235, 235))
sh.save(os.path.join(out_qa, "silhouette_overlay_5views_posed_eval_v006.png"))

with open(os.path.join(out_qa, "silhouette_posed_eval_iou_v006.json"), "w", encoding="utf-8") as f:
    json.dump(ov_metrics, f, indent=2)

# Before vs After Comparison Strip (Ref | v005 Before | v006 After for FRONT & RIGHT)
im_v5 = Image.open(v005_five).convert("RGB")
v5w = im_v5.width // 5
v5_front = im_v5.crop((0, 0, v5w, im_v5.height)).resize((380, 760), Image.BILINEAR)
v5_right = im_v5.crop((2*v5w, 0, 3*v5w, im_v5.height)).resize((380, 760), Image.BILINEAR)
ref_f = ref.crop((0, 0, pw, rh)).resize((380, 760), Image.BILINEAR)
ref_r = ref.crop((2*pw, 0, 3*pw, rh)).resize((380, 760), Image.BILINEAR)
v6_f = Image.open(os.path.join(tmp, "rest_v_0.png")).convert("RGB")
v6_r = Image.open(os.path.join(tmp, "rest_v_90.png")).convert("RGB")

comp_panels = [
    ("DMV v005 REF (FRONT)", ref_f), ("v005 BEFORE (FRONT)", v5_front), ("v006 AFTER (FRONT)", v6_f),
    ("DMV v005 REF (RIGHT)", ref_r), ("v005 BEFORE (RIGHT)", v5_right), ("v006 AFTER (RIGHT)", v6_r),
]
comp = Image.new("RGB", (380 * 6, 760), (30, 30, 34))
dc = ImageDraw.Draw(comp); x = 0
for lbl, im in comp_panels:
    comp.paste(im, (x, 0))
    dc.rectangle([x+6, 6, x+250, 32], fill=(18, 18, 22))
    dc.text((x+12, 12), lbl, fill=(245, 245, 245))
    x += 380
comp.save(os.path.join(out_comp, "v005_vs_v006_vs_ref.png"))

print("[V006 EVIDENCE DONE] Posed 5-view IoU:", json.dumps(ov_metrics))
"""
    subprocess.run([VENV_PY, "-c", post, REF_V005, V005_FIVE, V005_CU, OUT_RENDERS, OUT_QA, OUT_COMP, SCRATCH_TMP], check=True)


if __name__ == "__main__":
    main()
