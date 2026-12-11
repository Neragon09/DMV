"""
DMV Body MPFB2 Prototype v001 (Blender 5.3 + MPFB2)
Dựng thử nghiệm body DMV từ hệ morph giải phẫu của MPFB2 theo mục tiêu:
  - Cao 165.0 cm | Ba vòng 92 - 58 - 94 cm | Tỷ lệ Đông Á thanh mảnh (49 kg profile)
  - Lưng ngắn, chân dài, hông cao, ngực tròn đầy (không lõm), bụng phẳng, mông tròn tự nhiên
  - Giữ nguyên v011; xuất riêng ra DMV_BODY_MPFB2_v001 để đối chiếu trực quan.
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService

REF_V011_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\working_legacy\DMV_BODY_QUAD_v011.blend"
OUT_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_MPFB2_v001.blend"
OUT_REVIEW_DIR = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_MPFB2_v001"
OUT_RENDERS_DIR = os.path.join(OUT_REVIEW_DIR, "renders")
OUT_FIVE_VIEWS = os.path.join(OUT_RENDERS_DIR, "five_views_mpfb2_v001.png")
OUT_JSON = os.path.join(OUT_REVIEW_DIR, "measurements_mpfb2_v001.json")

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
    """Lấy tập index các đỉnh thuộc thân người thật, loại bỏ HelperGeometry & JointCubes."""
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
    """Đo chu vi convex-hull theo từng lát Z (cm) trên phần thân (|x| <= x_limit để tránh cánh tay)."""
    coords, edges = get_evaluated_coords_and_edges(obj)
    if valid_verts is not None:
        valid_coords = [coords[i] for i in valid_verts if i < len(coords)]
    else:
        valid_coords = coords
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


def strip_helper_geometry(obj):
    """Xóa vĩnh viễn HelperGeometry và JointCubes sau khi đã bake morph targets."""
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


def apply_target(obj, rel_path, weight):
    full_path = os.path.join(TARGETS_ROOT, rel_path)
    if not os.path.exists(full_path):
        print(f"  [WARN] Missing target: {rel_path}")
        return
    name = os.path.basename(rel_path).replace(".target.gz", "")
    TargetService.load_target(obj, full_path, weight=weight, name=name)


def normalize_height_and_ground(obj, target_height_m=1.6500):
    bpy.context.view_layer.update()
    coords = [obj.matrix_world @ v.co for v in obj.data.vertices]
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    cur_h = zt - zf
    s = target_height_m / cur_h
    cx = (min(c.x for c in coords) + max(c.x for c in coords)) * 0.5
    for v in obj.data.vertices:
        w = obj.matrix_world @ v.co
        v.co = Vector(((w.x - cx) * s, w.y * s, (w.z - zf) * s))
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()
    bpy.context.view_layer.update()


def calibrate_girth_pair(obj, decr_rel, incr_rel, target_cm, z_lo, z_hi, mode, x_limit, base_name, valid_verts=None):
    """Tinh chinh morph target tang/giam chu vi theo tim kiem nhi phan de dat dung so do muc tieu."""
    decr_path = os.path.join(TARGETS_ROOT, decr_rel)
    incr_path = os.path.join(TARGETS_ROOT, incr_rel)
    decr_name = base_name + "_decr"
    incr_name = base_name + "_incr"
    TargetService.load_target(obj, decr_path, weight=0.0, name=decr_name)
    TargetService.load_target(obj, incr_path, weight=0.0, name=incr_name)

    g0, _, h0 = measure_band_girth(obj, z_lo, z_hi, mode=mode, x_limit=x_limit, valid_verts=valid_verts)
    if g0 is None:
        return
    # Quy đổi target theo chiều cao hiện tại trước khi bake & normalize lên 165 cm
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


def setup_studio_and_cameras(body_obj):
    # Xóa camera cũ nếu có
    for o in list(bpy.data.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)

    # Nền studio xám trung tính đồng bộ với v011
    world = bpy.context.scene.world
    if world and world.use_nodes:
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs[0].default_value = (0.18, 0.18, 0.19, 1.0)
            bg.inputs[1].default_value = 0.9

    # Cấu hình Cycles CPU + Denoising
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # 5 góc đứng chuẩn (FRONT, FRONT 3/4, RIGHT, BACK, REAR 3/4)
    target_pt = Vector((0.0, 0.0, 0.835))
    dist = 3.15
    views = [
        ("FRONT", 0.0),
        ("FRONT 3Q", 38.0),
        ("RIGHT", 90.0),
        ("BACK", 180.0),
        ("REAR 3Q", -142.0),
    ]
    cams = []
    for label, az_deg in views:
        rad = math.radians(az_deg)
        # Trong Blender nhân vật MPFB2 nhìn về -Y
        cx = dist * math.sin(rad)
        cy = -dist * math.cos(rad)
        cz = 0.86
        cam_data = bpy.data.cameras.new(f"CAM_{label}")
        cam_data.lens = 58.0
        cam_obj = bpy.data.objects.new(f"CAM_{label}", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = Vector((cx, cy, cz))
        direction = target_pt - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cams.append((label, cam_obj))
    return cams


def render_five_views(cams):
    os.makedirs(OUT_RENDERS_DIR, exist_ok=True)
    for label, cam in cams:
        bpy.context.scene.camera = cam
        out_p = os.path.join(OUT_RENDERS_DIR, f"view_{label.replace(' ', '_')}.png")
        bpy.context.scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print(f"[DONE] Rendered 5 individual views in {OUT_RENDERS_DIR}")


def main():
    # Mở scene studio v011 để tái sử dụng ánh sáng & vật liệu da sống động
    bpy.ops.wm.open_mainfile(filepath=REF_V011_BLEND)
    skin_mat = None
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            if "body" in o.name.lower() and o.data.materials:
                skin_mat = o.data.materials[0].copy()
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)

    # 1. Tạo người mẫu MPFB2 với Macro nền Đông Á thanh mảnh, ngực tròn săn, tỷ lệ chân dài
    macro = TargetService.get_default_macro_info_dict()
    macro["gender"] = 0.0        # Nữ 100%
    macro["age"] = 0.36          # Trưởng thành trẻ (~22-24 tuổi)
    macro["weight"] = 0.33       # Thanh mảnh (~49 kg)
    macro["muscle"] = 0.34       # Bụng phẳng, săn nhẹ tự nhiên
    macro["proportions"] = 0.72  # Chân dài - lưng ngắn
    macro["height"] = 0.48       # Sẽ chuẩn hóa chính xác về 165.0 cm
    macro["cupsize"] = 0.76      # Ngực tròn đầy
    macro["firmness"] = 0.70     # Cực trên đầy, tự nhiên không chảy/nhọn
    macro["race"] = {"asian": 0.88, "caucasian": 0.12, "african": 0.0}

    print("[Step 1] Creating MPFB2 human with macro proportions...")
    human = HumanService.create_human(
        mask_helpers=False,
        detailed_helpers=False,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )

    # 2. Áp thêm các morph giải phẫu chuyên biệt theo yêu cầu của Gon
    print("[Step 2] Applying anatomical morph targets (short back, long legs, round glutes, flat stomach, full round bust)...")
    # Chân dài, lưng ngắn
    apply_target(human, "legs/upperlegs-height-incr.target.gz", 0.25)
    apply_target(human, "legs/lowerlegs-height-incr.target.gz", 0.20)
    apply_target(human, "torso/measure-napetowaist-dist-decr.target.gz", 0.15)
    apply_target(human, "torso/measure-shoulder-dist-decr.target.gz", 0.25)

    # Bụng phẳng săn
    apply_target(human, "stomach/stomach-tone-incr.target.gz", 0.45)

    # Ngực tròn đầy (giảm độ nhọn, nâng cực trên nhẹ)
    apply_target(human, "breast/breast-point-decr.target.gz", 0.30)
    apply_target(human, "breast/breast-trans-up.target.gz", 0.15)
    apply_target(human, "breast/breast-volume-vert-up.target.gz", 0.25)

    # Mông tròn đầy & hông cao tự nhiên
    apply_target(human, "hip/hip-trans-up.target.gz", 0.20)
    apply_target(human, "buttocks/buttocks-volume-incr.target.gz", 0.42)
    apply_target(human, "hip/hip-scale-horiz-incr.target.gz", 0.12)

    bpy.context.view_layer.update()
    valid_verts = get_body_vertex_indices(human)

    # 3. Hiệu chỉnh chính xác 3 vòng theo DMV_profile_v002 (92 - 58 - 94 cm) trên đỉnh thân người sạch
    print("[Step 3] Calibrating Bust=92, Waist=58, Hip=94 cm via MPFB2 measurement morphs...")
    calibrate_girth_pair(human, "torso/measure-bust-circ-decr.target.gz", "torso/measure-bust-circ-incr.target.gz", 92.0, 102.0, 116.0, "max", 0.18, "bust", valid_verts=valid_verts)
    calibrate_girth_pair(human, "torso/measure-waist-circ-decr.target.gz", "torso/measure-waist-circ-incr.target.gz", 58.0, 86.0, 100.0, "min", 0.16, "waist", valid_verts=valid_verts)
    calibrate_girth_pair(human, "torso/measure-hips-circ-decr.target.gz", "torso/measure-hips-circ-incr.target.gz", 94.0, 70.0, 86.0, "max", 0.22, "hip", valid_verts=valid_verts)

    # Bake toàn bộ morph targets trước khi xóa HelperGeometry & chuẩn hóa chiều cao 165.00 cm
    TargetService.bake_targets(human)
    strip_helper_geometry(human)
    normalize_height_and_ground(human, 1.6500)

    for p in human.data.polygons:
        p.use_smooth = True

    subsurf = human.modifiers.new(name="Subdivision", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 2

    if skin_mat:
        human.data.materials.clear()
        human.data.materials.append(skin_mat)

    bpy.context.view_layer.update()

    # 4. Đo kiểm chứng độc lập sau khi đã gắn Subdivision
    bust_g, bust_z, h_cm = measure_band_girth(human, 115.0, 128.0, mode="max", x_limit=0.18)
    ub_g, ub_z, _ = measure_band_girth(human, 108.0, 117.0, mode="min", x_limit=0.18)
    waist_g, waist_z, _ = measure_band_girth(human, 99.0, 112.0, mode="min", x_limit=0.16)
    hip_g, hip_z, _ = measure_band_girth(human, 82.0, 95.0, mode="max", x_limit=0.22)

    coords, _ = get_evaluated_coords_and_edges(human)
    bm_v = bmesh.new()
    bm_v.from_mesh(human.data)
    vol_L = bm_v.calc_volume() * 1000.0
    bm_v.free()

    report = {
        "version": "DMV_BODY_MPFB2_v001",
        "topology": {
            "base_faces": len(human.data.polygons),
            "base_verts": len(human.data.vertices),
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
        },
    }
    os.makedirs(OUT_REVIEW_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"[Audit MPFB2 v001] {json.dumps(report['measurements'])}")

    # Lưu .blend làm việc
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    # 5. Render 5 góc
    cams = setup_studio_and_cameras(human)
    render_five_views(cams)


if __name__ == "__main__":
    main()
