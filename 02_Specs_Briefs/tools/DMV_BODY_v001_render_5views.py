import math
import os
import sys
import bpy
from mathutils import Vector

OUT_DIR = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\04_Reviews\DMV_BODY_v001\renders"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend")
body = bpy.data.objects["Amala for Genesis 9 Mesh"]

# Ensure Cycles CPU + AgX lighting + studio floor
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.resolution_x = 640
sc.render.resolution_y = 1280
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Base Contrast"
sc.view_settings.exposure = 0.0

# Studio world
if not sc.world:
    sc.world = bpy.data.worlds.new("StudioWorld")
sc.world.use_nodes = True
wn = sc.world.node_tree.nodes
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.76, 0.74, 0.73, 1.0)
bg.inputs["Strength"].default_value = 0.85
wout = wn.new("ShaderNodeOutputWorld")
sc.world.node_tree.links.new(bg.outputs["Background"], wout.inputs["Surface"])

# Studio floor
if "Studio_Floor" not in bpy.data.objects:
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "Studio_Floor"
    fl_mat = bpy.data.materials.new("StudioFloorMat")
    fl_mat.use_nodes = True
    bsdf = fl_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.74, 0.72, 0.71, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
    fl.data.materials.append(fl_mat)

# Soft 3-point studio lights
for o in list(bpy.data.objects):
    if o.type == "LIGHT" or o.type == "CAMERA":
        bpy.data.objects.remove(o, do_unlink=True)

def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

add_area("KeyLight", (-1.8, -2.6, 2.2), (0, 0, 0.9), 260.0, 2.2)
add_area("FillLight", (2.0, -2.2, 1.6), (0, 0, 0.9), 150.0, 2.8)
add_area("RimLight", (0.2, 2.6, 2.1), (0, 0, 1.0), 140.0, 2.0)

cam_data = bpy.data.cameras.new("StudioCam")
cam_data.lens = 85.0
cam_obj = bpy.data.objects.new("StudioCam", cam_data)
bpy.context.collection.objects.link(cam_obj)
sc.camera = cam_obj

views = [
    ("FRONT", 0.0),
    ("FRONT_3Q", -36.0),
    ("RIGHT", -90.0),
    ("BACK", 180.0),
    ("REAR_3Q", -142.0),
]

def render_5(prefix):
    radius = 4.65
    target = Vector((0.0, 0.0, 0.835))
    for vname, deg in views:
        rad = math.radians(deg)
        # deg=0 is -Y (front), deg=-90 is +X (right side facing right in v005)
        cx = -radius * math.sin(rad)
        cy = -radius * math.cos(rad)
        cam_obj.location = Vector((cx, cy, 0.86))
        cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT_DIR, f"{prefix}_{vname}.png")
        bpy.ops.render.render(write_still=True)

# 1. Render PBR Skin mode (original Genesis 9 materials!)
render_5("skin")

# 2. Render Neutral Clay mode (to inspect pure sculpted anatomy without texture)
clay_mat = bpy.data.materials.new("Anatomy_Clay")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.58, 0.56, 0.55, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

body.data.materials.clear()
body.data.materials.append(clay_mat)
render_5("clay")

print("[DONE] Rendered 5 Skin + 5 Clay views to", OUT_DIR)
