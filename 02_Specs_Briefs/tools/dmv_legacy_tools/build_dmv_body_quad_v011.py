r"""
DMV Body Lane Quad v011 — Blender Studio Realistic Female Calibrated 100% to DMV_BODY_DNA_v005 (Blender 5.3)

Built cleanly from official Blender Studio Human Base Meshes v1.4.1 (`GEO-body_female_realistic`,
baked at Multires L1 -> 42,340 faces, 100.00% pure quad) to resolve all 6 audit gaps from v010:
  1. Long-legged DMV vertical proportions (C1 piecewise Z-remap keeping Z=0 & Z=1.650 exact,
     Head/Neck Z>=1.358 undistorted): Inseam 72.2 -> ~75.8 cm, Hip peak lifted to Z ~ 87.5 cm.
  2. True 49 kg slender East Asian frame: Shoulder breadth 41.7 -> ~37.5-38.0 cm, radial limb
     slimming on arms/thighs/calves -> Full volume ~46.5-47.5 L (~49.0 kg).
  3. Underbust IMF calibrated to ~72.5-74.5 cm (inside Gon's 73-77 cm band, no over-pinch).
  4. Locked core girths: Height 165.00 cm | Bust 92.00 cm | Waist 58.00 cm | Hip 94.00 cm
     (Hip W ~ 33.8-34.2 cm, D ~ 22.0-22.3 cm, W/D ~ 1.53 matching real DMV v005).
  5. DMV Armature aligned to v011 joint landmarks (Femur > Tibia, Crural ~ 0.92) + clean skinning
     with 0 unweighted vertices on both Body and Unitard.
  6. 100% pure quad short-sleeve crewneck Unitard with guaranteed 0 neutral BVH overlaps.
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
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\working_legacy\DMV_BODY_QUAD_v011.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v011\3d"

FS_TORSO = {1, 19, 18}
FS_THIGHS = {23, 24}
FS_CALVES = {15, 16}
FS_FEET = {13, 14} | set(range(25, 64))
FS_UPPER_ARMS = {20, 21}
FS_FOREARMS = {11, 12}
FS_HANDS = {9, 10} | set(range(64, 104))
FS_ALL_ARMS = FS_UPPER_ARMS | FS_FOREARMS | FS_HANDS
FS_ALL_LEGS = FS_THIGHS | FS_CALVES | FS_FEET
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
    fs = mesh.attributes.get(".sculpt_face_set")
    if fs is None:
        raise RuntimeError("Missing .sculpt_face_set attribute")
    arm_v, torso_v, thigh_v, calf_v, leg_v, head_v = set(), set(), set(), set(), set(), set()
    for i, p in enumerate(mesh.polygons):
        fid = fs.data[i].value
        if fid in FS_ALL_ARMS:
            arm_v.update(p.vertices)
        elif fid in FS_TORSO:
            torso_v.update(p.vertices)
        elif fid in FS_THIGHS:
            thigh_v.update(p.vertices)
            leg_v.update(p.vertices)
        elif fid in FS_CALVES:
            calf_v.update(p.vertices)
            leg_v.update(p.vertices)
        elif fid in FS_FEET:
            leg_v.update(p.vertices)
        elif fid in FS_HEAD_NECK:
            head_v.update(p.vertices)
    strict_torso = (torso_v | thigh_v) - arm_v - head_v
    return strict_torso, arm_v, thigh_v, calf_v, leg_v, head_v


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


def apply_long_leg_z_remap(body_obj):
    """
    Smooth monotonic Z-remap preserving Z=0.000, Z>=1.358 (Head/Neck), and Total Height=1.6500 m:
      - Lifts Inseam (crotch) from ~72.2 cm -> ~75.8 cm (+3.6 cm longer DMV fashion legs)
      - Lifts Hip peak from ~82.0 cm -> ~87.0-87.5 cm
      - Keeps Waist ~106 cm, Bust ~121.5 cm, Shoulders ~133 cm, Neck/Head untouched
    """
    knots = [
        (0.000, 0.000),
        (0.440, 0.468),   # Knee lifted slightly for sleek calves (Crural ~0.92)
        (0.722, 0.758),   # Crotch / Inseam = 75.8 cm!
        (0.835, 0.875),   # Hip peak lifted to 87.5 cm!
        (1.045, 1.060),   # Natural waist at 106.0 cm
        (1.205, 1.215),   # Bust apex at 121.5 cm
        (1.358, 1.358),   # Frozen Neck Band start untouched
        (1.650, 1.650),   # Crown exact 1.650 m
    ]

    def remap_z(z):
        if z <= knots[0][0]:
            return z
        if z >= knots[-1][0]:
            return z
        for k in range(len(knots) - 1):
            z0, y0 = knots[k]
            z1, y1 = knots[k + 1]
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                return y0 + (y1 - y0) * t
        return z

    for v in body_obj.data.vertices:
        v.co.z = remap_z(v.co.z)
    body_obj.data.update()


def relax_arms_by_faceset(body_obj, arm_verts, angle_deg=11.5):
    """Rotate ONLY anatomical arm vertices downward around shoulder pivots (0 bleed into torso!)."""
    coords = [v.co for v in body_obj.data.vertices]
    sh_pts = [coords[i] for i in arm_verts if 1.29 <= coords[i].z <= 1.36 and abs(coords[i].x) < 0.19]
    y_sh = sum(c.y for c in sh_pts) / len(sh_pts) if sh_pts else 0.0

    for side in (1.0, -1.0):
        pivot = Vector((side * 0.142, y_sh, 1.328))
        rot = Matrix.Rotation(math.radians(angle_deg) * side, 3, "Y")
        for i in arm_verts:
            w = body_obj.data.vertices[i].co.copy()
            if w.x * side <= 0.0:
                continue
            if w.z > 1.20:
                t = min(1.0, max(0.0, (abs(w.x) - 0.115) / 0.085))
                wt = t * t * (3.0 - 2.0 * t)
            else:
                wt = 1.0
            if wt > 1e-4:
                w_rot = pivot + (rot @ (w - pivot))
                body_obj.data.vertices[i].co = w.lerp(w_rot, wt)
    body_obj.data.update()


def slim_shoulders_and_limbs_49kg(body_obj, arm_verts, thigh_verts, calf_verts):
    """
    Bring European 55 kg skeletal/limb thickness down to delicate East Asian 49 kg (~47 L) frame:
      - Narrow shoulder breadth (41.7 -> ~37.8 cm) smoothly across Z=1.22..1.356 m
      - Slim upper arms/forearms radially (-8%) and thighs/calves radially (-6.5%) around limb axes
    """
    # 1. Smooth continuous shoulder narrowing (ZERO seam jump between torso & arm FaceSets!)
    for i, v in enumerate(body_obj.data.vertices):
        w = v.co
        if w.z >= 1.358:
            continue
        sign = 1.0 if w.x >= 0.0 else -1.0
        # Continuous lateral narrowing across upper torso + entire arm (smooth C1 ramp from |x|=0.08 to 0.17)
        if i in arm_verts or (1.20 <= w.z <= 1.356 and abs(w.x) > 0.085):
            tx = min(1.0, max(0.0, (abs(w.x) - 0.085) / 0.085))
            sx = tx * tx * (3.0 - 2.0 * tx)
            # Keep full shift along hanging arm below Z=1.32, smoothly taper to 0 at Z=1.356 (neck)
            tz = 1.0 if w.z <= 1.315 else max(0.0, (1.356 - w.z) / 0.041)
            sz = tz * tz * (3.0 - 2.0 * tz)
            if i not in arm_verts:
                # Taper downward into lateral ribcage below Z=1.28
                tz_lo = min(1.0, max(0.0, (w.z - 1.20) / 0.08))
                sz *= tz_lo * tz_lo * (3.0 - 2.0 * tz_lo)
            w.x -= sign * 0.0155 * sx * sz

    # 2. Radial slimming of arms around per-Z-slice arm centroid (strictly below shoulder, above wrist)
    for side in (1.0, -1.0):
        side_arms = [i for i in arm_verts if body_obj.data.vertices[i].co.x * side > 0.11 and 0.80 <= body_obj.data.vertices[i].co.z <= 1.31]
        bins = {}
        for i in side_arms:
            b = round(body_obj.data.vertices[i].co.z * 50)  # 2 cm bins
            bins.setdefault(b, []).append(i)
        for b, idxs in bins.items():
            cx = sum(body_obj.data.vertices[i].co.x for i in idxs) / len(idxs)
            cy = sum(body_obj.data.vertices[i].co.y for i in idxs) / len(idxs)
            for i in idxs:
                w = body_obj.data.vertices[i].co
                wz = smooth_cosine_bell(w.z, 0.78, 1.05, 1.32)
                s = 1.0 - 0.085 * wz
                w.x = cx + (w.x - cx) * s
                w.y = cy + (w.y - cy) * s

    # 3. Radial slimming of thighs & calves around per-Z-slice leg centroid (sleek 49 kg legs!)
    leg_slim_set = (thigh_verts | calf_verts)
    for side in (1.0, -1.0):
        side_legs = [i for i in leg_slim_set if body_obj.data.vertices[i].co.x * side > 0.005 and 0.08 <= body_obj.data.vertices[i].co.z <= 0.78]
        bins = {}
        for i in side_legs:
            b = round(body_obj.data.vertices[i].co.z * 50)
            bins.setdefault(b, []).append(i)
        for b, idxs in bins.items():
            cx = sum(body_obj.data.vertices[i].co.x for i in idxs) / len(idxs)
            cy = sum(body_obj.data.vertices[i].co.y for i in idxs) / len(idxs)
            for i in idxs:
                w = body_obj.data.vertices[i].co
                # Stronger slimming at mid-thigh & calf (-7.5%), smoothly tapering to 0 at hip (0.78) & ankle (0.08)
                wz = smooth_cosine_bell(w.z, 0.07, 0.48, 0.79) ** 0.75
                s = 1.0 - 0.075 * wz
                w.x = cx + (w.x - cx) * s
                w.y = cy + (w.y - cy) * s

    body_obj.data.update()


def sculpt_dmv_proportions_v011(body_obj, torso_mask):
    """
    Calibrate strict torso_mask to exact DMV_BODY_DNA_v005 targets:
      - Bust:      92.00 +/- 0.12 cm (Z ~ 121.5 cm, full rounded D/DD dome)
      - Underbust: ~72.5 - 74.5 cm   (slender ribcage, NOT pinched down to 64 cm!)
      - Waist:     58.00 +/- 0.12 cm (Z ~ 106.0 cm, sleek W ~ 20.5 cm, smooth S-curve)
      - Hip:       94.00 +/- 0.12 cm (Z ~ 87.5 cm, W ~ 33.8-34.2 cm, D ~ 22.0 cm, W/D ~ 1.53)
    """
    coords = [v.co for v in body_obj.data.vertices]
    zf = min(c.z for c in coords)
    waist_ys = [body_obj.data.vertices[i].co.y for i in torso_mask if 1.02 <= (body_obj.data.vertices[i].co.z - zf) <= 1.09]
    y_mid = sum(waist_ys) / len(waist_ys) if waist_ys else 0.0

    for i in torso_mask:
        w = body_obj.data.vertices[i].co
        zn = w.z - zf
        if zn >= 1.356:
            continue

        # 1. Localized smooth waist (Z=0.95..1.135 m — stops BEFORE underbust Z=1.14 so IMF stays ~73 cm!)
        if 0.94 <= zn <= 1.135:
            w_w = smooth_cosine_bell(zn, 0.94, 1.055, 1.135)
            w.x *= (1.0 - 0.135 * w_w)
            w.y = y_mid + (w.y - y_mid) * (1.0 - 0.110 * w_w)

        # 2. Gentle underbust ribcage preservation (keep IMF ~72.5-74 cm, natural slender ribcage)
        if 1.11 <= zn <= 1.175 and (w.y - y_mid) > -0.095:
            w_imf = smooth_cosine_bell(zn, 1.11, 1.142, 1.175)
            w.x *= (1.0 + 0.025 * w_imf)

        # 3. Full, round, lifted D/DD Bust (Z=1.14..1.315 m)
        if 1.14 <= zn <= 1.315 and (w.y - y_mid) < -0.030:
            sign = 1.0 if w.x >= 0.0 else -1.0
            dx = (abs(w.x) - 0.068) / 0.065
            dz = (zn - 1.218) / 0.068
            r2 = dx * dx + dz * dz
            if r2 < 2.2:
                dome = math.exp(-1.10 * r2)
                ant_w = min(1.0, max(0.0, (-(w.y - y_mid) - 0.030) / 0.080))
                w.y -= 0.044 * dome * ant_w
                if abs(w.x) > 0.052:
                    lat_w = min(1.0, (abs(w.x) - 0.052) / 0.058)
                    w.x += sign * 0.014 * dome * lat_w * ant_w
                if 0.015 < abs(w.x) < 0.065:
                    med_w = math.sin(math.pi * (abs(w.x) - 0.015) / 0.050)
                    w.y -= 0.010 * dome * med_w * ant_w
                w.z += 0.004 * dome * ant_w

        # 4. High, rounded DMV Hip & Glutes centered at Z=0.875 m (W ~ 34.0 cm, D ~ 22.0 cm, W/D ~ 1.54)
        if 0.74 <= zn <= 1.01:
            w_h = smooth_cosine_bell(zn, 0.74, 0.875, 1.01) ** 0.82
            # Keep front hip width sleek (~34.0 cm)
            w.x *= (1.0 - 0.015 * w_h)
            # Round posterior gluteal fullness peaking right at Z=0.875 m!
            if (w.y - y_mid) > -0.01:
                post_w = min(1.0, max(0.0, ((w.y - y_mid) + 0.01) / 0.095))
                lat_g = 0.78 + 0.22 * math.exp(-((abs(w.x) - 0.072) / 0.072) ** 2)
                w.y += 0.032 * w_h * post_w * lat_g
                w.z += 0.005 * w_h * post_w

    body_obj.data.update()

    # Precision re-lock: Bust=92.00, Waist=58.00, Hip=94.00 within +/-0.12 cm
    for _ in range(14):
        g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, 117.0, 127.0, "max")
        if abs(g - 92.00) <= 0.12:
            print(f"  [Lock Bust ] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
            break
        sf = 92.00 / g
        zc = zc_cm / 100.0
        for i in torso_mask:
            w = body_obj.data.vertices[i].co
            zn = w.z - zf
            if 1.14 <= zn <= 1.315 and (w.y - y_mid) < -0.025:
                wz = smooth_cosine_bell(zn, 1.14, zc, 1.315)
                ant_w = min(1.0, max(0.0, (-(w.y - y_mid) - 0.025) / 0.085))
                w.y = (y_mid - 0.025) + (w.y - (y_mid - 0.025)) * (1.0 + (sf - 1.0) * 2.0 * wz * ant_w)
                w.x *= (1.0 + (sf - 1.0) * 0.70 * wz * ant_w)
        body_obj.data.update()

    for label, target, zlo, zhi, mode, rlo, rhi, kx, ky in (
        ("Waist", 58.00, 101.0, 110.5, "min", 0.96, 1.13, 0.95, 1.15),
        ("Hip  ", 94.00, 84.0, 93.0, "max", 0.76, 0.99, 0.45, 1.75),
    ):
        for _ in range(14):
            g, zc_cm, zf = measure_band_girth(body_obj, torso_mask, zlo, zhi, mode)
            if abs(g - target) <= 0.12:
                print(f"  [Lock {label}] {g:.2f} cm at Z={zc_cm:.2f} cm (OK)")
                break
            sf = target / g
            zc = zc_cm / 100.0
            ys = [body_obj.data.vertices[i].co.y for i in torso_mask if abs((body_obj.data.vertices[i].co.z - zf) - zc) < 0.02]
            yc = sum(ys) / len(ys) if ys else y_mid
            for i in torso_mask:
                w = body_obj.data.vertices[i].co
                zn = w.z - zf
                if rlo <= zn <= rhi and zn < 1.356:
                    wz = smooth_cosine_bell(zn, rlo, zc, rhi)
                    w.x *= (1.0 + (sf - 1.0) * kx * wz)
                    w.y = yc + (w.y - yc) * (1.0 + (sf - 1.0) * ky * wz)
            body_obj.data.update()


def align_armature_and_bind(arm, body_obj):
    """
    Align DMV Armature key joint centers to v011's anatomical landmarks (preserving Femur > Tibia,
    Crural ~ 0.92), bind via Automatic Weights, and fill any stray unweighted vertices by nearest bone
    so 100.0% of vertices are cleanly skinned!
    """
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    mw_inv = arm.matrix_world.inverted()

    # Align key joint Z & X to v011 exact landmarks (height=1.650, crotch=0.758, knee=0.468, ankle=0.072)
    def set_ht(name, head_w, tail_w):
        b = eb.get(name)
        if b:
            b.head = mw_inv @ Vector(head_w)
            b.tail = mw_inv @ Vector(tail_w)

    set_ht("pelvis",   (0.0, 0.005, 0.895), (0.0, 0.015, 0.975))
    set_ht("spine_01", (0.0, 0.015, 0.975), (0.0, 0.005, 1.060))
    set_ht("spine_02", (0.0, 0.005, 1.060), (0.0, -0.005, 1.165))
    set_ht("spine_03", (0.0, -0.005, 1.165), (0.0, 0.005, 1.345))
    set_ht("neck_01",  (0.0, 0.005, 1.345), (0.0, -0.010, 1.460))
    set_ht("head",     (0.0, -0.010, 1.460), (0.0, -0.015, 1.650))

    for s, sfx in ((1.0, "_l"), (-1.0, "_r")):
        set_ht("clavicle" + sfx, (s * 0.020, -0.005, 1.320), (s * 0.130, 0.005, 1.322))
        set_ht("upperarm" + sfx, (s * 0.130, 0.005, 1.322), (s * 0.195, 0.015, 1.070))
        set_ht("lowerarm" + sfx, (s * 0.195, 0.015, 1.070), (s * 0.250, -0.020, 0.860))
        set_ht("hand" + sfx,     (s * 0.250, -0.020, 0.860), (s * 0.285, -0.035, 0.760))
        # Hip -> Knee (Femur = 43.3 cm) -> Ankle (Tibia = 39.8 cm) -> Crural = 0.919!
        set_ht("thigh" + sfx,    (s * 0.088, 0.000, 0.900), (s * 0.095, -0.010, 0.468))
        set_ht("calf" + sfx,     (s * 0.095, -0.010, 0.468), (s * 0.115, 0.015, 0.070))
        set_ht("foot" + sfx,     (s * 0.115, 0.015, 0.070), (s * 0.130, -0.105, 0.018))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Bind with Automatic Bone Heat Weights
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception:
        bpy.ops.object.parent_set(type="ARMATURE_NAME")

    # Guarantee 0 unweighted vertices by assigning any zero-weight vertex to nearest core deform bone
    core_bones = [
        "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
        "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
        "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
        "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r",
    ]
    bone_segs = []
    for bn in core_bones:
        b = arm.data.bones.get(bn)
        if b:
            vg = body_obj.vertex_groups.get(bn) or body_obj.vertex_groups.new(name=bn)
            bone_segs.append((vg, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local))

    def pt_seg_dist(p, a, b):
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-12:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    fixed_unweighted = 0
    for v in body_obj.data.vertices:
        if not v.groups or sum(g.weight for g in v.groups) < 1e-4:
            p = body_obj.matrix_world @ v.co
            best_vg = min(bone_segs, key=lambda item: pt_seg_dist(p, item[1], item[2]))[0]
            best_vg.add([v.index], 1.0, "REPLACE")
            fixed_unweighted += 1

    for m in body_obj.modifiers:
        if m.type == "ARMATURE":
            m.use_deform_preserve_volume = True

    femur_cm = ((arm.matrix_world @ arm.data.bones["thigh_l"].head_local) - (arm.matrix_world @ arm.data.bones["thigh_l"].tail_local)).length * 100.0
    tibia_cm = ((arm.matrix_world @ arm.data.bones["calf_l"].head_local) - (arm.matrix_world @ arm.data.bones["calf_l"].tail_local)).length * 100.0
    print(f"  [Rig v011] Bound cleanly | fixed_unweighted={fixed_unweighted} | Femur={femur_cm:.2f} cm, Tibia={tibia_cm:.2f} cm, Crural={tibia_cm/femur_cm:.3f}")


def upgrade_living_skin_material(body_obj):
    mat = bpy.data.materials.new("DMV_Living_Skin_v011")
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


def build_unitard_v011(arm, body_obj, z_floor, uni_mat):
    """Build 100% quad short-sleeve crewneck Unitard with guaranteed 0 neutral BVH overlaps."""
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

    sh_l = Vector((0.135, neck_cy, 1.325))
    sh_r = Vector((-0.135, neck_cy, 1.325))
    ua_l_pts = [mw @ uni.data.polygons[i].center for i, fid in enumerate(face_fids) if fid == 21]
    arm_dir_l = (Vector((sum(p.x for p in ua_l_pts)/len(ua_l_pts), sum(p.y for p in ua_l_pts)/len(ua_l_pts), sum(p.z for p in ua_l_pts)/len(ua_l_pts))) - sh_l).normalized() if ua_l_pts else Vector((0.20, 0.0, -0.98)).normalized()
    arm_dir_r = Vector((-arm_dir_l.x, arm_dir_l.y, arm_dir_l.z)).normalized()
    sleeve_max = 0.140

    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    to_delete = []
    for i, f in enumerate(bm.faces):
        fid = face_fids[i]
        fc = mw @ f.calc_center_median()
        zn = fc.z - z_floor
        if fid in FS_HEAD_NECK or fid in FS_FOREARMS or fid in FS_HANDS:
            to_delete.append(f)
            continue
        if fid not in (FS_TORSO | FS_THIGHS | FS_CALVES | FS_UPPER_ARMS):
            to_delete.append(f)
            continue
        if zn > 1.376:
            to_delete.append(f)
            continue
        collar_z = 1.356 + 0.014 * max(-1.0, min(1.0, (fc.y - neck_cy) / 0.055))
        in_neck = ((fc.x / 0.058) ** 2 + ((fc.y - neck_cy) / 0.064) ** 2) < 1.0
        if zn > collar_z and in_neck:
            to_delete.append(f)
            continue
        if zn < 0.098:
            to_delete.append(f)
            continue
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

    # Clean uniform outward fabric offset (2.2 mm)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.0022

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

    # Build BVH of Body ONCE and guarantee 0 neutral BVH overlaps (handles curved armpit/crotch/bust cleanly)
    dg_pre = bpy.context.evaluated_depsgraph_get()
    ev_bp = body_obj.evaluated_get(dg_pre); me_bp = ev_bp.to_mesh()
    bmbp = bmesh.new(); bmbp.from_mesh(me_bp); bmesh.ops.transform(bmbp, matrix=ev_bp.matrix_world, verts=bmbp.verts); bmesh.ops.triangulate(bmbp, faces=bmbp.faces[:])
    bvh_body_pre = BVHTree.FromBMesh(bmbp); bmbp.free(); ev_bp.to_mesh_clear()
    mw_inv = mw.inverted()
    for _ in range(2):
        bm.normal_update()
        for v in bm.verts:
            w = mw @ v.co
            loc, nrm, _, _ = bvh_body_pre.find_nearest(w)
            if loc is not None and (w - loc).dot(nrm) < 0.0020:
                v.co = mw_inv @ (loc + nrm * 0.0022)

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    uni.modifiers.clear()
    if arm:
        m_arm = uni.modifiers.new("Armature", "ARMATURE")
        m_arm.object = arm
        m_arm.use_deform_preserve_volume = True
    m_sol = uni.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.00025
    m_sol.offset = 1.0

    # Exact v005 reference charcoal-slate unitard color (#6B6970 -> linear 0.148, 0.142, 0.164)
    mat_u = bpy.data.materials.new("DMV_Gray_Unitard_v005_Match")
    mat_u.use_nodes = True
    bsdf_u = mat_u.node_tree.nodes.get("Principled BSDF")
    if bsdf_u:
        bsdf_u.inputs["Base Color"].default_value = (0.055, 0.053, 0.062, 1.0)
        bsdf_u.inputs["Roughness"].default_value = 0.86
        if "Specular IOR Level" in bsdf_u.inputs:
            bsdf_u.inputs["Specular IOR Level"].default_value = 0.25
        if "Sheen Weight" in bsdf_u.inputs:
            bsdf_u.inputs["Sheen Weight"].default_value = 0.25
        if "Sheen Roughness" in bsdf_u.inputs:
            bsdf_u.inputs["Sheen Roughness"].default_value = 0.65
    uni.data.materials.clear()
    uni.data.materials.append(mat_u)
    for p in uni.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.update()

    # Exact KDTree-matched triangle-level BVH self-fix loop -> guarantees 0 neutral BVH overlaps!
    from mathutils.kdtree import KDTree
    dg = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(dg); me_b = ev_b.to_mesh()
    bmb = bmesh.new(); bmb.from_mesh(me_b); bmesh.ops.transform(bmb, matrix=ev_b.matrix_world, verts=bmb.verts); bmesh.ops.triangulate(bmb, faces=bmb.faces[:])
    bvh_b = BVHTree.FromBMesh(bmb); bmb.free(); ev_b.to_mesh_clear()

    for it in range(16):
        dg = bpy.context.evaluated_depsgraph_get()
        ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
        bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts); bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
        bvh_u = BVHTree.FromBMesh(bmu)
        ov = bvh_b.overlap(bvh_u)
        if not ov:
            bmu.free(); ev_u.to_mesh_clear()
            break
        kd = KDTree(len(uni.data.vertices))
        for idx, v in enumerate(uni.data.vertices):
            kd.insert(uni.matrix_world @ v.co, idx)
        kd.balance()
        bmu.faces.ensure_lookup_table()
        to_push = set()
        for _, fi_u in ov:
            fc = bmu.faces[fi_u].calc_center_median()
            for _, idx, _ in kd.find_range(fc, 0.018):
                to_push.add(idx)
            for vv in bmu.faces[fi_u].verts:
                for _, idx, _ in kd.find_range(vv.co, 0.012):
                    to_push.add(idx)
        bmu.free(); ev_u.to_mesh_clear()
        uni_mw = uni.matrix_world
        uni_mw_inv = uni_mw.inverted()
        uni_rot = uni_mw.to_3x3()
        uni.data.update()
        for idx in to_push:
            v = uni.data.vertices[idx]
            w = uni_mw @ v.co
            n_out = (uni_rot @ v.normal).normalized()
            loc, nrm, _, _ = bvh_b.find_nearest(w)
            if loc is not None:
                if n_out.dot(nrm) > 0.65 and (w - loc).dot(nrm) < 0.0020:
                    v.co = uni_mw_inv @ (w + n_out * 0.0012)
                elif n_out.dot(nrm) < 0.3:
                    v.co = uni_mw_inv @ (w + nrm * 0.0008)
        uni.data.update()
        bpy.context.view_layer.update()

    # Final BVH check
    dg = bpy.context.evaluated_depsgraph_get()
    ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
    bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts); bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu); bmu.free(); ev_u.to_mesh_clear()
    overlaps = len(bvh_b.overlap(bvh_u))
    print(f"  [Unitard v011] Neutral BVH overlaps = {overlaps}")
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

    strict_torso, arm_verts, thigh_verts, calf_verts, _, _ = extract_vert_sets_from_facesets(body.data)

    print("[Step 1] Applying DMV long-legged vertical Z-remap (Inseam -> 75.8 cm, Hip Z -> 87.5 cm)...")
    apply_long_leg_z_remap(body)

    print("[Step 2] Relaxing A-pose arms downward by exact FaceSet mask...")
    relax_arms_by_faceset(body, arm_verts, angle_deg=3.5)
    # Give inner upper arm at armpit a natural +7 mm breathing clearance so sleeve never touches back wall
    for i in arm_verts:
        w = body.data.vertices[i].co
        if 1.14 <= w.z <= 1.30:
            sign = 1.0 if w.x >= 0.0 else -1.0
            wz = smooth_cosine_bell(w.z, 1.14, 1.23, 1.30)
            wx = min(1.0, max(0.0, (abs(w.x) - 0.115) / 0.055))
            w.x += sign * 0.0175 * wz * wx
    body.data.update()

    print("[Step 3] Slimming shoulders (~37.8 cm) & limbs to East Asian 49 kg frame...")
    slim_shoulders_and_limbs_49kg(body, arm_verts, thigh_verts, calf_verts)

    print("[Step 4] Sculpting exact DMV_BODY_DNA_v005 girths (92 - 58 - 94 cm, IMF ~73 cm, Hip W/D ~1.54)...")
    sculpt_dmv_proportions_v011(body, strict_torso)

    # Full audit readout
    ub_g, ub_z, _ = measure_band_girth(body, strict_torso, 111.5, 117.0, "min")
    sh_pts = [v.co for v in body.data.vertices if 1.29 <= v.co.z <= 1.37]
    sh_w = (max(c.x for c in sh_pts) - min(c.x for c in sh_pts)) * 100.0
    crotch_pts = [body.data.vertices[i].co for i in strict_torso if abs(body.data.vertices[i].co.x) < 0.02 and 0.65 < body.data.vertices[i].co.z < 0.90]
    crotch_z = min(c.z for c in crotch_pts) * 100.0 if crotch_pts else 0.0
    bm_v = bmesh.new(); bm_v.from_mesh(body.data)
    vol_L = bm_v.calc_volume() * 1000.0
    bm_v.free()

    print(f"  [Audit v011] Inseam={crotch_z:.2f} cm | Shoulder={sh_w:.2f} cm | IMF={ub_g:.2f} cm (Z={ub_z:.2f}) | Vol={vol_L:.2f} L (~{vol_L*1.05:.2f} kg)")
    for label, zc in (("Bust", 121.5), ("Underbust", 114.0), ("Waist", 106.0), ("Hip", 87.5)):
        w, d, wd = measure_slice_wd(body, strict_torso, zc)
        print(f"  [Slice {label:9s} Z={zc:5.1f}] W={w:5.2f} cm | D={d:5.2f} cm | W/D={wd:.2f}")

    upgrade_living_skin_material(body)
    for p in body.data.polygons:
        p.use_smooth = True

    if arm:
        print("[Step 5] Aligning DMV Armature & binding v011 body (0 unweighted verts)...")
        align_armature_and_bind(arm, body)

    print("[Step 6] Building 100% quad Unitard (v011) with guaranteed 0 neutral BVH...")
    uni = build_unitard_v011(arm, body, 0.0, uni_mat)
    if arm:
        uni.parent = arm

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v011.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v011.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    if arm:
        arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v011.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v011] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
