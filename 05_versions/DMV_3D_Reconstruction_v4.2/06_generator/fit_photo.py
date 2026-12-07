"""Single-photo constrained landmark fit. Requires numpy scipy trimesh pillow. Argument: extracted v4.1 directory."""
from pathlib import Path
import sys,json,numpy as np,trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]; P=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'DMV_3D_Reconstruction_v4.1'
base=trimesh.load(P/'02_mesh/DMV_Facial_v41_body.obj',force='mesh',process=False);v=base.vertices.copy()*100; f=base.faces.copy()
# approximate model X/Z in cm; manually observed photo x/y in px; fit weight
raw=[('visible_eye_inner',1.90,151.56,350,230,1),('visible_eye_outer',4.20,151.74,410,242,.85),('visible_eye_center',3.05,151.65,383,234,.8),('partly_occluded_eye_inner',-1.90,151.56,290,220,.30),('nose_tip',0,147.85,306,273,.8),('nose_wing_image_left',-.94,147.27,289,280,.8),('nose_wing_image_right',.94,147.27,326,286,.8),('mouth_corner_image_left',-2.37,144.78,264,324,1),('mouth_corner_image_right',2.37,144.78,345,336,1),('mouth_center',0,144.68,302,332,1),('chin',0,141.85,298,398,.8)]
front=np.flatnonzero((v[:,1]<-4.5)&(v[:,2]>140)&(v[:,2]<160));tree=cKDTree(v[front][:,[0,2]])
a=[];obs=[];weights=[];meta=[]
for n,x,z,u,w,confidence in raw:
    ids=tree.query_ball_point([x,z],r=.16);ix=front[min(ids,key=lambda j:v[front[j],1])] if ids else front[tree.query([x,z])[1]]
    a.append(v[ix]);obs.append([u,w]);weights.append(confidence);meta.append({'name':n,'pixel_xy':[u,w],'weight':confidence,'source_vertex_index':int(ix),'source_xyz_cm':v[ix].tolist()})
a=np.array(a);obs=np.array(obs);weights=np.array(weights)
def S(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def G(x,z,cx,cz,sx,sz):return np.exp(-((x-cx)/sx)**2-((z-cz)/sz)**2)
def warp(p,k):
    o=p.copy();x,y,z=p.T; aa=np.abs(x); w=S((z-139.8)/1.5)*S((163.8-z)/4)*S((-y-1.0)/3.5)
    dz=PchipInterpolator([139.8,141.85,144.68,147.85,151.65,158,163.8],[0,k[0],k[1],k[2],k[3],0,0])(np.clip(z,139.8,163.8));o[:,2]+=w*dz
    o[:,0]+=w*np.sign(x)*(k[4]*G(aa,z,2.37,144.68,1.7,1.35)+k[5]*G(aa,z,.94,147.27,.65,1.1)+k[6]*G(aa,z,3.05,151.65,2,1.7));return o
def project(p,c):
    rot=Rotation.from_euler('yxz',c[:3]).as_matrix();q=p[:,[0,2,1]].copy();q[:,2]*=-1;q[:,1]-=150;q=q@rot.T;return np.column_stack([q[:,0],-q[:,1]])*c[3]+c[4:6]
cl=[-.65,-.65,-.55,8,50,50];ch=[.65,.65,.55,35,550,550]
c0=least_squares(lambda c:((project(a,c)-obs)*np.sqrt(weights[:,None])/3).ravel(),[0,0,-.12,16,320,270],bounds=(cl,ch),max_nfev=250).x
bounds=np.array([.65,.65,.55,.55,.40,.27,.30]);sig=bounds*.7
def residual(t):
    c=t[:6];k=t[6:];return np.r_[((project(warp(a,k),c)-obs)*np.sqrt(weights[:,None])/3).ravel(),k/sig,(c[:3]-c0[:3])/.18]
fit=least_squares(residual,np.r_[c0,np.zeros(7)],bounds=(np.r_[cl,-bounds],np.r_[ch,bounds]),max_nfev=250);c,k=fit.x[:6],fit.x[6:];p=warp(v,k)
# Keep eye sockets and eyeballs geometrically aligned by translating the separate spheres.
es=[];centers=[]
for n,sign in [('Eye_R',-1),('Eye_L',1)]:
    old=np.array([sign*3.05,-6.48,151.65]);new=warp(old[None,:],k)[0];centers.append({'name':n,'old_cm':old.tolist(),'new_cm':new.tolist()})
    e=trimesh.load(P/'02_mesh'/f'{n}.obj',force='mesh',process=False);e.apply_translation((new-old)/100);es.append((n,e))
    x,y,z=p.T;dx=x-new[0];dz=z-new[2];rho=np.sqrt(dx*dx+dz*dz);sf=new[1]-np.sqrt(np.maximum(1.24**2-rho*rho,0));zz=dz-sign*.055*dx;ap=np.where(zz>=0,.39,.30);q=np.sqrt((dx/1.12)**2+(zz/ap)**2)
    w=S((1.38-rho)/.20)*S((-y-3.5)/2.4)*S((z-148.5)/1.2);target=sf+.20*(1-S((q-.72)/.40))-.13*S((q-.72)/.40);outer=np.minimum(y,sf-.10);blend=S((q-1.06)/.47);target=(1-blend)*target+blend*outer;p[:,1]+=.45*w*(target-y)
m=trimesh.Trimesh(p/100,f,process=False);m.visual.vertex_colors=[177,183,194,255];mask=v[:,2]<=139.8
report={'version':'4.2','status':'single-photo fit prototype; identity not accepted','source':'primary_face.jpg','image_size_px':list(Image.open(R/'01_source/primary_face.jpg').size),'weight_kg_metadata':49,'fit':{'method':'manual 2D anchors + weak-perspective camera + regularized symmetric warp','parameter_order':['chin_z','mouth_z','nose_z','eye_z','mouth_halfwidth','nose_halfwidth','eye_spacing_half'],'shape_delta_cm':k.tolist(),'camera_baseline':c0.tolist(),'camera_refined':c.tolist(),'rmse_px_baseline':float(np.sqrt(np.average(np.sum((project(a,c0)-obs)**2,axis=1),weights=weights))),'rmse_px_refined':float(np.sqrt(np.average(np.sum((project(warp(a,k),c)-obs)**2,axis=1),weights=weights))),'note':'In-sample anchor reprojection before local eyelid adjustment; not identity accuracy.'},'body':{'vertices':len(m.vertices),'triangles':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'euler':int(m.euler_number),'height_cm':float(m.extents[2]*100),'locked_vertices':int(mask.sum()),'max_locked_vertex_delta_mm':float(np.max(np.linalg.norm(m.vertices[mask]-base.vertices[mask],axis=1))*1000),'cross_sections':{}},'eyes':centers,'unverified':['true eyelid topology','self-intersection','3D depth and asymmetry','identity match','Blender runtime','rig deformation']}
for name,z,t in [('bust',1.19593,92),('waist',1.04671,58),('hip',.87616,94)]:
    loops=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]).discrete;q=max(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()*100 for l in loops if l[:,0].min()<0<l[:,0].max());report['body']['cross_sections'][name]={'target_cm':t,'actual_cm':float(q),'pass':bool(abs(q-t)<=.5)}
assert m.is_watertight and m.is_winding_consistent and m.euler_number==2 and report['body']['max_locked_vertex_delta_mm']<1e-6
report['body']['degenerate_faces_lt_1e-14_m2']=int(np.sum(m.area_faces<1e-14));report['body']['normal_reversals_vs_v41']=int(np.sum(np.einsum('ij,ij->i',m.face_normals,base.face_normals)<0))
m.export(R/'02_mesh/DMV_Facial_v42_body.obj');scene=trimesh.Scene();rot=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])
for n,o in [('DMV_Body',m)]+es:
    if n!='DMV_Body':o.export(R/'02_mesh'/f'{n}.obj')
    g=o.copy();g.apply_transform(rot);scene.add_geometry(g,node_name=n,geom_name=n)
scene.export(R/'02_mesh/DMV_Facial_v42.glb');rt=trimesh.load(R/'02_mesh/DMV_Facial_v42_body.obj',force='mesh');sc=trimesh.load(R/'02_mesh/DMV_Facial_v42.glb',force='scene');report['roundtrip']={'obj_watertight':bool(rt.is_watertight),'obj_faces':len(rt.faces),'glb_geometry_names':list(sc.geometry.keys())}
for i,l in enumerate(meta):l['baseline_projected_px']=project(a,c0)[i].tolist();l['refined_projected_px']=project(warp(a,k),c)[i].tolist();l['refined_xyz_cm']=warp(a,k)[i].tolist()
(R/'01_source/landmark_fit.json').write_text(json.dumps({'landmarks':meta,'fit':report['fit']},indent=2));(R/'04_qa/validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
im=Image.open(R/'01_source/primary_face.jpg').convert('RGB');d=ImageDraw.Draw(im)
for l in meta:
    u,w=l['pixel_xy'];b=l['baseline_projected_px'];g=l['refined_projected_px'];d.line((u,w,*g),fill='#ffffff',width=1);d.ellipse((b[0]-3,b[1]-3,b[0]+3,b[1]+3),outline='#a0a0a0',width=2);d.ellipse((u-3,w-3,u+3,w+3),outline='#ffcf42',width=2);d.ellipse((g[0]-3,g[1]-3,g[0]+3,g[1]+3),outline='#2af6b4',width=2)
im=im.crop((175,85,470,435)).resize((590,700));out=Image.new('RGB',(590,760),'#172334');out.paste(im,(0,0));d=ImageDraw.Draw(out);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17);d.text((12,708),'Gold: observed   Green: fitted   Gray: v4.1',font=font,fill='white');d.text((12,733),'Manual anchors; not a calibrated 3D scan.',font=font,fill='white');out.save(R/'05_preview/landmark_overlay.png')
