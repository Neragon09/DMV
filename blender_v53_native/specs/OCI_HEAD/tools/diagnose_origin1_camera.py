"""Recover internal primary-photo projection and show actual eye aperture. Does not edit source."""
from pathlib import Path
import bpy,numpy as np,json,sys,hashlib,math
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'.runtime/facefit';OUT=ROOT/'.runtime/dmv_oci_head/origin1_camera';source=ROOT/'.runtime/dmv_oci_head/head_origin1_projection_1/candidate.blend';source_hash=hashlib.sha256(source.read_bytes()).hexdigest().upper();sys.path.insert(0,str(BASE));from native_subset_loader import load_subset
names=['Body','Armature','DMV_CSG_Head_v289','Eyes_v288','DMV_Cornea_Left_v288','DMV_Cornea_Right_v288','DMV_Origin_Aligned_Lashes_v658'];load_subset(source,names);head=bpy.data.objects['DMV_CSG_Head_v289'];ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());points=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',points);mat=np.array(ev.matrix_world);world=points.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];uvlayer=mesh.uv_layers.get('Origin_1_UV');assert uvlayer,'Missing existing projection UV';loops=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',loops);uv=np.empty(len(mesh.loops)*2,np.float32);uvlayer.data.foreach_get('uv',uv);sumuv=np.zeros((len(world),2));np.add.at(sumuv,loops,uv.reshape(-1,2));count=np.bincount(loops,minlength=len(world));uv=sumuv/np.maximum(count[:,None],1);valid=(count>0)&(world[:,2]>1.405)&(world[:,2]<1.645)&(uv[:,0]>.15)&(uv[:,0]<.85)&(uv[:,1]>.4)&(uv[:,1]<.99);attr=mesh.attributes.get('Origin_1_View')
if attr:
 if attr.data_type=='FLOAT':value=np.array([q.value for q in attr.data])
 else:value=np.array([q.color[0] for q in attr.data])
 if attr.domain=='CORNER':acc=np.zeros(len(world));np.add.at(acc,loops,value);value=acc/np.maximum(count,1)
 if len(value)==len(world):valid&=value>.35
ids=np.flatnonzero(valid);assert len(ids)>500;ids=ids[np.linspace(0,len(ids)-1,min(5000,len(ids))).astype(int)];X=world[ids];W,H=612,915;target=uv[ids]*np.array([W,H]);target[:,1]=H-target[:,1];ev.to_mesh_clear()
def fit(x,y):
 center=x.mean(0);scale=np.sqrt(3)/np.linalg.norm(x-center,axis=1).mean();T3=np.eye(4);T3[:3,:3]*=scale;T3[:3,3]=-center*scale;center2=y.mean(0);scale2=np.sqrt(2)/np.linalg.norm(y-center2,axis=1).mean();T2=np.array([[scale2,0,-center2[0]*scale2],[0,scale2,-center2[1]*scale2],[0,0,1.]]);xh=np.c_[x,np.ones(len(x))]@T3.T;yh=np.c_[y,np.ones(len(y))]@T2.T;A=np.zeros((len(x)*2,12));A[::2,:4]=xh;A[1::2,4:8]=xh;A[::2,8:]=-yh[:,0,None]*xh;A[1::2,8:]=-yh[:,1,None]*xh;_,_,vh=np.linalg.svd(A,full_matrices=False);return np.linalg.inv(T2)@vh[-1].reshape(3,4)@T3
inlier=np.ones(len(X),bool)
for iteration in range(5):
 P=fit(X[inlier],target[inlier]);p=np.c_[X,np.ones(len(X))]@P.T;pred=p[:,:2]/p[:,2,None];err=np.linalg.norm(pred-target,axis=1);inlier=err<max(1.0,float(np.percentile(err,70)*3))
if np.linalg.det(P[:,:3])<0:P=-P
M=P[:,:3];q,t=np.linalg.qr(np.flipud(M).T);K=np.fliplr(np.flipud(t.T));R=np.flipud(q.T);sign=np.diag(np.where(np.diag(K)>=0,1.,-1.));K=K@sign;R=sign@R;K/=K[2,2];C=-np.linalg.solve(M,P[:,3]);assert np.linalg.det(R)>.99,'Cannot recover a physical right-handed camera';s=bpy.context.scene;camdata=bpy.data.cameras.new('Oci Internal Origin1 UV Camera');cam=bpy.data.objects.new(camdata.name,camdata);s.collection.objects.link(cam);pose=np.eye(4);pose[:3,:3]=R.T@np.diag([1.,-1.,-1.]);pose[:3,3]=C;cam.matrix_world=Matrix(pose);s.camera=cam;camdata.type='PERSP';camdata.sensor_fit='HORIZONTAL';camdata.sensor_width=36.;camdata.lens=float(K[0,0]*36/W);s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.pixel_aspect_x=float(np.clip(K[1,1]/K[0,0],.1,10));s.render.pixel_aspect_y=1.;sample=X[inlier][::max(1,int(inlier.sum()/250))];goal=target[inlier][::max(1,int(inlier.sum()/250))]
def projected():
 bpy.context.view_layer.update();v=np.array([world_to_camera_view(s,cam,Vector(q))[:] for q in sample]);return np.c_[v[:,0]*W,(1-v[:,1])*H]
# Solve actual Blender shifts/lens against the recovered UV projection, instead of assuming shift conventions.
for iteration in range(3):
 current=projected();columns=[];saved=[camdata.lens,camdata.shift_x,camdata.shift_y];steps=[.1,.0001,.0001]
 for parameter,step,value in zip(['lens','shift_x','shift_y'],steps,saved):
  setattr(camdata,parameter,value+step);columns.append(((projected()-current)/step).ravel());setattr(camdata,parameter,value)
 J=np.array(columns).T;delta=np.linalg.lstsq(J,(goal-current).ravel(),rcond=None)[0]
 for parameter,value,change in zip(['lens','shift_x','shift_y'],saved,delta):setattr(camdata,parameter,float(value+change))
final=projected();residual=np.linalg.norm(final-goal,axis=1);report=dict(status='PROJECTION_MATCHED' if np.median(residual)<1.5 else 'CXM',source_scene_sha256=source_hash,reference='01_Raw/DMV_orgin_face_model (1).jpg',reference_sha256=hashlib.sha256((ROOT/'01_Raw/DMV_orgin_face_model (1).jpg').read_bytes()).hexdigest().upper(),correspondences=len(X),inliers=int(inlier.sum()),DLT_median_error_px=float(np.median(err)),DLT_p95_error_px=float(np.percentile(err,95)),blender_median_error_px=float(np.median(residual)),blender_p95_error_px=float(np.percentile(residual,95)),intrinsic_from_existing_UV=K.tolist(),camera_world=pose.tolist(),lens_mm=float(camdata.lens),shift=[camdata.shift_x,camdata.shift_y],pixel_aspect=[s.render.pixel_aspect_x,s.render.pixel_aspect_y],scope='Camera recovered from existing SDK-derived Origin1UV, not independent calibration of the original camera. Eye mask omits cornea/lashes for aperture diagnosis; not final appearance or likeness QA.',goal_achieved=False);(OUT/'camera_fit.json').write_text(json.dumps(report,indent=2));print('ORIGIN1_PROJECTION',report['status'],report['blender_median_error_px'],flush=True)
if report['status']!='PROJECTION_MATCHED':sys.exit(0)
def emission(name,color):
 mat=bpy.data.materials.new(name);mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();output=nt.nodes.new('ShaderNodeOutputMaterial');shader=nt.nodes.new('ShaderNodeEmission');shader.inputs[0].default_value=(*color,1.);nt.links.new(shader.outputs[0],output.inputs['Surface']);return mat
black=emission('Oci Diagnostic Black',(0,0,0));white=emission('Oci Diagnostic White',(1,1,1))
for ob in list(s.objects):
 if ob.type in ['LIGHT','CURVES','CURVE']:ob.hide_render=True
 if ob.type=='MESH':
  if ob.name not in ['Body','Eyes_v288']:ob.hide_render=True;continue
  ob.hide_render=False;ob.data.materials.clear();ob.data.materials.append(white if ob.name=='Eyes_v288' else black)
world_bg=bpy.data.worlds.new('Oci Diagnostic Black World');world_bg.use_nodes=True;world_bg.node_tree.nodes.get('Background').inputs['Strength'].default_value=0;s.world=world_bg;s.render.film_transparent=False;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=4;s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.render.image_settings.file_format='PNG';s.render.filepath=str(OUT/'eye_aperture_mask.png');bpy.ops.render.render(write_still=True);assert hashlib.sha256(source.read_bytes()).hexdigest().upper()==source_hash;report['source_unchanged']=True;report['eye_mask']='.runtime/dmv_oci_head/origin1_camera/eye_aperture_mask.png';(OUT/'camera_fit.json').write_text(json.dumps(report,indent=2));print('ORIGIN1_EYE_APERTURE_DIAGNOSIS_READY',flush=True)
