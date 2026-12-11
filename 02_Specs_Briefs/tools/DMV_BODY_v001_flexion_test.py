import math
import os
import bpy
from mathutils import Matrix, Vector

OUT_DIR = r"C:\Users\admin\.gemini\antigravity\brain\cb45273e-c189-4072-aec6-d4097889666e\scratch\v013_rig_flexion_qa"
os.makedirs(OUT_DIR, exist_ok=True)

def run_pose_test(pose_name, setup_fn, cam_loc=(1.9, -1.7, 0.95), target=(0, 0, 0.85)):
    bpy.ops.wm.open_mainfile(filepath=r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend")
    rig = bpy.data.objects["Amala for Genesis 9"]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.render.resolution_x = 640
    sc.render.resolution_y = 960
    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = 55.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = Vector(cam_loc)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"

    def add_world_rot(bone_name, world_rot_mat):
        pb = rig.pose.bones.get(bone_name)
        if not pb:
            return
        bm = pb.bone.matrix_local.to_3x3()
        cur_m = pb.rotation_euler.to_matrix()
        local_delta = bm.inverted() @ world_rot_mat @ bm
        pb.rotation_euler = (local_delta @ cur_m).to_euler("XYZ")

    setup_fn(add_world_rot)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT_DIR, f"{pose_name}.png")
    bpy.ops.render.render(write_still=True)

# 1. Thigh 55 deg + Knee 85 deg
run_pose_test("v013_jcm_thigh_knee_flex", lambda rot: (
    rot("l_thigh", Matrix.Rotation(math.radians(-55.0), 3, "X")),
    rot("l_shin", Matrix.Rotation(math.radians(85.0), 3, "X")),
))

# 2. Squat 45 deg hips / 65 deg knees
run_pose_test("v013_jcm_squat_flex", lambda rot: (
    rot("l_thigh", Matrix.Rotation(math.radians(-45.0), 3, "X")),
    rot("l_shin", Matrix.Rotation(math.radians(65.0), 3, "X")),
    rot("r_thigh", Matrix.Rotation(math.radians(-45.0), 3, "X")),
    rot("r_shin", Matrix.Rotation(math.radians(65.0), 3, "X")),
))

# 3. Arm Raise 120 deg (tests shoulder/axilla/breast JCMs!)
run_pose_test("v013_jcm_arm_raise_120", lambda rot: (
    rot("l_shoulder", Matrix.Rotation(math.radians(-18.0), 3, "Y")),
    rot("l_upperarm", Matrix.Rotation(math.radians(-105.0), 3, "Y")),
    rot("r_shoulder", Matrix.Rotation(math.radians(18.0), 3, "Y")),
    rot("r_upperarm", Matrix.Rotation(math.radians(105.0), 3, "Y")),
), cam_loc=(0.0, -2.3, 1.15), target=(0, 0, 1.05))

# 4. Forward Torso Bend 60 deg (tests waist/spine/ribcage JCMs!)
run_pose_test("v013_jcm_torso_bend_60", lambda rot: (
    rot("spine1", Matrix.Rotation(math.radians(20.0), 3, "X")),
    rot("spine2", Matrix.Rotation(math.radians(20.0), 3, "X")),
    rot("spine3", Matrix.Rotation(math.radians(20.0), 3, "X")),
), cam_loc=(2.2, -0.8, 0.95), target=(0, -0.15, 0.85))

print("[DONE] All 4 JCM flexion QA renders saved to", OUT_DIR)
