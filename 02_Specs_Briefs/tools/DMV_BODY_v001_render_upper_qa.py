import bpy, os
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
sc.render.resolution_y = 900
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Base Contrast"

if not sc.world:
    sc.world = bpy.data.worlds.new("World")
sc.world.use_nodes = True
wn = sc.world.node_tree.nodes
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs[0].default_value = (0.36, 0.35, 0.35, 1.0)
bg.inputs[1].default_value = 0.60
out_w = wn.new("ShaderNodeOutputWorld")
sc.world.node_tree.links.new(bg.outputs[0], out_w.inputs[0])

def add_area(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

add_area("Key_Top", (0.9, -1.5, 1.95), (0, 0, 1.24), 145.0, 0.85)
add_area("Fill_Side", (-1.3, -1.2, 1.20), (0, 0, 1.20), 40.0, 1.1)

cam_d = bpy.data.cameras.new("CamUpper")
cam_d.lens = 85.0
cam = bpy.data.objects.new("CamUpper", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

def render_shot(name, loc, tgt):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT_DIR, name)
    bpy.ops.render.render(write_still=True)

# Skin close-up (Clavicles + Chest/Nipples + Navel)
render_shot("qa_upper_skin_front.png", (0.0, -1.18, 1.24), (0.0, 0.0, 1.22))
render_shot("qa_upper_skin_3q.png", (0.62, -1.02, 1.24), (0.0, 0.0, 1.22))

# Clay close-up to verify pure sculpted clavicles, nipples, navel
clay = bpy.data.materials.new("QA_Clay")
clay.use_nodes = True
bsdf = next((n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
bsdf.inputs["Base Color"].default_value = (0.76, 0.75, 0.74, 1.0)
bsdf.inputs["Roughness"].default_value = 0.42
body = bpy.data.objects["Amala for Genesis 9 Mesh"]
for i in range(len(body.data.materials)):
    body.data.materials[i] = clay

render_shot("qa_upper_clay_front.png", (0.0, -1.18, 1.24), (0.0, 0.0, 1.22))
print("[DONE] Rendered upper torso close-up QA images")
