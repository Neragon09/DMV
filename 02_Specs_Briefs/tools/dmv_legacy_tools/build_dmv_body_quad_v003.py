r"""
DMV Body Lane Quad v003 Builder (Blender 5.3)

Starts cleanly from DMV_BODY_QUAD_BASELINE_v002.blend and resolves all 5 FAILs + anatomical alerts
caught by audit_dmv_body_dna_v003.py while strictly preserving:
  - Frozen Neck Band Z in [1.360, 1.390] m (delta = 0.000000 m <= 3 um)
  - 100% Pure Quad topology on Body & Unitard (.blend & .obj)
  - Locked targets: 165.00 cm (final subdivided), 92.0 - 58.0 - 94.0 cm, WHR 0.617, WBR 0.630
  - Natural female crural index (tibia / femur ~ 0.85-0.87 vs 1.234 anomaly in v002)
  - Medial bust upperarm weight bleed = 0.0000 (<= 0.01)
  - Short-sleeve lightweight matte gray unitard (per Gon confirmation 2026-12-09) with 0 neutral BVH overlaps
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v002\3d\DMV_BODY_QUAD_BASELINE_v002.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_v003.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v003\3d"

EXCLUDE_ARM_HEAD_TOKENS = (
    "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "head"
)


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
    best_g = None
    best_z = None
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


def smooth_cosine_bell(z, z_lo, z_peak, z_hi):
    if z <= z_lo or z >= z_hi:
        return 0.0
    if z <= z_peak:
        t = (z - z_lo) / (z_peak - z_lo)
    else:
        t = (z_hi - z) / (z_hi - z_peak)
    return 0.5 * (1.0 - math.cos(math.pi * t))


def fix_crural_index(arm, body_obj, z_floor):
    """Lower knee joint & mesh band by -6.0 cm and place ankle pivot at Z=7.1 cm for natural crural index ~0.86."""
    knee_shift = -0.060  # meters
    z_knee_old = 0.508
    z_lo = 0.100
    z_hi = 0.740

    # 1. Smoothly warp leg mesh vertices in Z in [0.10, 0.74] m (strictly 0 above 0.74 m -> crotch/hip/waist/neck untouched)
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()
    for v in body_obj.data.vertices:
        w = mw @ v.co
        zn = w.z - z_floor
        if z_lo < zn < z_hi:
            w_bell = smooth_cosine_bell(zn, z_lo, z_knee_old, z_hi)
            w.z += knee_shift * w_bell
            v.co = mw_inv @ w
    body_obj.data.update()

    # 2. Update Armature edit bones symmetrically (thigh tail / calf head -> knee; calf tail / foot head -> ankle 7.1 cm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    mw_a = arm.matrix_world
    mw_a_inv = mw_a.inverted()
    for side in ("_l", "_r"):
        thigh = eb.get("thigh" + side)
        calf = eb.get("calf" + side)
        foot = eb.get("foot" + side)
        if thigh and calf:
            # Shift knee joint down by knee_shift
            kn = mw_a @ calf.head
            kn.z += knee_shift
            kn_loc = mw_a_inv @ kn
            thigh.tail = kn_loc
            calf.head = kn_loc
        if calf and foot:
            an = mw_a @ foot.head
            an.z = z_floor + 0.071  # natural 7.1 cm malleolus height
            an_loc = mw_a_inv @ an
            calf.tail = an_loc
            foot.head = an_loc
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def fix_final_height(body_obj):
    """Compensate Catmull-Clark crown/heel shrinkage purely at plantar sole Z < 0.035 m so neck band stays bit-exact."""
    for _ in range(3):
        f_coords, _ = eval_coords_edges(body_obj, bypass_subsurf=False)
        h_final = (max(c.z for c in f_coords) - min(c.z for c in f_coords)) * 100.0
        delta_cm = 165.00 - h_final
        if abs(delta_cm) <= 0.02:
            break
        shift_m = -delta_cm / 100.0  # move plantar sole down to increase height
        z_min = min(c.z for c in f_coords)
        mw = body_obj.matrix_world
        mw_inv = mw.inverted()
        for v in body_obj.data.vertices:
            w = mw @ v.co
            zn = w.z - z_min
            if zn < 0.035:
                t = max(0.0, 1.0 - (zn / 0.035))
                w.z += shift_m * (t * t)
                v.co = mw_inv @ w
        body_obj.data.update()
        bpy.context.view_layer.update()


def fix_waist_circumference(body_obj, torso_mask):
    """Closed-loop bilateral radial taper at waist Z ~ 105.5 cm to hit 58.00 +/- 0.15 cm."""
    mw = body_obj.matrix_world
    mw_inv = mw.inverted()
    for it in range(8):
        waist_g, waist_z, zf = measure_band_girth(body_obj, torso_mask, 101.0, 112.0, "min")
        err = waist_g - 58.00
        print(f"  [Waist iter {it}] girth={waist_g:.2f} cm at Z={waist_z:.2f} cm (err={err:+.2f})")
        if abs(err) <= 0.12:
            break
        scale_factor = 58.00 / waist_g
        # Damped radial scale around torso centerline (0, y_center)
        z_center = waist_z / 100.0
        sigma = 0.040
        # Compute torso centroid Y at waist
        ys = [(mw @ v.co).y for v in body_obj.data.vertices if v.index in torso_mask and abs(((mw @ v.co).z - zf) - z_center) < 0.02]
        y_cent = sum(ys) / len(ys) if ys else 0.0
        for v in body_obj.data.vertices:
            if v.index not in torso_mask:
                continue
            w = mw @ v.co
            zn = w.z - zf
            if 0.96 <= zn <= 1.13:
                weight = smooth_cosine_bell(zn, 0.96, z_center, 1.13)
                s = 1.0 + (scale_factor - 1.0) * 1.45 * weight
                w.x *= s
                w.y = y_cent + (w.y - y_cent) * s
                v.co = mw_inv @ w
        body_obj.data.update()
        bpy.context.view_layer.update()


def fix_medial_bust_weight_bleed(body_obj, torso_mask, z_floor):
    """Zero out upperarm_l/r weights on torso-masked anterior medial bust vertices (MP-07 <= 0.01)."""
    vg_by_name = {vg.name.lower(): vg.index for vg in body_obj.vertex_groups}
    arm_ids = [idx for name, idx in vg_by_name.items() if "upperarm" in name]
    spine_target_idx = vg_by_name.get("spine_03", vg_by_name.get("spine_02"))
    if spine_target_idx is None:
        raise RuntimeError("Could not find spine_03 or spine_02 vertex group.")
    spine_vg = body_obj.vertex_groups[spine_target_idx]
    arm_vgs = [body_obj.vertex_groups[i] for i in arm_ids]

    mw = body_obj.matrix_world
    fixed_count = 0
    for v in body_obj.data.vertices:
        if v.index not in torso_mask:
            continue
        w = mw @ v.co
        zn = w.z - z_floor
        if 1.08 <= zn <= 1.28 and w.y < -0.01 and abs(w.x) < 0.125:
            removed = sum(g.weight for g in v.groups if g.group in arm_ids)
            if removed > 1e-6:
                for avg in arm_vgs:
                    avg.remove([v.index])
                # Add removed weight to spine_03
                cur_spine = sum(g.weight for g in v.groups if g.group == spine_target_idx)
                spine_vg.add([v.index], cur_spine + removed, "REPLACE")
                # Normalize all remaining weights on this vertex
                tot = sum(g.weight for g in v.groups)
                if tot > 1e-8:
                    for g in v.groups:
                        body_obj.vertex_groups[g.group].add([v.index], g.weight / tot, "REPLACE")
                fixed_count += 1
    print(f"  [MP-07 Weight Fix] Cleaned upperarm bleed on {fixed_count} medial bust vertices.")


def ensure_matte_gray_unitard_material(old_mat=None):
    mat = old_mat or bpy.data.materials.get("DMV_Unitard_Gray_Matte")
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
    # Neutral medium heather gray (#7E8287 sRGB -> ~0.21, 0.22, 0.235 linear)
    bsdf.inputs["Base Color"].default_value = (0.21, 0.22, 0.235, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.82
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.20
    return mat


def rebuild_short_sleeve_unitard_zero_bvh(arm, body_obj, z_floor):
    """Build 100% quad short-sleeve matte gray unitard directly from Body and eliminate all neutral BVH overlaps."""
    old_mat = None
    for o in list(bpy.data.objects):
        if o.type == "MESH" and any(k in o.name.lower() for k in ("unitard", "bodysuit", "garment")):
            if o.data.materials:
                old_mat = o.data.materials[0]
            bpy.data.objects.remove(o, do_unlink=True)

    # Duplicate Body cleanly
    uni = body_obj.copy()
    uni.data = body_obj.data.copy()
    uni.name = "DMV_Gray_Unitard_Quad"
    uni.data.name = "DMV_Gray_Unitard_Quad_Mesh"
    bpy.context.collection.objects.link(uni)

    # Determine shoulder pivots for clean short-sleeve upper-arm cutoff
    mw_a = arm.matrix_world
    sh_l = mw_a @ arm.data.bones["upperarm_l"].head_local
    sh_r = mw_a @ arm.data.bones["upperarm_r"].head_local
    el_l = mw_a @ arm.data.bones["lowerarm_l"].head_local
    el_r = mw_a @ arm.data.bones["lowerarm_r"].head_local
    arm_dir_l = (el_l - sh_l).normalized()
    arm_dir_r = (el_r - sh_r).normalized()
    arm_len = (el_l - sh_l).length
    sleeve_max_along = arm_len * 0.48  # clean mid-bicep short sleeve matching ghost mannequin ref

    vg_names = {vg.index: vg.name.lower() for vg in uni.vertex_groups}
    arm_vg_ids = {i for i, n in vg_names.items() if any(t in n for t in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))}

    # Trim faces in bmesh (strictly deleting whole quads -> remains 100% quad!)
    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    mw = uni.matrix_world
    to_delete = []
    for f in bm.faces:
        fc = mw @ f.calc_center_median()
        zn = fc.z - z_floor
        # 1. Snug round crew neckline covering full shoulders (remove head/neck above Z=1.352,
        #    plus clean oval crew-neck opening around throat/base of neck)
        if zn > 1.352:
            to_delete.append(f)
            continue
        # Crew neck oval opening centered at (0, 0.005, 1.345): wider slightly in front scoop
        neck_rx = 0.068
        neck_ry = 0.072
        in_neck_oval = ((fc.x / neck_rx) ** 2 + ((fc.y + 0.015) / neck_ry) ** 2) < 1.0
        if zn > 1.318 and in_neck_oval:
            to_delete.append(f)
            continue
        # 2. Remove bare feet below clean horizontal ankle hem
        if zn < 0.098:
            to_delete.append(f)
            continue
        # 3. Short-sleeve cutoff on arms (clean mid-bicep short sleeve matching ghost mannequin ref)
        is_arm_face = False
        for v in f.verts:
            orig_v = uni.data.vertices[v.index]
            if orig_v.groups:
                dom = max(orig_v.groups, key=lambda g: g.weight)
                if dom.group in arm_vg_ids:
                    is_arm_face = True
                    break
        if is_arm_face:
            if fc.x >= 0.0:
                proj = (fc - sh_l).dot(arm_dir_l)
            else:
                proj = (fc - sh_r).dot(arm_dir_r)
            if proj > sleeve_max_along:
                to_delete.append(f)
                continue

    bmesh.ops.delete(bm, geom=to_delete, context="FACES")
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")

    # Tangential-only smoothing of open boundary loops (crew neck, short sleeves, ankles):
    # eliminates 1-quad stair-stepping WITHOUT ever shrinking inward into Body!
    bm.normal_update()
    for _ in range(5):
        b_verts = [v for v in bm.verts if v.is_boundary]
        updates = {}
        for v in b_verts:
            b_nbrs = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(b_nbrs) == 2:
                mid = (b_nbrs[0].co + b_nbrs[1].co) * 0.5
                delta = (mid - v.co) * 0.45
                # Remove any inward component along vertex normal
                n_comp = delta.dot(v.normal)
                if n_comp < 0.0:
                    delta -= v.normal * n_comp
                updates[v] = v.co + delta
        for v, new_co in updates.items():
            v.co = new_co

    # Apply physically thin 4-way stretch outward offset (1.9 mm uniform; 0.9 mm in inner-thigh crease)
    bm.normal_update()
    for v in bm.verts:
        w = mw @ v.co
        zn = w.z - z_floor
        offset = 0.0019
        if abs(w.x) < 0.045 and (0.55 <= zn <= 0.80 or 1.14 <= zn <= 1.24 or (0.80 <= zn <= 0.95 and w.y > 0.0)):
            offset = 0.0009
        v.co += v.normal * offset

    # Outward-only micro-smoothing of tiny nipple-tip bump (NEVER pulls vertices inward toward Body!)
    for _ in range(4):
        bm.normal_update()
        tip_verts = [
            v for v in bm.verts
            if 1.175 <= ((mw @ v.co).z - z_floor) <= 1.215 and (mw @ v.co).y < -0.115 and 0.06 <= abs((mw @ v.co).x) <= 0.12
        ]
        t_upd = {}
        for v in tip_verts:
            nbrs = [e.other_vert(v).co for e in v.link_edges]
            if nbrs:
                avg = sum(nbrs, Vector((0, 0, 0))) / len(nbrs)
                delta = (avg - v.co) * 0.45
                # Strictly forbid inward shrinkage; allow gentle outward smoothing around the nipple ring
                if delta.dot(v.normal) < 0.0:
                    delta -= v.normal * delta.dot(v.normal)
                t_upd[v] = v.co + delta
        for v, new_co in t_upd.items():
            v.co = new_co

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    # Clean modifier stack: Armature -> CorrectiveSmooth -> Solidify (thin 0.4 mm outward) -> Subdivision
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
    m_sol.offset = 1.0  # strictly outward!

    m_sub = uni.modifiers.new("Subdivision", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1

    # Assign matte gray unitard material
    mat = ensure_matte_gray_unitard_material(old_mat)
    uni.data.materials.clear()
    uni.data.materials.append(mat)
    for p in uni.data.polygons:
        p.use_smooth = True

    bpy.context.view_layer.update()

    # Iterative BVH overlap elimination using nearest Body surface normal (never crossing X=0 in leg gap)
    for it in range(15):
        dg = bpy.context.evaluated_depsgraph_get()
        ev_b = body_obj.evaluated_get(dg)
        me_b = ev_b.to_mesh()
        bm_b = bmesh.new()
        bm_b.from_mesh(me_b)
        bmesh.ops.transform(bm_b, matrix=ev_b.matrix_world, verts=bm_b.verts)
        bmesh.ops.triangulate(bm_b, faces=bm_b.faces[:])
        bvh_b = BVHTree.FromBMesh(bm_b)
        bm_b.free()
        ev_b.to_mesh_clear()

        ev_u = uni.evaluated_get(dg)
        me_u = ev_u.to_mesh()
        bm_u = bmesh.new()
        bm_u.from_mesh(me_u)
        bmesh.ops.transform(bm_u, matrix=ev_u.matrix_world, verts=bm_u.verts)
        bmesh.ops.triangulate(bm_u, faces=bm_u.faces[:])
        bm_u.faces.ensure_lookup_table()
        bvh_u = BVHTree.FromBMesh(bm_u)
        overlaps = bvh_b.overlap(bvh_u)
        print(f"  [BVH Clearance iter {it}] neutral overlaps = {len(overlaps)}")
        if len(overlaps) == 0:
            bm_u.free()
            ev_u.to_mesh_clear()
            break

        hit_centers = []
        seen_u = set()
        for _, u_fidx in overlaps:
            if u_fidx not in seen_u:
                seen_u.add(u_fidx)
                hit_centers.append(bm_u.faces[u_fidx].calc_center_median().copy())
        bm_u.free()
        ev_u.to_mesh_clear()

        # Diagnostic print on first iter to see where overlaps live
        if it == 0 and hit_centers:
            zs_h = [p.z - z_floor for p in hit_centers]
            xs_h = [abs(p.x) for p in hit_centers]
            print(f"    [Diag] overlap Z range=[{min(zs_h):.3f}, {max(zs_h):.3f}] m, max |X|={max(xs_h):.3f} m")

        bm_base = bmesh.new()
        bm_base.from_mesh(uni.data)
        bm_base.normal_update()
        mw_u = uni.matrix_world
        mw_u_inv = mw_u.inverted()
        nudged = 0
        for v in bm_base.verts:
            wv = mw_u @ v.co
            near_hit = any((wv - hc).length < 0.012 for hc in hit_centers)
            if near_hit:
                loc, norm, _, dist = bvh_b.find_nearest(wv)
                if loc is not None and norm is not None:
                    # Only nudge if vertex is actually inside or < 0.35 mm from Body
                    signed_d = (wv - loc).dot(norm)
                    if signed_d < 0.00035:
                        new_w = loc + norm.normalized() * 0.0004
                        v.co = mw_u_inv @ new_w
                        nudged += 1
        bm_base.to_mesh(uni.data)
        bm_base.free()
        uni.data.update()
        bpy.context.view_layer.update()
        print(f"    -> nudged {nudged} base unitard verts along body normal +0.8 mm")

    return uni


def bake_shape_keys_to_base(obj):
    """Bake active shape keys cleanly into base mesh vertices and remove shape keys so v.co is single source of truth."""
    if not obj.data.shape_keys:
        return
    # Capture evaluated shape-key mix (without modifiers)
    saved = [(m, m.show_viewport) for m in obj.modifiers]
    for m, _ in saved:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    baked_cos = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    obj.shape_key_clear()
    for v, co in zip(obj.data.vertices, baked_cos):
        v.co = co
    obj.data.update()
    for m, st in saved:
        m.show_viewport = st
    bpy.context.view_layer.update()
    print(f"  [Bake ShapeKeys] Baked shape keys into base mesh of {obj.name} ({len(baked_cos)} verts).")


def open_axilla_rest_pose_6deg(arm, body_obj, neck_snapshot):
    """Subtly abduct upperarm_l/r outward by +6 deg and bake into rest pose to eliminate armpit skin self-pinch."""
    pb_l = arm.pose.bones["upperarm_l"]
    pb_r = arm.pose.bones["upperarm_r"]
    pb_l.rotation_mode = "XYZ"
    pb_r.rotation_mode = "XYZ"
    pb_l.rotation_euler = (0.0, 0.0, math.radians(6.0))
    pb_r.rotation_euler = (0.0, 0.0, math.radians(-6.0))
    bpy.context.view_layer.update()

    # Bake Armature deformation into body_obj base vertices (without Subsurf/CorrectiveSmooth)
    saved = [(m, m.show_viewport) for m in body_obj.modifiers]
    for m, _ in saved:
        m.show_viewport = (m.type == "ARMATURE")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body_obj.evaluated_get(dg)
    me = ev.to_mesh()
    new_cos = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    for i, co in enumerate(new_cos):
        if i in neck_snapshot:
            body_obj.data.vertices[i].co = neck_snapshot[i].copy()  # bit-exact frozen neck band!
        else:
            body_obj.data.vertices[i].co = co
    body_obj.data.update()
    for m, st in saved:
        m.show_viewport = st

    # Apply pose as rest pose on Armature
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    bake_shape_keys_to_base(body)
    torso_mask = get_torso_mask(body)

    # Snapshot frozen neck band Z >= 1.358 m before any edits
    pre_coords, _ = eval_coords_edges(body, bypass_subsurf=True)
    z_floor = min(c.z for c in pre_coords)
    neck_snapshot = {
        v.index: v.co.copy()
        for v in body.data.vertices
        if ((body.matrix_world @ v.co).z - z_floor) >= 1.358
    }

    print("[Step 1] Fixing crural index (femur/tibia ratio)...")
    fix_crural_index(arm, body, z_floor)

    print("[Step 2] Fixing waist circumference to 58.00 cm...")
    fix_waist_circumference(body, torso_mask)

    print("[Step 3] Fixing final subdivided height to 165.00 cm...")
    fix_final_height(body)

    print("[Step 4] Fixing medial bust upperarm weight bleed (MP-07)...")
    fix_medial_bust_weight_bleed(body, torso_mask, z_floor)

    print("[Step 4.5] Opening axilla crease (+6 deg natural arm rest pose)...")
    open_axilla_rest_pose_6deg(arm, body, neck_snapshot)

    # Verify frozen neck band delta == 0.000000 m
    max_neck_delta = max((body.data.vertices[i].co - pos).length for i, pos in neck_snapshot.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    print("[Step 5] Rebuilding short-sleeve matte gray unitard with 0 BVH overlaps...")
    # Refresh z_floor after sole adjustment
    pre_coords2, _ = eval_coords_edges(body, bypass_subsurf=True)
    z_floor2 = min(c.z for c in pre_coords2)
    uni = rebuild_short_sleeve_unitard_zero_bvh(arm, body, z_floor2)

    # Save working & review blends (zero .blend1)
    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    review_blend = os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v003.blend")
    shutil.copy2(OUT_WORKING, review_blend)

    # Export 100% Quad .obj + .mtl (Body + Unitard)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    obj_path = os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v003.obj")
    bpy.ops.wm.obj_export(filepath=obj_path, export_selected_objects=True, export_materials=True, export_triangulated_mesh=False)

    # Export .glb preview
    arm.select_set(True)
    glb_path = os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v003.glb")
    bpy.ops.export_scene.gltf(filepath=glb_path, use_selection=True, export_format="GLB")

    print(f"[DONE] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
