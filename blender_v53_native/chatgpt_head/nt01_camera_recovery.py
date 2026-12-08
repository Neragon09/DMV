"""NT-01 camera recovery from retained Origin_1_UV, adapted from OCI_HEAD/tools/diagnose_origin1_camera.py.
No source photo is read or exported. This is a projection hypothesis, not independent
camera calibration or proof of likeness. Caller must compare to approved Origin (1).
Use on a disposable Blender scene; caller restores camera/render settings.
"""
import bpy,numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
def recover():
    head=bpy.data.objects['DMV_CSG_Head_v289'];ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());points=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',points);mat=np.array(ev.matrix_world);world=points.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];uvlayer=mesh.uv_layers.get('Origin_1_UV');assert uvlayer,'Missing existing projection UV';loops=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',loops);uv=np.empty(len(mesh.loops)*2,np.float32);uvlayer.data.foreach_get('uv',uv);sumuv=np.zeros((len(world),2));np.add.at(sumuv,loops,uv.reshape(-1,2));count=np.bincount(loops,minlength=len(world));uv=sumuv/np.maximum(count[:,None],1);valid=(count>0)&(world[:,2]>1.405)&(world[:,2]<1.645)&(uv[:,0]>.15)&(uv[:,0]<.85)&(uv[:,1]>.4)&(uv[:,1]<.99);attr=mesh.attributes.get('Origin_1_View')
    if attr:
     if attr.data_type=='FLOAT':value=np.array([q.value for q in attr.data])
     else:value=np.array([q.color[0] for q in attr.data])
     if attr.domain=='CORNER':acc=np.zeros(len(world));np.add.at(acc,loops,value);value=acc/np.maximum(count,1)
     if len(value)==len(world):valid&=value>.35
    ids=np.flatnonzero(valid);assert len(ids)>500;ids=ids[np.linspace(0,len(ids)-1,min(5000,len(ids))).astype(int)];X=world[ids];W,H=612,915;target=uv[ids]*np.array([W,H]);target[:,1]=H-target[:,1];ev.to_mesh_clear()
    def fit(x,y):
     center=x.mean(0);scale=np.sqrt(3)/np.linalg.norm(x-center,axis=1).mean();T3=np.eye(4);T3[:3,:3]*=scale;T3[:3,3]=-center*scale;center2=y.mean(0);scale2=np.sqrt(2)/np.linalg.norm(y-center2,axis=1).mean();T2=np.array([[scale2,0,-center2[0]*scale2],[0,scale2,-center2[1]*scale2],[0,0,1.]]);xh=np.c_[x,np.ones(len(x))]@T3.T;yh=np.c_[y,np.ones(len(y))]@T2.T;A=np.zeros((len(x)*2,12));A[::2,:4]=xh;A[1::2,4:8]=xh;A[::2,8:]=-yh[:,0,None]*xh;A[1::2,8:]=-yh[:,1,None]*xh;_,_,vh=np.linalg.svd(A,full_matrices=False);return np.linalg.inv(T2)@vh[-1].reshape(3,4)@T3
    holdout=np.arange(len(X))%5==0
    inlier=~holdout
    for iteration in range(5):
     P=fit(X[inlier],target[inlier]);p=np.c_[X,np.ones(len(X))]@P.T;pred=p[:,:2]/p[:,2,None];err=np.linalg.norm(pred-target,axis=1);inlier=(~holdout)&(err<max(1.0,float(np.percentile(err[~holdout],70)*3)))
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
    final=projected();residual=np.linalg.norm(final-goal,axis=1)
    hold=np.array([world_to_camera_view(s,cam,Vector(q))[:] for q in X[holdout]])
    hold_pred=np.c_[hold[:,0]*W,(1-hold[:,1])*H]
    hold_res=np.linalg.norm(hold_pred-target[holdout],axis=1)
    report=dict(status="UV_PROJECTION_HYPOTHESIS",reference_sha256="43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab",resolution=[W,H],correspondences=len(X),inliers=int(inlier.sum()),held_out=int(holdout.sum()),fit_median_px=float(np.median(residual)),fit_p95_px=float(np.percentile(residual,95)),heldout_median_px=float(np.median(hold_res)),heldout_p95_px=float(np.percentile(hold_res,95)),camera_world=pose.tolist(),lens_mm=float(camdata.lens),shift=[camdata.shift_x,camdata.shift_y],pixel_aspect=[s.render.pixel_aspect_x,s.render.pixel_aspect_y],scope="Reconstruction of retained UV projection only; no independent photo calibration, no identity threshold or approval.")
    assert np.isfinite(hold_res).all() and camdata.lens>0
    return cam,report
