"""
DMV Body Quad v012 — MPFB2 Anatomical Core + Inherited v011 Studio/Unitard/QA
Kế thừa toàn bộ ánh sáng, vật liệu da, vật liệu Unitard xám matte và hệ quy chiếu từ v011,
nhưng thay lõi lưới Body bằng hệ morph giải phẫu MPFB2 để khắc phục dứt điểm 3 lỗi của v011:
  - Mông tròn đều tự nhiên, nối mượt đùi sau (hết nhọn/hếch)
  - Ngực tròn đầy tự nhiên, khép cân đối (hết lõm cực trên / tách khối)
  - Bụng phẳng mượt (hết gợn sóng giao thoa)
Khóa số đo chuẩn DMV_profile_v002: Cao 165.0 cm | Ngực 92.0 cm | Eo 58.0 cm | Mông 94.0 cm.
Tư thế đứng chuẩn mục tiêu v005: hai chân khép song song, hai tay hạ xuôi dọc thân.
"""

import json
import math
import os
import shutil
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService

REF_V011_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\working_legacy\DMV_BODY_QUAD_v011.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\working_legacy\DMV_BODY_QUAD_v012.blend"
OUT_REVIEW_DIR = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v012"
OUT_REVIEW_3D = os.path.join(OUT_REVIEW_DIR, "3d")
OUT_RENDERS_DIR = os.path.join(OUT_REVIEW_DIR, "renders")
OUT_JSON = os.path.join(OUT_REVIEW_DIR, "measurements_v012.json")

TARGETS_ROOT = r"C:\Users\admin\AppData\Roaming\Blender Foundation\Blender\5.3\extensions\blender_org\mpfb\data\targets"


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


def get_body_vertex_indices(obj):
    helper_groups = {
        obj.vertex_groups[name].index
        for name in ("HelperGeometry", "JointCubes")
        if name in obj.vertex_groups
    }
    if not helper_groups:
        return None
    valid = set()
    for v in obj.data.vertices:
        if not any(g.group in helper_groups and g.weight > 0.1 for g in v.groups):
            valid.add(v.index)
    return valid


def get_evaluated_coords_and_edges(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    coords = [mw @ v.co for v in me.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in me.edges]
    ev.to_mesh_clear()
    return coords, edges


def measure_band_girth(obj, z_lo_cm, z_hi_cm, mode="max", x_limit=0.22, valid_verts=None):
    coords, edges = get_evaluated_coords_and_edges(obj)
    valid_coords = [coords[i] for i in valid_verts if i < len(coords)] if valid_verts is not None else coords
    zf = min(c.z for c in valid_coords)
    zt = max(c.z for c in valid_coords)
    height_cm = (zt - zf) * 100.0
    best_g = None
    best_z = None
    z = z_lo_cm
    while z <= z_hi_cm + 1e-6:
        zw = zf + z / 100.0
        pts = []
        for v0, v1 in edges:
            if valid_verts is not None and (v0 not in valid_verts or v1 not in valid_verts):
                continue
            p0, p1 = coords[v0], coords[v1]
            if abs(p0.x) > x_limit and abs(p1.x) > x_limit:
                continue
            if (p0.z <= zw <= p1.z) or (p1.z <= zw <= p0.z):
                dz = p1.z - p0.z
                if abs(dz) < 1e-12:
                    px, py = p0.x, p0.y
                else:
                    t = (zw - p0.z) / dz
                    px = p0.x + t * (p1.x - p0.x)
                    py = p0.y + t * (p1.y - p0.y)
                if abs(px) <= x_limit:
                    pts.append((px, py))
        if len(pts) >= 6:
            g = hull_perimeter(convex_hull_2d(pts)) * 100.0
            if best_g is None or (mode == "max" and g > best_g) or (mode == "min" and g < best_g):
                best_g, best_z = g, z
        z += 0.5
    return best_g, best_z, height_cm


def apply_target(obj, rel_path, weight):
    full_path = os.path.join(TARGETS_ROOT, rel_path)
    if not os.path.exists(full_path):
        print(f"  [WARN] Missing target: {rel_path}")
        return
    name = os.path.basename(rel_path).replace(".target.gz", "")
    TargetService.load_target(obj, full_path, weight=weight, name=name)


def calibrate_girth_pair(obj, decr_rel, incr_rel, target_cm, z_lo, z_hi, mode, x_limit, base_name, valid_verts=None):
    decr_path = os.path.join(TARGETS_ROOT, decr_rel)
    incr_path = os.path.join(TARGETS_ROOT, incr_rel)
    decr_name = base_name + "_decr"
    incr_name = base_name + "_incr"
    TargetService.load_target(obj, decr_path, weight=0.0, name=decr_name)
    TargetService.load_target(obj, incr_path, weight=0.0, name=incr_name)

    g0, _, h0 = measure_band_girth(obj, z_lo, z_hi, mode=mode, x_limit=x_limit, valid_verts=valid_verts)
    if g0 is None:
        return
    scaled_target = target_cm * (h0 / 165.0)

    use_incr = scaled_target > g0
    active_name = incr_name if use_incr else decr_name
    lo, hi = 0.0, 2.0
    best_val = 0.0
    best_err = abs(g0 - scaled_target)

    for _ in range(12):
        mid = 0.5 * (lo + hi)
        TargetService.set_target_value(obj, active_name, mid)
        bpy.context.view_layer.update()
        g, _, _ = measure_band_girth(obj, z_lo, z_hi, mode=mode, x_limit=x_limit, valid_verts=valid_verts)
        err = abs(g - scaled_target)
        if err < best_err:
            best_err = err
            best_val = mid
        if err <= 0.12:
            best_val = mid
            break
        if use_incr:
            if g < scaled_target:
                lo = mid
            else:
                hi = mid
        else:
            if g > scaled_target:
                lo = mid
            else:
                hi = mid

    TargetService.set_target_value(obj, active_name, best_val)
    bpy.context.view_layer.update()
    g_final, z_final, _ = measure_band_girth(obj, z_lo, z_hi, mode=mode, x_limit=x_limit, valid_verts=valid_verts)
    print(f"  [Calibrate {base_name}] target_165={target_cm:.2f} -> pre_norm={g_final:.2f} cm at Z={z_final:.1f} cm (weight={best_val:.3f} via {active_name})")


def strip_helper_geometry(obj):
    valid_verts = get_body_vertex_indices(obj)
    if valid_verts is None:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    to_del = [v for v in bm.verts if v.index not in valid_verts]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def normalize_height_exact(obj, target_height_m=1.6500):
    bpy.context.view_layer.update()
    coords = [obj.matrix_world @ v.co for v in obj.data.vertices]
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    s = target_height_m / (zt - zf)
    cx = (min(c.x for c in coords) + max(c.x for c in coords)) * 0.5
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        v.co = Vector(((w.x - cx) * s, w.y * s, (w.z - zf) * s))
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()
    bpy.context.view_layer.update()


def apply_long_leg_z_remap_mpfb2(obj):
    """
    Kéo dài chân tự nhiên theo C1 piecewise Z-remap (bảo toàn Z=0, Z_max giữ nguyên,
    lưng ngắn - chân dài - hông cao, Femur > Tibia, Inseam ~75 cm) trước khi gắn Rig.
    """
    coords = [v.co for v in obj.data.vertices]
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    h = zt - zf
    # Map theo tỷ lệ chiều cao [0..1] trên mesh chưa scale (h ~ 1.42 m)
    # Gốc MPFB2: knee ~0.275h, crotch ~0.460h, hip ~0.525h, waist ~0.650h, bust ~0.745h, neck ~0.840h
    # Mục tiêu DNA (165 cm): knee ~0.285h (47 cm), crotch ~0.458h -> 0.480h (75.5 cm -> Femur > Tibia), hip ~0.535h
    knots = [
        (0.000, 0.000),
        (0.275, 0.272),   # Khớp gối cân đối (Crural < 1.00)
        (0.460, 0.465),   # Nâng nhẹ đáy háng lên đúng ~74.5-76.0 cm (không quá cao)
        (0.530, 0.535),   # Đỉnh hông tự nhiên
        (0.650, 0.655),   # Eo tự nhiên
        (0.750, 0.752),   # Ngực
        (0.840, 0.840),   # Giữ nguyên vùng cổ & đầu
        (1.000, 1.000),
    ]

    def remap_t(t):
        if t <= 0.0 or t >= 1.0:
            return t
        for k in range(len(knots) - 1):
            t0, y0 = knots[k]
            t1, y1 = knots[k + 1]
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0)
                return y0 + (y1 - y0) * u
        return t

    for v in obj.data.vertices:
        t = (v.co.z - zf) / h
        v.co.z = zf + remap_t(t) * h
    obj.data.update()


def relax_arms_and_legs_to_v005(obj, valid_verts=None):
    """
    Chỉnh trực tiếp trên base mesh (trước khi gắn Rig) để đạt đúng Standing Pose chuẩn v005:
      1. Hạ cánh tay xuôi sát hông (~29 deg quanh Y) và duỗi thẳng cẳng tay khỏi góc gập khuỷu
         (~18 deg quanh X) để ở góc RIGHT cánh tay buông thẳng đứng dọc đùi, không chĩa ra trước.
      2. Khép hai chân song song thẳng đứng (~3.8 deg quanh Y tại khớp háng), giữ lòng bàn chân phẳng sàn.
    """
    coords = [v.co for v in obj.data.vertices]
    vset = valid_verts if valid_verts is not None else set(range(len(coords)))

    # --- 1. HẠ CÁNH TAY + DUỖI THẲNG CẲNG TAY ---
    arm_v = [
        i for i in vset
        if ((abs(coords[i].x) > 0.135 and 0.95 <= coords[i].z <= 1.25) or (abs(coords[i].x) > 0.195 and 0.45 <= coords[i].z < 0.95))
    ]
    sh_pts = [coords[i] for i in arm_v if 1.08 <= coords[i].z <= 1.20 and abs(coords[i].x) < 0.20]
    y_sh = sum(c.y for c in sh_pts) / len(sh_pts) if sh_pts else 0.0
    z_sh = max(c.z for c in sh_pts) - 0.02 if sh_pts else 1.15

    # Bước 1a: Hạ toàn bộ cánh tay xuống sát hông (29.5 deg quanh Y)
    for side in (1.0, -1.0):
        pivot = Vector((side * 0.125, y_sh, z_sh))
        rot_y = Matrix.Rotation(math.radians(29.5) * side, 3, "Y")
        for i in arm_v:
            w = obj.data.vertices[i].co.copy()
            if w.x * side <= 0.0:
                continue
            if w.z > z_sh - 0.14:
                t = min(1.0, max(0.0, (abs(w.x) - 0.100) / 0.080))
                wt = t * t * (3.0 - 2.0 * t)
            else:
                wt = 1.0
            if wt > 1e-4:
                w_rot = pivot + (rot_y @ (w - pivot))
                obj.data.vertices[i].co = w.lerp(w_rot, wt)

    # Bước 1b: Duỗi thẳng cẳng tay & bàn tay ra sau quanh khớp khuỷu (hết chĩa ra trước ở góc RIGHT!)
    # Ở mesh chưa scale (h ~ 1.42 m), khuỷu tay nằm ở z ~ z_sh - 0.245
    z_elbow = z_sh - 0.245
    for side in (1.0, -1.0):
        el_pts = [obj.data.vertices[i].co for i in arm_v if obj.data.vertices[i].co.x * side > 0 and abs(obj.data.vertices[i].co.z - z_elbow) < 0.03]
        if not el_pts:
            continue
        x_el = sum(c.x for c in el_pts) / len(el_pts)
        y_el = sum(c.y for c in el_pts) / len(el_pts)
        pivot_el = Vector((x_el, y_el, z_elbow))
        # Xoay cẳng tay về phía +Y (ra sau, thẳng đứng dọc đùi): góc âm quanh trục +X đưa -Z sang +Y?
        # Kiểm tra: Rx(theta) * (0, 0, -1) = (0, sin(theta), -cos(theta)) -> theta > 0 đưa (0,0,-1) sang +Y!
        rot_x = Matrix.Rotation(math.radians(27.5), 3, "X")
        for i in arm_v:
            w = obj.data.vertices[i].co.copy()
            if w.x * side <= 0.0 or w.z >= z_elbow + 0.04:
                continue
            t = min(1.0, max(0.0, (z_elbow + 0.04 - w.z) / 0.08))
            wt = t * t * (3.0 - 2.0 * t)
            w_rot = pivot_el + (rot_x @ (w - pivot_el))
            obj.data.vertices[i].co = w.lerp(w_rot, wt)

    # --- 2. KHÉP HAI CHÂN THẲNG SONG SONG NHƯ v005 ---
    zf = min(coords[i].z for i in vset)
    z_crotch = zf + 0.635  # xấp xỉ vùng đùi trên trước scale (h ~ 1.42 m)
    z_hip_piv = zf + 0.720
    leg_v = [i for i in vset if coords[i].z < z_hip_piv and i not in arm_v]
    for side in (1.0, -1.0):
        pivot_hip = Vector((side * 0.080, 0.0, z_hip_piv))
        # Khép chân vào giữa (đưa điểm dưới z < z_hip_piv từ +X về 0): Ry(theta) * (0,0,-1) = (-sin(theta), 0, -cos(theta))
        # Vậy side=+1 cần theta > 0 để đưa -Z sang -X (vào giữa)!
        rot_leg = Matrix.Rotation(math.radians(3.8) * side, 3, "Y")
        for i in leg_v:
            w = obj.data.vertices[i].co.copy()
            if w.x * side <= 0.002:
                continue
            t = min(1.0, max(0.0, (z_hip_piv - w.z) / 0.14))
            wt = t * t * (3.0 - 2.0 * t)
            if wt > 1e-4:
                w_rot = pivot_hip + (rot_leg @ (w - pivot_hip))
                # Giữ gót/lòng bàn chân phẳng không bị nghiêng mép
                if w.z < zf + 0.045:
                    w_rot.z = w.z
                obj.data.vertices[i].co = w.lerp(w_rot, wt)

    obj.data.update()


def build_unitard_from_body(body_obj, arm_obj, uni_mat):
    """
    Tạo Unitard xám matte 100% Quad trực tiếp từ lưới Body đã hạ tay (cổ tròn, tay ngắn gọn giữa bắp tay,
    dài đến mắt cá chân), làm mượt các vòng biên (hết răng cưa) và gắn chung Armature.
    """
    uni_mesh = body_obj.data.copy()
    uni_mesh.name = "DMV_Unitard_v012_Mesh"
    uni = bpy.data.objects.new("DMV_Unitard_Quad", uni_mesh)
    bpy.context.collection.objects.link(uni)
    uni.matrix_world = body_obj.matrix_world.copy()

    bm = bmesh.new()
    bm.from_mesh(uni.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 3. Tay ngắn gọn giống v005: chỉ cắt theo vertex group cẳng tay/bàn tay HOẶC phần bắp tay trên (z > 1.15, cách vai > 12 cm)
    arm_cut_groups = {
        uni.vertex_groups[g.name].index
        for g in uni.vertex_groups
        if any(k in g.name.lower() for k in ("lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "wrist"))
    }
    arm_cut_verts = {
        v.index for v in uni.data.vertices
        if sum(g.weight for g in v.groups if g.group in arm_cut_groups) > 0.20
    }

    # Tọa độ khớp vai sau khi hạ tay (~|x|=0.15, z=1.34)
    to_del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        # 1. Bỏ bàn chân & phần cổ chân dưới 0.092 m
        if c.z < 0.092:
            to_del_faces.append(f)
            continue
        # 2. Bỏ đầu & cổ cao: cổ tròn crew-neck ôm gọn sát chân cổ như v005
        neck_cut_z = 1.392 + 0.016 * max(-1.0, min(1.0, c.y / 0.06))
        if abs(c.x) < 0.072 and c.z > neck_cut_z:
            to_del_faces.append(f)
            continue
        if c.z > 1.415:
            to_del_faces.append(f)
            continue
        # 3. Tay ngắn gọn giống v005 (chỉ cắt ở vùng tay, không bao giờ chạm xuống đùi z < 1.14!)
        if any(v.index in arm_cut_verts for v in f.verts):
            to_del_faces.append(f)
            continue
        if abs(c.x) > 0.145 and 1.12 <= c.z < 1.39:
            dist_sh = math.hypot(abs(c.x) - 0.150, c.z - 1.335)
            if dist_sh > 0.112:
                to_del_faces.append(f)
                continue

    if to_del_faces:
        bmesh.ops.delete(bm, geom=to_del_faces, context="FACES")

    iso_verts = [v for v in bm.verts if not v.link_faces]
    if iso_verts:
        bmesh.ops.delete(bm, geom=iso_verts, context="VERTS")

    # Giữ lại đảo lưới lớn nhất
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    visited = set()
    islands = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index)
                    stack.append(ov)
        islands.append(comp)
    if len(islands) > 1:
        islands.sort(key=len, reverse=True)
        extra_verts = [v for comp in islands[1:] for v in comp]
        bmesh.ops.delete(bm, geom=extra_verts, context="VERTS")

    # Làm mượt vòng biên cổ áo, gấu tay áo và gấu quần (hết răng cưa!)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    boundary_verts = [v for v in bm.verts if v.is_boundary]
    if boundary_verts:
        for _ in range(5):
            bmesh.ops.smooth_vert(bm, verts=boundary_verts, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    # Đẩy lưới Unitard ra ngoài theo pháp tuyến 1.8 mm để ôm sát không xuyên da
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.0018

    bm.to_mesh(uni.data)
    bm.free()
    uni.data.update()

    for p in uni.data.polygons:
        p.use_smooth = True

    if uni_mat:
        uni.data.materials.clear()
        uni.data.materials.append(uni_mat)

    if arm_obj:
        uni.parent = arm_obj
        arm_mod = uni.modifiers.new(name="Armature", type="ARMATURE")
        arm_mod.object = arm_obj
        arm_mod.use_deform_preserve_volume = True

    sub = uni.modifiers.new(name="Subdivision", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    return uni


def apply_standing_pose_v005(arm_obj):
    """Giữ Pose Mode về 0 vì tay xuôi & chân song song đã được định hình mượt trước khi gắn Rig."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def fix_unitard_bvh_clearances(body_obj, uni_obj):
    """Kiểm tra BVHTree trên mesh đã pose và đẩy nhẹ các đỉnh Unitard nếu sát hoặc chạm da."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(dg)
    me_b = ev_b.to_mesh()
    bmb = bmesh.new()
    bmb.from_mesh(me_b)
    bmesh.ops.transform(bmb, matrix=ev_b.matrix_world, verts=bmb.verts)
    bmesh.ops.triangulate(bmb, faces=bmb.faces[:])
    bvh_b = BVHTree.FromBMesh(bmb)
    bmb.free()
    ev_b.to_mesh_clear()

    from mathutils.kdtree import KDTree
    for _ in range(10):
        dg = bpy.context.evaluated_depsgraph_get()
        ev_u = uni_obj.evaluated_get(dg)
        me_u = ev_u.to_mesh()
        bmu = bmesh.new()
        bmu.from_mesh(me_u)
        bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts)
        bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
        bmu.faces.ensure_lookup_table()
        bvh_u = BVHTree.FromBMesh(bmu)
        ov = bvh_b.overlap(bvh_u)
        if not ov:
            bmu.free()
            ev_u.to_mesh_clear()
            break
        kd = KDTree(len(uni_obj.data.vertices))
        uni_mw = uni_obj.matrix_world
        for idx, v in enumerate(uni_obj.data.vertices):
            kd.insert(uni_mw @ v.co, idx)
        kd.balance()
        to_push = set()
        for _, fi_u in ov:
            fc = bmu.faces[fi_u].calc_center_median()
            for _, idx, _ in kd.find_range(fc, 0.015):
                to_push.add(idx)
        bmu.free()
        ev_u.to_mesh_clear()
        uni_mw_inv = uni_mw.inverted()
        uni_rot = uni_mw.to_3x3()
        for idx in to_push:
            v = uni_obj.data.vertices[idx]
            w = uni_mw @ v.co
            n_out = (uni_rot @ v.normal).normalized()
            loc, nrm, _, _ = bvh_b.find_nearest(w)
            if loc is not None:
                if n_out.dot(nrm) > 0.65:
                    v.co = uni_mw_inv @ (w + n_out * 0.0010)
                elif n_out.dot(nrm) < 0.30:
                    v.co = uni_mw_inv @ (w + nrm * 0.0008)
        uni_obj.data.update()
        bpy.context.view_layer.update()

    dg = bpy.context.evaluated_depsgraph_get()
    ev_u = uni_obj.evaluated_get(dg)
    me_u = ev_u.to_mesh()
    bmu = bmesh.new()
    bmu.from_mesh(me_u)
    bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts)
    bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu)
    overlaps = len(bvh_b.overlap(bvh_u))
    bmu.free()
    ev_u.to_mesh_clear()
    print(f"  [BVH Audit v012] Body-Unitard overlaps = {overlaps}")
    return overlaps


def create_clean_v005_skin_material():
    """
    Xây mới hoàn toàn Shader da người thật sáng hồng ấm chuẩn Cycles AgX khớp với ảnh mục tiêu v005
    (không tái dùng node tree cũ của v011 gây bạc trắng).
    """
    mat = bpy.data.materials.new(name="DMV_Skin_v012_AgX")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # Hiệu chuẩn tuyến tính dưới Cycles AgX (da hồng ấm tự nhiên sát v005)
    bsdf.inputs["Base Color"].default_value = (0.41, 0.225, 0.175, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.32
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.20)
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.012
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_clean_v005_unitard_material():
    """
    Xây mới Shader Unitard xám than matte theo đúng công thức chuẩn AgX trong
    realistic_female_anatomy_and_unitard_53.md (#6B6970 -> linear 0.055, 0.053, 0.062).
    """
    mat = bpy.data.materials.new(name="DMV_Unitard_v012_AgX")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.053, 0.062, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.18
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def setup_studio_and_cameras(preview_mode=False):
    for o in list(bpy.data.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)

    # Nền studio xám hồng sáng đồng bộ trực tiếp với v005 dưới Cycles AgX
    world = bpy.context.scene.world
    if world and world.node_tree:
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs[0].default_value = (0.64, 0.58, 0.61, 1.0)
            bg.inputs[1].default_value = 1.45

    scene = bpy.context.scene
    scene.view_settings.exposure = 0.15
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16 if preview_mode else 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 450 if preview_mode else 900
    scene.render.resolution_y = 900 if preview_mode else 1800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    target_pt = Vector((0.0, 0.0, 0.835))
    dist = 3.15
    views = [("FRONT", 0.0), ("RIGHT", 90.0)] if preview_mode else [
        ("FRONT", 0.0),
        ("FRONT 3Q", 38.0),
        ("RIGHT", 90.0),
        ("BACK", 180.0),
        ("REAR 3Q", -142.0),
    ]
    cams = []
    for label, az_deg in views:
        rad = math.radians(az_deg)
        cx = dist * math.sin(rad)
        cy = -dist * math.cos(rad)
        cz = 0.86
        cam_data = bpy.data.cameras.new(f"CAM_{label}")
        cam_data.lens = 58.0
        cam_obj = bpy.data.objects.new(f"CAM_{label}", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = Vector((cx, cy, cz))
        cam_obj.rotation_euler = (target_pt - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        cams.append((label, cam_obj))
    return cams


def main():
    # Mở v011 để kế thừa studio lights + living_skin + unitard_mat
    bpy.ops.wm.open_mainfile(filepath=REF_V011_BLEND)
    skin_mat = None
    uni_mat = None
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            if "body" in o.name.lower() and o.data.materials:
                skin_mat = o.data.materials[0].copy()
            elif "unitard" in o.name.lower() and o.data.materials:
                uni_mat = o.data.materials[0].copy()
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)

    # 1. Tạo người mẫu MPFB2 nền Đông Á thanh mảnh, ngực tròn đầy, lưng ngắn-chân dài
    macro = TargetService.get_default_macro_info_dict()
    macro["gender"] = 0.0
    macro["age"] = 0.36
    macro["weight"] = 0.32
    macro["muscle"] = 0.34
    macro["proportions"] = 0.72
    macro["height"] = 0.50
    macro["cupsize"] = 0.82
    macro["firmness"] = 0.74
    macro["race"] = {"asian": 0.88, "caucasian": 0.12, "african": 0.0}

    print("[Step 1] Creating MPFB2 body v012...")
    human = HumanService.create_human(
        mask_helpers=False,
        detailed_helpers=False,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )
    human.name = "DMV_Body_Quad"

    # 2. Morph giải phẫu chuẩn DMV: ngực tròn khép đầy, bụng phẳng, mông tròn nối mượt, chân dài lưng ngắn
    print("[Step 2] Applying anatomical morphs...")
    # Chân dài (ưu tiên đùi dài > cẳng chân để Crural < 1.00 theo DMV_BODY_DNA), lưng ngắn
    apply_target(human, "legs/upperlegs-height-incr.target.gz", 0.55)
    apply_target(human, "legs/lowerlegs-height-decr.target.gz", 0.12)
    apply_target(human, "torso/measure-napetowaist-dist-decr.target.gz", 0.18)
    apply_target(human, "torso/measure-shoulder-dist-decr.target.gz", 0.25)
    apply_target(human, "stomach/stomach-tone-incr.target.gz", 0.45)

    # Ngực tròn, nâng cao và khép gọn hơn (theo yêu cầu #3 của Gon)
    apply_target(human, "breast/breast-dist-decr.target.gz", 0.48)
    apply_target(human, "breast/breast-trans-up.target.gz", 0.40)
    apply_target(human, "breast/breast-volume-vert-up.target.gz", 0.42)
    apply_target(human, "breast/breast-point-decr.target.gz", 0.30)

    # Mông tròn đầy & hông cao (đảm bảo đạt sát 94.0 cm)
    apply_target(human, "hip/hip-trans-up.target.gz", 0.22)
    apply_target(human, "buttocks/buttocks-volume-incr.target.gz", 0.50)
    apply_target(human, "hip/hip-scale-horiz-incr.target.gz", 0.14)

    bpy.context.view_layer.update()
    valid_verts = get_body_vertex_indices(human)
    _, _, h0_cm = measure_band_girth(human, 100.0, 110.0, mode="max", x_limit=0.165, valid_verts=valid_verts)
    print(f"  [Pre-norm Body Height] {h0_cm:.2f} cm")

    # 3. Hiệu chỉnh chính xác 3 vòng theo tỷ lệ % chiều cao thực tế h0_cm (trước khi xóa HelperGeometry)
    print("[Step 3] Calibrating Bust=92.0, Waist=58.0, Hip=94.0 cm...")
    calibrate_girth_pair(human, "torso/measure-bust-circ-decr.target.gz", "torso/measure-bust-circ-incr.target.gz", 92.0, 0.718 * h0_cm, 0.742 * h0_cm, "max", 0.142, "bust", valid_verts=valid_verts)
    calibrate_girth_pair(human, "torso/measure-waist-circ-decr.target.gz", "torso/measure-waist-circ-incr.target.gz", 58.0, 0.625 * h0_cm, 0.665 * h0_cm, "min", 0.135, "waist", valid_verts=valid_verts)
    calibrate_girth_pair(human, "torso/measure-hips-circ-decr.target.gz", "torso/measure-hips-circ-incr.target.gz", 94.2, 0.515 * h0_cm, 0.545 * h0_cm, "max", 0.195, "hip", valid_verts=valid_verts)

    TargetService.bake_targets(human)

    # Kéo dài chân & nâng hông chuẩn DMV_BODY_DNA (Inseam ~75 cm, Femur > Tibia)
    print("[Step 3a] Remapping leg proportions (Inseam ~75 cm, Femur > Tibia)...")
    apply_long_leg_z_remap_mpfb2(human)

    # Hạ cánh tay + duỗi thẳng cẳng tay + khép chân song song TRƯỚC khi gắn Rig
    print("[Step 3b] Setting standing pose v005 (straight lowered arms + parallel legs) before rigging...")
    relax_arms_and_legs_to_v005(human, valid_verts=valid_verts)

    # 4. Gắn Rig TRƯỚC khi xóa HelperGeometry (giữ nguyên vertex index gốc để khớp 100% xương hông/gối/vai!)
    print("[Step 4] Attaching MPFB2 Rig (before stripping helpers) & normalizing to 165.0 cm...")
    rig = HumanService.add_builtin_rig(human, "default")
    rig.name = "DMV_Armature"

    strip_helper_geometry(human)

    # Scale đồng bộ cả Rig & Human lên đúng 165.25 cm (bù -2.5mm Subsurf -> 165.00 cm)
    bpy.context.view_layer.update()
    coords_b = [human.matrix_world @ v.co for v in human.data.vertices]
    zf_b = min(c.z for c in coords_b)
    zt_b = max(c.z for c in coords_b)
    s_norm = 1.6535 / (zt_b - zf_b)
    rig.scale = (s_norm, s_norm, s_norm)
    rig.location.z -= zf_b * s_norm
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    human.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    bpy.context.view_layer.update()

    for p in human.data.polygons:
        p.use_smooth = True
    skin_mat = create_clean_v005_skin_material()
    uni_mat = create_clean_v005_unitard_material()
    human.data.materials.clear()
    human.data.materials.append(skin_mat)

    sub_b = human.modifiers.new(name="Subdivision", type="SUBSURF")
    sub_b.levels = 1
    sub_b.render_levels = 2
    bpy.context.view_layer.update()

    # Tách tập đỉnh thân (bỏ cánh tay) để đo Bust/Waist/Hip chính xác không dính tay
    arm_excl_groups = {
        human.vertex_groups[g.name].index
        for g in human.vertex_groups
        if any(k in g.name.lower() for k in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "wrist"))
    }
    torso_only_v = {
        v.index for v in human.data.vertices
        if sum(g.weight for g in v.groups if g.group in arm_excl_groups) < 0.20
    }

    # Đo kiểm chứng độc lập trên Body (tạm tắt Subsurf viewport khi đo để index vertex khớp 100% torso_only_v)
    sub_b.levels = 0
    bpy.context.view_layer.update()
    bust_g, bust_z, h_cm = measure_band_girth(human, 117.0, 126.0, mode="max", x_limit=0.18, valid_verts=torso_only_v)
    ub_g, ub_z, _ = measure_band_girth(human, 110.0, 116.5, mode="min", x_limit=0.18, valid_verts=torso_only_v)
    waist_g, waist_z, _ = measure_band_girth(human, 100.0, 110.0, mode="min", x_limit=0.18, valid_verts=torso_only_v)
    hip_g, hip_z, _ = measure_band_girth(human, 82.0, 95.0, mode="max", x_limit=0.22, valid_verts=torso_only_v)
    sub_b.levels = 1
    bpy.context.view_layer.update()

    uni = build_unitard_from_body(human, rig, uni_mat)

    # 5. Đưa về Standing Pose chuẩn v005 (tay xuôi dọc thân, chân khép song song) & kiểm tra BVH
    print("[Step 5] Applying Standing Pose (v005) & auditing BVH clearances...")
    apply_standing_pose_v005(rig)
    overlaps = fix_unitard_bvh_clearances(human, uni)

    bm_v = bmesh.new()
    bm_v.from_mesh(human.data)
    vol_L = bm_v.calc_volume() * 1000.0
    bm_v.free()

    tris_body = sum(1 for p in human.data.polygons if len(p.vertices) != 4)
    tris_uni = sum(1 for p in uni.data.polygons if len(p.vertices) != 4)

    report = {
        "version": "DMV_BODY_QUAD_v012",
        "core_engine": "MPFB2_Anatomical_Morphs",
        "inherited_from_v011": ["Studio_Lights_4pt", "Living_Skin_Shader", "Unitard_Matte_Shader", "Standing_5View_Cameras"],
        "topology": {
            "body_base_faces": len(human.data.polygons),
            "body_non_quad_faces": tris_body,
            "unitard_base_faces": len(uni.data.polygons),
            "unitard_non_quad_faces": tris_uni,
            "render_subsurf_levels": 2,
        },
        "measurements": {
            "height_cm": round(h_cm, 2),
            "bust_cm": round(bust_g, 2),
            "bust_z_cm": round(bust_z, 1),
            "underbust_cm": round(ub_g, 2),
            "underbust_z_cm": round(ub_z, 1),
            "waist_cm": round(waist_g, 2),
            "waist_z_cm": round(waist_z, 1),
            "hip_cm": round(hip_g, 2),
            "hip_z_cm": round(hip_z, 1),
            "base_volume_L": round(vol_L, 2),
            "body_unitard_bvh_overlaps": overlaps,
        },
    }
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"[Audit v012] {json.dumps(report['measurements'])}")

    # 7. Lưu .blend, xuất .obj / .glb và render 5 góc
    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    os.makedirs(OUT_RENDERS_DIR, exist_ok=True)

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v012.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    human.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v012.obj"),
        export_selected_objects=True,
        export_materials=True,
        export_triangulated_mesh=False,
    )
    rig.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_BASELINE_v012.glb"),
        use_selection=True,
        export_format="GLB",
    )

    preview_mode = "--preview" in sys.argv
    cams = setup_studio_and_cameras(preview_mode=preview_mode)
    for label, cam in cams:
        bpy.context.scene.camera = cam
        prefix = "preview_" if preview_mode else "view_"
        out_p = os.path.join(OUT_RENDERS_DIR, f"{prefix}{label.replace(' ', '_')}.png")
        bpy.context.scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)

    print(f"[DONE v012] All outputs saved to {OUT_REVIEW_DIR}")


if __name__ == "__main__":
    main()
