import numpy as np, json, hashlib, sys, zipfile, io, os
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.optimize import lsq_linear
import trimesh
ROOT=Path(os.environ.get('DMV_INPUT_DIR','/mnt/data')); OUT=Path(__file__).parent
base=ROOT/'DMV_v4.7.1/DMV_Head_candidate.obj'; qa=json.loads((base.parent/'fit_report.json').read_text())
assert hashlib.sha1(b'blob '+str(base.stat().st_size).encode()+b'\0'+base.read_bytes()).hexdigest()=='24aae57ecc381896ce8aa176020d61de12ce97c9'
assert hashlib.sha256((ROOT/'DMV_orgin_face_model (1).jpg').read_bytes()).hexdigest()==qa['photo_sha256']
V=np.array([list(map(float,l.split()[1:4])) for l in base.read_text().splitlines() if l.startswith('v ')])*1000
F=np.array([[int(x)-1 for x in l.split()[1:]] for l in base.read_text().splitlines() if l.startswith('f ')])
E,cnt=np.unique(np.sort(np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]),axis=1),axis=0,return_counts=True); bd=np.unique(E[cnt==1]); T=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]);
yaw,pitch,roll,s,tx,ty=qa['fixed_camera']['parameters'];cy,sy,cp,sp,cr,sr=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch),np.cos(roll),np.sin(roll);rx=np.array([cy,-sy,0]);rz=np.array([sp*sy,sp*cy,cp]);M=s*np.array([cr*rx+sr*rz,sr*rx-cr*rz]);C=np.array([0,-85,1480]);O=np.array([tx,ty]);proj=lambda p:(p-C)@M.T+O
P2=proj(V)
# Curves are manually traced from original photo, not independent detections. Each half uses an existing semantic landmark as endpoint.
curves=[('upper_eye_medial',3528,2188,[[351,235],[360,228],[370,224],[382,222]]),('upper_eye_lateral',2188,2211,[[382,222],[393,225],[401,232],[407,241]]),('lower_eye_medial',3528,2231,[[351,235],[360,240],[369,244],[379,246]]),('lower_eye_lateral',2231,2211,[[379,246],[390,246],[400,244],[407,241]]),('upper_lip_far',427,466,[[264,325],[278,319],[290,311],[300,309]]),('upper_lip_near',466,2590,[[300,309],[310,313],[325,324],[343,337]]),('lower_lip_far',427,492,[[264,325],[275,342],[288,351],[300,354]]),('lower_lip_near',492,2590,[[300,354],[315,354],[331,347],[343,337]])]
def along(poly,t):
 p=np.asarray(poly); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];return np.array([np.interp(t*d[-1],d,p[:,j]) for j in range(2)])
A=[dict(name=a['name'],id=a['id'],px=a['px'],weight=a['weight'],sigma=a['sigma'],type='inherited') for a in qa['landmarks']]; paths={}; used=set(a['id'] for a in A)
for name,start,end,curve in curves:
 # Geodesic restricted near projected curve, front facial region. Penalize distance to curve and depth deviation from endpoint depths.
 samples=np.array([along(curve,t) for t in np.linspace(0,1,40)]);dist=np.linalg.norm(P2[:,None]-samples[None],axis=2).min(1); near=np.maximum(0,dist-3); dep=np.maximum(0,V[:,1]-max(V[start,1],V[end,1])-6); w=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1)*(1+.06*(near[E].mean(1)**2)+.12*(dep[E].mean(1)**2));graph=coo_matrix((np.r_[w,w],(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(V),len(V))).tocsr();_,prev=dijkstra(graph,indices=start,return_predecessors=True);path=[end]
 while path[-1]!=start and prev[path[-1]]>=0:path.append(int(prev[path[-1]]))
 assert path[-1]==start;path=path[::-1]; paths[name]={'vertices':path,'photo_polyline':curve}; p=P2[path];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 for k,t in enumerate(d/d[-1]):
  i=path[k]
  if k==0 or k==len(path)-1 or i in used:continue
  used.add(i);A.append(dict(name=name+'_'+str(k),id=i,px=along(curve,t).tolist(),weight=.12,sigma=7,type='curve_sample'))
ids=np.array([a['id'] for a in A]); targets=np.array([a['px'] for a in A]); weights=np.array([a['weight'] for a in A]); old=np.arange(15); extra=np.arange(15,len(A));
# Regularized, mirrored radial basis deformation in X/Z only. Keep entire lower collar fixed.
fade=np.clip((V[:,2]-1420)/18,0,1);fade=fade*fade*(3-2*fade);fade[bd]=0;cols=[]
for a in A:
 c=V[a['id']].copy();c[0]=abs(c[0]);m=c.copy();m[0]*=-1;d=np.exp(-np.sum((V-c)**2,axis=1)/(2*a['sigma']**2));e=np.exp(-np.sum((V-m)**2,axis=1)/(2*a['sigma']**2));
 if c[0]>2:
  field=np.zeros_like(V);field[:,0]=(d-e)*fade;cols.append(field)
 field=np.zeros_like(V);field[:,2]=(d+e if c[0]>2 else d)*fade;cols.append(field)
B=np.stack(cols,axis=2);D=np.einsum('ab,ibk->iak',M,B[ids]).reshape(len(A)*2,-1);W=np.repeat(np.sqrt(weights),2);rhs=(targets-proj(V[ids])).ravel();reg=.7;co=lsq_linear(np.vstack([W[:,None]*D,reg*np.eye(len(cols))]),np.r_[W*rhs,np.zeros(len(cols))],bounds=(-3.,3.)).x;disp=np.einsum('ijk,k->ij',B,co);disp*=min(1,3/max(np.linalg.norm(disp,axis=1).max(),1e-9))
def geom(p):
 ratio=np.linalg.norm(p[E[:,0]]-p[E[:,1]],axis=1)/np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1);n=lambda x:np.cross(x[T[:,1]]-x[T[:,0]],x[T[:,2]]-x[T[:,0]]);nn=n(p);return dict(edge_ratio_min=float(ratio.min()),edge_ratio_max=float(ratio.max()),degenerate_triangles=int(np.sum(np.linalg.norm(nn,axis=1)<1e-8)),normal_flips=int(np.sum(np.sum(nn*n(V),axis=1)<=0)),max_displacement_mm=float(np.linalg.norm(p-V,axis=1).max()),boundary_max_mm=float(np.linalg.norm((p-V)[bd],axis=1).max()))
def error(p,ix):return float(np.sqrt(np.average(np.sum((proj(p[ids[ix]])-targets[ix])**2,axis=1),weights=weights[ix])))
ix=np.arange(len(A));P=V.copy();alpha=0
for fac in [1,.75,.5,.25,.125]:
 q=V+fac*disp;g=geom(q)
 if g['edge_ratio_min']>=.55 and g['edge_ratio_max']<=1.8 and not g['degenerate_triangles'] and not g['normal_flips'] and error(q,ix)<error(V,ix) and error(q,old)<=error(V,old)+.4:P=q;alpha=fac;break
for v in ['v4.7.2','v4.7.3','v4.7.4','v4.8']:(OUT/v).mkdir(exist_ok=True)
def dump(path,data):path.write_text(json.dumps(data,indent=2))
def obj(path,p,faces):path.write_text('# DMV experimental geometry; metres Z-up -Y forward\n'+'\n'.join('v '+' '.join(f'{x/1000:.9f}' for x in v) for v in p)+'\n'+'\n'.join('f '+' '.join(str(i+1) for i in f) for f in faces)+'\n')
obj(OUT/'v4.7.2/head.obj',P,F);dump(OUT/'v4.7.2/curve_constraints.json',dict(paths=paths,anchors=A,source_photo_sha256=qa['photo_sha256'],camera=qa['fixed_camera']));report=dict(status='CURVE_FIT_CANDIDATE' if alpha else 'NO_ACCEPTED_DEFORMATION',anchor_count=len(A),inherited_count=15,curve_samples=len(extra),alpha=alpha,rmse_all_before=error(V,ix),rmse_all_after=error(P,ix),rmse_original_before=error(V,old),rmse_original_after=error(P,old),rmse_curve_before=error(V,extra),rmse_curve_after=error(P,extra),**geom(P),limitations=['Heuristic geodesic correspondence and manually traced curves, not detector-derived dense landmarks','In-sample only; no new depth or identity validation']);dump(OUT/'v4.7.2/qa.json',report);print('472',report,flush=True)
# Eyes: use official hm08 joint centers mapped with v4.6 similarity transform. Check candidate spheres against rim samples, do not place if unsuitable.
scale=98.64257659073051; centers=np.array([[.30775,7.28415,1.24535],[-.30775,7.28415,1.24535]]); rawcenter=np.array([0,-(.3916*-1+1.6807)/2, (5.9453+8.4913)/2]) # replaced below with actual transformed bbox midpoint
rawcenter=np.array([0,-(-.3916+1.6807)/2,(5.9453+8.4913)/2]); eye=np.c_[centers[:,0],-centers[:,2],centers[:,1]];eye=(eye-rawcenter)*scale+np.array([-.011,-4.489,1524.415]);rim=np.unique(sum([paths[k]['vertices'] for k in paths if 'eye' in k],[]));dist=np.linalg.norm(P[rim]-eye[0],axis=1); radius=12.;eyeqa=dict(status='EYE_PLACEMENT_PREFLIGHT_ONLY',source='MakeHuman hm08 joint-l-eye / joint-r-eye helper group centroids; upstream a8bc2d54ff0ac92e78ff71431b1023eda42bf482',centers_mm=eye.tolist(),assumed_radius_mm=radius,visible_rim_sample_count=len(rim),rim_distance_mm_min=float(dist.min()),rim_distance_mm_max=float(dist.max()),rim_distance_mm_median=float(np.median(dist)),sphere_inserted=False,reason='Joint pivot is not validated eyeball geometry; rim mapping and clearance need collision analysis. No eyeball inserted.');dump(OUT/'v4.7.3/qa.json',eyeqa);print('473',eyeqa,flush=True)
dump(OUT/'v4.7.4/qa.json',dict(status='IDENTITY_NOT_ACCEPTED',reason='Only single oblique photo, manual/heuristic correspondences; no independent 3D reference or confirmed likeness. Numerical fit cannot establish identity.',independent_validation=False,head_candidate='v4.7.2/head.obj',promotion_allowed=False))
# Experimental integration. Clip both triangles with shared edge intersections; retain original indices until compacting. Never modify source files.
def clip(v,f,z,below):
 keep=(v[:,2]<=z) if below else (v[:,2]>=z); c=keep[f];ff=f[c.all(1)].tolist(); mix=f[c.any(1)&~c.all(1)];newv=v.tolist(); cache={}
 def inter(i,j):
  if v[i,2]==z:return int(i)
  if v[j,2]==z:return int(j)
  k=tuple(sorted((int(i),int(j))))
  if k not in cache:
   p=v[i]+(v[j]-v[i])*((z-v[i,2])/(v[j,2]-v[i,2]));p[2]=z;cache[k]=len(newv);newv.append(p.tolist())
  return cache[k]
 for t in mix:
  poly=[]
  for i,j in zip(t,np.roll(t,-1)):
   if keep[i]:poly.append(int(i))
   if keep[i]!=keep[j]:poly.append(inter(i,j))
  poly=list(dict.fromkeys(poly))
  for k in range(1,len(poly)-1):ff.append([poly[0],poly[k],poly[k+1]])
 ff=np.asarray(ff);used=np.unique(ff);mapping=np.full(len(newv),-1,dtype=int);mapping[used]=np.arange(len(used));return np.asarray(newv)[used],mapping[ff],used

def boundary(v,f):
 directed=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); _,idx,counts=np.unique(np.sort(directed,axis=1),axis=0,return_index=True,return_counts=True);e=directed[idx[counts==1]];nxt=dict(e.tolist());assert len(nxt)==len(e) and len(set(nxt.values()))==len(e);a=[int(e[0,0])]
 while nxt[a[-1]]!=a[0]:a.append(nxt[a[-1]]);assert len(a)<=len(e)
 assert len(a)==len(e);return np.array(a)
with zipfile.ZipFile(ROOT/'DMV_MASTER_v4.4.zip') as z:
 raw=z.read(next(n for n in z.namelist() if n.endswith('DMV_Refined_v44_body.obj')))
assert hashlib.sha256(raw).hexdigest()=='0f137d4ace065a60f77db740be96104aec75e27219805dee88d794a6529bc2e8'
b=trimesh.load(io.BytesIO(raw),file_type='obj',process=False);bv,bf,bids=clip(b.vertices,b.faces,1.398,True);hv,hf,hids=clip(P/1000,T,1.417,False);bl=boundary(bv,bf);hl=boundary(hv,hf)[::-1];
# Start loops at matched angular directions (not nearest absolute point, which is biased by offset). Reverse lower-directed edges when building strip.
def rotate_start(v,l):
 xy=v[l,:2];xy=xy-xy.mean(0);return np.roll(l,-np.argmax(xy[:,0]/np.maximum(np.linalg.norm(xy,axis=1),1e-12)))
bl=rotate_start(bv,bl);hl=rotate_start(hv,hl);nv=np.r_[bv,hv];hf+=len(bv);hl+=len(bv)
def arclen(l):
 p=nv[l];d=np.r_[0,np.cumsum(np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1))];return d/d[-1]
ba,ha=arclen(bl),arclen(hl);i=j=0;seam=[];n,m=len(bl),len(hl)
while i<n or j<m:
 a=bl[i%n];c=hl[j%m]
 if j==m or (i<n and ba[i+1]<=ha[j+1]):seam.append([bl[(i+1)%n],a,c]);i+=1
 else:seam.append([a,c,hl[(j+1)%m]]);j+=1
seam=np.array(seam); faces=np.r_[bf,hf,seam];merged=trimesh.Trimesh(vertices=nv,faces=faces,process=False);locked=np.where(b.vertices[:,2]<=1.398)[0];preserved=np.intersect1d(locked,bids);assert len(preserved)==len(locked);idx=np.searchsorted(bids,locked);maxdelta=float(np.max(np.abs(bv[idx]-b.vertices[locked])));section={}
for name,z in [('bust',1.19593),('waist',1.04671),('hip',.87616)]:
 p=merged.section([0,0,1],[0,0,z]);section[name]=float(max(np.linalg.norm(np.diff(x,axis=0),axis=1).sum() for x in p.discrete if x[:,0].min()<0<x[:,0].max())*100)
rep=dict(status='EXPERIMENTAL_NECK_WELD_NOT_RELEASED',body_source_sha256=hashlib.sha256(raw).hexdigest(),head_source_sha256=hashlib.sha256((OUT/'v4.7.2/head.obj').read_bytes()).hexdigest(),body_locked_vertices=len(locked),body_locked_max_coordinate_delta_m=maxdelta,body_cut_z_m=1.398,head_cut_z_m=1.417,body_loop_vertices=n,head_loop_vertices=m,seam_triangles=len(seam),vertices=len(nv),triangles=len(faces),watertight=bool(merged.is_watertight),winding_consistent=bool(merged.is_winding_consistent),components=int(len(merged.split(only_watertight=False))),degenerate_triangles=int(np.sum(merged.area_faces<1e-14)),height_cm=float(merged.extents[2]*100),cross_sections_cm=section,limitations=['Direct arclength zipper across 19 mm collar, unapproved head and visually unapproved seam','No global self-intersection or collision check, Blender runtime, eyes/teeth/hair/texture','Triangles in full-body export; not production topology']);print('48',rep,flush=True);dump(OUT/'v4.8/qa.json',rep)
if rep['watertight'] and rep['winding_consistent'] and rep['components']==1 and not rep['degenerate_triangles'] and maxdelta==0:
 merged.export(OUT/'v4.8/DMV_fullbody_experimental.obj');g=merged.copy();g.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]));g.export(OUT/'v4.8/DMV_fullbody_experimental.glb')
 # crop for preview only, keep actual shoulders/neck from welded geometry
 mask=nv[:,2]>=1.25; fs=faces[mask[faces].all(1)];u=np.unique(fs);mapping=np.full(len(nv),-1);mapping[u]=np.arange(len(u));trimesh.Trimesh(vertices=nv[u],faces=mapping[fs],process=False).export(OUT/'v4.8/preview_upper.obj')
