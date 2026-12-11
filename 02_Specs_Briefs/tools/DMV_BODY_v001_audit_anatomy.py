import json
import math
import os
import sys
import bpy
from mathutils import Vector

BLEND_PATH = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend"
OUT_JSON = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\04_Reviews\DMV_BODY_v001\measurements_v013.json"


def convex_hull_2d(points):
    pts = sorted(set((round(p[0], 6), round(p[1], 6)) for p in points))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def hull_perimeter(hull):
    if len(hull) < 2:
        return 0.0
    n = len(hull)
    return sum(math.hypot(hull[(i + 1) % n][0] - hull[i][0], hull[(i + 1) % n][1] - hull[i][1]) for i in range(n))


def get_slice_loops(coords, faces, zw):
    segs = []
    for f in faces:
        pts_f = []
        n = len(f)
        for k in range(n):
            p0 = coords[f[k]]
            p1 = coords[f[(k + 1) % n]]
            if (p0.z <= zw <= p1.z) or (p1.z <= zw <= p0.z):
                dz = p1.z - p0.z
                if abs(dz) < 1e-12:
                    continue
                t = (zw - p0.z) / dz
                if 0.0 <= t <= 1.0:
                    pts_f.append((round(p0.x + t * (p1.x - p0.x), 5), round(p0.y + t * (p1.y - p0.y), 5)))
        if len(pts_f) >= 2 and pts_f[0] != pts_f[-1]:
            segs.append((pts_f[0], pts_f[-1]))
    if not segs:
        return []
    adj = {}
    for a, b in segs:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    visited = set()
    loops = []
    for node in adj:
        if node in visited:
            continue
        comp = []
        stack = [node]
        visited.add(node)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nb in adj.get(cur, ()):
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        if len(comp) >= 6:
            xs = [p[0] for p in comp]
            cx = sum(xs) / len(xs)
            loops.append((abs(cx), -(max(xs) - min(xs)), comp))
    loops.sort(key=lambda item: (item[0], item[1]))
    return loops


def get_torso_slice(coords, faces, zw):
    for _, _, comp in get_slice_loops(coords, faces, zw):
        xs = [p[0] for p in comp]
        if min(xs) < -0.01 and max(xs) > 0.01:
            return comp
    return []


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    body = bpy.data.objects["Amala for Genesis 9 Mesh"]
    rig = bpy.data.objects["Amala for Genesis 9"]

    # Exclude arm vertices cleanly on base mesh first, then evaluate on Subsurf level 1 (and compare with level 0)
    arm_kw = ("upperarm", "forearm", "hand", "thumb", "index", "mid", "ring", "pinky", "metacarpal", "shoulder")
    arm_g = {body.vertex_groups[g.name].index for g in body.vertex_groups if any(k in g.name.lower() for k in arm_kw)}
    arm_verts = {v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in arm_g) > 0.12}

    sub = next((m for m in body.modifiers if m.type == "SUBSURF"), None)
    # Measure on Subsurf level 1 (actual viewport/render smooth geometry) by slicing all polygons,
    # and also measure on base mesh excluding arm_verts to verify no arm bleed!
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    coords = [mw @ v.co for v in me.vertices]
    faces = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()

    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    height_cm = (zt - zf) * 100.0

    # Also get base mesh (levels=0) without arm_verts for bust/waist/hip comparison
    if sub:
        sub.levels = 0
        sub.show_viewport = False
    bpy.context.view_layer.update()
    dg0 = bpy.context.evaluated_depsgraph_get()
    ev0 = body.evaluated_get(dg0)
    me0 = ev0.to_mesh()
    mw0 = ev0.matrix_world
    coords0 = [mw0 @ v.co for v in me0.vertices]
    faces0_noarm = [list(p.vertices) for p in me0.polygons if not any(vi in arm_verts for vi in p.vertices)]
    ev0.to_mesh_clear()
    if sub:
        sub.show_viewport = True
        sub.levels = 1
    bpy.context.view_layer.update()

    def scan_band(c_list, f_list, z_lo, z_hi, mode="max"):
        best = None
        z = z_lo
        while z <= z_hi + 1e-6:
            pts = get_torso_slice(c_list, f_list, zf + z / 100.0)
            if len(pts) >= 8:
                g = hull_perimeter(convex_hull_2d(pts)) * 100.0
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                w = (max(xs) - min(xs)) * 100.0
                d = (max(ys) - min(ys)) * 100.0
                if best is None or (mode == "max" and g > best["girth_cm"]) or (mode == "min" and g < best["girth_cm"]):
                    best = {
                        "girth_cm": round(g, 2),
                        "z_cm": round(z, 2),
                        "width_cm": round(w, 2),
                        "depth_cm": round(d, 2),
                        "wd_ratio": round(w / d, 3) if d > 1e-6 else 0.0,
                    }
            z += 0.25
        return best

    bust_s1 = scan_band(coords, faces, 110.0, 124.0, "max")
    waist_s1 = scan_band(coords, faces, 97.0, 109.0, "min")
    hip_s1 = scan_band(coords, faces, 74.0, 90.0, "max")

    bust_s0_noarm = scan_band(coords0, faces0_noarm, 110.0, 124.0, "max")
    waist_s0_noarm = scan_band(coords0, faces0_noarm, 97.0, 109.0, "min")
    hip_s0_noarm = scan_band(coords0, faces0_noarm, 74.0, 90.0, "max")

    # Crotch / Inseam: find highest Z where two separate leg loops exist (L and R)
    last_sep_z = None
    z = 60.0
    while z <= 86.0:
        loops = get_slice_loops(coords, faces, zf + z / 100.0)
        leg_loops = [lp for _, _, lp in loops if len(lp) >= 8 and abs(sum(p[0] for p in lp)/len(lp)) > 0.015]
        # Check if there is at least one left loop (cx > 0.015) and one right loop (cx < -0.015)
        has_l = any(sum(p[0] for p in lp)/len(lp) > 0.015 and max(p[0] for p in lp) < 0.22 for lp in leg_loops)
        has_r = any(sum(p[0] for p in lp)/len(lp) < -0.015 and min(p[0] for p in lp) > -0.22 for lp in leg_loops)
        if has_l and has_r:
            last_sep_z = round(z, 2)
        z += 0.25

    # Shoulder width (biacromial / l_upperarm.head <-> r_upperarm.head and outer deltoid span)
    l_ua = rig.pose.bones["l_upperarm"].head
    r_ua = rig.pose.bones["r_upperarm"].head
    biacromial_cm = round((l_ua - r_ua).length * 100.0, 2)

    # Rig leg segments
    th = (rig.pose.bones["l_thigh"].head - rig.pose.bones["l_shin"].head).length * 100.0
    sh = (rig.pose.bones["l_shin"].head - rig.pose.bones["l_foot"].head).length * 100.0

    # Leg inner gaps
    gaps = {}
    for name, zlo, zhi in [("MidThigh(58-62)", 0.58, 0.62), ("Knee(41-44)", 0.41, 0.44), ("Calf(25-29)", 0.25, 0.29), ("Ankle(7-9)", 0.07, 0.09), ("Foot(0-5)", 0.00, 0.05)]:
        pts_l = [c for c in coords if 0.001 < c.x < 0.15 and zlo <= (c.z - zf) <= zhi]
        pts_r = [c for c in coords if -0.15 < c.x < -0.001 and zlo <= (c.z - zf) <= zhi]
        if pts_l and pts_r:
            gaps[name] = round((min(c.x for c in pts_l) - max(c.x for c in pts_r)) * 100.0, 2)

    report = {
        "blend": BLEND_PATH,
        "height_cm": round(height_cm, 2),
        "subsurf1_torso_slices": {
            "bust": bust_s1,
            "waist": waist_s1,
            "hip": hip_s1,
            "whr": round(waist_s1["girth_cm"] / hip_s1["girth_cm"], 3),
            "wbr": round(waist_s1["girth_cm"] / bust_s1["girth_cm"], 3),
        },
        "base_noarm_slices": {
            "bust": bust_s0_noarm,
            "waist": waist_s0_noarm,
            "hip": hip_s0_noarm,
        },
        "crotch_inseam_cm": round(last_sep_z + 0.25, 2) if last_sep_z else None,
        "last_separate_thighs_z_cm": last_sep_z,
        "biacromial_shoulder_cm": biacromial_cm,
        "rig_leg_segments": {
            "femur_cm": round(th, 2),
            "tibia_cm": round(sh, 2),
            "crural_tibia_over_femur": round(sh / th, 3),
        },
        "leg_inner_gaps_cm": gaps,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
