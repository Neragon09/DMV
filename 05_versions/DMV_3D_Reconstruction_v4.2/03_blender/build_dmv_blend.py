"""Open and run in Blender's Scripting workspace. Imports GLB without deleting objects.
Untested in Blender in the generation environment. Uses Blender's built-in glTF importer.
"""
import bpy
from pathlib import Path
from mathutils import Euler
import math

def root():
    t=getattr(bpy.context.space_data,'text',None)
    if t and t.filepath:
        p=Path(bpy.path.abspath(t.filepath)).resolve()
        if p.is_file():return p.parent.parent
    p=Path(globals().get('__file__','')).resolve()
    if p.is_file():return p.parent.parent
    raise RuntimeError('Open this external Python file from the extracted package.')
base=root(); file=base/'02_mesh/DMV_Facial_v42.glb'
if not file.is_file():raise FileNotFoundError(file)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS';scene.unit_settings.scale_length=1
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(file));created=set(bpy.data.objects)-before
col=bpy.data.collections.new('DMV v4.2 | Facial prototype');scene.collection.children.link(col)
for ob in created:
    col.objects.link(ob)
    for c in list(ob.users_collection):
        if c!=col:c.objects.unlink(ob)
    if ob.type=='MESH':
        for p in ob.data.polygons:p.use_smooth=True
        if ob.name.startswith('DMV_Body'):
            for k,v in {'height_cm':165,'weight_metadata_kg':49,'bust_cm':92,'waist_cm':58,'hip_cm':94,'status':'single-photo fit prototype; identity not approved'}.items():ob[k]=v
# Keep original reference photos packed and available as images, without placing uncalibrated planes.
for name in ['turnaround_original.png','face_front_crop.png','face_right_crop.png','primary_face.jpg']:
    p=base/'01_source'/name
    if p.is_file():bpy.data.images.load(str(p),check_existing=True).pack()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d
            if r:r.view_location=(0,0,1.51);r.view_distance=.55;r.view_rotation=Euler((math.pi/2,0,0)).to_quaternion();r.view_perspective='ORTHO'
path=base/'DMV_FACIAL_v4.2.blend';i=1
while path.exists():path=base/f'DMV_FACIAL_v4.2_{i:02d}.blend';i+=1
bpy.ops.wm.save_as_mainfile(filepath=str(path));print('Saved',path)
