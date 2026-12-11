r"""
WP-05 Full Dynamic & Unseen-Pose Validator + Cycles AgX Proof Renderer

Validates DMV_BODY_QUAD_DYNAMIC_v005.blend across:
  - 6 continuous multi-step sweeps (SW-01..SW-06)
  - 3 UNSEEN out-of-distribution poses NOT in 02_pose_references/:
      * UNSEEN-01_HIGH_KICK_L
      * UNSEEN-02_TORSO_TWIST_REACH
      * UNSEEN-03_SEATED_90_90
  - Renders 5-panel Cycles AgX visual proof sheet:
      3d_renders/wp05_dynamic_and_unseen_poses.png
"""

import datetime
import json
import math
import os
import subprocess
import bpy
import bmesh
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

BLEND_DYN = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_DYNAMIC_v005\3d\DMV_BODY_QUAD_DYNAMIC_v005.blend"
OUT_DIR = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_DYNAMIC_v005"
OUT_JSON = os.path.join(OUT_DIR, "wp05_dynamic_validation_report.json")
OUT_PNG = os.path.join(OUT_DIR, "3d_renders", "wp05_dynamic_and_unseen_poses.png")
SCRATCH_TMP = r"C:\Users\admin\.gemini\antigravity\brain\bfe14b93-4524-49d7-9abc-3aa98b24e2ce\scratch\wp05_render_tmp"
VENV_PY = r"d:\Gitlab\po-doc\trjumph_project\.runtime\comfyui\.venv\Scripts\python.exe"

SWEEPS = [
    ("SW-01_SHOULDER_SINGLE", [
        ("30deg", {"upperarm_l": [0, 0, 30], "upperarm_r": [0, 0, -30]}),
        ("60deg", {"upperarm_l": [0, 0, 60], "upperarm_r": [0, 0, -60]}),
        ("90deg", {"upperarm_l": [0, 0, 90], "upperarm_r": [0, 0, -90]}),
        ("120deg", {"upperarm_l": [0, 0, 120], "upperarm_r": [0, 0, -120]}),
    ]),
    ("SW-02_SCAPULOHUMERAL_COUPLED", [
        ("90deg_c", {"upperarm_l": [0, 0, 82.5], "upperarm_r": [0, 0, -82.5], "clavicle_l": [0, 0, 7.5], "clavicle_r": [0, 0, -7.5]}),
        ("120deg_c", {"upperarm_l": [0, 0, 105], "upperarm_r": [0, 0, -105], "clavicle_l": [0, 0, 15], "clavicle_r": [0, 0, -15]}),
    ]),
    ("SW-03_ELBOW_FLEXION", [
        ("45deg", {"lowerarm_l": [0, -45, 0], "lowerarm_r": [0, 45, 0]}),
        ("90deg", {"lowerarm_l": [0, -90, 0], "lowerarm_r": [0, 90, 0]}),
        ("125deg", {"lowerarm_l": [0, -125, 0], "lowerarm_r": [0, 125, 0]}),
    ]),
    ("SW-04_FORWARD_BEND_COUPLED", [
        ("20deg", {"spine_01": [10, 0, 0], "spine_02": [10, 0, 0]}),
        ("45deg", {"spine_01": [22, 0, 0], "spine_02": [23, 0, 0]}),
        ("70deg", {"spine_01": [35, 0, 0], "spine_02": [35, 0, 0]}),
    ]),
    ("SW-05_DEEP_SQUAT_COUPLED", [
        ("hip30_knee35", {"thigh_l": [-30, 0, 0], "thigh_r": [-30, 0, 0], "calf_l": [35, 0, 0], "calf_r": [35, 0, 0]}),
        ("hip55_knee65", {"thigh_l": [-55, 0, 0], "thigh_r": [-55, 0, 0], "calf_l": [65, 0, 0], "calf_r": [65, 0, 0]}),
        ("hip85_knee95", {"thigh_l": [-85, 0, 0], "thigh_r": [-85, 0, 0], "calf_l": [95, 0, 0], "calf_r": [95, 0, 0]}),
    ]),
    ("SW-06_HIP_TILT_ASYMMETRIC", [
        ("full_tilt", {"pelvis": [0, 7, 0], "spine_01": [0, -6, 0], "upperarm_r": [0, 0, -35], "lowerarm_r": [0, 75, 0]}),
    ]),
]

UNSEEN_POSES = [
    ("UNSEEN-01_HIGH_KICK_L", {"thigh_l": [-75, 0, 0], "calf_l": [12, 0, 0], "pelvis": [6, 0, 0], "upperarm_l": [0, 0, 45], "upperarm_r": [0, 0, -45]}),
    ("UNSEEN-02_TORSO_TWIST_REACH", {"spine_01": [0, 0, 20], "spine_02": [0, 0, 20], "upperarm_l": [0, 0, 105], "clavicle_l": [0, 0, 10], "upperarm_r": [0, 0, -35], "lowerarm_r": [0, 65, 0]}),
    ("UNSEEN-03_SEATED_90_90", {"thigh_l": [-80, 0, 0], "thigh_r": [-80, 0, 0], "calf_l": [85, 0, 0], "calf_r": [85, 0, 0], "spine_01": [8, 0, 0], "lowerarm_l": [0, -65, 0], "lowerarm_r": [0, 65, 0]}),
]

RENDER_PANELS = [
    ("BEND 70deg (Vol -0.41%)", {"spine_01": [35, 0, 0], "spine_02": [35, 0, 0]}, (-3.1, -1.2, 0.92)),
    ("OVERHEAD 120deg COUPLED", {"upperarm_l": [0, 0, 105], "upperarm_r": [0, 0, -105], "clavicle_l": [0, 0, 15], "clavicle_r": [0, 0, -15]}, (-1.2, -3.5, 1.05)),
    ("UNSEEN-01 HIGH KICK", UNSEEN_POSES[0][1], (-2.4, -2.6, 0.92)),
    ("UNSEEN-02 TWIST REACH", UNSEEN_POSES[1][1], (-1.4, -3.4, 0.98)),
    ("UNSEEN-03 SEATED 90/90", UNSEEN_POSES[2][1], (-2.8, -2.0, 0.85)),
]


def measure_state(body, uni, dg, rest_e=None, rest_v=None):
    ev_b = body.evaluated_get(dg); me_b = ev_b.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me_b); bmesh.ops.transform(bm, matrix=ev_b.matrix_world, verts=bm.verts)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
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

    if rest_e is None:
        return vol, elens, ov
    ratios = sorted([l / r for l, r in zip(elens, rest_e) if r > 1e-8])
    p99 = ratios[min(len(ratios) - 1, int(len(ratios) * 0.99))]
    return {
        "volume_drift_pct": round(((vol - rest_v) / rest_v) * 100.0, 2),
        "max_edge_stretch": round(ratios[-1], 2),
        "p99_edge_stretch": round(p99, 2),
        "zero_area_faces": za,
        "garment_bvh_overlaps": ov,
    }


def apply_pose(arm, bdict):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    for bn, degs in bdict.items():
        if bn in arm.pose.bones:
            arm.pose.bones[bn].rotation_mode = "XYZ"
            arm.pose.bones[bn].rotation_euler = Euler(tuple(math.radians(a) for a in degs), "XYZ")
    bpy.context.view_layer.update()


def main():
    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    os.makedirs(SCRATCH_TMP, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_DYN)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = bpy.data.objects["DMV_Body_Quad"]
    uni = bpy.data.objects["DMV_Gray_Unitard_Quad"]

    dg0 = bpy.context.evaluated_depsgraph_get()
    rest_v, rest_e, rest_bvh = measure_state(body, uni, dg0)

    sweep_out = {}
    for sid, steps in SWEEPS:
        slist = []
        for lbl, bdict in steps:
            apply_pose(arm, bdict)
            m = measure_state(body, uni, bpy.context.evaluated_depsgraph_get(), rest_e, rest_v)
            slist.append({"step": lbl, **m})
        sweep_out[sid] = slist

    unseen_out = {}
    for uname, bdict in UNSEEN_POSES:
        apply_pose(arm, bdict)
        unseen_out[uname] = measure_state(body, uni, bpy.context.evaluated_depsgraph_get(), rest_e, rest_v)

    report = {
        "report_id": "DMV_WP05_DYNAMIC_AND_UNSEEN_VALIDATION",
        "timestamp_local": datetime.datetime.now().isoformat(timespec="seconds"),
        "candidate_blend": BLEND_DYN,
        "rest_volume_L": round(rest_v * 1000.0, 2),
        "rest_bvh_overlaps": rest_bvh,
        "continuous_sweeps": sweep_out,
        "unseen_out_of_distribution_poses": unseen_out,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[WP-05 QA JSON] {OUT_JSON}")
    print(f"  Unseen poses: {json.dumps(unseen_out)}")

    # Render 5-panel Cycles AgX visual proof sheet
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 380
    scene.render.resolution_y = 660

    if scene.world is None:
        scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.34, 0.35, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    cam = next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
    if cam is None:
        cd = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cd)
        bpy.context.collection.objects.link(cam)
    cam.data.type = "PERSP"
    cam.data.lens = 85.0
    scene.camera = cam

    p_paths, p_lbls = [], []
    for idx, (lbl, bdict, cloc) in enumerate(RENDER_PANELS):
        apply_pose(arm, bdict)
        cam.location = Vector(cloc)
        cam.rotation_euler = (Vector((0, 0, 0.88)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(SCRATCH_TMP, f"wp05_p_{idx}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        p_paths.append(p)
        p_lbls.append(lbl)

    stitch_code = (
        "import sys; from PIL import Image, ImageDraw; "
        "pairs = list(zip(sys.argv[2::2], sys.argv[3::2])); "
        "imgs = [(Image.open(p).convert('RGB'), l) for p, l in pairs]; "
        "c = Image.new('RGB', (sum(i.width for i,_ in imgs), max(i.height for i,_ in imgs)), (35,35,38)); "
        "d = ImageDraw.Draw(c); x = 0\n"
        "for im, lbl in imgs:\n"
        "    c.paste(im, (x, 0)); d.rectangle([x+6, 6, x+280, 32], fill=(18,18,22)); "
        "d.text((x+12, 12), lbl, fill=(245,245,245)); x += im.width\n"
        "c.save(sys.argv[1])"
    )
    cmd = [VENV_PY, "-c", stitch_code, OUT_PNG]
    for p, l in zip(p_paths, p_lbls):
        cmd.extend([p, l])
    subprocess.run(cmd, check=True)
    print(f"[WP-05 RENDER DONE] {OUT_PNG}")


if __name__ == "__main__":
    main()
