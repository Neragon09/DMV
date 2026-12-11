import bpy
import math
from mathutils import Vector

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

def perim(pts):
    if len(pts) < 2: return 0.0
    return sum(math.hypot(pts[(i+1)%len(pts)][0]-pts[i][0], pts[(i+1)%len(pts)][1]-pts[i][1]) for i in range(len(pts)))

def slice_mesh(coords, faces, zw):
    segs = []
    for f in faces:
        pf = []
        n = len(f)
        for k in range(n):
            p0, p1 = coords[f[k]], coords[f[(k+1)%n]]
            if (p0.z <= zw <= p1.z) or (p1.z <= zw <= p0.z):
                dz = p1.z - p0.z
                if abs(dz) < 1e-12: continue
                t = (zw - p0.z) / dz
                if 0.0 <= t <= 1.0:
                    pf.append((round(p0.x + t*(p1.x - p0.x), 5), round(p0.y + t*(p1.y - p0.y), 5)))
        if len(pf) >= 2 and pf[0] != pf[-1]:
            segs.append((pf[0], pf[-1]))
    adj = {}
    for a, b in segs:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    vis = set()
    loops = []
    for node in adj:
        if node in vis: continue
        comp, st = [], [node]
        vis.add(node)
        while st:
            cur = st.pop()
            comp.append(cur)
            for nb in adj.get(cur, ()):
                if nb not in vis:
                    vis.add(nb); st.append(nb)
        if len(comp) >= 6:
            loops.append(comp)
    return loops

bpy.ops.wm.open_mainfile(filepath=r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend")
body = bpy.data.objects["Amala for Genesis 9 Mesh"]
rig = bpy.data.objects["Amala for Genesis 9"]

# Base mesh (levels=0) without ANY arm/hand vertices
sub = next((m for m in body.modifiers if m.type == "SUBSURF"), None)
if sub: sub.show_viewport = False
bpy.context.view_layer.update()

arm_kw = ("upperarm", "forearm", "hand", "thumb", "index", "mid", "ring", "pinky", "metacarpal")
arm_g = {body.vertex_groups[g.name].index for g in body.vertex_groups if any(k in g.name.lower() for k in arm_kw)}
arm_verts = {v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in arm_g) > 0.05}

dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me = ev.to_mesh()
mw = ev.matrix_world
coords = [mw @ v.co for v in me.vertices]
faces_noarm = [list(p.vertices) for p in me.polygons if not any(vi in arm_verts for vi in p.vertices)]
ev.to_mesh_clear()

zf = min(c.z for c in coords)
zt = max(c.z for c in coords)
print(f"=== TRUE NO-ARM AUDIT OF DMV_BODY_v001 (Height = {(zt-zf)*100:.2f} cm) ===")

# 1. Scan Hip Z=75..92 in detail, printing BOTH Convex Hull AND Raw Loop stats + X/Y bounds!
print("\n--- HIP SLICES (Z=76..90 cm, NO ARMS) ---")
for zcm in range(76, 91, 2):
    loops = slice_mesh(coords, faces_noarm, zf + zcm/100.0)
    torso = [lp for lp in loops if min(p[0] for p in lp) < -0.02 and max(p[0] for p in lp) > 0.02]
    if torso:
        lp = max(torso, key=len)
        ch = convex_hull_2d(lp)
        xs = [p[0]*100 for p in lp]
        ys = [p[1]*100 for p in lp]
        w = max(xs) - min(xs)
        d = max(ys) - min(ys)
        # Approximate real tape-measure by angular-sorted boundary points
        cx, cy = sum(xs)/len(xs), sum(ys)/len(ys)
        ang_pts = sorted(lp, key=lambda p: math.atan2(p[1]*100 - cy, p[0]*100 - cx))
        print(f"  Z={zcm:2d}cm | ConvexHull={perim(ch)*100:5.2f}cm | W={w:5.2f}cm | D={d:5.2f}cm | W/D={w/d:.3f} | X=[{min(xs):6.2f},{max(xs):6.2f}] Y=[{min(ys):6.2f},{max(ys):6.2f}]")

# 2. True Crotch Inseam (exact 0.25cm scan of when 2 separate thigh loops merge into 1 pelvis loop, NO ARMS)
last_sep_z = None
for z4 in range(72*4, 83*4 + 1):
    zcm = z4 / 4.0
    loops = slice_mesh(coords, faces_noarm, zf + zcm/100.0)
    # Check if there are 2 separate thigh loops (one strictly X>0, one strictly X<0)
    has_l = any(min(p[0] for p in lp) > 0.0 and max(p[0] for p in lp) < 0.22 for lp in loops)
    has_r = any(max(p[0] for p in lp) < 0.0 and min(p[0] for p in lp) > -0.22 for lp in loops)
    if has_l and has_r:
        last_sep_z = zcm
print(f"\n--- TRUE ANATOMICAL INSEAM (0.25 cm exact slice, NO ARMS) ---")
print(f"  Last separate thighs Z = {last_sep_z} cm -> True Crotch Inseam = {last_sep_z + 0.25 if last_sep_z else None} cm")
print(f"  Pelvis/Thigh bone head Z       = {(rig.pose.bones['l_thigh'].head.z - zf)*100:.2f} cm")
print(f"  Knee (l_shin.head) Z           = {(rig.pose.bones['l_shin'].head.z - zf)*100:.2f} cm")
print(f"  Ankle (l_foot.head) Z          = {(rig.pose.bones['l_foot'].head.z - zf)*100:.2f} cm")
th_len = (rig.pose.bones['l_thigh'].head - rig.pose.bones['l_shin'].head).length*100
sh_len = (rig.pose.bones['l_shin'].head - rig.pose.bones['l_foot'].head).length*100
print(f"  Femur = {th_len:.2f} cm | Tibia = {sh_len:.2f} cm | Crural = {sh_len/th_len:.3f}")

# 3. True Shoulder Width (both bone biacromial AND outer deltoid skin span)
l_ua = rig.pose.bones["l_upperarm"].head
r_ua = rig.pose.bones["r_upperarm"].head
sh_skin = [c.x*100 for c in coords if 1.28 <= (c.z - zf) <= 1.37]
print(f"\n--- TRUE SHOULDER WIDTH ---")
print(f"  Biacromial (l_upperarm.head <-> r_upperarm.head) = {(l_ua - r_ua).length*100:.2f} cm")
print(f"  Outer Deltoid-to-Deltoid skin span (Z=128..137)  = {max(sh_skin) - min(sh_skin):.2f} cm")

# 4. Also check Bust & Waist true values
print("\n--- BUST & WAIST (NO ARMS) ---")
for label, zlo, zhi, mode in [("Bust", 110, 122, "max"), ("Waist", 98, 108, "min")]:
    best = None
    for zcm2 in range(zlo*2, zhi*2+1):
        zcm = zcm2 / 2.0
        loops = slice_mesh(coords, faces_noarm, zf + zcm/100.0)
        torso = [lp for lp in loops if min(p[0] for p in lp) < -0.02 and max(p[0] for p in lp) > 0.02]
        if torso:
            lp = max(torso, key=len)
            g = perim(convex_hull_2d(lp))*100
            xs = [p[0]*100 for p in lp]; ys = [p[1]*100 for p in lp]
            if best is None or (mode=="max" and g>best[0]) or (mode=="min" and g<best[0]):
                best = (g, zcm, max(xs)-min(xs), max(ys)-min(ys))
    print(f"  {label:6s}: {best[0]:.2f} cm at Z={best[1]:.1f} cm | W={best[2]:.2f} D={best[3]:.2f}")

# 5. Export JSON audit report alongside review package
import json, os
hip_best = None
hip_slices = {}
for zcm in range(76, 91, 2):
    loops = slice_mesh(coords, faces_noarm, zf + zcm/100.0)
    torso = [lp for lp in loops if min(p[0] for p in lp) < -0.02 and max(p[0] for p in lp) > 0.02]
    if torso:
        lp = max(torso, key=len)
        g = perim(convex_hull_2d(lp))*100
        xs = [p[0]*100 for p in lp]; ys = [p[1]*100 for p in lp]
        w, d = max(xs)-min(xs), max(ys)-min(ys)
        hip_slices[f"Z_{zcm}cm"] = {"girth_cm": round(g, 2), "width_cm": round(w, 2), "depth_cm": round(d, 2), "wd_ratio": round(w/d, 3)}
        if hip_best is None or g > hip_best[0]:
            hip_best = (g, float(zcm), w, d)

def _best_torso(zlo, zhi, mode):
    b_res = None
    for zcm2 in range(zlo*2, zhi*2+1):
        zcm = zcm2 / 2.0
        loops = slice_mesh(coords, faces_noarm, zf + zcm/100.0)
        torso = [lp for lp in loops if min(p[0] for p in lp) < -0.02 and max(p[0] for p in lp) > 0.02]
        if torso:
            lp = max(torso, key=len)
            g = perim(convex_hull_2d(lp))*100
            xs = [p[0]*100 for p in lp]; ys = [p[1]*100 for p in lp]
            if b_res is None or (mode=="max" and g>b_res[0]) or (mode=="min" and g<b_res[0]):
                b_res = (round(g, 2), zcm, round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2), round((max(xs)-min(xs))/(max(ys)-min(ys)), 3))
    return b_res

bust_b = _best_torso(110, 122, "max")
waist_b = _best_torso(98, 108, "min")
true_inseam = (last_sep_z + 0.25) if last_sep_z else None
out_json = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\04_Reviews\DMV_BODY_v001\DMV_BODY_v001_measurements.json"
os.makedirs(os.path.dirname(out_json), exist_ok=True)
report = {
    "version": "DMV_BODY_v001",
    "blend": r"P1_DMV_Model\03_Working\DMV_BODY_v001.blend",
    "height_cm": round((zt - zf) * 100, 2),
    "bust": {"girth_cm": bust_b[0], "z_cm": bust_b[1], "width_cm": bust_b[2], "depth_cm": bust_b[3], "wd_ratio": bust_b[4]},
    "waist": {"girth_cm": waist_b[0], "z_cm": waist_b[1], "width_cm": waist_b[2], "depth_cm": waist_b[3], "wd_ratio": waist_b[4]},
    "hip_max_even_slice": {"girth_cm": round(hip_best[0], 2), "z_cm": hip_best[1], "width_cm": round(hip_best[2], 2), "depth_cm": round(hip_best[3], 2), "wd_ratio": round(hip_best[2]/hip_best[3], 3)},
    "hip_slices": hip_slices,
    "true_crotch_inseam_cm": true_inseam,
    "femur_cm": round(th_len, 2),
    "tibia_cm": round(sh_len, 2),
    "crural_index": round(sh_len / th_len, 3),
    "biacromial_bone_cm": round((l_ua - r_ua).length * 100, 2),
    "outer_deltoid_shoulder_cm": round(max(sh_skin) - min(sh_skin), 2),
}
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
print("[SAVED]", out_json)
