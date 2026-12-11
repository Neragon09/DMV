import bpy, os, math
from mathutils import Vector

IN_BLEND = r"D:\Gitlab\po-doc\trjumph_project\P1_DMV_Model\03_Working\DMV_BODY_v001.blend"
OUT_DIR = r"C:\Users\admin\.gemini\antigravity\brain\cb45273e-c189-4072-aec6-d4097889666e\scratch"

bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.render.resolution_x = 800
sc.render.resolution_y = 800
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Base Contrast"

# World & studio light
if not sc.world:
    sc.world = bpy.data.worlds.new("World")
sc.world.use_nodes = True
wn = sc.world.node_tree.nodes
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs[0].default_value = (0.36, 0.35, 0.35, 1.0)
bg.inputs[1].default_value = 0.65
out_w = wn.new("ShaderNodeOutputWorld")
sc.world.node_tree.links.new(bg.outputs[0], out_w.inputs[0])

def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    d = Vector(target) - Vector(loc)
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

add_area("Key_TopSide", (1.2, -1.6, 1.45), (0, 0, 0.83), 130.0, 0.9)
add_area("Fill_Side", (-1.4, -1.3, 0.95), (0, 0, 0.83), 45.0, 1.1)
add_area("Rim_Back", (0.7, 1.6, 1.2), (0, 0, 0.80), 80.0, 1.0)

cam_d = bpy.data.cameras.new("CamClose")
cam_d.lens = 85.0
cam = bpy.data.objects.new("CamClose", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

def render_shot(name, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT_DIR, name)
    bpy.ops.render.render(write_still=True)

# 1. Skin close-ups (Front, 3/4, Back)
render_shot("qa_pelvis_skin_front.png", (0.0, -1.05, 0.84), (0.0, 0.0, 0.83))
render_shot("qa_pelvis_skin_3q.png", (0.55, -0.92, 0.84), (0.0, 0.0, 0.83))
render_shot("qa_pelvis_skin_back.png", (0.0, 1.05, 0.80), (0.0, 0.0, 0.79))

# 2. Clay close-up (Front) to inspect pure sculpted geometry
clay = bpy.data.materials.new("QA_Clay")
clay.use_nodes = True
bsdf = next((n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
bsdf.inputs["Base Color"].default_value = (0.76, 0.75, 0.74, 1.0)
bsdf.inputs["Roughness"].default_value = 0.42
body = bpy.data.objects["Amala for Genesis 9 Mesh"]
for i in range(len(body.data.materials)):
    body.data.materials[i] = clay

render_shot("qa_pelvis_clay_front.png", (0.0, -1.05, 0.84), (0.0, 0.0, 0.83))
print("[DONE] Rendered pelvic close-up QA images")
