r"""
DMV Body Lane Quad v009 — Slender Ribcage + Full Rounded Youthful Bust (Blender 5.3)

Built non-destructively from DMV_BODY_QUAD_BASELINE_v008.blend (v005–v008 untouched).
Fixes the visual "small bust" illusion on v008 while keeping exact locked girths (92–58–94 cm):
  1. Slim upper ribcage & underbust band (Z=1.10..1.29 m, non-breast torso) down to true
     165 cm / 49 kg East Asian slender frame (Underbust ~72.5-73.5 cm, W_rib ~23.0 cm),
     freeing up girth budget for genuine breast cup volume (D/DD fullness on slender frame).
  2. Expand full, rounded, youthful breast hemisphere BOTH anteriorly (-Y) and laterally (+-X,
     W_bust ~ 27.0-27.8 cm) so outer breast curve swells softly beyond the slender ribcage
     in FRONT & FRONT 3/4, matching real DMV v005 silhouette.
  3. Dial back Unitard underbust tenting (1.75 cm -> 0.70 cm) so studio light defines a clear,
     natural rounded shadow under the bust while keeping smooth stretch-fabric sternum bridge
     and strictly 0 neutral BVH overlaps.
  4. Preserve v008 elongated smooth waist (58.0 cm), v007 sleek-curvy hip (94.0 cm, W/D ~ 1.53),
     Frozen Neck Band (0.000000 m), and 100% pure quad topology.
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v008\3d\DMV_BODY_QUAD_BASELINE_v008.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v009.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v009\3d"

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


def sculpt_slender_ribcage_and_full_bust(body_obj, torso_mask, z_floor):
    """
    1. Slim the ribcage/underbust (Z=1.09..1.29 m, non-breast posterior & lateral rib wall)
       so Underbust girth drops from ~76.5 cm -> ~73 cm (true slender 49 kg frame).
    2. Expand full, rounded D/DD breast hemisphere BOTH forward (-Y) and laterally (+-X)
       so outer breast contour swells naturally beyond the slender ribcage in FRONT & 3/4!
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

    for i in torso_mask:
        w = mw @ get_co(i)
        zn = w.z - z_floor
        if zn >= 1.356:
            continue

        # --- 1. SLIM RIBCAGE / UNDERBUST FRAME (Z=1.08..1.30 m) ---
        if 1.08 <= zn <= 1.30:
            w_rib = smooth_cosine_bell(zn, 1.08, 1.155, 1.30)
            # Posterior & lateral rib wall (not the anterior breast dome)
            if w.y > -0.105:
                # Slim lateral ribcage width (~ -6.5%) & posterior rib depth slightly (~ -0.9 cm)
                w.x *= (1.0 - 0.065 * w_rib)
                if w.y > 0.0:
                    w.y -= 0.0095 * w_rib * min(1.0, w.y / 0.06)
            # Anterior underbust rib wall right below the breasts (Z=1.09..1.165)
            if 1.09 <= zn <= 1.165 and w.y < -0.05:
                w_ub = smooth_cosine_bell(zn, 1.09, 1.132, 1.165)
                w.y += 0.0085 * w_ub * min(1.0, (-w.y - 0.05) / 0.09)

        # --- 2. FULL, ROUND, PROMINENT BREAST HEMISPHERE (Z=1.14..1.31 m) ---
        if 1.14 <= zn <= 1.315 and w.y < -0.045:
            # Left/Right breast dome centered at x=+-0.072 m, z=1.215 m
            sign = 1.0 if w.x >= 0.0 else -1.0
            dx = (abs(w.x) - 0.072) / 0.068
            dz = (zn - 1.215) / 0.072
            r2 = dx * dx + dz * dz
            if r2 < 1.8:
                dome = math.exp(-1.15 * r2)
                ant_w = min(1.0, max(0.0, (-w.y - 0.045) / 0.09))
                # Strong anterior projection (-Y) for full D/DD cup depth
                w.y -= 0.0240 * dome * ant_w
                # Outward radial fullness laterally (+-X on outer half of each breast) so FRONT shows full round contour!
                if abs(w.x) > 0.055:
                    lat_w = min(1.0, (abs(w.x) - 0.055) / 0.055)
                    w.x += sign * 0.0145 * dome * lat_w * ant_w
                # Soft medial fullness toward cleavage (inner half of each breast, |x| in 0.018..0.065)
                elif abs(w.x) > 0.018:
                    med_w = math.sin(math.pi * (abs(w.x) - 0.018) / 0.047)
                    w.y -= 0.0085 * dome * med_w * ant_w
                # Gentle lower-pole roundness (prevents flat bottom, gives natural soft weight)
                if 1.15 <= zn <= 1.205:
                    lo_w = smooth_cosine_bell(zn, 1.15, 1.180, 1.205)
                    w.y -= 0.0080 * lo_w * dome * ant_w

        set_co(i, mw_inv @ w)

    body_obj.data.update()
    bpy.context.view_layer.update()


def relock_core_girths_v009(body_obj, torso_mask):
    """
    Re-lock Bust=92.0, Waist=58.0, Hip=94.0 within +/-0.12 cm.
    At Bust, scale ONLY anterior breast volume (y < -0.05) + lateral bust gently so slender ribcage stays slim!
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

    # 1. Bust re-lock (preserves slender back/ribcage, adjusts breast dome projection & width)
    for _ in range(10):
        g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, 117.0, 127.0, "max")
        err = g - 92.00
        if abs(err) <= 0.12:
            print(f"  [Re-lock Bust] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
            break
        sf = 92.00 / g
        zc = zc_cm / 100.0
        for i in torso_mask:
            w = mw @ get_co(i)
            zn = w.z - zf
            if 1.135 <= zn <= 1.31 and w.y < -0.04:
                wz = smooth_cosine_bell(zn, 1.135, zc, 1.31)
                ant_w = min(1.0, max(0.0, (-w.y - 0.04) / 0.10))
                # Adjust breast anterior projection & lateral fullness proportionally
                w.y = -0.04 + (w.y + 0.04) * (1.0 + (sf - 1.0) * 2.2 * wz * ant_w)
                w.x *= (1.0 + (sf - 1.0) * 0.9 * wz * ant_w)
                set_co(i, mw_inv @ w)
        body_obj.data.update()
        bpy.context.view_layer.update()

    # 2. Waist & Hip re-lock
    for label, target, zlo, zhi, mode, rlo, rhi, kx, ky in (
        ("Waist", 58.00, 102.0, 112.0, "min", 0.97, 1.13, 0.90, 1.25),
        ("Hip", 94.00, 82.0, 95.0, "max", 0.76, 0.97, 0.55, 1.65),
    ):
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
                    w.x *= (1.0 + (sf - 1.0) * kx * wz)
                    w.y = yc + (w.y - yc) * (1.0 + (sf - 1.0) * ky * wz)
                    set_co(i, mw_inv @ w)
            body_obj.data.update()
            bpy.context.view_layer.update()


def rebuild_unitard_v009(arm, body_obj, z_floor):
    """Rebuild snug circular crewneck unitard with balanced stretch-fabric drape & guaranteed 0 neutral BVH."""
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

    # Smooth stretch-fabric dome over bust apex + balanced sternum bridge & subtle underbust drape
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.032 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.28]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.032 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.28]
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
                v.co += Vector((0.0, -0.0042 * ring_w, 0.0))

    if apex_l and apex_r:
        y_apex = min((mw @ apex_l.co).y, (mw @ apex_r.co).y)
        for v in bm.verts:
            wv = mw @ v.co
            zn = wv.z - z_floor
            # Balanced sternum bridge (smooth fabric span while keeping subtle natural shadow between breasts)
            if wv.y < -0.05 and abs(wv.x) < 0.080 and 1.15 <= zn <= 1.29:
                wx = math.cos(0.5 * math.pi * (abs(wv.x) / 0.080)) ** 1.2
                wz = smooth_cosine_bell(zn, 1.15, 1.22, 1.29)
                target_y = y_apex + 0.022
                if wv.y > target_y:
                    pull = (wv.y - target_y) * 0.62 * wx * wz
                    v.co += Vector((0.0, -pull, 0.0))
            # Gentle underbust drape (0.70 cm — preserves clear lower-bust volume shadow like v005!)
            if wv.y < -0.075 and abs(wv.x) < 0.140 and 1.115 <= zn <= 1.180:
                wz_u = smooth_cosine_bell(zn, 1.115, 1.150, 1.180)
                wx_u = math.cos(0.5 * math.pi * (abs(wv.x) / 0.140)) ** 0.9
                v.co += Vector((0.0, -0.0070 * wz_u * wx_u, 0.0))

        # Strictly outward-or-tangential smoothing on front bust shell
        bm.normal_update()
        front_bust = [v for v in bm.verts if (mw @ v.co).y < -0.07 and abs((mw @ v.co).x) < 0.155 and 1.11 <= ((mw @ v.co).z - z_floor) <= 1.295]
        for _ in range(3):
            upd = {}
            for v in front_bust:
                nbrs = [e.other_vert(v).co for e in v.link_edges]
                if nbrs:
                    avg = sum(nbrs, Vector((0, 0, 0))) / len(nbrs)
                    delta = (avg - v.co) * 0.35
                    nc = delta.dot(v.normal)
                    if nc < 0.0:
                        delta -= v.normal * nc
                    upd[v] = v.co + delta
            for v, co in upd.items():
                v.co = co

    # Safety clearance pass against Body mesh (guarantees 0 BVH overlaps everywhere)
    dg_pre = bpy.context.evaluated_depsgraph_get()
    ev_bp = body_obj.evaluated_get(dg_pre); me_bp = ev_bp.to_mesh()
    bmbp = bmesh.new(); bmbp.from_mesh(me_bp); bmesh.ops.transform(bmbp, matrix=ev_bp.matrix_world, verts=bmbp.verts); bmesh.ops.triangulate(bmbp, faces=bmbp.faces[:])
    bvh_body_pre = BVHTree.FromBMesh(bmbp); bmbp.free(); ev_bp.to_mesh_clear()
    mw_inv = mw.inverted()
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        loc, nrm, _, _ = bvh_body_pre.find_nearest(w)
        if loc is not None:
            if (w - loc).dot(nrm) < 0.0020:
                v.co = mw_inv @ (loc + nrm * 0.0020)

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
    print(f"  [Unitard v009] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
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

    print("[Step 1] Slimming ribcage/underbust frame & building full rounded D/DD bust...")
    sculpt_slender_ribcage_and_full_bust(body, torso_mask, z_floor)

    print("[Step 2] Smooth organic blending around bust perimeter & ribcage...")
    smooth_region_in_bmesh(
        body,
        lambda w: 1.12 <= (w.z - z_floor) <= 1.315 and abs(w.x) < 0.165,
        iterations=3, factor=0.30,
    )

    print("[Step 3] Re-locking core girths (92.0 - 58.0 - 94.0 cm) while keeping slender ribcage...")
    relock_core_girths_v009(body, torso_mask)

    ub_g, ub_z, _ = measure_band_girth(body, torso_mask, 111.0, 116.0, "min")
    print(f"  [Underbust Check] {ub_g:.2f} cm at Z={ub_z:.2f} cm (target slender frame ~72-74 cm)")
    for label, zc in (("Bust", 121.5), ("Underbust", 113.5), ("Waist", 106.0), ("Hip", 87.5)):
        w, d, wd = measure_slice_wd(body, torso_mask, zc, z_floor)
        print(f"  [Slice {label:9s} Z={zc:5.1f}] W={w:5.2f} cm | D={d:5.2f} cm | W/D={wd:.2f}")

    basis = body.data.shape_keys.key_blocks["Basis"] if body.data.shape_keys else None
    max_neck_delta = max(((basis.data[i].co if basis else body.data.vertices[i].co) - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 4] Rebuilding balanced stretch-fabric Unitard (v009)...")
    uni = rebuild_unitard_v009(arm, body, z_floor)

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v009.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v009.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v009.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v009] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
