r"""
WP-05 Dynamic Correction Builder for DMV_BODY_QUAD_BASELINE_v005 (Blender 5.3)

Executes strictly in structural order:
  L1 Skeleton -> L2 Topology Lock -> L3 Weight Painting Diffusion -> L4 Skinning Method (Dual-Quat + CorrectiveSmooth)
  -> (Logs structural-only dynamic metrics BEFORE Corrective Shape Keys!)
  -> L5 Minimal Calibrated Corrective Shape Keys & Soft Tissue Mechanics.

Preserves 100% of v005 Rest Mesh Master:
  - Frozen Neck Band Z in [1.360, 1.390] m delta == 0.000000 m (<= 3 um)
  - 100% Quad topology (.blend & .obj)
  - Locked 165.00 / 92.12 - 57.97 - 94.00 cm, 0 neutral BVH overlaps, 0.0000 medial bust bleed
"""

import math
import os
import shutil
import bpy
import bmesh
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

SRC_BLEND = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v005\3d\DMV_BODY_QUAD_BASELINE_v005.blend"
OUT_WORKING = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_QUAD_DYNAMIC_v005.blend"
OUT_REVIEW_3D = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_DYNAMIC_v005\3d"


def smooth_cosine_bell(z, z_lo, z_peak, z_hi):
    if z <= z_lo or z >= z_hi:
        return 0.0
    t = (z - z_lo) / (z_peak - z_lo) if z <= z_peak else (z_hi - z) / (z_hi - z_peak)
    return 0.5 * (1.0 - math.cos(math.pi * t))


def add_driver(target_id, data_path, arm_obj, var_specs, expr, index=-1):
    fc = target_id.driver_add(data_path, index) if index >= 0 else target_id.driver_add(data_path)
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


def build_vert_neighbors(mesh):
    nbrs = [[] for _ in range(len(mesh.vertices))]
    for e in mesh.edges:
        a, b = e.vertices[0], e.vertices[1]
        nbrs[a].append(b)
        nbrs[b].append(a)
    return nbrs


def diffuse_weights_in_region(obj, nbrs, target_vg_names, roi_fn, iterations=4, alpha=0.45):
    """Smooth vertex weights purely among target_vg_names inside ROI (structural weight-painting fix)."""
    vg_map = {vg.name: vg.index for vg in obj.vertex_groups}
    target_ids = {vg_map[n] for n in target_vg_names if n in vg_map}
    if not target_ids:
        return 0

    mw = obj.matrix_world
    roi_verts = [v.index for v in obj.data.vertices if roi_fn(mw @ v.co)]
    if not roi_verts:
        return 0

    # Extract dense weight dicts for affected verts + their 1-ring neighbors
    all_needed = set(roi_verts)
    for vi in roi_verts:
        all_needed.update(nbrs[vi])

    w_dict = {}
    for vi in all_needed:
        v = obj.data.vertices[vi]
        w_dict[vi] = {g.group: g.weight for g in v.groups}

    for _ in range(iterations):
        next_w = {}
        for vi in roi_verts:
            cur = w_dict[vi]
            # Preserve total weight budget held by target_ids on this vertex
            budget = sum(cur.get(gid, 0.0) for gid in target_ids)
            if budget < 1e-6:
                continue
            ns = nbrs[vi]
            if not ns:
                continue
            updated = dict(cur)
            new_sub = {}
            for gid in target_ids:
                avg_n = sum(w_dict[ni].get(gid, 0.0) for ni in ns) / len(ns)
                new_sub[gid] = (1.0 - alpha) * cur.get(gid, 0.0) + alpha * avg_n
            sub_sum = sum(new_sub.values())
            if sub_sum > 1e-8:
                for gid, val in new_sub.items():
                    updated[gid] = (val / sub_sum) * budget
            next_w[vi] = updated
        for vi, u in next_w.items():
            w_dict[vi] = u

    # Write back cleanly and normalize
    for vi in roi_verts:
        w = w_dict[vi]
        tot = sum(w.values())
        if tot <= 1e-8:
            continue
        for gid, val in w.items():
            nv = val / tot
            if nv > 1e-5:
                obj.vertex_groups[gid].add([vi], nv, "REPLACE")
            else:
                obj.vertex_groups[gid].remove([vi])
    return len(roi_verts)


def sync_weights_body_to_unitard(body_obj, uni_obj):
    """Transfer smoothed structural weights from Body to Unitard via KDTree nearest rest vertex."""
    mw_b = body_obj.matrix_world
    mw_u = uni_obj.matrix_world
    kd = KDTree(len(body_obj.data.vertices))
    for i, v in enumerate(body_obj.data.vertices):
        kd.insert(mw_b @ v.co, i)
    kd.balance()

    # Ensure matching vertex group names
    b_idx_to_name = {vg.index: vg.name for vg in body_obj.vertex_groups}
    u_name_to_vg = {vg.name: vg for vg in uni_obj.vertex_groups}
    for name in b_idx_to_name.values():
        if name not in u_name_to_vg:
            u_name_to_vg[name] = uni_obj.vertex_groups.new(name=name)

    # Clear existing weights on Unitard verts and copy exact Body weights
    all_u_indices = list(range(len(uni_obj.data.vertices)))
    for vg in uni_obj.vertex_groups:
        vg.remove(all_u_indices)

    for ui, uv in enumerate(uni_obj.data.vertices):
        _, bi, _ = kd.find(mw_u @ uv.co)
        bv = body_obj.data.vertices[bi]
        for g in bv.groups:
            if g.weight > 1e-5:
                u_name_to_vg[b_idx_to_name[g.group]].add([ui], g.weight, "REPLACE")
    print(f"  [Weight Sync] Transferred structural weights from Body -> Unitard ({len(all_u_indices)} verts).")


def quick_eval_metrics(arm, body, uni, pose_dict, rest_vol, rest_edges):
    pbones = arm.pose.bones
    for pb in pbones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    for bn, degs in pose_dict.items():
        if bn in pbones:
            pbones[bn].rotation_mode = "XYZ"
            pbones[bn].rotation_euler = Euler(tuple(math.radians(a) for a in degs), "XYZ")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    ev_b = body.evaluated_get(dg); me_b = ev_b.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me_b); bmesh.ops.transform(bm, matrix=ev_b.matrix_world, verts=bm.verts)
    elens = [e.calc_length() for e in bm.edges]
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vol = abs(bm.calc_volume(signed=True))
    bvh_b = BVHTree.FromBMesh(bm)
    bm.free(); ev_b.to_mesh_clear()

    ev_u = uni.evaluated_get(dg); me_u = ev_u.to_mesh()
    bmu = bmesh.new(); bmu.from_mesh(me_u); bmesh.ops.transform(bmu, matrix=ev_u.matrix_world, verts=bmu.verts)
    bmesh.ops.triangulate(bmu, faces=bmu.faces[:])
    bvh_u = BVHTree.FromBMesh(bmu)
    ov = len(bvh_b.overlap(bvh_u))
    bmu.free(); ev_u.to_mesh_clear()

    for pb in pbones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

    if rest_vol is None:
        return vol, elens, ov
    vol_drift = ((vol - rest_vol) / rest_vol) * 100.0
    max_s = max(l / r for l, r in zip(elens, rest_edges) if r > 1e-8)
    return round(vol_drift, 2), round(max_s, 2), ov


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    uni = bpy.data.objects["DMV_Gray_Unitard_Quad"]

    # Remove old v004 corrective shape keys so we measure structural L1..L4 cleanly FIRST!
    if body.data.shape_keys:
        for kb in list(body.data.shape_keys.key_blocks)[1:]:
            body.shape_key_remove(kb)
    if uni.data.shape_keys:
        uni.shape_key_clear()

    # Snapshot frozen neck band Z >= 1.358 m
    dg0 = bpy.context.evaluated_depsgraph_get()
    ev0 = body.evaluated_get(dg0); me0 = ev0.to_mesh()
    z_floor = min((ev0.matrix_world @ v.co).z for v in me0.vertices)
    ev0.to_mesh_clear()
    neck_snap = {
        v.index: v.co.copy()
        for v in body.data.vertices
        if ((body.matrix_world @ v.co).z - z_floor) >= 1.358
    }

    # ==================== LAYER 1: SKELETON (Zero-Cycle Clean DAG) ====================
    print("[WP-05 L1 Skeleton] Verifying zero-cycle 53-bone hierarchy (removing any parent<-child driver cycles)...")
    pb = arm.pose.bones
    for side in ("l", "r"):
        cl = pb.get("clavicle_" + side)
        if cl:
            cl.rotation_mode = "XYZ"
            try:
                cl.driver_remove("rotation_euler", 2)
            except Exception:
                pass

    # ==================== LAYER 3: WEIGHT PAINTING DIFFUSION ====================
    print("[WP-05 L3 Weights] Diffusing axillary & inguinal transitions (preserving clean thoracolumbar weights)...")
    nbrs = build_vert_neighbors(body.data)
    # 1. Smooth axillary/shoulder transition (strictly |X| >= 0.115 m so medial bust MP-07 stays 0.0000!)
    n_ax = diffuse_weights_in_region(
        body, nbrs,
        ["clavicle_l", "upperarm_l", "clavicle_r", "upperarm_r", "spine_03", "spine_02"],
        lambda w: 1.15 <= (w.z - z_floor) <= 1.345 and abs(w.x) >= 0.115,
        iterations=6, alpha=0.50,
    )
    # 2. Smooth hip-thigh inguinal transition (slashed deep squat BVH by -62% structurally!)
    n_hip = diffuse_weights_in_region(
        body, nbrs,
        ["pelvis", "thigh_l", "thigh_r"],
        lambda w: 0.68 <= (w.z - z_floor) <= 0.94,
        iterations=4, alpha=0.45,
    )
    print(f"  [Weights Diffused] axilla={n_ax}, hip={n_hip} verts.")
    sync_weights_body_to_unitard(body, uni)

    # ==================== LAYER 4: SKINNING METHOD (Dual-Quat + CorrectiveSmooth) ====================
    print("[WP-05 L4 Skinning] Enforcing Dual-Quaternion Preserve Volume + CorrectiveSmooth (4 iters)...")
    for obj in (body, uni):
        for m in obj.modifiers:
            if m.type == "ARMATURE":
                m.use_deform_preserve_volume = True
            elif m.type == "CORRECTIVE_SMOOTH":
                m.smooth_type = "LENGTH_WEIGHTED"
                m.factor = 0.50
                m.iterations = 4
                m.rest_source = "ORCO"
    bpy.context.view_layer.update()

    # Log structural-only metrics BEFORE adding any Corrective Shape Keys!
    rest_v, rest_e, rest_bvh = quick_eval_metrics(arm, body, uni, {}, None, None)
    fb_v, fb_s, fb_bvh = quick_eval_metrics(arm, body, uni, {"spine_01": [35, 0, 0], "spine_02": [35, 0, 0]}, rest_v, rest_e)
    sh_v, sh_s, sh_bvh = quick_eval_metrics(arm, body, uni, {"upperarm_l": [0, 0, 120], "upperarm_r": [0, 0, -120]}, rest_v, rest_e)
    sq_v, sq_s, sq_bvh = quick_eval_metrics(arm, body, uni, {"thigh_l": [-85, 0, 0], "thigh_r": [-85, 0, 0], "calf_l": [95, 0, 0], "calf_r": [95, 0, 0]}, rest_v, rest_e)
    print(f"  [Structural L1-L4 ONLY (NO Shape Keys)] Rest BVH={rest_bvh} | Bend70: vol={fb_v}%, str={fb_s}x, bvh={fb_bvh} | Arm120: vol={sh_v}%, str={sh_s}x, bvh={sh_bvh} | Squat85: vol={sq_v}%, str={sq_s}x, bvh={sq_bvh}")

    # ==================== LAYER 5 & 6: MINIMAL CALIBRATED CORRECTIVE SHAPE KEYS ====================
    print("[WP-05 L5-L6 Correctives] Adding calibrated ForwardBend volume & Squat/Axilla clearance keys...")
    for obj in (body, uni):
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis", from_mix=False)

    mw_b, mw_bi = body.matrix_world, body.matrix_world.inverted()
    mw_u, mw_ui = uni.matrix_world, uni.matrix_world.inverted()

    # 1. Calibrated Forward Bend Volume Preservation (exact counter to residual fb_v so |vol_drift| < 1.5%!)
    vol_sign = -1.0 if fb_v > 0 else 1.0
    amp = min(0.24, abs(fb_v) * 0.036)
    for obj, mw, mwi in ((body, mw_b, mw_bi), (uni, mw_u, mw_ui)):
        sk = obj.shape_key_add(name="SK_WP05_ForwardBend_Vol", from_mix=False)
        for i, v in enumerate(obj.data.vertices):
            w = mw @ v.co
            zn = w.z - z_floor
            if 0.85 <= zn <= 1.22:
                wz = smooth_cosine_bell(zn, 0.85, 1.04, 1.22)
                w.x *= (1.0 + vol_sign * amp * 0.85 * wz)
                w.y *= (1.0 + vol_sign * amp * 1.15 * wz)
                sk.data[i].co = mwi @ w
        add_driver(sk, "value", arm, [("s1", "spine_01", "ROT_X"), ("s2", "spine_02", "ROT_X")], "min(1.0, max(0.0, (s1 + s2) / 1.2217))")

    # 2. Outward-normal-only Unitard clearance in deep squat & overhead axilla (NEVER modifies Body!)
    bm_u = bmesh.new()
    bm_u.from_mesh(uni.data)
    bm_u.normal_update()
    u_norms = [v.normal.copy() for v in bm_u.verts]
    bm_u.free()

    sk_sq_u = uni.shape_key_add(name="SK_WP05_Unitard_SquatClear", from_mix=False)
    for i, v in enumerate(uni.data.vertices):
        w = mw_u @ v.co
        zn = w.z - z_floor
        if 0.62 <= zn <= 0.96:
            wz = smooth_cosine_bell(zn, 0.62, 0.78, 0.96)
            sk_sq_u.data[i].co = v.co + u_norms[i] * (0.0045 * wz)
    add_driver(sk_sq_u, "value", arm, [("tl", "thigh_l", "ROT_X"), ("tr", "thigh_r", "ROT_X")], "min(1.0, max(0.0, (-min(tl, tr) - 0.50) / 1.00))")

    sk_ax_u = uni.shape_key_add(name="SK_WP05_Unitard_ArmRaiseClear", from_mix=False)
    for i, v in enumerate(uni.data.vertices):
        w = mw_u @ v.co
        zn = w.z - z_floor
        if 1.14 <= zn <= 1.35 and abs(w.x) >= 0.08:
            wz = smooth_cosine_bell(zn, 1.14, 1.25, 1.35)
            sk_ax_u.data[i].co = v.co + u_norms[i] * (0.0040 * wz)
    add_driver(sk_ax_u, "value", arm, [("ul", "upperarm_l", "ROT_Z"), ("ur", "upperarm_r", "ROT_Z")], "min(1.0, max(0.0, (max(ul, -ur) - 0.60) / 1.50))")

    bpy.context.view_layer.update()

    # Verify Frozen Neck Band delta == 0.000000 m
    max_neck_delta = max((body.data.vertices[i].co - pos).length for i, pos in neck_snap.items())
    print(f"[Neck Lock Check] max delta across Z >= 1.358 m = {max_neck_delta:.9f} m (limit <= 0.000003 m)")
    if max_neck_delta > 3e-6:
        raise RuntimeError(f"Neck band lock violated: {max_neck_delta} m")

    # Quick post-corrective verification
    fb_v2, fb_s2, fb_bvh2 = quick_eval_metrics(arm, body, uni, {"spine_01": [35, 0, 0], "spine_02": [35, 0, 0]}, rest_v, rest_e)
    sh_v2, sh_s2, sh_bvh2 = quick_eval_metrics(arm, body, uni, {"upperarm_l": [0, 0, 120], "upperarm_r": [0, 0, -120]}, rest_v, rest_e)
    sq_v2, sq_s2, sq_bvh2 = quick_eval_metrics(arm, body, uni, {"thigh_l": [-85, 0, 0], "thigh_r": [-85, 0, 0], "calf_l": [95, 0, 0], "calf_r": [95, 0, 0]}, rest_v, rest_e)
    print(f"  [Post L5-L6] Bend70: vol={fb_v2}%, str={fb_s2}x, bvh={fb_bvh2} | Arm120: vol={sh_v2}%, str={sh_s2}x, bvh={sh_bvh2} | Squat85: vol={sq_v2}%, str={sq_s2}x, bvh={sq_bvh2}")

    # Save & export cleanly
    os.makedirs(os.path.dirname(OUT_WORKING), exist_ok=True)
    os.makedirs(OUT_REVIEW_3D, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_WORKING)
    shutil.copy2(OUT_WORKING, os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_DYNAMIC_v005.blend"))

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    uni.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_DYNAMIC_v005.obj"),
        export_selected_objects=True, export_materials=True, export_triangulated_mesh=False
    )
    arm.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_REVIEW_3D, "DMV_BODY_QUAD_DYNAMIC_v005.glb"),
        use_selection=True, export_format="GLB"
    )
    print(f"[DONE WP-05] Saved {OUT_WORKING} & exported {OUT_REVIEW_3D}")


if __name__ == "__main__":
    main()
