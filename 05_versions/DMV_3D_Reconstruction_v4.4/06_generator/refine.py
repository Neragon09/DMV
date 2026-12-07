"""Refine local triangulated v4.3 head. Not external-template fitting. OBJ coordinates meters, Z up, -Y forward."""
import sys,json,hashlib,shutil
from pathlib import Path
import numpy as np,trimesh
from scipy.sparse import coo_matrix,diags
R=Path(__file__).resolve().parents[1]; P=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'DMV_3D_Reconstruction_v4.3'; src=P/'02_mesh/DMV_Facial_v43_body.obj'
m=trimesh.load(src,force='mesh',process=False); v=m.vertices.copy(); f=m.faces.copy(); rings=json.loads((P/'01_source/patch_rings.json').read_text()); z=v[:,2]; x,y=v[:,0],v[:,1]
# Fixed body and cranium crown. Local Taubin-style smoothing, stronger on seams, aperture pinned.
mask=np.clip((z-1.398)/.018,0,1)*np.clip((1.642-z)/.018,0,1)
local=np.zeros(len(v)); aperture=np.zeros(len(v),bool)
for name,d in rings.items():
 a=v[d['outer']]; c=a.mean(0); sx=.025 if name=='Mouth' else .018; sz=.011 if name=='Mouth' else .013
 w=np.exp(-((x-c[0])/sx)**2-((z-c[2])/sz)**2-((y-c[1])/.025)**2);local=np.maximum(local,w); aperture[d['aperture']]=True
w=mask*(.20+.80*local);w[aperture]=0;w[z<=1.398]=0
edges=m.edges_unique; a=np.r_[edges[:,0],edges[:,1]];b=np.r_[edges[:,1],edges[:,0]];A=coo_matrix((np.ones(len(a)),(a,b)),shape=(len(v),len(v))).tocsr(); A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
out=v.copy()
for i in range(18):
 out+=.45*w[:,None]*(A@out-out);out-=.47*w[:,None]*(A@out-out)
# Clamp motion to 1.2mm, preserving silhouette and mouth/eye margins.
d=out-v; mag=np.linalg.norm(d,axis=1);out=v+d*np.minimum(1,.0012/np.maximum(mag,1e-15))[:,None];out[w==0]=v[w==0]
new=trimesh.Trimesh(vertices=out,faces=f,process=False);new.visual.vertex_colors=[192,200,214,255];new.export(R/'02_mesh/DMV_Refined_v44_body.obj')
# Keep eyeballs; move teeth back 1 mm to reduce exposed proxy teeth. Not collision validated.
objects=[('DMV_Body',new)];rot=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]);scene=trimesh.Scene()
for n in ['Eye_R','Eye_L','Teeth_Upper','Teeth_Lower']:
 q=trimesh.load(P/'02_mesh'/f'{n}.obj',force='mesh',process=False)
 if n.startswith('Teeth'):q.apply_translation([0,.001,0])
 q.export(R/'02_mesh'/f'{n}.obj');objects.append((n,q))
for n,q in objects:
 g=q.copy();g.apply_transform(rot);scene.add_geometry(g,node_name=n,geom_name=n)
scene.export(R/'02_mesh/DMV_Refined_v44.glb')
# Roughness metric on face adjacency adjacent to seam region, measured using identical connectivity.
adj=m.face_adjacency; region=(local[f[adj[:,0]]].mean(1)>.35)&(local[f[adj[:,1]]].mean(1)>.35)
def rough(q):
 ang=np.degrees(q.face_adjacency_angles[region]);return {'adjacent_face_pairs':len(ang),'mean_dihedral_deg':float(ang.mean()),'p95_dihedral_deg':float(np.percentile(ang,95))}
qa={'version':'4.4','status':'template integration kit + local mesh cleanup; external template NOT fitted','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'body':{'vertices':len(v),'triangles':len(f),'watertight':bool(new.is_watertight),'winding_consistent':bool(new.is_winding_consistent),'euler':int(new.euler_number),'height_cm':float(new.extents[2]*100),'locked_vertices_z_le_1_398':int((z<=1.398).sum()),'locked_max_delta_mm':float(np.linalg.norm(out[z<=1.398]-v[z<=1.398],axis=1).max()*1000),'max_head_delta_mm':float(np.linalg.norm(out-v,axis=1).max()*1000),'aperture_vertices_fixed':int(aperture.sum()),'degenerate_faces_lt_1e_14_m2':int((new.area_faces<1e-14).sum()),'cross_sections':{}},'seam_dihedral':{'before':rough(m),'after':rough(new)},'metadata_weight_kg':49,'teeth_shift_back_mm':1,'template_status':'MakeHuman base.obj download failed (DNS and download tool); no external template included','unverified':['facial identity','self intersections and collisions','template fit on real external head','neck seam integration','Blender runtime','rigging','new photo reprojection']}
for name,h,t in [('bust',1.19593,92),('waist',1.04671,58),('hip',.87616,94)]:
 loops=new.section(plane_origin=[0,0,h],plane_normal=[0,0,1]).discrete; q=max(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()*100 for l in loops if l[:,0].min()<0<l[:,0].max());qa['body']['cross_sections'][name]={'target_cm':t,'actual_cm':float(q),'pass':bool(abs(q-t)<=.5)}
rt=trimesh.load(R/'02_mesh/DMV_Refined_v44_body.obj',force='mesh');sc=trimesh.load(R/'02_mesh/DMV_Refined_v44.glb',force='scene');qa['roundtrip']={'obj_watertight':bool(rt.is_watertight),'obj_faces':len(rt.faces),'glb_geometry_names':list(sc.geometry.keys())}
(R/'04_qa/validation.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))
# Export open-neck target for external template fitting, plus landmark targets explicitly inherited from v4.2.
head=new.submesh([np.flatnonzero((new.vertices[:,2]>1.398)[new.faces].all(axis=1))],append=True,repair=False);head.export(R/'02_mesh/DMV_Head_target.obj')
