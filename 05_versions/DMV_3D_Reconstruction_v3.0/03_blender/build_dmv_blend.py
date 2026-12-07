"""DMV v3.0 - run in Blender Text Editor (Blender 3.6+ / 4.x).
No external Python packages. Non-destructive to existing scene objects.
Creates a new .blend file beside this script, with unique filename.
"""
import bpy
from pathlib import Path
import math
from mathutils import Matrix

def script_dir():
    t = getattr(bpy.context.space_data, "text", None)
    if t and t.filepath:
        p=Path(bpy.path.abspath(t.filepath)).resolve()
        if p.is_file(): return p.parent
    p=Path(globals().get("__file__", "")).resolve()
    if p.is_file(): return p.parent
    raise RuntimeError("Open this external .py file in Blender Text Editor first.")
base=script_dir().parent
USE_DENSE=False
obj_file=base/"02_mesh"/("DMV_Anatomical_dense.obj" if USE_DENSE else "DMV_Anatomical_120k.obj")
if not obj_file.is_file(): raise FileNotFoundError(obj_file)
vertices=[]; faces=[]
with obj_file.open(encoding="utf-8") as fh:
    for line in fh:
        p=line.split()
        if not p: continue
        if p[0]=="v": vertices.append(tuple(map(float,p[1:4])))
        elif p[0]=="f": faces.append(tuple(int(x.split("/")[0])-1 for x in p[1:]))
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene.unit_settings.length_unit="METERS"
scene.unit_settings.scale_length=1.0
col=bpy.data.collections.new("DMV v3.0 | Base mesh")
scene.collection.children.link(col)
mesh=bpy.data.meshes.new("DMV Anatomical Mesh")
mesh.from_pydata(vertices,[],faces)
mesh.update()
body=bpy.data.objects.new("DMV_ANATOMICAL_BODY",mesh)
col.objects.link(body)
for poly in mesh.polygons: poly.use_smooth=True
mat=bpy.data.materials.new("DMV Neutral Gray")
mat.diffuse_color=(0.38,0.42,0.48,1)
mat.use_nodes=True
p=mat.node_tree.nodes.get("Principled BSDF")
if p:
    p.inputs["Base Color"].default_value=(0.38,0.42,0.48,1)
    p.inputs["Roughness"].default_value=.78
mesh.materials.append(mat)
for key,val in {"height_target_cm":165,"weight_metadata_kg":49,"bust_target_cm":92,"waist_target_cm":58,"hip_target_cm":94,"status":"H: procedural anatomical proxy, not verified identity","source":"DMV reconstruction v2.0 profile parameters","units":"m"}.items():
    body[key]=val
refs=bpy.data.collections.new("DMV | Reference views (toggle visibility)")
scene.collection.children.link(refs)
scale=1.65/774
def image_ref(name,file,location,rotation):
    path=base/"01_source"/file
    if not path.is_file(): return
    img=bpy.data.images.load(str(path),check_existing=True)
    img.pack()
    ob=bpy.data.objects.new(name,None)
    ob.empty_display_type="IMAGE"
    ob.data=img
    ob.empty_display_size=max(img.size)*scale
    ob.location=location
    ob.rotation_mode="QUATERNION"
    ob.rotation_quaternion=rotation
    ob.hide_render=True
    refs.objects.link(ob)
    bpy.context.view_layer.update()
    ob.hide_set(True)
from mathutils import Euler
z=(790-400)*scale
# front image normal -Y; side image normal -X.
image_ref("Reference FRONT","front.png",((135-142)*scale,.35,z),Euler((math.pi/2,0,0)).to_quaternion())
image_ref("Reference RIGHT","right.png",(.42,-(97.5-96)*scale,z),Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_quaternion())
for ob in bpy.context.selected_objects: ob.select_set(False)
body.select_set(True)
bpy.context.view_layer.objects.active=body
# Frame in 3D view; reference planes hidden by default.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            region=area.spaces.active.region_3d
            if region:
                region.view_location=(0,0,.825)
                region.view_distance=2.9
                region.view_rotation=Euler((math.pi/2,0,0)).to_quaternion()
                region.view_perspective="ORTHO"
dest=base/"DMV_ANATOMICAL_v3.0.blend"
i=1
while dest.exists():
    dest=base/f"DMV_ANATOMICAL_v3.0_{i:02d}.blend"
    i+=1
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
print("DMV saved:",dest)
