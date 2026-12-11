r"""
WP-03 & WP-04 Extractor: 3D Anatomical Landmark Atlas & Continuous Cross-Sectional Geometry Atlas (v003)

Runs read-only in Blender 5.3 on a Body Lane .blend candidate (e.g. DMV_BODY_QUAD_BASELINE_v002.blend)
and writes:
  - P1_DMV_Model/02_Specs_Briefs/specs/DMV_LANDMARK_ATLAS_v003.json
  - P1_DMV_Model/02_Specs_Briefs/specs/DMV_CROSS_SECTION_ATLAS_v003.json

Governance Rule:
  Every coordinate and geometric slice extracted from the mesh is strictly recorded as
  `observed_value` (status = OBSERVED_FROM_V002_MESH_NOT_GROUND_TRUTH), NEVER conflated
  with verified Ground Truth.
"""

import argparse
import datetime
import json
import math
import os
import sys

import bpy
from mathutils import Vector


DENSE_ZONES_MM = [
    ("ankle_malleolus", 50, 120),
    ("knee_patella", 450, 540),
    ("crotch_gluteal_hip", 720, 950),
    ("natural_waist", 1010, 1100),
    ("imf_and_bust", 1110, 1260),
    ("clavicle_and_neck_boundary", 1300, 1360),
]


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--out-landmarks", required=True)
    p.add_argument("--out-sections", required=True)
    return p.parse_args(argv)


def find_armature_and_body():
    arm = None
    body = None
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            arm = o
        elif o.type == "MESH":
            low = o.name.lower()
            if any(k in low for k in ("body", "human")) and not any(
                k in low for k in ("unitard", "suit", "garment", "cloth")
            ):
                if body is None or len(o.data.polygons) > len(body.data.polygons):
                    body = o
    if body is None:
        raise RuntimeError("Body mesh not found.")
    return arm, body


def classify_vertex_component(vg_name_low):
    if any(k in vg_name_low for k in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")):
        if vg_name_low.endswith("_l") or "_l_" in vg_name_low:
            return "ARM_L"
        if vg_name_low.endswith("_r") or "_r_" in vg_name_low:
            return "ARM_R"
    if any(k in vg_name_low for k in ("thigh", "calf", "foot", "ball", "toe")):
        if vg_name_low.endswith("_l") or "_l_" in vg_name_low:
            return "LEG_L"
        if vg_name_low.endswith("_r") or "_r_" in vg_name_low:
            return "LEG_R"
    if "head" in vg_name_low:
        return "HEAD"
    return "TORSO"


def get_pre_subsurf_world_data(body_obj):
    subsurf_states = []
    for mod in body_obj.modifiers:
        if mod.type == "SUBSURF":
            subsurf_states.append((mod, mod.show_viewport))
            mod.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body_obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world.copy()
    coords = [mw @ v.co for v in me.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in me.edges]
    ev.to_mesh_clear()

    for mod, st in subsurf_states:
        mod.show_viewport = st
    bpy.context.view_layer.update()

    # Final evaluated floor Z
    dg_final = bpy.context.evaluated_depsgraph_get()
    ev_f = body_obj.evaluated_get(dg_final)
    me_f = ev_f.to_mesh()
    mw_f = ev_f.matrix_world.copy()
    final_zs = [(mw_f @ v.co).z for v in me_f.vertices]
    z_floor_final = min(final_zs)
    height_final_cm = (max(final_zs) - z_floor_final) * 100.0
    ev_f.to_mesh_clear()

    z_floor_pre = min(c.z for c in coords)
    height_pre_cm = (max(c.z for c in coords) - z_floor_pre) * 100.0

    vg_names = {vg.index: vg.name.lower() for vg in body_obj.vertex_groups}
    vert_comp = []
    for v in body_obj.data.vertices:
        if not v.groups:
            vert_comp.append("TORSO")
        else:
            dom = max(v.groups, key=lambda g: g.weight)
            vert_comp.append(classify_vertex_component(vg_names.get(dom.group, "")))

    return coords, edges, vert_comp, z_floor_pre, height_pre_cm, z_floor_final, height_final_cm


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


def polygon_perimeter(pts):
    if len(pts) < 2:
        return 0.0
    n = len(pts)
    return sum(math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n))


def polygon_area_and_centroid(pts):
    n = len(pts)
    if n < 3:
        return 0.0, (0.0, 0.0)
    a2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a2 += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    area = abs(a2) * 0.5
    if abs(a2) < 1e-12:
        return 0.0, (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return area, (cx / (3.0 * a2), cy / (3.0 * a2))


def order_and_resample_contour(raw_pts, target_n=32):
    """Order 2D contour points around centroid by polar angle and resample uniformly by arc length."""
    if len(raw_pts) < 4:
        return raw_pts
    mx = sum(p[0] for p in raw_pts) / len(raw_pts)
    my = sum(p[1] for p in raw_pts) / len(raw_pts)
    ordered = sorted(raw_pts, key=lambda p: math.atan2(p[1] - my, p[0] - mx))
    # Deduplicate very close points
    clean = [ordered[0]]
    for p in ordered[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-5:
            clean.append(p)
    if len(clean) < 4:
        return clean

    # Uniform arc-length resampling
    n = len(clean)
    cum = [0.0]
    for i in range(n):
        p0 = clean[i]
        p1 = clean[(i + 1) % n]
        cum.append(cum[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    total_len = cum[-1]
    if total_len < 1e-6:
        return clean

    resampled = []
    for k in range(target_n):
        target_s = (k / target_n) * total_len
        # Binary/linear lookup
        idx = 0
        while idx < n - 1 and cum[idx + 1] < target_s:
            idx += 1
        seg_len = cum[idx + 1] - cum[idx]
        t = (target_s - cum[idx]) / seg_len if seg_len > 1e-12 else 0.0
        p0 = clean[idx]
        p1 = clean[(idx + 1) % n]
        resampled.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])))
    return resampled


def compute_curvature_stats(pts):
    n = len(pts)
    if n < 4:
        return {"mean_abs_turning_deg": 0.0, "max_turning_deg": 0.0}
    turns = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        v1 = (p_curr[0] - p_prev[0], p_curr[1] - p_prev[1])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        dot = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))
        ang = math.degrees(math.acos(dot))
        turns.append(abs(ang))
    if not turns:
        return {"mean_abs_turning_deg": 0.0, "max_turning_deg": 0.0}
    return {
        "mean_abs_turning_deg": round(sum(turns) / len(turns), 2),
        "max_turning_deg": round(max(turns), 2),
    }


def extract_cross_section_atlas(coords, edges, vert_comp, z_floor_m, blend_path):
    # Build Z schedule: 10 mm base + 5 mm in dense zones
    z_set_mm = set(range(10, 1361, 10))
    for _, lo, hi in DENSE_ZONES_MM:
        for z in range(lo, hi + 1, 5):
            z_set_mm.add(z)
    z_levels_mm = sorted(z_set_mm)

    # Pre-group edges by component (only edges where both verts belong to same component,
    # or torso+upper-thigh continuity at pelvis/hip Z >= 760 mm treated as TORSO)
    comp_edges = {"TORSO": [], "ARM_L": [], "ARM_R": [], "LEG_L": [], "LEG_R": []}
    for v0, v1 in edges:
        c0 = vert_comp[v0]
        c1 = vert_comp[v1]
        if c0 == "HEAD" or c1 == "HEAD":
            continue
        if c0 == c1 and c0 in comp_edges:
            comp_edges[c0].append((v0, v1))
        elif {c0, c1}.issubset({"TORSO", "LEG_L", "LEG_R"}):
            # Pelvis/crotch seam edges belong to TORSO/PELVIS envelope
            comp_edges["TORSO"].append((v0, v1))

    slices = []
    for z_mm in z_levels_mm:
        z_world = z_floor_m + (z_mm / 1000.0)
        zone_tags = [name for name, lo, hi in DENSE_ZONES_MM if lo <= z_mm <= hi]
        step_density = "DENSE_5MM" if zone_tags else "BASE_10MM"

        comp_data = {}
        # At hip/pelvis Z >= 760 mm, LEG_L/LEG_R upper hip vertices form a single continuous pelvic envelope with TORSO
        for comp_name in ("TORSO", "ARM_L", "ARM_R", "LEG_L", "LEG_R"):
            if comp_name == "TORSO" and z_mm >= 760:
                edge_list = comp_edges["TORSO"] + comp_edges["LEG_L"] + comp_edges["LEG_R"]
            elif comp_name in ("LEG_L", "LEG_R") and z_mm >= 760:
                continue  # Merged into continuous pelvic envelope above crotch
            else:
                edge_list = comp_edges[comp_name]

            pts = []
            for v0, v1 in edge_list:
                p0 = coords[v0]
                p1 = coords[v1]
                z0, z1 = p0.z, p1.z
                if (z0 <= z_world <= z1) or (z1 <= z_world <= z0):
                    dz = z1 - z0
                    if abs(dz) < 1e-12:
                        pts.append((p0.x, p0.y))
                    else:
                        t = (z_world - z0) / dz
                        pts.append((p0.x + t * (p1.x - p0.x), p0.y + t * (p1.y - p0.y)))

            if len(pts) < 6:
                continue

            contour = order_and_resample_contour(pts, target_n=32)
            hull = convex_hull_2d(pts)
            perim_contour_mm = polygon_perimeter(contour) * 1000.0
            perim_hull_mm = polygon_perimeter(hull) * 1000.0
            area_m2, cent = polygon_area_and_centroid(contour)
            hull_area_m2, _ = polygon_area_and_centroid(hull)
            convexity = (area_m2 / hull_area_m2) if hull_area_m2 > 1e-10 else 1.0

            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            w_mm = (max(xs) - min(xs)) * 1000.0
            d_mm = (max(ys) - min(ys)) * 1000.0
            wd = (w_mm / d_mm) if d_mm > 1e-6 else 0.0
            curv = compute_curvature_stats(contour)
            curv["convexity_ratio"] = round(convexity, 4)

            asym = {}
            if comp_name == "TORSO":
                left_ext = max(xs) * 1000.0
                right_ext = abs(min(xs)) * 1000.0
                diff_mm = abs(left_ext - right_ext)
                asym = {
                    "left_max_x_mm": round(left_ext, 2),
                    "right_max_abs_x_mm": round(right_ext, 2),
                    "lr_half_width_diff_mm": round(diff_mm, 2),
                    "lr_asymmetry_pct": round((diff_mm / w_mm) * 100.0, 2) if w_mm > 1e-6 else 0.0,
                }

            comp_data[comp_name] = {
                "width_x_mm": round(w_mm, 2),
                "depth_y_mm": round(d_mm, 2),
                "aspect_ratio_wd": round(wd, 3),
                "perimeter_contour_mm": round(perim_contour_mm, 2),
                "perimeter_hull_mm": round(perim_hull_mm, 2),
                "area_cm2": round(area_m2 * 10000.0, 2),
                "centroid_xy_mm": [round(cent[0] * 1000.0, 2), round(cent[1] * 1000.0, 2)],
                "curvature": curv,
                "asymmetry": asym if asym else None,
                "contour_2d_mm": [[round(p[0] * 1000.0, 1), round(p[1] * 1000.0, 1)] for p in contour],
            }

        # Paired limb asymmetry at this Z
        paired_asym = {}
        for pair_label, k_l, k_r in (("ARM_LR", "ARM_L", "ARM_R"), ("LEG_LR", "LEG_L", "LEG_R")):
            if k_l in comp_data and k_r in comp_data:
                al = comp_data[k_l]["area_cm2"]
                ar = comp_data[k_r]["area_cm2"]
                avg = (al + ar) * 0.5
                paired_asym[pair_label] = {
                    "area_diff_cm2": round(abs(al - ar), 3),
                    "area_asymmetry_pct": round((abs(al - ar) / avg) * 100.0, 2) if avg > 1e-6 else 0.0,
                }

        slices.append(
            {
                "z_mm": z_mm,
                "z_pct_height": round((z_mm / 1650.0) * 100.0, 2),
                "sampling_mode": step_density,
                "dense_zones": zone_tags,
                "component_count": len(comp_data),
                "components": comp_data,
                "paired_limb_asymmetry": paired_asym if paired_asym else None,
            }
        )

    return {
        "atlas_id": "DMV_CROSS_SECTION_ATLAS",
        "version": "v003",
        "created_local": datetime.datetime.now().strftime("%Y-%m-%d"),
        "coordinate_system": "DMV_WORLD_METRIC_ZUP_YNEG_FRONT",
        "measurement_protocol": "MP-04_CONTINUOUS_CROSS_SECTION_ATLAS",
        "data_governance_warning": "ALL slice metrics below are OBSERVED_VALUE extracted from DMV_BODY_QUAD_BASELINE_v002.blend — NOT verified physical Ground Truth.",
        "source_mesh_observed": blend_path,
        "verification_status": "OBSERVED_FROM_V002_MESH_NOT_GROUND_TRUTH",
        "sampling_summary": {
            "z_min_mm": z_levels_mm[0],
            "z_max_mm": z_levels_mm[-1],
            "base_step_mm": 10.0,
            "dense_step_mm": 5.0,
            "total_z_slices": len(slices),
            "dense_zones_mm": DENSE_ZONES_MM,
        },
        "slices": slices,
    }


def extract_landmark_atlas(armature, coords, vert_comp, z_floor_m, blend_path):
    mw_arm = armature.matrix_world.copy()
    bones = armature.data.bones

    def bone_pt(bname, end="head"):
        if bname not in bones:
            return None
        b = bones[bname]
        p = mw_arm @ (b.head_local if end == "head" else b.tail_local)
        return [round(p.x, 4), round(p.y, 4), round(p.z - z_floor_m, 4)]

    def make_lm(lm_id, name, anat_def, obs_xyz, source_ref, rels, tol_cm, lock="UNLOCKED_OBSERVED_ONLY", ver="OBSERVED_FROM_V002_MESH_NOT_GROUND_TRUTH"):
        return {
            "landmark_id": lm_id,
            "name": name,
            "anatomical_definition": anat_def,
            "coordinate_system": "DMV_WORLD_METRIC_ZUP_YNEG_FRONT",
            "unit": "m",
            "target_value_xyz_m": None,
            "observed_value_xyz_m": obs_xyz,
            "observed_z_pct_height": round((obs_xyz[2] / 1.65) * 100.0, 2) if obs_xyz else None,
            "relationships": rels,
            "source_reference": source_ref,
            "source_reliability": "OBSERVED_V002_MESH_ONLY",
            "design_lock_status": lock,
            "tolerance_cm": tol_cm,
            "verification_status": ver,
        }

    # Surface extrema helpers
    torso_pts = [(c.x, c.y, c.z - z_floor_m) for c, comp in zip(coords, vert_comp) if comp == "TORSO"]
    all_pts = [(c.x, c.y, c.z - z_floor_m) for c in coords]

    def extrema(pt_list, cond, key_fn, pick_min=True):
        cand = [p for p in pt_list if cond(p)]
        if not cand:
            return None
        best = min(cand, key=key_fn) if pick_min else max(cand, key=key_fn)
        return [round(best[0], 4), round(best[1], 4), round(best[2], 4)]

    suprasternal = extrema(torso_pts, lambda p: abs(p[0]) < 0.015 and 1.31 <= p[2] <= 1.37, lambda p: p[1], pick_min=True)
    bust_l = extrema(torso_pts, lambda p: p[0] > 0.03 and 1.15 <= p[2] <= 1.25, lambda p: p[1], pick_min=True)
    bust_r = extrema(torso_pts, lambda p: p[0] < -0.03 and 1.15 <= p[2] <= 1.25, lambda p: p[1], pick_min=True)
    imf_l = extrema(torso_pts, lambda p: 0.05 <= p[0] <= 0.11 and 1.115 <= p[2] <= 1.155 and p[1] < -0.02, lambda p: p[1], pick_min=False)
    imf_r = extrema(torso_pts, lambda p: -0.11 <= p[0] <= -0.05 and 1.115 <= p[2] <= 1.155 and p[1] < -0.02, lambda p: p[1], pick_min=False)
    waist_l = extrema(torso_pts, lambda p: p[0] > 0.0 and 1.045 <= p[2] <= 1.065, lambda p: p[0], pick_min=False)
    waist_r = extrema(torso_pts, lambda p: p[0] < 0.0 and 1.045 <= p[2] <= 1.065, lambda p: p[0], pick_min=True)
    hip_l = extrema(all_pts, lambda p: p[0] > 0.0 and 0.80 <= p[2] <= 0.92, lambda p: p[0], pick_min=False)
    hip_r = extrema(all_pts, lambda p: p[0] < 0.0 and 0.80 <= p[2] <= 0.92, lambda p: p[0], pick_min=True)
    glute_l = extrema(all_pts, lambda p: p[0] > 0.02 and 0.84 <= p[2] <= 0.95, lambda p: p[1], pick_min=False)
    glute_r = extrema(all_pts, lambda p: p[0] < -0.02 and 0.84 <= p[2] <= 0.95, lambda p: p[1], pick_min=False)
    crotch = extrema(all_pts, lambda p: abs(p[0]) < 0.025 and 0.60 <= p[2] <= 0.90, lambda p: p[2], pick_min=True)
    heel_l = extrema(all_pts, lambda p: p[0] > 0.0 and p[2] <= 0.02, lambda p: p[2], pick_min=True)
    heel_r = extrema(all_pts, lambda p: p[0] < 0.0 and p[2] <= 0.02, lambda p: p[2], pick_min=True)

    landmarks = [
        make_lm("LM-01", "NECK_BASE_C7", "Base of cervical spine / neck_01 joint origin.", bone_pt("neck_01"), blend_path, ["Inferior to Head Lane Z=1.39 m", "Defines frozen neck band Z=[1.36,1.39] m"], 0.3),
        make_lm("LM-02", "SUPRASTERNAL_NOTCH", "Anterior midline sternal notch at base of neck.", suprasternal, blend_path, ["Anterior anchor of clavicle pair LM-03L/R"], 1.5),
        make_lm("LM-03L", "CLAVICLE_MEDIAL_L", "Left sternoclavicular joint origin.", bone_pt("clavicle_l"), blend_path, ["Mirrors LM-03R across X=0 (<=0.5 mm)"], 0.5),
        make_lm("LM-03R", "CLAVICLE_MEDIAL_R", "Right sternoclavicular joint origin.", bone_pt("clavicle_r"), blend_path, ["Mirrors LM-03L across X=0 (<=0.5 mm)"], 0.5),
        make_lm("LM-04L", "ACROMION_SHOULDER_L", "Left glenohumeral/acromion shoulder pivot.", bone_pt("upperarm_l"), blend_path, ["Defines biacromial span with LM-04R; clavicle slope with LM-03L"], 1.0),
        make_lm("LM-04R", "ACROMION_SHOULDER_R", "Right glenohumeral/acromion shoulder pivot.", bone_pt("upperarm_r"), blend_path, ["Defines biacromial span with LM-04L; clavicle slope with LM-03R"], 1.0),
        make_lm("LM-05L", "ELBOW_JOINT_L", "Left humeroulnar elbow hinge axis.", bone_pt("lowerarm_l"), blend_path, ["Humerus segment LM-04L -> LM-05L"], 1.0),
        make_lm("LM-05R", "ELBOW_JOINT_R", "Right humeroulnar elbow hinge axis.", bone_pt("lowerarm_r"), blend_path, ["Humerus segment LM-04R -> LM-05R"], 1.0),
        make_lm("LM-06L", "WRIST_JOINT_L", "Left radiocarpal wrist pivot.", bone_pt("hand_l"), blend_path, ["Forearm segment LM-05L -> LM-06L"], 1.0),
        make_lm("LM-06R", "WRIST_JOINT_R", "Right radiocarpal wrist pivot.", bone_pt("hand_r"), blend_path, ["Forearm segment LM-05R -> LM-06R"], 1.0),
        make_lm("LM-07L", "BUST_APEX_THELION_L", "Anterior-most projection point of left breast.", bust_l, blend_path, ["Superior to IMF LM-08L; symmetric with LM-07R"], 2.0),
        make_lm("LM-07R", "BUST_APEX_THELION_R", "Anterior-most projection point of right breast.", bust_r, blend_path, ["Superior to IMF LM-08R; symmetric with LM-07L"], 2.0),
        make_lm("LM-08L", "INFRAMAMMARY_FOLD_L", "Left inferior breast-thorax crease.", imf_l, blend_path, ["Inferior to LM-07L; anchors MP-03 underbust plane"], 1.5),
        make_lm("LM-08R", "INFRAMAMMARY_FOLD_R", "Right inferior breast-thorax crease.", imf_r, blend_path, ["Inferior to LM-07R; anchors MP-03 underbust plane"], 1.5),
        make_lm("LM-09", "LUMBAR_WAIST_SPINE", "Lumbar spine_01 pivot behind natural waist.", bone_pt("spine_01"), blend_path, ["Anchors lumbar lordosis & forward-bend hinge"], 1.5),
        make_lm("LM-10L", "WAIST_LATERAL_INDENT_L", "Left lateral narrowest waist indentation.", waist_l, blend_path, ["Defines waist width X with LM-10R"], 1.0),
        make_lm("LM-10R", "WAIST_LATERAL_INDENT_R", "Right lateral narrowest waist indentation.", waist_r, blend_path, ["Defines waist width X with LM-10L"], 1.0),
        make_lm("LM-11", "PELVIS_ROOT_CENTER", "Pelvic center / root bone pivot.", bone_pt("pelvis"), blend_path, ["Primary mass center of lower torso"], 1.5),
        make_lm("LM-12L", "HIP_ACETABULUM_L", "Left femoral head / hip socket pivot.", bone_pt("thigh_l"), blend_path, ["Femur origin; symmetric with LM-12R"], 1.0),
        make_lm("LM-12R", "HIP_ACETABULUM_R", "Right femoral head / hip socket pivot.", bone_pt("thigh_r"), blend_path, ["Femur origin; symmetric with LM-12L"], 1.0),
        make_lm("LM-13L", "OUTER_HIP_MAX_L", "Left widest lateral hip/trochanter contour.", hip_l, blend_path, ["Defines max hip breadth with LM-13R"], 1.5),
        make_lm("LM-13R", "OUTER_HIP_MAX_R", "Right widest lateral hip/trochanter contour.", hip_r, blend_path, ["Defines max hip breadth with LM-13L"], 1.5),
        make_lm("LM-14L", "GLUTEAL_APEX_L", "Left posterior-most gluteal projection.", glute_l, blend_path, ["Superior/posterior dual-peak partner to LM-13L"], 2.0),
        make_lm("LM-14R", "GLUTEAL_APEX_R", "Right posterior-most gluteal projection.", glute_r, blend_path, ["Superior/posterior dual-peak partner to LM-13R"], 2.0),
        make_lm("LM-15", "CROTCH_INSEAM_LOWEST", "Lowest medial perineal/crotch surface point.", crotch, blend_path, ["Defines standing inseam height from Z=0"], 2.0),
        make_lm("LM-16L", "KNEE_JOINT_L", "Left tibiofemoral knee hinge axis.", bone_pt("calf_l"), blend_path, ["Femur LM-12L->LM-16L; Tibia LM-16L->LM-17L"], 1.5),
        make_lm("LM-16R", "KNEE_JOINT_R", "Right tibiofemoral knee hinge axis.", bone_pt("calf_r"), blend_path, ["Femur LM-12R->LM-16R; Tibia LM-16R->LM-17R"], 1.5),
        make_lm("LM-17L", "ANKLE_MALLEOLUS_L", "Left talocrural ankle joint axis.", bone_pt("foot_l"), blend_path, ["Inferior end of tibia segment"], 0.8),
        make_lm("LM-17R", "ANKLE_MALLEOLUS_R", "Right talocrural ankle joint axis.", bone_pt("foot_r"), blend_path, ["Inferior end of tibia segment"], 0.8),
        make_lm("LM-18L", "HEEL_PLANTAR_FLOOR_L", "Left barefoot plantar floor contact.", heel_l, blend_path, ["Floor reference Z=0.000 m"], 0.2),
        make_lm("LM-18R", "HEEL_PLANTAR_FLOOR_R", "Right barefoot plantar floor contact.", heel_r, blend_path, ["Floor reference Z=0.000 m"], 0.2),
    ]

    # Derived inter-landmark geometry (observed)
    def dist_cm(a, b):
        if not a or not b:
            return None
        return round(math.dist(a, b) * 100.0, 2)

    sh_l = bone_pt("upperarm_l")
    sh_r = bone_pt("upperarm_r")
    el_l = bone_pt("lowerarm_l")
    wr_l = bone_pt("hand_l")
    hi_l = bone_pt("thigh_l")
    kn_l = bone_pt("calf_l")
    an_l = bone_pt("foot_l")
    cl_l = bone_pt("clavicle_l")

    clav_angle = None
    if cl_l and sh_l:
        dx = abs(sh_l[0] - cl_l[0])
        dz = sh_l[2] - cl_l[2]
        clav_angle = round(math.degrees(math.atan2(dz, dx)), 2)

    femur_cm = dist_cm(hi_l, kn_l)
    tibia_cm = dist_cm(kn_l, an_l)
    crural = round(tibia_cm / femur_cm, 3) if (femur_cm and tibia_cm) else None

    return {
        "atlas_id": "DMV_LANDMARK_ATLAS",
        "version": "v003",
        "created_local": datetime.datetime.now().strftime("%Y-%m-%d"),
        "coordinate_system": "DMV_WORLD_METRIC_ZUP_YNEG_FRONT",
        "measurement_protocol": "MP-05_3D_LANDMARK_EXTRACTION",
        "data_governance_warning": "ALL observed_value_xyz_m coordinates below were extracted from DMV_BODY_QUAD_BASELINE_v002.blend and MUST NOT be treated as verified physical Ground Truth.",
        "source_mesh_observed": blend_path,
        "landmark_count": len(landmarks),
        "derived_inter_landmark_relations_observed": {
            "biacromial_joint_span_cm": dist_cm(sh_l, sh_r),
            "humerus_length_cm": dist_cm(sh_l, el_l),
            "forearm_length_cm": dist_cm(el_l, wr_l),
            "clavicle_elevation_deg": clav_angle,
            "bust_apex_inter_distance_cm": dist_cm(bust_l, bust_r),
            "femur_length_cm": femur_cm,
            "tibia_length_cm": tibia_cm,
            "crural_index_tibia_over_femur": crural,
            "inseam_z_cm": round(crotch[2] * 100.0, 2) if crotch else None,
        },
        "landmarks": landmarks,
    }


def main():
    args = parse_args()
    armature, body_obj = find_armature_and_body()
    coords, edges, vert_comp, z_floor_pre, h_pre, z_floor_final, h_final = get_pre_subsurf_world_data(body_obj)
    blend_path = bpy.data.filepath

    lm_atlas = extract_landmark_atlas(armature, coords, vert_comp, z_floor_pre, blend_path)
    lm_atlas["height_observed_cm"] = {
        "pre_subsurf_deformed_cm": round(h_pre, 2),
        "final_subdivided_cm": round(h_final, 2),
        "subsurf_shrinkage_cm": round(h_pre - h_final, 2),
    }

    cs_atlas = extract_cross_section_atlas(coords, edges, vert_comp, z_floor_pre, blend_path)

    os.makedirs(os.path.dirname(os.path.abspath(args.out_landmarks)), exist_ok=True)
    with open(args.out_landmarks, "w", encoding="utf-8") as f:
        json.dump(lm_atlas, f, indent=2, ensure_ascii=False)

    os.makedirs(os.path.dirname(os.path.abspath(args.out_sections)), exist_ok=True)
    with open(args.out_sections, "w", encoding="utf-8") as f:
        json.dump(cs_atlas, f, indent=2, ensure_ascii=False)

    print(f"[WP-03] Wrote {lm_atlas['landmark_count']} 3D landmarks -> {args.out_landmarks}")
    print(f"[WP-04] Wrote {cs_atlas['sampling_summary']['total_z_slices']} continuous cross-sections -> {args.out_sections}")
    print(f"[WP-03] Derived relations: {json.dumps(lm_atlas['derived_inter_landmark_relations_observed'])}")


if __name__ == "__main__":
    main()
