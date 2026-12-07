"""FACE009-FIT-AUTHOR-001: Source-guided smooth low-rank lower-face geometry fit for Blender 5.3.

Applies a smooth C1-masked, low-rank Gaussian RBF lower-face correction (z in (1.39, 1.495) m,
<= 3.0 mm technical CXM cap) on accepted BODY005 using the read-only SHA-pinned post-CSG
head-relative indexed GN helper apply_head_local_delta.py.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]

# Pinned read-only inputs and reusable helpers
PINNED = {
    "scene_sha256": "52821716935e88d443e362ab12e9779749919d6a1a5b93ac764b927a654db19d",
    "body_vertices": 199600,
    "body_triangles": 399196,
    "body_world_sha256": "6CCB095DD1BE060586BA663B84C54CD64B2409720E8E8C2785880BBC962F7D1A",
    "body_tri_sha256": "B78BFFED761BE6D6C775E0DE4BE6589C7A36319546ADA6994BC2AC4726B6F041",
    "garment_rest_attr": "DMV_Jersey_Rest_Position_v202",
    "garment_rest_count": 404263,
    "garment_rest_sha256": "2dd07af70ecebfa6bc3617b11735a000ccae7cb1473bfdcd6224112d31e26ccb",
    "apply_helper_sha256": "15382056ebd95670f2195f24dacb0b22aa2ba68074adefa332ae7e070305c468",
    "face005_helper_sha256": "44e0d9127272995303082e39b4b87c2e4d6e43ef4645f3bfaf0da51c723f0ccc",
    "face006_helper_sha256": "e3ef88b22450d2d3b2101d7f6635a7f93ca23c40f4c1c4724434db6c91ee09c4",
    "bfm_sha256": "89ac96480eddc331120f2c8401737c55a5fcc97b10f8a64574e63976c3d246ca",
}

DEFAULT_SCENE = ROOT / ".runtime/dmv_gemini_body/BODY005_001/body_candidate_body005_v001.blend"
DEFAULT_LANDMARKS = ROOT / ".runtime/dmv_oci_review/FACE009_FIT_INTAKE/native_landmarks_and_guide_indices.json"
DEFAULT_CAMERA = ROOT / ".runtime/dmv_oci_review/FACE002_PREVIEW_003/after.render.json"
DEFAULT_GUIDE_NEU = ROOT / ".runtime/dmv_gemini_head/FACE009_001/prep_v001/guide_3ddfa/face_3d_neutral.obj"
DEFAULT_GUIDE_EXP = ROOT / ".runtime/dmv_gemini_head/FACE009_001/prep_v001/guide_3ddfa/face_3d_expression.obj"
DEFAULT_PHOTO_NPZ = ROOT / ".runtime/dmv_gemini_head/FACE009_001/prep_v001/landmarks_478.npz"

APPLY_HELPER_PATH = ROOT / "03_Briefs/EXP-001/OCI_HEAD/tools/apply_head_local_delta.py"
FACE005_HELPER_PATH = ROOT / ".runtime/dmv_gemini_head/FACE005_001/repair.py"
FACE006_HELPER_PATH = ROOT / ".runtime/dmv_gemini_head/FACE006_001/repair.py"

BODY_OBJ = "Body"
HEAD_OBJ = "DMV_CSG_Head_v289"
GARMENT_OBJ = "DMV_Gray_Unitard"
EYE_OBJS = ("Eyes_v288", "DMV_Cornea_Left_v288", "DMV_Cornea_Right_v288")

# Technical CXM parameters (explicitly reported, never claimed as calibrated anatomy)
MAX_DISP_M = 0.0030          # Hard 3.0 mm work-order cap
ANCHOR_CAP_M = 0.00285       # Per-anchor target cap before RBF interpolation
MIN_MEANINGFUL_MM = 0.40     # Refuse no-op saves
MAX_MOUTH_GAP_DRIFT_MM = 0.50

# Primary-photo X/Z control damping (Y strictly held at 0: monocular depth unsupported)
JAW_BLEND_XZ = 0.45
JAW_BLEND_Y = 0.0
JAW_MAX_DX_M = 0.0022
JAW_MAX_DY_M = 0.0
JAW_DZ_RANGE_M = (-0.0012, 0.00285)

LIP_BLEND_XZ = 0.70
LIP_BLEND_Y = 0.0
LIP_MAX_DX_M = 0.0012
LIP_MAX_DY_M = 0.0
LIP_DZ_RANGE_M = (-0.0012, 0.0018)

# Two-band low-rank Gaussian RBF hyperparameters
SIGMA_MACRO_M = 0.026
LAMBDA_MACRO = 0.08
SIGMA_LIP_M = 0.0095
LAMBDA_LIP = 0.06


def load_pinned_module(path: Path, expected_sha: str, mod_name: str):
    actual = hashlib.sha256(path.read_bytes()).hexdigest().lower()
    if actual != expected_sha.lower():
        raise RuntimeError(f"Pinned helper SHA mismatch for {path}: {actual} != {expected_sha}")
    spec = importlib.util.spec_from_file_location(mod_name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, actual


def smoothstep5(v: np.ndarray, a: float, b: float) -> np.ndarray:
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * t * (10.0 - 15.0 * t + 6.0 * t * t)


def load_obj_vertices(path: Path) -> np.ndarray:
    verts = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                parts = line.split()
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
    return np.asarray(verts, dtype=np.float64)


def eval_body_snapshot(body_obj, dg):
    eo = body_obj.evaluated_get(dg)
    me = eo.to_mesh()
    try:
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        tris = np.array([t.vertices[:] for t in me.loop_triangles], np.int32)
        attrs = [(a.name, a.data_type, a.domain, len(a.data)) for a in me.attributes]
        world_sha = hashlib.sha256(co.tobytes()).hexdigest().upper()
        tri_sha = hashlib.sha256(tris.tobytes()).hexdigest().upper()
        return co, tris, attrs, world_sha, tri_sha
    finally:
        eo.to_mesh_clear()


def garment_rest_fingerprint():
    obj = bpy.data.objects.get(GARMENT_OBJ)
    if obj is None:
        return None
    attr = obj.data.attributes.get(PINNED["garment_rest_attr"])
    if attr is None:
        return None
    buf = np.empty(len(attr.data) * 3, np.float32)
    attr.data.foreach_get("vector", buf)
    return {
        "name": attr.name,
        "data_type": attr.data_type,
        "domain": attr.domain,
        "count": len(attr.data),
        "sha256": hashlib.sha256(buf.tobytes()).hexdigest().lower(),
    }


def node_group_fingerprint(ng):
    nodes = sorted((n.name, n.bl_idname) for n in ng.nodes)
    links = sorted(
        (l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
        for l in ng.links
    )
    return hashlib.sha256(json.dumps([ng.type, nodes, links]).encode("utf-8")).hexdigest()


def snapshot_scene(dg, raw_fp_fn, eval_world_fn, exclude_objs=()):
    meshes, curves, rigs = {}, {}, {}
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.name in exclude_objs:
            continue
        if o.type == "MESH":
            fp = raw_fp_fn(o)
            # For Body, track raw mesh & old modifiers separately so one newly appended GN mod is audited cleanly
            meshes[o.name] = fp
        elif o.type == "CURVES":
            pts = np.empty(len(o.data.points) * 3, np.float32)
            o.data.points.foreach_get("position", pts)
            curves[o.name] = hashlib.sha256(
                pts.tobytes() + np.array(o.matrix_world, np.float64).tobytes()
            ).hexdigest()
        elif o.type == "ARMATURE":
            rest = [(b.name, tuple(b.head), tuple(b.tail)) for b in o.data.bones]
            pose = [
                (b.name, tuple(b.location), tuple(b.rotation_quaternion), tuple(b.scale))
                for b in o.pose.bones
            ]
            rigs[o.name] = hashlib.sha256(
                json.dumps([rest, pose, [list(r) for r in o.matrix_world]]).encode("utf-8")
            ).hexdigest()

    mats = {}
    for m in sorted(bpy.data.materials, key=lambda x: x.name):
        if m.use_nodes and m.node_tree:
            nodes = sorted((n.name, n.bl_idname) for n in m.node_tree.nodes)
            links = sorted(
                (l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                for l in m.node_tree.links
            )
            mats[m.name] = hashlib.sha256(json.dumps([nodes, links]).encode("utf-8")).hexdigest()
        else:
            mats[m.name] = None

    imgs = {
        im.name: (
            im.colorspace_settings.name,
            bool(im.packed_file),
            hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None,
        )
        for im in sorted(bpy.data.images, key=lambda x: x.name)
    }
    worlds = hashlib.sha256(
        json.dumps(
            [
                (w.name, w.use_nodes, len(w.node_tree.nodes) if w.use_nodes and w.node_tree else 0)
                for w in sorted(bpy.data.worlds, key=lambda x: x.name)
            ]
        ).encode("utf-8")
    ).hexdigest()
    ngs = {ng.name: node_group_fingerprint(ng) for ng in sorted(bpy.data.node_groups, key=lambda x: x.name)}

    eyes_eval = {}
    for en in EYE_OBJS:
        ew, et = eval_world_fn(bpy.data.objects[en], dg)
        eyes_eval[en] = hashlib.sha256(ew.astype(np.float32).tobytes() + et.tobytes()).hexdigest()

    return {
        "meshes": meshes,
        "curves": curves,
        "rigs": rigs,
        "materials": mats,
        "images": imgs,
        "worlds": worlds,
        "node_groups": ngs,
        "eyes_eval": eyes_eval,
        "garment_rest": garment_rest_fingerprint(),
    }


def make_ortho_ray(u: float, v: float, width: int, height: int, ortho_scale: float, cam_mw: np.ndarray):
    """Exact Blender AUTO sensor-fit orthographic camera ray from top-left pixel (u, v)."""
    if height >= width:
        span_y = ortho_scale
        span_x = ortho_scale * (float(width) / float(height))
    else:
        span_x = ortho_scale
        span_y = ortho_scale * (float(height) / float(width))
    ndc_x = (float(u) / float(width)) - 0.5
    ndc_y = 0.5 - (float(v) / float(height))
    local_orig = np.array([ndc_x * span_x, ndc_y * span_y, 0.0], dtype=np.float64)
    rot = cam_mw[:3, :3]
    ray_orig = rot @ local_orig + cam_mw[:3, 3]
    ray_dir = rot @ np.array([0.0, 0.0, -1.0], dtype=np.float64)
    ray_dir = ray_dir / np.linalg.norm(ray_dir)
    return ray_orig, ray_dir


def cast_body_landmark_ray(
    body_bvh: BVHTree,
    u: float,
    v: float,
    width: int,
    height: int,
    ortho_scale: float,
    cam_mw: np.ndarray,
    allow_inward_probe: bool = False,
    min_abs_ndot: float = 0.15,
    max_y: float = -0.035,
    z_bounds=(1.392, 1.650),
):
    """Cast front-facing orthographic ray onto actual evaluated Body; never invent missed points."""
    shifts = [0.0]
    if allow_inward_probe:
        shifts.extend([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])

    cx, cy = 0.5 * float(width), 0.5 * float(height)
    vec = np.array([cx - u, cy - v], dtype=np.float64)
    vnorm = float(np.linalg.norm(vec))
    inward_dir = (vec / vnorm) if vnorm > 1e-6 else np.array([0.0, -1.0], dtype=np.float64)
    last_reason = "no_hit"

    for shift_px in shifts:
        us = u + inward_dir[0] * shift_px
        vs = v + inward_dir[1] * shift_px
        orig, rdir = make_ortho_ray(us, vs, width, height, ortho_scale, cam_mw)
        loc, nrm, face_idx, dist = body_bvh.ray_cast(Vector(orig), Vector(rdir), 5.0)
        if loc is None:
            last_reason = "ray_miss"
            continue
        p = np.array([loc.x, loc.y, loc.z], dtype=np.float64)
        n = np.array([nrm.x, nrm.y, nrm.z], dtype=np.float64)
        n_norm = np.linalg.norm(n)
        if n_norm > 1e-12:
            n = n / n_norm
        ndot = float(np.dot(n, rdir))
        if p[1] >= max_y:
            last_reason = f"hit_too_deep_y:{p[1]:.4f}"
            continue
        if not (z_bounds[0] <= p[2] <= z_bounds[1]) or abs(p[0]) >= 0.098:
            last_reason = f"hit_out_of_head_box:{p.round(4).tolist()}"
            continue
        if ndot > -min_abs_ndot:
            last_reason = f"grazing_or_backface_ndot:{ndot:.3f}"
            continue
        return {
            "hit": True,
            "status": "EXACT_HIT" if shift_px == 0.0 else "INWARD_SHIFT_HIT",
            "uncertain": shift_px > 0.0 or abs(ndot) < 0.35,
            "shift_px": float(shift_px),
            "pixel_uv": [round(float(u), 3), round(float(v), 3)],
            "sampled_uv": [round(float(us), 3), round(float(vs), 3)],
            "world_m": p,
            "normal": n,
            "ndot": round(ndot, 4),
            "face_idx": int(face_idx),
            "dist_m": round(float(dist), 5),
        }

    return {
        "hit": False,
        "status": "MISS",
        "uncertain": True,
        "shift_px": None,
        "pixel_uv": [round(float(u), 3), round(float(v), 3)],
        "sampled_uv": None,
        "world_m": None,
        "normal": None,
        "ndot": None,
        "face_idx": None,
        "reason": last_reason,
    }


def umeyama_similarity(src: np.ndarray, dst: np.ndarray, weights: np.ndarray):
    """Weighted Umeyama SVD similarity transform dst ~ s * (src @ R.T) + t with det(R) = +1."""
    w = np.asarray(weights, dtype=np.float64)
    w = w / np.sum(w)
    mu_s = np.sum(src * w[:, None], axis=0)
    mu_d = np.sum(dst * w[:, None], axis=0)
    xs = src - mu_s
    xd = dst - mu_d
    var_s = float(np.sum(w * np.sum(xs * xs, axis=1)))
    if var_s <= 1e-12:
        raise RuntimeError("Degenerate source anchor variance in Umeyama alignment")
    cov = (xd * w[:, None]).T @ xs
    U, S, Vt = np.linalg.svd(cov)
    d = np.ones(3, dtype=np.float64)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0.0:
        d[2] = -1.0
    R = U @ np.diag(d) @ Vt
    s = float(np.sum(S * d) / var_s)
    t = mu_d - s * (R @ mu_s)
    return s, R, t


def apply_similarity(pts: np.ndarray, s: float, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    return s * (pts @ R.T) + t


def rodrigues(omega: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(omega))
    if theta < 1e-12:
        wx, wy, wz = float(omega[0]), float(omega[1]), float(omega[2])
        return np.array([[1.0, -wz, wy], [wz, 1.0, -wx], [-wy, wx, 1.0]], dtype=np.float64)
    k = omega / theta
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]], dtype=np.float64)
    return np.eye(3, dtype=np.float64) + math.sin(theta) * K + (1.0 - math.cos(theta)) * (K @ K)


def rotation_to_euler_deg(R: np.ndarray):
    roll = -math.asin(float(np.clip(R[2, 0], -1.0, 1.0)))
    pitch = math.atan2(float(R[2, 1]), float(R[2, 2]))
    yaw = math.atan2(float(R[1, 0]), float(R[0, 0]))
    total = math.acos(float(np.clip((np.trace(R) - 1.0) * 0.5, -1.0, 1.0)))
    return {
        "pitch_x_deg": round(math.degrees(pitch), 4),
        "yaw_z_deg": round(math.degrees(yaw), 4),
        "roll_y_deg": round(math.degrees(roll), 4),
        "total_deg": round(math.degrees(total), 4),
    }


def project_weak_perspective(pts_3d: np.ndarray, s: float, R: np.ndarray, t: np.ndarray, mu_3d: np.ndarray) -> np.ndarray:
    """Project DMV world 3D points (+X right, -Y front, +Z up) to 2D top-left photo pixels (+u right, +v down)."""
    Y = (pts_3d - mu_3d[None, :]) @ R.T
    return np.column_stack([s * Y[:, 0] + t[0], -s * Y[:, 2] + t[1]])


def fit_weak_perspective_pose(pts_3d: np.ndarray, pts_2d: np.ndarray, weights: np.ndarray):
    """Fit physically constrained weak-perspective pose (R in SO(3), uniform s > 0, 2D t) via pure-NumPy LM."""
    w = np.asarray(weights, dtype=np.float64)
    w = w / np.sum(w)
    sw = np.sqrt(w)
    mu_3d = np.sum(pts_3d * w[:, None], axis=0)
    mu_2d = np.sum(pts_2d * w[:, None], axis=0)
    X = pts_3d - mu_3d[None, :]
    Q = pts_2d - mu_2d[None, :]
    n = len(X)
    zeros_n = np.zeros(n, dtype=np.float64)

    best = None
    for pitch_deg in (-15.0, 0.0, 15.0):
        for yaw_deg in (-15.0, 0.0, 15.0):
            R = rodrigues(np.array([0.0, 0.0, math.radians(yaw_deg)])) @ rodrigues(
                np.array([math.radians(pitch_deg), 0.0, 0.0])
            )
            Y0 = X @ R.T
            P0 = np.column_stack([Y0[:, 0], -Y0[:, 2]])
            denom0 = float(np.sum(w * np.sum(P0 * P0, axis=1)))
            s = float(np.sum(w * np.sum(P0 * Q, axis=1)) / max(denom0, 1e-12))
            if s <= 1.0:
                s = 3000.0
            mu = 1e-3
            J_last = None
            for _ in range(35):
                Y = X @ R.T
                res = np.column_stack([s * Y[:, 0] - Q[:, 0], -s * Y[:, 2] - Q[:, 1]])
                cost = float(np.sum(w * np.sum(res * res, axis=1)))
                # Parameterize step as (omega_x, omega_y, omega_z, d_log_s) for balanced Jacobian units
                Ju = sw[:, None] * np.column_stack([zeros_n, s * Y[:, 2], -s * Y[:, 1], s * Y[:, 0]])
                Jv = sw[:, None] * np.column_stack([-s * Y[:, 1], s * Y[:, 0], zeros_n, -s * Y[:, 2]])
                J = np.vstack([Ju, Jv])
                r_vec = np.concatenate([sw * res[:, 0], sw * res[:, 1]])
                J_last = J
                H = J.T @ J
                g = J.T @ r_vec
                try:
                    dp = -np.linalg.solve(H + mu * np.eye(4, dtype=np.float64), g)
                except np.linalg.LinAlgError:
                    mu = min(mu * 10.0, 1e6)
                    continue
                R_try = rodrigues(dp[:3]) @ R
                s_try = s * math.exp(float(np.clip(dp[3], -0.5, 0.5)))
                Y_try = X @ R_try.T
                res_try = np.column_stack([s_try * Y_try[:, 0] - Q[:, 0], -s_try * Y_try[:, 2] - Q[:, 1]])
                cost_try = float(np.sum(w * np.sum(res_try * res_try, axis=1)))
                if cost_try < cost:
                    R, s, cost = R_try, s_try, cost_try
                    mu = max(mu * 0.3, 1e-9)
                    if float(np.linalg.norm(dp)) < 1e-10:
                        break
                else:
                    mu = min(mu * 5.0, 1e6)
            if best is None or cost < best[0]:
                best = (cost, s, R, J_last)

    _, s_opt, R_opt, J_opt = best
    proj = project_weak_perspective(pts_3d, s_opt, R_opt, mu_2d, mu_3d)
    res_px = proj - pts_2d
    rmse_px = float(np.sqrt(np.mean(np.sum(res_px * res_px, axis=1))))
    M_xz = np.array([[R_opt[0, 0], R_opt[0, 2]], [-R_opt[2, 0], -R_opt[2, 2]]], dtype=np.float64)
    return {
        "scale_px_per_m": float(s_opt),
        "mm_per_px": float(1000.0 / s_opt),
        "R": R_opt,
        "t_px": mu_2d,
        "mu_3d_m": mu_3d,
        "euler_deg": rotation_to_euler_deg(R_opt),
        "det_R": float(np.linalg.det(R_opt)),
        "ortho_err": float(np.linalg.norm(R_opt.T @ R_opt - np.eye(3, dtype=np.float64))),
        "jacobian_cond": float(np.linalg.cond(J_opt)) if J_opt is not None else float("inf"),
        "m_xz_det": float(np.linalg.det(M_xz)),
        "m_xz_cond": float(np.linalg.cond(M_xz)),
        "rmse_px": rmse_px,
        "rmse_mm_equiv": float(rmse_px * 1000.0 / s_opt),
        "proj_px": proj,
        "res_norm_px": np.linalg.norm(res_px, axis=1),
    }


def invert_photo_residual_xz(duv_px: np.ndarray, s: float, R: np.ndarray) -> np.ndarray:
    """Map 2D aligned-photo residual (du, dv) to 3D world (dx, 0.0, dz) under fixed weak-perspective (s, R)."""
    M_xz = np.array([[R[0, 0], R[0, 2]], [-R[2, 0], -R[2, 2]]], dtype=np.float64)
    dxz = np.linalg.solve(M_xz, np.asarray(duv_px, dtype=np.float64) / float(s))
    return np.array([dxz[0], 0.0, dxz[1]], dtype=np.float64)


def fit_gaussian_rbf(centers: np.ndarray, values: np.ndarray, sigma: float, lam: float, weights=None):
    """Solve regularized low-rank Gaussian RBF (K + lam * diag(1/w)) W = values."""
    diff = centers[:, None, :] - centers[None, :, :]
    r2 = np.sum(diff * diff, axis=2)
    K = np.exp(-0.5 * r2 / (sigma * sigma))
    n = len(centers)
    if weights is None:
        reg = np.full(n, lam, dtype=np.float64)
    else:
        reg = lam / np.maximum(np.asarray(weights, dtype=np.float64), 0.1)
    A = K + np.diag(reg)
    W = np.linalg.solve(A, values)
    cond = float(np.linalg.cond(A))
    return W, cond


def eval_gaussian_rbf(pts: np.ndarray, centers: np.ndarray, W: np.ndarray, sigma: float) -> np.ndarray:
    diff = pts[:, None, :] - centers[None, :, :]
    r2 = np.sum(diff * diff, axis=2)
    K = np.exp(-0.5 * r2 / (sigma * sigma))
    return K @ W


def build_lowerface_mask(v: np.ndarray) -> np.ndarray:
    """Smooth C1 quintic mask strictly inside z in (1.39, 1.495), anterior lower face & submental floor."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    ax = np.abs(x)
    # Strict interior to apply_head_local_delta bounds (1.39, 1.495) with >= 2-3 mm zero margins
    mz = smoothstep5(z, 1.392, 1.406) * (1.0 - smoothstep5(z, 1.476, 1.492))
    # Anterior face & under-chin floor; neck sides/back (y >= -0.042) strictly frozen
    my = 1.0 - smoothstep5(y, -0.075, -0.042)
    # Lateral envelope
    mx = 1.0 - smoothstep5(ax, 0.068, 0.088)
    # Ear protection notch
    ear_x = smoothstep5(ax, 0.058, 0.068)
    ear_y = smoothstep5(y, -0.086, -0.074)
    ear_z = smoothstep5(z, 1.448, 1.460)
    m_ear = 1.0 - ear_x * ear_y * ear_z
    m = mz * my * mx * m_ear
    hard_zero = (z <= 1.390) | (z >= 1.495) | (m < 1e-5)
    m[hard_zero] = 0.0
    return m


def face_fold_check(v0: np.ndarray, v1: np.ndarray, tris: np.ndarray, active_v: np.ndarray):
    tri_act = np.any(active_v[tris], axis=1)
    t = tris[tri_act]
    if len(t) == 0:
        return {"checked_triangles": 0, "flipped_faces": 0, "degenerate_faces": 0, "min_normal_dot": 1.0}
    n0 = np.cross(v0[t[:, 1]] - v0[t[:, 0]], v0[t[:, 2]] - v0[t[:, 0]])
    n1 = np.cross(v1[t[:, 1]] - v1[t[:, 0]], v1[t[:, 2]] - v1[t[:, 0]])
    a0 = np.linalg.norm(n0, axis=1)
    a1 = np.linalg.norm(n1, axis=1)
    degen = int(np.sum((a0 > 1e-13) & (a1 <= 1e-13)))
    valid = (a0 > 1e-13) & (a1 > 1e-13)
    if np.any(valid):
        dots = np.sum(n0[valid] * n1[valid], axis=1) / (a0[valid] * a1[valid])
        flipped = int(np.sum(dots <= 0.0))
        min_dot = float(dots.min())
    else:
        flipped, min_dot = 0, 1.0
    return {
        "checked_triangles": int(len(t)),
        "flipped_faces": flipped,
        "degenerate_faces": degen,
        "min_normal_dot": round(min_dot, 6),
    }


def nearest_vertex_idx(pts: np.ndarray, query: np.ndarray) -> int:
    return int(np.argmin(np.sum((pts - query[None, :]) ** 2, axis=1)))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="FACE009 source-guided lower-face geometry fit")
    ap.add_argument("--scene", default=str(DEFAULT_SCENE))
    ap.add_argument("--out", required=True)
    ap.add_argument("--delta", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--landmarks", default=str(DEFAULT_LANDMARKS))
    ap.add_argument("--camera-json", default=str(DEFAULT_CAMERA))
    ap.add_argument("--guide-neutral", default=str(DEFAULT_GUIDE_NEU))
    ap.add_argument("--guide-expression", default=str(DEFAULT_GUIDE_EXP))
    ap.add_argument("--photo-npz", default=str(DEFAULT_PHOTO_NPZ))
    return ap.parse_args(argv)


def main():
    t_start = time.time()
    args = parse_args()
    scene_p = Path(args.scene).resolve()
    out_p = Path(args.out).resolve()
    delta_p = Path(args.delta).resolve()
    rep_p = Path(args.report).resolve()
    lm_p = Path(args.landmarks).resolve()
    cam_p = Path(args.camera_json).resolve()
    neu_p = Path(args.guide_neutral).resolve()
    exp_p = Path(args.guide_expression).resolve()
    photo_npz_p = Path(args.photo_npz).resolve()

    # Non-overwrite guard before touching any file
    if rep_p.exists() or out_p.exists() or delta_p.exists() or scene_p == out_p:
        print("Refusing overwrite of existing output/delta/report or scene==out", file=sys.stderr)
        sys.exit(2)

    # Load and verify pinned read-only helpers
    apply_mod, apply_sha = load_pinned_module(APPLY_HELPER_PATH, PINNED["apply_helper_sha256"], "apply_head_local_delta")
    f005_mod, f005_sha = load_pinned_module(FACE005_HELPER_PATH, PINNED["face005_helper_sha256"], "face005_helpers")
    f006_mod, f006_sha = load_pinned_module(FACE006_HELPER_PATH, PINNED["face006_helper_sha256"], "face006_helpers")
    sha256_file = f005_mod.sha256_file
    pct_stats = f005_mod.pct_stats
    eval_world_mesh = f006_mod.eval_world_mesh
    raw_mesh_fingerprint = f006_mod.raw_mesh_fingerprint
    extract_rim_loops = f006_mod.extract_rim_loops

    # Hash all external inputs
    scene_sha = sha256_file(str(scene_p)).lower()
    if scene_sha != PINNED["scene_sha256"]:
        raise RuntimeError(f"Pinned source scene SHA mismatch: {scene_sha} != {PINNED['scene_sha256']}")

    in_hashes = {
        "scene": scene_sha,
        "apply_head_local_delta": apply_sha,
        "face005_helper": f005_sha,
        "face006_helper": f006_sha,
        "landmarks_json": sha256_file(str(lm_p)).lower(),
        "camera_json": sha256_file(str(cam_p)).lower(),
        "photo_landmarks_npz": sha256_file(str(photo_npz_p)).lower(),
        "guide_neutral_obj": sha256_file(str(neu_p)).lower(),
        "guide_expression_obj": sha256_file(str(exp_p)).lower(),
    }

    # Load primary origin1 photo landmarks (exact affine-mapped original landmarks, distinct from redetections)
    photo_npz = np.load(str(photo_npz_p))
    if "src_mapped_to_aligned_px" not in photo_npz:
        raise RuntimeError(f"Missing src_mapped_to_aligned_px in {photo_npz_p}")
    src_photo_478 = np.asarray(photo_npz["src_mapped_to_aligned_px"], dtype=np.float64)
    if src_photo_478.shape != (478, 2) or not np.all(np.isfinite(src_photo_478)):
        raise RuntimeError(f"Invalid src_mapped_to_aligned_px shape/values: {src_photo_478.shape}")
    if not (src_photo_478[33, 0] < src_photo_478[133, 0] < src_photo_478[362, 0] < src_photo_478[263, 0]):
        raise RuntimeError("Source photo eye landmark X ordering failed monotonic left-to-right check")
    aligned_redetect_drift_px = None
    if "aligned_pts_px" in photo_npz:
        al_pts = np.asarray(photo_npz["aligned_pts_px"], dtype=np.float64)
        if al_pts.shape == (478, 2):
            dr = np.linalg.norm(src_photo_478 - al_pts, axis=1)
            aligned_redetect_drift_px = {
                "p50": round(float(np.percentile(dr, 50)), 4),
                "p90": round(float(np.percentile(dr, 90)), 4),
                "max": round(float(dr.max()), 4),
            }

    lm_data = json.loads(lm_p.read_text(encoding="utf-8"))
    cam_data = json.loads(cam_p.read_text(encoding="utf-8"))
    if lm_data.get("bfm_sha256", "").lower() != PINNED["bfm_sha256"]:
        raise RuntimeError(f"BFM SHA mismatch in landmarks JSON: {lm_data.get('bfm_sha256')}")

    mp_478 = np.asarray(lm_data["landmarks_478_xy"], dtype=np.float64)
    bfm_68_idx = np.asarray(lm_data["bfm_68_vertex_indices_zero_based"], dtype=np.int32)
    if mp_478.shape != (478, 2) or bfm_68_idx.shape != (68,):
        raise RuntimeError(f"Unexpected landmark shapes: mp={mp_478.shape}, bfm={bfm_68_idx.shape}")

    width, height = int(cam_data["resolution"][0]), int(cam_data["resolution"][1])
    if list(lm_data["image_size_wh"]) != [width, height]:
        raise RuntimeError(f"Resolution mismatch: lm={lm_data['image_size_wh']} vs cam={[width, height]}")
    ortho_scale = float(cam_data["camera_ortho_scale"])
    cam_mw = np.asarray(cam_data["camera_matrix_world"], dtype=np.float64)

    g_neu_verts = load_obj_vertices(neu_p)
    g_exp_verts = load_obj_vertices(exp_p)
    if g_neu_verts.shape != g_exp_verts.shape or int(bfm_68_idx.max()) >= len(g_neu_verts):
        raise RuntimeError(f"Guide OBJ mismatch: neu={g_neu_verts.shape}, exp={g_exp_verts.shape}")
    g_neu_68 = g_neu_verts[bfm_68_idx]
    g_exp_68 = g_exp_verts[bfm_68_idx]

    # Open Blender scene cleanly
    bpy.ops.wm.open_mainfile(filepath=str(scene_p))
    bpy.context.view_layer.update()
    dg0 = bpy.context.evaluated_depsgraph_get()

    body_obj = bpy.data.objects[BODY_OBJ]
    head_obj = bpy.data.objects[HEAD_OBJ]

    # Pre-apply exact state verification
    pre_co_f32, pre_tris, pre_attrs, pre_world_sha, pre_tri_sha = eval_body_snapshot(body_obj, dg0)
    pre_co = pre_co_f32.astype(np.float64)
    if len(pre_co) != PINNED["body_vertices"] or len(pre_tris) != PINNED["body_triangles"]:
        raise RuntimeError(f"Body topo mismatch: {len(pre_co)}v / {len(pre_tris)}tri")
    if pre_world_sha != PINNED["body_world_sha256"]:
        raise RuntimeError(f"Body world SHA mismatch: {pre_world_sha} != {PINNED['body_world_sha256']}")
    if pre_tri_sha != PINNED["body_tri_sha256"]:
        raise RuntimeError(f"Body tri SHA mismatch: {pre_tri_sha} != {PINNED['body_tri_sha256']}")

    pre_obj_names = set(bpy.data.objects.keys())
    pre_mesh_names = set(bpy.data.meshes.keys())
    pre_ng_names = set(bpy.data.node_groups.keys())
    pre_body_mods = [(m.name, m.type, bool(m.show_viewport), bool(m.show_render)) for m in body_obj.modifiers]
    pre_snap = snapshot_scene(dg0, raw_mesh_fingerprint, eval_world_mesh)

    if (
        pre_snap["garment_rest"] is None
        or pre_snap["garment_rest"]["sha256"] != PINNED["garment_rest_sha256"]
        or pre_snap["garment_rest"]["count"] != PINNED["garment_rest_count"]
    ):
        raise RuntimeError(f"Pre-apply garment rest field mismatch: {pre_snap['garment_rest']}")

    # Preserve zero-user packed images before any future save
    preserved_zero_user_imgs = []
    for im in bpy.data.images:
        if im.packed_file and im.users == 0 and not im.use_fake_user:
            im.use_fake_user = True
            preserved_zero_user_imgs.append(im.name)

    # 1) Actual 3D orbital rim loops on rawHead (in rawHead's own vertex index domain + matrix_world)
    n_head_raw = len(head_obj.data.vertices)
    sk = head_obj.data.shape_keys
    if sk is not None and len(sk.key_blocks) > 0:
        if not sk.use_relative:
            raise RuntimeError("Expected relative shape keys on rawHead")
        kb_coords = {}
        for kb in sk.key_blocks:
            buf = np.empty(n_head_raw * 3, np.float32)
            kb.data.foreach_get("co", buf)
            kb_coords[kb.name] = buf.reshape(-1, 3).astype(np.float64)
        basis_kb = sk.reference_key if sk.reference_key is not None else sk.key_blocks[0]
        raw_loc = kb_coords[basis_kb.name].copy()
        for kb in sk.key_blocks:
            if kb == basis_kb or kb.mute or abs(kb.value) == 0.0:
                continue
            ref_kb = kb.relative_key if kb.relative_key is not None else basis_kb
            raw_loc += float(kb.value) * (kb_coords[kb.name] - kb_coords[ref_kb.name])
    else:
        buf = np.empty(n_head_raw * 3, np.float32)
        head_obj.data.vertices.foreach_get("co", buf)
        raw_loc = buf.reshape(-1, 3).astype(np.float64)
    mw_head = np.array(head_obj.matrix_world, dtype=np.float64)
    w_head = raw_loc @ mw_head[:3, :3].T + mw_head[:3, 3]
    if len(w_head) != n_head_raw:
        raise RuntimeError(f"rawHead vertex count mismatch: {len(w_head)} != {n_head_raw}")
    rim_loops, _, _ = extract_rim_loops(head_obj, w_head)
    for _sign, _loop in rim_loops.items():
        if len(_loop) == 0 or int(_loop.min()) < 0 or int(_loop.max()) >= n_head_raw:
            raise RuntimeError(f"rawHead rim loop index out of raw domain [0, {n_head_raw})")
    rim_neg_pts = w_head[rim_loops[-1]]
    rim_pos_pts = w_head[rim_loops[1]]
    eye_rim_anchors = {
        "eye_neg_center": rim_neg_pts.mean(axis=0),
        "eye_neg_outer": rim_neg_pts[int(np.argmin(rim_neg_pts[:, 0]))],
        "eye_neg_inner": rim_neg_pts[int(np.argmax(rim_neg_pts[:, 0]))],
        "eye_pos_center": rim_pos_pts.mean(axis=0),
        "eye_pos_inner": rim_pos_pts[int(np.argmin(rim_pos_pts[:, 0]))],
        "eye_pos_outer": rim_pos_pts[int(np.argmax(rim_pos_pts[:, 0]))],
    }

    # Verify BFM +X/-X handedness from actual vertex coordinates (never guessed labels)
    bfm_eye_a_x = float(g_exp_68[36:42, 0].mean())
    bfm_eye_b_x = float(g_exp_68[42:48, 0].mean())
    bfm_x_flipped = bfm_eye_a_x > bfm_eye_b_x

    def bfm_idx(std_idx: int) -> int:
        if not bfm_x_flipped:
            return std_idx
        # Bilateral swap table if a guide ever had inverted X sign
        swap = {}
        for k in range(8):
            swap[k] = 16 - k
            swap[16 - k] = k
        swap.update({31: 35, 35: 31, 32: 34, 34: 32})
        swap.update({36: 45, 45: 36, 37: 44, 44: 37, 38: 43, 43: 38, 39: 42, 42: 39, 40: 47, 47: 40, 41: 46, 46: 41})
        swap.update({48: 54, 54: 48, 49: 53, 53: 49, 50: 52, 52: 50, 55: 59, 59: 55, 56: 58, 58: 56})
        swap.update({60: 64, 64: 60, 61: 63, 63: 61, 65: 67, 67: 65})
        return swap.get(std_idx, std_idx)

    bfm_eye_neg_ids = [bfm_idx(i) for i in range(36, 42)]
    bfm_eye_pos_ids = [bfm_idx(i) for i in range(42, 48)]
    if not (float(g_exp_68[bfm_eye_neg_ids, 0].mean()) < float(g_exp_68[bfm_eye_pos_ids, 0].mean())):
        raise RuntimeError("Coordinate handedness verification failed for BFM eye clusters")

    # 2) Ray-cast MediaPipe candidate landmarks onto actual evaluated Body
    body_bvh = BVHTree.FromPolygons(pre_co.tolist(), pre_tris.tolist())
    ray_specs = [
        # Stable nose alignment anchors (exact 0-px hit only)
        ("nose_root", 168, 27, False),
        ("nose_bridge_upper", 6, 28, False),
        ("nose_bridge_mid", 197, 29, False),
        ("nose_tip", 4, 30, False),
        ("nose_subnasale", 2, 33, False),
        ("nose_alar_neg", 98, 31, False),
        ("nose_alar_pos", 327, 35, False),
        # Eye corners (for independent cross-check against rawHead orbital rim loops)
        ("mp_eye_neg_outer", 33, 36, False),
        ("mp_eye_neg_inner", 133, 39, False),
        ("mp_eye_pos_inner", 362, 42, False),
        ("mp_eye_pos_outer", 263, 45, False),
        # Lower-face chin & jaw contour (allow documented tiny inward silhouette probe up to 3 px)
        ("chin_center", 152, 8, True),
        ("chin_neg_1", 148, 7, True),
        ("chin_pos_1", 377, 9, True),
        ("chin_neg_2", 176, 6, True),
        ("chin_pos_2", 400, 10, True),
        ("jaw_neg_1", 149, 5, True),
        ("jaw_pos_1", 378, 11, True),
        ("jaw_neg_2", 150, 4, True),
        ("jaw_pos_2", 379, 12, True),
        # Outer upper-lip vermilion anchors (exact 0-px hit only)
        ("ulip_center", 0, 51, False),
        ("ulip_neg_1", 37, 50, False),
        ("ulip_pos_1", 267, 52, False),
        ("ulip_neg_2", 39, 49, False),
        ("ulip_pos_2", 269, 53, False),
        # Mouth opening, corners, and lower lip monitoring/pins (exact 0-px hit only)
        ("inner_ulip_center", 13, 62, False),
        ("inner_ulip_neg", 81, 61, False),
        ("inner_ulip_pos", 311, 63, False),
        ("inner_llip_center", 14, 66, False),
        ("mouth_corner_neg", 61, 48, False),
        ("mouth_corner_pos", 291, 54, False),
        ("outer_llip_center", 17, 57, False),
    ]

    ray_results = {}
    for name, mp_i, bfm_std_i, allow_inward in ray_specs:
        u, v = float(mp_478[mp_i, 0]), float(mp_478[mp_i, 1])
        res = cast_body_landmark_ray(
            body_bvh, u, v, width, height, ortho_scale, cam_mw, allow_inward_probe=allow_inward
        )
        res["mp_index"] = int(mp_i)
        res["bfm_index"] = int(bfm_idx(bfm_std_i))
        ray_results[name] = res

    # Cross-check ray-cast MediaPipe eye corners against actual rawHead orbital rim corners
    eye_crosscheck_mm = {}
    for mp_name, rim_name in (
        ("mp_eye_neg_outer", "eye_neg_outer"),
        ("mp_eye_neg_inner", "eye_neg_inner"),
        ("mp_eye_pos_inner", "eye_pos_inner"),
        ("mp_eye_pos_outer", "eye_pos_outer"),
    ):
        r = ray_results[mp_name]
        if r["hit"]:
            d_mm = float(np.linalg.norm(r["world_m"] - eye_rim_anchors[rim_name]) * 1000.0)
            eye_crosscheck_mm[mp_name] = round(d_mm, 3)
        else:
            eye_crosscheck_mm[mp_name] = None

    # 3) Fit ONE common similarity transform (s, R, t) from stable upper-face anchors
    align_names, align_src, align_dst, align_w = [], [], [], []
    # Eye anchors from actual 3D rawHead orbital rims (high weight, zero socket-depth error)
    eye_pairs = [
        ("eye_neg_center", g_exp_68[bfm_eye_neg_ids].mean(axis=0), eye_rim_anchors["eye_neg_center"], 2.0),
        ("eye_pos_center", g_exp_68[bfm_eye_pos_ids].mean(axis=0), eye_rim_anchors["eye_pos_center"], 2.0),
        ("eye_neg_outer", g_exp_68[bfm_idx(36)], eye_rim_anchors["eye_neg_outer"], 1.2),
        ("eye_neg_inner", g_exp_68[bfm_idx(39)], eye_rim_anchors["eye_neg_inner"], 1.2),
        ("eye_pos_inner", g_exp_68[bfm_idx(42)], eye_rim_anchors["eye_pos_inner"], 1.2),
        ("eye_pos_outer", g_exp_68[bfm_idx(45)], eye_rim_anchors["eye_pos_outer"], 1.2),
    ]
    for nm, sp, dp, wt in eye_pairs:
        align_names.append(nm)
        align_src.append(sp)
        align_dst.append(dp)
        align_w.append(wt)

    # Nose anchors from validated Body ray hits
    for nm, wt in (
        ("nose_root", 1.0),
        ("nose_bridge_upper", 1.0),
        ("nose_bridge_mid", 1.0),
        ("nose_tip", 1.5),
        ("nose_subnasale", 1.5),
        ("nose_alar_neg", 1.0),
        ("nose_alar_pos", 1.0),
    ):
        r = ray_results[nm]
        if r["hit"]:
            align_names.append(nm)
            align_src.append(g_exp_68[r["bfm_index"]])
            align_dst.append(r["world_m"])
            align_w.append(wt)

    if len(align_names) < 8:
        raise RuntimeError(f"Insufficient validated upper-face alignment anchors: {len(align_names)}")

    align_src_arr = np.asarray(align_src, dtype=np.float64)
    align_dst_arr = np.asarray(align_dst, dtype=np.float64)
    align_w_arr = np.asarray(align_w, dtype=np.float64)
    scale_s, rot_R, trans_t = umeyama_similarity(align_src_arr, align_dst_arr, align_w_arr)

    # Apply ONE common transform to BOTH expression and neutral guides
    g_exp_68_aligned = apply_similarity(g_exp_68, scale_s, rot_R, trans_t)
    g_neu_68_aligned = apply_similarity(g_neu_68, scale_s, rot_R, trans_t)
    align_pred = apply_similarity(align_src_arr, scale_s, rot_R, trans_t)
    align_res_mm = np.linalg.norm(align_pred - align_dst_arr, axis=1) * 1000.0
    upper_rmse_mm = float(np.sqrt(np.mean(align_res_mm ** 2)))
    rot_angle_deg = float(math.degrees(math.acos(np.clip((np.trace(rot_R) - 1.0) * 0.5, -1.0, 1.0))))

    # 3b) Fit physically constrained weak-perspective reference pose (R in SO(3), uniform s, 2D t)
    # from stable upper-face 3D anchors -> primary origin1 photo 2D landmarks (mathematical input mapping only)
    failures = []
    wp_names, wp_3d, wp_2d, wp_w = [], [], [], []
    mp_eye_neg_contour = [33, 160, 158, 133, 153, 144]
    mp_eye_pos_contour = [362, 385, 387, 263, 373, 380]
    for nm, p3, p2, wt in (
        ("eye_neg_center", eye_rim_anchors["eye_neg_center"], src_photo_478[mp_eye_neg_contour].mean(axis=0), 2.0),
        ("eye_pos_center", eye_rim_anchors["eye_pos_center"], src_photo_478[mp_eye_pos_contour].mean(axis=0), 2.0),
        ("eye_neg_outer", eye_rim_anchors["eye_neg_outer"], src_photo_478[33], 1.2),
        ("eye_neg_inner", eye_rim_anchors["eye_neg_inner"], src_photo_478[133], 1.2),
        ("eye_pos_inner", eye_rim_anchors["eye_pos_inner"], src_photo_478[362], 1.2),
        ("eye_pos_outer", eye_rim_anchors["eye_pos_outer"], src_photo_478[263], 1.2),
    ):
        wp_names.append(nm)
        wp_3d.append(p3)
        wp_2d.append(p2)
        wp_w.append(wt)

    for nm, wt in (
        ("nose_root", 1.0),
        ("nose_bridge_upper", 1.0),
        ("nose_bridge_mid", 1.0),
        ("nose_tip", 1.5),
        ("nose_subnasale", 1.5),
        ("nose_alar_neg", 1.0),
        ("nose_alar_pos", 1.0),
    ):
        r = ray_results[nm]
        if r["hit"]:
            wp_names.append(nm)
            wp_3d.append(r["world_m"])
            wp_2d.append(src_photo_478[r["mp_index"]])
            wp_w.append(wt)

    if len(wp_names) < 8:
        raise RuntimeError(f"Insufficient validated upper-face photo pose anchors: {len(wp_names)}")

    wp_3d_arr = np.asarray(wp_3d, dtype=np.float64)
    wp_2d_arr = np.asarray(wp_2d, dtype=np.float64)
    wp_w_arr = np.asarray(wp_w, dtype=np.float64)
    wp_fit = fit_weak_perspective_pose(wp_3d_arr, wp_2d_arr, wp_w_arr)
    wp_scale = wp_fit["scale_px_per_m"]
    wp_R = wp_fit["R"]
    wp_t = wp_fit["t_px"]
    wp_mu3d = wp_fit["mu_3d_m"]
    wp_euler = wp_fit["euler_deg"]

    # Reject degenerate or implausible weak-perspective pose fits
    if not (1800.0 <= wp_scale <= 6500.0):
        failures.append(f"implausible_photo_scale_px_per_m:{wp_scale:.2f}")
    if abs(wp_fit["det_R"] - 1.0) > 1e-6 or wp_fit["ortho_err"] > 1e-6:
        failures.append(f"non_orthonormal_photo_R:det={wp_fit['det_R']:.6f},err={wp_fit['ortho_err']:.2e}")
    if abs(wp_euler["pitch_x_deg"]) > 30.0 or abs(wp_euler["yaw_z_deg"]) > 30.0 or abs(wp_euler["roll_y_deg"]) > 20.0:
        failures.append(f"implausible_photo_pose_deg:{wp_euler}")
    if wp_fit["rmse_px"] > 18.0:
        failures.append(f"poor_upperface_photo_rmse_px:{wp_fit['rmse_px']:.3f}")
    if abs(wp_fit["m_xz_det"]) < 0.60 or wp_fit["m_xz_cond"] > 3.0:
        failures.append(f"ill_conditioned_xz_inversion:det={wp_fit['m_xz_det']:.4f},cond={wp_fit['m_xz_cond']:.3f}")
    if wp_fit["jacobian_cond"] > 200.0:
        failures.append(f"ill_conditioned_pose_jacobian:{wp_fit['jacobian_cond']:.2f}")

    # 4) Build primary-photo-driven lower-face control anchors (X/Z only, dY = 0 strictly)
    control_log = {}
    raw_photo_deltas = {}

    # 4a) Macro chin / jawline control anchors (bilateral symmetry-safe selection)
    macro_centers, macro_deltas, macro_weights = [], [], []
    jaw_candidates = [
        ("chin_center", None),
        ("chin_neg_1", "chin_pos_1"),
        ("chin_neg_2", "chin_pos_2"),
        ("jaw_neg_1", "jaw_pos_1"),
        ("jaw_neg_2", "jaw_pos_2"),
    ]
    active_jaw_names = []
    for left_nm, right_nm in jaw_candidates:
        if right_nm is None:
            pair = [left_nm]
        else:
            r_l, r_r = ray_results[left_nm], ray_results[right_nm]
            if not (r_l["hit"] and r_r["hit"]):
                for nm in (left_nm, right_nm):
                    control_log[nm] = {"used": False, "reason": "unpaired_bilateral_miss"}
                continue
            pair = [left_nm, right_nm]

        for nm in pair:
            r = ray_results[nm]
            if not r["hit"]:
                control_log[nm] = {"used": False, "reason": r.get("reason", "miss")}
                continue
            p_nat = r["world_m"]
            if not (1.396 <= p_nat[2] <= 1.488):
                control_log[nm] = {"used": False, "reason": f"z_out_of_control_band:{p_nat[2]:.4f}"}
                continue
            q_photo = src_photo_478[r["mp_index"]]
            q_proj = project_weak_perspective(p_nat[None, :], wp_scale, wp_R, wp_t, wp_mu3d)[0]
            duv_px = q_photo - q_proj
            d_photo = invert_photo_residual_xz(duv_px, wp_scale, wp_R)
            raw_photo_deltas[nm] = d_photo
            # Conservative damping on X/Z; Y strictly 0 (monocular depth unsupported)
            dx = float(np.clip(d_photo[0] * JAW_BLEND_XZ, -JAW_MAX_DX_M, JAW_MAX_DX_M))
            dy = 0.0
            dz = float(np.clip(d_photo[2] * JAW_BLEND_XZ, JAW_DZ_RANGE_M[0], JAW_DZ_RANGE_M[1]))
            d_req = np.array([dx, dy, dz], dtype=np.float64)
            dn = float(np.linalg.norm(d_req))
            if dn > ANCHOR_CAP_M:
                d_req = d_req * (ANCHOR_CAP_M / dn)
            wt = 0.65 if r["status"] == "INWARD_SHIFT_HIT" else 1.0
            macro_centers.append(p_nat)
            macro_deltas.append(d_req)
            macro_weights.append(wt)
            active_jaw_names.append(nm)
            p_exp_diag = g_exp_68_aligned[r["bfm_index"]]
            control_log[nm] = {
                "used": True,
                "band": "macro_jaw",
                "source_evidence": "primary_photo_weak_perspective_xz",
                "ray_status": r["status"],
                "shift_px": r["shift_px"],
                "native_3d_m": np.round(p_nat, 5).tolist(),
                "photo_target_px": np.round(q_photo, 3).tolist(),
                "projected_native_px": np.round(q_proj, 3).tolist(),
                "photo_residual_px": np.round(duv_px, 3).tolist(),
                "raw_photo_delta_xz_mm": np.round(d_photo * 1000.0, 3).tolist(),
                "requested_delta_mm": np.round(d_req * 1000.0, 3).tolist(),
                "guide_diagnostic_delta_mm": np.round((p_exp_diag - p_nat) * 1000.0, 3).tolist(),
                "weight": wt,
            }

    # Add zero-displacement boundary pins for macro RBF (keeps nose, mouth opening, upper cheeks fixed)
    macro_pin_names = [
        "nose_subnasale",
        "nose_alar_neg",
        "nose_alar_pos",
        "inner_ulip_center",
        "inner_llip_center",
        "mouth_corner_neg",
        "mouth_corner_pos",
    ]
    for nm in macro_pin_names:
        r = ray_results[nm]
        if r["hit"]:
            macro_centers.append(r["world_m"])
            macro_deltas.append(np.zeros(3, dtype=np.float64))
            macro_weights.append(1.4)
            control_log[f"pin_macro_{nm}"] = {
                "used": True,
                "band": "macro_zero_pin",
                "native_3d_m": np.round(r["world_m"], 5).tolist(),
                "requested_delta_mm": [0.0, 0.0, 0.0],
            }

    # Add geometric lower/lateral boundary zero pins strictly on the mask perimeter
    for p_nm, pt in (
        ("boundary_neck_front", np.array([0.0, -0.058, 1.391], dtype=np.float64)),
        ("boundary_ear_neg", np.array([-0.072, -0.072, 1.460], dtype=np.float64)),
        ("boundary_ear_pos", np.array([0.072, -0.072, 1.460], dtype=np.float64)),
    ):
        macro_centers.append(pt)
        macro_deltas.append(np.zeros(3, dtype=np.float64))
        macro_weights.append(1.2)

    if len(active_jaw_names) < 3:
        failures.append(f"insufficient_validated_jaw_anchors:{len(active_jaw_names)}")

    macro_centers_arr = np.asarray(macro_centers, dtype=np.float64)
    macro_deltas_arr = np.asarray(macro_deltas, dtype=np.float64)
    macro_weights_arr = np.asarray(macro_weights, dtype=np.float64)
    W_macro, cond_macro = fit_gaussian_rbf(
        macro_centers_arr, macro_deltas_arr, SIGMA_MACRO_M, LAMBDA_MACRO, weights=macro_weights_arr
    )

    # 4b) Mouth-relative primary-photo upper-lip vermilion band (anchored to current inner upper lip, dY = 0)
    lip_centers, lip_deltas, lip_weights = [], [], []
    active_lip_names = []
    r_inner_ulip = ray_results["inner_ulip_center"]
    r_inner_llip = ray_results["inner_llip_center"]
    if not (r_inner_ulip["hit"] and r_inner_llip["hit"]):
        failures.append("missing_inner_lip_reference_hits")
        q_photo_inner_ulip = np.zeros(2, dtype=np.float64)
        q_proj_inner_ulip = np.zeros(2, dtype=np.float64)
        y_lip_ref = -0.125
    else:
        q_photo_inner_ulip = src_photo_478[r_inner_ulip["mp_index"]]
        q_proj_inner_ulip = project_weak_perspective(r_inner_ulip["world_m"][None, :], wp_scale, wp_R, wp_t, wp_mu3d)[0]
        y_lip_ref = float(r_inner_ulip["world_m"][1])

    for nm in ("ulip_center", "ulip_neg_1", "ulip_pos_1", "ulip_neg_2", "ulip_pos_2"):
        r = ray_results[nm]
        if not r["hit"]:
            control_log[nm] = {"used": False, "reason": r.get("reason", "miss")}
            continue
        p_nat = r["world_m"]
        q_photo = src_photo_478[r["mp_index"]]
        q_proj = project_weak_perspective(p_nat[None, :], wp_scale, wp_R, wp_t, wp_mu3d)[0]
        # Mouth-relative outer-to-inner upper-lip photo shape difference (preserves native open-lip gap/corners)
        duv_lip = (q_photo - q_photo_inner_ulip) - (q_proj - q_proj_inner_ulip)
        d_lip_photo = invert_photo_residual_xz(duv_lip, wp_scale, wp_R)
        raw_photo_deltas[nm] = d_lip_photo
        # Macro contribution already present at this lip point
        d_macro_here = eval_gaussian_rbf(p_nat[None, :], macro_centers_arr, W_macro, SIGMA_MACRO_M)[0]

        dx = float(np.clip(d_lip_photo[0] * LIP_BLEND_XZ, -LIP_MAX_DX_M, LIP_MAX_DX_M))
        dy = 0.0
        dz = float(np.clip(d_lip_photo[2] * LIP_BLEND_XZ, LIP_DZ_RANGE_M[0], LIP_DZ_RANGE_M[1]))
        d_total_req = np.array([dx, dy, dz], dtype=np.float64)
        dn = float(np.linalg.norm(d_total_req))
        if dn > ANCHOR_CAP_M:
            d_total_req = d_total_req * (ANCHOR_CAP_M / dn)

        # Residual target for lip band so total = macro + lip matches d_total_req
        d_lip_res = d_total_req - d_macro_here
        lip_centers.append(p_nat)
        lip_deltas.append(d_lip_res)
        lip_weights.append(1.0)
        active_lip_names.append(nm)
        control_log[nm] = {
            "used": True,
            "band": "upper_lip",
            "source_evidence": "primary_photo_mouth_relative_xz",
            "native_3d_m": np.round(p_nat, 5).tolist(),
            "photo_outer_minus_inner_px": np.round(q_photo - q_photo_inner_ulip, 3).tolist(),
            "proj_outer_minus_inner_px": np.round(q_proj - q_proj_inner_ulip, 3).tolist(),
            "mouth_anchored_lip_residual_px": np.round(duv_lip, 3).tolist(),
            "raw_photo_lip_delta_xz_mm": np.round(d_lip_photo * 1000.0, 3).tolist(),
            "requested_total_delta_mm": np.round(d_total_req * 1000.0, 3).tolist(),
        }

    # Honest check: verify photo evidence supports at least one intended lower-face improvement without cosmetic fudge
    chin_photo_dz_mm = float(raw_photo_deltas["chin_center"][2] * 1000.0) if "chin_center" in raw_photo_deltas else 0.0
    jaw_photo_narrow_mm = (
        float((raw_photo_deltas["jaw_neg_1"][0] - raw_photo_deltas["jaw_pos_1"][0]) * 1000.0)
        if ("jaw_neg_1" in raw_photo_deltas and "jaw_pos_1" in raw_photo_deltas)
        else 0.0
    )
    ulip_photo_dz_mm = float(raw_photo_deltas["ulip_center"][2] * 1000.0) if "ulip_center" in raw_photo_deltas else 0.0
    photo_direction_summary = {
        "chin_photo_lift_z_mm": round(chin_photo_dz_mm, 3),
        "jaw_photo_narrowing_mm": round(jaw_photo_narrow_mm, 3),
        "upper_lip_photo_lift_z_mm": round(ulip_photo_dz_mm, 3),
        "supports_chin_shortening": chin_photo_dz_mm > 0.1,
        "supports_jaw_narrowing": jaw_photo_narrow_mm > 0.1,
        "supports_upper_lip_fullness": ulip_photo_dz_mm > 0.1,
    }
    if chin_photo_dz_mm <= 0.1 and jaw_photo_narrow_mm <= 0.1 and ulip_photo_dz_mm <= 0.1:
        failures.append("contradictory_or_absent_photo_evidence")

    # Zero-pins for lip band: inner lip opening, mouth corners, subnasale
    for nm in (
        "inner_ulip_center",
        "inner_ulip_neg",
        "inner_ulip_pos",
        "inner_llip_center",
        "mouth_corner_neg",
        "mouth_corner_pos",
        "nose_subnasale",
    ):
        r = ray_results[nm]
        if r["hit"]:
            p_pin = r["world_m"]
            d_macro_here = eval_gaussian_rbf(p_pin[None, :], macro_centers_arr, W_macro, SIGMA_MACRO_M)[0]
            lip_centers.append(p_pin)
            # Cancel any small residual macro leak at inner lip / subnasale
            lip_deltas.append(-d_macro_here)
            lip_weights.append(1.8)

    if len(active_lip_names) >= 3:
        lip_centers_arr = np.asarray(lip_centers, dtype=np.float64)
        lip_deltas_arr = np.asarray(lip_deltas, dtype=np.float64)
        lip_weights_arr = np.asarray(lip_weights, dtype=np.float64)
        W_lip, cond_lip = fit_gaussian_rbf(
            lip_centers_arr, lip_deltas_arr, SIGMA_LIP_M, LAMBDA_LIP, weights=lip_weights_arr
        )
    else:
        lip_centers_arr = np.zeros((0, 3), dtype=np.float64)
        W_lip = np.zeros((0, 3), dtype=np.float64)
        cond_lip = 0.0

    # 5) Evaluate smooth masked displacement field on evaluated Body
    mask = build_lowerface_mask(pre_co)
    act_idx = np.flatnonzero(mask > 0.0)
    delta_f64 = np.zeros_like(pre_co, dtype=np.float64)

    if len(act_idx) > 0:
        pts_act = pre_co[act_idx]
        d_macro = eval_gaussian_rbf(pts_act, macro_centers_arr, W_macro, SIGMA_MACRO_M)
        if len(W_lip) > 0:
            # Gate lip band to exterior lip surface so deep oral cavity stays untouched
            lip_front_gate = 1.0 - smoothstep5(pts_act[:, 1], y_lip_ref + 0.001, y_lip_ref + 0.009)
            d_lip = eval_gaussian_rbf(pts_act, lip_centers_arr, W_lip, SIGMA_LIP_M) * lip_front_gate[:, None]
        else:
            d_lip = np.zeros_like(d_macro)
        delta_f64[act_idx] = (d_macro + d_lip) * mask[act_idx, None]

    # Enforce hard outside-mask and apply_head_local_delta z bounds
    outside = (mask == 0.0) | (pre_co[:, 2] <= 1.390) | (pre_co[:, 2] >= 1.495)
    delta_f64[outside] = 0.0

    # Smooth global cap enforcement (preserves C1 interior smoothness, no per-vertex kinks)
    raw_max_m = float(np.linalg.norm(delta_f64, axis=1).max())
    cap_scale = 1.0
    if raw_max_m > MAX_DISP_M:
        cap_scale = (MAX_DISP_M * 0.995) / raw_max_m
        delta_f64 *= cap_scale

    # Bounded smooth backtracking if any triangle flips under float32 quantization
    alpha_used = 1.0
    pre_fold = None
    delta_f32 = None
    for alpha in (1.0, 0.85, 0.70, 0.55):
        cand = (delta_f64 * alpha).astype(np.float32)
        cand[outside] = 0.0
        cand_v1 = (pre_co_f32 + cand).astype(np.float64)
        moved = np.linalg.norm(cand, axis=1) > 0.0
        fold = face_fold_check(pre_co, cand_v1, pre_tris, moved)
        pre_fold = fold
        if fold["flipped_faces"] == 0 and fold["degenerate_faces"] == 0:
            alpha_used = alpha
            delta_f32 = cand
            break
    if delta_f32 is None:
        failures.append(f"pre_apply_face_fold_failed:{pre_fold}")
        delta_f32 = np.zeros_like(pre_co_f32)

    if not np.all(np.isfinite(delta_f32)):
        failures.append("non_finite_delta")
    max_cand_mm = float(np.linalg.norm(delta_f32.astype(np.float64), axis=1).max() * 1000.0)
    if max_cand_mm > (MAX_DISP_M * 1000.0 + 1e-4):
        failures.append(f"max_disp_exceeded_3mm:{max_cand_mm:.4f}")
    if max_cand_mm < MIN_MEANINGFUL_MM:
        failures.append(f"correction_too_small_mm:{max_cand_mm:.4f}")

    # 6) Install via read-only SHA-pinned apply_head_local_delta.apply() ONLY if pre-checks pass
    apply_res = None
    whitelisted_new = {}
    post_fold = None
    protected = {}
    post_metrics = {}
    out_hashes = {}

    if not failures:
        delta_p.parent.mkdir(parents=True, exist_ok=True)
        np.save(str(delta_p), delta_f32)
        delta_sha_upper = sha256_file(str(delta_p)).upper()
        try:
            delta_param = delta_p.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            delta_param = str(delta_p.resolve())

        try:
            apply_res = apply_mod.apply(
                {
                    "body_world_sha256": pre_world_sha,
                    "delta": delta_param,
                    "delta_sha256": delta_sha_upper,
                }
            )
        except Exception as exc:
            failures.append(f"apply_helper_exception:{type(exc).__name__}:{exc}")
            if delta_p.exists():
                delta_p.unlink()

    if not failures and apply_res is not None:
        # Diff exact newly added names (preserving any pre-existing JAW002 helper/node/mod untouched!)
        post_obj_names = set(bpy.data.objects.keys())
        post_mesh_names = set(bpy.data.meshes.keys())
        post_ng_names = set(bpy.data.node_groups.keys())
        post_body_mods = [(m.name, m.type, bool(m.show_viewport), bool(m.show_render)) for m in body_obj.modifiers]

        added_objs = sorted(post_obj_names - pre_obj_names)
        added_meshes = sorted(post_mesh_names - pre_mesh_names)
        added_ngs = sorted(post_ng_names - pre_ng_names)
        removed_objs = sorted(pre_obj_names - post_obj_names)
        removed_meshes = sorted(pre_mesh_names - post_mesh_names)
        removed_ngs = sorted(pre_ng_names - post_ng_names)

        if len(added_objs) != 1 or len(added_meshes) != 1 or len(added_ngs) != 1:
            failures.append(f"unexpected_added_datablocks:o={added_objs},m={added_meshes},ng={added_ngs}")
        if removed_objs or removed_meshes or removed_ngs:
            failures.append(f"old_datablocks_removed:o={removed_objs},m={removed_meshes},ng={removed_ngs}")
        if len(post_body_mods) != len(pre_body_mods) + 1 or post_body_mods[:-1] != pre_body_mods:
            failures.append("existing_body_modifiers_altered")
        else:
            whitelisted_new = {
                "object": added_objs[0] if len(added_objs) == 1 else None,
                "mesh": added_meshes[0] if len(added_meshes) == 1 else None,
                "node_group": added_ngs[0] if len(added_ngs) == 1 else None,
                "body_modifier": post_body_mods[-1][0],
            }

        # Post-apply full depsgraph evaluation and invariant verification
        bpy.context.view_layer.update()
        dg1 = bpy.context.evaluated_depsgraph_get()
        post_co_f32, post_tris, post_attrs, post_world_sha, post_tri_sha = eval_body_snapshot(body_obj, dg1)
        post_co = post_co_f32.astype(np.float64)
        post_snap = snapshot_scene(dg1, raw_mesh_fingerprint, eval_world_mesh, exclude_objs=tuple(added_objs))

        actual = post_co - pre_co
        a_norms = np.linalg.norm(actual, axis=1)
        writeback_err_um = float(np.linalg.norm(actual - delta_f32.astype(np.float64), axis=1).max() * 1e6)
        post_fold = face_fold_check(pre_co, post_co, post_tris, a_norms > 1e-8)

        # Verify every pre-existing mesh except Body's single newly appended modifier tuple
        other_meshes_exact = True
        body_raw_exact = False
        for mname, pre_fp in pre_snap["meshes"].items():
            post_fp = post_snap["meshes"].get(mname)
            if post_fp is None:
                other_meshes_exact = False
                continue
            if mname == BODY_OBJ:
                # Compare all raw_mesh_fingerprint fields except index 8 (modifiers list, verified above)
                body_raw_exact = (pre_fp[:8] == post_fp[:8]) and (pre_fp[9:] == post_fp[9:])
            else:
                if pre_fp != post_fp:
                    other_meshes_exact = False

        old_ngs_exact = all(post_snap["node_groups"].get(k) == v for k, v in pre_snap["node_groups"].items())

        bz = pre_co[:, 2]
        protected = {
            "body_vertex_count_exact": len(post_co) == PINNED["body_vertices"],
            "body_triangle_count_exact": len(post_tris) == PINNED["body_triangles"],
            "body_triangles_array_exact": bool(np.array_equal(pre_tris, post_tris)),
            "body_tri_sha256_exact": post_tri_sha == PINNED["body_tri_sha256"],
            "body_tri_sha256": post_tri_sha,
            "body_world_sha256_after": post_world_sha,
            "body_transform_identity": bool(np.allclose(np.array(body_obj.matrix_world), np.eye(4), atol=1e-7)),
            "body_attributes_preserved": bool(set(pre_attrs).issubset(set(post_attrs))),
            "writeback_error_um": round(writeback_err_um, 5),
            "outside_mask_max_um": round(float(a_norms[outside].max(initial=0.0) * 1e6), 5),
            "z_le_1_39_max_um": round(float(a_norms[bz <= 1.39].max(initial=0.0) * 1e6), 5),
            "z_ge_1_495_max_um": round(float(a_norms[bz >= 1.495].max(initial=0.0) * 1e6), 5),
            "neck_1_36_1_39_max_um": round(float(a_norms[(bz >= 1.36) & (bz <= 1.39)].max(initial=0.0) * 1e6), 5),
            "crown_ge_1_645_max_um": round(float(a_norms[bz >= 1.645].max(initial=0.0) * 1e6), 5),
            "post_apply_fold_check": post_fold,
            "body_raw_mesh_exact": body_raw_exact,
            "all_other_meshes_including_old_pointcache_exact": other_meshes_exact,
            "old_node_groups_exact": old_ngs_exact,
            "curves_exact": pre_snap["curves"] == post_snap["curves"],
            "rigs_exact": pre_snap["rigs"] == post_snap["rigs"],
            "materials_exact": pre_snap["materials"] == post_snap["materials"],
            "images_exact": pre_snap["images"] == post_snap["images"],
            "worlds_exact": pre_snap["worlds"] == post_snap["worlds"],
            "eyes_eval_exact": pre_snap["eyes_eval"] == post_snap["eyes_eval"],
            "garment_rest_field_exact": pre_snap["garment_rest"] == post_snap["garment_rest"],
            "preserved_zero_user_packed_images": preserved_zero_user_imgs,
        }

        if not (
            protected["body_vertex_count_exact"]
            and protected["body_triangle_count_exact"]
            and protected["body_triangles_array_exact"]
            and protected["body_tri_sha256_exact"]
        ):
            failures.append("body_canonical_topology_changed")
        if not protected["body_transform_identity"] or not protected["body_attributes_preserved"]:
            failures.append("body_transform_or_attrs_changed")
        if writeback_err_um > 0.3:
            failures.append(f"writeback_error_exceeded:{writeback_err_um:.4f}um")
        if max(
            protected["outside_mask_max_um"],
            protected["z_le_1_39_max_um"],
            protected["z_ge_1_495_max_um"],
            protected["neck_1_36_1_39_max_um"],
            protected["crown_ge_1_645_max_um"],
        ) > 3.0:
            failures.append("frozen_region_moved_over_3um")
        if post_fold["flipped_faces"] > 0 or post_fold["degenerate_faces"] > 0:
            failures.append(f"post_apply_face_fold:{post_fold}")
        for key in (
            "body_raw_mesh_exact",
            "all_other_meshes_including_old_pointcache_exact",
            "old_node_groups_exact",
            "curves_exact",
            "rigs_exact",
            "materials_exact",
            "images_exact",
            "worlds_exact",
            "eyes_eval_exact",
            "garment_rest_field_exact",
        ):
            if not protected[key]:
                failures.append(f"invariant_failed:{key}")

        # 7) Quantitative before/after anatomical metrics & photo residuals on actual evaluated Body
        iu_hit = ray_results["inner_ulip_center"]
        iu_vid = nearest_vertex_idx(pre_co, iu_hit["world_m"]) if iu_hit["hit"] else None
        iu_proj_bef = project_weak_perspective(pre_co[iu_vid : iu_vid + 1], wp_scale, wp_R, wp_t, wp_mu3d)[0] if iu_vid is not None else None
        iu_proj_aft = project_weak_perspective(post_co[iu_vid : iu_vid + 1], wp_scale, wp_R, wp_t, wp_mu3d)[0] if iu_vid is not None else None
        iu_photo_q = src_photo_478[iu_hit["mp_index"]] if iu_hit["hit"] else None

        def anchor_delta_report(nm):
            r = ray_results[nm]
            if not r["hit"]:
                return None
            vid = nearest_vertex_idx(pre_co, r["world_m"])
            q_ph = src_photo_478[r["mp_index"]]
            q_bef = project_weak_perspective(pre_co[vid : vid + 1], wp_scale, wp_R, wp_t, wp_mu3d)[0]
            q_aft = project_weak_perspective(post_co[vid : vid + 1], wp_scale, wp_R, wp_t, wp_mu3d)[0]
            res_bef = q_ph - q_bef
            res_aft = q_ph - q_aft
            entry = {
                "vertex_id": vid,
                "before_m": np.round(pre_co[vid], 5).tolist(),
                "after_m": np.round(post_co[vid], 5).tolist(),
                "actual_delta_mm": np.round(actual[vid] * 1000.0, 3).tolist(),
                "actual_norm_mm": round(float(a_norms[vid] * 1000.0), 3),
                "photo_residual_before_px": np.round(res_bef, 3).tolist(),
                "photo_residual_after_px": np.round(res_aft, 3).tolist(),
                "photo_residual_before_norm_px": round(float(np.linalg.norm(res_bef)), 3),
                "photo_residual_after_norm_px": round(float(np.linalg.norm(res_aft)), 3),
            }
            if nm.startswith("ulip_") and iu_photo_q is not None:
                m_bef = (q_ph - iu_photo_q) - (q_bef - iu_proj_bef)
                m_aft = (q_ph - iu_photo_q) - (q_aft - iu_proj_aft)
                entry["mouth_rel_photo_residual_before_px"] = np.round(m_bef, 3).tolist()
                entry["mouth_rel_photo_residual_after_px"] = np.round(m_aft, 3).tolist()
            return entry

        anchor_actuals = {nm: anchor_delta_report(nm) for nm in (
            "chin_center", "chin_neg_1", "chin_pos_1", "chin_neg_2", "chin_pos_2",
            "jaw_neg_1", "jaw_pos_1", "jaw_neg_2", "jaw_pos_2",
            "ulip_center", "ulip_neg_1", "ulip_pos_1", "inner_ulip_center", "inner_llip_center",
            "mouth_corner_neg", "mouth_corner_pos", "outer_llip_center", "nose_subnasale",
        )}

        # Mouth opening preservation check
        iu, il = anchor_actuals["inner_ulip_center"], anchor_actuals["inner_llip_center"]
        if iu and il:
            gap_before = (iu["before_m"][2] - il["before_m"][2]) * 1000.0
            gap_after = (iu["after_m"][2] - il["after_m"][2]) * 1000.0
            gap_drift = abs(gap_after - gap_before)
            if gap_drift > MAX_MOUTH_GAP_DRIFT_MM:
                failures.append(f"mouth_opening_gap_drift_mm:{gap_drift:.3f}")
        else:
            gap_before, gap_after, gap_drift = None, None, None

        ul, ch = anchor_actuals["ulip_center"], anchor_actuals["chin_center"]
        ulip_h_before = ((ul["before_m"][2] - iu["before_m"][2]) * 1000.0) if (ul and iu) else None
        ulip_h_after = ((ul["after_m"][2] - iu["after_m"][2]) * 1000.0) if (ul and iu) else None
        jn1, jp1 = anchor_actuals["jaw_neg_1"], anchor_actuals["jaw_pos_1"]
        jaw_w_before = ((jp1["before_m"][0] - jn1["before_m"][0]) * 1000.0) if (jn1 and jp1) else None
        jaw_w_after = ((jp1["after_m"][0] - jn1["after_m"][0]) * 1000.0) if (jn1 and jp1) else None

        moved_mask = a_norms > 1e-6
        post_metrics = {
            "displacement_mm": {
                "max": round(float(a_norms.max() * 1000.0), 4),
                "max_abs_dy_mm": round(float(np.abs(actual[:, 1]).max() * 1000.0), 5),
                "active_vertices": int(moved_mask.sum()),
                "active_stats_mm": pct_stats((a_norms[moved_mask] * 1000.0).tolist()) if np.any(moved_mask) else {},
            },
            "eye_ipd_raw_rim_mm": round(
                float(np.linalg.norm(eye_rim_anchors["eye_pos_center"] - eye_rim_anchors["eye_neg_center"]) * 1000.0), 3
            ),
            "chin_center_lift_z_mm": round(ch["actual_delta_mm"][2], 3) if ch else None,
            "jaw_width_bfm5_11_before_mm": round(jaw_w_before, 3) if jaw_w_before is not None else None,
            "jaw_width_bfm5_11_after_mm": round(jaw_w_after, 3) if jaw_w_after is not None else None,
            "upper_lip_vermilion_h_before_mm": round(ulip_h_before, 3) if ulip_h_before is not None else None,
            "upper_lip_vermilion_h_after_mm": round(ulip_h_after, 3) if ulip_h_after is not None else None,
            "mouth_opening_gap_before_mm": round(gap_before, 3) if gap_before is not None else None,
            "mouth_opening_gap_after_mm": round(gap_after, 3) if gap_after is not None else None,
            "mouth_opening_gap_drift_mm": round(gap_drift, 3) if gap_drift is not None else None,
            "anchor_actuals": anchor_actuals,
        }

        if not failures:
            out_p.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(out_p))
            out_hashes = {
                "out_blend": sha256_file(str(out_p)).lower(),
                "delta_npy": delta_sha_upper.lower(),
            }
        else:
            if delta_p.exists():
                delta_p.unlink()

    # Build comprehensive JSON provenance report (UTF-8)
    ray_summary = {}
    for nm, r in ray_results.items():
        ray_summary[nm] = {
            "mp_index": r["mp_index"],
            "bfm_index": r["bfm_index"],
            "hit": r["hit"],
            "status": r["status"],
            "uncertain": r["uncertain"],
            "shift_px": r["shift_px"],
            "pixel_uv": r["pixel_uv"],
            "sampled_uv": r["sampled_uv"],
            "ndot": r["ndot"],
            "world_m": np.round(r["world_m"], 5).tolist() if r["world_m"] is not None else None,
            "reason": r.get("reason"),
        }

    T_4x4 = np.eye(4, dtype=np.float64)
    T_4x4[:3, :3] = scale_s * rot_R
    T_4x4[:3, 3] = trans_t

    report = {
        "task_id": "FACE009-PHOTO-PATCH-001",
        "status": "SAVED_PENDING_VISUAL_QA" if not failures else "FAILED_NOT_SAVED",
        "failures": failures,
        "elapsed_seconds": round(time.time() - t_start, 3),
        "method": (
            "Primary-photo-driven two-band low-rank Gaussian RBF (macro chin/jaw + mouth-relative outer upper-lip) "
            "from SO(3)+uniform-scale weak-perspective upper-face reference pose fit (src_mapped_to_aligned_px), "
            "X/Z residuals only with dY=0, C1 quintic mask in z=(1.39,1.495), installed via read-only apply_head_local_delta.py"
        ),
        "technical_cxm_parameters": {
            "max_disp_mm": MAX_DISP_M * 1000.0,
            "anchor_cap_mm": ANCHOR_CAP_M * 1000.0,
            "jaw_blend_xz": JAW_BLEND_XZ,
            "jaw_blend_y": JAW_BLEND_Y,
            "lip_blend_xz": LIP_BLEND_XZ,
            "lip_blend_y": LIP_BLEND_Y,
            "sigma_macro_mm": SIGMA_MACRO_M * 1000.0,
            "lambda_macro": LAMBDA_MACRO,
            "sigma_lip_mm": SIGMA_LIP_M * 1000.0,
            "lambda_lip": LAMBDA_LIP,
            "raw_pre_cap_max_mm": round(raw_max_m * 1000.0, 4),
            "cap_scale_applied": round(cap_scale, 5),
            "backtracking_alpha_used": alpha_used,
            "cond_macro_rbf": round(cond_macro, 2),
            "cond_lip_rbf": round(cond_lip, 2),
        },
        "primary_photo_landmarks": {
            "npz_path": str(photo_npz_p),
            "primary_key": "src_mapped_to_aligned_px",
            "primary_key_note": "Exact similarity-mapped original origin1 MediaPipe landmarks (distinct from redetected aligned_pts_px)",
            "aligned_redetect_drift_px": aligned_redetect_drift_px,
        },
        "photo_weak_perspective_pose": {
            "role": "Estimated diagnostic weak-perspective input mapping (no scene/comparison camera change, no shear)",
            "scale_px_per_m": round(wp_scale, 4),
            "mm_per_px": round(wp_fit["mm_per_px"], 5),
            "euler_deg": wp_euler,
            "R": np.round(wp_R, 6).tolist(),
            "t_px": np.round(wp_t, 4).tolist(),
            "mu_3d_m": np.round(wp_mu3d, 5).tolist(),
            "det_R": round(wp_fit["det_R"], 8),
            "ortho_err": float(f"{wp_fit['ortho_err']:.3e}"),
            "jacobian_cond": round(wp_fit["jacobian_cond"], 3),
            "m_xz_det": round(wp_fit["m_xz_det"], 6),
            "m_xz_cond": round(wp_fit["m_xz_cond"], 4),
            "upper_face_rmse_px": round(wp_fit["rmse_px"], 3),
            "upper_face_rmse_mm_equiv": round(wp_fit["rmse_mm_equiv"], 3),
            "upper_face_anchors": [
                {
                    "name": nm,
                    "native_3d_m": np.round(wp_3d_arr[i], 5).tolist(),
                    "photo_2d_px": np.round(wp_2d_arr[i], 3).tolist(),
                    "projected_2d_px": np.round(wp_fit["proj_px"][i], 3).tolist(),
                    "residual_px": round(float(wp_fit["res_norm_px"][i]), 3),
                }
                for i, nm in enumerate(wp_names)
            ],
        },
        "photo_direction_summary": photo_direction_summary,
        "handedness_and_alignment": {
            "role": "diagnostic_3ddfa_context_only_not_control_target",
            "bfm_eye_a_mean_x_m": round(bfm_eye_a_x, 5),
            "bfm_eye_b_mean_x_m": round(bfm_eye_b_x, 5),
            "bfm_x_flipped": bool(bfm_x_flipped),
            "raw_head_eye_rim_centers_m": {
                "neg_x": np.round(eye_rim_anchors["eye_neg_center"], 5).tolist(),
                "pos_x": np.round(eye_rim_anchors["eye_pos_center"], 5).tolist(),
            },
            "mp_eye_corner_vs_raw_rim_mm": eye_crosscheck_mm,
            "common_similarity_scale": round(scale_s, 6),
            "common_similarity_rotation_deg": round(rot_angle_deg, 4),
            "common_similarity_R": np.round(rot_R, 6).tolist(),
            "common_similarity_t_m": np.round(trans_t, 6).tolist(),
            "common_similarity_matrix_4x4": np.round(T_4x4, 6).tolist(),
            "upper_face_rmse_mm": round(upper_rmse_mm, 3),
            "alignment_anchors": [
                {
                    "name": nm,
                    "native_3d_m": np.round(align_dst_arr[i], 5).tolist(),
                    "aligned_guide_exp_m": np.round(align_pred[i], 5).tolist(),
                    "residual_mm": round(float(align_res_mm[i]), 3),
                }
                for i, nm in enumerate(align_names)
            ],
        },
        "ray_cast_anchors": ray_summary,
        "control_targets": control_log,
        "pre_apply_fold_check": pre_fold,
        "whitelisted_newly_created_names": whitelisted_new,
        "protected_checks": protected,
        "post_apply_metrics": post_metrics,
        "apply_helper_result": apply_res,
        "input_hashes": in_hashes,
        "output_hashes": out_hashes,
        "unverified_limits": [
            "Weak-perspective reference pose is an estimated diagnostic input mapping, not physical camera calibration",
            "Monocular photo depth is unsupported so dY is held strictly at 0; 2D MediaPipe landmarks carry detection uncertainty",
            "matched front and 3q visual QA (A1-A3) pending independent Oci renders",
            "independent saved-source geometry/contact/hair/measurement B-audit and 5-view/Gon still open",
        ],
        "goal_achieved": False,
    }

    rep_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"FACE009-FIT status={report['status']} failures={len(failures)} max_mm={max_cand_mm:.3f}")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
