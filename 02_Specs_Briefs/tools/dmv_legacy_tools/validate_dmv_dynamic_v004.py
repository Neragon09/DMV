r"""
WP-06 Continuous Multi-Joint Dynamic Validation (Blender 5.3 Read-Only)

Goes FAR beyond `zero_area_faces == 0`:
  - Continuous multi-step sweeps for single-joint & coupled multi-joint movements
  - True 3D signed tetrahedral volume drift (%) on closed evaluated Body mesh
  - Surface edge stretch & compression strain ratios (max, p99, min) vs rest pose
  - Mean face aspect-ratio degradation (%) vs rest pose
  - Garment-to-Body BVH penetration count at every sweep step

Outputs:
  P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_QUAD_BASELINE_v003/v004_qa/dynamic_validation_v004_report.json
"""

import datetime
import json
import math
import os
import bpy
import bmesh
from mathutils import Euler
from mathutils.bvhtree import BVHTree

BLEND_V003 = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\3d\DMV_BODY_QUAD_BASELINE_v004.blend"
OUT_JSON = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\v004_qa\dynamic_validation_v004_report.json"

SWEEPS = [
    {
        "sweep_id": "SW-01_SHOULDER_SINGLE_JOINT",
        "type": "SINGLE_JOINT",
        "steps": [
            ("0deg", {}),
            ("30deg", {"upperarm_l": [0, 0, 30], "upperarm_r": [0, 0, -30]}),
            ("60deg", {"upperarm_l": [0, 0, 60], "upperarm_r": [0, 0, -60]}),
            ("90deg", {"upperarm_l": [0, 0, 90], "upperarm_r": [0, 0, -90]}),
            ("120deg", {"upperarm_l": [0, 0, 120], "upperarm_r": [0, 0, -120]}),
        ],
    },
    {
        "sweep_id": "SW-02_SCAPULOHUMERAL_COUPLED",
        "type": "MULTI_JOINT_COUPLED",
        "biomechanical_law": "Clavicle elevates at 25% of shoulder abduction above 60 deg",
        "steps": [
            ("60deg_coupled", {"upperarm_l": [0, 0, 60], "upperarm_r": [0, 0, -60], "clavicle_l": [0, 0, 0], "clavicle_r": [0, 0, 0]}),
            ("90deg_coupled", {"upperarm_l": [0, 0, 82.5], "upperarm_r": [0, 0, -82.5], "clavicle_l": [0, 0, 7.5], "clavicle_r": [0, 0, -7.5]}),
            ("120deg_coupled", {"upperarm_l": [0, 0, 105], "upperarm_r": [0, 0, -105], "clavicle_l": [0, 0, 15], "clavicle_r": [0, 0, -15]}),
        ],
    },
    {
        "sweep_id": "SW-03_ELBOW_FLEXION",
        "type": "SINGLE_JOINT",
        "steps": [
            ("45deg", {"lowerarm_l": [0, -45, 0], "lowerarm_r": [0, 45, 0]}),
            ("90deg", {"lowerarm_l": [0, -90, 0], "lowerarm_r": [0, 90, 0]}),
            ("125deg", {"lowerarm_l": [0, -125, 0], "lowerarm_r": [0, 125, 0]}),
        ],
    },
    {
        "sweep_id": "SW-04_LUMBOPELVIC_FORWARD_BEND",
        "type": "MULTI_JOINT_COUPLED",
        "biomechanical_law": "Forward trunk flexion distributed across spine_01 + spine_02",
        "steps": [
            ("20deg", {"spine_01": [10, 0, 0], "spine_02": [10, 0, 0]}),
            ("45deg", {"spine_01": [22, 0, 0], "spine_02": [23, 0, 0]}),
            ("70deg", {"spine_01": [35, 0, 0], "spine_02": [35, 0, 0]}),
        ],
    },
    {
        "sweep_id": "SW-05_DEEP_SQUAT_COUPLED",
        "type": "MULTI_JOINT_COUPLED",
        "biomechanical_law": "Coordinated hip + knee flexion",
        "steps": [
            ("hip30_knee35", {"thigh_l": [-30, 0, 0], "thigh_r": [-30, 0, 0], "calf_l": [35, 0, 0], "calf_r": [35, 0, 0]}),
            ("hip55_knee65", {"thigh_l": [-55, 0, 0], "thigh_r": [-55, 0, 0], "calf_l": [65, 0, 0], "calf_r": [65, 0, 0]}),
            ("hip85_knee95", {"thigh_l": [-85, 0, 0], "thigh_r": [-85, 0, 0], "calf_l": [95, 0, 0], "calf_r": [95, 0, 0]}),
        ],
    },
    {
        "sweep_id": "SW-06_HIP_TILT_ASYMMETRIC",
        "type": "MULTI_JOINT_COUPLED",
        "biomechanical_law": "Asymmetric pelvic tilt + contralateral lumbar counter-bend + right arm akimbo",
        "steps": [
            ("mild_tilt", {"pelvis": [0, 4, 0], "spine_01": [0, -3, 0], "upperarm_r": [0, 0, -25], "lowerarm_r": [0, 55, 0]}),
            ("full_tilt", {"pelvis": [0, 7, 0], "spine_01": [0, -6, 0], "upperarm_r": [0, 0, -35], "lowerarm_r": [0, 75, 0]}),
        ],
    },
]


def measure_mesh_state(body_obj, unitard_obj, depsgraph, rest_edge_lens=None, rest_vol=None, rest_ar=None):
    ev_b = body_obj.evaluated_get(depsgraph)
    me_b = ev_b.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me_b)
    bmesh.ops.transform(bm, matrix=ev_b.matrix_world, verts=bm.verts)

    zero_area = sum(1 for f in bm.faces if f.calc_area() < 1e-10)

    # Edge lengths & aspect ratios on quad mesh
    edge_lens = [e.calc_length() for e in bm.edges]
    ars = []
    for f in bm.faces:
        ls = [e.calc_length() for e in f.edges]
        mn = min(ls)
        if mn > 1e-9:
            ars.append(max(ls) / mn)
    mean_ar = sum(ars) / len(ars) if ars else 1.0

    # Triangulate for exact signed tetrahedral volume & BVH
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vol = abs(bm.calc_volume(signed=True))
    bvh_b = BVHTree.FromBMesh(bm)
    bm.free()
    ev_b.to_mesh_clear()

    # BVH overlaps with Unitard
    bvh_overlaps = None
    if unitard_obj is not None:
        ev_u = unitard_obj.evaluated_get(depsgraph)
        me_u = ev_u.to_mesh()
        bmu = bmesh.new()
        bmu.from_mesh(me_u)
        bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts)
        bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
        bvh_u = BVHTree.FromBMesh(bmu)
        bvh_overlaps = len(bvh_b.overlap(bvh_u))
        bmu.free()
        ev_u.to_mesh_clear()

    if rest_edge_lens is None:
        return {"vol_m3": vol, "edge_lens": edge_lens, "mean_ar": mean_ar, "zero_area": zero_area, "bvh_overlaps": bvh_overlaps}

    ratios = sorted([l / r for l, r in zip(edge_lens, rest_edge_lens) if r > 1e-8])
    p99_idx = min(len(ratios) - 1, int(len(ratios) * 0.99))
    vol_drift_pct = ((vol - rest_vol) / rest_vol) * 100.0 if rest_vol > 1e-9 else 0.0
    ar_deg_pct = ((mean_ar - rest_ar) / rest_ar) * 100.0 if rest_ar > 1e-9 else 0.0

    return {
        "volume_m3": round(vol, 6),
        "volume_drift_pct": round(vol_drift_pct, 3),
        "max_edge_stretch_ratio": round(ratios[-1], 3) if ratios else 1.0,
        "p99_edge_stretch_ratio": round(ratios[p99_idx], 3) if ratios else 1.0,
        "min_edge_compression_ratio": round(ratios[0], 3) if ratios else 1.0,
        "mean_aspect_ratio_degradation_pct": round(ar_deg_pct, 3),
        "zero_area_faces": zero_area,
        "garment_bvh_overlaps": bvh_overlaps,
    }


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_V003)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    unitard = bpy.data.objects.get("DMV_Gray_Unitard_Quad")

    dg0 = bpy.context.evaluated_depsgraph_get()
    rest = measure_mesh_state(body, unitard, dg0)

    pbones = arm.pose.bones
    results = []
    for sw in SWEEPS:
        step_res = []
        for label, bdict in sw["steps"]:
            for pb in pbones:
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.rotation_euler = (0, 0, 0)
            for bn, degs in bdict.items():
                if bn in pbones:
                    pbones[bn].rotation_mode = "XYZ"
                    pbones[bn].rotation_euler = Euler(tuple(math.radians(a) for a in degs), "XYZ")
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            m = measure_mesh_state(body, unitard, dg, rest["edge_lens"], rest["vol_m3"], rest["mean_ar"])
            step_res.append({"step": label, **m})
        results.append({
            "sweep_id": sw["sweep_id"],
            "type": sw["type"],
            "biomechanical_law": sw.get("biomechanical_law", "Single-joint physiological ROM"),
            "steps": step_res,
        })

    # Reset pose cleanly (file never saved)
    for pb in pbones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)

    report = {
        "report_id": "DMV_DYNAMIC_VALIDATION_v004",
        "timestamp_local": datetime.datetime.now().isoformat(timespec="seconds"),
        "candidate_blend": BLEND_V003,
        "rest_baseline": {
            "volume_m3": round(rest["vol_m3"], 6),
            "volume_liters": round(rest["vol_m3"] * 1000.0, 2),
            "mean_face_aspect_ratio": round(rest["mean_ar"], 3),
            "neutral_bvh_overlaps": rest["bvh_overlaps"],
        },
        "sweeps": results,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[WP-06 DONE] Dynamic validation written -> {OUT_JSON}")
    print(f"  Rest volume: {report['rest_baseline']['volume_liters']} L, mean AR: {report['rest_baseline']['mean_face_aspect_ratio']}")
    for sw in results:
        worst_v = max(abs(s["volume_drift_pct"]) for s in sw["steps"])
        worst_s = max(s["max_edge_stretch_ratio"] for s in sw["steps"])
        worst_bvh = max(s["garment_bvh_overlaps"] for s in sw["steps"])
        print(f"  {sw['sweep_id']}: max|vol_drift|={worst_v:.2f}%, max_stretch={worst_s:.2f}x, max_bvh={worst_bvh}")


if __name__ == "__main__":
    main()
