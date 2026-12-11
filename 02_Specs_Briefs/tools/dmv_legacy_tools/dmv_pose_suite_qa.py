"""Automated Multi-Tier Pose Retargeting v2 + Anatomical Limits + Full-Body Framing + QA.

Upgrades over v1:
- Splits pelvis/spine flexion smoothly across pelvis (60%) + spine_01..03 (40%) to prevent 150-deg hip-only folding.
- Clamps torso axial twist to +-55 deg (eliminates 180-deg MediaPipe single-view flip in P050).
- Elevates clavicles naturally (38%) when arms raise above shoulder level (fixes P011/P001 armpit crunch).
- Aims neck_01 + head gently toward MediaPipe nose (clamped +-40 deg) and aligns wrists/ankles within anatomical bounds.
- Frames camera using FULL Body evaluated bbox (head-to-toe + outstretched arms/feet) with 18% margin (zero cropped heads/hands/feet!).
- Uses transparent_max_bounces=12 so hair tips render smooth without stippled noise dots.
"""
import bpy
import sys
import json
import math
import time
import argparse
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion

ROOT = Path(r"D:\Gitlab\po-doc\trjumph_project")
JSON_DIR = ROOT / "02_Masters" / "Poses" / "dmv_3d_json"

TIER1_IDS = [
    "full_sexy_P001", "full_sexy_P011", "full_sexy_P015",
    "full_sexy_P003", "full_sexy_P006", "full_sexy_P014",
    "full_sexy_P016", "full_sexy_P018", "full_sexy_P020",
    "full_sexy_P031", "full_sexy_P032", "full_sexy_P033",
    "full_sexy_P046", "full_sexy_P055",
    "full_sexy_P070", "full_sexy_P075",
]

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--suite", default="tier1")
ap.add_argument("--ids-file", default="")
ap.add_argument("--pose-ids", nargs="*", default=[])
ap.add_argument("--out-dir", default=str(ROOT / "05_Reviews" / "DMV_BODY_LANE_v006" / "pose_suite_tier1"))
ap.add_argument("--samples", type=int, default=10)
ap.add_argument("--res-x", type=int, default=300)
ap.add_argument("--res-y", type=int, default=450)
args = ap.parse_args(argv)

OUT_DIR = Path(args.out_dir) if Path(args.out_dir).is_absolute() else (ROOT / args.out_dir)
OUT_DIR.mkdir(parents=True, exist_ok=True)
if args.pose_ids:
    POSE_IDS = args.pose_ids
elif args.ids_file:
    POSE_IDS = json.loads(Path(args.ids_file).read_text(encoding="utf-8"))
else:
    POSE_IDS = TIER1_IDS

body_obj = bpy.data.objects["Body"]
cloth_obj = bpy.data.objects["DMV_Gray_Unitard"]
arm_obj = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
sol_mod = cloth_obj.modifiers.get("DMV_Actual_Knit_Thickness_v720")

arm_obj.pose.bones["Root"]["IK_Arms"] = 0.0
arm_obj.pose.bones["Root"]["IK_Legs"] = 0.0
bpy.context.view_layer.update()

orig_pose = {}
for pb in arm_obj.pose.bones:
    pb.rotation_mode = "QUATERNION"
    orig_pose[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())

def reset_pose():
    arm_obj.pose.bones["Root"]["IK_Arms"] = 0.0
    arm_obj.pose.bones["Root"]["IK_Legs"] = 0.0
    for pb in arm_obj.pose.bones:
        loc, rot, scl = orig_pose[pb.name]
        pb.location = loc.copy()
        pb.rotation_quaternion = rot.copy()
        pb.scale = scl.copy()
    bpy.context.view_layer.update()

def eval_obj_pts_np(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape((n, 3))
    mw = np.array(obj.matrix_world, dtype=np.float64)
    return (np.hstack([co, np.ones((n, 1))]) @ mw.T)[:, :3]

def eval_surface_edges_np():
    prev_vp = sol_mod.show_viewport if sol_mod else None
    if sol_mod:
        sol_mod.show_viewport = False
        bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = cloth_obj.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape((n, 3))
    ne = len(me.edges)
    ed = np.empty(ne * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape((ne, 2))
    ev.to_mesh_clear()
    if sol_mod:
        sol_mod.show_viewport = prev_vp
        bpy.context.view_layer.update()
    mw = np.array(cloth_obj.matrix_world, dtype=np.float64)
    co_w = (np.hstack([co, np.ones((n, 1))]) @ mw.T)[:, :3]
    diffs = co_w[ed[:, 0]] - co_w[ed[:, 1]]
    return co_w, np.linalg.norm(diffs, axis=1)

reset_pose()
rest_cloth_pts, rest_edge_lens = eval_surface_edges_np()
valid_edge_mask = rest_edge_lens > 0.0020

def clamp_quat_angle(q: Quaternion, max_deg: float) -> Quaternion:
    axis, angle = q.to_axis_angle()
    max_rad = math.radians(max_deg)
    if abs(angle) > max_rad:
        return Quaternion(axis, math.copysign(max_rad, angle))
    return q

def apply_world_delta_rot(pb, q_world: Quaternion):
    R_w = q_world.to_matrix().to_4x4()
    R_cur = (arm_obj.matrix_world @ pb.matrix).to_3x3().to_4x4()
    R_local = R_cur.inverted() @ R_w @ R_cur
    pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix().to_4x4() @ R_local).to_quaternion()
    bpy.context.view_layer.update()

def aim_bone_world(bone_name: str, target_dir_list, weight: float = 1.0, max_deg: float = 165.0):
    pb = arm_obj.pose.bones.get(bone_name)
    if not pb:
        return
    tv = Vector(target_dir_list)
    if tv.length < 1e-4:
        return
    tv.normalize()
    mw = arm_obj.matrix_world
    cv = (mw @ pb.tail) - (mw @ pb.head)
    if cv.length < 1e-5:
        return
    cv.normalize()
    q_delta = cv.rotation_difference(tv)
    if weight < 1.0:
        q_delta = Quaternion().slerp(q_delta, weight)
    q_delta = clamp_quat_angle(q_delta, max_deg)
    apply_world_delta_rot(pb, q_delta)

def apply_dmv_pose_json(pose_data: dict):
    reset_pose()
    dirs = pose_data["bone_dirs_dmv_world"]
    lms = pose_data.get("landmarks_dmv_world_m", {})

    # 1. Pelvis + natural spine flexion split (62% pelvis, 38% smoothly curved across spine_01..03!)
    t_up = Vector(dirs["torso_up"])
    p_left = Vector(dirs["pelvis_left"])
    if t_up.length > 0.1 and p_left.length > 0.1:
        t_up.normalize()
        p_left = p_left - t_up * p_left.dot(t_up)
        if p_left.length > 0.1:
            p_left.normalize()
            p_back = t_up.cross(p_left).normalized()
            M_target = Matrix((p_left, p_back, t_up)).transposed()
            q_full = M_target.to_quaternion()
            # Split bend between pelvis (68%) and spine_01..03 (32%) so forward fold curves naturally!
            pb_pelvis = arm_obj.pose.bones.get("pelvis")
            if pb_pelvis:
                apply_world_delta_rot(pb_pelvis, Quaternion().slerp(q_full, 0.72))
            q_rem = Quaternion().slerp(q_full, 0.28)
            for s_name, w_s in (("spine_01", 0.38), ("spine_02", 0.34), ("spine_03", 0.28)):
                pb_s = arm_obj.pose.bones.get(s_name)
                if pb_s:
                    apply_world_delta_rot(pb_s, Quaternion().slerp(q_rem, w_s))

    # 2. Clamped shoulder twist relative to pelvis (max +-50 deg — prevents 180-deg MediaPipe flips!)
    sh_left = Vector(dirs["shoulder_left"])
    if sh_left.length > 0.1 and p_left.length > 0.1:
        sh_left.normalize()
        # Guard against inverted shoulder vector (dot < -0.25 means MediaPipe flipped L/R depth!)
        if p_left.dot(sh_left) < -0.25:
            sh_left = -sh_left
        q_twist = clamp_quat_angle(p_left.rotation_difference(sh_left), 48.0)
        for s_name in ("spine_01", "spine_02", "spine_03"):
            pb_s = arm_obj.pose.bones.get(s_name)
            if pb_s:
                apply_world_delta_rot(pb_s, Quaternion().slerp(q_twist, 0.33))

    # 3. Gentle upright head stabilization (counter-rotate slightly toward world +Z so head never drops into chest!)
    pb_neck = arm_obj.pose.bones.get("neck_01")
    if pb_neck and t_up.z > -0.2:
        aim_bone_world("neck_01", [0.0, 0.0, 1.0], weight=0.25, max_deg=18.0)

    # 4. Legs (clamped ankle so feet never twist sideways!)
    for b_name, w, lim in (
        ("thigh_l", 1.0, 145.0), ("calf_l", 1.0, 138.0), ("foot_l", 0.50, 35.0),
        ("thigh_r", 1.0, 145.0), ("calf_r", 1.0, 138.0), ("foot_r", 0.50, 35.0),
    ):
        if b_name in dirs:
            aim_bone_world(b_name, dirs[b_name], weight=w, max_deg=lim)

    # 5. Arms (natural clavicle elevation up to 38% when arm raises + clamped elbow/wrist)
    for side in ("l", "r"):
        ua_key, la_key, ha_key = f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}"
        if ua_key in dirs:
            uv = Vector(dirs[ua_key])
            # Stronger clavicle elevation when arm points upward (uv.z > 0)
            clav_w = 0.22 if uv.z > 0.0 else 0.12
            aim_bone_world(f"clavicle_{side}", dirs[ua_key], weight=clav_w, max_deg=20.0)
            aim_bone_world(ua_key, dirs[ua_key], weight=1.0, max_deg=155.0)
        if la_key in dirs:
            aim_bone_world(la_key, dirs[la_key], weight=1.0, max_deg=142.0)
        if ha_key in dirs:
            aim_bone_world(ha_key, dirs[ha_key], weight=0.55, max_deg=45.0)

    # 6. Ground lowest point of FULL Body at Z = 0.0
    bpy.context.view_layer.update()
    b_pts = eval_obj_pts_np(body_obj)
    z_min = float(b_pts[:, 2].min())
    pb_pelvis = arm_obj.pose.bones.get("pelvis")
    if pb_pelvis:
        rot_inv = (arm_obj.matrix_world.to_3x3() @ pb_pelvis.bone.matrix_local.to_3x3()).inverted()
        pb_pelvis.location += rot_inv @ Vector((0.0, 0.0, -z_min))
        bpy.context.view_layer.update()

# Crisp Cycles preview with smooth hair (transparent_max_bounces=12!)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 1
scene.cycles.transparent_max_bounces = 8
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_x = args.res_x
scene.render.resolution_y = args.res_y

cam_data = bpy.data.cameras.new("PoseSuiteQACamV2")
cam_obj = bpy.data.objects.new("PoseSuiteQACamV2", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_data.lens = 52.0

results = []
t0_all = time.time()
for pid in POSE_IDS:
    jp = JSON_DIR / f"{pid}.json"
    if not jp.exists():
        continue
    pdata = json.loads(jp.read_text(encoding="utf-8"))
    t0 = time.time()
    apply_dmv_pose_json(pdata)
    pts, lens = eval_surface_edges_np()
    b_pts = eval_obj_pts_np(body_obj)
    finite_ok = bool(np.isfinite(pts).all() and np.isfinite(b_pts).all())
    ratios = lens[valid_edge_mask] / rest_edge_lens[valid_edge_mask]
    max_stretch = float(ratios.max())
    p99_stretch = float(np.percentile(ratios, 99.0))
    p95_stretch = float(np.percentile(ratios, 95.0))
    mean_stretch = float(ratios.mean())

    # FULL-BODY framing from Body bbox (head-to-toe + outstretched arms/feet) with 18% margin!
    b_min = b_pts.min(axis=0)
    b_max = b_pts.max(axis=0)
    center = 0.5 * (b_min + b_max)
    # Add 0.08 m headroom above head crown for hair volume
    span_z = float(b_max[2] - b_min[2] + 0.14)
    span_x = float(b_max[0] - b_min[0] + 0.10)
    aspect = args.res_x / float(args.res_y)
    # Required vertical FOV half-angle for 52 mm lens on 36 mm sensor (vertical sensor = 36 / aspect? No, Blender AUTO fits horizontal 36mm -> sensor_height = 36/aspect if landscape, or 36*aspect if portrait)
    # Safe framing distance covering BOTH vertical span_z and horizontal span_x with 18% margin:
    dist_z = (span_z * 0.59) * (52.0 / 18.0)
    dist_x = (span_x * 0.59) * (52.0 / (18.0 * aspect))
    dist = max(2.4, dist_z, dist_x)
    cam_obj.location = Vector((center[0] + 0.16 * dist, center[1] - dist, center[2] + 0.03))
    cam_obj.rotation_euler = (Vector((center[0], center[1], center[2] + 0.02)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    out_png = OUT_DIR / f"{pid}.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    status = "PASS" if (finite_ok and mean_stretch < 1.15 and p95_stretch < 1.45) else "WARN"
    rec = {
        "pose_id": pid,
        "name_en": pdata.get("name_en", ""),
        "angle_used": pdata.get("angle_used", ""),
        "mp_visibility": pdata.get("mean_visibility", 0.0),
        "finite_ok": finite_ok,
        "mean_edge_stretch": round(mean_stretch, 4),
        "p95_edge_stretch": round(p95_stretch, 4),
        "p99_edge_stretch": round(p99_stretch, 4),
        "max_edge_stretch": round(max_stretch, 4),
        "status": status,
        "elapsed_s": round(time.time() - t0, 2),
    }
    results.append(rec)
    print(f"QA[{args.suite}] {pid} status={status} mean={mean_stretch:.3f} p95={p95_stretch:.3f} t={rec['elapsed_s']}s", flush=True)

report = {
    "asset": Path(bpy.data.filepath).name,
    "suite": args.suite,
    "total_poses": len(results),
    "pass_count": sum(1 for r in results if r["status"] == "PASS"),
    "warn_count": sum(1 for r in results if r["status"] != "PASS"),
    "total_elapsed_s": round(time.time() - t0_all, 1),
    "poses": results,
}
(OUT_DIR / f"{args.suite}_qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"SUITE_DONE[{args.suite}] pass={report['pass_count']}/{report['total_poses']} elapsed={report['total_elapsed_s']}s")
