r"""
DMV Body Lane Quad v010 — Blender Studio Realistic Female Anatomical Base (Blender 5.3)

Uses official Blender Studio Human Base Meshes v1.4.1 (CC0): `GEO-body_female_realistic`
baked at Multires Level 1 -> 42,340 faces, 100.00% PURE QUAD, using its exact built-in
`.sculpt_face_set` anatomical region IDs for surgical separation of:
  - Torso & Thighs (FS 1=Chest, 19=Waist, 18=Pelvis, 23/24=Thighs)
  - Arms & Hands   (FS 20/21=UpperArms, 11/12=Forearms, 9/10 & 64..103=Hands/Fingers)
  - Calves & Feet  (FS 15/16=Calves, 13/14 & 25..63=Feet/Toes)
  - Head & Neck    (FS 17, 22, 2..8)

Targets (matching real DMV v005 turnaround + locked DNA profile):
  - Height:    165.00 cm
  - Bust:       92.00 +/- 0.12 cm (full, rounded D/DD dome on slender ~72-73 cm ribcage)
  - Waist:      58.00 +/- 0.12 cm (long smooth S-curve, W ~ 20.5 cm, zero pinch)
  - Hip:        94.00 +/- 0.12 cm (slender front W ~ 34.0 cm, full round glutes D ~ 22.0 cm, W/D ~ 1.54)
  - Topology:  100.00% pure quad (Body & Unitard)
  - Unitard:   Short-sleeve circular crewneck matte gray, 0 neutral BVH overlaps
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

BUNDLE_BLEND = r"d:\Gitlab\po-doc\trjumph_project\.runtime\reference_assets\human_base_meshes_v1.4.1\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend"
REF_V009_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v009\3d\DMV_BODY_QUAD_BASELINE_v009.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v010.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v010\3d"

# Exact anatomical Face Set IDs from GEO-body_female_realistic
FS_TORSO = {1, 19, 18}
FS_THIGHS = {23, 24}
FS_CALVES = {15, 16}
FS_UPPER_ARMS = {20, 21}
FS_FOREARMS = {11, 12}
FS_HANDS = {9, 10} | set(range(64, 104))
FS_ALL_ARMS = FS_UPPER_ARMS | FS_FOREARMS | FS_HANDS
FS_HEAD_NECK = {17, 22, 2, 3, 4, 5, 7, 8}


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


def extract_vert_sets_from_facesets(mesh):
    """Map each vertex to the set of anatomical Face Set IDs touching it."""
    fs = mesh.attributes.get(".sculpt_face_set")
    if fs is None:
        raise RuntimeError("Missing .sculpt_face_set attribute on GEO-body_female_realistic")
    arm_verts = set()
    upper_arm_verts = set()
    torso_verts = set()
    thigh_verts = set()
    head_verts = set()
    for i, p in enumerate(mesh.polygons):
        fid = fs.data[i].value
        if fid in FS_ALL_ARMS:
            arm_verts.update(p.vertices)
            if fid in FS_UPPER_ARMS:
                upper_arm_verts.update(p.vertices)
        elif fid in FS_TORSO:
            torso_verts.update(p.vertices)
        elif fid in FS_THIGHS:
            thigh_verts.update(p.vertices)
        elif fid in FS_HEAD_NECK:
            head_verts.update(p.vertices)
    # Torso measurement & sculpt mask = strictly Torso + Thighs MINUS any arm/head vertices
    strict_torso = (torso_verts | thigh_verts) - arm_verts - head_verts
    # Arm relaxation mask = strictly Arm vertices (with seam verts blended smoothly)
    seam_arm_verts = arm_verts & torso_verts
    return strict_torso, arm_verts, upper_arm_verts, seam_arm_verts


def measure_band_girth(body_obj, torso_mask, z_lo, z_hi, mode):
    mw = body_obj.matrix_world
    coords = [mw @ v.co for v in body_obj.data.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in body_obj.data.edges]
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


def measure_slice_wd(body_obj, torso_mask, z_cm):
    mw = body_obj.matrix_world
    coords = [mw @ v.co for v in body_obj.data.vertices]
    zf = min(c.z for c in coords)
    zw = zf + z_cm / 100.0
    pts = [coords[i] for i in torso_mask if abs(coords[i].z - zw) < 0.012]
    if not pts:
        return 0.0, 0.0, 0.0
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    w = (max(xs) - min(xs)) * 100.0
    d = (max(ys) - min(ys)) * 100.0
    return w, d, (w / d if d > 1e-6 else 0.0)


def relax_arms_by_faceset(body_obj, arm_verts, angle_deg=11.0):
    """Rotate ONLY anatomical arm vertices downward around shoulder pivots (0 bleed into torso!)."""
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()
    coords = [mw @ v.co for v in body_obj.data.vertices]
    sh_pts = [coords[i] for i in arm_verts if 1.28 <= coords[i].z <= 1.36 and abs(coords[i].x) < 0.18]
    y_sh = sum(c.y for c in sh_pts) / len(sh_pts) if sh_pts else 0.0

    for side in (1.0, -1.0):
        pivot = Vector((side * 0.145, y_sh, 1.325))
        rot = Matrix.Rotation(math.radians(angle_deg) * side, 3, "Y")
        for i in arm_verts:
            w = mw @ body_obj.data.vertices[i].co
            if w.x * side <= 0.0:
                continue
            # Smooth transition across deltoid cap (|x| from 0.11 to 0.20, Z > 1.20)
            if w.z > 1.20:
                t = min(1.0, max(0.0, (abs(w.x) - 0.115) / 0.085))
                wt = t * t * (3.0 - 2.0 * t)
            else:
                wt = 1.0
            if wt > 1e-4:
                w_rot = pivot + (rot @ (w - pivot))
                body_obj.data.vertices[i].co = mw_inv @ w.lerp(w_rot, wt)

    body_obj.data.update()
    bpy.context.view_layer.update()


def sculpt_dmv_proportions_v010(body_obj, torso_mask):
    """
    Morph GEO-body_female_realistic (strict torso_mask only — zero arm vertices touched!)
    into exact DMV real-person proportions: 165 cm / 92 - 58 - 94 cm, slender frame + curvy bust & glutes.
    """
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()
    coords = [mw @ v.co for v in body_obj.data.vertices]
    zf = min(c.z for c in coords)

    for name, zlo, zhi, mode in (("Raw Bust", 116, 128, "max"), ("Raw Underbust", 110, 117, "min"), ("Raw Waist", 98, 112, "min"), ("Raw Hip", 80, 96, "max")):
        g, zc, _ = measure_band_girth(body_obj, torso_mask, zlo, zhi, mode)
        print(f"  [{name:13s}] {g:.2f} cm at Z={zc:.2f} cm")

    waist_ys = [(mw @ body_obj.data.vertices[i].co).y for i in torso_mask if 1.02 <= ((mw @ body_obj.data.vertices[i].co).z - zf) <= 1.09]
    y_mid = sum(waist_ys) / len(waist_ys) if waist_ys else 0.0

    for i in torso_mask:
        w = mw @ body_obj.data.vertices[i].co
        zn = w.z - zf
        if zn >= 1.356:
            continue

        # 1. Slim elongated waist (Z=0.92..1.16 m) smoothly toward 58.0 cm (W ~ 20.5 cm, D ~ 14.5 cm)
        if 0.92 <= zn <= 1.17:
            w_w = smooth_cosine_bell(zn, 0.92, 1.055, 1.17)
            w.x *= (1.0 - 0.145 * w_w)
            w.y = y_mid + (w.y - y_mid) * (1.0 - 0.115 * w_w)

        # 2. Slim slender ribcage / underbust (Z=1.09..1.30 m, non-breast back/sides) -> ~72 cm frame
        if 1.09 <= zn <= 1.30 and (w.y - y_mid) > -0.080:
            w_rib = smooth_cosine_bell(zn, 1.09, 1.16, 1.30)
            w.x *= (1.0 - 0.065 * w_rib)
            if (w.y - y_mid) > 0.0:
                w.y -= 0.008 * w_rib

        # 3. Full, round, lifted D/DD Bust (Z=1.14..1.315 m) matching real DMV v005 & corset ref
        if 1.135 <= zn <= 1.315 and (w.y - y_mid) < -0.030:
            sign = 1.0 if w.x >= 0.0 else -1.0
            dx = (abs(w.x) - 0.068) / 0.066
            dz = (zn - 1.215) / 0.070
            r2 = dx * dx + dz * dz
            if r2 < 2.2:
                dome = math.exp(-1.10 * r2)
                ant_w = min(1.0, max(0.0, (-(w.y - y_mid) - 0.030) / 0.080))
                # Full anterior projection (-Y)
                w.y -= 0.042 * dome * ant_w
                # Rounded lateral fullness so outer breast swells softly past slender ribcage in FRONT
                if abs(w.x) > 0.052:
                    lat_w = min(1.0, (abs(w.x) - 0.052) / 0.058)
                    w.x += sign * 0.015 * dome * lat_w * ant_w
                # Gentle medial fullness & subtle youthful lift
                if 0.015 < abs(w.x) < 0.065:
                    med_w = math.sin(math.pi * (abs(w.x) - 0.015) / 0.050)
                    w.y -= 0.010 * dome * med_w * ant_w
                w.z += 0.004 * dome * ant_w

        # 4. Curvy Hip & Round Lifted Glutes (Z=0.72..1.00 m) -> W ~ 34.0 cm, D ~ 22.0 cm (W/D ~ 1.54)
        if 0.72 <= zn <= 1.00:
            w_h = smooth_cosine_bell(zn, 0.72, 0.875, 1.00) ** 0.80
            # Keep hip front width sleek (~34.0 cm)
            w.x *= (1.0 + 0.020 * w_h)
            # Round posterior gluteal projection (+Y)
            if (w.y - y_mid) > -0.01:
                post_w = min(1.0, max(0.0, ((w.y - y_mid) + 0.01) / 0.095))
                lat_g = 0.78 + 0.22 * math.exp(-((abs(w.x) - 0.072) / 0.072) ** 2)
                w.y += 0.025 * w_h * post_w * lat_g
                w.z += 0.004 * w_h * post_w

        body_obj.data.vertices[i].co = mw_inv @ w

    body_obj.data.update()
    bpy.context.view_layer.update()

    # Precision re-lock: Bust=92.00, Waist=58.00, Hip=94.00 within +/-0.12 cm
    for _ in range(14):
        g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, 117.0, 128.0, "max")
        if abs(g - 92.00) <= 0.12:
            print(f"  [Lock Bust ] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
            break
        sf = 92.00 / g
        zc = zc_cm / 100.0
        for i in torso_mask:
            w = mw @ body_obj.data.vertices[i].co
            zn = w.z - zf
            if 1.135 <= zn <= 1.315 and (w.y - y_mid) < -0.025:
                wz = smooth_cosine_bell(zn, 1.135, zc, 1.315)
                ant_w = min(1.0, max(0.0, (-(w.y - y_mid) - 0.025) / 0.085))
                w.y = (y_mid - 0.025) + (w.y - (y_mid - 0.025)) * (1.0 + (sf - 1.0) * 2.0 * wz * ant_w)
                w.x *= (1.0 + (sf - 1.0) * 0.75 * wz * ant_w)
                body_obj.data.vertices[i].co = mw_inv @ w
        body_obj.data.update()

    for label, target, zlo, zhi, mode, rlo, rhi, kx, ky in (
        ("Waist", 58.00, 100.0, 112.0, "min", 0.96, 1.14, 0.95, 1.15),
        ("Hip  ", 94.00, 82.0, 95.0, "max", 0.74, 0.98, 0.50, 1.65),
    ):
        for _ in range(14):
            g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, zlo, zhi, mode)
            if abs(g - target) <= 0.12:
                print(f"  [Lock {label}] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
                break
            sf = target / g
            zc = zc_cm / 100.0
            ys = [(mw @ body_obj.data.vertices[i].co).y for i in torso_mask if abs(((mw @ body_obj.data.vertices[i].co).z - zf) - zc) < 0.02]
            yc = sum(ys) / len(ys) if ys else y_mid
            for i in torso_mask:
                w = mw @ body_obj.data.vertices[i].co
                zn = w.z - zf
                if rlo <= zn <= rhi and zn < 1.356:
                    wz = smooth_cosine_bell(zn, rlo, zc, rhi)
                    w.x *= (1.0 + (sf - 1.0) * kx * wz)
                    w.y = yc + (w.y - yc) * (1.0 + (sf - 1.0) * ky * wz)
                    body_obj.data.vertices[i].co = mw_inv @ w
            body_obj.data.update()


def upgrade_living_skin_material(body_obj):
    mat = bpy.data.materials.new("DMV_Living_Skin_v010")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.44, 0.35, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.25
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.006
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.22)
    body_obj.data.materials.clear()
    body_obj.data.materials.append(mat)


def build_unitard_v010(arm, body_obj, z_floor, uni_mat):
    """Build razor-clean 100% quad short-sleeve circular crewneck Unitard using exact Face Sets (0 BVH!)."""
    uni = body_obj.copy()
    uni.data = body_obj.data.copy()
    uni.name = "DMV_Gray_Unitard_Quad"
    uni.data.name = "DMV_Gray_Unitard_Quad_Mesh"
    bpy.context.collection.objects.link(uni)

    mw = uni.matrix_world
    fs = uni.data.attributes.get(".sculpt_face_set")
    face_fids = [fs.data[i].value for i in range(len(uni.data.polygons))]

    neck_pts = [mw @ v.co for v in uni.data.vertices if 1.365 <= ((mw @ v.co).z - z_floor) <= 1.385]
    neck_cy = sum(p.y for p in neck_pts) / len(neck_pts) if neck_pts else 0.0

    # Shoulder pivots for clean short-sleeve cut on upper arms (FS 20, 21)
    sh_l = Vector((0.150, neck_cy, 1.325))
    sh_r = Vector((-0.150, neck_cy, 1.325))
    ua_l_pts = [mw @ uni.data.polygons[i].center for i, fid in enumerate(face_fids) if fid == 21]
    arm_dir_l = (Vector((sum(p.x for p in ua_l_pts)/len(ua_l_pts), sum(p.y for p in ua_l_pts)/len(ua_l_pts), sum(p.z for p in ua_l_pts)/len(ua_l_pts))) - sh_l).normalized() if ua_l_pts else Vector((0.20, 0.0, -0.98)).normalized()
    arm_dir_r = Vector((-arm_dir_l.x, arm_dir_l.y, arm_dir_l.z)).normalized()
    sleeve_max = 0.145  # crisp mid-bicep short sleeve matching v005

    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    to_delete = []
    for i, f in enumerate(bm.faces):
        fid = face_fids[i]
        fc = mw @ f.calc_center_median()
        zn = fc.z - z_floor
        # Delete Head/Neck, Forearms, Hands, Feet directly by exact Face Set ID!
        if fid in FS_HEAD_NECK or fid in FS_FOREARMS or fid in FS_HANDS:
            to_delete.append(f)
            continue
        if fid not in (FS_TORSO | FS_THIGHS | FS_CALVES | FS_UPPER_ARMS):
            to_delete.append(f)
            continue
        # Snug 360-degree circular crewneck cutout
        if zn > 1.376:
            to_delete.append(f)
            continue
        collar_z = 1.356 + 0.014 * max(-1.0, min(1.0, (fc.y - neck_cy) / 0.055))
        in_neck = ((fc.x / 0.058) ** 2 + ((fc.y - neck_cy) / 0.064) ** 2) < 1.0
        if zn > collar_z and in_neck:
            to_delete.append(f)
            continue
        # Ankle hem
        if zn < 0.098:
            to_delete.append(f)
            continue
        # Short-sleeve cut strictly on Upper Arm Face Sets (20, 21)
        if fid in FS_UPPER_ARMS:
            proj = (fc - sh_l).dot(arm_dir_l) if fc.x >= 0.0 else (fc - sh_r).dot(arm_dir_r)
            if proj > sleeve_max:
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

    # Clean outward fabric offset
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        zn = w.z - z_floor
        offset = 0.0022
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.27 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0014
        v.co += v.normal * offset

    # Balanced stretch-fabric sternum bridge & subtle underbust drape
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.030 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.28]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.030 and 1.17 <= ((mw @ v.co).z - z_floor) <= 1.28]
    apex_l = min(ant_l, key=lambda v: (mw @ v.co).y) if ant_l else None
    apex_r = min(ant_r, key=lambda v: (mw @ v.co).y) if ant_r else None
    if apex_l and apex_r:
        y_apex = min((mw @ apex_l.co).y, (mw @ apex_r.co).y)
        for v in bm.verts:
            wv = mw @ v.co
            zn = wv.z - z_floor
            if wv.y < -0.04 and abs(wv.x) < 0.078 and 1.15 <= zn <= 1.29:
                wx = math.cos(0.5 * math.pi * (abs(wv.x) / 0.078)) ** 1.2
                wz = smooth_cosine_bell(zn, 1.15, 1.22, 1.29)
                target_y = y_apex + 0.020
                if wv.y > target_y:
                    v.co += Vector((0.0, -(wv.y - target_y) * 0.58 * wx * wz, 0.0))
            if wv.y < -0.065 and abs(wv.x) < 0.140 and 1.115 <= zn <= 1.180:
                wz_u = smooth_cosine_bell(zn, 1.115, 1.150, 1.180)
                wx_u = math.cos(0.5 * math.pi * (abs(wv.x) / 0.140)) ** 0.9
                v.co += Vector((0.0, -0.0065 * wz_u * wx_u, 0.0))

    # BVH safety clearance pass against Body mesh -> guarantees 0 neutral BVH overlaps
    dg_pre = bpy.context.evaluated_depsgraph_get()
    ev_bp = body_obj.evaluated_get(dg_pre); me_bp = ev_bp.to_mesh()
    bmbp = bmesh.new(); bmbp.from_mesh(me_bp); bmesh.ops.transform(bmbp, matrix=ev_bp.matrix_world, verts=bmbp.verts); bmesh.ops.triangulate(bmbp, faces=bmbp.faces[:])
    bvh_body_pre = BVHTree.FromBMesh(bmbp); bmbp.free(); ev_bp.to_mesh_clear()
    mw_inv = mw.inverted()
    for v in bm.verts:
        w = mw @ v.co
        loc, nrm, _, _ = bvh_body_pre.find_nearest(w)
        if loc is not None and (w - loc).dot(nrm) < 0.0020:
            v.co = mw_inv @ (loc + nrm * 0.0020)

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    uni.modifiers.clear()
    m_sol = uni.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.0004
    m_sol.offset = 1.0

    if uni_mat:
        uni.data.materials.clear()
        uni.data.materials.append(uni_mat)
    for p in uni.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.update()

    # Verify neutral BVH overlaps
    dg = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(dg); me_b = ev_b.to_mesh()
    bmb = bmesh.new(); bmb.from_mesh(me_b); bmesh.ops.transform(bmb, matrix=ev_b.matrix_world, verts=bmb.verts); bmesh.ops.triangulate(bmb, faces=bmb.faces[:])
    bvh_b = BVHTree.FromBMesh(bmb); bmb.free(); ev_b.to_mesh_clear()

    ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
    bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts); bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu); bmu.free(); ev_u.to_mesh_clear()
    print(f"  [Unitard v010] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
    return uni


def main():
    bpy.ops.wm.open_mainfile(filepath=REF_V009_BLEND)
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    uni_mat = None
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            if "unitard" in o.name.lower() and o.data.materials:
                uni_mat = o.data.materials[0].copy()
            bpy.data.objects.remove(o, do_unlink=True)

    with bpy.data.libraries.load(BUNDLE_BLEND, link=False) as (data_from, data_to):
        data_to.objects = ["GEO-body_female_realistic"]

    src_obj = data_to.objects[0]
    bpy.context.collection.objects.link(src_obj)
    for m in src_obj.modifiers:
        if m.type == "MULTIRES":
            m.levels = 1
            m.render_levels = 1
    bpy.context.view_layer.update()

    dg = bpy.context.evaluated_depsgraph_get()
    ev = src_obj.evaluated_get(dg)
    new_me = bpy.data.meshes.new_from_object(ev)
    body = bpy.data.objects.new("DMV_Body_Quad", new_me)
    bpy.context.collection.objects.link(body)
    body.matrix_world = src_obj.matrix_world.copy()
    bpy.data.objects.remove(src_obj, do_unlink=True)

    # Normalize to X=0, Y_torso=0, Z_min=0, exact Height=1.6500 m
    mw = body.matrix_world
    coords = [mw @ v.co for v in body.data.vertices]
    cx = (min(c.x for c in coords) + max(c.x for c in coords)) * 0.5
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    scale = 1.6500 / (zt - zf)
    torso_ys = [c.y for c in coords if 0.85 <= (c.z - zf) <= 1.15 and abs(c.x - cx) < 0.16]
    cy = sum(torso_ys) / len(torso_ys) if torso_ys else 0.0

    for v in body.data.vertices:
        w = mw @ v.co
        v.co = Vector(((w.x - cx) * scale, (w.y - cy) * scale, (w.z - zf) * scale))
    body.matrix_world = Matrix.Identity(4)
    body.data.update()
    bpy.context.view_layer.update()

    polys = body.data.polygons
    quads = sum(1 for p in polys if len(p.vertices) == 4)
    print(f"[Base Mesh v010] verts={len(body.data.vertices)}, faces={len(polys)}, quads={quads} ({100.0*quads/len(polys):.2f}%)")

    strict_torso, arm_verts, _, _ = extract_vert_sets_from_facesets(body.data)
    print(f"[FaceSet Masks] strict_torso={len(strict_torso)} verts | arm_verts={len(arm_verts)} verts")

    print("[Step 1] Relaxing A-pose arms downward by exact FaceSet mask...")
    relax_arms_by_faceset(body, arm_verts, angle_deg=11.0)

    print("[Step 2] Sculpting exact DMV 92-58-94 proportions on strict torso mask...")
    sculpt_dmv_proportions_v010(body, strict_torso)

    ub_g, ub_z, _ = measure_band_girth(body, strict_torso, 110.0, 116.5, "min")
    print(f"  [Underbust ] {ub_g:.2f} cm at Z={ub_z:.2f} cm")
    for label, zc in (("Bust", 121.5), ("Underbust", 113.5), ("Waist", 106.0), ("Hip", 87.5)):
        w, d, wd = measure_slice_wd(body, strict_torso, zc)
        print(f"  [Slice {label:9s} Z={zc:5.1f}] W={w:5.2f} cm | D={d:5.2f} cm | W/D={wd:.2f}")

    upgrade_living_skin_material(body)
    for p in body.data.polygons:
        p.use_smooth = True

    print("[Step 3] Building razor-clean 100% quad short-sleeve crewneck Unitard (v010)...")
    uni = build_unitard_v010(arm, body, 0.0, uni_mat)

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v010.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v010.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v010.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v010] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
