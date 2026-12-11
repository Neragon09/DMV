"""Reusable native operations. Parameters live in DMV_WORKLOAD.json, not cloned build scripts."""
import bpy,numpy as np,hashlib,json

def fair_joined_jaw(parameters):
 body=bpy.data.objects['Body'];assert np.allclose(np.array(body.matrix_world),np.eye(4),atol=1e-7)
 def points():
  ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();a=np.array([v.co[:] for v in m.vertices],np.float32);ev.to_mesh_clear();return a
 before=points();ng=bpy.data.node_groups.new('DMV_Parametric_Joined_Jaw_Fair','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');n,l=ng.nodes,ng.links;gi=n.new('NodeGroupInput');go=n.new('NodeGroupOutput');pos=n.new('GeometryNodeInputPosition');xyz=n.new('ShaderNodeSeparateXYZ');l.new(pos.outputs[0],xyz.inputs[0])
 def ramp(socket,a,b,c=0,d=1):
  q=n.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHERSTEP';q.clamp=True;q.inputs['From Min'].default_value=a;q.inputs['From Max'].default_value=b;q.inputs['To Min'].default_value=c;q.inputs['To Max'].default_value=d;l.new(socket,q.inputs['Value']);return q.outputs['Result']
 def math(op,a,b=None):
  q=n.new('ShaderNodeMath');q.operation=op
  if hasattr(a,'node'):l.new(a,q.inputs[0])
  else:q.inputs[0].default_value=a
  if b is not None:
   if hasattr(b,'node'):l.new(b,q.inputs[1])
   else:q.inputs[1].default_value=b
  return q.outputs[0]
 mask=math('MULTIPLY',ramp(xyz.outputs['Z'],*parameters['lower_z_m']),ramp(xyz.outputs['Z'],*parameters['upper_z_m'],1,0));mask=math('MULTIPLY',mask,ramp(xyz.outputs['Y'],*parameters['front_y_m']));mask=math('MULTIPLY',mask,ramp(math('ABSOLUTE',xyz.outputs['X']),*parameters['lateral_x_m'],1,0))
 blur=n.new('GeometryNodeBlurAttribute');blur.data_type='FLOAT_VECTOR';blur.inputs['Iterations'].default_value=parameters['iterations'];blur.inputs['Weight'].default_value=1;l.new(pos.outputs[0],blur.inputs['Value']);diff=n.new('ShaderNodeVectorMath');diff.operation='SUBTRACT';l.new(blur.outputs['Value'],diff.inputs[0]);l.new(pos.outputs[0],diff.inputs[1]);length=n.new('ShaderNodeVectorMath');length.operation='LENGTH';l.new(diff.outputs['Vector'],length.inputs[0]);cap=math('MINIMUM',1,math('DIVIDE',parameters['max_offset_m'],math('ADD',length.outputs['Value'],1e-10)));scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';l.new(diff.outputs['Vector'],scale.inputs[0]);l.new(math('MULTIPLY',mask,cap),scale.inputs['Scale']);setpos=n.new('GeometryNodeSetPosition');l.new(gi.outputs[0],setpos.inputs['Geometry']);l.new(scale.outputs['Vector'],setpos.inputs['Offset']);l.new(setpos.outputs[0],go.inputs[0]);mod=body.modifiers.new('DMV_Parametric_Joined_Jaw_Fair','NODES');mod.node_group=ng;bpy.context.view_layer.update();after=points();assert after.shape==before.shape;delta=np.linalg.norm(after-before,axis=1);fixed=(before[:,2]<=parameters['lower_z_m'][0])|(before[:,2]>=parameters['upper_z_m'][1])|(before[:,1]>=parameters['front_y_m'][0]);assert delta[fixed].max(initial=0)<2e-7
 return dict(operation='fair_joined_jaw',parameters=parameters,changed_vertices=int((delta>1e-8).sum()),maximum_delta_mm=float(delta.max()*1000),outside_mask_delta_mm=float(delta[fixed].max(initial=0)*1000),geometry_QA='PENDING_FRESH_INDEPENDENT_VALIDATION',anatomy_approved=False)


def blend_groom(parameters):
 from pathlib import Path
 root=Path(__file__).resolve().parents[4];meta=json.loads((root/parameters['manifest']).read_text(encoding='utf8'));path=root/parameters['positions'];assert hashlib.sha256(path.read_bytes()).hexdigest().upper()==parameters['positions_sha256']==meta['positions_sha256'];target=np.load(path,mmap_mode='r');reference=np.load(root/parameters['base_positions'],mmap_mode='r').reshape(-1,191,3);rng=np.random.default_rng(848);rows=[]
 for domain in meta['domains']:
  ob=bpy.data.objects[domain['name']];N=domain['points_per_curve'];count=domain['curves'];start=domain['curve_offset'];assert len(ob.data.curves)==count and all(len(c.points)==N for c in ob.data.curves)
  raw=np.empty(len(ob.data.points)*3,np.float32);ob.data.attributes['position'].data.foreach_get('vector',raw);m=np.array(ob.matrix_world);inverse=np.linalg.inv(m);base=(raw.reshape(-1,3)@m[:3,:3].T+m[:3,3]).reshape(count,N,3);assert np.linalg.norm(base-reference[start:start+count],axis=2).max()<3e-6
  radii=np.empty(len(ob.data.points),np.float32);ob.data.attributes['radius'].data.foreach_get('value',radii);radius_hash=hashlib.sha256(radii.tobytes()).hexdigest();arc=np.c_[np.zeros(count),np.cumsum(np.linalg.norm(np.diff(base,axis=1),axis=2),axis=1)];u=np.clip((arc-parameters['transition_start_m'])/parameters['transition_length_m'],0,1);u=u*u*u*(10-15*u+6*u*u);amount=parameters['crown_fraction']+(parameters['tail_fraction']-parameters['crown_fraction'])*u;amount=np.clip(amount+rng.uniform(-.025,.025,(count,1))*u,0,1);result=base+amount[:,:,None]*(target[start:start+count]-base);result[:,0]=base[:,0];local=result.reshape(-1,3)@inverse[:3,:3].T+inverse[:3,3];ob.data.attributes['position'].data.foreach_set('vector',local.astype(np.float32).ravel());ob.data.update_tag();verify=np.empty_like(radii);ob.data.attributes['radius'].data.foreach_get('value',verify);assert hashlib.sha256(verify.tobytes()).hexdigest()==radius_hash
  rows.append(dict(name=ob.name,curves=count,controls=count*N,maximum_control_delta_mm=float(np.linalg.norm(result-base,axis=2).max()*1000),maximum_segment_mm=float(np.linalg.norm(np.diff(result,axis=1),axis=2).max()*1000),roots_unchanged=True,radii_unchanged=True))
 bpy.context.view_layer.update();return dict(operation='blend_groom',parameters=parameters,domains=rows,continuous_clearance='CXM_NOT_ESTABLISHED',visual_QA='PENDING',goal_achieved=False)

OPERATIONS={'fair_joined_jaw':fair_joined_jaw,'blend_groom':blend_groom}


def screen_demo_hair(parameters):
 from pathlib import Path
 from mathutils import Matrix
 import sys
 root=Path(__file__).resolve().parents[4];sys.path.insert(0,str(root/'.runtime/facefit'))
 from native_subset_loader import load_subset
 from subset_studio import configure
 source=root/parameters['asset'];assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==parameters['asset_sha256'];out=root/parameters['output'];out.mkdir(parents=True,exist_ok=True)
 names=['long hair main','long hair strands','long hair growth mesh','Long hair head'];load_subset(source,names);objects=list(bpy.data.objects);previous={ob:ob.matrix_world.copy() for ob in objects};transform=Matrix.Translation((-.5,0,.01))@Matrix.Scale(.1,4)
 def depth(ob):
  result=0
  while ob.parent is not None:result+=1;ob=ob.parent
  return result
 for ob in sorted([q for q in objects if q.name in names],key=depth):
  ob.matrix_world=transform@previous[ob];bpy.context.view_layer.update()
 instance=bpy.data.objects['Long hair head'];assert instance.type=='EMPTY' and instance.instance_collection is not None
 for ob in instance.instance_collection.all_objects:
  if ob.name in bpy.context.scene.collection.objects:bpy.context.scene.collection.objects.unlink(ob)
 bpy.data.objects['long hair growth mesh'].hide_render=True
 for name in ['long hair main','long hair strands','Long hair head']:bpy.data.objects[name].hide_render=False
 head=bpy.data.objects['head'];assert head.type=='MESH';material=bpy.data.materials.new('ASSET_SCREEN_NEUTRAL_HEAD_NOT_DMV');material.use_nodes=True;pr=next(q for q in material.node_tree.nodes if q.type=='BSDF_PRINCIPLED');pr.inputs['Base Color'].default_value=(.28,.28,.28,1);pr.inputs['Roughness'].default_value=.6;head.data.materials.clear();head.data.materials.append(material);bpy.context.view_layer.update();rows=[];bounds=[]
 for name in ['long hair main','long hair strands']:
  ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;assert len(d.curves)>0;raw=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',raw);matrix=np.array(ev.matrix_world);v=raw.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];bounds.append(np.array([v.min(0),v.max(0)]));rows.append(dict(name=name,guide_curves=len(ob.data.curves),evaluated_curves=len(d.curves),evaluated_control_points=len(d.points)))
 lo=np.min(np.array(bounds)[:,0],axis=0);hi=np.max(np.array(bounds)[:,1],axis=0);assert (hi-lo).max()<1.5,(lo,hi);scale=max(float((hi[2]-lo[2])*1.12),float((hi[0]-lo[0])*1.12/.75));s=configure(target_z=float((lo[2]+hi[2])/2),scale=scale,width=576,height=768,samples=32);s.render.threads_mode='FIXED';s.render.threads=4;s.cycles.seed=0;s.render.use_persistent_data=False;s.render.filepath=str(out/'front.png');bpy.context.preferences.filepaths.save_version=0
 text=bpy.data.texts.new('ASSET_PROVENANCE_NOT_DMV');text.write('Original Daniel Bystedt Blender demo longhair. CC-BY-SA label, see https://www.blender.org/download/demo-files/ and original cached provenance. Asset screening only; generic source head is NOT DMV. No model measurement or identity acceptance.\n');bpy.ops.wm.save_as_mainfile(filepath=str(out/'source_asset.blend'));bpy.ops.render.render(write_still=True)
 return dict(source_sha256=parameters['asset_sha256'],source_unchanged=hashlib.sha256(source.read_bytes()).hexdigest().upper()==parameters['asset_sha256'],image=str(out/'front.png'),scene=str(out/'source_asset.blend'),curves=rows,scope='ORIGINAL_HAIR_ASSET_SCREEN_ONLY_NOT_DMV; generic head, no body/identity/measurement/clearance acceptance',creator='Daniel Bystedt',license_label='CC-BY-SA',license_version='CXM',goal_achieved=False,master_approved=False)


def fit_demo_hair(parameters):
 from pathlib import Path
 from mathutils import Matrix
 rootpath=Path(__file__).resolve().parents[4];source=rootpath/parameters['source_asset'];assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==parameters['source_asset_sha256'];old=[ob for ob in bpy.context.scene.objects if ob.type=='CURVES' and not ob.hide_render];assert old;dark=old[0].data.materials[0].copy()
 for node in dark.node_tree.nodes:
  if node.bl_idname=='ShaderNodeBsdfHairPrincipled':
   if parameters.get('hair_color') and 'Color' in node.inputs:node.inputs['Color'].default_value=(*parameters['hair_color'],1.)
   if 'Roughness' in node.inputs:node.inputs['Roughness'].default_value=parameters.get('hair_roughness',node.inputs['Roughness'].default_value)
 existing=set(bpy.data.objects)
 names=['long hair main','long hair strands','long hair growth mesh','Long hair head']
 with bpy.data.libraries.load(str(source),link=False) as (available,dest):
  assert all(q in available.objects for q in names);dest.objects=names
 main,strands,growth,anchor=dest.objects;needed=set(dest.objects)
 for ob in needed:
  if not ob.users_scene:bpy.context.scene.collection.objects.link(ob)
 anchor.instance_type='NONE';anchor.instance_collection=None
 for ob in old:ob.hide_render=True;ob.hide_set(True)
 for ob in list(set(bpy.data.objects)-existing-needed):
  if not ob.users_scene and ob.type not in ['EMPTY']:bpy.data.objects.remove(ob,do_unlink=True)
 bpy.context.view_layer.update();world=anchor.matrix_world.copy();source_scale=np.linalg.norm(np.array(world)[:3,:3],axis=0);assert np.max(abs(source_scale-.1))<1e-5,source_scale
 if parameters['mirror_x']:world=Matrix.Diagonal((-1.,1.,1.,1.))@world
 anchor.parent=bpy.data.objects['Armature'];anchor.parent_type='BONE';anchor.parent_bone='head';bpy.context.view_layer.update();anchor.matrix_world=world;bpy.context.view_layer.update();assert np.max(abs(np.array(anchor.matrix_world)-np.array(world)))<2e-6
 growth.hide_render=True;main.hide_render=False;strands.hide_render=False
 # The source's mesh/UV/rest attributes and native surface deformation remain intact.
 wrap=growth.modifiers.new('DMV_Actual_Head_Surface_Fit','SHRINKWRAP');wrap.target=bpy.data.objects['Body'];wrap.wrap_method='NEAREST_SURFACEPOINT';wrap.wrap_mode='ABOVE_SURFACE';wrap.offset=parameters['root_offset_m']/float(np.linalg.norm(np.array(growth.matrix_world)[:3,0]));bpy.context.view_layer.update()
 visited=set();density_nodes=0
 def material_nodes(tree):
  if tree in visited:return
  visited.add(tree)
  for node in tree.nodes:
   for socket in node.inputs:
    if socket.type=='MATERIAL' and not socket.is_linked and hasattr(socket,'default_value'):socket.default_value=dark
   if node.type=='GROUP' and node.node_tree:material_nodes(node.node_tree)
 for ob in [main,strands]:
  ob.data.materials.clear();ob.data.materials.append(dark)
  for mod in ob.modifiers:
   if mod.type=='NODES':
    material_nodes(mod.node_group)
    if ob==main:
     for node in mod.node_group.nodes:
      if node.name=='Group.005' and 'Density' in node.inputs:node.inputs['Density'].default_value=parameters['density'];density_nodes+=1
  data=ob.data;raw=np.empty(len(data.points)*3,np.float32);data.attributes['position'].data.foreach_get('vector',raw);matrix=np.array(ob.matrix_world);inverse=np.linalg.inv(matrix);v=raw.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];start=0
  for curve in data.curves:
   end=start+len(curve.points);q=v[start:end];arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];u=np.clip(arc/.06,0,1);fade=u*u*(3-2*u);q[:,2]-=np.maximum(0,parameters['extension_anchor_z']-q[:,2])*(parameters['length_factor']-1)*fade;start=end
  data.attributes['position'].data.foreach_set('vector',(v@inverse[:3,:3].T+inverse[:3,3]).astype(np.float32).ravel());data.update_tag()
 assert density_nodes==1,density_nodes;bpy.context.view_layer.update();rows=[]
 for ob in [main,strands]:
  ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;assert len(d.curves)>=(10000 if ob==main else 1),'Unexpected generated hair count: '+str(len(d.curves));radius=np.empty(len(d.points),np.float32);d.attributes['radius'].data.foreach_get('value',radius);worldscale=float(np.linalg.norm(np.array(ev.matrix_world)[:3,0]));maximum=float(radius.max()*worldscale);factor=min(1.,parameters['max_world_radius_m']/max(maximum,1e-10))
  if factor<1.:
   ng=bpy.data.node_groups.new('DMV_Physical_Hair_Radius','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');n,l=ng.nodes,ng.links;gi=n.new('NodeGroupInput');go=n.new('NodeGroupOutput');rad=n.new('GeometryNodeInputRadius');mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=factor;l.new(rad.outputs[0],mul.inputs[0]);setrad=n.new('GeometryNodeSetCurveRadius');l.new(gi.outputs[0],setrad.inputs['Curve']);l.new(mul.outputs[0],setrad.inputs['Radius']);l.new(setrad.outputs[0],go.inputs[0]);mod=ob.modifiers.new('DMV_Physical_Hair_Radius','NODES');mod.node_group=ng
  rows.append(dict(name=ob.name,guides=len(ob.data.curves),generated_curves=len(d.curves),generated_points=len(d.points),original_max_world_radius_mm=maximum*1000,radius_factor=factor))
 bpy.context.view_layer.update();post=[]
 if parameters.get('target_tip_z') is not None:
  ev=main.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;lengths=np.array([len(q.points) for q in d.curves]);raw=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',raw);m=np.array(ev.matrix_world);v=raw.reshape(-1,3)@m[:3,:3].T+m[:3,3];tip_z=float(np.percentile(v[np.cumsum(lengths)-1,2],10));anchor_z=parameters['extension_anchor_z'];factor=float(np.clip((anchor_z-parameters['target_tip_z'])/max(anchor_z-tip_z,.001),1,4))
  for ob in [main,strands]:
   ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;lengths=np.array([len(q.points) for q in d.curves]);starts=np.r_[0,np.cumsum(lengths[:-1])];raw=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',raw);matrix=np.array(ev.matrix_world);v=raw.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];roots=v[starts].copy();assert abs(matrix[2,0])+abs(matrix[2,1])<1e-6 and matrix[2,2]>0;scale=float(matrix[2,2]);local_anchor=(anchor_z-matrix[2,3])/scale
   ng=bpy.data.node_groups.new('DMV_Root_Locked_Hair_Length','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');n,l=ng.nodes,ng.links;gi=n.new('NodeGroupInput');go=n.new('NodeGroupOutput');pos=n.new('GeometryNodeInputPosition');xyz=n.new('ShaderNodeSeparateXYZ');l.new(pos.outputs[0],xyz.inputs[0]);below=n.new('ShaderNodeMath');below.operation='SUBTRACT';below.inputs[0].default_value=local_anchor;l.new(xyz.outputs['Z'],below.inputs[1]);positive=n.new('ShaderNodeMath');positive.operation='MAXIMUM';positive.inputs[1].default_value=0;l.new(below.outputs[0],positive.inputs[0]);length=n.new('GeometryNodeSplineParameter');fade=n.new('ShaderNodeMapRange');fade.interpolation_type='SMOOTHERSTEP';fade.clamp=True;fade.inputs['From Min'].default_value=.02/scale;fade.inputs['From Max'].default_value=.10/scale;l.new(length.outputs['Length'],fade.inputs['Value']);multiply=n.new('ShaderNodeMath');multiply.operation='MULTIPLY';l.new(positive.outputs[0],multiply.inputs[0]);l.new(fade.outputs['Result'],multiply.inputs[1]);amount=n.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.inputs[1].default_value=-(factor-1);l.new(multiply.outputs[0],amount.inputs[0]);offset=n.new('ShaderNodeCombineXYZ');l.new(amount.outputs[0],offset.inputs['Z']);setpos=n.new('GeometryNodeSetPosition');l.new(gi.outputs[0],setpos.inputs['Geometry']);l.new(offset.outputs[0],setpos.inputs['Offset']);l.new(setpos.outputs[0],go.inputs[0]);mod=ob.modifiers.new('DMV_Root_Locked_Hair_Length','NODES');mod.node_group=ng;bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());actual=np.empty(len(ev.data.points)*3,np.float32);ev.data.attributes['position'].data.foreach_get('vector',actual);actual=actual.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];root_error=float(np.linalg.norm(actual[starts]-roots,axis=1).max());assert root_error<3e-6;post.append(dict(object=ob.name,length_factor=factor,tip_reference_p10_z_m=tip_z,world_minimum_z_m=float(actual[:,2].min()),maximum_root_delta_mm=root_error*1000))
 bpy.context.view_layer.update();text=bpy.data.texts.new('DMV_SOURCE_HAIR_ADAPTATION');text.write('Hair derived from Daniel Bystedt Blender demo, CC-BY-SA label. https://www.blender.org/download/demo-files/ . Preserve applicable attribution/sharealike. Generic source head is not used. Project adapts scalp fit, guide length, density, mirror and shading for DMV. License version/approval for publication remains CXM.\n')
 return dict(operation='fit_demo_hair',parameters=parameters,generated=rows,post_length=post,identity_body_mesh='UNCHANGED_BY_THIS_OPERATION',source_generic_head_rendered=False,continuous_hair_clearance='CXM_PENDING',goal_achieved=False,master_approved=False)

OPERATIONS['fit_demo_hair']=fit_demo_hair


def drape_fitted_hair(parameters):
 """Preserve procedural source, create editable evaluated native hair and bring one shoulder lock forward."""
 from mathutils.bvhtree import BVHTree
 from mathutils import Vector
 rng=np.random.default_rng(parameters.get('seed',20261202));body=bpy.data.objects['Body'];ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());bm=ev.to_mesh();bm.calc_loop_triangles();tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in bm.vertices],[list(q.vertices) for q in bm.loop_triangles],all_triangles=True);ev.to_mesh_clear();rows=[]
 def smooth(x):
  x=np.clip(x,0,1);return x*x*x*(10-15*x+6*x*x)
 for name in ['long hair main','long hair strands']:
  ob=bpy.data.objects[name];evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=evaluated.data;lengths=np.array([len(q.points) for q in d.curves],np.int32);starts=np.r_[0,np.cumsum(lengths[:-1])];ends=np.cumsum(lengths)-1;a=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',a);matrix=np.array(evaluated.matrix_world);inverse=np.linalg.inv(matrix);v=a.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];before=v.copy();roots=v[starts].copy();tips=v[ends];newdata=d.copy();newdata.name='DMV_Fitted_Editable_'+name.replace(' ','_');clone=ob.copy();clone.data=newdata;clone.name='DMV_Fitted_Editable_'+name.replace(' ','_');bpy.context.scene.collection.objects.link(clone)
  for mod in list(clone.modifiers):clone.modifiers.remove(mod)
  clone.matrix_world=ob.matrix_world.copy();clone.hide_render=False;clone.hide_set(False);ob.hide_render=True;ob.hide_set(True)
  # A frontal left-side bundle is selected once per curve; root points remain exact.
  choose=(roots[:,0]<parameters['root_x_max_m'])&(roots[:,1]<parameters['root_y_max_m'])&(tips[:,0]<parameters['tip_x_max_m'])&(tips[:,2]<1.48);indices=np.flatnonzero(choose);ray_count=0;changed=0
  for ci in indices:
   lo,hi=starts[ci],ends[ci]+1;q=v[lo:hi];arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];fade=smooth((arc-.065)/.13)*smooth((1.49-q[:,2])/.11);phase=rng.uniform(0,6.283185);curve_gap=parameters['surface_gap_m']+rng.uniform(0,.003);active=np.flatnonzero(fade>.00001)
   for j in active:
    target=q[j].copy();target[0]+=parameters['wave_m']*np.sin(arc[j]*2*np.pi/.17+phase)*fade[j];hit,normal,face,distance=tree.ray_cast(Vector((float(target[0]),-.7,float(target[2]))),Vector((0,1,0)),1.4)
    if hit is None:continue
    gap=curve_gap;front=float(hit.y)-gap;desired=min(q[j,1],front);q[j,0]=target[0];q[j,1]+=(desired-q[j,1])*fade[j];ray_count+=1
   for _ in range(parameters.get('smoothing_passes',0)):
    filtered=q.copy();filtered[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])*.25;q+=fade[:,None]*(filtered-q)
   v[lo:hi]=q;changed+=int(np.linalg.norm(q-before[lo:hi],axis=1).max()>1e-7)
  newdata.attributes['position'].data.foreach_set('vector',(v@inverse[:3,:3].T+inverse[:3,3]).astype(np.float32).ravel());newdata.update_tag();bpy.context.view_layer.update();ev=clone.evaluated_get(bpy.context.evaluated_depsgraph_get());actual=np.empty(len(ev.data.points)*3,np.float32);ev.data.attributes['position'].data.foreach_get('vector',actual);m=np.array(ev.matrix_world);actual=actual.reshape(-1,3)@m[:3,:3].T+m[:3,3];root_error=float(np.linalg.norm(actual[starts]-roots,axis=1).max());assert root_error<3e-6;rows.append(dict(object=clone.name,curves=len(lengths),selected_curves=len(indices),changed_curves=changed,surface_rays=ray_count,root_error_mm=root_error*1000,maximum_delta_mm=float(np.linalg.norm(actual-before,axis=1).max()*1000),source_procedural_object=ob.name,source_retained_hidden=True))
 return dict(operation='drape_fitted_hair',parameters=parameters,domains=rows,editable_native_curves=True,procedural_source_retained=True,continuous_clearance='CXM_PENDING',whole_goal_achieved=False)

OPERATIONS['drape_fitted_hair']=drape_fitted_hair


def build_supported_groom(parameters):
 from pathlib import Path
 import subprocess,sys,os
 root=Path(__file__).resolve().parents[4];folder=root/parameters['output'];folder.mkdir(parents=True,exist_ok=True);domains=[];originals={}
 def evaluated_mesh(name):
  ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles();a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);mat=np.array(ev.matrix_world);v=(a.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]).astype(np.float32);f=np.array([q.vertices[:] for q in m.loop_triangles],np.int32);ev.to_mesh_clear();return v,f
 vertices=[];faces=[];offset=0;target_rows=[]
 for name in ['Body','DMV_Gray_Unitard','Eyes_v288','DMV_Cornea_Left_v288','DMV_Cornea_Right_v288','DMV_Origin_Aligned_Lashes_v658']:
  v,f=evaluated_mesh(name);vertices.append(v);faces.append(f+offset);offset+=len(v);target_rows.append(dict(object=name,vertices=len(v),triangles=len(f),world_sha256=hashlib.sha256(v.tobytes()).hexdigest().upper(),triangle_sha256=hashlib.sha256(f.tobytes()).hexdigest().upper()))
 np.savez(folder/'targets.npz',vertices=np.vstack(vertices),triangles=np.vstack(faces));(folder/'target_manifest.json').write_text(json.dumps(target_rows,indent=2),encoding='utf8')
 for name,short in [('long hair main','main'),('long hair strands','strands')]:
  ob=bpy.data.objects[name];originals[short]=ob;ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;lengths=np.array([len(q.points) for q in d.curves],np.int32);starts=np.r_[0,np.cumsum(lengths[:-1])];a=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',a);matrix=np.array(ev.matrix_world);v=a.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3];select=np.arange(0,len(lengths),parameters['preview_stride'] if short=='main' else 1);indices=np.concatenate([np.arange(starts[i],starts[i]+lengths[i]) for i in select]);np.savez(folder/(short+'_input.npz'),world=v[indices].astype(np.float32),lengths=lengths[select]);domains.append(dict(name=short,file=short+'_input.npz',source_object=name,source_curves=len(lengths),selected_curves=len(select)))
 (folder/'domains.json').write_text(json.dumps(domains,indent=2),encoding='utf8');(folder/'parameters.json').write_text(json.dumps(parameters,indent=2),encoding='utf8');python=root/'.runtime/python_psf_31210/bin/python.exe';solver=root/'P1_DMV_Model/02_Specs_Briefs/specs/head/tools/solve_supported_groom.py'
 with (folder/'solver.log').open('w',encoding='utf8') as log:
  code=subprocess.call([str(python),'-X','utf8',str(solver),str(folder)],cwd=root,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 assert code==0,'Native groom solver failed: '+str(folder/'solver.log');report=json.loads((folder/'support_report.json').read_text());assert report['status']=='PASS','Conservative whole groom check not PASS: '+str(folder/'support_report.json');rows=[]
 for item in domains:
  ob=originals[item['name']];solved=np.load(folder/(item['name']+'_supported.npz'));v=solved['world'];radii=solved['radii'];matrix=np.array(ob.matrix_world);inverse=np.linalg.inv(matrix);scale=float(np.linalg.norm(matrix[:3,0]));data=bpy.data.hair_curves.new('DMV_Supported_'+item['name']);data.add_curves([v.shape[1]]*len(v));data.attributes['position'].data.foreach_set('vector',(v.reshape(-1,3)@inverse[:3,:3].T+inverse[:3,3]).astype(np.float32).ravel());data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',(radii/scale).astype(np.float32).ravel());data.set_types(type='POLY')
  for material in ob.data.materials:data.materials.append(material)
  clone=ob.copy();clone.data=data;clone.name=data.name;bpy.context.scene.collection.objects.link(clone)
  for mod in list(clone.modifiers):clone.modifiers.remove(mod)
  clone.matrix_world=ob.matrix_world.copy();clone.hide_render=False;clone.hide_set(False);ob.hide_render=True;ob.hide_set(True);rows.append(dict(object=clone.name,curves=len(v),points=len(v)*v.shape[1],native_type='POLY',tapered_world_radius_um=[float(radii.min()*1e6),float(radii.max()*1e6)],source_procedural_object=ob.name,source_retained_hidden=True))
 bpy.context.view_layer.update();return dict(operation='build_supported_groom',parameters=parameters,domains=rows,continuous_support_report=str((folder/'support_report.json').relative_to(root)),support_scope=report['scope'],final_rendered_geometry_QA='PENDING',native_editable=True,goal_achieved=False)

OPERATIONS['build_supported_groom']=build_supported_groom


def apply_verified_supported_groom(parameters):
 from pathlib import Path
 root=Path(__file__).resolve().parents[4];folder=root/parameters['output'];source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==parameters['source_scene_sha256'];rp=folder/'support_report.json';assert hashlib.sha256(rp.read_bytes()).hexdigest().upper()==parameters['report_sha256'];report=json.loads(rp.read_text());assert report['status']=='PASS' and report['source_scene_sha256']==parameters['source_scene_sha256'];rows=[]
 for short,original in [('main','long hair main'),('strands','long hair strands')]:
  file=folder/(short+'_supported.npz');assert hashlib.sha256(file.read_bytes()).hexdigest().upper()==parameters['files_sha256'][short]==report['files_sha256'][short];solved=np.load(file);v=solved['world'];lengths=solved['lengths'];radii=solved['radii'];ob=bpy.data.objects[original];matrix=np.array(ob.matrix_world);inverse=np.linalg.inv(matrix);scale=float(np.linalg.norm(matrix[:3,0]));data=bpy.data.hair_curves.new('DMV_Supported_'+short);data.add_curves(lengths.tolist());local=(v@inverse[:3,:3].T+inverse[:3,3]).astype(np.float32);data.attributes['position'].data.foreach_set('vector',local.ravel());data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',(radii/scale).astype(np.float32));data.set_types(type='POLY')
  for material in ob.data.materials:data.materials.append(material)
  clone=ob.copy();clone.data=data;clone.name=data.name;bpy.context.scene.collection.objects.link(clone)
  for mod in list(clone.modifiers):clone.modifiers.remove(mod)
  clone.matrix_world=ob.matrix_world.copy();clone.hide_render=False;clone.hide_set(False);ob.hide_render=True;ob.hide_set(True);bpy.context.view_layer.update();ev=clone.evaluated_get(bpy.context.evaluated_depsgraph_get());actual=np.empty(len(ev.data.points)*3,np.float32);ev.data.attributes['position'].data.foreach_get('vector',actual);m=np.array(ev.matrix_world);actual=actual.reshape(-1,3)@m[:3,:3].T+m[:3,3];error=float(np.linalg.norm(actual-v,axis=1).max());assert error<3e-6;rows.append(dict(object=clone.name,curves=len(lengths),points=len(v),native_type='POLY',writeback_maximum_error_um=error*1e6,tapered_world_radius_um=[float(radii.min()*1e6),float(radii.max()*1e6)],source_procedural_object=ob.name,source_retained_hidden=True,removed_stray_curves=next(q['removed_curves'] for q in report['domains'] if q['name']==short)))
 return dict(operation='apply_verified_supported_groom',parameters=parameters,domains=rows,pre_save_geometry_report=str(rp.relative_to(root)),report_sha256=parameters['report_sha256'],actual_native_writeback_within_proof_15um_guard=True,final_rendered_geometry_QA='PENDING',native_editable=True,goal_achieved=False)

OPERATIONS['apply_verified_supported_groom']=apply_verified_supported_groom


def apply_head_origin_projection(parameters):
 from pathlib import Path
 import sys
 folder=next(p for p in Path(__file__).resolve().parents if (p/'02_Masters').is_dir() and (p/'AGENTS.md').is_file())/'P1_DMV_Model/02_Specs_Briefs/specs/head/tools';sys.path.insert(0,str(folder))
 from apply_head_origin_projection import apply
 return apply(parameters)

OPERATIONS['apply_head_origin_projection']=apply_head_origin_projection


def fair_jaw_curvature(parameters):
 from pathlib import Path
 import sys
 folder=next(p for p in Path(__file__).resolve().parents if (p/'02_Masters').is_dir() and (p/'AGENTS.md').is_file())/'P1_DMV_Model/02_Specs_Briefs/specs/head/tools';helper=folder/'fair_jaw_curvature.py';assert hashlib.sha256(helper.read_bytes()).hexdigest().upper()==parameters['helper_code_sha256'];sys.path.insert(0,str(folder))
 from fair_jaw_curvature import apply
 return apply(parameters)

OPERATIONS['fair_jaw_curvature']=fair_jaw_curvature


def apply_head_local_delta(parameters):
 from pathlib import Path
 import sys
 folder=next(p for p in Path(__file__).resolve().parents if (p/'02_Masters').is_dir() and (p/'AGENTS.md').is_file())/'P1_DMV_Model/02_Specs_Briefs/specs/head/tools';helper=folder/'apply_head_local_delta.py';assert hashlib.sha256(helper.read_bytes()).hexdigest().upper()==parameters['helper_code_sha256'];sys.path.insert(0,str(folder))
 from apply_head_local_delta import apply
 return apply(parameters)

OPERATIONS['apply_head_local_delta']=apply_head_local_delta
