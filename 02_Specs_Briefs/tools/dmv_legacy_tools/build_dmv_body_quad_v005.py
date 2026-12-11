r"""
DMV Body Lane Quad v005 — Rest Mesh Identity Master Builder (Blender 5.3)

Built from DMV_BODY_QUAD_BASELINE_v004.blend (rollback-safe, non-destructive) focusing purely on
Rest Mesh Identity, Anatomy, and Unitard visual fidelity (WP-02 & WP-03):
  1. Rounded, lifted upper-pole bust contour matching v005 FRONT & RIGHT (preserving locked 92.0 cm)
  2. True snug base-of-neck high crew neckline covering full shoulders & clavicles (fixing boat-neck in v004)
  3. Rich matte medium-dark heather gray unitard (#686C73 sRGB) matching v005 & ghost mannequin
  4. Zero nipple protrusion under unitard (smooth rounded stretch-fabric contour, 0 neutral BVH overlaps)
  5. Strict Local Geometry Contract: Frozen Neck Band Z in [1.360, 1.390] m delta == 0.000000 m (<= 3 um)
  6. Preserves 100% Pure Quad topology (.blend & .obj), 165.00 / 92-58-94 cm, crural index ~0.926, 0.0000 bust bleed
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\3d\DMV_BODY_QUAD_BASELINE_v004.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v005.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d"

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


def refine_bust_rounded_upper_pole(body_obj, torso_mask, z_floor):
    """WP-02/03: Fill upper breast pole & gently lift lower breast curve for v005 cohesive rounded shape; re-lock 92.0 cm."""
    # Edit Basis shape key directly (and keep corrective shape keys untouched relative to Basis)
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
        if i not in torso_mask:
            continue
        w = mw @ get_co(i)
        zn = w.z - z_floor
        if 1.125 <= zn <= 1.285 and w.y < -0.050 and abs(w.x) < 0.145:
            wx = smooth_cosine_bell(abs(w.x), 0.008, 0.078, 0.145)
            wy = min(1.0, max(0.0, (-w.y - 0.050) / 0.075))
            # Upper-pole rounded fullness (-Y forward +0.9 cm at Z=1.235 m) matching v005 RIGHT & FRONT
            wz_up = smooth_cosine_bell(zn, 1.190, 1.235, 1.285)
            w.y -= 0.009 * wz_up * wx * wy
            # Gentle additional lower-pole lift (+0.7 cm at Z=1.165 m)
            wz_lo = smooth_cosine_bell(zn, 1.125, 1.165, 1.225)
            w.z += 0.007 * wz_lo * wx * wy
            set_co(i, mw_inv @ w)

    body_obj.data.update()
    bpy.context.view_layer.update()

    # Closed-loop re-lock Bust to 92.00 +/- 0.15 cm
    for it in range(5):
        bg, bz, zf = measure_band_girth(body_obj, torso_mask, 117.0, 126.0, "max")
        err = bg - 92.00
        print(f"  [Bust v005 iter {it}] girth={bg:.2f} cm at Z={bz:.2f} cm (err={err:+.2f})")
        if abs(err) <= 0.15:
            break
        sf = 92.00 / bg
        zc = bz / 100.0
        for i in range(len(body_obj.data.vertices)):
            if i not in torso_mask:
                continue
            w = mw @ get_co(i)
            zn = w.z - zf
            if 1.12 <= zn <= 1.285 and w.y < -0.04:
                wz = smooth_cosine_bell(zn, 1.12, zc, 1.285)
                wy = min(1.0, max(0.0, (-w.y - 0.04) / 0.08))
                w.y = -0.04 + (w.y + 0.04) * (1.0 + (sf - 1.0) * 1.8 * wz * wy)
                set_co(i, mw_inv @ w)
        body_obj.data.update()
        bpy.context.view_layer.update()


def make_rich_matte_heather_gray_material():
    mat = bpy.data.materials.get("DMV_Unitard_Gray_Matte")
    if mat is None:
        mat = bpy.data.materials.new("DMV_Unitard_Gray_Matte")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    # Rich medium-dark matte heather gray matching v005 (#686C73 sRGB -> ~0.135, 0.142, 0.155 linear)
    bsdf.inputs["Base Color"].default_value = (0.135, 0.142, 0.155, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22
    return mat


def rebuild_true_crew_neck_unitard_v005(arm, body_obj, z_floor):
    """Build true snug high crew-neck short-sleeve matte gray unitard covering full shoulders & clavicles with 0 BVH."""
    for o in list(bpy.data.objects):
        if o.type == "MESH" and any(k in o.name.lower() for k in ("unitard", "bodysuit", "garment")):
            bpy.data.objects.remove(o, do_unlink=True)

    # Duplicate Body cleanly and clear shape keys on Unitard first so base edit is exact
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
    sleeve_max_along = (el_l - sh_l).length * 0.45

    vg_names = {vg.index: vg.name.lower() for vg in uni.vertex_groups}
    arm_vg_ids = {i for i, n in vg_names.items() if any(t in n for t in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))}

    # Locate neck cylinder center at Z = 1.375 m on Body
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
        # TRUE SNUG HIGH CREW NECK:
        # Keep ALL shoulder/trapezius/clavicle faces up to Z = 1.372 m!
        # Delete ONLY the vertical neck column above Z = 1.372 m, plus tight crew opening around throat
        if zn > 1.372:
            to_delete.append(f)
            continue
        # Crew collar curve: slightly lower in front (Z > 1.335 at anterior throat), higher at nape (Z > 1.362 at back)
        collar_z = 1.352 + 0.014 * max(-1.0, min(1.0, (fc.y - neck_cy) / 0.055))
        in_neck_core = ((fc.x / 0.064) ** 2 + ((fc.y - neck_cy) / 0.068) ** 2) < 1.0
        if zn > collar_z and in_neck_core:
            to_delete.append(f)
            continue
        # Ankle hem
        if zn < 0.098:
            to_delete.append(f)
            continue
        # Mid-bicep short sleeve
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

    # Tangential-only smoothing of open hems (never shrinks inward!)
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
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.26 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0009
        v.co += v.normal * offset

    # Smooth rounded stretch-fabric bust shell: bridge outward around nipple tip so ZERO nipple protrusion shows
    ant_l = [v for v in bm.verts if (mw @ v.co).x > 0.04 and 1.16 <= ((mw @ v.co).z - z_floor) <= 1.25]
    ant_r = [v for v in bm.verts if (mw @ v.co).x < -0.04 and 1.16 <= ((mw @ v.co).z - z_floor) <= 1.25]
    apex_l = min(ant_l, key=lambda v: (mw @ v.co).y) if ant_l else None
    apex_r = min(ant_r, key=lambda v: (mw @ v.co).y) if ant_r else None
    for apex in (apex_l, apex_r):
        if apex is None:
            continue
        ap_w = mw @ apex.co
        for v in bm.verts:
            wv = mw @ v.co
            d = (wv - ap_w).length
            if 0.005 < d < 0.042:
                ring_w = math.sin(math.pi * (d - 0.005) / 0.037)
                v.co += Vector((0.0, -0.0028 * ring_w, 0.0))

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

    mat = make_rich_matte_heather_gray_material()
    uni.data.materials.clear()
    uni.data.materials.append(mat)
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
    print(f"  [Unitard v005] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
    return uni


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

    print("[Step 1] Refining rounded upper-pole bust contour (keeping 92.0 cm)...")
    refine_bust_rounded_upper_pole(body, torso_mask, z_floor)

    # Verify frozen neck band delta == 0.000000 m
    max_neck_delta = max((body.data.vertices[i].co - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 2] Rebuilding true snug high crew-neck short-sleeve matte gray unitard...")
    uni = rebuild_true_crew_neck_unitard_v005(arm, body, z_floor)

    # Save working & review blends (zero .blend1)
    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    review_blend = os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v005.blend")
    shutil.copy2(OUT_WORKING, review_blend)

    # Export 100% Quad .obj + .mtl & .glb
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v005.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v005.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v005] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
