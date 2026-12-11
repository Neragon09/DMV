"""Convert RuiC-PoseAtlas 2D mannequin images into 3D DMV Pose JSONs using MediaPipe Pose Heavy.

Outputs lightweight JSON files into 02_Masters/Poses/dmv_3d_json/<pose_id>.json
containing 33 3D landmarks in DMV Blender world coordinates (+X=left, -Y=front, +Z=up)
and normalized bone direction vectors ready for instant retargeting in Blender 5.3.
"""
import argparse
import json
import math
from pathlib import Path
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

ROOT = Path(r"D:\Gitlab\po-doc\trjumph_project")
POSES_DIR = ROOT / "02_Masters" / "Poses"
RUIC_DIR = POSES_DIR / "RuiC-PoseAtlas"
JSON_DIR = POSES_DIR / "dmv_3d_json"
MP_MODEL = ROOT / ".runtime" / "comfyui" / "models" / "mediapipe" / "pose_landmarker_heavy.task"

TIER1_IDS = [
    "full_sexy_P001", "full_sexy_P011", "full_sexy_P015",
    "full_sexy_P003", "full_sexy_P006", "full_sexy_P014",
    "full_sexy_P016", "full_sexy_P018", "full_sexy_P020",
    "full_sexy_P031", "full_sexy_P032", "full_sexy_P033",
    "full_sexy_P046", "full_sexy_P055",
    "full_sexy_P070", "full_sexy_P075",
]

LM_NAMES = {
    0: "nose",
    11: "left_shoulder", 12: "right_shoulder",
    13: "left_elbow", 14: "right_elbow",
    15: "left_wrist", 16: "right_wrist",
    19: "left_index", 20: "right_index",
    23: "left_hip", 24: "right_hip",
    25: "left_knee", 26: "right_knee",
    27: "left_ankle", 28: "right_ankle",
    29: "left_heel", 30: "right_heel",
    31: "left_foot_index", 32: "right_foot_index",
}

def unit(v):
    n = float(np.linalg.norm(v))
    if n < 1e-6:
        return [0.0, 0.0, 0.0]
    return [round(float(x / n), 5) for x in v]

def mp_to_blender(lm):
    # MediaPipe world: +X=subject left (facing cam), +Y=down, +Z=away from cam
    # DMV Blender world: +X=subject left, -Y=front (toward cam), +Z=up (det=+1, right-handed)
    return np.array([float(lm.x), float(lm.z), float(-lm.y)], dtype=np.float64)

def preprocess_lineart_for_mp(img_path: Path):
    """Turn white-bg black-lineart mannequin into pseudo-3D shaded figure on dark studio bg."""
    bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    edges = (gray < 235).astype(np.uint8) * 255
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    ff = edges.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if ff[seed[1], seed[0]] == 0:
            cv2.floodFill(ff, mask, seed, 128)
    bg = (ff == 128)
    fg = ~bg
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[bg] = (45, 52, 62)
    dist = cv2.distanceTransform(fg.astype(np.uint8), cv2.DIST_L2, 5)
    dist = dist / (dist.max() + 1e-6)
    shade = np.clip(0.55 + 0.45 * np.sqrt(dist), 0.0, 1.0)
    line_factor = np.clip(gray.astype(np.float32) / 255.0, 0.25, 1.0)
    rgb[fg, 0] = np.clip(225 * shade[fg] * line_factor[fg], 0, 255).astype(np.uint8)
    rgb[fg, 1] = np.clip(185 * shade[fg] * line_factor[fg], 0, 255).astype(np.uint8)
    rgb[fg, 2] = np.clip(165 * shade[fg] * line_factor[fg], 0, 255).astype(np.uint8)
    return rgb

def detect_pose(landmarker, img_path: Path):
    rgb = preprocess_lineart_for_mp(img_path)
    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    res = landmarker.detect(mp_img)
    if not res.pose_world_landmarks or len(res.pose_world_landmarks) == 0:
        return None, 0.0
    wlm = res.pose_world_landmarks[0]
    vis = float(np.mean([wlm[i].visibility for i in LM_NAMES.keys()]))
    return wlm, vis

def extract_pose_json(landmarker, pose_id: str, meta_by_id: dict):
    candidates = [
        ("front", RUIC_DIR / "img" / f"{pose_id}_front.png"),
        ("diagonal", RUIC_DIR / "img" / f"{pose_id}_diag.png"),
        ("side", RUIC_DIR / "img" / f"{pose_id}_side.png"),
    ]
    best = None
    best_vis = -1.0
    best_angle = None
    best_path = None
    for ang, p in candidates:
        if not p.exists():
            continue
        wlm, vis = detect_pose(landmarker, p)
        if wlm is not None and vis > best_vis:
            best, best_vis, best_angle, best_path = wlm, vis, ang, p
            # Always prefer front view whenever detection is solid (zero camera-yaw bias!)
            if ang == "front" and vis >= 0.45:
                break

    if best is None:
        return None

    pts = {name: mp_to_blender(best[idx]) for idx, name in LM_NAMES.items()}
    hip_mid = 0.5 * (pts["left_hip"] + pts["right_hip"])
    sh_mid = 0.5 * (pts["left_shoulder"] + pts["right_shoulder"])
    # Shift origin so hip_mid = (0,0,0)
    pts_rel = {k: (v - hip_mid) for k, v in pts.items()}
    sh_rel = sh_mid - hip_mid

    # Bone direction vectors in DMV Blender world space
    bone_dirs = {
        "pelvis_left": unit(pts_rel["left_hip"] - pts_rel["right_hip"]),
        "torso_up": unit(sh_rel),
        "shoulder_left": unit(pts_rel["left_shoulder"] - pts_rel["right_shoulder"]),
        "thigh_l": unit(pts_rel["left_knee"] - pts_rel["left_hip"]),
        "calf_l": unit(pts_rel["left_ankle"] - pts_rel["left_knee"]),
        "foot_l": unit(pts_rel["left_foot_index"] - pts_rel["left_ankle"]),
        "thigh_r": unit(pts_rel["right_knee"] - pts_rel["right_hip"]),
        "calf_r": unit(pts_rel["right_ankle"] - pts_rel["right_knee"]),
        "foot_r": unit(pts_rel["right_foot_index"] - pts_rel["right_ankle"]),
        "upperarm_l": unit(pts_rel["left_elbow"] - pts_rel["left_shoulder"]),
        "lowerarm_l": unit(pts_rel["left_wrist"] - pts_rel["left_elbow"]),
        "hand_l": unit(pts_rel["left_index"] - pts_rel["left_wrist"]),
        "upperarm_r": unit(pts_rel["right_elbow"] - pts_rel["right_shoulder"]),
        "lowerarm_r": unit(pts_rel["right_wrist"] - pts_rel["right_elbow"]),
        "hand_r": unit(pts_rel["right_index"] - pts_rel["right_wrist"]),
    }

    meta = meta_by_id.get(pose_id, {})
    return {
        "schema": "dmv_pose_3d_v1",
        "pose_id": pose_id,
        "name_en": meta.get("names", {}).get("en", pose_id),
        "category": meta.get("category", ""),
        "source_image": str(best_path.relative_to(POSES_DIR)).replace("\\", "/"),
        "angle_used": best_angle,
        "mean_visibility": round(best_vis, 4),
        "landmarks_dmv_world_m": {
            k: [round(float(x), 5) for x in v] for k, v in pts_rel.items()
        },
        "bone_dirs_dmv_world": bone_dirs,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pose-ids", nargs="*", default=TIER1_IDS)
    args = ap.parse_args()

    JSON_DIR.mkdir(parents=True, exist_ok=True)
    poses_meta = json.load(open(RUIC_DIR / "data" / "poses.json", encoding="utf-8"))
    meta_by_id = {p["id"]: p for p in poses_meta["poses"]}

    base_opts = mp_python.BaseOptions(model_asset_path=str(MP_MODEL))
    opts = mp_vision.PoseLandmarkerOptions(
        base_options=base_opts,
        running_mode=mp_vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.15,
        min_pose_presence_confidence=0.15,
    )
    ok_cnt = 0
    fail_ids = []
    with mp_vision.PoseLandmarker.create_from_options(opts) as landmarker:
        for pid in args.pose_ids:
            out_data = extract_pose_json(landmarker, pid, meta_by_id)
            if out_data is None:
                fail_ids.append(pid)
                print(f"FAIL {pid}")
            else:
                out_path = JSON_DIR / f"{pid}.json"
                out_path.write_text(json.dumps(out_data, indent=2, ensure_ascii=False), encoding="utf-8")
                ok_cnt += 1
                print(f"OK   {pid} angle={out_data['angle_used']} vis={out_data['mean_visibility']}")
    print(f"CONVERSION_DONE ok={ok_cnt}/{len(args.pose_ids)} failed={fail_ids}")

if __name__ == "__main__":
    main()
