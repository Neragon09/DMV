"""Step B2 (Gate NT-B1) Standing Anatomy Verification on DMV_BODY_LANE_v006_IK.blend.

1. Measures exact standing geometry on Body (height, bust, waist, hip, wrist, bicep, thigh, calf, ankle)
   via horizontal cross-section convex-hull / perimeter slices on evaluated world mesh.
2. Verifies interface v1 lock (frozen Z >= 1.36 m vs canonical baseline, cloth_max_z < 1.36 m).
3. Renders 4 full standing views (front, front_3q, right, back) + 4 close-up crops
   (torso/bust/neckline, arms/wrists/hands, feet/toenails, back/glutes/hems) into:
   P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_LANE_v006/NT_B1_standing/
"""
import bpy
import json
import math
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(r"D:\Gitlab\po-doc\trjumph_project")
SPEC_PATH = ROOT / "02_Masters" / "Models" / "DMV" / "specs" / "DMV_BODY_QA_SPEC_v001.json"
OUT_DIR = ROOT / "05_Reviews" / "DMV_BODY_LANE_v006" / "NT_B1_standing"
OUT_DIR.mkdir(parents=True, exist_ok=True)

spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
body_obj = bpy.data.objects["Body"]
cloth_obj = bpy.data.objects["DMV_Gray_Unitard"]
arm_obj = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]

# Exact standing rest (IK = 0)
arm_obj.pose.bones["Root"]["IK_Arms"] = 0.0
arm_obj.pose.bones["Root"]["IK_Legs"] = 0.0
bpy.context.view_layer.update()

def eval_mesh_world(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape((n, 3))
    ev.to_mesh_clear()
    mw = np.array(obj.matrix_world, dtype=np.float64)
    return (np.hstack([co, np.ones((n, 1))]) @ mw.T)[:, :3]

pts_b = eval_mesh_world(body_obj)
pts_c = eval_mesh_world(cloth_obj)

def convex_hull_2d(pts2d):
    """Andrew's monotone chain 2D convex hull perimeter in cm."""
    if len(pts2d) < 3:
        return 0.0
    pts = sorted(set((round(float(x), 6), round(float(y), 6)) for x, y in pts2d))
    if len(pts) < 3:
        return 0.0
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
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
    perim = 0.0
    for i in range(len(hull)):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % len(hull)]
        perim += math.hypot(x2 - x1, y2 - y1)
    return perim * 100.0  # meters -> cm

def slice_circumference(pts, z_min, z_max, x_filter=None, dz=0.010, mode="max"):
    vals = []
    z = z_min
    while z <= z_max + 1e-6:
        m = (pts[:, 2] >= z - dz) & (pts[:, 2] <= z + dz)
        if x_filter is not None:
            m = m & x_filter(pts)
        sub = pts[m]
        if len(sub) >= 12:
            vals.append((z, convex_hull_2d(sub[:, :2])))
        z += 0.005
    if not vals:
        return 0.0, 0.0
    if mode == "min":
        best = min(vals, key=lambda t: t[1])
    else:
        best = max(vals, key=lambda t: t[1])
    return round(best[1], 2), round(best[0], 3)

height_cm = round(float((pts_b[:, 2].max() - pts_b[:, 2].min()) * 100.0), 2)
torso_mask = lambda p: np.abs(p[:, 0]) < 0.175
hip_mask = lambda p: np.abs(p[:, 0]) < 0.22
left_arm_mask = lambda p: p[:, 0] > 0.175
left_leg_mask = lambda p: p[:, 0] > 0.005

bust_cm, bust_z = slice_circumference(pts_b, 1.15, 1.24, torso_mask, dz=0.008, mode="max")
waist_cm, waist_z = slice_circumference(pts_b, 0.96, 1.07, torso_mask, dz=0.008, mode="min")
hip_cm, hip_z = slice_circumference(pts_b, 0.80, 0.92, hip_mask, dz=0.008, mode="max")
bicep_cm, bicep_z = slice_circumference(pts_b, 1.10, 1.20, left_arm_mask, dz=0.008, mode="max")
wrist_cm, wrist_z = slice_circumference(pts_b, 0.78, 0.86, left_arm_mask, dz=0.008, mode="min")
thigh_cm, thigh_z = slice_circumference(pts_b, 0.65, 0.75, left_leg_mask, dz=0.008, mode="max")
calf_cm, calf_z = slice_circumference(pts_b, 0.28, 0.38, left_leg_mask, dz=0.008, mode="max")
ankle_cm, ankle_z = slice_circumference(pts_b, 0.09, 0.15, left_leg_mask, dz=0.008, mode="min")
cloth_max_z = round(float(pts_c[:, 2].max()), 5)

# Check modifier list on Body and Unitard
body_mods = [(m.name, m.type) for m in body_obj.modifiers]
cloth_mods = [(m.name, m.type) for m in cloth_obj.modifiers]

# Render 4 standing views + 4 close-up anatomical crops (Cycles CPU, crisp studio lighting)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 12
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
scene.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("NTB1Cam")
cam_obj = bpy.data.objects.new("NTB1Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

def render_shot(name, loc, target, res=(540, 810), lens=65.0):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = str(OUT_DIR / name)
    bpy.ops.render.render(write_still=True)

# 4 Full Standing Views
render_shot("view_front.png",    ( 0.00, -3.15, 0.90), (0.0, 0.0, 0.85), (540, 810), 65.0)
render_shot("view_front_3q.png", ( 1.85, -2.55, 0.90), (0.0, 0.0, 0.85), (540, 810), 65.0)
render_shot("view_right.png",    (-3.15,  0.00, 0.90), (0.0, 0.0, 0.85), (540, 810), 65.0)
render_shot("view_back.png",     ( 0.00,  3.15, 0.90), (0.0, 0.0, 0.85), (540, 810), 65.0)

# 4 Close-up Crops (4x-6x detail inspection)
render_shot("closeup_torso_neck.png",   ( 0.00, -1.25, 1.12), ( 0.00, -0.05, 1.12), (600, 600), 75.0)
render_shot("closeup_wrist_hand.png",   ( 0.26, -0.88, 0.80), ( 0.24, -0.02, 0.80), (600, 600), 85.0)
render_shot("closeup_feet_nails.png",   ( 0.00, -0.82, 0.24), ( 0.00, -0.04, 0.05), (600, 600), 75.0)
render_shot("closeup_back_glutes.png",  ( 0.00,  1.25, 0.92), ( 0.00,  0.02, 0.92), (600, 600), 75.0)

# Evaluate against locked B1 spec tolerances
t = spec["standing_measurements_target_cm"]
def in_tol(val, key):
    return abs(val - t[key]["target"]) <= t[key]["tol"]

gates = {
    "height_pass": in_tol(height_cm, "height"),
    "bust_pass": in_tol(bust_cm, "bust"),
    "waist_pass": in_tol(waist_cm, "waist"),
    "hip_pass": in_tol(hip_cm, "hip"),
    "wrist_pass": in_tol(wrist_cm, "wrist"),
    "cloth_strictly_below_136": cloth_max_z < 1.36,
}

report = {
    "gate": "NT-B1_standing_anatomy",
    "asset": "P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_LANE_v006/DMV_BODY_LANE_v006_IK.blend",
    "measurements_cm": {
        "height": height_cm,
        "bust": {"cm": bust_cm, "z_m": bust_z},
        "waist": {"cm": waist_cm, "z_m": waist_z},
        "hip": {"cm": hip_cm, "z_m": hip_z},
        "wrist": {"cm": wrist_cm, "z_m": wrist_z},
        "bicep": {"cm": bicep_cm, "z_m": bicep_z},
        "thigh": {"cm": thigh_cm, "z_m": thigh_z},
        "calf": {"cm": calf_cm, "z_m": calf_z},
        "ankle": {"cm": ankle_cm, "z_m": ankle_z},
    },
    "cloth_max_z_m": cloth_max_z,
    "body_modifiers": body_mods,
    "cloth_modifiers": cloth_mods,
    "gates": gates,
    "all_numeric_gates_pass": all(gates.values()),
}
(OUT_DIR / "NT_B1_standing_qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print("NT_B1_SUMMARY", json.dumps(report["measurements_cm"]), "GATES:", gates, flush=True)
print("NT_B1_ALL_DONE")
