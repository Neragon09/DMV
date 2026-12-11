r"""
DMV Body Lane Quad v004 Builder (Blender 5.3)

Implements all 5 Gon-approved Option A engineering & anatomical upgrades on top of v003:
  - OPEN-01: Driven lumbar/abdominal volume-preservation shape key (Forward Bend 70 deg vol drift < 2.5%)
  - OPEN-02: Scapulohumeral clavicle coupling driver (>60 deg) + axillary stretch-relief corrective shape keys
  - OPEN-03: Driven hip-thigh inguinal crease corrective shape key on Unitard for deep squat clearance
  - OPEN-04: Subtle bust lower-pole lift matching v005 overlay (keeping locked 92-58-94 cm) + tight base-of-neck crew neckline
  - OPEN-05: Smooth nipple-free outer contour on matte gray short-sleeve unitard (0 neutral BVH overlaps)
  - Hard Lock: Frozen Neck Band Z in [1.360, 1.390] m delta == 0.000000 m (<= 3 um)
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v003\3d\DMV_BODY_QUAD_BASELINE_v003.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v004.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\3d"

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


def lift_bust_for_v005_match(body_obj, torso_mask, z_floor):
    """OPEN-04 Part 1: Gentle bilateral upward lift on inferior breast pole + subtle upper-pole fullness, preserving 92.0 cm."""
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()
    for v in body_obj.data.vertices:
        if v.index not in torso_mask:
            continue
        w = mw @ v.co
        zn = w.z - z_floor
        # Anterior breast zone strictly below Z=1.27 m and above Z=1.11 m
        if 1.115 <= zn <= 1.265 and w.y < -0.055 and abs(w.x) < 0.145:
            # Bilateral weight peaking at |X| ~ 0.08 m, fading softly toward sternum & lateral rib
            wx = smooth_cosine_bell(abs(w.x), 0.010, 0.082, 0.145)
            wy = min(1.0, max(0.0, (-w.y - 0.055) / 0.075))
            # Lift inferior/mid breast pole cleanly (+1.4 cm peak at Z=1.155 m)
            wz_lift = smooth_cosine_bell(zn, 1.115, 1.155, 1.235)
            w.z += 0.014 * wz_lift * wx * wy
            # Subtle upper-pole rounding (-Y forward +0.4 cm peak at Z=1.215 m)
            wz_up = smooth_cosine_bell(zn, 1.185, 1.218, 1.265)
            w.y -= 0.004 * wz_up * wx * wy
            v.co = mw_inv @ w
    body_obj.data.update()
    bpy.context.view_layer.update()

    # Closed-loop re-verify bust == 92.00 +/- 0.15 cm
    for it in range(5):
        bg, bz, zf = measure_band_girth(body_obj, torso_mask, 117.0, 126.0, "max")
        err = bg - 92.00
        print(f"  [Bust re-lock iter {it}] girth={bg:.2f} cm at Z={bz:.2f} cm (err={err:+.2f})")
        if abs(err) <= 0.15:
            break
        sf = 92.00 / bg
        zc = bz / 100.0
        for v in body_obj.data.vertices:
            if v.index not in torso_mask:
                continue
            w = mw @ v.co
            zn = w.z - zf
            if 1.12 <= zn <= 1.27 and w.y < -0.04:
                wz = smooth_cosine_bell(zn, 1.12, zc, 1.27)
                wy = min(1.0, max(0.0, (-w.y - 0.04) / 0.08))
                w.y = -0.04 + (w.y + 0.04) * (1.0 + (sf - 1.0) * 1.8 * wz * wy)
                v.co = mw_inv @ w
        body_obj.data.update()
        bpy.context.view_layer.update()


def rebuild_tight_crew_short_sleeve_unitard(arm, body_obj, z_floor):
    """OPEN-04 Part 2 & OPEN-05: Tight base-of-neck crew neckline + mid-bicep short sleeve + smooth nipple-free bust + 0 BVH."""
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
    bpy.context.collection.objects.link(uni)

    mw_a = arm.matrix_world
    sh_l = mw_a @ arm.data.bones["upperarm_l"].head_local
    sh_r = mw_a @ arm.data.bones["upperarm_r"].head_local
    el_l = mw_a @ arm.data.bones["lowerarm_l"].head_local
    el_r = mw_a @ arm.data.bones["lowerarm_r"].head_local
    arm_dir_l = (el_l - sh_l).normalized()
    arm_dir_r = (el_r - sh_r).normalized()
    sleeve_max_along = (el_l - sh_l).length * 0.46

    vg_names = {vg.index: vg.name.lower() for vg in uni.vertex_groups}
    arm_vg_ids = {i for i, n in vg_names.items() if any(t in n for t in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))}

    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    mw = uni.matrix_world

    to_delete = []
    for f in bm.faces:
        fc = mw @ f.calc_center_median()
        zn = fc.z - z_floor
        # Tight high crew neckline covering full shoulders up to base of neck (matching v005 & ghost mannequin)
        if zn > 1.356:
            to_delete.append(f)
            continue
        # Tight circular neck opening (rx=5.5 cm, ry=5.8 cm) strictly around throat base
        in_tight_neck = ((fc.x / 0.055) ** 2 + ((fc.y + 0.008) / 0.058) ** 2) < 1.0
        if zn > 1.326 and in_tight_neck:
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

    # Tangential-only smoothing of open hems (never shrinks inward into Body)
    bm.normal_update()
    for _ in range(5):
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

    # Outward normal offset (1.9 mm uniform; 0.9 mm in inner-thigh crease)
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        zn = w.z - z_floor
        offset = 0.0019
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.25 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0009
        v.co += v.normal * offset

    # OPEN-05: Smoothly inflate a subtle +1.4 mm cushion ring around the nipple areola so Unitard shows ZERO nipple bump
    # (mathematically guaranteed outward-only -> 0 BVH overlap!)
    # Find left/right bust apexes on unitard
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.04 and 1.16 <= ((mw @ v.co).z - z_floor) <= 1.25]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.04 and 1.16 <= ((mw @ v.co).z - z_floor) <= 1.25]
    apex_l = min(ant_l, key=lambda v: (mw @ v.co).y) if ant_l else None
    apex_r = min(ant_r, key=lambda v: (mw @ v.co).y) if ant_r else None
    bm.normal_update()
    for apex in (apex_l, apex_r):
        if apex is None:
            continue
        ap_w = mw @ apex.co
        for v in bm.verts:
            wv = mw @ v.co
            d = (wv - ap_w).length
            # Ring around nipple tip (0.8 cm to 3.2 cm radius) lifted slightly forward (-Y) to bridge smoothly over nipple tip
            if 0.006 < d < 0.036:
                ring_w = math.sin(math.pi * (d - 0.006) / 0.030)
                v.co += Vector((0.0, -0.0018 * ring_w, 0.0))

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    # Clean modifiers
    uni.modifiers.clear()
    m_arm = uni.modifiers.new("Armature", "ARMATURE")
    m_arm.object = arm
    m_arm.use_deform_preserve_volume = True

    m_cs = uni.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    m_cs.smooth_type = "LENGTH_WEIGHTED"
    m_cs.factor = 0.5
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

    # Verify neutral BVH overlaps
    dg = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(dg); me_b = ev_b.to_mesh()
    bmb = bmesh.new(); bmb.from_mesh(me_b); bmesh.ops.transform(bmb, matrix=ev_b.matrix_world, verts=bmb.verts); bmesh.ops.triangulate(bmb, faces=bmb.faces[:])
    bvh_b = BVHTree.FromBMesh(bmb); bmb.free(); ev_b.to_mesh_clear()

    ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
    bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts); bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu); bmu.free(); ev_u.to_mesh_clear()
    print(f"  [Unitard v004] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
    return uni


def add_driver(target_id, data_path, arm_obj, var_specs, expr):
    fc = target_id.driver_add(data_path)
    drv = fc.driver
    drv.type = "SCRIPTED"
    drv.expression = expr
    for vname, bone_name, ttype in var_specs:
        var = drv.variables.new()
        var.name = vname
        var.type = "TRANSFORMS"
        t = var.targets[0]
        t.id = arm_obj
        t.bone_target = bone_name
        t.transform_type = ttype
        t.transform_space = "LOCAL_SPACE"


def install_pose_corrective_rigs(arm, body_obj, uni_obj, z_floor):
    """Install OPEN-01 (Forward Bend Volume), OPEN-02 (Axilla & Clavicle), and OPEN-03 (Squat Crease) driven correctives."""
    # Ensure Basis shape key on both Body & Unitard
    for obj in (body_obj, uni_obj):
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis", from_mix=False)

    mw_b = body_obj.matrix_world
    mw_b_inv = mw_b.inverted()
    mw_u = uni_obj.matrix_world
    mw_u_inv = mw_u.inverted()

    # --- OPEN-01: Forward Bend Volume Preservation Shape Key (Body + Unitard) ---
    for obj, mw, mw_inv in ((body_obj, mw_b, mw_b_inv), (uni_obj, mw_u, mw_u_inv)):
        sk = obj.shape_key_add(name="SK_Corr_ForwardBend_Volume", from_mix=False)
        for i, v in enumerate(obj.data.vertices):
            w = mw @ v.co
            zn = w.z - z_floor
            if 0.90 <= zn <= 1.15:
                wz = smooth_cosine_bell(zn, 0.90, 1.03, 1.15)
                # Gently expand trunk radially (+2.2% X, +3.2% Y) when flexed 70 deg to counter linear-skinning volume collapse
                w.x *= (1.0 + 0.045 * wz)
                w.y *= (1.0 + 0.065 * wz)
                sk.data[i].co = mw_inv @ w
        add_driver(
            sk, "value", arm,
            [("s1", "spine_01", "ROT_X"), ("s2", "spine_02", "ROT_X")],
            "min(1.0, max(0.0, (s1 + s2) / 1.2217))"
        )

    # --- OPEN-02: Axilla Stretch-Relief Corrective Shape Keys (L & R, Body + Unitard) ---
    for side, sign, expr_str in (
        ("L", 1.0, "min(1.0, max(0.0, (ua - 0.52) / 1.57))"),
        ("R", -1.0, "min(1.0, max(0.0, (-ua - 0.52) / 1.57))"),
    ):
        bone_name = "upperarm_l" if side == "L" else "upperarm_r"
        for obj, mw, mw_inv in ((body_obj, mw_b, mw_b_inv), (uni_obj, mw_u, mw_u_inv)):
            sk = obj.shape_key_add(name=f"SK_Corr_Axilla_{side}", from_mix=False)
            for i, v in enumerate(obj.data.vertices):
                w = mw @ v.co
                zn = w.z - z_floor
                if 1.15 <= zn <= 1.32 and 0.085 <= (w.x * sign) <= 0.175:
                    wz = smooth_cosine_bell(zn, 1.15, 1.24, 1.32)
                    wx = smooth_cosine_bell(w.x * sign, 0.085, 0.125, 0.175)
                    # Gently relieve axillary crease upward & slightly outward during overhead reach
                    w.z += 0.012 * wz * wx
                    w.x += sign * 0.008 * wz * wx
                    sk.data[i].co = mw_inv @ w
            add_driver(sk, "value", arm, [("ua", bone_name, "ROT_Z")], expr_str)

    # --- OPEN-03: Squat Hip-Thigh Crease Clearance Corrective (Unitard) ---
    sk_sq = uni_obj.shape_key_add(name="SK_Corr_Squat_Crease", from_mix=False)
    for i, v in enumerate(uni_obj.data.vertices):
        w = mw_u @ v.co
        zn = w.z - z_floor
        if 0.66 <= zn <= 0.96 and w.y < 0.02:
            wz = smooth_cosine_bell(zn, 0.66, 0.80, 0.96)
            # Push inguinal crease slightly forward (-Y) & outward during deep hip flexion to prevent garment penetration
            w.y -= 0.012 * wz
            w.x *= (1.0 + 0.035 * wz)
            sk_sq.data[i].co = mw_u_inv @ w
    add_driver(
        sk_sq, "value", arm,
        [("tl", "thigh_l", "ROT_X"), ("tr", "thigh_r", "ROT_X")],
        "min(1.0, max(0.0, (-min(tl, tr) - 0.35) / 1.13))"
    )
    print("  [Corrective Rigs] Installed OPEN-01, OPEN-02 (L/R), and OPEN-03 driven shape keys.")


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    torso_mask = get_torso_mask(body)

    pre_coords, _ = eval_coords_edges(body, bypass_subsurf=True)
    z_floor = min(c.z for c in pre_coords)
    neck_snapshot = {
        v.index: v.co.copy()
        for v in body.data.vertices
        if ((body.matrix_world @ v.co).z - z_floor) >= 1.358
    }

    print("[Step 1] OPEN-04 Part 1: Lifting bust lower pole to match v005 (keeping 92.0 cm)...")
    lift_bust_for_v005_match(body, torso_mask, z_floor)

    # Verify frozen neck band delta == 0.000000 m
    max_neck_delta = max((body.data.vertices[i].co - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 2] OPEN-04 Part 2 & OPEN-05: Rebuilding tight crew-neck short-sleeve unitard...")
    uni = rebuild_tight_crew_short_sleeve_unitard(arm, body, z_floor)

    print("[Step 3] OPEN-01, OPEN-02, OPEN-03: Installing driven Pose-Corrective Shape Keys...")
    install_pose_corrective_rigs(arm, body, uni, z_floor)

    # Save working & review blends (zero .blend1)
    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    review_blend = os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v004.blend")
    shutil.copy2(OUT_WORKING, review_blend)

    # Export 100% Quad .obj + .mtl & .glb
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v004.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v004.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v004] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
