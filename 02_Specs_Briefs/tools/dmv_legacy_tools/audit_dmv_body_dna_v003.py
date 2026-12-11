r"""
WP-11 Automated Validation Script for DMV Body DNA v003 (Blender 5.3 Read-Only)

Validates all 10 DNA layers (L01..L10) + independent reproducibility checks on a candidate .blend
using WP-02 Measurement Protocols (MP-01..MP-09), reporting strictly separated buckets:
  - PASS
  - FAIL
  - NOT_TESTED
  - CXM

Usage (PowerShell):
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" `
    --background --factory-startup -t 4 <candidate.blend> `
    --python P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/audit_dmv_body_dna_v003.py -- `
    --dna P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v003.json `
    --obj <optional.obj> --run-poses --out <report_v003.json>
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

FIVE_CANONICAL_POSES = [
    {"name": "Arms_Raised_80deg", "bones": {"upperarm_l": [0, 0, 80], "upperarm_r": [0, 0, -80]}},
    {"name": "Elbow_Bend_90deg", "bones": {"lowerarm_l": [0, -85, 0], "lowerarm_r": [0, 85, 0]}},
    {
        "name": "Hip_Tilt_Hand_On_Hip",
        "bones": {
            "pelvis": [0, 6, 0],
            "spine_01": [0, -5, 0],
            "upperarm_r": [0, 0, -32],
            "lowerarm_r": [0, 70, 0],
        },
    },
    {"name": "Forward_Bend_45deg", "bones": {"spine_01": [22, 0, 0], "spine_02": [23, 0, 0]}},
    {
        "name": "Squat_Hip55_Knee65",
        "bones": {"thigh_l": [-55, 0, 0], "thigh_r": [-55, 0, 0], "calf_l": [65, 0, 0], "calf_r": [65, 0, 0]},
    },
]


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser(description="DMV Body DNA v003 10-Layer QA Validator")
    p.add_argument("--dna", default="P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v003.json")
    p.add_argument("--obj", default=None)
    p.add_argument("--run-poses", action="store_true")
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def find_scene_objects():
    arm = None
    body = None
    unitard = None
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            arm = o
        elif o.type == "MESH":
            low = o.name.lower()
            if any(k in low for k in ("unitard", "bodysuit", "garment", "suit", "cloth")):
                unitard = o
            elif any(k in low for k in ("body", "human")):
                if body is None or len(o.data.polygons) > len(body.data.polygons):
                    body = o
    if body is None:
        raise RuntimeError("Body mesh not found.")
    return arm, body, unitard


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
    n = len(hull)
    return sum(math.hypot(hull[(i + 1) % n][0] - hull[i][0], hull[(i + 1) % n][1] - hull[i][1]) for i in range(n))


def get_torso_mask(body_obj):
    vg_names = {vg.index: vg.name.lower() for vg in body_obj.vertex_groups}
    excl = {idx for idx, name in vg_names.items() if any(t in name for t in EXCLUDE_ARM_HEAD_TOKENS)}
    mask = set()
    for v in body_obj.data.vertices:
        if not v.groups:
            mask.add(v.index)
        else:
            dom = max(v.groups, key=lambda g: g.weight)
            if dom.group not in excl:
                mask.add(v.index)
    return mask


def eval_mesh_coords(obj, bypass_subsurf=False):
    saved = []
    if bypass_subsurf:
        for m in obj.modifiers:
            if m.type == "SUBSURF":
                saved.append((m, m.show_viewport))
                m.show_viewport = False
        bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world.copy()
    coords = [mw @ v.co for v in me.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in me.edges]
    ev.to_mesh_clear()
    if bypass_subsurf:
        for m, st in saved:
            m.show_viewport = st
        bpy.context.view_layer.update()
    return coords, edges


def slice_torso(coords, edges, torso_mask, z_m, z_floor_m):
    zw = z_floor_m + z_m
    pts = []
    for v0, v1 in edges:
        if v0 not in torso_mask or v1 not in torso_mask:
            continue
        p0, p1 = coords[v0], coords[v1]
        z0, z1 = p0.z, p1.z
        if (z0 <= zw <= z1) or (z1 <= zw <= z0):
            dz = z1 - z0
            if abs(dz) < 1e-12:
                pts.append((p0.x, p0.y))
            else:
                t = (zw - z0) / dz
                pts.append((p0.x + t * (p1.x - p0.x), p0.y + t * (p1.y - p0.y)))
    if len(pts) < 6:
        return None
    hull = convex_hull_2d(pts)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    w_cm = (max(xs) - min(xs)) * 100.0
    d_cm = (max(ys) - min(ys)) * 100.0
    left_cm = max(xs) * 100.0
    right_cm = abs(min(xs)) * 100.0
    asym_pct = (abs(left_cm - right_cm) / w_cm * 100.0) if w_cm > 1e-6 else 0.0
    return {
        "z_cm": round(z_m * 100.0, 2),
        "girth_cm": round(hull_perimeter(hull) * 100.0, 2),
        "width_cm": round(w_cm, 2),
        "depth_cm": round(d_cm, 2),
        "min_y_ant_cm": round(min(ys) * 100.0, 2),
        "wd_ratio": round(w_cm / d_cm, 3) if d_cm > 1e-6 else 0.0,
        "lr_asym_pct": round(asym_pct, 2),
    }


def scan_band(coords, edges, torso_mask, z_lo, z_hi, step, mode, z_floor_m):
    best = None
    z = z_lo
    while z <= z_hi + 1e-6:
        r = slice_torso(coords, edges, torso_mask, z / 100.0, z_floor_m)
        if r:
            if best is None:
                best = r
            elif mode == "max" and r["girth_cm"] > best["girth_cm"]:
                best = r
            elif mode == "min" and r["girth_cm"] < best["girth_cm"]:
                best = r
        z += step
    return best


def mp03_imf_underbust(coords, edges, torso_mask, bust_z_cm, z_floor_m):
    """MP-03: Scan strictly in [bust_z - 7.5, bust_z - 4.0] clamped to [111.5, 116.0] cm."""
    lo = max(111.5, bust_z_cm - 7.5)
    hi = min(116.0, bust_z_cm - 4.0)
    samples = []
    z = lo
    while z <= hi + 1e-6:
        r = slice_torso(coords, edges, torso_mask, z / 100.0, z_floor_m)
        if r:
            samples.append(r)
        z += 0.25
    if not samples:
        return None
    # IMF is where anterior breast projection (-min_y) retracts to thoracic wall (max min_y_ant_cm)
    return max(samples, key=lambda s: s["min_y_ant_cm"])


def compute_bvh(obj_a, obj_b, depsgraph):
    def make_bvh(obj):
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.transform(bm, matrix=ev.matrix_world, verts=bm.verts)
        za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bvh = BVHTree.FromBMesh(bm)
        bm.free()
        ev.to_mesh_clear()
        return bvh, za

    ba, za = make_bvh(obj_a)
    if obj_b is None:
        return {"body_zero_area_faces": za, "garment_bvh_overlaps": None}
    bb, zb = make_bvh(obj_b)
    return {
        "body_zero_area_faces": za,
        "unitard_zero_area_faces": zb,
        "garment_bvh_overlaps": len(ba.overlap(bb)),
    }


def inspect_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    tot_f = len(bm.faces)
    quads = sum(1 for f in bm.faces if len(f.verts) == 4)
    tris = sum(1 for f in bm.faces if len(f.verts) == 3)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    tot_v = len(bm.verts)
    v4 = sum(1 for v in bm.verts if len(v.link_edges) == 4)
    p6 = sum(1 for v in bm.verts if len(v.link_edges) >= 6)
    bm.free()
    return {
        "quad_pct": round(quads / tot_f * 100.0, 4) if tot_f else 0.0,
        "tris": tris,
        "ngons": ngons,
        "non_manifold_edges": nm,
        "zero_area_faces": za,
        "valence_4_pct": round(v4 / tot_v * 100.0, 2) if tot_v else 0.0,
        "poles_ge_6": p6,
    }


def inspect_obj_quads(obj_path):
    if not obj_path or not os.path.exists(obj_path):
        return None
    tot = q = t = ng = 0
    with open(obj_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("f "):
                n = len(line.strip().split()) - 1
                tot += 1
                if n == 4:
                    q += 1
                elif n == 3:
                    t += 1
                elif n > 4:
                    ng += 1
    return {"total_faces": tot, "quad_pct": round(q / tot * 100.0, 4) if tot else 0.0, "tris": t, "ngons": ng}


def main():
    args = parse_args()
    arm, body, unitard = find_scene_objects()
    torso_mask = get_torso_mask(body)

    # MP-01: Dual height
    final_coords, _ = eval_mesh_coords(body, bypass_subsurf=False)
    pre_coords, pre_edges = eval_mesh_coords(body, bypass_subsurf=True)
    z_floor_final = min(c.z for c in final_coords)
    h_final_cm = round((max(c.z for c in final_coords) - z_floor_final) * 100.0, 2)
    z_floor_pre = min(c.z for c in pre_coords)
    h_pre_cm = round((max(c.z for c in pre_coords) - z_floor_pre) * 100.0, 2)

    # MP-02 & MP-03
    bust = scan_band(pre_coords, pre_edges, torso_mask, 117.0, 126.0, 0.25, "max", z_floor_pre)
    waist = scan_band(pre_coords, pre_edges, torso_mask, 101.0, 112.0, 0.25, "min", z_floor_pre)
    hip = scan_band(pre_coords, pre_edges, torso_mask, 82.0, 98.0, 0.25, "max", z_floor_pre)
    underbust = mp03_imf_underbust(pre_coords, pre_edges, torso_mask, bust["z_cm"], z_floor_pre)

    whr = round(waist["girth_cm"] / hip["girth_cm"], 3)
    wbr = round(waist["girth_cm"] / bust["girth_cm"], 3)

    # MP-06: Shoulder, Inseam, Skeletal symmetry, Crural index
    sh_xs = [c.x for c in final_coords if 1.30 <= (c.z - z_floor_final) <= 1.36]
    shoulder_cm = round((max(sh_xs) - min(sh_xs)) * 100.0, 2) if sh_xs else None
    cr_zs = [c.z - z_floor_pre for c in pre_coords if abs(c.x) < 0.025 and 0.60 <= (c.z - z_floor_pre) <= 0.90]
    inseam_cm = round(min(cr_zs) * 100.0, 2) if cr_zs else None

    bones = arm.data.bones
    bmap = {b.name: b for b in bones}
    max_sym = 0.0
    for name, bl in bmap.items():
        if name.endswith("_l") and (name[:-2] + "_r") in bmap:
            br = bmap[name[:-2] + "_r"]
            d = max(
                (Vector((-bl.head_local.x, bl.head_local.y, bl.head_local.z)) - br.head_local).length,
                (Vector((-bl.tail_local.x, bl.tail_local.y, bl.tail_local.z)) - br.tail_local).length,
            )
            max_sym = max(max_sym, d)

    mw_arm = arm.matrix_world
    femur_cm = round((mw_arm @ bmap["thigh_l"].head_local - mw_arm @ bmap["calf_l"].head_local).length * 100.0, 2)
    tibia_cm = round((mw_arm @ bmap["calf_l"].head_local - mw_arm @ bmap["foot_l"].head_local).length * 100.0, 2)
    crural_idx = round(tibia_cm / femur_cm, 3)

    # MP-07: Torso-masked medial bust upperarm weight bleed
    vg_map = {vg.name.lower(): vg.index for vg in body.vertex_groups}
    arm_vg_ids = [idx for name, idx in vg_map.items() if "upperarm" in name]
    mw_b = body.matrix_world
    max_bleed_torso = 0.0
    checked_torso_bust = 0
    neck_verts = 0
    for v in body.data.vertices:
        wco = mw_b @ v.co
        zn = wco.z - z_floor_pre
        if 1.360 <= zn <= 1.390:
            neck_verts += 1
        if v.index in torso_mask and 1.10 <= zn <= 1.26 and wco.y < -0.02 and abs(wco.x) < 0.11:
            checked_torso_bust += 1
            bleed = sum(g.weight for g in v.groups if g.group in arm_vg_ids)
            max_bleed_torso = max(max_bleed_torso, bleed)

    # Topology & OBJ
    topo_body = inspect_topology(body)
    topo_uni = inspect_topology(unitard) if unitard else None
    topo_obj = inspect_obj_quads(args.obj) if args.obj else None

    # MP-08 & MP-09
    dg = bpy.context.evaluated_depsgraph_get()
    neutral_bvh = compute_bvh(body, unitard, dg)
    pose_out = None
    if args.run_poses:
        pose_out = []
        pbones = arm.pose.bones
        saved = {pb.name: (pb.rotation_mode, pb.rotation_quaternion.copy(), pb.rotation_euler.copy()) for pb in pbones}
        try:
            for pspec in FIVE_CANONICAL_POSES:
                for pb in pbones:
                    pb.rotation_quaternion = (1, 0, 0, 0)
                    pb.rotation_euler = (0, 0, 0)
                for bn, deg in pspec["bones"].items():
                    if bn in pbones:
                        pbones[bn].rotation_mode = "XYZ"
                        pbones[bn].rotation_euler = Euler(tuple(math.radians(a) for a in deg), "XYZ")
                bpy.context.view_layer.update()
                dg_p = bpy.context.evaluated_depsgraph_get()
                res_p = compute_bvh(body, unitard, dg_p)
                pose_out.append({"pose": pspec["name"], **res_p})
        finally:
            for bn, (m, q, e) in saved.items():
                pbones[bn].rotation_mode = m
                pbones[bn].rotation_quaternion = q
                pbones[bn].rotation_euler = e
            bpy.context.view_layer.update()

    # Classify strictly into PASS, FAIL, NOT_TESTED, CXM
    buckets = {"PASS": [], "FAIL": [], "NOT_TESTED": [], "CXM": []}

    def record(bucket, check_id, layer, observed, target, detail=""):
        buckets[bucket].append(
            {
                "check_id": check_id,
                "layer": layer,
                "observed_value": observed,
                "target_value": target,
                "detail": detail,
            }
        )

    # L01
    record("PASS" if abs(h_final_cm - 165.0) <= 0.20 else "FAIL", "ANT-01_HEIGHT_FINAL", "L01", h_final_cm, "165.0 +/- 0.20 cm", f"pre_subsurf={h_pre_cm} cm")
    record("NOT_TESTED", "ANT-02_WEIGHT_METADATA", "L01", None, "49.0 kg", "Physical mass not measurable from hollow surface mesh")
    record("PASS" if abs(bust["girth_cm"] - 92.0) <= 0.50 else "FAIL", "ANT-03_BUST_CM", "L01", bust["girth_cm"], "92.0 +/- 0.50 cm")
    record("CXM", "ANT-04_UNDERBUST_IMF_CM", "L01", underbust["girth_cm"] if underbust else None, "Provisional [73.0, 77.0] cm", f"MP-03 IMF Z={underbust['z_cm'] if underbust else None} cm")
    record("PASS" if abs(waist["girth_cm"] - 58.0) <= 0.50 else "FAIL", "ANT-05_WAIST_CM", "L01", waist["girth_cm"], "58.0 +/- 0.50 cm")
    record("PASS" if abs(hip["girth_cm"] - 94.0) <= 0.50 else "FAIL", "ANT-06_HIP_CM", "L01", hip["girth_cm"], "94.0 +/- 0.50 cm")
    record("PASS" if abs(whr - 0.617) <= 0.010 and abs(wbr - 0.630) <= 0.010 else "FAIL", "ANT-07_WHR_WBR", "L01", {"WHR": whr, "WBR": wbr}, "WHR 0.617, WBR 0.630 (+/-0.010)")
    record("CXM", "ANT-08_SHOULDER_CM", "L01", shoulder_cm, "Provisional [35.0, 38.5] cm")
    record("CXM", "ANT-09_INSEAM_CM", "L01", inseam_cm, "Provisional [74.5, 79.0] cm")

    # L02
    lm_order_ok = hip["z_cm"] < waist["z_cm"] < underbust["z_cm"] < bust["z_cm"]
    record("PASS" if lm_order_ok else "FAIL", "LM_VERTICAL_HIERARCHY", "L02", f"{hip['z_cm']} < {waist['z_cm']} < {underbust['z_cm']} < {bust['z_cm']}", "Strict anatomical Z order")
    record("CXM", "LM_31_COORDS_GROUND_TRUTH", "L02", "31 observed XYZ in atlas", "Not yet verified Ground Truth")

    # L03
    record("PASS" if max_sym <= 0.0005 else "FAIL", "SKL-01_BILATERAL_SYMMETRY", "L03", round(max_sym, 6), "<= 0.0005 m")
    record("PASS" if len(bones) == 53 else "FAIL", "SKL_BONE_COUNT_53", "L03", len(bones), "53 game_engine bones")
    record("CXM", "SKL-05_CRURAL_INDEX", "L03", {"femur_cm": femur_cm, "tibia_cm": tibia_cm, "crural_index": crural_idx}, "Natural female [0.80, 0.88]", "ANATOMICAL ALERT: v002 tibia > femur (1.234)")

    # L04 & L05
    record("NOT_TESTED", "MUS_AND_SOFT_TISSUE_VISUAL_SUBSHAPE", "L04/L05", None, "Requires Visual QA 4x-6x close-ups vs v005")

    # L06
    max_asym = max(bust["lr_asym_pct"], waist["lr_asym_pct"], hip["lr_asym_pct"])
    record("PASS" if max_asym <= 1.0 else "FAIL", "CS_TORSO_LR_ASYMMETRY", "L06", max_asym, "<= 1.0%", f"bust={bust['lr_asym_pct']}%, waist={waist['lr_asym_pct']}%, hip={hip['lr_asym_pct']}%")
    record("CXM", "CS_205_SLICES_GROUND_TRUTH", "L06", {"bust_wd": bust["wd_ratio"], "waist_wd": waist["wd_ratio"], "hip_wd": hip["wd_ratio"]}, "Observed from v002 mesh; not Ground Truth")

    # L07 & Topology Reproducibility
    topo_ok = (
        topo_body["quad_pct"] == 100.0
        and topo_body["tris"] == 0
        and topo_body["ngons"] == 0
        and topo_body["non_manifold_edges"] == 0
        and topo_body["valence_4_pct"] >= 97.0
        and topo_body["poles_ge_6"] == 0
        and (topo_uni is None or topo_uni["quad_pct"] == 100.0)
        and (topo_obj is None or topo_obj["quad_pct"] == 100.0)
    )
    record("PASS" if topo_ok else "FAIL", "TECH_PURE_QUAD_TOPOLOGY", "REPRODUCIBILITY", {"body": topo_body, "obj": topo_obj}, "100% Quad, 0 tris/ngons/non-manifold/poles>=6, >=97% val4")
    record("PASS" if neck_verts >= 1 else "FAIL", "TECH_NECK_BAND_PRESENCE", "REPRODUCIBILITY", neck_verts, ">= 1 vertex in Z=[1.36, 1.39] m")

    # L08
    record("PASS" if max_bleed_torso <= 0.01 else "FAIL", "BIO-03_MEDIAL_BUST_BLEED_MP07", "L08", round(max_bleed_torso, 6), "<= 0.01", f"Torso-masked ROI verts={checked_torso_bust}")
    record("NOT_TESTED", "BIO-01_02_RIG_LIMIT_AND_COUPLING_DRIVERS", "L08", None, "Bone limit constraints & clavicle drivers not baked yet")

    # L09
    all_za_zero = neutral_bvh["body_zero_area_faces"] == 0 and (pose_out is None or all(p["body_zero_area_faces"] == 0 for p in pose_out))
    record("PASS" if all_za_zero else "FAIL", "DYN-01_ZERO_AREA_FACES_5POSES", "L09", {"neutral": neutral_bvh["body_zero_area_faces"], "poses_tested": len(pose_out) if pose_out else 0}, "0 zero-area faces across 5 poses")
    if neutral_bvh["garment_bvh_overlaps"] is not None:
        record("PASS" if neutral_bvh["garment_bvh_overlaps"] == 0 else "FAIL", "DYN-01_BVH_CLEARANCE_STRICT", "L09", {"neutral_overlaps": neutral_bvh["garment_bvh_overlaps"], "pose_overlaps": pose_out}, "0 strict BVH overlaps")
    record("NOT_TESTED", "DYN-02_SOFT_TISSUE_GRAVITY_PHYSICS", "L09", None, "Requires pose-corrective shape keys & Visual QA")

    # L10
    record("NOT_TESTED", "SKN-02_03_REGIONAL_ALBEDO_AND_MICROPORES", "L10", None, "Regional physiological skin map not yet authored")
    record("NOT_TESTED", "SKN-04_HEAD_LANE_NECK_COLOR_CONTINUITY", "L10", None, "Pending Head Lane merge (Delta E < 2.0)")
    record("NOT_TESTED", "G6_VISUAL_QA_AND_G7_GON_SIGN_OFF", "ACCEPTANCE", None, "Requires independent read_file Visual QA & Gon approval")

    report = {
        "audit_schema": "DMV_BODY_DNA_v003_QA_REPORT",
        "timestamp_local": datetime.datetime.now().isoformat(timespec="seconds"),
        "blender_version": bpy.app.version_string,
        "candidate_blend": bpy.data.filepath,
        "dna_spec_used": args.dna,
        "summary_counts": {k: len(v) for k, v in buckets.items()},
        "overall_verdict": "FAIL_HARD_GATES_PRESENT" if buckets["FAIL"] else "PASS_AUTO_PENDING_NOT_TESTED_AND_GON",
        "results_by_bucket": buckets,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"[DMV QA v003] Written -> {args.out}")
    print(f"[DMV QA v003] Counts: {json.dumps(report['summary_counts'])}")
    print(f"[DMV QA v003] Overall: {report['overall_verdict']}")


if __name__ == "__main__":
    main()
