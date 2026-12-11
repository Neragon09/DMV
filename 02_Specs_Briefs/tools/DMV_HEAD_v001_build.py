"""DMV Head v001: deterministic Genesis extraction and reversible neutral-form trial.
Run official Blender 5.3 -b --factory-startup -t 4 --python this_file -- [--pilot|--render|--reopen].
Source, references and Body are read-only. No learned model receives Daz data.
"""
import bpy,bmesh,json,hashlib,math,sys,datetime
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
SCRATCH=ROOT/'.runtime/dmv_head_v001'
REVIEW=ROOT/'P1_DMV_Model/04_Reviews/DMV_HEAD_v001'
SOURCE=ROOT/'P1_DMV_Model/03_Working/_RAW_G9_Amala.blend'
BODY=ROOT/'.runtime/dmv_head_v001/body_context_36a6fabf2f08.blend'
BODY_ORIGINAL=ROOT/'P1_DMV_Model/03_Working/DMV_BODY_v001.blend'
DEST=ROOT/'P1_DMV_Model/03_Working/DMV_HEAD_v001.blend'
PIN='1151f21f7424c8d254671b51786b3939e4da7e91f0b7bb04b107d432e9f7a3fb'
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
PARAMS={'lower_cheek_width_m':.0035,'cheek_forward_m':.0018,'chin_raise_m':.003,'chin_retract_m':.0025,'bridge_retract_m':.003,'nose_width_fraction':.10,'upper_lip_height_m':.0033,'lower_lip_height_m':.0022,'lip_forward_m':.0032,'mouth_narrow_fraction':.045,'eye_center_lateral_m':.0008,'brow_soften_m':.0018}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf8')
def arr(o):return np.array([o.matrix_world@v.co for v in o.data.vertices],dtype=np.float64)
def mesh_hash(o):return hashlib.sha256(np.asarray(arr(o),dtype='<f8').tobytes()).hexdigest()
def topology(o):return hashlib.sha256(json.dumps([list(p.vertices) for p in o.data.polygons],separators=(',',':')).encode()).hexdigest()
def warp(a):
 a=np.array(a,dtype=float);x,y,z=a.T;d=np.zeros_like(a)
 front=1/(1+np.exp(np.clip((y-.005)/.009,-60,60)))
 def ga(cx,cz,sx,sz):return np.exp(-.5*((np.abs(x)-cx)/sx)**2-.5*((z-cz)/sz)**2)*front
 cheek=ga(.047,1.548,.026,.026)
 d[:,0]+=np.sign(x)*PARAMS['lower_cheek_width_m']*cheek
 d[:,1]-=PARAMS['cheek_forward_m']*ga(.045,1.551,.023,.022)
 chin=ga(0,1.491,.025,.019)
 d[:,2]+=PARAMS['chin_raise_m']*chin
 d[:,1]+=PARAMS['chin_retract_m']*chin
 d[:,1]+=PARAMS['bridge_retract_m']*ga(0,1.579,.011,.021)
 nose=ga(0,1.552,.023,.012)
 d[:,0]-=x*PARAMS['nose_width_fraction']*nose
 d[:,2]+=.0008*nose
 d[:,1]-=.0003*ga(0,1.553,.011,.009)
 mouth=ga(0,1.525,.031,.013)
 d[:,0]-=x*PARAMS['mouth_narrow_fraction']*mouth
 # Independent lip lobes; derivatives remain smooth across seam.
 d[:,2]+=PARAMS['upper_lip_height_m']*ga(0,1.529,.020,.004)
 d[:,2]-=PARAMS['lower_lip_height_m']*ga(0,1.516,.020,.004)
 d[:,1]-=PARAMS['lip_forward_m']*ga(0,1.525,.025,.010)
 # Soft Cupid form retained from source; no extra philtrum bump.
 eye=ga(.030,1.592,.015,.014)
 d[:,0]+=np.sign(x)*PARAMS['eye_center_lateral_m']*eye
 d[:,1]+=PARAMS['brow_soften_m']*ga(.029,1.616,.025,.010)
 # All changes vanish exactly by 1.445m, above the material seam and shared neck vertices.
 fade=np.clip((z-1.445)/.028,0,1);fade=fade*fade*(3-2*fade)
 return a+d*fade[:,None]
ALIGN_SHIFT=np.zeros(3)
NECK_RBF=None
def align(a):
 a=np.asarray(a,dtype=float)
 result=a+ALIGN_SHIFT
 if NECK_RBF is not None:
  fade=1-np.clip((a[:,2]-1.432)/.048,0,1);fade=fade*fade*(3-2*fade)
  result+=NECK_RBF(a)*fade[:,None]
 return result

def evaluated_base(o):
 mods=[(m,m.show_viewport) for m in o.modifiers if m.type=='SUBSURF']
 for m,v in mods:m.show_viewport=False
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh();a=np.array([ev.matrix_world@v.co for v in mesh.vertices]);ev.to_mesh_clear()
 for m,v in mods:m.show_viewport=v
 bpy.context.view_layer.update()
 return a

def material(name,color,rough=.72):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*color,1);n.inputs['Roughness'].default_value=rough
 return m

def setup_clay():
 clay=material('DMV neutral clay',(.44,.44,.44));cavity=material('DMV cavity clay',(.065,.065,.065));tooth=material('DMV tooth clay',(.62,.62,.62))
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  if o.name=='DMV_HEAD_CORE':
   for j in range(len(o.data.materials)):o.data.materials[j]=cavity if j==2 else clay
  elif 'Mouth Mesh' in o.name:
   o.data.materials.clear();o.data.materials.append(tooth)
   for p in o.data.polygons:p.material_index=0
  elif 'Eyelashes Mesh' in o.name:
   # Preserve source lash geometry/weights but hide sheet strips in identity clay review.
   o.hide_render=True;o['clay_review_visibility']='Hidden lash alpha sheets; geometry retained, no hair/texture hiding the face'
  elif 'Eyes Mesh' in o.name:
   # Procedural neutral iris aids gaze reading, does not use source skin/identity images.
   c=o.data.color_attributes.new(name='NeutralEye',type='FLOAT_COLOR',domain='POINT')
   a=arr(o)
   for i,(x,y,z) in enumerate(a):
    radius=math.sqrt((abs(x)-.03055)**2+(z-(1.590924+ALIGN_SHIFT[2]))**2)
    col=(.68,.68,.68,1)
    if y<-.079 and radius<.0055:col=(.17,.17,.17,1)
    if y<-.079 and radius<.0022:col=(.025,.025,.025,1)
    c.data[i].color=col
   e=material('DMV procedural clay eye',(.65,.65,.65),.38);nodes=e.node_tree.nodes;v=nodes.new('ShaderNodeVertexColor');v.layer_name=c.name;e.node_tree.links.new(v.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
   glass=bpy.data.materials.new('DMV transparent tear surface');nn=glass.node_tree.nodes;nn.clear();t=nn.new('ShaderNodeBsdfTransparent');out=nn.new('ShaderNodeOutputMaterial');glass.node_tree.links.new(t.outputs[0],out.inputs[0])
   for j in range(len(o.data.materials)):o.data.materials[j]=glass if j==0 else e
  for p in o.data.polygons:p.use_smooth=True

def setup_scene():
 sc=bpy.context.scene
 for o in list(sc.objects):
  if o.type in ['LIGHT','CAMERA']:bpy.data.objects.remove(o,do_unlink=True)
 world=bpy.data.worlds.new('DMV neutral review world');world.color=(.05,.05,.05);sc.world=world;world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.12,.12,.12,1);world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.10
 cam=bpy.data.objects.new('DMV_Head_ReviewCamera',bpy.data.cameras.new('DMV_Head_ReviewCamera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.365
 for name,loc,energy,size in [('Key',(-.42,-.65,1.96),6,.65),('Fill',(.48,-.45,1.65),1.5,.55),('Rim',(.28,.38,1.86),5,.48)]:
  l=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,l);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.55))-o.location).to_track_quat('-Z','Y').to_euler();l.energy=energy;l.shape='DISK';l.size=size
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.025
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.resolution_x=1080;sc.render.resolution_y=1440;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0;sc.view_settings.gamma=1;sc.render.image_settings.color_mode='RGB';sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
 sc['head_trial_status']='NEUTRAL_FORM_CANDIDATE_NOT_MASTER';sc['hair_state']='OFF';sc['identity_texture']='NONE';sc['NT02_03_04']='NOT_TESTED'
 bpy.context.preferences.filepaths.save_version=0
 return sc

def camera(sc,angle):
 target=Vector((0,-.002,1.545))+Vector(ALIGN_SHIFT);a=math.radians(angle);sc.camera.location=target+Vector((math.sin(a)*1.3,-math.cos(a)*1.3,0));sc.camera.rotation_euler=(target-sc.camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()

def driver_copy(oldkeys,newkeys):
 count=0
 if not oldkeys.animation_data:return count
 for f in oldkeys.animation_data.drivers:
  try:
   n=newkeys.driver_add(f.data_path,f.array_index) if f.array_index else newkeys.driver_add(f.data_path)
   n.driver.type=f.driver.type;n.driver.expression=f.driver.expression;n.driver.use_self=f.driver.use_self
   while n.driver.variables:n.driver.variables.remove(n.driver.variables[0])
   for v in f.driver.variables:
    nv=n.driver.variables.new();nv.name=v.name;nv.type=v.type
    for ot,nt in zip(v.targets,nv.targets):
     for prop in ['id_type','id','bone_target','data_path','transform_type','transform_space','rotation_mode']:
      try:setattr(nt,prop,newkeys if prop=='id' and ot.id==oldkeys else getattr(ot,prop))
      except (AttributeError,TypeError):pass
   count+=1
  except Exception as e:print('DRIVER_COPY_WARNING',f.data_path,str(e))
 return count

def build():
 global ALIGN_SHIFT,NECK_RBF
 assert sha(SOURCE)==PIN,'Source hash mismatch'
 body_before=sha(BODY)
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
 src=bpy.data.objects['Amala for Genesis 9 Mesh'];oldmesh=src.data;oldkeys=oldmesh.shape_keys
 oldkeys.use_fake_user=True
 keydata=[(k.name,np.array([v.co[:] for v in k.data]),k.value,k.slider_min,k.slider_max,k.relative_key.name,k.interpolation,k.vertex_group,k.mute) for k in oldkeys.key_blocks]
 original=arr(src);nsource=len(original);source_top=topology(src)
 keep=sorted(set(i for p in src.data.polygons if p.material_index in [2,4] for i in p.vertices))
 head_faces=[p.index for p in src.data.polygons if p.material_index in [2,4]]
 neck_shared=sorted(set(keep)&set(i for p in src.data.polygons if p.material_index not in [2,4] for i in p.vertices))
 # Distinguish inherited anatomical eye openings from newly introduced neck boundary.
 raw_counts={}
 for f in oldmesh.polygons:
  for e in f.edge_keys:raw_counts[e]=raw_counts.get(e,0)+1
 source_boundary={v for e,c in raw_counts.items() if c==1 for v in e}
 # Measured Body overlay only affects integration placement/neck; facial geometry comes from RAW.
 with bpy.data.libraries.load(str(BODY),link=False) as (fr,to):to.objects=list(fr.objects)
 body_objects=[o for o in to.objects if o]
 temp=bpy.data.collections.new('TMP_BODY_INTERFACE');bpy.context.scene.collection.children.link(temp)
 for o in body_objects:temp.objects.link(o)
 bpy.context.view_layer.update()
 bod=next(o for o in body_objects if o.type=='MESH' and o.name.startswith('Amala for Genesis 9 Mesh'))
 ba=arr(bod);be=evaluated_base(bod)
 assert len(ba)==nsource and topology(bod)==source_top,'Body topology mismatch; automatic seam adaptation refused'
 delta=ba[neck_shared]-original[neck_shared]
 ALIGN_SHIFT=np.array([0.,0.,float(np.median(delta[:,2]))])
 from scipy.interpolate import RBFInterpolator
 NECK_RBF=RBFInterpolator(original[neck_shared],delta-ALIGN_SHIFT,kernel='thin_plate_spline',degree=1,smoothing=0)
 body_metadata={'body_sha256_at_check':body_before,'body_vertex_count':len(ba),'body_topology_sha256':topology(bod),'body_world_height_m':float(ba[:,2].max()-ba[:,2].min()),'body_world_bounds_m':[ba.min(0).tolist(),ba.max(0).tolist()],'body_object_world':[list(r) for r in bod.matrix_world],'body_pose_basis_max_abs':max(float(np.max(np.abs(np.array(b.matrix_basis)-np.eye(4)))) for o in body_objects if o.type=='ARMATURE' for b in o.pose.bones),'body_neck_world_m':ba[neck_shared].tolist(),'body_neck_evaluated_no_subsurf_world_m':be[neck_shared].tolist(),'alignment_translation_m':ALIGN_SHIFT.tolist(),'neck_adapter_method':'Thin-plate RBF interpolated source-ID seam residual, fade zero by source Z=1.480m; facial geometry unchanged by adapter','neck_adapter_control_world_m':original[neck_shared].tolist(),'neck_adapter_control_delta_m':(delta-ALIGN_SHIFT).tolist(),'body_mapping':'Ordered source polygon/vertex topology identical; neutral basis and evaluated no-Subsurf measured separately'}
 write(SCRATCH/'body_snapshot.json',{'sha256':body_before,'vertices':ba.tolist(),'polygons':[list(f.vertices) for f in bod.data.polygons]})
 for bo in body_objects:
  if bo.type=='ARMATURE':bo.data.pose_position='REST'
  if bo.type=='MESH' and bo.data.shape_keys:
   if bo.data.shape_keys.animation_data:
    for dr in bo.data.shape_keys.animation_data.drivers:dr.mute=True
   for kk in list(bo.data.shape_keys.key_blocks)[1:]:kk.value=0
 bn=evaluated_base(bod)
 body_metadata['body_neck_evaluated_neutral_no_subsurf_world_m']=bn[neck_shared].tolist()
 body_metadata['neutral_evaluation_definition']='Armatures REST; all non-Basis keys zero with drivers muted in temporary in-memory Body snapshot only'
 body_metadata['body_original_readonly_path']=str(BODY_ORIGINAL.relative_to(ROOT))
 for o in body_objects:bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(temp)
 # Work on a mesh copy; source key datablock held for drivers until safely rebuilt.
 src.data=oldmesh.copy();src.shape_key_clear()
 src.data.attributes.new(name='source_vertex_id',type='INT',domain='POINT').data.foreach_set('value',range(nsource))
 bm=bmesh.new();bm.from_mesh(src.data);bm.verts.ensure_lookup_table();wanted=set(keep);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in wanted],context='VERTS');bm.to_mesh(src.data);bm.free();src.data.update()
 mapping=np.array([d.value for d in src.data.attributes['source_vertex_id'].data],dtype=int)
 assert set(mapping)==set(keep) and len(mapping)==len(keep),'Vertex mapping mismatch'
 src.name='DMV_HEAD_CORE';src.data.name='DMV_HEAD_CORE_GenesisMapped'
 for name,a,value,lo,hi,relative,interp,vg,mute in keydata:
  k=src.shape_key_add(name=name,from_mix=False);k.data.foreach_set('co',a[mapping].ravel());k.value=value;k.slider_min=lo;k.slider_max=hi;k.interpolation=interp;k.vertex_group=vg;k.mute=mute
 for name,a,value,lo,hi,relative,interp,vg,mute in keydata:src.data.shape_keys.key_blocks[name].relative_key=src.data.shape_keys.key_blocks[relative]
 copied=driver_copy(oldkeys,src.data.shape_keys)
 for o in bpy.context.scene.objects:
  if o.type=='ARMATURE':o.hide_render=True;o.show_in_front=True
 src['source_path']=str(SOURCE.relative_to(ROOT));src['source_sha256']=PIN;src['source_topology_sha256']=source_top;src['source_key_count']=len(keydata);src['source_mapping_attribute']='source_vertex_id';src['neck_boundary_policy']='Original source vertices unchanged at interface'
 baseline={o.name:align(arr(o)) for o in bpy.context.scene.objects if o.type=='MESH'}
 # One coherent world-space field transforms every layer, including all source key coordinates.
 for o in bpy.context.scene.objects:
  if o.type=='MESH':
   inv=o.matrix_world.inverted()
   if o.data.shape_keys:
    for k in o.data.shape_keys.key_blocks:
     a=np.array([o.matrix_world@v.co for v in k.data]);aa=align(warp(a))
     for v,co in zip(k.data,aa):v.co=inv@Vector(co)
    for v,k in zip(o.data.vertices,o.data.shape_keys.key_blocks[0].data):v.co=k.co
   else:
    aa=align(warp(arr(o)))
    for v,co in zip(o.data.vertices,aa):v.co=inv@Vector(co)
   o.data.update()
 # Adapt rest anchors with exactly the same field, retaining names/parents/dependency rigs.
 for o in list(bpy.context.scene.objects):
  if o.type!='ARMATURE':continue
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');inv=o.matrix_world.inverted()
  for b in o.data.edit_bones:
   b.head=inv@Vector(align(warp([o.matrix_world@b.head]))[0]);b.tail=inv@Vector(align(warp([o.matrix_world@b.tail]))[0])
  bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
 bpy.context.view_layer.update()
 # Neck seam coordinates and Body correspondence measured before any scene-only additions.
 boundary_map={int(v):i for i,v in enumerate(mapping)}
 seam_local=[boundary_map[v] for v in neck_shared]
 candidate=arr(src)
 edge_counts={}
 for p in src.data.polygons:
  for e in p.edge_keys:edge_counts[e]=edge_counts.get(e,0)+1
 boundary_edges=[list(e) for e,c in edge_counts.items() if c==1]
 interface={'status':'MEASURED_PROPOSED_INTERFACE_NOT_INTEGRATION_APPROVAL','source_sha256':PIN,'units':'meters','axes':{'front':'-Y','up':'+Z','symmetry':'X=0'},'source_height_m':float(original[:,2].max()-original[:,2].min()),'source_mesh_topology_sha256':source_top,'head_topology_sha256':topology(src),'source_vertex_mapping':mapping.tolist(),'head_to_source_matrix':[list(r) for r in src.matrix_world],'shared_neck_source_vertex_ids':neck_shared,'boundary_head_vertex_ids':seam_local,'boundary_edges':boundary_edges,'boundary_world_m':candidate[seam_local].tolist(),'boundary_displacement_max_m':float(np.max(np.linalg.norm(candidate[seam_local]-align(original[neck_shared]),axis=1))),'body_file':str(BODY.relative_to(ROOT)),'body_sha256_at_check':body_before,'body_is_mutable_upstream':True,'face_delta_fade_zero_below_z_m':1.445,'integration_status':'NOT_TESTED'}
 interface.update(body_metadata)
 interface['raw_to_body_seam_max_m']=float(np.max(np.linalg.norm(original[neck_shared]-ba[neck_shared],axis=1)))
 interface['candidate_to_body_seam_max_m']=float(np.max(np.linalg.norm(candidate[seam_local]-ba[neck_shared],axis=1)))
 ce=evaluated_base(src)
 interface['candidate_to_body_seam_evaluated_max_m']=float(np.max(np.linalg.norm(ce[seam_local]-be[neck_shared],axis=1)))
 interface['candidate_to_body_neutral_seam_evaluated_max_m']=float(np.max(np.linalg.norm(ce[seam_local]-bn[neck_shared],axis=1)))
 interface['current_body_pose_integration']='FAIL_POSED_SEAM_MISMATCH' if interface['candidate_to_body_seam_evaluated_max_m']>3e-7 else 'MEASURED_COINCIDENT'
 interface['integration_status']='PASS_NEUTRAL_SEAM_FLOAT32_PRECISION_ONLY' if max(interface['candidate_to_body_seam_max_m'],interface['candidate_to_body_neutral_seam_evaluated_max_m'])<3e-7 else 'FAIL_NEUTRAL_NECK_MISMATCH'
 interface['numerical_comparison_note']='3e-7m compares float32-coordinate coincidence only; not an identity, anatomy or production acceptance tolerance'
 interface['integration_limits']='Measured same source-ID boundary at neutral pose; no welding/posed full-body qualification or production approval'
 assert sha(BODY)==body_before,'Body changed during interface reading; repeat check'
 setup_clay();sc=setup_scene();camera(sc,0)
 # Store reversible source neutral coordinates for comparison without a duplicate source body.
 for o in sc.objects:
  if o.type=='MESH':
   a=arr(o);o['candidate_world_vertex_sha256']=hashlib.sha256(a.astype('<f8').tobytes()).hexdigest();o['baseline_world_vertex_sha256']=hashlib.sha256(baseline[o.name].astype('<f8').tobytes()).hexdigest()
 write(SCRATCH/'baseline_vertices.json',{n:a.tolist() for n,a in baseline.items()})
 # Diagnose head mesh only: expected neck open seam distinguished from any other boundary.
 expected=set(seam_local);boundary_vertex_ids=set(v for e in boundary_edges for v in e);inherited={j for j,v in enumerate(mapping) if int(v) in source_boundary};unexpected=sorted(boundary_vertex_ids-expected-inherited)
 unweighted=[v.index for v in src.data.vertices if sum(g.weight for g in v.groups)<.001]
 deform=np.linalg.norm(candidate-align(original[mapping]),axis=1)
 geometry={'status':'DIAGNOSTIC_NOT_IDENTITY_APPROVAL','head_vertices':len(src.data.vertices),'head_polygons':len(src.data.polygons),'quad_polygons':sum(len(p.vertices)==4 for p in src.data.polygons),'source_shape_keys_preserved':len(src.data.shape_keys.key_blocks),'source_shape_key_drivers':len(oldkeys.animation_data.drivers) if oldkeys.animation_data else 0,'copied_shape_key_drivers':copied,'all_source_key_values':{k.name:k.value for k in src.data.shape_keys.key_blocks},'source_mapping_unique':len(set(mapping))==len(mapping),'uv_layers':[u.name for u in src.data.uv_layers],'boundary_edges':len(boundary_edges),'unexpected_boundary_vertices':unexpected,'inherited_anatomical_boundary_vertices':sorted(inherited),'expected_neck_boundary_vertices':sorted(expected),'nonmanifold_over_two_faces_edges':[list(e) for e,c in edge_counts.items() if c>2],'zero_area_faces':[p.index for p in src.data.polygons if p.area<1e-14],'unweighted_head_vertices':unweighted,'delta_max_m':float(deform.max()),'delta_mean_m':float(deform.mean()),'head_bounds_world_m':[candidate.min(0).tolist(),candidate.max(0).tolist()],'rigs':{o.name:{'bones':len(o.data.bones),'note':'Full dependency bones retained; not a cleaned facial rig'} for o in sc.objects if o.type=='ARMATURE'},'facial_function':'NOT_TESTED','NT01':'PENDING_VISUAL_QA_AND_GON','NT02':'NOT_TESTED','NT03':'NOT_TESTED','NT04':'NOT_TESTED'}
 write(REVIEW/'interface.json',interface);write(REVIEW/'geometry.json',geometry)
 write(REVIEW/'provenance.json',{'version':'DMV_HEAD_v001','purpose':'Neutral form trial steps1-4','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(SOURCE.relative_to(ROOT)),'source_sha256_before':PIN,'source_sha256_after':sha(SOURCE),'body_sha256_at_check':body_before,'build_script':str(Path(__file__).resolve().relative_to(ROOT)),'build_script_sha256':sha(Path(__file__)),'parameters':PARAMS,'alignment_translation_m':ALIGN_SHIFT.tolist(),'body_neck_adapter':body_metadata['neck_adapter_method'],'method':'Analytic symmetric smooth world-space displacement applied to all mesh key coordinates and dependency rig rest anchors; no Daz data into ML','reference_authority':'P1_DMV_Model/01_References/INDEX.md','reference_priority':['06 crop + full','01 + crop','02-05 supporting'],'license_status':'CXM_AMALA_ENTITLEMENT_AND_PERMITTED_AUTOMATION','distribution':'LOCAL_PRIVATE_NO_PUBLIC_UPLOAD','assumptions_cxm':['Neutral mouth state','Absolute head dimensions M01-M13','Occluded anatomy / ears / rear cranium','Profile lacks calibrated 90 degree source','Mirror convention and camera calibration'],'not_done':['Facial deformation qualification','Hair','Production retopology / cleaned facial rig','Master approval']})
 # Remove orphan source datablocks (never saved body geometry, old key/source body mesh).
 oldkeys.use_fake_user=False
 for m in list(bpy.data.meshes):
  if m.users==0:bpy.data.meshes.remove(m)
 for k in list(bpy.data.shape_keys):
  if k.users==0:bpy.data.shape_keys.remove(k)
 bpy.ops.wm.save_as_mainfile(filepath=str(DEST),check_existing=False)
 assert sha(SOURCE)==PIN
 if '--pilot' in ARGS:
  sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True;sc.display.shading.cavity_type='BOTH';sc.render.resolution_percentage=60
  for label,ang in [('front',0),('3q',40),('profile',90)]:camera(sc,ang);sc.render.filepath=str(SCRATCH/('candidate_'+label+'.png'));bpy.ops.render.render(write_still=True)
 print('BUILD_READY',str(DEST))

def render_final():
 global ALIGN_SHIFT
 bpy.ops.wm.open_mainfile(filepath=str(DEST),load_ui=False,use_scripts=False);sc=bpy.context.scene
 ALIGN_SHIFT=np.array(json.loads((REVIEW/'interface.json').read_text())['alignment_translation_m'])
 sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.render.resolution_percentage=100
 for name,w in [('Key',6),('Fill',1.5),('Rim',5)]:bpy.data.objects[name].data.energy=w
 sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.10
 manifest={'blender':bpy.app.version_string,'device':sc.cycles.device,'engine':sc.render.engine,'samples':sc.cycles.samples,'adaptive_sampling':sc.cycles.use_adaptive_sampling,'adaptive_threshold':sc.cycles.adaptive_threshold,'denoising':sc.cycles.use_denoising,'threads':sc.render.threads,'resolution':[sc.render.resolution_x,sc.render.resolution_y],'percentage':sc.render.resolution_percentage,'color_management':{'view_transform':sc.view_settings.view_transform,'look':sc.view_settings.look,'exposure':sc.view_settings.exposure,'gamma':sc.view_settings.gamma},'lights':{o.name:{'energy_W':o.data.energy,'size_m':o.data.size,'location':list(o.location)} for o in sc.objects if o.type=='LIGHT'},'world_strength':sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value,'head_blend_sha256':sha(DEST),'views':[]}
 def render_one(label,ang,kind='candidate'):
  camera(sc,ang);path=REVIEW/('DMV_HEAD_v001_'+label+'.png');sc.render.filepath=str(path)
  record={'label':label,'kind':kind,'angle_degrees':ang,'path':str(path.relative_to(ROOT)),'camera_world':[list(r) for r in sc.camera.matrix_world],'projection':sc.camera.data.type,'ortho_scale_m':sc.camera.data.ortho_scale}
  bpy.ops.render.render(write_still=True);record['sha256']=sha(path);manifest['views'].append(record);write(REVIEW/'render_manifest.json',manifest)
 for label,ang in [('front',0),('three_quarter_left',-40),('three_quarter_right',40),('profile_left',-90),('profile_right',90),('back',180)]:render_one(label,ang)
 baseline=json.loads((SCRATCH/'baseline_vertices.json').read_text())
 for o in sc.objects:
  if o.type=='MESH':
   a=np.array(baseline[o.name]);inv=o.matrix_world.inverted()
   if o.data.shape_keys:
    k=o.data.shape_keys.key_blocks[0]
    for v,co in zip(k.data,a):v.co=inv@Vector(co)
   else:
    for v,co in zip(o.data.vertices,a):v.co=inv@Vector(co)
   o.data.update()
 render_one('baseline_front',0,'baseline_same_camera_lights_materials')
 print('RENDER_READY')

def reopen():
 bpy.ops.wm.open_mainfile(filepath=str(DEST),load_ui=False,use_scripts=False)
 o=bpy.data.objects['DMV_HEAD_CORE'];g=json.loads((REVIEW/'geometry.json').read_text());i=json.loads((REVIEW/'interface.json').read_text());a=arr(o);mapping=[v.value for v in o.data.attributes['source_vertex_id'].data];seam=[mapping.index(v) for v in i['shared_neck_source_vertex_ids']]
 report={'status':'PASS_FILE_DATA_REOPEN_ONLY','blend_sha256':sha(DEST),'source_sha256':sha(SOURCE),'source_unchanged':sha(SOURCE)==PIN,'head_vertices':len(o.data.vertices),'head_polygons':len(o.data.polygons),'shape_keys':len(o.data.shape_keys.key_blocks),'topology_unchanged':topology(o)==i['head_topology_sha256'],'boundary_reopen_max_difference_m':float(np.max(np.linalg.norm(a[seam]-np.array(i['boundary_world_m']),axis=1))),'objects':[x.name for x in bpy.context.scene.objects],'mesh_datablocks':[{'name':m.name,'vertices':len(m.vertices),'users':m.users} for m in bpy.data.meshes],'no_full_body_mesh':all(len(m.vertices)!=25182 for m in bpy.data.meshes),'missing_images':[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()],'NT04':'NOT_TESTED_HAIR_AND_EXPRESSIONS_NOT_QUALIFIED'}
 write(REVIEW/'fresh_reopen.json',report)
 # Exports local-private, not for redistribution. Selection excludes scene/camera/reference objects.
 bpy.ops.object.select_all(action='DESELECT')
 for x in bpy.context.scene.objects:
  if x.type in ['MESH','ARMATURE']:x.select_set(True)
 try:bpy.ops.wm.obj_export(filepath=str(DEST.with_suffix('.obj')),export_selected_objects=True,export_uv=True,export_normals=True,apply_modifiers=False)
 except Exception as e:report['obj_export_error']=str(e)
 try:bpy.ops.export_scene.gltf(filepath=str(DEST.with_suffix('.glb')),use_selection=True,export_format='GLB',export_animations=False,export_morph=True,export_skins=True,export_all_influences=True,export_apply=False)
 except Exception as e:report['glb_export_error']=str(e)
 write(REVIEW/'fresh_reopen.json',report);print('REOPEN_READY')

SCRATCH.mkdir(exist_ok=True,parents=True);REVIEW.mkdir(exist_ok=True,parents=True)
if '--render' in ARGS:render_final()
elif '--reopen' in ARGS:reopen()
else:build()
