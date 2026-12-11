r"""
Automated Read-Only QA Auditor for DMV Body DNA v002 (Blender 5.3 Cycles)

Executes quantitative gates G1..G5 defined in:
  - P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v002.json
  - P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_ACCEPTANCE_v002.json

Usage (PowerShell):
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" `
    --background --factory-startup -t 4 <candidate.blend> `
    --python P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/audit_dmv_body_dna_v002.py -- `
    --dna P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v002.json `
    --acceptance P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_ACCEPTANCE_v002.json `
    --out <report.json> [--obj <candidate.obj>] [--run-poses]

Strict Read-Only Guarantee:
  This script NEVER saves or modifies the input .blend file.
"""

import argparse
import datetime
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree


EXCLUDE_ARM_HEAD_TOKENS = (
    "upperarm",
    "lowerarm",
    "hand",
    "thumb",
    "index",
    "middle",
    "ring",
    "pinky",
    "head",
)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="DMV Body DNA v002 Automated Blender QA Auditor")
    parser.add_argument(
        "--dna",
        default="P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v002.json",
        help="Path to DMV_BODY_DNA_v002.json",
    )
    parser.add_argument(
        "--acceptance",
        default="P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_ACCEPTANCE_v002.json",
        help="Path to DMV_BODY_ACCEPTANCE_v002.json",
    )
    parser.add_argument("--out", required=True, help="Output JSON report path")
    parser.add_argument("--obj", default=None, help="Optional .obj path to verify 100% quad export")
    parser.add_argument(
        "--run-poses",
        action="store_true",
        help="Execute transient 4-pose deformation stress test (G5)",
    )
    return parser.parse_args(argv)


def find_scene_objects():
    armature = None
    body_obj = None
    unitard_obj = None

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            armature = o
            break

    # Prioritize explicit names first
    for o in mesh_objs:
        low = o.name.lower()
        if any(k in low for k in ("unitard", "bodysuit", "garment", "suit", "cloth")):
            unitard_obj = o
        elif any(k in low for k in ("body", "human", "dmv_body", "female")):
            if body_obj is None or len(o.data.polygons) > len(body_obj.data.polygons):
                body_obj = o

    # Fallback: largest mesh as body
    if body_obj is None and mesh_objs:
        candidates = [o for o in mesh_objs if o != unitard_obj]
        if candidates:
            body_obj = max(candidates, key=lambda o: len(o.data.polygons))

    return armature, body_obj, unitard_obj


def convex_hull_2d(points):
    pts = sorted(set((round(p[0], 6), round(p[1], 6)) for p in points))
    if len(pts) <= 2:
        return pts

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

    return lower[:-1] + upper[:-1]


def hull_perimeter(hull):
    if len(hull) < 2:
        return 0.0
    perim = 0.0
    n = len(hull)
    for i in range(n):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % n]
        perim += math.hypot(x2 - x1, y2 - y1)
    return perim


def get_torso_vertex_mask(obj):
    """Return set of vertex indices belonging to torso/pelvis/legs (excluding arms/hands/head)."""
    vg_names = {vg.index: vg.name.lower() for vg in obj.vertex_groups}
    excluded_vg_ids = {
        idx for idx, name in vg_names.items() if any(tok in name for tok in EXCLUDE_ARM_HEAD_TOKENS)
    }
    torso_indices = set()
    for v in obj.data.vertices:
        if not v.groups:
            torso_indices.add(v.index)
            continue
        dom = max(v.groups, key=lambda g: g.weight)
        if dom.group not in excluded_vg_ids:
            torso_indices.add(v.index)
    return torso_indices


def get_evaluated_world_mesh(obj, depsgraph):
    obj_eval = obj.evaluated_get(depsgraph)
    mesh_eval = obj_eval.to_mesh()
    mw = obj_eval.matrix_world.copy()
    coords = [mw @ v.co for v in mesh_eval.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in mesh_eval.edges]
    return obj_eval, mesh_eval, coords, edges


def slice_torso_at_z(coords, edges, torso_mask, z_target_m, z_floor_m):
    """Protocol M1 & M4: Edge-plane intersection on torso-only edges."""
    z_world = z_floor_m + z_target_m
    pts = []
    for v0, v1 in edges:
        if torso_mask is not None and (v0 not in torso_mask or v1 not in torso_mask):
            continue
        p0 = coords[v0]
        p1 = coords[v1]
        z0, z1 = p0.z, p1.z
        if (z0 <= z_world <= z1) or (z1 <= z_world <= z0):
            dz = z1 - z0
            if abs(dz) < 1e-12:
                pts.append((p0.x, p0.y))
                pts.append((p1.x, p1.y))
            else:
                t = (z_world - z0) / dz
                x = p0.x + t * (p1.x - p0.x)
                y = p0.y + t * (p1.y - p0.y)
                pts.append((x, y))
    if len(pts) < 6:
        return None
    hull = convex_hull_2d(pts)
    perim_cm = hull_perimeter(hull) * 100.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    w_cm = (max(xs) - min(xs)) * 100.0
    d_cm = (max(ys) - min(ys)) * 100.0
    wd = (w_cm / d_cm) if d_cm > 1e-6 else 0.0
    return {
        "z_cm": round(z_target_m * 100.0, 2),
        "circumference_cm": round(perim_cm, 2),
        "width_x_cm": round(w_cm, 2),
        "depth_y_cm": round(d_cm, 2),
        "wd_ratio": round(wd, 3),
        "sample_points": len(pts),
    }


def scan_z_band(coords, edges, torso_mask, z_min_cm, z_max_cm, step_cm, mode, z_floor_m):
    best = None
    z = z_min_cm
    while z <= z_max_cm + 1e-6:
        res = slice_torso_at_z(coords, edges, torso_mask, z / 100.0, z_floor_m)
        if res is not None:
            if best is None:
                best = res
            elif mode == "max" and res["circumference_cm"] > best["circumference_cm"]:
                best = res
            elif mode == "min" and res["circumference_cm"] < best["circumference_cm"]:
                best = res
        z += step_cm
    return best


def inspect_mesh_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    total_faces = len(bm.faces)
    quads = sum(1 for f in bm.faces if len(f.verts) == 4)
    tris = sum(1 for f in bm.faces if len(f.verts) == 3)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
    zero_area_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)

    total_verts = len(bm.verts)
    val4 = sum(1 for v in bm.verts if len(v.link_edges) == 4)
    poles_ge_6 = sum(1 for v in bm.verts if len(v.link_edges) >= 6)

    bm.free()
    return {
        "object_name": obj.name,
        "total_faces": total_faces,
        "quads": quads,
        "quad_pct": round((quads / total_faces) * 100.0, 4) if total_faces else 0.0,
        "tris": tris,
        "ngons": ngons,
        "non_manifold_edges": non_manifold_edges,
        "zero_area_faces": zero_area_faces,
        "total_verts": total_verts,
        "valence_4_pct": round((val4 / total_verts) * 100.0, 2) if total_verts else 0.0,
        "poles_ge_6": poles_ge_6,
    }


def inspect_obj_file_quads(obj_path):
    if not obj_path or not os.path.exists(obj_path):
        return None
    total = 0
    quads = 0
    tris = 0
    ngons = 0
    with open(obj_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("f "):
                parts = line.strip().split()[1:]
                n = len(parts)
                total += 1
                if n == 4:
                    quads += 1
                elif n == 3:
                    tris += 1
                elif n > 4:
                    ngons += 1
    return {
        "obj_path": obj_path,
        "total_faces": total,
        "quads": quads,
        "tris": tris,
        "ngons": ngons,
        "quad_pct": round((quads / total) * 100.0, 4) if total else 0.0,
    }


def compute_bvh_overlaps(obj_a, obj_b, depsgraph):
    def make_bvh_and_zero_area(obj):
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.transform(bm, matrix=ev.matrix_world, verts=bm.verts)
        zero_area = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        ev.to_mesh_clear()
        return bvh, zero_area

    bvh_a, zero_a = make_bvh_and_zero_area(obj_a)
    if obj_b is None:
        return {"body_zero_area_faces": zero_a, "garment_bvh_overlap_pairs": None}
    bvh_b, zero_b = make_bvh_and_zero_area(obj_b)
    overlaps = bvh_a.overlap(bvh_b)
    return {
        "body_zero_area_faces": zero_a,
        "unitard_zero_area_faces": zero_b,
        "garment_bvh_overlap_pairs": len(overlaps),
    }


def check_skeletal_and_weights(armature, body_obj, z_floor_m):
    if armature is None:
        return {"error": "No armature found", "status": "FAIL"}

    bones = armature.data.bones
    bone_count = len(bones)
    bone_map = {b.name: b for b in bones}

    # Bilateral symmetry check (*_l vs *_r)
    max_sym_delta = 0.0
    worst_pair = None
    for name, b_l in bone_map.items():
        if name.endswith("_l"):
            r_name = name[:-2] + "_r"
            if r_name in bone_map:
                b_r = bone_map[r_name]
                h_l = b_l.head_local
                h_r = b_r.head_local
                t_l = b_l.tail_local
                t_r = b_r.tail_local
                d_head = (Vector((-h_l.x, h_l.y, h_l.z)) - h_r).length
                d_tail = (Vector((-t_l.x, t_l.y, t_l.z)) - t_r).length
                d = max(d_head, d_tail)
                if d > max_sym_delta:
                    max_sym_delta = d
                    worst_pair = f"{name} / {r_name}"

    # Medial bust upperarm weight bleed check
    vg_by_name = {vg.name.lower(): vg.index for vg in body_obj.vertex_groups}
    arm_vg_ids = [
        idx for name, idx in vg_by_name.items() if "upperarm" in name
    ]
    mw = body_obj.matrix_world
    max_bleed = 0.0
    checked_bust_verts = 0
    neck_band_verts = 0

    for v in body_obj.data.vertices:
        wco = mw @ v.co
        z_norm = wco.z - z_floor_m
        if 1.360 <= z_norm <= 1.390:
            neck_band_verts += 1
        if 1.10 <= z_norm <= 1.28 and wco.y < -0.02 and abs(wco.x) < 0.13:
            checked_bust_verts += 1
            bleed = sum(g.weight for g in v.groups if g.group in arm_vg_ids)
            if bleed > max_bleed:
                max_bleed = bleed

    return {
        "armature_name": armature.name,
        "deform_bone_count": bone_count,
        "bilateral_bone_symmetry_max_m": round(max_sym_delta, 6),
        "worst_symmetry_pair": worst_pair,
        "medial_bust_verts_checked": checked_bust_verts,
        "medial_bust_upperarm_weight_bleed_max": round(max_bleed, 6),
        "neck_band_vertices_count": neck_band_verts,
    }


def run_transient_pose_tests(armature, body_obj, unitard_obj, poses_spec):
    if armature is None:
        return {"status": "FAIL", "error": "No armature for pose tests"}

    results = []
    p_bones = armature.pose.bones

    # Save original rotations
    saved = {}
    for pb in p_bones:
        saved[pb.name] = (pb.rotation_mode, pb.rotation_quaternion.copy(), pb.rotation_euler.copy())

    try:
        for pose in poses_spec:
            # Reset all bones first
            for pb in p_bones:
                pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb.rotation_euler = (0.0, 0.0, 0.0)

            applied_bones = []
            for bname, deg_xyz in pose["bones"].items():
                if bname in p_bones:
                    pb = p_bones[bname]
                    pb.rotation_mode = "XYZ"
                    pb.rotation_euler = Euler(
                        (math.radians(deg_xyz[0]), math.radians(deg_xyz[1]), math.radians(deg_xyz[2])),
                        "XYZ",
                    )
                    applied_bones.append(bname)

            bpy.context.view_layer.update()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            bvh_res = compute_bvh_overlaps(body_obj, unitard_obj, depsgraph)
            results.append(
                {
                    "pose_name": pose["name"],
                    "applied_bones": applied_bones,
                    "body_zero_area_faces": bvh_res["body_zero_area_faces"],
                    "unitard_zero_area_faces": bvh_res.get("unitard_zero_area_faces"),
                    "garment_bvh_overlap_pairs": bvh_res["garment_bvh_overlap_pairs"],
                }
            )
    finally:
        # Restore rest pose strictly
        for name, (mode, quat, eul) in saved.items():
            pb = p_bones[name]
            pb.rotation_mode = mode
            pb.rotation_quaternion = quat
            pb.rotation_euler = eul
        bpy.context.view_layer.update()

    return results


def eval_range(val, lo, hi):
    if val is None:
        return False
    return lo <= val <= hi


def main():
    args = parse_args()

    with open(args.dna, "r", encoding="utf-8") as f:
        dna_spec = json.load(f)
    with open(args.acceptance, "r", encoding="utf-8") as f:
        acc_spec = json.load(f)

    armature, body_obj, unitard_obj = find_scene_objects()
    if body_obj is None:
        raise RuntimeError("Could not locate Body mesh object in the .blend file.")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    body_eval, body_mesh_eval, coords, edges = get_evaluated_world_mesh(body_obj, depsgraph)

    # M2: Vertical extent
    zs = [c.z for c in coords]
    z_floor_m = min(zs)
    z_max_m = max(zs)
    height_cm = round((z_max_m - z_floor_m) * 100.0, 2)

    # For M1 torso-only slicing, use base vertex group mask if evaluated vertex count matches base,
    # otherwise compute slices on base deformed mesh (without subsurf re-indexing) for exact bone-group masking.
    if len(coords) == len(body_obj.data.vertices):
        torso_mask = get_torso_vertex_mask(body_obj)
        slice_coords, slice_edges = coords, edges
        slice_source = "evaluated_matching_base"
    else:
        # Temporarily evaluate with subsurf disabled in memory? Better: use base mesh with Armature+CorrectiveSmooth
        # or map subsurf off via modifier show_viewport read-only toggle and restore.
        subsurf_states = []
        for mod in body_obj.modifiers:
            if mod.type == "SUBSURF":
                subsurf_states.append((mod, mod.show_viewport))
                mod.show_viewport = False
        bpy.context.view_layer.update()
        dg_base = bpy.context.evaluated_depsgraph_get()
        ev_b, me_b, slice_coords, slice_edges = get_evaluated_world_mesh(body_obj, dg_base)
        torso_mask = get_torso_vertex_mask(body_obj) if len(slice_coords) == len(body_obj.data.vertices) else None
        ev_b.to_mesh_clear()
        for mod, st in subsurf_states:
            mod.show_viewport = st
        bpy.context.view_layer.update()
        slice_source = "evaluated_pre_subsurf_for_exact_bone_mask"

    # M1 + M4 scans
    bust_res = scan_z_band(slice_coords, slice_edges, torso_mask, 117.0, 126.0, 0.25, "max", z_floor_m)
    underbust_res = scan_z_band(slice_coords, slice_edges, torso_mask, 110.0, 116.0, 0.25, "min", z_floor_m)
    waist_res = scan_z_band(slice_coords, slice_edges, torso_mask, 101.0, 112.0, 0.25, "min", z_floor_m)
    hip_res = scan_z_band(slice_coords, slice_edges, torso_mask, 82.0, 98.0, 0.25, "max", z_floor_m)

    bust_cm = bust_res["circumference_cm"] if bust_res else None
    underbust_cm = underbust_res["circumference_cm"] if underbust_res else None
    waist_cm = waist_res["circumference_cm"] if waist_res else None
    hip_cm = hip_res["circumference_cm"] if hip_res else None
    whr = round(waist_cm / hip_cm, 3) if (waist_cm and hip_cm) else None
    wbr = round(waist_cm / bust_cm, 3) if (waist_cm and bust_cm) else None

    # M3: Shoulder width (full body in shoulder Z band [130, 136] cm)
    shoulder_xs = [c.x for c in coords if 1.30 <= (c.z - z_floor_m) <= 1.36]
    shoulder_width_cm = round((max(shoulder_xs) - min(shoulder_xs)) * 100.0, 2) if shoulder_xs else None

    # M3: Inseam / crotch height (lowest medial vertex |x|<0.025, z in [0.60, 0.90])
    crotch_zs = [c.z - z_floor_m for c in coords if abs(c.x) < 0.025 and 0.60 <= (c.z - z_floor_m) <= 0.90]
    inseam_cm = round(min(crotch_zs) * 100.0, 2) if crotch_zs else None

    body_eval.to_mesh_clear()

    # ---------------- G1_PROPORTION ----------------
    g1_hard_spec = acc_spec["automated_gates"]["G1_PROPORTION"]["hard_checks"]
    g1_cxm_spec = acc_spec["automated_gates"]["G1_PROPORTION"]["cxm_tracked_checks"]
    g1_values = {
        "height_cm": height_cm,
        "bust_cm": bust_cm,
        "waist_cm": waist_cm,
        "hip_cm": hip_cm,
        "whr_ratio": whr,
        "wbr_ratio": wbr,
    }
    g1_hard_results = {}
    g1_pass = True
    for key, rule in g1_hard_spec.items():
        val = g1_values[key]
        ok = eval_range(val, rule["target"] - rule["tolerance"], rule["target"] + rule["tolerance"])
        if not ok:
            g1_pass = False
        g1_hard_results[key] = {
            "measured": val,
            "target": rule["target"],
            "tolerance": rule["tolerance"],
            "delta": round(val - rule["target"], 4) if val is not None else None,
            "status": "PASS" if ok else "FAIL",
        }

    g1_cxm_vals = {
        "underbust_cm": underbust_cm,
        "shoulder_width_cm": shoulder_width_cm,
        "inseam_cm": inseam_cm,
    }
    g1_cxm_results = {}
    for key, rule in g1_cxm_spec.items():
        val = g1_cxm_vals[key]
        lo, hi = rule["provisional_range"]
        in_rng = eval_range(val, lo, hi)
        g1_cxm_results[key] = {
            "measured": val,
            "provisional_range": [lo, hi],
            "status": "CXM_IN_PROVISIONAL_RANGE" if in_rng else "CXM_OUT_OF_PROVISIONAL_RANGE",
        }

    # ---------------- G2_LANDMARKS_AND_CROSS_SECTION ----------------
    bz = bust_res["z_cm"] if bust_res else None
    uz = underbust_res["z_cm"] if underbust_res else None
    wz = waist_res["z_cm"] if waist_res else None
    hz = hip_res["z_cm"] if hip_res else None
    order_ok = (hz is not None and wz is not None and uz is not None and bz is not None and (hz < wz < uz < bz))
    g2_hard = {
        "bust_z_cm": {"measured": bz, "status": "PASS" if eval_range(bz, 117.0, 126.0) else "FAIL"},
        "waist_z_cm": {"measured": wz, "status": "PASS" if eval_range(wz, 101.0, 112.0) else "FAIL"},
        "hip_z_cm": {"measured": hz, "status": "PASS" if eval_range(hz, 82.0, 98.0) else "FAIL"},
        "anatomical_vertical_order": {"order": f"{hz} < {wz} < {uz} < {bz}", "status": "PASS" if order_ok else "FAIL"},
    }
    g2_pass = all(v["status"] == "PASS" for v in g2_hard.values())
    g2_cxm = {
        "bust_cross_section": bust_res,
        "waist_cross_section": waist_res,
        "hip_cross_section": hip_res,
    }

    # ---------------- G3_TOPOLOGY ----------------
    body_topo = inspect_mesh_topology(body_obj)
    unitard_topo = inspect_mesh_topology(unitard_obj) if unitard_obj else None
    obj_topo = inspect_obj_file_quads(args.obj) if args.obj else None

    g3_checks = {
        "body_quad_100": body_topo["quad_pct"] == 100.0 and body_topo["tris"] == 0 and body_topo["ngons"] == 0,
        "body_manifold_clean": body_topo["non_manifold_edges"] == 0 and body_topo["zero_area_faces"] == 0,
        "body_valence_and_poles": body_topo["valence_4_pct"] >= 97.0 and body_topo["poles_ge_6"] == 0,
    }
    if unitard_topo:
        g3_checks["unitard_quad_100"] = (
            unitard_topo["quad_pct"] == 100.0 and unitard_topo["tris"] == 0 and unitard_topo["ngons"] == 0
        )
    if obj_topo:
        g3_checks["obj_quad_100"] = obj_topo["quad_pct"] == 100.0 and obj_topo["tris"] == 0 and obj_topo["ngons"] == 0
    g3_pass = all(g3_checks.values())

    # ---------------- G4_SKELETAL_AND_WEIGHTS ----------------
    g4_metrics = check_skeletal_and_weights(armature, body_obj, z_floor_m)
    g4_checks = {
        "deform_bone_count_53": g4_metrics.get("deform_bone_count") == 53,
        "bilateral_symmetry_le_0_5mm": g4_metrics.get("bilateral_bone_symmetry_max_m", 999.0) <= 0.0005,
        "medial_bust_bleed_le_0_01": g4_metrics.get("medial_bust_upperarm_weight_bleed_max", 999.0) <= 0.01,
        "neck_band_present": g4_metrics.get("neck_band_vertices_count", 0) >= 1,
    }
    g4_pass = all(g4_checks.values())

    # ---------------- G5_CLEARANCE_AND_DEFORMATION ----------------
    depsgraph = bpy.context.evaluated_depsgraph_get()
    neutral_bvh = compute_bvh_overlaps(body_obj, unitard_obj, depsgraph)
    pose_results = None
    pose_zero_area_ok = True
    if args.run_poses:
        poses_spec = acc_spec["automated_gates"]["G5_CLEARANCE_AND_DEFORMATION"]["standard_stress_poses"]
        pose_results = run_transient_pose_tests(armature, body_obj, unitard_obj, poses_spec)
        pose_zero_area_ok = all(p["body_zero_area_faces"] == 0 for p in pose_results)

    neutral_overlaps = neutral_bvh.get("garment_bvh_overlap_pairs")
    strict_bvh_ok = (neutral_overlaps == 0) if (neutral_overlaps is not None) else True
    g5_pass = (neutral_bvh["body_zero_area_faces"] == 0) and pose_zero_area_ok and strict_bvh_ok

    # ---------------- OVERALL VERDICT ----------------
    all_auto_pass = g1_pass and g2_pass and g3_pass and g4_pass and g5_pass
    if not all_auto_pass:
        overall_verdict = "FAIL_AUTOMATED_GATE"
    elif not args.run_poses:
        overall_verdict = "PARTIAL_AUTO_PASS_POSES_AND_VISUAL_NOT_EXECUTED"
    else:
        overall_verdict = "PASS_TECHNICAL_PENDING_VISUAL_QA_AND_GON_SIGN_OFF"

    report = {
        "audit_schema": "DMV_BODY_DNA_v002_QA_REPORT",
        "timestamp_local": datetime.datetime.now().isoformat(timespec="seconds"),
        "blender_version": bpy.app.version_string,
        "candidate_blend": bpy.data.filepath,
        "dna_spec_used": args.dna,
        "acceptance_spec_used": args.acceptance,
        "slice_protocol_source": slice_source,
        "scene_objects": {
            "armature": armature.name if armature else None,
            "body_mesh": body_obj.name,
            "unitard_mesh": unitard_obj.name if unitard_obj else None,
        },
        "gate_summary": {
            "G1_PROPORTION": "PASS" if g1_pass else "FAIL",
            "G2_LANDMARKS_AND_CROSS_SECTION": "PASS" if g2_pass else "FAIL",
            "G3_TOPOLOGY": "PASS" if g3_pass else "FAIL",
            "G4_SKELETAL_AND_WEIGHTS": "PASS" if g4_pass else "FAIL",
            "G5_CLEARANCE_AND_DEFORMATION": "PASS" if g5_pass else "FAIL",
            "G6_VISUAL_QA": "NOT_EXECUTED_IN_CLI_REQUIRES_READ_FILE_REVIEW",
            "G7_GON_SIGN_OFF": "PENDING_GON_APPROVAL",
        },
        "overall_verdict": overall_verdict,
        "details": {
            "G1_PROPORTION": {"hard_checks": g1_hard_results, "cxm_tracked_checks": g1_cxm_results},
            "G2_LANDMARKS_AND_CROSS_SECTION": {"hard_checks": g2_hard, "cxm_cross_sections": g2_cxm},
            "G3_TOPOLOGY": {
                "checks": g3_checks,
                "body_base": body_topo,
                "unitard_base": unitard_topo,
                "obj_export": obj_topo,
            },
            "G4_SKELETAL_AND_WEIGHTS": {"checks": g4_checks, "metrics": g4_metrics},
            "G5_CLEARANCE_AND_DEFORMATION": {
                "neutral_bvh": neutral_bvh,
                "strict_bvh_zero_overlap_pass": strict_bvh_ok,
                "run_poses_executed": bool(args.run_poses),
                "pose_stress_tests": pose_results,
            },
        },
        "cxm_register_count_in_dna": len(dna_spec.get("cxm_register", [])),
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"[DMV QA v002] Report written to: {args.out}")
    print(f"[DMV QA v002] Overall Verdict: {overall_verdict}")
    print(f"[DMV QA v002] Gate Summary: {json.dumps(report['gate_summary'])}")


if __name__ == "__main__":
    main()
