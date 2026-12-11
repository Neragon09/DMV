"""Native Blender worker. Does not save or alter source scenes. Controller serializes jobs."""
from pathlib import Path
import sys,json,hashlib,argparse,bpy,numpy as np,math,os,time,struct
WORKER_STARTED=time.monotonic()
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(ROOT/'.runtime/facefit'))
from native_subset_loader import load_subset
p=argparse.ArgumentParser();p.add_argument('--action',choices=['probe','render','build','export','contacts','screen'],required=True);p.add_argument('--scene',required=True);p.add_argument('--out',required=True);p.add_argument('--config',required=True);p.add_argument('--view',default='front')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);resolve=lambda value: (Path(value) if Path(value).is_absolute() else ROOT/Path(value)).resolve();config_path=resolve(a.config);c=json.loads(config_path.read_text(encoding='utf8'));source=resolve(a.scene);out=resolve(a.out);out.parent.mkdir(parents=True,exist_ok=True);before=hashlib.sha256(source.read_bytes()).hexdigest().upper()
def geo(name):
 ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles();v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);matrix=np.array(ev.matrix_world);v=(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]).astype(np.float32);f=np.array([q.vertices[:] for q in m.loop_triangles],np.int32);record=dict(vertices=len(v),triangles=len(f),world_vertex_sha256=hashlib.sha256(v.tobytes()).hexdigest().upper(),triangle_index_sha256=hashlib.sha256(f.tobytes()).hexdigest().upper());ev.to_mesh_clear();return record
if a.action=='screen':
 from dmv_operations import screen_demo_hair
 result=screen_demo_hair(c['current_task']['screen_parameters']);out.write_text(json.dumps(result,indent=2),encoding='utf8');print('DMV_ASSET_SCREEN_OK_NOT_MODEL_QA',flush=True);sys.exit(0)
if a.action=='build':
 bpy.ops.wm.open_mainfile(filepath=str(source));from dmv_operations import OPERATIONS
 op=c['current_task']['build_op'];protected={n:geo(n) for n in c['component_names'] if n not in op.get('mutable_meshes',['Body'])};result=OPERATIONS[op['name']](op['parameters']);assert {n:geo(n) for n in protected}==protected
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));out.with_suffix('.build.json').write_text(json.dumps(dict(source_sha256=before,operation=result,protected_meshes=protected,goal_achieved=False),indent=2),encoding='utf8');assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==before;print('DMV_BUILD_OK',flush=True);sys.exit(0)
if a.action=='export':
 import runpy
 load_subset(source,['Body','Armature']);folder=out.parent;protocol=json.loads((ROOT/c['canonical_scene']).with_name('validation').joinpath('measurement_protocol.json').read_text(encoding='utf-8-sig'));levels={q['id']:q['level_from_floor_cm'] for q in protocol['sections']};bpy.context.scene['dmv_build_status_json']=json.dumps({'fit_planes_cm':levels});bpy.context.preferences.filepaths.save_version=0;bodyfile=folder/'body_only.blend';bpy.ops.wm.save_as_mainfile(filepath=str(bodyfile));obj=folder/'body_check.obj';targetprotocol=folder/'measurement_protocol.json';sys.argv=['export_human_v006_check.py','--','--scene',str(bodyfile),'--obj',str(obj),'--protocol',str(targetprotocol)];runpy.run_path(str(ROOT/'P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/export_human_v006_check.py'),run_name='__main__');result=dict(source_sha256=before,source_unchanged=hashlib.sha256(source.read_bytes()).hexdigest().upper()==before,body=geo('Body'));out.write_text(json.dumps(result,indent=2),encoding='utf8');print('DMV_EXPORT_OK',flush=True);sys.exit(0)
if a.action=='contacts':
 from mathutils.bvhtree import BVHTree
 from collections import Counter
 load_subset(source,['Armature']+c['component_names'])
 def snapshot(name):
  ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles();v=np.array([ev.matrix_world@q.co for q in m.vertices]);f=np.array([q.vertices[:] for q in m.loop_triangles]);ev.to_mesh_clear();return v,f
 v,f=snapshot('DMV_Origin_Aligned_Lashes_v658');tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);edges=Counter(tuple(sorted(e)) for tri in f for e in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]);rows=[]
 for name in c['component_names']:
  if name=='DMV_Origin_Aligned_Lashes_v658':continue
  vv,ff=snapshot(name);other=BVHTree.FromPolygons(vv.tolist(),ff.tolist(),all_triangles=True);rows.append(dict(object=name,triangle_pairs=len(other.overlap(tree))))
 passed=all(q['triangle_pairs']==0 for q in rows) and all(v==2 for v in edges.values());out.write_text(json.dumps(dict(source_sha256=before,status='PASS' if passed else 'FAIL',contact=rows,source_unchanged=hashlib.sha256(source.read_bytes()).hexdigest().upper()==before,scope='Closed lashes vs actual Body/head/eyes/corneas; hair/garment not established',goal_achieved=False),indent=2),encoding='utf8');print('DMV_CONTACTS_OK',passed,flush=True);sys.exit(0)

if a.action=='probe':
 load_subset(source,['Armature']+c['component_names']);g={n:geo(n) for n in c['component_names']};external=[];missing=[]
 for im in bpy.data.images:
  if im.source=='FILE' and im.filepath and not im.packed_file and not len(im.packed_files):
   path=Path(bpy.path.abspath(im.filepath,library=im.library))
   if path.is_file():external.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest().upper()))
   else:missing.append(str(path))
 result=dict(scene_sha256=before,blender=bpy.app.version_string,components=g,external=external,missing=missing)
else:
 bpy.ops.wm.open_mainfile(filepath=str(source));task=c['current_task'];s=bpy.context.scene;g={n:geo(n) for n in c['component_names']}
 if task.get('studio')=='portrait':
  from subset_studio import configure
  for ob in list(s.objects):
   if ob.type in ['CAMERA','LIGHT']:bpy.data.objects.remove(ob,do_unlink=True)
  s=configure(target_z=task['target_z'],scale=task['scale'],width=task['resolution'][0],height=task['resolution'][1],samples=task['samples']);orbit=bpy.data.objects.new(task['orbit_object'],None);s.collection.objects.link(orbit);bpy.context.view_layer.update()
  for ob in [s.camera]+[q for q in s.objects if q.type=='LIGHT']:
   world=ob.matrix_world.copy();ob.parent=orbit;ob.matrix_world=world
  bpy.context.view_layer.update()
 else:orbit=bpy.data.objects.get(task['orbit_object'])
 if task.get('clay_geometry_diagnostic',False):
  for ob in s.objects:
   if ob.type in ['CURVES','CURVE']:ob.hide_render=True
  clay=bpy.data.materials.new('Oci Diagnostic Neutral Clay');clay.use_nodes=True;bsdf=next(q for q in clay.node_tree.nodes if q.type=='BSDF_PRINCIPLED');bsdf.inputs['Base Color'].default_value=(.25,.25,.25,1.);bsdf.inputs['Roughness'].default_value=.6;bpy.context.view_layer.material_override=clay
 diagnostic=[]
 if task.get('material_diagnostic'):
  assert out.is_relative_to(ROOT/'.runtime/dmv_oci_review') and not out.exists(),'Diagnostic output must be new QA scratch'
  d=task['material_diagnostic'];mat=bpy.data.materials[d['material']];node=mat.node_tree.nodes[d['node']]
  for key,new_value in d['input_defaults'].items():
   socket=node.inputs[key];assert not socket.is_linked and isinstance(new_value,(int,float)) and math.isfinite(new_value)
   previous=float(socket.default_value);socket.default_value=float(new_value);diagnostic.append(dict(material=mat.name,node=node.name,input=key,before=previous,after=float(socket.default_value)))
 if task.get('opaque_world',False):s.render.film_transparent=False
 assert orbit,'Missing controlled photography group'
 angles={'front':0,'front_three_quarter':45,'right':90,'back':180,'rear_three_quarter':225};orbit.rotation_euler.z=-math.radians(angles[a.view]);s.camera.data.ortho_scale=task['side_scale'] if a.view=='right' else task['scale'];s.render.resolution_x,s.render.resolution_y=task['resolution'];s.render.resolution_percentage=100;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=task['samples'];s.cycles.seed=task.get('seed',833);s.cycles.use_denoising=task.get('use_denoising',True);s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('DMV_JOB_THREADS','4'));s.render.use_persistent_data=False;s.render.image_settings.file_format='PNG';s.render.filepath=str(out);bpy.context.view_layer.update()
 region=task.get('qa_border_pixels')
 if region is not None:
  assert out.is_relative_to(ROOT/'.runtime/dmv_oci_review'),'Region preview is QA scratch only'
  assert isinstance(region,list) and len(region)==4 and all(type(v) is int for v in region),'Pixel region must be four integers'
  x0,y0,x1,y1=region;w,h=task['resolution']
  assert 0<=x0<x1<=w and 0<=y0<y1<=h,'Pixel region outside unchanged camera frame'
  s.render.use_border=True;s.render.use_crop_to_border=True
  s.render.border_min_x=x0/w;s.render.border_max_x=x1/w
  s.render.border_min_y=1-y1/h;s.render.border_max_y=1-y0/h
 else:
  s.render.use_border=False;s.render.use_crop_to_border=False
 assert {n:geo(n) for n in c['component_names']}==g,'Camera/light orbit changed actor geometry'
 render_started=time.monotonic();bpy.ops.render.render(write_still=True)
 png_header=out.read_bytes()[:24];actual_resolution=list(struct.unpack('>II',png_header[16:24]))
 result=dict(scene_sha256=before,view=a.view,image_sha256=hashlib.sha256(out.read_bytes()).hexdigest().upper(),resolution=actual_resolution,render_frame_resolution=task['resolution'],qa_border_pixels=region,qa_region_preview=region is not None,render_elapsed_seconds=round(time.monotonic()-render_started,3),worker_elapsed_seconds=round(time.monotonic()-WORKER_STARTED,3),samples=task['samples'],use_denoising=s.cycles.use_denoising,curve_render_type=getattr(s.render,'hair_type',None),actor_geometry_unchanged=True,actor_components=g,render_config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest().upper(),camera_matrix_world=[list(row) for row in s.camera.matrix_world],camera_ortho_scale=s.camera.data.ortho_scale,material_diagnostic=diagnostic,diagnostic_only=bool(diagnostic))
assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==before,'Source modified'
if a.action=='probe':out.write_text(json.dumps(result,indent=2),encoding='utf8')
else:out.with_suffix('.render.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('DMV_WORKER_OK',a.action,a.view,flush=True)
