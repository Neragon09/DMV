r"""
WP-01 & WP-02 Diagnostic Script:
Compares exact bone joint coordinates vs surface anatomical landmarks on both
DMV_BODY_QUAD_BASELINE_v002.blend and DMV_BODY_QUAD_BASELINE_v003.blend
to separate Bone Error vs Measurement Protocol Error vs Mesh Geometry Error
for the Femur (37.38 cm) / Tibia (46.13 cm) anomaly.
"""

import json
import math
import os
import bpy
from mathutils import Vector

BLENDS = {
    "v002": r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v002\3d\DMV_BODY_QUAD_BASELINE_v002.blend",
    "v003": r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v003\3d\DMV_BODY_QUAD_BASELINE_v003.blend",
}
OUT_PATH = r"C:\Users\admin\.gemini\antigravity\brain\bfe14b93-4524-49d7-9abc-3aa98b24e2ce\scratch\wp02_leg_diagnosis.json"


def analyze_blend(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]

    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world.copy()
    coords = [mw @ v.co for v in me.vertices]
    ev.to_mesh_clear()

    z_floor = min(c.z for c in coords)
    h_cm = round((max(c.z for c in coords) - z_floor) * 100.0, 2)

    mw_a = arm.matrix_world
    bones = arm.data.bones
    def b_xyz(name, end="head"):
        b = bones[name]
        p = mw_a @ (b.head_local if end == "head" else b.tail_local)
        return [round(p.x * 100, 2), round(p.y * 100, 2), round((p.z - z_floor) * 100, 2)]

    # Bone joint Z (cm)
    hip_b = b_xyz("thigh_l", "head")
    knee_b = b_xyz("calf_l", "head")
    ankle_b = b_xyz("foot_l", "head")
    ball_b = b_xyz("ball_l", "head")

    # Surface geometric leg features on left leg (X > 0.02 m)
    # 1. Narrowest ankle Z in [6, 18] cm
    ankle_prof = []
    for z_cm in range(6, 19):
        zw = z_floor + z_cm / 100.0
        pts = [c for c in coords if c.x > 0.02 and abs(c.z - zw) < 0.008]
        if pts:
            w = (max(c.x for c in pts) - min(c.x for c in pts)) * 100.0
            d = (max(c.y for c in pts) - min(c.y for c in pts)) * 100.0
            ankle_prof.append((z_cm, round(w, 2), round(d, 2)))
    narrowest_ankle = min(ankle_prof, key=lambda t: t[1] + t[2]) if ankle_prof else None

    # 2. Patella / knee anterior prominence & narrowest knee Z in [38, 56] cm
    knee_prof = []
    for z_cm in range(38, 57):
        zw = z_floor + z_cm / 100.0
        pts = [c for c in coords if c.x > 0.02 and abs(c.z - zw) < 0.008]
        if pts:
            min_y = min(c.y for c in pts) * 100.0  # anterior-most (-Y)
            w = (max(c.x for c in pts) - min(c.x for c in pts)) * 100.0
            d = (max(c.y for c in pts) - min(c.y for c in pts)) * 100.0
            knee_prof.append({"z_cm": z_cm, "ant_y_cm": round(min_y, 2), "w_cm": round(w, 2), "d_cm": round(d, 2)})
    patella_ant_peak = min(knee_prof, key=lambda r: r["ant_y_cm"]) if knee_prof else None

    # 3. Crotch lowest medial Z
    crotch_zs = [(c.z - z_floor) * 100.0 for c in coords if abs(c.x) < 0.025 and 0.60 <= (c.z - z_floor) <= 0.90]
    inseam_cm = round(min(crotch_zs), 2) if crotch_zs else None

    # 4. Outer hip max X Z
    hip_pts = [c for c in coords if c.x > 0 and 0.80 <= (c.z - z_floor) <= 0.95]
    outer_hip_z = round((max(hip_pts, key=lambda c: c.x).z - z_floor) * 100.0, 2) if hip_pts else None

    femur_euclid = round(math.dist(hip_b, knee_b), 2)
    tibia_euclid = round(math.dist(knee_b, ankle_b), 2)
    femur_dz = round(hip_b[2] - knee_b[2], 2)
    tibia_dz = round(knee_b[2] - ankle_b[2], 2)

    return {
        "height_final_cm": h_cm,
        "inseam_cm": inseam_cm,
        "outer_hip_max_z_cm": outer_hip_z,
        "bone_joints_cm": {
            "thigh_l_head_hip": hip_b,
            "calf_l_head_knee": knee_b,
            "foot_l_head_ankle": ankle_b,
            "ball_l_head": ball_b,
        },
        "bone_segments_cm": {
            "femur_euclid": femur_euclid,
            "tibia_euclid": tibia_euclid,
            "crural_index_euclid": round(tibia_euclid / femur_euclid, 3),
            "femur_dz": femur_dz,
            "tibia_dz": tibia_dz,
            "crural_index_dz": round(tibia_dz / femur_dz, 3),
        },
        "mesh_surface_features": {
            "patella_anterior_peak": patella_ant_peak,
            "narrowest_ankle_z_w_d": narrowest_ankle,
            "knee_profile_38_to_56": knee_prof,
        },
    }


def main():
    out = {k: analyze_blend(v) for k, v in BLENDS.items()}
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote WP-02 diagnosis -> {OUT_PATH}")
    for k, d in out.items():
        print(f"=== {k} ===")
        print("  bones:", d["bone_joints_cm"])
        print("  segs :", d["bone_segments_cm"])
        print("  mesh :", d["mesh_surface_features"]["patella_anterior_peak"], "ankle:", d["mesh_surface_features"]["narrowest_ankle_z_w_d"])


if __name__ == "__main__":
    main()
