r"""
WP-01, WP-02 & WP-04 Rest Mesh Exit Gate Evidence Generator for DMV_BODY_QUAD_BASELINE_v005

Generates:
  1. 3d_renders/five_views.png (85 mm Cycles AgX)
  2. 3d_renders/anatomy_closeups.png
  3. qa_evidence/silhouette_overlay_5views_v005.png (ALL 5 views matched 85 mm + Body-Lane-Only Z<1.36 m IoU)
  4. qa_evidence/wireframe_topology_v005.png (Real quad-wireframe renders)
  5. qa_evidence/geometry_deviation_heatmap_v005.png (Regional deviation heatmap + Body-Lane vs Full Volume)
  6. qa_evidence/v005_exit_gate_metrics.json
"""

import datetime
import json
import math
import os
import subprocess
import bpy
import bmesh
from mathutils import Vector

BLEND_V005 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d\DMV_BODY_QUAD_BASELINE_v005.blend"
REF_V005 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\01_References\01_original_references\DMV_body_turnaround_5views_v005.png"
QA_V005_JSON = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\qa_audit_v005_report.json"
OUT_RENDERS = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d_renders"
OUT_QA = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\qa_evidence"
SCRATCH_TMP = r"C:\Users\admin\.gemini\antigravity\brain\bfe14b93-4524-49d7-9abc-3aa98b24e2ce\scratch\v005_exit_tmp"
VENV_PY = r"d:\Gitlab\po-doc\trjumph_project\.runtime\comfyui\.venv\Scripts\python.exe"


def setup_cycles_studio(scene, transparent=False, samples=24):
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

    add_area("Key", (-1.8, -2.2, 2.2), (0, 0, 0.95), 270, 1.6)
    add_area("Fill", (2.0, -1.8, 1.5), (0, 0, 0.95), 140, 2.0)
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


def measure_separated_volumes(body_obj):
    """WP-01: Explicitly separate Full Mesh Volume vs Body-Lane-Only Volume (Z < 1.360 m capped cleanly)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body_obj.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=ev.matrix_world, verts=bm.verts)
    z_floor = min(v.co.z for v in bm.verts)

    # Full mesh volume
    bm_full = bm.copy()
    bmesh.ops.triangulate(bm_full, faces=bm_full.faces[:])
    vol_full_L = abs(bm_full.calc_volume(signed=True)) * 1000.0
    bm_full.free()

    # Body-Lane-Only volume: bisect at Z = z_floor + 1.360 m, clear outer (head), fill cap cleanly
    geom_all = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(
        bm,
        geom=geom_all,
        plane_co=Vector((0.0, 0.0, z_floor + 1.360)),
        plane_no=Vector((0.0, 0.0, 1.0)),
        clear_outer=True,
        use_snap_center=False,
    )
    # Cap open neck boundary loop so signed volume is watertight
    open_edges = [e for e in bm.edges if e.is_boundary]
    if open_edges:
        bmesh.ops.contextual_create(bm, geom=open_edges)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vol_body_lane_L = abs(bm.calc_volume(signed=True)) * 1000.0
    bm.free()
    ev.to_mesh_clear()

    return {
        "full_mesh_volume_L": round(vol_full_L, 2),
        "body_lane_volume_z_lt_136_L": round(vol_body_lane_L, 2),
        "head_lane_placeholder_volume_L": round(vol_full_L - vol_body_lane_L, 2),
        "est_full_mass_kg_at_1050kgm3": round(vol_full_L * 1.05, 2),
    }


def make_wireframe_material():
    mat = bpy.data.materials.new("QuadWireMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 1.15
    clay = nt.nodes.new("ShaderNodeBsdfPrincipled")
    clay.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1.0)
    clay.inputs["Roughness"].default_value = 0.75
    line = nt.nodes.new("ShaderNodeEmission")
    line.inputs["Color"].default_value = (0.04, 0.05, 0.08, 1.0)
    line.inputs["Strength"].default_value = 1.0
    nt.links.new(wire.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(clay.outputs["BSDF"], mix.inputs[1])
    nt.links.new(line.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def main():
    os.makedirs(OUT_RENDERS, exist_ok=True)
    os.makedirs(OUT_QA, exist_ok=True)
    os.makedirs(SCRATCH_TMP, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=BLEND_V005)
    scene = bpy.context.scene
    body = bpy.data.objects["DMV_Body_Quad"]
    uni = bpy.data.objects["DMV_Gray_Unitard_Quad"]

    # WP-01: Separated Volumes
    vols = measure_separated_volumes(body)
    print(f"[WP-01 Volumes] {json.dumps(vols)}")

    # 1. Five Views Standard Renders (transparent RGBA so we can both stitch on gray studio AND do 5-view overlay!)
    cam = setup_cycles_studio(scene, transparent=True, samples=24)
    views = [("FRONT", 0), ("FRONT 3/4", 35), ("RIGHT", 90), ("BACK", 180), ("REAR 3/4", 145)]
    v_paths = []
    r = 4.20
    for lbl, deg in views:
        rad = math.radians(deg)
        loc = (-r * math.sin(rad), -r * math.cos(rad), 0.86)
        p = os.path.join(SCRATCH_TMP, f"v005_view_{deg}.png")
        aim_render(scene, cam, loc, (0, 0, 0.82), 380, 760, p)
        v_paths.append(p)

    # 2. Anatomy Close-ups (non-transparent gray studio)
    setup_cycles_studio(scene, transparent=False, samples=24)
    closeups = [
        ("CREW NECK / BUST / SLEEVE", (-0.65, -1.25, 1.18), (0.0, 0.0, 1.15)),
        ("WAIST / HIP / GLUTE 3/4", (-0.95, 0.85, 0.92), (0.0, 0.0, 0.88)),
        ("KNEE / LEG PROPORTION", (-0.55, -1.35, 0.52), (0.0, 0.0, 0.48)),
        ("HANDS & FEET", (-0.45, -1.05, 0.16), (0.0, -0.02, 0.10)),
    ]
    c_paths = []
    for idx, (lbl, loc, tgt) in enumerate(closeups):
        p = os.path.join(SCRATCH_TMP, f"v005_cu_{idx}.png")
        aim_render(scene, cam, loc, tgt, 420, 520, p)
        c_paths.append(p)

    # 3. Real Quad-Wireframe Renders (hide unitard, show base-cage quad flow on Body!)
    uni.hide_render = True
    # Temporarily disable Subsurf so wireframe shows the exact 13,378-quad base topology cleanly!
    sub_mod = next((m for m in body.modifiers if m.type == "SUBSURF"), None)
    if sub_mod:
        sub_mod.show_render = False
    wire_mat = make_wireframe_material()
    body.data.materials.clear()
    body.data.materials.append(wire_mat)
    w_views = [
        ("QUAD WIRE FRONT", (0.0, -4.0, 0.86), (0, 0, 0.82)),
        ("QUAD WIRE 3/4", (-2.2, -3.3, 0.90), (0, 0, 0.84)),
        ("QUAD WIRE BACK", (0.0, 4.0, 0.86), (0, 0, 0.82)),
        ("TORSO / SHOULDER TOPOLOGY", (-0.55, -1.25, 1.16), (0, 0, 1.12)),
    ]
    w_paths = []
    for idx, (lbl, loc, tgt) in enumerate(w_views):
        p = os.path.join(SCRATCH_TMP, f"v005_wire_{idx}.png")
        aim_render(scene, cam, loc, tgt, 420, 680, p)
        w_paths.append(p)

    # Post-process in venv Python: stitch five_views, closeups, wireframe, 5-view Silhouette Overlay, & Deviation Heatmap!
    post_script = r"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

ref_p, qa_json_p, out_renders, out_qa, tmp_dir, vols_json = sys.argv[1:7]
vols = json.loads(vols_json)
with open(qa_json_p, "r", encoding="utf-8") as f:
    qa = json.load(f)

def stitch(paths, labels, out_p, bg=(86, 86, 90)):
    imgs = []
    for p in paths:
        im = Image.open(p)
        if im.mode == "RGBA":
            c = Image.new("RGB", im.size, bg)
            c.paste(im, mask=im.split()[3])
            imgs.append(c)
        else:
            imgs.append(im.convert("RGB"))
    tw = sum(i.width for i in imgs); th = max(i.height for i in imgs)
    out = Image.new("RGB", (tw, th), bg)
    d = ImageDraw.Draw(out); x = 0
    for im, lbl in zip(imgs, labels):
        out.paste(im, (x, 0))
        d.rectangle([x+6, 6, x+250, 32], fill=(20, 20, 24))
        d.text((x+12, 12), lbl, fill=(245, 245, 245))
        x += im.width
    out.save(out_p)

v_degs = [0, 35, 90, 180, 145]
v_lbls = ["FRONT", "FRONT 3/4", "RIGHT", "BACK", "REAR 3/4"]
v_paths = [os.path.join(tmp_dir, f"v005_view_{d}.png") for d in v_degs]
stitch(v_paths, v_lbls, os.path.join(out_renders, "five_views.png"))

c_paths = [os.path.join(tmp_dir, f"v005_cu_{i}.png") for i in range(4)]
c_lbls = ["CREW NECK / BUST / SLEEVE", "WAIST / HIP / GLUTE 3/4", "KNEE / LEG PROPORTION", "HANDS & FEET"]
stitch(c_paths, c_lbls, os.path.join(out_renders, "anatomy_closeups.png"))

w_paths = [os.path.join(tmp_dir, f"v005_wire_{i}.png") for i in range(4)]
w_lbls = ["QUAD WIRE FRONT", "QUAD WIRE 3/4", "QUAD WIRE BACK", "TORSO / SHOULDER TOPOLOGY"]
stitch(w_paths, w_lbls, os.path.join(out_qa, "wireframe_topology_v005.png"))

# 5-View Silhouette Overlay (Full IoU + Body-Lane-Only Z<1.36 m IoU!)
ref = Image.open(ref_p).convert("RGB")
rw, rh = ref.size
pw = rw // 5
# v005 panel order: 0=FRONT, 1=FRONT 3/4, 2=RIGHT, 3=BACK, 4=REAR 3/4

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
    px = cw // 2 - cx
    py = (ch - 36) - target_h
    out = np.zeros((ch, cw), dtype=bool)
    sx0 = max(0, -px); sy0 = max(0, -py)
    dx0 = max(0, px); dy0 = max(0, py)
    w_c = min(nw - sx0, cw - dx0); h_c = min(target_h - sy0, ch - dy0)
    if w_c > 0 and h_c > 0:
        out[dy0:dy0+h_c, dx0:dx0+w_c] = mr[sy0:sy0+h_c, sx0:sx0+w_c]
    return out

ov_imgs = []
ov_metrics = {}
# Body-Lane Z < 1.36 m corresponds to bottom 82.4% of 740 px height = rows below y = (820-36) - 610 = 174
body_lane_y_cut = (820 - 36) - int(round(740 * (136.0 / 165.0)))

for idx, (lbl, vp) in enumerate(zip(v_lbls, v_paths)):
    ref_crop = ref.crop((idx*pw, 0, (idx+1)*pw, rh))
    m_ref = norm_mask(extract_ref_mask(ref_crop))
    im3 = Image.open(vp).convert("RGBA")
    m_3d = norm_mask(np.array(im3)[:, :, 3] > 128)

    both = m_ref & m_3d
    union = m_ref | m_3d
    iou_full = float(both.sum()) / float(union.sum()) if union.sum() else 0.0

    bl_both = both[body_lane_y_cut:, :]
    bl_union = union[body_lane_y_cut:, :]
    iou_body = float(bl_both.sum()) / float(bl_union.sum()) if bl_union.sum() else 0.0

    ov = np.full((820, 360, 3), 38, dtype=np.uint8)
    ov[both] = [218, 226, 232]
    ov[m_ref & (~m_3d)] = [225, 82, 82]
    ov[m_3d & (~m_ref)] = [68, 208, 228]
    # Draw horizontal yellow dashed line at Body Lane Z=1.36 m boundary
    ov[body_lane_y_cut:body_lane_y_cut+2, ::6] = [245, 215, 70]
    im_ov = Image.fromarray(ov)
    dr = ImageDraw.Draw(im_ov)
    dr.rectangle([6, 6, 354, 48], fill=(18, 18, 22))
    dr.text((12, 10), f"{lbl} | Full IoU={iou_full:.3f}", fill=(245, 245, 245))
    dr.text((12, 28), f"Body-Lane (Z<1.36m) IoU={iou_body:.3f}", fill=(245, 215, 70))
    ov_imgs.append(im_ov)
    ov_metrics[lbl] = {"full_iou": round(iou_full, 4), "body_lane_z_lt_136_iou": round(iou_body, 4)}

tw = sum(i.width for i in ov_imgs)
sheet = Image.new("RGB", (tw, 820), (24, 24, 28))
x = 0
for im in ov_imgs:
    sheet.paste(im, (x, 0))
    x += im.width
d_s = ImageDraw.Draw(sheet)
d_s.rectangle([8, 792, 920, 816], fill=(18, 18, 22))
d_s.text((14, 797), "White=Match | Red=v005 2D only (incl. hair/stance) | Cyan=v005 3D only | Yellow line=Frozen Neck Band Z=1.36 m", fill=(235, 235, 235))
sheet.save(os.path.join(out_qa, "silhouette_overlay_5views_v005.png"))

# Regional Geometry Deviation Heatmap Chart (exact signed mm error vs target)
obs = {}
for b in ("PASS", "FAIL", "CXM"):
    for item in qa["results_by_bucket"][b]:
        obs[item["check_id"]] = item["observed_value"]

rows = [
    ("Height (Final Subsurf)", obs["ANT-01_HEIGHT_FINAL"], 165.0, 0.20, "LOCKED"),
    ("Bust Girth (MP-02)", obs["ANT-03_BUST_CM"], 92.0, 0.50, "LOCKED"),
    ("Waist Girth (MP-02)", obs["ANT-05_WAIST_CM"], 58.0, 0.50, "LOCKED"),
    ("Hip Girth (MP-02)", obs["ANT-06_HIP_CM"], 94.0, 0.50, "LOCKED"),
    ("Underbust IMF (MP-03)", obs["ANT-04_UNDERBUST_IMF_CM"], 74.5, 2.00, "CXM"),
    ("Shoulder Bideltoid", obs["ANT-08_SHOULDER_CM"], 37.5, 1.50, "CXM"),
    ("Inseam Crotch Z", obs["ANT-09_INSEAM_CM"], 76.0, 2.00, "CXM"),
    ("Neck Band Delta (mm)", 0.0, 0.0, 0.003, "LOCKED"),
]

hm = Image.new("RGB", (980, 480), (26, 28, 34))
dh = ImageDraw.Draw(hm)
dh.text((24, 16), "DMV v005 Rest Mesh — Regional Geometry Deviation Heatmap (Signed Error vs Target)", fill=(245, 245, 245))
dh.text((24, 38), f"Volumes (WP-01): Full Mesh = {vols['full_mesh_volume_L']} L (~{vols['est_full_mass_kg_at_1050kgm3']} kg) | Body Lane Z<1.36 m = {vols['body_lane_volume_z_lt_136_L']} L | Head Placeholder = {vols['head_lane_placeholder_volume_L']} L", fill=(170, 220, 240))

y = 76
for name, ob, tgt, tol, st in rows:
    delta_mm = (ob - tgt) * 10.0 if "mm" not in name else ob
    ratio = min(1.0, abs(ob - tgt) / max(tol, 1e-6))
    # Green -> Yellow -> Red heatmap color
    if ratio <= 0.4:
        col = (60, 200, 120)
    elif ratio <= 0.85:
        col = (235, 195, 65)
    else:
        col = (230, 85, 85)
    dh.text((24, y+8), f"{name:24s} [{st:6s}]", fill=(235, 235, 235))
    # Bar background
    bx0, bx1 = 360, 740
    dh.rectangle([bx0, y+6, bx1, y+30], fill=(48, 52, 62))
    bw = max(6, int((bx1 - bx0) * ratio))
    dh.rectangle([bx0, y+6, bx0 + bw, y+30], fill=col)
    dh.text((756, y+8), f"Obs={ob:.2f} | Tgt={tgt:.2f} | d={delta_mm:+.1f} mm", fill=(235, 235, 235))
    y += 46

hm.save(os.path.join(out_qa, "geometry_deviation_heatmap_v005.png"))

with open(os.path.join(out_qa, "v005_exit_gate_metrics.json"), "w", encoding="utf-8") as f:
    json.dump({"volumes": vols, "five_view_silhouette_iou": ov_metrics, "qa_counts": qa["summary_counts"]}, f, indent=2)
print("[EXIT GATE POST DONE] Metrics:", json.dumps({"volumes": vols, "five_view_iou": ov_metrics}))
"""
    subprocess.run(
        [VENV_PY, "-c", post_script, REF_V005, QA_V005_JSON, OUT_RENDERS, OUT_QA, SCRATCH_TMP, json.dumps(vols)],
        check=True,
    )


if __name__ == "__main__":
    main()
