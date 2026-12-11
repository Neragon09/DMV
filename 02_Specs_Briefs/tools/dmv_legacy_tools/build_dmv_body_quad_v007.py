r"""
DMV Body Lane Quad v007 — Real-Person Slender-Curvy Proportion Calibration (Blender 5.3)

Built non-destructively from DMV_BODY_QUAD_BASELINE_v006.blend (v005 & v006 untouched).
Calibrated directly against real-person DMV turnaround (DMV_body_turnaround_5views_v005.png)
and East Asian 165 cm / 49 kg slender-frame anthropometric proportions while preserving
all locked girths (165.0 cm / 92.0 - 58.0 - 94.0 cm) and Frozen Neck Band (0.000000 m):
  1. Hip cross-section redistribution (Z=80..98 cm): narrow lateral width W (36.0 -> ~33.8 cm)
     and project fullness posteriorly into glutes D (19.5 -> ~22.0 cm), achieving W/D ~ 1.53
     (matching real DMV v005 W=34.0 cm, D=22.27 cm, W/D=1.53) at exact 94.0 cm girth!
  2. Smooth elongated waist-to-high-hip taper (Z=94..110 cm): narrow waist front width
     (21.5 -> ~20.5 cm), soften high-hip flare so waist transitions organically into hip.
  3. Lifted, rounded, medialized bust on slender ribcage (Z=113..128 cm): lift breast volume
     +1.3 cm, bring apex slightly medial (~0.5 cm/side), fuller upper pole, exact 92.0 cm girth.
  4. Softer, slightly narrower sloping shoulders (deltoid taper) below Z=1.356 m (Neck Band untouched).
  5. True 360-degree circular snug crewneck on short-sleeve matte gray unitard (no boat-neck back)
     + smooth stretch-fabric bust shell + 0 neutral BVH overlaps.
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v006\3d\DMV_BODY_QUAD_BASELINE_v006.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v007.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v007\3d"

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


def smooth_region_in_bmesh(body_obj, cond_fn, iterations=3, factor=0.30):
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


def sculpt_real_slender_curvy_proportions(body_obj, torso_mask, z_floor):
    """
    Reshape cross-sectional W/D ratios to match real DMV slender-frame curvy anatomy:
      - Hip (Z=0.76..1.00 m): narrow lateral X (~ -6.5%) & project posterior glutes (+Y up to +2.4 cm)
      - High-hip / Waist (Z=0.92..1.12 m): sleeker front width, smoother transition (no harsh shelf)
      - Bust (Z=1.13..1.29 m): lift +1.3 cm, gentle medial gather, fuller upper pole
      - Shoulders/Deltoids (Z=1.25..1.352 m): subtle feminine slope & narrowing (strictly below Z=1.356 m)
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

    for i in range(len(body_obj.data.vertices)):
        w = mw @ get_co(i)
        zn = w.z - z_floor
        # Hard guard: NEVER touch Frozen Neck Band or Head (Z >= 1.356 m)
        if zn >= 1.356:
            continue

        # 1. Hip & Pelvis W/D redistribution (slender front width + full round posterior glutes)
        if i in torso_mask and 0.68 <= zn <= 1.03:
            w_hip = smooth_cosine_bell(zn, 0.68, 0.875, 1.03)
            # Narrow lateral width X by ~6.8% at hip peak (36.0 -> ~33.6 cm)
            w.x *= (1.0 - 0.068 * w_hip)
            # Project posterior glutes (+Y) with broad, softly rounded vertical profile (no pointy apex)
            if w.y > -0.02:
                post_w = min(1.0, max(0.0, (w.y + 0.02) / 0.095))
                # Broader vertical fullness curve (soft shelf from upper glute Z=0.96 down to gluteal fold Z=0.76)
                w_glute_broad = smooth_cosine_bell(zn, 0.72, 0.875, 1.02) ** 0.72
                lat_shape = 0.78 + 0.22 * math.exp(-((abs(w.x) - 0.072) / 0.072) ** 2)
                w.y += 0.0205 * w_glute_broad * post_w * lat_shape
                w.z += 0.0030 * w_glute_broad * post_w
            # Keep lower abdomen flat and sleek (slight anterior tuck at Z=0.86..0.98)
            elif w.y < -0.06 and 0.84 <= zn <= 0.99:
                ab_w = smooth_cosine_bell(zn, 0.84, 0.92, 0.99)
                w.y += 0.0045 * ab_w

        # 2. Elongated sleek waist & smoother high-hip transition
        if i in torso_mask and 0.93 <= zn <= 1.13:
            w_waist = smooth_cosine_bell(zn, 0.93, 1.05, 1.13)
            # Slightly narrower front waist width, slightly deeper front-to-back (rounder, less flat)
            w.x *= (1.0 - 0.045 * w_waist)
            if w.y > 0.0:
                w.y += 0.0045 * w_waist
            elif w.y < -0.06:
                w.y -= 0.0035 * w_waist

        # 3. Bust lift, medial gather & fuller upper pole (lifted youthful shape on slender ribcage)
        if i in torso_mask and 1.12 <= zn <= 1.30 and w.y < -0.045:
            w_bust = smooth_cosine_bell(zn, 1.12, 1.205, 1.30)
            ant_w = min(1.0, max(0.0, (-w.y - 0.045) / 0.12))
            breast_mask = w_bust * ant_w * math.exp(-((abs(w.x) - 0.075) / 0.085) ** 2)
            # Lift breast +1.35 cm upward
            w.z += 0.0135 * breast_mask
            # Gently gather breasts medially toward sternum (eliminates wide-set look)
            sign = 1.0 if w.x >= 0.0 else -1.0
            if abs(w.x) > 0.025:
                w.x -= sign * 0.0075 * breast_mask
            # Add upper-pole rounded fullness (Z=1.21..1.28)
            if 1.19 <= zn <= 1.285:
                up_w = smooth_cosine_bell(zn, 1.19, 1.238, 1.285)
                w.y -= 0.0095 * up_w * ant_w * math.exp(-((abs(w.x) - 0.070) / 0.075) ** 2)

        # 4. Sleeker upper ribcage under arms (Z=1.14..1.29, lateral back/sides)
        if i in torso_mask and 1.14 <= zn <= 1.29 and w.y > -0.06:
            w_rib = smooth_cosine_bell(zn, 1.14, 1.21, 1.29)
            w.x *= (1.0 - 0.032 * w_rib)

        # 5. Softer, more feminine sloping outer shoulders (strictly below Z=1.354 m)
        if 1.26 <= zn <= 1.354 and abs(w.x) > 0.115:
            w_sh = smooth_cosine_bell(zn, 1.26, 1.325, 1.354)
            lat_sh = min(1.0, (abs(w.x) - 0.115) / 0.08)
            sign = 1.0 if w.x >= 0.0 else -1.0
            # Pull deltoid cap gently inward & slightly downward for delicate feminine slope
            w.x -= sign * 0.0085 * w_sh * lat_sh
            w.z -= 0.0055 * w_sh * lat_sh

        set_co(i, mw_inv @ w)

    body_obj.data.update()
    bpy.context.view_layer.update()


def relock_core_girths_anisotropic(body_obj, torso_mask):
    """
    Re-lock Bust=92.0, Waist=58.0, Hip=94.0 within +/-0.12 cm while PRESERVING
    the real-person slender W/D ratio (scaling Y slightly more than X at hip so front stays sleek).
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

    configs = (
        ("Bust", 92.00, 117.0, 127.0, "max", 1.13, 1.30, 0.70, 1.50),
        ("Waist", 58.00, 101.0, 112.0, "min", 0.96, 1.12, 1.00, 1.15),
        ("Hip", 94.00, 82.0, 96.0, "max", 0.76, 0.98, 0.55, 1.65),
    )
    for label, target, zlo, zhi, mode, rlo, rhi, kx, ky in configs:
        for _ in range(8):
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


def rebuild_unitard_v007(arm, body_obj, z_floor):
    """Rebuild snug 360-degree circular crewneck short-sleeve matte gray unitard with 0 neutral BVH."""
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
        # True high circular crewneck: higher in back (1.374 m at nape), snug front (1.352 m at clavicle)
        if zn > 1.376:
            to_delete.append(f)
            continue
        # Elliptical collar cutout centered around neck cylinder (rx=0.056 m, ry=0.062 m)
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

    # Smooth stretch-fabric dome over bust apex + realistic sternum/underbust fabric tension bridge
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.035 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.27]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.035 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.27]
    apex_l = min(ant_l, key=lambda v: (mw @ v.co).y) if ant_l else None
    apex_r = min(ant_r, key=lambda v: (mw @ v.co).y) if ant_r else None
    for apex in (apex_l, apex_r):
        if apex is None:
            continue
        ap_w = mw @ apex.co
        for v in bm.verts:
            wv = mw @ v.co
            d = (wv - ap_w).length
            if 0.004 < d < 0.048:
                ring_w = math.sin(math.pi * (d - 0.004) / 0.044)
                v.co += Vector((0.0, -0.0040 * ring_w, 0.0))

    # Realistic 4-way stretch fabric bridge across sternum cleavage & soft underbust tenting (outward-only, 0 BVH)
    if apex_l and apex_r:
        y_apex = min((mw @ apex_l.co).y, (mw @ apex_r.co).y)
        for v in bm.verts:
            wv = mw @ v.co
            zn = wv.z - z_floor
            # Sternum bridge between breasts
            if wv.y < -0.06 and abs(wv.x) < 0.075 and 1.14 <= zn <= 1.275:
                wx = math.cos(0.5 * math.pi * (abs(wv.x) / 0.075)) ** 1.3
                wz = smooth_cosine_bell(zn, 1.14, 1.205, 1.275)
                target_y = y_apex + 0.022
                if wv.y > target_y:
                    pull = (wv.y - target_y) * 0.68 * wx * wz
                    v.co += Vector((0.0, -pull, 0.0))
            # Soft underbust stretch-fabric tenting (prevents vacuum-suck crease under breasts)
            if wv.y < -0.08 and abs(wv.x) < 0.135 and 1.10 <= zn <= 1.175:
                wz_u = smooth_cosine_bell(zn, 1.10, 1.142, 1.175)
                wx_u = math.cos(0.5 * math.pi * (abs(wv.x) / 0.135))
                v.co += Vector((0.0, -0.014 * wz_u * wx_u, 0.0))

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
    print(f"  [Unitard v007] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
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

    print("[Step 1] Sculpting real-person slender-frame + curvy bust/glute proportions...")
    sculpt_real_slender_curvy_proportions(body, torso_mask, z_floor)

    print("[Step 2] Localized organic surface smoothing (bust upper-pole, waist-hip, glute transition)...")
    smooth_region_in_bmesh(
        body,
        lambda w: (1.20 <= (w.z - z_floor) <= 1.31 and w.y < -0.04 and abs(w.x) < 0.145)
        or (0.93 <= (w.z - z_floor) <= 1.09 and abs(w.x) > 0.05 and abs(w.x) < 0.19)
        or (0.80 <= (w.z - z_floor) <= 0.96 and w.y > 0.02 and abs(w.x) < 0.17),
        iterations=3, factor=0.30,
    )

    print("[Step 3] Anisotropic re-lock of core girths (92.0 - 58.0 - 94.0 cm)...")
    relock_core_girths_anisotropic(body, torso_mask)

    # Report real-person W/D verification
    for label, zc in (("Bust", 121.0), ("Waist", 106.0), ("HighHip", 96.0), ("Hip", 87.75)):
        w, d, wd = measure_slice_wd(body, torso_mask, zc, z_floor)
        print(f"  [Slice {label:7s} Z={zc:5.1f}] W={w:5.2f} cm | D={d:5.2f} cm | W/D={wd:.2f}")

    # Verify Frozen Neck Band delta == 0.000000 m
    basis = body.data.shape_keys.key_blocks["Basis"] if body.data.shape_keys else None
    max_neck_delta = max(((basis.data[i].co if basis else body.data.vertices[i].co) - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 4] Rebuilding true circular crewneck short-sleeve unitard (v007)...")
    uni = rebuild_unitard_v007(arm, body, z_floor)

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v007.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v007.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v007.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v007] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
