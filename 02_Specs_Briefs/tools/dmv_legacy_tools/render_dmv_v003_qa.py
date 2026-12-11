r"""
Cycles AgX Visual QA Renderer for DMV Body Quad Baseline v003
Outputs into P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_QUAD_BASELINE_v003/3d_renders/:
  - five_views.png (FRONT, FRONT 3/4, RIGHT, BACK, REAR 3/4)
  - anatomy_closeups.png (Torso/Short-Sleeve Bust-Waist, Hip/Pelvis, Hands, Feet)
  - deformation_5poses.png (Arms_Raised_80deg, Elbow_Bend_90deg, Hip_Tilt_Hand_On_Hip, Forward_Bend_45deg, Squat_Hip65_Knee75)
"""

import math
import os
import subprocess
import bpy
from mathutils import Euler, Vector

VENV_PY = r"d:\Gitlab\po-doc\trjumph_project\.runtime\comfyui\.venv\Scripts\python.exe"

BLEND_PATH = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\3d\DMV_BODY_QUAD_BASELINE_v004.blend"
OUT_DIR = r"d:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\06_Archive\reviews_legacy\DMV_BODY_QUAD_BASELINE_v004\3d_renders"
SCRATCH_TMP = r"C:\Users\admin\.gemini\antigravity\brain\bfe14b93-4524-49d7-9abc-3aa98b24e2ce\scratch\v004_render_tmp"

FIVE_POSES = [
    ("Arms_Raised_80deg", {"upperarm_l": [0, 0, 80], "upperarm_r": [0, 0, -80]}),
    ("Elbow_Bend_90deg", {"lowerarm_l": [0, -85, 0], "lowerarm_r": [0, 85, 0]}),
    ("Hip_Tilt_Hand_On_Hip", {"pelvis": [0, 6, 0], "spine_01": [0, -5, 0], "upperarm_r": [0, 0, -32], "lowerarm_r": [0, 70, 0]}),
    ("Forward_Bend_45deg", {"spine_01": [22, 0, 0], "spine_02": [23, 0, 0]}),
    ("Squat_Hip55_Knee65", {"thigh_l": [-55, 0, 0], "thigh_r": [-55, 0, 0], "calf_l": [65, 0, 0], "calf_r": [65, 0, 0]}),
]


def setup_studio(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    # Neutral gray studio world
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.32, 0.32, 0.33, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Clean lights and add crisp 3-point softbox rig
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    def add_area(name, loc, target, energy, size):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        direction = Vector(target) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_area("KeyLight", (-1.8, -2.2, 2.2), (0, 0, 0.95), 260, 1.6)
    add_area("FillLight", (2.0, -1.8, 1.5), (0, 0, 0.95), 130, 2.0)
    add_area("RimLight", (0.2, 2.2, 2.1), (0, 0, 1.0), 180, 1.4)

    cam_obj = next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
    if cam_obj is None:
        cd = bpy.data.cameras.new("QA_Cam")
        cam_obj = bpy.data.objects.new("QA_Cam", cd)
        bpy.context.collection.objects.link(cam_obj)
    cam_obj.data.lens = 85.0
    scene.camera = cam_obj
    return cam_obj


def aim_camera(cam, loc, target):
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_view(scene, cam, loc, target, w, h, out_path):
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    aim_camera(cam, loc, target)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)


def stitch_horizontal(img_paths, labels, out_path):
    script = (
        "import sys; from PIL import Image, ImageDraw; "
        "pairs = list(zip(sys.argv[2::2], sys.argv[3::2])); "
        "imgs = [(Image.open(p).convert('RGB'), l) for p, l in pairs]; "
        "tw = sum(im.width for im, _ in imgs); th = max(im.height for im, _ in imgs); "
        "c = Image.new('RGB', (tw, th), (40, 40, 42)); d = ImageDraw.Draw(c); x = 0\n"
        "for im, lbl in imgs:\n"
        "    c.paste(im, (x, 0)); d.rectangle([x+8, 8, x+240, 34], fill=(20,20,22)); "
        "d.text((x+14, 14), lbl, fill=(245,245,245)); x += im.width\n"
        "c.save(sys.argv[1])"
    )
    cmd = [VENV_PY, "-c", script, out_path]
    for p, l in zip(img_paths, labels):
        cmd.extend([p, l])
    subprocess.run(cmd, check=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(SCRATCH_TMP, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    cam = setup_studio(scene)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")

    # 1. Five Views Turnaround (radius 3.4 m, target Z=0.84 m)
    views = [
        ("FRONT", 0),
        ("FRONT 3/4", 35),
        ("RIGHT", 90),
        ("BACK", 180),
        ("REAR 3/4", 145),
    ]
    v_paths, v_labels = [], []
    r = 4.20
    for lbl, deg in views:
        rad = math.radians(deg)
        loc = (-r * math.sin(rad), -r * math.cos(rad), 0.86)
        p = os.path.join(SCRATCH_TMP, f"view_{deg}.png")
        render_view(scene, cam, loc, (0, 0, 0.82), 380, 760, p)
        v_paths.append(p)
        v_labels.append(lbl)
    stitch_horizontal(v_paths, v_labels, os.path.join(OUT_DIR, "five_views.png"))

    # 2. Anatomy Close-ups (4 panels)
    closeups = [
        ("TORSO / SHORT SLEEVE", (-0.65, -1.25, 1.18), (0.0, 0.0, 1.12)),
        ("WAIST / HIP / GLUTE 3/4", (-0.95, 0.85, 0.92), (0.0, 0.0, 0.88)),
        ("KNEE / LEG PROPORTION", (-0.55, -1.35, 0.52), (0.0, 0.0, 0.48)),
        ("HANDS & FEET", (-0.45, -1.05, 0.16), (0.0, -0.02, 0.10)),
    ]
    c_paths, c_labels = [], []
    for idx, (lbl, loc, tgt) in enumerate(closeups):
        p = os.path.join(SCRATCH_TMP, f"closeup_{idx}.png")
        render_view(scene, cam, loc, tgt, 420, 520, p)
        c_paths.append(p)
        c_labels.append(lbl)
    stitch_horizontal(c_paths, c_labels, os.path.join(OUT_DIR, "anatomy_closeups.png"))

    # 3. 5-Pose Deformation Sheet (transient, never saved)
    p_paths, p_labels = [], []
    pbones = arm.pose.bones
    for idx, (pname, bdict) in enumerate(FIVE_POSES):
        for pb in pbones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
        for bn, degs in bdict.items():
            if bn in pbones:
                pbones[bn].rotation_mode = "XYZ"
                pbones[bn].rotation_euler = Euler(tuple(math.radians(a) for a in degs), "XYZ")
        bpy.context.view_layer.update()
        p = os.path.join(SCRATCH_TMP, f"pose_{idx}.png")
        cam_loc = (-1.6, -2.9, 1.0) if "Forward" not in pname else (-2.9, -1.2, 0.95)
        render_view(scene, cam, cam_loc, (0, 0, 0.86), 380, 680, p)
        p_paths.append(p)
        p_labels.append(pname)
    stitch_horizontal(p_paths, p_labels, os.path.join(OUT_DIR, "deformation_5poses.png"))
    print(f"[RENDER DONE] All 3 QA sheets written to {OUT_DIR}")


if __name__ == "__main__":
    main()
