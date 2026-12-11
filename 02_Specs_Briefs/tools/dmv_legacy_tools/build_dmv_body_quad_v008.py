r"""
DMV Body Lane Quad v008 — Rounded Youthful Bust & Smooth Elongated Waist Resculpt (Blender 5.3)

Built non-destructively from DMV_BODY_QUAD_BASELINE_v007.blend (v005, v006, v007 untouched).
Focused anatomical volume & contour refinement per Gon's visual review:
  1. Bust (Vong 1, Z=1.13..1.31 m):
     - Lift breast volume higher (+1.2 cm, apex Z ~ 1.22-1.23 m) & tilt apex forward-horizontal (no droop)
     - Fill upper-pole & medial dome for soft, full, rounded natural hemisphere on slender ribcage
     - Soften harsh underbust & lateral-breast pinch; remove mid-back/lateral rib bulge (Z=1.14..1.22 m)
     - Realistic 4-way stretch Unitard fabric tension across sternum & underbust (zero vacuum-suck creases)
  2. Waist (Eo, Z=0.92..1.18 m):
     - Replace sharp "V-pinch" waist indent with long, graceful, organic S-curve from ribcage -> waist -> hip
     - Round waist cross-section slightly (W/D ~ 1.36-1.40) and smooth anterior sub-bust -> upper-abdomen line
     - Preserve sleek Hip W/D ~ 1.53-1.55 (W ~ 34.0 cm, D ~ 22.0 cm)
  3. Hard Locks:
     - Height 165.0 cm | Bust 92.0 +/- 0.12 cm | Waist 58.0 +/- 0.12 cm | Hip 94.0 +/- 0.12 cm
     - Frozen Neck Band Z >= 1.358 m delta == 0.000000 m
     - 100% Pure Quad Body & Unitard | Neutral BVH overlaps == 0
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v007\3d\DMV_BODY_QUAD_BASELINE_v007.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v008.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v008\3d"

EXCLUDE_ARM_HEAD_TOKENS = (
    "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "head"
)


def smooth_cosine_bell(z, z_lo, z_peak, z_hi):
    if z <= z_lo or z >= z_hi:
        return 0.0
    t = (z - z_lo) / (z_peak - z_lo) if z <= z_peak else (z_hi - z) / (z_hi - z_peak)
    return 0.5 * (1.0 - math.cos(math.pi * t))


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


def eval_coords_edges(obj, bypass_subsurf=False):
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


def measure_band_girth(body_obj, torso_mask, z_lo, z_hi, mode):
    coords, edges = eval_coords_edges(body_obj, bypass_subsurf=True)
    zf = min(c.z for c in coords)
    best_g = best_z = None
    z = z_lo
    while z <= z_hi + 1e-6:
        zw = zf + z / 100.0
        pts = []
        for v0, v1 in edges:
            if v0 not in torso_mask or v1 not in torso_mask:
                continue
            p0, p1 = coords[v0], coords[v1]
            if (p0.z <= zw <= p1.z) or (p1.z <= zw <= p0.z):
                dz = p1.z - p0.z
                if abs(dz) < 1e-12:
                    pts.append((p0.x, p0.y))
                else:
                    t = (zw - p0.z) / dz
                    pts.append((p0.x + t * (p1.x - p0.x), p0.y + t * (p1.y - p0.y)))
        if len(pts) >= 6:
            g = hull_perimeter(convex_hull_2d(pts)) * 100.0
            if best_g is None or (mode == "max" and g > best_g) or (mode == "min" and g < best_g):
                best_g, best_z = g, z
        z += 0.25
    return best_g, best_z, zf


def measure_slice_wd(body_obj, torso_mask, z_cm, z_floor):
    coords, _ = eval_coords_edges(body_obj, bypass_subsurf=True)
    zw = z_floor + z_cm / 100.0
    pts = [coords[i] for i in torso_mask if abs(coords[i].z - zw) < 0.012]
    if not pts:
        return 0.0, 0.0, 0.0
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    w = (max(xs) - min(xs)) * 100.0
    d = (max(ys) - min(ys)) * 100.0
    return w, d, (w / d if d > 1e-6 else 0.0)


def smooth_region_in_bmesh(body_obj, cond_fn, iterations=3, factor=0.35):
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    mw = body_obj.matrix_world
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    if basis:
        for v, bco in zip(bm.verts, basis.data):
            v.co = bco.co.copy()
    bm.verts.ensure_lookup_table()
    roi = [v for v in bm.verts if cond_fn(mw @ v.co)]
    for _ in range(iterations):
        upd = {}
        for v in roi:
            nbrs = [e.other_vert(v).co for e in v.link_edges]
            if nbrs:
                avg = sum(nbrs, Vector((0, 0, 0))) / len(nbrs)
                upd[v] = v.co.lerp(avg, factor)
        for v, co in upd.items():
            v.co = co
    for i, v in enumerate(bm.verts):
        body_obj.data.vertices[i].co = v.co.copy()
        if basis:
            basis.data[i].co = v.co.copy()
    bm.free()
    body_obj.data.update()
    bpy.context.view_layer.update()


def resculpt_bust_and_waist(body_obj, torso_mask, z_floor):
    """
    Deep anatomical volume & softness refinement for Bust (Vong 1) and Waist (Eo):
      A. Bust lift + fuller rounded upper-medial dome + softer underbust transition (no droop/pouch)
      B. Eliminate sharp waist V-pinch -> long, flowing S-curve from ribcage (Z=1.18) -> waist (Z=1.06) -> high hip (Z=0.95)
      C. Remove lateral back/ribcage bulge (Z=1.12..1.20) so BACK silhouette flows cleanly
      D. Soften anterior upper-abdomen / sub-bust hollow in RIGHT profile
    """
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()

    def get_co(i):
        return basis.data[i].co if basis else body_obj.data.vertices[i].co

    def set_co(i, co):
        if basis:
            basis.data[i].co = co
        body_obj.data.vertices[i].co = co

    # Pre-compute smooth target half-width curve X_target(z) across torso Z=0.88..1.22
    # Real DMV v005 sleek lateral profile (half-width in meters):
    #   Z=1.22 (under-arm/upper rib): ~0.128 m
    #   Z=1.15 (underbust ribcage):   ~0.118 m
    #   Z=1.065 (natural waist):      ~0.104 m (W=20.8 cm)
    #   Z=0.98 (upper iliac crest):   ~0.140 m
    #   Z=0.88 (hip peak):            ~0.170 m (W=34.0 cm)
    def smooth_lateral_envelope(zn):
        # Smooth cubic-like cosine interpolation between key anatomical stations
        stations = [
            (0.875, 0.1700),
            (0.935, 0.1575),
            (0.990, 0.1340),
            (1.045, 0.1085),
            (1.075, 0.1045),
            (1.120, 0.1125),
            (1.165, 0.1205),
            (1.220, 0.1285),
        ]
        if zn <= stations[0][0]:
            return stations[0][1]
        if zn >= stations[-1][0]:
            return stations[-1][1]
        for k in range(len(stations) - 1):
            z0, x0 = stations[k]
            z1, x1 = stations[k + 1]
            if z0 <= zn <= z1:
                t = (zn - z0) / (z1 - z0)
                st = 0.5 * (1.0 - math.cos(math.pi * t))
                return x0 + (x1 - x0) * st
        return 0.120

    # Measure current lateral half-width at 1 cm bins in Z=0.87..1.23 for torso
    bin_max_x = {}
    for i in torso_mask:
        w = mw @ get_co(i)
        zn = w.z - z_floor
        if 0.86 <= zn <= 1.24:
            b = round(zn * 100)
            # Exclude anterior breast tissue when measuring lateral torso envelope above Z=1.14
            if zn > 1.14 and w.y < -0.10:
                continue
            bin_max_x[b] = max(bin_max_x.get(b, 0.0), abs(w.x))

    for i in range(len(body_obj.data.vertices)):
        w = mw @ get_co(i)
        zn = w.z - z_floor
        if zn >= 1.356 or i not in torso_mask:
            continue

        # --- A. BUST (VONG 1): Higher, rounder, fuller upper-medial dome, zero droop ---
        if 1.13 <= zn <= 1.32 and w.y < -0.04:
            ant_w = min(1.0, max(0.0, (-w.y - 0.04) / 0.11))
            # Breast dome centered around x=+-0.068 m, z=1.215 m
            rad_x = math.exp(-((abs(w.x) - 0.068) / 0.072) ** 2)
            # 1. Additional gentle lift (+1.1 cm) & upward rotation of lower pole
            w_lift = smooth_cosine_bell(zn, 1.13, 1.205, 1.305)
            w.z += 0.0115 * w_lift * ant_w * rad_x
            # 2. Fill upper-pole & upper-medial slope (Z=1.21..1.31) so RIGHT profile is softly convex, not concave
            if 1.195 <= zn <= 1.315:
                w_up = smooth_cosine_bell(zn, 1.195, 1.255, 1.315)
                rad_med = math.exp(-((abs(w.x) - 0.058) / 0.078) ** 2)
                w.y -= 0.0145 * w_up * ant_w * rad_med
            # 3. Gently tuck overly low/protruding bottom-outer droop upward & inward
            if 1.135 <= zn <= 1.195 and w.y < -0.11:
                w_lo = smooth_cosine_bell(zn, 1.135, 1.162, 1.195)
                w.z += 0.0065 * w_lo * rad_x
                w.y += 0.0055 * w_lo * rad_x
            # 4. Subtle medial gather so cleavage sits closer and rounder
            if abs(w.x) > 0.022 and 1.15 <= zn <= 1.28:
                sign = 1.0 if w.x >= 0.0 else -1.0
                w.x -= sign * 0.0055 * w_lift * ant_w * rad_x

        # --- B. SMOOTH ELONGATED WAIST & RIBCAGE-TO-HIP S-CURVE (Z=0.90..1.21 m) ---
        if 0.90 <= zn <= 1.21:
            b = round(zn * 100)
            cur_hx = bin_max_x.get(b, 0.0)
            if cur_hx > 0.06:
                tgt_hx = smooth_lateral_envelope(zn)
                ratio = tgt_hx / cur_hx
                # Blend 75% toward the smooth real-human lateral envelope (only lateral/back torso, don't squash front bust)
                if not (zn > 1.14 and w.y < -0.10):
                    w_env = smooth_cosine_bell(zn, 0.90, 1.06, 1.21) ** 0.55
                    scale_x = 1.0 + (ratio - 1.0) * 0.78 * w_env
                    w.x *= scale_x

        # --- C. SOFTEN SUB-BUST / UPPER ABDOMEN HOLLOW IN SIDE PROFILE (Z=1.05..1.16 m) ---
        if 1.04 <= zn <= 1.165 and w.y < -0.05 and abs(w.x) < 0.125:
            w_sub = smooth_cosine_bell(zn, 1.04, 1.115, 1.165)
            wx_sub = math.cos(0.5 * math.pi * (abs(w.x) / 0.125)) ** 0.8
            # Gently fill the sharp indentation right below the breasts so ribcage -> stomach flows smoothly
            w.y -= 0.0085 * w_sub * wx_sub

        # --- D. ROUND WAIST BACK-TO-FRONT SLIGHTLY (LESS FLAT, MORE ORGANIC HUMAN TORSO) ---
        if 0.98 <= zn <= 1.13 and w.y > 0.0:
            w_bk = smooth_cosine_bell(zn, 0.98, 1.06, 1.13)
            w.y += 0.0035 * w_bk

        set_co(i, mw_inv @ w)

    body_obj.data.update()
    bpy.context.view_layer.update()


def relock_core_girths_v008(body_obj, torso_mask):
    """Re-lock Bust=92.0, Waist=58.0, Hip=94.0 within +/-0.12 cm while preserving smooth real-person W/D."""
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()

    def get_co(i):
        return basis.data[i].co if basis else body_obj.data.vertices[i].co

    def set_co(i, co):
        if basis:
            basis.data[i].co = co
        body_obj.data.vertices[i].co = co

    configs = (
        ("Bust", 92.00, 118.0, 128.0, "max", 1.14, 1.31, 0.65, 1.55),
        ("Waist", 58.00, 102.0, 112.0, "min", 0.97, 1.14, 0.90, 1.25),
        ("Hip", 94.00, 82.0, 95.0, "max", 0.76, 0.97, 0.55, 1.65),
    )
    for label, target, zlo, zhi, mode, rlo, rhi, kx, ky in configs:
        for _ in range(10):
            g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, zlo, zhi, mode)
            err = g - target
            if abs(err) <= 0.12:
                print(f"  [Re-lock {label}] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
                break
            sf = target / g
            zc = zc_cm / 100.0
            ys = [(mw @ get_co(i)).y for i in torso_mask if abs(((mw @ get_co(i)).z - zf) - zc) < 0.02]
            yc = sum(ys) / len(ys) if ys else 0.0
            for i in torso_mask:
                w = mw @ get_co(i)
                zn = w.z - zf
                if rlo <= zn <= rhi and zn < 1.356:
                    wz = smooth_cosine_bell(zn, rlo, zc, rhi)
                    sx = 1.0 + (sf - 1.0) * kx * wz
                    sy = 1.0 + (sf - 1.0) * ky * wz
                    w.x *= sx
                    w.y = yc + (w.y - yc) * sy
                    set_co(i, mw_inv @ w)
            body_obj.data.update()
            bpy.context.view_layer.update()


def rebuild_unitard_v008(arm, body_obj, z_floor):
    """Rebuild snug circular crewneck unitard with realistic 4-way stretch bust wrap (0 neutral BVH)."""
    old_mat = None
    for o in list(bpy.data.objects):
        if o.type == "MESH" and any(k in o.name.lower() for k in ("unitard", "bodysuit", "garment")):
            if o.data.materials:
                old_mat = o.data.materials[0]
            bpy.data.objects.remove(o, do_unlink=True)

    uni = body_obj.copy()
    uni.data = body_obj.data.copy()
    uni.name = "DMV_Gray_Unitard_Quad"
    uni.data.name = "DMV_Gray_Unitard_Quad_Mesh"
    if uni.data.shape_keys:
        uni.shape_key_clear()
    bpy.context.collection.objects.link(uni)

    mw_a = arm.matrix_world
    sh_l = mw_a @ arm.data.bones["upperarm_l"].head_local
    sh_r = mw_a @ arm.data.bones["upperarm_r"].head_local
    el_l = mw_a @ arm.data.bones["lowerarm_l"].head_local
    el_r = mw_a @ arm.data.bones["lowerarm_r"].head_local
    arm_dir_l = (el_l - sh_l).normalized()
    arm_dir_r = (el_r - sh_r).normalized()
    sleeve_max_along = (el_l - sh_l).length * 0.44

    vg_names = {vg.index: vg.name.lower() for vg in uni.vertex_groups}
    arm_vg_ids = {i for i, n in vg_names.items() if any(t in n for t in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))}

    mw = uni.matrix_world
    neck_pts = [mw @ v.co for v in uni.data.vertices if 1.365 <= ((mw @ v.co).z - z_floor) <= 1.385]
    neck_cy = sum(p.y for p in neck_pts) / len(neck_pts) if neck_pts else 0.005

    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    to_delete = []
    for f in bm.faces:
        fc = mw @ f.calc_center_median()
        zn = fc.z - z_floor
        if zn > 1.376:
            to_delete.append(f)
            continue
        collar_z = 1.358 + 0.014 * max(-1.0, min(1.0, (fc.y - neck_cy) / 0.055))
        in_neck_core = ((fc.x / 0.056) ** 2 + ((fc.y - neck_cy) / 0.062) ** 2) < 1.0
        if zn > collar_z and in_neck_core:
            to_delete.append(f)
            continue
        if zn < 0.098:
            to_delete.append(f)
            continue
        is_arm_face = False
        for v in f.verts:
            ov = uni.data.vertices[v.index]
            if ov.groups:
                dom = max(ov.groups, key=lambda g: g.weight)
                if dom.group in arm_vg_ids:
                    is_arm_face = True
                    break
        if is_arm_face:
            proj = (fc - sh_l).dot(arm_dir_l) if fc.x >= 0.0 else (fc - sh_r).dot(arm_dir_r)
            if proj > sleeve_max_along:
                to_delete.append(f)
                continue

    bmesh.ops.delete(bm, geom=to_delete, context="FACES")
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")

    # Tangential-only hem smoothing
    bm.normal_update()
    for _ in range(6):
        b_verts = [v for v in bm.verts if v.is_boundary]
        upd = {}
        for v in b_verts:
            nbrs = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nbrs) == 2:
                mid = (nbrs[0].co + nbrs[1].co) * 0.5
                delta = (mid - v.co) * 0.45
                nc = delta.dot(v.normal)
                if nc < 0.0:
                    delta -= v.normal * nc
                upd[v] = v.co + delta
        for v, co in upd.items():
            v.co = co

    # Uniform thin outward offset
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        zn = w.z - z_floor
        offset = 0.0020
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.27 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0010
        v.co += v.normal * offset

    # Smooth stretch-fabric dome over bust apex + unified jersey tension bridge across sternum & underbust
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.032 and 1.18 <= ((mw @ v.co).z - z_floor) <= 1.28]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.032 and 1.18 <= ((mw @ v.co).z - z_floor) <= 1.28]
    apex_l = min(ant_l, key=lambda v: (mw @ v.co).y) if ant_l else None
    apex_r = min(ant_r, key=lambda v: (mw @ v.co).y) if ant_r else None
    for apex in (apex_l, apex_r):
        if apex is None:
            continue
        ap_w = mw @ apex.co
        for v in bm.verts:
            wv = mw @ v.co
            d = (wv - ap_w).length
            if 0.004 < d < 0.050:
                ring_w = math.sin(math.pi * (d - 0.004) / 0.046)
                v.co += Vector((0.0, -0.0045 * ring_w, 0.0))

    if apex_l and apex_r:
        y_apex = min((mw @ apex_l.co).y, (mw @ apex_r.co).y)
        for v in bm.verts:
            wv = mw @ v.co
            zn = wv.z - z_floor
            # Realistic 4-way stretch sternum bridge (smooth unified bust contour like v005)
            if wv.y < -0.05 and abs(wv.x) < 0.085 and 1.145 <= zn <= 1.29:
                wx = math.cos(0.5 * math.pi * (abs(wv.x) / 0.085)) ** 1.1
                wz = smooth_cosine_bell(zn, 1.145, 1.22, 1.29)
                target_y = y_apex + 0.016
                if wv.y > target_y:
                    pull = (wv.y - target_y) * 0.78 * wx * wz
                    v.co += Vector((0.0, -pull, 0.0))
            # Soft underbust tenting so fabric drapes naturally instead of vacuum-sucking into IMF
            if wv.y < -0.075 and abs(wv.x) < 0.145 and 1.105 <= zn <= 1.19:
                wz_u = smooth_cosine_bell(zn, 1.105, 1.152, 1.19)
                wx_u = math.cos(0.5 * math.pi * (abs(wv.x) / 0.145)) ** 0.8
                v.co += Vector((0.0, -0.0175 * wz_u * wx_u, 0.0))

        # Strictly outward-or-tangential smoothing on front bust shell (NEVER pull inward along normal -> 0 BVH!)
        bm.normal_update()
        front_bust = [v for v in bm.verts if (mw @ v.co).y < -0.07 and abs((mw @ v.co).x) < 0.145 and 1.11 <= ((mw @ v.co).z - z_floor) <= 1.295]
        for _ in range(4):
            upd = {}
            for v in front_bust:
                nbrs = [e.other_vert(v).co for e in v.link_edges]
                if nbrs:
                    avg = sum(nbrs, Vector((0, 0, 0))) / len(nbrs)
                    delta = (avg - v.co) * 0.40
                    # Strip any inward normal component so unitard NEVER shrinks into body
                    nc = delta.dot(v.normal)
                    if nc < 0.0:
                        delta -= v.normal * nc
                    upd[v] = v.co + delta
            for v, co in upd.items():
                v.co = co

    # Safety clearance pass against base Body mesh (guarantees 0 BVH overlaps everywhere)
    dg_pre = bpy.context.evaluated_depsgraph_get()
    ev_bp = body_obj.evaluated_get(dg_pre); me_bp = ev_bp.to_mesh()
    bmbp = bmesh.new(); bmbp.from_mesh(me_bp); bmesh.ops.transform(bmbp, matrix=ev_bp.matrix_world, verts=bmbp.verts); bmesh.ops.triangulate(bmbp, faces=bmbp.faces[:])
    bvh_body_pre = BVHTree.FromBMesh(bmbp); bmbp.free(); ev_bp.to_mesh_clear()
    mw_inv = mw.inverted()
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        loc, nrm, _, dist = bvh_body_pre.find_nearest(w)
        if loc is not None:
            to_v = w - loc
            signed_d = to_v.dot(nrm)
            min_clear = 0.0020
            if signed_d < min_clear:
                w_new = loc + nrm * min_clear
                v.co = mw_inv @ w_new

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    uni.modifiers.clear()
    m_arm = uni.modifiers.new("Armature", "ARMATURE")
    m_arm.object = arm
    m_arm.use_deform_preserve_volume = True

    m_cs = uni.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    m_cs.smooth_type = "LENGTH_WEIGHTED"
    m_cs.factor = 0.50
    m_cs.iterations = 4
    m_cs.rest_source = "ORCO"

    m_sol = uni.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.0004
    m_sol.offset = 1.0

    m_sub = uni.modifiers.new("Subdivision", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1

    if old_mat:
        uni.data.materials.clear()
        uni.data.materials.append(old_mat)
    for p in uni.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.update()

    # Check neutral BVH overlaps
    dg = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(dg); me_b = ev_b.to_mesh()
    bmb = bmesh.new(); bmb.from_mesh(me_b); bmesh.ops.transform(bmb, matrix=ev_b.matrix_world, verts=bmb.verts); bmesh.ops.triangulate(bmb, faces=bmb.faces[:])
    bvh_b = BVHTree.FromBMesh(bmb); bmb.free(); ev_b.to_mesh_clear()

    ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
    bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts); bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu); bmu.free(); ev_u.to_mesh_clear()
    print(f"  [Unitard v008] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
    return uni


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    torso_mask = get_torso_mask(body)

    pre_coords, _ = eval_coords_edges(body, bypass_subsurf=True)
    z_floor = min(c.z for c in pre_coords)
    neck_snapshot = {
        v.index: (body.data.shape_keys.key_blocks["Basis"].data[v.index].co.copy() if body.data.shape_keys else v.co.copy())
        for v in body.data.vertices
        if ((body.matrix_world @ v.co).z - z_floor) >= 1.358
    }

    print("[Step 1] Resculpting Bust (rounded lifted dome) & Waist (smooth elongated S-curve)...")
    resculpt_bust_and_waist(body, torso_mask, z_floor)

    print("[Step 2] Organic Laplacian softening across bust upper/lower slope & waist-hip flank...")
    smooth_region_in_bmesh(
        body,
        lambda w: (1.13 <= (w.z - z_floor) <= 1.315 and w.y < -0.04 and abs(w.x) < 0.145)
        or (0.92 <= (w.z - z_floor) <= 1.19 and abs(w.x) > 0.04 and abs(w.x) < 0.185),
        iterations=4, factor=0.35,
    )

    print("[Step 3] Re-locking core girths (92.0 - 58.0 - 94.0 cm)...")
    relock_core_girths_v008(body, torso_mask)

    for label, zc in (("Bust", 122.0), ("Underbust", 114.0), ("Waist", 106.5), ("HighHip", 96.0), ("Hip", 87.5)):
        w, d, wd = measure_slice_wd(body, torso_mask, zc, z_floor)
        print(f"  [Slice {label:9s} Z={zc:5.1f}] W={w:5.2f} cm | D={d:5.2f} cm | W/D={wd:.2f}")

    basis = body.data.shape_keys.key_blocks["Basis"] if body.data.shape_keys else None
    max_neck_delta = max(((basis.data[i].co if basis else body.data.vertices[i].co) - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 4] Rebuilding stretch-fabric Unitard (v008)...")
    uni = rebuild_unitard_v008(arm, body, z_floor)

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v008.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v008.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v008.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v008] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
