"""Run in Blender Scripting after the pipeline has generated an OBJ.
Does not delete or replace existing meshes. Saves nothing automatically.
"""
from pathlib import Path
import bpy
R=Path(__file__).resolve().parents[1]
p=R/'02_mesh/DMV_Head_v45_candidate.obj'
if not p.is_file():raise FileNotFoundError('Run 06_pipeline/run_v45.py first; no candidate bundled')
old=set(bpy.data.objects)
if hasattr(bpy.ops.wm,'obj_import'):
    bpy.ops.wm.obj_import(filepath=str(p),forward_axis='Y',up_axis='Z')
else:
    bpy.ops.import_scene.obj(filepath=str(p),axis_forward='Y',axis_up='Z')
col=bpy.data.collections.new('DMV_v45_candidate_UNREVIEWED');bpy.context.scene.collection.children.link(col)
for obj in set(bpy.data.objects)-old:
    for c in list(obj.users_collection):c.objects.unlink(obj)
    col.objects.link(obj)
    obj['status']='unreviewed; no neck integration'
bpy.context.scene.unit_settings.system='METRIC'
