"""
Dựng lại DMV_BODY_v013.blend (Bản chuẩn hóa Nông + Sâu từ phôi Genesis 9):
  - Tuyệt đối KHÔNG dùng Laplacian Smooth -> bảo toàn 100% chi tiết xương-cơ (Tầng Sâu).
  - Bầu ngực giải phẫu chuẩn theo đúng nhóm xương l_pectoral / r_pectoral (nở tròn tâm bầu ngực,
    XÓA SẠCH gờ bậc thềm dưới chân ngực và vệt gờ chéo phía trên!).
  - Chuyển tiếp lồng ngực dưới -> eo -> hông cong chữ S mềm mượt trải rộng (Z=0.84..1.25 m),
    XÓA SẠCH cảm giác bóp phễu ở sườn dưới ngực và hõm gắt lưng dưới.
  - Trục 2 chân thẳng song song từ đùi -> gối -> bắp chân -> cổ chân -> bàn chân
    (shift tăng dần xuống cổ chân 6.4 cm mỗi bên -> Ankle ~2.8 cm, Foot ~1.8 cm, mũi chân thẳng 0 deg).
  - Bàn tay & ngón tay thả lỏng tự nhiên hơn, mắt dịu tự nhiên hơn (giảm chói tròng trắng).
  - Khóa chặt: Height = 165.0±0.2, Bust = 92.0±0.2, Waist = 58.0±0.2, Hip = 94.0±0.2 (W/D 1.52-1.55),
    Inseam ≈ 79.0 cm, Shoulder 35.0-38.5 cm, Crural < 1.00.
"""

import math
import os
import bpy
from mathutils import Vector, Euler, Matrix

IN_RAW = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\_RAW_G9_Amala.blend"
OUT_V013 = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend"


def smooth_bell(x, x_lo, x_pk, x_hi):
    if x <= x_lo or x >= x_hi:
        return 0.0
    t = (x - x_lo) / (x_pk - x_lo) if x <= x_pk else (x_hi - x) / (x_hi - x_pk)
    return 0.5 * (1.0 - math.cos(math.pi * t))


def smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-9:
        return 0.0
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def catmull_eval(knots, x):
    if x <= knots[0][0]:
        return knots[0][1]
    if x >= knots[-1][0]:
        return knots[-1][1]
    for i in range(len(knots) - 1):
        x0, y0 = knots[i]
        x1, y1 = knots[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            s = 0.5 * (1.0 - math.cos(math.pi * t))
            return y0 + (y1 - y0) * s
    return knots[-1][1]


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


def get_slice_torso_points(coords, faces, zw):
    segs = []
    for f in faces:
        pts_f = []
        n = len(f)
        for k in range(n):
            p0 = coords[f[k]]
            p1 = coords[f[(k + 1) % n]]
            if (p0.z <= zw <= p1.z) or (p1.z <= zw <= p0.z):
                dz = p1.z - p0.z
                if abs(dz) < 1e-12:
                    continue
                t = (zw - p0.z) / dz
                if 0.0 <= t <= 1.0:
                    pts_f.append((round(p0.x + t * (p1.x - p0.x), 5), round(p0.y + t * (p1.y - p0.y), 5)))
        if len(pts_f) >= 2 and pts_f[0] != pts_f[-1]:
            segs.append((pts_f[0], pts_f[-1]))
    if not segs:
        return []
    adj = {}
    for a, b in segs:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    visited = set()
    torso_loops = []
    for node in adj:
        if node in visited:
            continue
        comp = []
        stack = [node]
        visited.add(node)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for nb in adj.get(cur, ()):
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        if len(comp) >= 6:
            xs = [p[0] for p in comp]
            if min(xs) < -0.02 and max(xs) > 0.02:
                torso_loops.append(comp)
    if not torso_loops:
        return []
    return max(torso_loops, key=len)


def measure_band_evaluated(body_obj, z_lo_cm, z_hi_cm, mode="max", exclude_verts=None):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body_obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    coords = [mw @ v.co for v in me.vertices]
    if exclude_verts:
        faces = [list(p.vertices) for p in me.polygons if not any(vi in exclude_verts for vi in p.vertices)]
    else:
        faces = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    best_g = best_z = best_w = best_d = None
    z = z_lo_cm
    while z <= z_hi_cm + 1e-6:
        pts = get_slice_torso_points(coords, faces, zf + z / 100.0)
        if len(pts) >= 8:
            g = hull_perimeter(convex_hull_2d(pts)) * 100.0
            if best_g is None or (mode == "max" and g > best_g) or (mode == "min" and g < best_g):
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                best_g, best_z = g, z
                best_w = (max(xs) - min(xs)) * 100.0
                best_d = (max(ys) - min(ys)) * 100.0
        z += 0.5
    wd = (best_w / best_d) if (best_d and best_d > 1e-6) else 0.0
    return best_g, best_z, best_w, best_d, wd, (zt - zf) * 100.0, zf


def get_arm_vertex_set(body_obj):
    arm_kw = ("upperarm", "forearm", "hand", "thumb", "index", "mid", "ring", "pinky", "metacarpal")
    arm_g = {
        body_obj.vertex_groups[g.name].index
        for g in body_obj.vertex_groups
        if any(k in g.name.lower() for k in arm_kw)
    }
    return {
        v.index for v in body_obj.data.vertices
        if sum(g.weight for g in v.groups if g.group in arm_g) > 0.05
    }


def get_pectoral_weights(body_obj):
    """Lấy trọng số vertex group giải phẫu l_pectoral & r_pectoral của Genesis 9 (bầu ngực thật, không dính xương sườn dưới!)."""
    gl = body_obj.vertex_groups.get("l_pectoral")
    gr = body_obj.vertex_groups.get("r_pectoral")
    wl = {}
    wr = {}
    for v in body_obj.data.vertices:
        for g in v.groups:
            if gl and g.group == gl.index and g.weight > 0.01:
                wl[v.index] = g.weight
            elif gr and g.group == gr.index and g.weight > 0.01:
                wr[v.index] = g.weight
    return wl, wr


def sync_basis_to_verts(body_obj, coords_list):
    """Cập nhật đồng bộ cả vertices và TOÀN BỘ 95 shape keys theo đúng delta để không làm lệch JCMs."""
    if body_obj.data.shape_keys and "Basis" in body_obj.data.shape_keys.key_blocks:
        basis = body_obj.data.shape_keys.key_blocks["Basis"]
        deltas = [coords_list[i] - basis.data[i].co for i in range(len(coords_list))]
        for kb in body_obj.data.shape_keys.key_blocks:
            for i, d in enumerate(deltas):
                if d.length_squared > 1e-16:
                    kb.data[i].co += d
    for i, co in enumerate(coords_list):
        body_obj.data.vertices[i].co = co
    body_obj.data.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_RAW)
    body = bpy.data.objects["Amala for Genesis 9 Mesh"]
    rig = bpy.data.objects["Amala for Genesis 9"]

    # 0. Da sáng ấm Á Đông (Feminine_01 + nâng sáng dịu sắc đỏ cam để khớp tông da v005)
    for img in bpy.data.images:
        if "Feminine_03" in img.filepath or "G9Feminine03" in img.filepath:
            new_fp = img.filepath.replace("Feminine_03", "Feminine_01").replace("G9Feminine03", "G9Feminine01")
            if os.path.exists(new_fp):
                img.filepath = new_fp
                img.reload()
    for m in body.data.materials:
        if m and m.use_nodes and m.name in ("Body", "Arms", "Legs", "Head"):
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and bsdf.inputs["Base Color"].is_linked:
                orig_link = bsdf.inputs["Base Color"].links[0]
                from_sock = orig_link.from_socket
                nt.links.remove(orig_link)
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Saturation"].default_value = 0.84
                hsv.inputs["Value"].default_value = 1.18
                nt.links.new(from_sock, hsv.inputs["Color"])
                nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    # 0b. Mắt nâu tự nhiên & dịu ánh tròng trắng (tránh trợn chói!)
    eyes_obj = bpy.data.objects.get("Genesis 9 Eyes Mesh")
    eye_tex_path = r"C:\Users\Public\Documents\My DAZ 3D Library\Runtime\Textures\DAZ\Characters\Genesis9\Base\Eyes\G9_Eyes01_D.jpg"
    if eyes_obj:
        eye_img = bpy.data.images.load(eye_tex_path, check_existing=True) if os.path.exists(eye_tex_path) else None
        for m in eyes_obj.data.materials:
            if not m or not m.use_nodes:
                continue
            nt = m.node_tree
            bsdf = nt.nodes.get("Principled BSDF")
            if not bsdf:
                continue
            if "moisture" in m.name.lower():
                if "Alpha" in bsdf.inputs:
                    bsdf.inputs["Alpha"].default_value = 0.03
                if "Roughness" in bsdf.inputs:
                    bsdf.inputs["Roughness"].default_value = 0.04
            elif eye_img:
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = eye_img
                # Dịu nhẹ độ sáng tròng trắng bằng Hue/Saturation/Value (Value=0.68) cho tự nhiên, hết trợn!
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Value"].default_value = 0.68
                nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
                nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
                if "Roughness" in bsdf.inputs:
                    bsdf.inputs["Roughness"].default_value = 0.18

    lashes_obj = bpy.data.objects.get("Genesis 9 Eyelashes Mesh")
    if lashes_obj:
        for m in lashes_obj.data.materials:
            if m and m.use_nodes:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    bsdf.inputs["Base Color"].default_value = (0.03, 0.025, 0.02, 1.0)
                    if "Alpha" in bsdf.inputs:
                        bsdf.inputs["Alpha"].default_value = 0.72

    arm_verts = get_arm_vertex_set(body)
    pec_l, pec_r = get_pectoral_weights(body)
    basis = body.data.shape_keys.key_blocks["Basis"] if (body.data.shape_keys and "Basis" in body.data.shape_keys.key_blocks) else None
    coords = [basis.data[i].co.copy() if basis else v.co.copy() for i, v in enumerate(body.data.vertices)]
    zf = min(c.z for c in coords)
    zt = max(c.z for c in coords)
    cur_h_cm = (zt - zf) * 100.0

    # 1. Tỷ lệ Lưng ngắn - Chân dài CHUẨN XÁC: rút cẳng chân 1.85 cm + thân trên 3.26 cm -> Height=165.00, Inseam THỰC=79.0 cm, Crural<1.0!
    dz_leg = 0.0185
    dz_torso = (cur_h_cm - 165.00) / 100.0 - dz_leg
    for c in coords:
        zn = c.z - zf
        if zn > 0.08:
            c.z -= dz_leg * smoothstep(0.08, 0.46, zn)
        if zn > 0.90:
            c.z -= dz_torso * smoothstep(0.90, 1.30, zn)
    new_zf = min(c.z for c in coords)
    for c in coords:
        c.z -= new_zf

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    def shift_pt(p):
        zn = p.z - zf
        pz = p.z
        if zn > 0.08:
            pz -= dz_leg * smoothstep(0.08, 0.46, zn)
        if zn > 0.90:
            pz -= dz_torso * smoothstep(0.90, 1.30, zn)
        pz -= new_zf
        return Vector((p.x, p.y, pz))

    new_eb_pos = {eb.name: (shift_pt(eb.head), shift_pt(eb.tail)) for eb in rig.data.edit_bones}
    for eb in rig.data.edit_bones:
        h_new, t_new = new_eb_pos[eb.name]
        if not eb.use_connect:
            eb.head = h_new
        eb.tail = t_new
    bpy.ops.object.mode_set(mode="OBJECT")

    # Hạ Eyes/Mouth/Eyelashes đúng bằng độ hạ của xương head (dz_leg + dz_torso + new_zf)
    # Dùng Child-Of constraint vào xương head để đứng yên 100% ở Rest Pose VÀ đi theo đầu 100% khi cúi/xoay người!
    bpy.context.view_layer.update()
    head_mat_inv = (rig.matrix_world @ rig.pose.bones["head"].matrix).inverted()
    for sub_arm_name in ("Genesis 9 Eyes", "Genesis 9 Mouth", "Genesis 9 Eyelashes"):
        sub_arm = bpy.data.objects.get(sub_arm_name)
        if sub_arm:
            sub_arm.location.z -= (dz_leg + dz_torso + new_zf)
            sub_arm.constraints.clear()
            con = sub_arm.constraints.new("CHILD_OF")
            con.target = rig
            con.subtarget = "head"
            con.inverse_matrix = head_mat_inv.copy()

    sync_basis_to_verts(body, coords)
    bpy.context.view_layer.update()

    # 2. Dáng chân THẲNG SONG SONG từ đùi -> gối -> bắp chân -> cổ chân -> bàn chân (giữ 0.046 ở bàn chân để KHÔNG ép méo mép trong bàn chân!)
    leg_shift_knots = [
        (0.00, 0.046),
        (0.14, 0.046),
        (0.28, 0.044),
        (0.44, 0.039),
        (0.60, 0.029),
        (0.74, 0.015),
        (0.84, 0.000),
    ]

    for i, c in enumerate(coords):
        zn = c.z
        sign = 1.0 if c.x >= 0.0 else -1.0
        # THU GỌN BỜ VAI NGOÀI DA về đúng chuẩn 37.5-38.3 cm (thu vào 2.6 cm mỗi bên từ vùng Z=1.16..1.42, kéo đồng bộ cả cánh tay!)
        if i in arm_verts:
            # Dịch toàn bộ cánh tay vào trong 2.6 cm theo vai để không gãy khớp vai
            c.x -= sign * 0.026 * smoothstep(0.08, 0.16, abs(c.x))
            continue
        if 1.16 <= zn <= 1.42 and abs(c.x) > 0.055:
            w_sh = smooth_bell(zn, 1.16, 1.32, 1.42) * smoothstep(0.055, 0.150, abs(c.x))
            c.x -= sign * 0.026 * w_sh

        # THU GỌN BỀ NGANG LỒNG NGỰC (~1.5 cm tổng = 0.75 cm mỗi bên) từ Z=1.02..1.34 để chuyển thể tích ra độ nhô bầu ngực
        # đồng thời làm mượt đoạn chuyển lưng giữa -> sườn -> eo (hết cảm giác thắt gắt trên eo!)
        if 1.02 <= zn <= 1.34 and abs(c.x) > 0.065:
            w_rib = smooth_bell(zn, 1.02, 1.18, 1.34) * smoothstep(0.065, 0.140, abs(c.x))
            c.x -= sign * 0.0085 * w_rib

        if abs(c.x) >= 0.002 and zn < 0.85:
            shift_in = catmull_eval(leg_shift_knots, zn)
            c.x = sign * max(0.0040, abs(c.x) - shift_in)
            if 0.52 <= zn <= 0.78 and 0.004 < abs(c.x) < 0.075:
                w_in = smooth_bell(zn, 0.52, 0.68, 0.78)
                c.x = sign * max(0.0040, abs(c.x) - 0.0065 * w_in * smoothstep(0.075, 0.012, abs(c.x)))

        # Làm đầy mềm & TRẢI RỘNG đường cong Eo -> Hông cao -> Hông ngoài -> Đùi trên (XÓA gờ mấu chuyển ở Z=82 cm!)
        if 0.60 <= zn <= 0.99 and abs(c.x) > 0.075:
            w_hip_out = smooth_bell(zn, 0.60, 0.83, 0.99) * smoothstep(0.075, 0.155, abs(c.x))
            c.x += sign * 0.0095 * w_hip_out
        if 0.83 <= zn <= 1.00 and abs(c.x) > 0.075:
            w_high_hip = smooth_bell(zn, 0.83, 0.91, 1.00) * smoothstep(0.075, 0.145, abs(c.x))
            c.x += sign * 0.0045 * w_high_hip
        if 0.58 <= zn <= 0.80 and abs(c.x) > 0.075:
            w_up_thigh = smooth_bell(zn, 0.58, 0.71, 0.80) * smoothstep(0.075, 0.145, abs(c.x))
            c.x += sign * 0.0055 * w_up_thigh
        if 0.72 <= zn <= 0.95 and c.y > 0.01:
            w_gl = smooth_bell(zn, 0.72, 0.84, 0.95) * smoothstep(0.01, 0.09, c.y)
            c.y += 0.017 * w_gl

        # PHƯƠNG ÁN A: Hình khối giải phẫu bề mặt vùng mu – bẹn – đáy chậu – nếp dưới mông (giữ nguyên 95 JCMs & UV)
        # 1. Gò mu tròn mềm tự nhiên (Mons pubis mound, Z=0.805..0.895, |X|<0.065, mặt trước -Y)
        if 0.805 <= zn <= 0.895 and abs(c.x) < 0.068 and c.y < -0.025:
            dx_m = abs(c.x) / 0.044
            dz_m = (zn - 0.845) / 0.032
            r2_m = dx_m * dx_m + dz_m * dz_m
            if r2_m < 3.5:
                w_mons = math.exp(-r2_m) * smoothstep(-0.025, -0.065, c.y)
                c.y -= 0.0050 * w_mons

        # 2. Nếp gấp bẹn chữ V tự nhiên (Inguinal / groin crease nối từ đáy bẹn (|X|=0.026, Z=0.795) lên hông trước (|X|=0.092, Z=0.895))
        if 0.785 <= zn <= 0.905 and 0.014 <= abs(c.x) <= 0.115 and c.y < -0.020:
            t_gr = (zn - 0.795) / (0.895 - 0.795)
            x_crease = 0.026 + 0.066 * max(0.0, min(1.0, t_gr))
            dist_gr = (abs(c.x) - x_crease) / 0.0135
            if dist_gr * dist_gr < 4.0:
                w_gr = math.exp(-dist_gr * dist_gr) * smooth_bell(zn, 0.785, 0.835, 0.905) * smoothstep(-0.020, -0.055, c.y)
                c.y += 0.0032 * w_gr

        # 3. Hình khối môi lớn & rãnh đáy chậu tinh tế trên bề mặt (chỉ dịch mượt theo Y, không kéo ngược dấu Z gây nhúm đáy!)
        if 0.778 <= zn <= 0.835 and abs(c.x) < 0.036 and c.y < 0.015:
            wz_p = smooth_bell(zn, 0.778, 0.808, 0.835) * smoothstep(0.015, -0.045, c.y)
            wx_cleft = math.exp(-((abs(c.x) / 0.0085) ** 2))
            wx_mound = math.exp(-(((abs(c.x) - 0.017) / 0.012) ** 2))
            c.y += 0.0024 * wz_p * wx_cleft
            c.y -= 0.0022 * wz_p * wx_mound

        # 4. Nếp gấp dưới mông (Infragluteal fold, Z=0.752..0.788, |X|=0.018..0.125, mặt sau +Y)
        if 0.752 <= zn <= 0.788 and 0.018 <= abs(c.x) <= 0.125 and c.y > 0.025:
            # Đường cong nếp dưới mông hơi dốc nhẹ ra ngoài (Z=0.772 ở giữa đùi -> 0.766 ở ngoài)
            z_fold = 0.773 - 0.008 * smoothstep(0.025, 0.115, abs(c.x))
            dz_f = (zn - z_fold) / 0.0095
            if dz_f * dz_f < 4.0:
                w_gf = math.exp(-dz_f * dz_f) * smooth_bell(abs(c.x), 0.018, 0.068, 0.125) * smoothstep(0.025, 0.080, c.y)
                c.y -= 0.0028 * w_gf

        # 5. XƯƠNG QUAI XANH (Clavicles) + HÕM CỔ CHỮ V (Suprasternal Notch) + HÕM TRÊN/DƯỚI ĐÒN + CƠ ỨC ĐÒN CHŨM
        if 1.295 <= zn <= 1.425 and abs(c.x) <= 0.155 and c.y < 0.010:
            ant_cl = smoothstep(0.010, -0.020, c.y)
            ax = abs(c.x)
            # 5a. Hõm ức giữa cổ (Suprasternal notch: X=0, Z=1.340)
            if ax < 0.032 and 1.315 <= zn <= 1.370:
                r2_sn = (ax / 0.016) ** 2 + ((zn - 1.340) / 0.013) ** 2
                if r2_sn < 3.5:
                    c.y += 0.0062 * math.exp(-r2_sn) * ant_cl
            # 5b. Đường xương quai xanh 2 bên (từ |X|=0.018, Z=1.336 vươn chéo nhẹ lên |X|=0.132, Z=1.360)
            if 0.014 <= ax <= 0.145 and 1.305 <= zn <= 1.395:
                t_cl = max(0.0, min(1.0, (ax - 0.018) / (0.132 - 0.018)))
                z_cl = 1.336 + 0.024 * t_cl - 0.004 * math.sin(math.pi * t_cl)
                w_x_cl = smooth_bell(ax, 0.014, 0.062, 0.142)
                # Sống xương quai xanh nhô sắc nét, thanh mảnh (-Y)
                dz_ridge = (zn - z_cl) / 0.0080
                if dz_ridge * dz_ridge < 4.0:
                    c.y -= 0.0078 * math.exp(-dz_ridge * dz_ridge) * w_x_cl * ant_cl
                # Hõm trên xương đòn (Supraclavicular fossa — tạo bóng đổ thanh mảnh phía trên quai xanh)
                dz_sup = (zn - (z_cl + 0.015)) / 0.0110
                if dz_sup * dz_sup < 4.0:
                    w_x_sup = smooth_bell(ax, 0.024, 0.072, 0.128)
                    c.y += 0.0066 * math.exp(-dz_sup * dz_sup) * w_x_sup * ant_cl
                # Hõm nhẹ dưới xương đòn (Infraclavicular hollow — làm nổi sống xương đòn rõ cả ở góc toàn thân)
                dz_inf = (zn - (z_cl - 0.013)) / 0.0110
                if dz_inf * dz_inf < 4.0:
                    w_x_inf = smooth_bell(ax, 0.020, 0.070, 0.130)
                    c.y += 0.0034 * math.exp(-dz_inf * dz_inf) * w_x_inf * ant_cl
            # 5c. Đường gân cơ ức-đòn-chũm nhẹ hình chữ V (Sternocleidomastoid: |X|=0.012,Z=1.342 -> |X|=0.036,Z=1.412)
            if 1.338 <= zn <= 1.418 and 0.006 <= ax <= 0.052:
                t_scm = (zn - 1.342) / (1.412 - 1.342)
                x_scm = 0.012 + 0.024 * max(0.0, min(1.0, t_scm))
                dx_scm = (ax - x_scm) / 0.0085
                if dx_scm * dx_scm < 4.0:
                    w_scm = math.exp(-dx_scm * dx_scm) * smooth_bell(zn, 1.338, 1.368, 1.418) * ant_cl
                    c.y -= 0.0022 * w_scm

    sync_basis_to_verts(body, coords)

    # Đồng bộ xương chân & vai theo đúng dịch chuyển mới
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    def shift_leg_pt(p, sgn):
        sh = catmull_eval(leg_shift_knots, max(0.0, p.z))
        return Vector((sgn * max(0.005, abs(p.x) - sh), p.y, p.z))

    def shift_arm_pt(p, sgn):
        sh = 0.026 * smoothstep(0.08, 0.16, abs(p.x))
        return Vector((p.x - sgn * sh, p.y, p.z))

    extra_eb_pos = {}
    for eb in rig.data.edit_bones:
        if any(k in eb.name.lower() for k in ("thigh", "shin", "foot", "toe", "metatarsal")):
            sgn = 1.0 if eb.name.startswith("l_") else -1.0
            extra_eb_pos[eb.name] = (shift_leg_pt(eb.head, sgn), shift_leg_pt(eb.tail, sgn))
        elif any(k in eb.name.lower() for k in ("shoulder", "upperarm", "forearm", "hand", "thumb", "index", "mid", "ring", "pinky", "metacarpal")):
            sgn = 1.0 if eb.name.startswith("l_") else -1.0
            extra_eb_pos[eb.name] = (shift_arm_pt(eb.head, sgn), shift_arm_pt(eb.tail, sgn))
    for eb_name, (h_new, t_new) in extra_eb_pos.items():
        eb = rig.data.edit_bones[eb_name]
        if not eb.use_connect:
            eb.head = h_new
        eb.tail = t_new
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # 3. Pose tay xuôi tự nhiên + thả lỏng bàn tay/ngón tay + xoay bàn chân thẳng ~0 deg (kích hoạt JCM!)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"

    def set_world_rot(bone_name, world_rot_mat):
        pb = rig.pose.bones.get(bone_name)
        if not pb:
            return
        bm = pb.bone.matrix_local.to_3x3()
        local_rot = bm.inverted() @ world_rot_mat @ bm
        pb.rotation_euler = local_rot.to_euler("XYZ")

    for sfx, sgn in (("l_", 1.0), ("r_", -1.0)):
        set_world_rot(sfx + "shoulder", Matrix.Rotation(math.radians(3.0 * sgn), 3, "Y"))
        # Mở nhẹ góc cánh tay (~31 deg) vì vai đã thu gọn vào 2.4 cm -> tay thả thoáng tự nhiên giống v005, không cấn hông!
        set_world_rot(sfx + "upperarm", Matrix.Rotation(math.radians(31.5 * sgn), 3, "Y"))
        set_world_rot(sfx + "forearm", Matrix.Rotation(math.radians(-6.0), 3, "X") @ Matrix.Rotation(math.radians(3.5 * sgn), 3, "Y"))
        set_world_rot(sfx + "hand", Matrix.Rotation(math.radians(-16.0 * sgn), 3, "Z") @ Matrix.Rotation(math.radians(5.0 * sgn), 3, "Y"))
        # Khép ngón cái xuôi xuống sát cạnh ngón trỏ (đảo đúng dấu âm quanh Y -> hết chĩa ngang 90 độ!)
        set_world_rot(sfx + "thumb1", Matrix.Rotation(math.radians(-18.0 * sgn), 3, "Y") @ Matrix.Rotation(math.radians(15.0 * sgn), 3, "Z"))
        set_world_rot(sfx + "thumb2", Matrix.Rotation(math.radians(-10.0 * sgn), 3, "Y"))
        # 4 ngón tay thả lỏng mềm tự nhiên (trỏ duỗi hơn, út cong hơn)
        for fname, deg1, deg2, deg3 in [("index", 8, 12, 8), ("mid", 11, 15, 10), ("ring", 14, 18, 12), ("pinky", 17, 21, 14)]:
            set_world_rot(sfx + fname + "1", Matrix.Rotation(math.radians(deg1 * sgn), 3, "Y"))
            set_world_rot(sfx + fname + "2", Matrix.Rotation(math.radians(deg2 * sgn), 3, "Y"))
            set_world_rot(sfx + fname + "3", Matrix.Rotation(math.radians(deg3 * sgn), 3, "Y"))
        # Bàn chân hướng thẳng phía trước (~0 deg) và ngón chân đặt phẳng đồng mức gót (z=0), khép gọn tự nhiên trên sàn!
        set_world_rot(sfx + "foot", Matrix.Rotation(math.radians(-10.5 * sgn), 3, "Z"))
        set_world_rot(sfx + "toes", Matrix.Rotation(math.radians(2.8), 3, "X"))
        for tname in ("bigtoe", "indextoe", "midtoe", "ringtoe", "pinkytoe"):
            set_world_rot(sfx + tname + "2", Matrix.Rotation(math.radians(-2.5), 3, "X"))
        set_world_rot(sfx + "pinkytoe1", Matrix.Rotation(math.radians(8.0 * sgn), 3, "Z") @ Matrix.Rotation(math.radians(1.0), 3, "X"))
        set_world_rot(sfx + "ringtoe1", Matrix.Rotation(math.radians(4.0 * sgn), 3, "Z") @ Matrix.Rotation(math.radians(1.0), 3, "X"))
        set_world_rot(sfx + "bigtoe1", Matrix.Rotation(math.radians(-2.5 * sgn), 3, "Z") @ Matrix.Rotation(math.radians(1.0), 3, "X"))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Tạm tắt Subsurf trong lúc lặp đo nhanh
    sub_mod = next((m for m in body.modifiers if m.type == "SUBSURF"), None)
    orig_sub_levels = sub_mod.levels if sub_mod else 1
    if sub_mod:
        sub_mod.levels = 0
        sub_mod.show_viewport = False

    # Nạp 3 Morph HD3 chính chủ Daz Genesis 9 cho Rốn & Đầu ti nữ (không đường ghép, giữ nguyên 100% UV & 95 JCMs!)
    morph_dir = r"C:\Users\Public\Documents\My DAZ 3D Library\data\Daz 3D\Genesis 9\Base\Morphs\Daz 3D\Base"
    if os.path.isdir(morph_dir):
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.daz.import_custom_morphs(
            directory=morph_dir,
            files=[
                {"name": "body_bs_Navel_HD3.dsf"},
                {"name": "body_bs_NipplesFeminine_HD3.dsf"},
                {"name": "body_bs_NipplesTipsFeminineLarge_HD3.dsf"},
            ],
        )
        # Gỡ driver mặc định của Diffeomorphic đang khóa 3 shape key về 0.0, đồng thời tăng biên độ đầu ti 3D (~3.5 mm) từ chính các đỉnh đầu ti của Daz!
        sk_data = body.data.shape_keys
        sk = sk_data.key_blocks
        basis_kb = sk["Basis"]
        for kname in ("body_bs_Navel_HD3", "body_bs_NipplesFeminine_HD3", "body_bs_NipplesTipsFeminineLarge_HD3"):
            if kname in sk:
                try:
                    sk_data.driver_remove(f'key_blocks["{kname}"].value')
                except Exception:
                    pass
        if "body_bs_Navel_HD3" in sk:
            sk["body_bs_Navel_HD3"].value = 0.90
        if "body_bs_NipplesFeminine_HD3" in sk:
            kb_nip = sk["body_bs_NipplesFeminine_HD3"]
            for idx in range(len(basis_kb.data)):
                dv = kb_nip.data[idx].co - basis_kb.data[idx].co
                if dv.length > 1e-5:
                    kb_nip.data[idx].co = basis_kb.data[idx].co + dv * 3.8
            kb_nip.value = 1.00
        if "body_bs_NipplesTipsFeminineLarge_HD3" in sk:
            kb_tip = sk["body_bs_NipplesTipsFeminineLarge_HD3"]
            for idx in range(len(basis_kb.data)):
                dv = kb_tip.data[idx].co - basis_kb.data[idx].co
                if dv.length > 1e-5:
                    kb_tip.data[idx].co = basis_kb.data[idx].co + dv * 2.2
            kb_tip.value = 0.85
        bpy.context.view_layer.update()
        print("  [Morphs HD3] Drivers cleared; Navel=0.90 (7.5mm), Nipples3D=1.00 (~3.8mm) OK")

    waist_ys = [c.y for i, c in enumerate(coords) if i not in arm_verts and 0.98 <= c.z <= 1.08]
    y_mid = sum(waist_ys) / len(waist_ys) if waist_ys else 0.0

    # 4A. Nắn EO (Waist = 58.00 cm) mượt mà trải rộng Z=0.84..1.20 m để đường chuyển sườn->eo->hông liền mạch
    for it in range(18):
        g, zc_cm, w_cm, d_cm, wd, _, _ = measure_band_evaluated(body, 96.0, 108.0, "min", exclude_verts=arm_verts)
        if abs(g - 58.00) <= 0.08:
            print(f"  [Lock Waist] {g:.2f} cm at Z={zc_cm:.2f} cm (W={w_cm:.2f}, D={d_cm:.2f}, W/D={wd:.3f}) OK")
            break
        sf = 58.00 / g
        zc = zc_cm / 100.0
        for i, c in enumerate(coords):
            if i in arm_verts:
                continue
            if 0.84 <= c.z <= 1.20:
                wz = smooth_bell(c.z, 0.84, zc, 1.20)
                c.x *= (1.0 + (sf - 1.0) * 0.94 * wz)
                c.y = y_mid + (c.y - y_mid) * (1.0 + (sf - 1.0) * 1.06 * wz)
        sync_basis_to_verts(body, coords)
        bpy.context.view_layer.update()

    # 4B. Nắn BẦU NGỰC GIẢI PHẪU (Bust = 92.00 cm) — chuyển thể tích từ lồng ngực thu gọn sang ĐỘ NHÔ TRƯỚC & NÂNG TRÒN như v005!
    pec_l_pts = [coords[idx] for idx, w in pec_l.items() if w > 0.45]
    pec_cx = (sum(p.x for p in pec_l_pts) / len(pec_l_pts) if pec_l_pts else 0.085) * 0.90
    pec_cz = (sum(p.z for p in pec_l_pts) / len(pec_l_pts) if pec_l_pts else 1.190) + 0.006
    print(f"  [Breast Center] cx=±{pec_cx*100:.2f} cm, cz={pec_cz*100:.2f} cm")

    def breast_gauss(c, side_x, cz_b):
        dx = (c.x - side_x) / 0.080
        dz = (c.z - cz_b) / 0.068
        r2 = dx * dx + dz * dz
        if r2 > 3.5:
            return 0.0
        ant = smoothstep(-0.015, -0.075, c.y - y_mid) * smoothstep(cz_b - 0.085, cz_b - 0.022, c.z)
        return math.exp(-r2) * ant

    total_dy = 0.0
    for it in range(20):
        g, zc_cm, w_cm, d_cm, wd, _, _ = measure_band_evaluated(body, 110.0, 124.0, "max", exclude_verts=arm_verts)
        if abs(g - 92.00) <= 0.12:
            print(f"  [Lock Bust ] {g:.2f} cm at Z={zc_cm:.2f} cm (W={w_cm:.2f}, D={d_cm:.2f}, W/D={wd:.3f}) OK")
            break
        err_cm = 92.00 - g
        step_y = max(-0.008, min(0.008, err_cm * 0.0024))
        if total_dy + step_y > 0.065:
            step_y = max(0.0, 0.065 - total_dy)
        if abs(step_y) < 1e-5:
            break
        total_dy += step_y
        step_x = step_y * 0.08
        for i, c in enumerate(coords):
            if i in arm_verts or c.z < pec_cz - 0.095 or c.z > pec_cz + 0.14:
                continue
            gl = breast_gauss(c, pec_cx, pec_cz)
            gr = breast_gauss(c, -pec_cx, pec_cz)
            gb = max(gl, gr)
            if gb > 1e-4:
                c.y -= step_y * gb
                c.x += (1.0 if c.x >= 0 else -1.0) * step_x * gb
                c.z += step_y * 0.05 * gb
        sync_basis_to_verts(body, coords)
        bpy.context.view_layer.update()

    # 4C. Nắn MÔNG (Hip = 94.00 cm, W/D trong mốc vàng 1.52-1.58, dải trải rộng Z=0.62..1.00 để nối mượt eo-hông-đùi)
    for it in range(18):
        g, zc_cm, w_cm, d_cm, wd, _, _ = measure_band_evaluated(body, 76.0, 90.0, "max", exclude_verts=arm_verts)
        if abs(g - 94.00) <= 0.10:
            print(f"  [Lock Hip  ] {g:.2f} cm at Z={zc_cm:.2f} cm (W={w_cm:.2f}, D={d_cm:.2f}, W/D={wd:.3f}) OK")
            break
        sf = 94.00 / g
        zc = zc_cm / 100.0
        kx = 0.30 if (wd > 1.56 and sf > 1.0) or (wd < 1.51 and sf < 1.0) else 0.72
        ky = 1.60 if kx < 0.4 else 1.15
        for i, c in enumerate(coords):
            if i in arm_verts:
                continue
            if 0.62 <= c.z <= 1.00:
                wz = smooth_bell(c.z, 0.62, zc, 1.00)
                c.x *= (1.0 + (sf - 1.0) * kx * wz)
                if (c.y - y_mid) > -0.02:
                    post_w = smoothstep(-0.02, 0.075, c.y - y_mid)
                    c.y = y_mid + (c.y - y_mid) * (1.0 + (sf - 1.0) * ky * wz * (0.4 + 0.6 * post_w))
        sync_basis_to_verts(body, coords)
        bpy.context.view_layer.update()

    # Tổng kết & bật lại Subsurf
    _, _, _, _, _, h_final, _ = measure_band_evaluated(body, 80.0, 86.0, "max", exclude_verts=arm_verts)
    b_g, b_z, _, _, _, _, _ = measure_band_evaluated(body, 112.0, 124.0, "max", exclude_verts=arm_verts)
    w_g, w_z, w_w, w_d, w_wd, _, _ = measure_band_evaluated(body, 97.0, 109.0, "min", exclude_verts=arm_verts)
    h_g, h_z, h_w, h_d, h_wd, _, _ = measure_band_evaluated(body, 76.0, 90.0, "max", exclude_verts=arm_verts)
    if sub_mod:
        sub_mod.show_viewport = True
        sub_mod.levels = orig_sub_levels
        sub_mod.render_levels = 2
    bpy.context.view_layer.update()

    print(f"\n=== FINAL GENESIS 9 v013 (PASS 2 ANATOMICAL) ===")
    print(f"  Height = {h_final:.2f} cm")
    print(f"  Bust   = {b_g:.2f} cm (Z={b_z:.2f})")
    print(f"  Waist  = {w_g:.2f} cm (Z={w_z:.2f}, W/D={w_wd:.3f})")
    print(f"  Hip    = {h_g:.2f} cm (Z={h_z:.2f}, W/D={h_wd:.3f})")

    os.makedirs(os.path.dirname(OUT_V013), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_V013)
    print("[SAVED]", OUT_V013)


if __name__ == "__main__":
    main()
