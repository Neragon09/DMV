import numpy as np, json, trimesh, vtk
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from pathlib import Path
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy
R=Path(__file__).resolve().parents[1]; P=json.loads((R/'01_source/v2_profile_parameters.json').read_text())
step=.24
xs=np.arange(-32,32+step,step,dtype=np.float32); ys=np.arange(-22,16+step,step,dtype=np.float32); zs=np.arange(-2,167+step,step,dtype=np.float32)
X=xs[:,None]; Y=ys[None,:]; A=np.abs(X); shape=(len(xs),len(ys))
arm=np.array(P['arm_R_mirror_L']); arm=arm[arm[:,0]>=81]; arm=np.vstack([[76,24.6,-2.1,.2,.2],[78,24.5,-1.9,1.7,1.7],arm]); arm[-3:]=[[130,17.2,.1,4.25,4.2],[133,14.5,0,3.3,3.4],[135,13.6,0,.4,.4]]
leg=np.array(P['leg_R_mirror_L']); torso=np.array(P['torso']); torso[:,1]=0; head=np.array(P['head_generic'])
palm=np.array([[71.7,24.95,-2.7,.1,.2],[73,24.95,-2.7,2.55,1.3],[75.3,24.8,-2.5,2.8,1.65],[77.5,24.6,-2.15,2.55,1.7],[79.8,24.3,-1.8,1.95,1.85],[82,24.1,-1.55,1.8,1.9],[83,24,-1.4,.2,.2]])
fingers={'thumb':[[22.6,-3,77.5,1.03],[21.45,-3.9,74.8,.88],[21.05,-4.3,72.5,.70]],'index':[[22.9,-2.7,74.1,.86],[22.45,-2.9,70.9,.69],[22.35,-3.4,68,.61]],'middle':[[24.5,-2.65,74,.84],[24.5,-2.85,70.4,.70],[24.65,-3.25,67.1,.66]],'ring':[[26.1,-2.65,74,.78],[26.55,-2.8,70.8,.65],[26.65,-3.25,67.8,.59]],'little':[[27.55,-2.65,74.7,.72],[28.25,-2.8,72,.60],[28.55,-3.15,69.7,.51]]}
foot=np.array([[-12.3,6.75,1.65,.15,.2],[-11.2,6.75,1.65,2.7,1.5],[-10,6.8,2.15,4.2,2.05],[-7,6.8,2.5,4,2.5],[-3,6.8,3.2,3.15,3.2],[0,6.8,4,3.1,4],[3.5,6.8,3.6,3.15,3.6],[5.8,6.8,2.3,2.5,2.3],[6.7,6.8,1.8,.2,.3]])
toes={'hallux':[[3.8,-9.4,1.65,1.24],[3.65,-13,1.4,1.14],[3.55,-15,1.2,.95]],'second':[[6.05,-10,1.5,.92],[6.05,-13,1.25,.85],[6,-14.8,1.1,.76]],'third':[[7.85,-9.9,1.5,.86],[8,-12.4,1.25,.76],[8.05,-14,1,.66]],'fourth':[[9.5,-9.25,1.4,.79],[9.75,-11.5,1.15,.67],[9.85,-12.9,.95,.57]],'fifth':[[10.9,-8.4,1.35,.78],[11.25,-10.1,1.1,.62],[11.4,-11.3,.95,.53]]}
def spl(p,c):return PchipInterpolator(p[:,0],p[:,1:],axis=0,extrapolate=False)(c)
T,L,U,H,M=[spl(p,zs) for p in (torso,leg,arm,head,palm)]; F=spl(foot,ys)
def empty():return np.full(shape,30,dtype=np.float32)
def smin(a,b,k):return np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/(4*k)
def loft(p,mirror=False):
 if not np.isfinite(p[0]):return empty()
 cx,cy,rx,ry=p;return ((np.sqrt((((A if mirror else X)-cx)/rx)**2+((Y-cy)/ry)**2)-1)*min(rx,ry)).astype(np.float32)
def caps(seq,z):
 d=empty()
 for p,q in zip(seq,seq[1:]):
  a=np.array(p);b=np.array(q);delta=b[:3]-a[:3];t=np.clip(((A-a[0])*delta[0]+(Y-a[1])*delta[1]+(z-a[2])*delta[2])/np.dot(delta,delta),0,1)
  dd=np.sqrt((A-a[0]-t*delta[0])**2+(Y-a[1]-t*delta[1])**2+(z-a[2]-t*delta[2])**2)-(a[3]+t*(b[3]-a[3]));d=smin(d,dd,.25)
 return d
vol=np.empty((*shape,len(zs)),np.float32)
for i,z in enumerate(zs):
 t,l,u,h=loft(T[i]),loft(L[i],True),loft(U[i],True),loft(H[i])
 if np.isfinite(T[i,0]):
  cx,cy,rx,ry=T[i];yn=(Y-cy)/ry;back=np.clip(yn,0,1)
  t+=.52*back*np.exp(-(X/2.4)**2)*np.exp(-((z-115)/15)**2);t-=.35*back*np.exp(-((A-8)/4)**2)*np.exp(-((z-126)/7)**2);t+=.28*np.clip(-yn,0,1)*np.exp(-((z-109)/4)**2)*np.exp(-(X/7)**2)
 if np.isfinite(L[i,0]):
  cx,cy,rx,ry=L[i];yn=(Y-cy)/ry;l-=.7*np.exp(-((z-46.5)/3.3)**2)*np.clip(-yn,0,1)*np.exp(-((A-cx)/2.8)**2);l-=.48*np.exp(-((z-34)/6)**2)*np.clip(yn,0,1)*np.exp(-((A-cx+.9)/2.7)**2);l-=.42*np.exp(-((z-10.2)/1.7)**2)*np.exp(-((np.abs(A-cx)-rx)/1)**2)*np.exp(-((Y-cy)/2)**2)
 if np.isfinite(U[i,0]):
  cx,cy,rx,ry=U[i];yn=(Y-cy)/ry;u-=.45*np.exp(-((z-104)/3)**2)*np.clip(yn,0,1)*np.exp(-((A-cx)/2.8)**2);u-=.35*np.exp(-((z-94)/5)**2)*np.clip(-yn,0,1)*np.exp(-((A-cx)/3)**2)
 d=smin(smin(smin(t,l,3.2 if 76<z<94 else .6),u,3.5 if 125<z<138 else .35),h,1.1)
 if 64<z<84:
  dig=empty()
  for seq in fingers.values():dig=np.minimum(dig,caps(seq,z))
  d=smin(d,smin(loft(M[i],True),dig,.65),.7)
 if z<14:
  valid=np.isfinite(F[:,0]);cx,cz,rx,rz=np.nan_to_num(F,nan=1).T;fd=(np.sqrt(((A-cx)/rx)**2+((z-cz)/rz)**2)-1)*np.minimum(rx,rz);fd[:,~valid]=30;fd+=.55*np.exp(-((Y+2)/3.5)**2)*np.exp(-((A-4.1)/1.7)**2)*np.exp(-((z-.5)/1.4)**2)
  dig=empty()
  for seq in toes.values():dig=np.minimum(dig,caps(seq,z))
  d=smin(d,smin(fd,dig,.7),1.25)
 vol[:,:,i]=-smin(-d,np.full_like(d,z),.16)
print('field',vol.shape,flush=True)
sm=gaussian_filter(vol,1.5)
for i,z in enumerate(zs):
 if 64<z<84:
  w=np.clip((A-18)/3,0,1)*min(1,(z-64)/2,max(0,(77-z)/2))*.85;sm[:,:,i]=sm[:,:,i]*(1-w)+vol[:,:,i]*w
 if z<13:
  w=np.clip((13-z)/4,0,1)*.85;sm[:,:,i]=sm[:,:,i]*(1-w)+vol[:,:,i]*w
v,f,_,_=marching_cubes(sm,0,spacing=(step,)*3,allow_degenerate=False);v+=np.array([xs[0],ys[0],zs[0]]);m=trimesh.Trimesh(v,f,process=True);parts=m.split(only_watertight=False);m=max(parts,key=lambda x:len(x.faces));m.fix_normals();print('parts',[len(x.faces) for x in parts],flush=True)
m.vertices[:,2]-=m.bounds[0,2];m.vertices[:,2]*=165/m.bounds[1,2]
targets={'bust':(119.593,92),'waist':(104.671,58),'hip':(87.616,94)}
def central(m,z):
 p=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]);loops=p.discrete;ls=[l for l in loops if l[:,0].min()<0<l[:,0].max()];l=max(ls,key=lambda a:np.linalg.norm(np.diff(a,axis=0),axis=1).sum());return l,float(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()),len(loops)
for k,(z,target) in targets.items():
 for _ in range(3):
  l,per,n=central(m,z);ratio=target/per;p=m.vertices.copy();w=np.clip(1-np.abs(p[:,2]-z)/6,0,1);w=w*w*(3-2*w);w*=np.clip((np.max(np.abs(l[:,0]))+2.2-np.abs(p[:,0]))/2,0,1);ym=(l[:,1].min()+l[:,1].max())/2;p[:,0]*=1+(ratio-1)*w;p[:,1]=ym+(p[:,1]-ym)*(1+(ratio-1)*w);m.vertices=p
print('dense',len(m.faces),[(k,central(m,z)[1:]) for k,(z,t) in targets.items()],flush=True)
def decimate(m,count):
 poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(m.vertices),deep=True));poly.SetPoints(pts);cells=vtk.vtkCellArray();arr=np.column_stack((np.full(len(m.faces),3),m.faces)).astype(np.int64).ravel();cells.SetCells(len(m.faces),numpy_to_vtk(arr,deep=True,array_type=vtk.VTK_ID_TYPE));poly.SetPolys(cells);d=vtk.vtkQuadricDecimation();d.SetInputData(poly);d.SetTargetReduction(1-count/len(m.faces));d.VolumePreservationOn();d.Update();o=d.GetOutput();return trimesh.Trimesh(vtk_to_numpy(o.GetPoints().GetData()),vtk_to_numpy(o.GetPolys().GetData()).reshape(-1,4)[:,1:],process=True)
s=decimate(m,120000);s.fix_normals()
def export(m,name,glb=False):
 q=m.copy();q.apply_transform(np.diag([-.01,.01,.01,1.]));q.fix_normals();q.export(R/'02_mesh'/f'{name}.obj')
 if glb:q.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]));q.visual.vertex_colors=[145,151,161,255];q.export(R/'02_mesh'/f'{name}.glb')
export(m,'DMV_Anatomical_dense');export(s,'DMV_Anatomical_120k',True)
def qa(m):
 d={'vertices':len(m.vertices),'triangles':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'connected_components':len(m.split(only_watertight=False)),'euler_number':int(m.euler_number),'height_cm':float(np.ptp(m.vertices[:,2])),'floor_z_cm':float(m.bounds[0,2]),'cross_sections':{}}
 for k,(z,t) in targets.items():
  l,p,n=central(m,z);d['cross_sections'][k]={'z_cm':z,'target_cm':t,'mesh_cm':p,'error_cm':p-t,'pass':abs(p-t)<=.5,'loop_count':n}
 return d
report={'version':'3.0','status':'procedural anatomical proxy, not verified identity','tolerance_cm':.5,'dense':qa(m),'standard':qa(s),'discarded_components_faces':[len(x.faces) for x in parts if x is not max(parts,key=lambda x:len(x.faces))],'weight_kg_metadata':49,'checks_not_performed':['Blender execution','self intersection','deformation','camera calibrated overlay','physical mass','anatomical validation by specialist']}
for ext in ('obj','glb'):
 q=trimesh.load(R/'02_mesh'/f'DMV_Anatomical_120k.{ext}',force='mesh');report.setdefault('roundtrip',{})[ext]={'faces':len(q.faces),'watertight':bool(q.is_watertight),'height_m':float(q.extents[2 if ext=='obj' else 1])}
(R/'04_qa/validation.json').write_text(json.dumps(report,indent=2));(R/'01_source/v3_anatomical_parameters.json').write_text(json.dumps({'status':'H: procedural hypothesis','units':'cm','coordinates':P['source_coordinate_system'],'fingers_R_mirror_L':fingers,'toes_R_mirror_L':toes,'palm':palm.tolist(),'foot_y_profile':foot.tolist(),'arm':arm.tolist(),'target_sections':targets,'grid_step_cm':step},indent=2));print(json.dumps(report,indent=2),flush=True)
