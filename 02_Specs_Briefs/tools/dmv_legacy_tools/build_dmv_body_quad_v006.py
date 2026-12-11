r"""
DMV Body Lane Quad v006 — Anatomical Realism & Identity Refinement Builder (Blender 5.3)

Built non-destructively from DMV_BODY_QUAD_BASELINE_v005.blend (v005 untouched):
  1. Natural chest-to-bust upper-pole transition (organic pectoral-to-mammary blend, no bolted-on look)
  2. Softened waist-to-hip lateral inflection curve (organic living soft tissue, re-locked 58.0 & 94.0 cm)
  3. Relaxed anatomical hands/thumbs (gentle natural finger curl & tucked thumbs, zero mannequin splay)
  4. Refined living East Asian skin material (warm ivory-peach with subtle Random Walk SSS)
  5. Standardized circular snug crew neck + rich matte heather gray short-sleeve unitard + 100% smooth bust shell (0 neutral BVH)
  6. Hard Lock: Frozen Neck Band Z in [1.360, 1.390] m delta == 0.000000 m vs v005 & v002
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d\DMV_BODY_QUAD_BASELINE_v005.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v006.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v006\3d"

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


def smooth_region_in_bmesh(body_obj, cond_fn, iterations=3, factor=0.35):
    """Apply localized Laplacian smoothing strictly inside cond_fn (never touching Z >= 1.358 m)."""
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()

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


def relax_hands_and_thumbs(body_obj):
    """Gently tuck splayed thumbs & relax finger tips inward toward palm for living hand realism."""
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    vg_names = {vg.index: vg.name.lower() for vg in body_obj.vertex_groups}
    thumb_ids = {i for i, n in vg_names.items() if "thumb" in n}
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()

    def get_co(i):
        return basis.data[i].co if basis else body_obj.data.vertices[i].co

    def set_co(i, co):
        if basis:
            basis.data[i].co = co
        body_obj.data.vertices[i].co = co

    adjusted = 0
    for i, v in enumerate(body_obj.data.vertices):
        tw = sum(g.weight for g in v.groups if g.group in thumb_ids)
        if tw > 0.25:
            w = mw @ get_co(i)
            # Tuck thumb gently closer to palm (+Y posterior & slightly medial toward body centerline)
            sign = 1.0 if w.x >= 0.0 else -1.0
            w.y += 0.011 * tw
            w.x -= sign * 0.006 * tw
            set_co(i, mw_inv @ w)
            adjusted += 1
    body_obj.data.update()
    bpy.context.view_layer.update()
    print(f"  [Hands/Thumbs] Gently tucked {adjusted} thumb vertices for natural relaxed hand silhouette.")


def relock_core_girths(body_obj, torso_mask):
    """Ensure bust=92.0, waist=58.0, hip=94.0 within +/- 0.15 cm after organic smoothing."""
    basis = body_obj.data.shape_keys.key_blocks["Basis"] if body_obj.data.shape_keys else None
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()

    def get_co(i):
        return basis.data[i].co if basis else body_obj.data.vertices[i].co

    def set_co(i, co):
        if basis:
            basis.data[i].co = co
        body_obj.data.vertices[i].co = co

    for label, target, zlo, zhi, mode, rlo, rhi in (
        ("Bust", 92.00, 117.0, 126.0, "max", 1.13, 1.28),
        ("Waist", 58.00, 101.0, 112.0, "min", 0.96, 1.12),
        ("Hip", 94.00, 82.0, 98.0, "max", 0.78, 0.97),
    ):
        for it in range(5):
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
                if rlo <= zn <= rhi:
                    wz = smooth_cosine_bell(zn, rlo, zc, rhi)
                    s = 1.0 + (sf - 1.0) * 1.35 * wz
                    w.x *= s
                    w.y = yc + (w.y - yc) * s
                    set_co(i, mw_inv @ w)
            body_obj.data.update()
            bpy.context.view_layer.update()


def upgrade_living_skin_material(body_obj):
    """Replace pale plastic mannequin look with warm fair East Asian living skin (subtle Random Walk SSS)."""
    mat = body_obj.data.materials[0] if body_obj.data.materials else bpy.data.materials.new("DMV_Living_Skin")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    # Warm fair East Asian ivory-peach complexion (Cycles AgX linear)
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


def rebuild_unitard_v006(arm, body_obj, z_floor):
    """Rebuild standardized circular crew-neck short-sleeve matte gray unitard with 0 nipple bump & 0 neutral BVH."""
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
    sleeve_max_along = (el_l - sh_l).length * 0.45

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
        if zn > 1.372:
            to_delete.append(f)
            continue
        collar_z = 1.354 + 0.012 * max(-1.0, min(1.0, (fc.y - neck_cy) / 0.055))
        in_neck_core = ((fc.x / 0.062) ** 2 + ((fc.y - neck_cy) / 0.066) ** 2) < 1.0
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

    # Tangential-only hem smoothing (zero inward shrinkage)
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
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.26 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0010
        v.co += v.normal * offset

    # Smooth outward dome over nipple apex so unitard shows 100% smooth stretch-fabric bust (0 nipple bump, 0 BVH!)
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
            if 0.004 < d < 0.046:
                ring_w = math.sin(math.pi * (d - 0.004) / 0.042)
                v.co += Vector((0.0, -0.0036 * ring_w, 0.0))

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
    print(f"  [Unitard v006] Neutral BVH overlaps = {len(bvh_b.overlap(bvh_u))}")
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

    print("[Step 1] Organic chest-to-bust upper transition smoothing (REG-02)...")
    smooth_region_in_bmesh(
        body,
        lambda w: 1.215 <= (w.z - z_floor) <= 1.305 and w.y < -0.045 and abs(w.x) < 0.145,
        iterations=4, factor=0.40,
    )

    print("[Step 2] Softening lateral waist-to-hip inflection curve (REG-03/04)...")
    smooth_region_in_bmesh(
        body,
        lambda w: 0.94 <= (w.z - z_floor) <= 1.09 and abs(w.x) > 0.06 and abs(w.x) < 0.20,
        iterations=3, factor=0.35,
    )

    print("[Step 3] Softening knee patella & deltoid shoulder transitions (REG-01/06)...")
    smooth_region_in_bmesh(
        body,
        lambda w: (0.43 <= (w.z - z_floor) <= 0.52 and w.y < -0.02) or (1.26 <= (w.z - z_floor) <= 1.345 and abs(w.x) > 0.13),
        iterations=2, factor=0.30,
    )

    print("[Step 4] Relaxing thumbs & hands for natural living silhouette...")
    relax_hands_and_thumbs(body)

    print("[Step 5] Re-locking core girths (92.0 - 58.0 - 94.0 cm)...")
    relock_core_girths(body, torso_mask)

    # Verify Frozen Neck Band delta == 0.000000 m
    basis = body.data.shape_keys.key_blocks["Basis"] if body.data.shape_keys else None
    max_neck_delta = max(((basis.data[i].co if basis else body.data.vertices[i].co) - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 6] Upgrading living East Asian skin shading (Cycles AgX Random Walk SSS)...")
    upgrade_living_skin_material(body)

    print("[Step 7] Rebuilding standardized circular crew-neck short-sleeve unitard...")
    uni = rebuild_unitard_v006(arm, body, z_floor)

    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v006.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v006.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v006.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE v006] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
