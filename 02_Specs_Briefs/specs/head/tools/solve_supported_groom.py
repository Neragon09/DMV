"""Offline native groom support and conservative whole-polyline clearance; no image generation."""
from pathlib import Path
import os,sys,json,time,hashlib
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='4'
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file() and (p/'P1_DMV_Model').is_dir());sys.path.insert(0,str(ROOT/'.runtime/geometry_qa_libs'))
import numpy as np,point_cloud_utils as pcu
folder=Path(sys.argv[1]);params=json.loads((folder/'parameters.json').read_text());started=time.time();targets=np.load(folder/'targets.npz');V=np.ascontiguousarray(targets['vertices'],np.float32);F=np.ascontiguousarray(targets['triangles'],np.int32);intersector=pcu.RayMeshIntersector(V,F);rows=[]
def smooth(x):
 x=np.clip(x,0,1);return x*x*x*(10-15*x+6*x*x)
def catmull(v,lengths,N):
 out=np.empty((len(lengths),N,3),np.float32);offsets=np.r_[0,np.cumsum(lengths[:-1])]
 for length in np.unique(lengths):
  ids=np.flatnonzero(lengths==length);old=v[offsets[ids,None]+np.arange(length)[None,:]];q=np.linspace(0,length-1,N);i=np.minimum(q.astype(int),length-2);u=(q-i)[None,:,None].astype(np.float32);p0=old[:,np.maximum(i-1,0)];p1=old[:,i];p2=old[:,i+1];p3=old[:,np.minimum(i+2,length-1)];out[ids]=.5*(2*p1+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u*u*u)
 return out
for domain in json.loads((folder/'domains.json').read_text()):
 data=np.load(folder/domain['file']);N=params['points_per_curve'];curve=catmull(data['world'],data['lengths'],N);base=curve.copy();roots=curve[:,0].copy();C=len(curve);arc=np.c_[np.zeros(C),np.cumsum(np.linalg.norm(np.diff(curve,axis=1),axis=2),axis=1)];front=(roots[:,0]<-.012)&(roots[:,1]<params['front_root_y_max_m'])&(curve[:,-1,0]<-.045)&(curve[:,-1,2]<1.48);rng=np.random.default_rng(1234);phase=roots[:,0]*45+roots[:,1]*37+rng.uniform(-.18,.18,C);amplitude=params['wave_m']*rng.uniform(.8,1.2,(C,1));fade=smooth((arc-.05)/.15)*smooth((1.49-curve[:,:,2])/.10);curve[:,:,0]+=amplitude*np.sin(arc*2*np.pi/.17+phase[:,None])*fade
 # Front and rear envelopes are queried on actual closed body, cloth, eye and lash triangles.
 point=curve.reshape(-1,3);front_point=np.repeat(front,N);low=np.flatnonzero(point[:,2]<1.46);envelope_queries=0
 for start in range(0,len(low),200000):
  ids=low[start:start+200000];isfront=front_point[ids];origins=point[ids].copy();origins[:,1]=np.where(isfront,-.8,.8);directions=np.zeros_like(origins);directions[:,1]=np.where(isfront,1.,-1.);face,_,distance=intersector.intersect_rays(np.ascontiguousarray(origins),np.ascontiguousarray(directions));face=np.atleast_1d(face);distance=np.atleast_1d(distance);hit=face>=0;good=ids[hit];surface_y=origins[hit,1]+directions[hit,1]*distance[hit];gap=params['body_gap_m'];target=np.where(isfront[hit],np.minimum(point[good,1],surface_y-gap),np.maximum(point[good,1],surface_y+gap));weight=smooth((1.46-point[good,2])/.045);point[good,1]+=(target-point[good,1])*weight;envelope_queries+=len(ids)
 curve=point.reshape(C,N,3);margin=.00030+.0010*smooth(arc/.10);moved_counts=[]
 for iteration in range(params['projection_passes']):
  point=curve.reshape(-1,3);required=margin.ravel();moved=0
  for start in range(0,len(point),150000):
   end=min(start+150000,len(point));q=np.ascontiguousarray(point[start:end]);sdf,face,bc=pcu.signed_distance_to_mesh(q,V,F);ids=np.flatnonzero(sdf<required[start:end]);ids=ids[(ids+start)%N!=0]
   if len(ids):
    closest=(V[F[face[ids]]]*bc[ids,:,None]).sum(1);vector=q[ids]-closest;norm=np.linalg.norm(vector,axis=1);direction=vector/np.maximum(norm[:,None],1e-10);direction*=np.where(sdf[ids]<0,-1,1)[:,None];point[start+ids]=closest+direction*(required[start+ids,None]+.0002);moved+=len(ids)
  curve=point.reshape(C,N,3);curve[:,0]=roots;moved_counts.append(moved)
  print('GROOM_SUPPORT_PASS',domain['name'],iteration,moved,flush=True)
  if not moved:break
 # Linear native curves avoid unverified cubic overshoot. Prove separation of every swept segment.
 taper=(.015+.985*(1-np.linspace(0,1,N))**.55);radii=(rng.uniform(.000030,.000045,(C,1))*taper[None,:]).astype(np.float32);all_a=curve[:,:-1].reshape(-1,3);all_b=curve[:,1:].reshape(-1,3);all_r=np.maximum(radii[:,:-1],radii[:,1:]).ravel();unresolved=0;certified=0;queries=0;examples=[]
 for start in range(0,len(all_a),100000):
  aa=all_a[start:start+100000].copy();bb=all_b[start:start+100000].copy();rr=all_r[start:start+100000].copy()
  for depth in range(12):
   mid=(aa+bb)*.5;bound=np.linalg.norm(aa-bb,axis=1)*.5+rr+.000010;distance,_,_=pcu.closest_points_on_mesh(np.ascontiguousarray(mid),V,F);queries+=len(mid);clear=distance>bound;certified+=int(clear.sum());aa,bb,rr=aa[~clear],bb[~clear],rr[~clear]
   if not len(aa):break
   if depth==11:
    unresolved+=len(aa);examples.extend(((aa+bb)*.5)[:3].tolist());break
   mid=(aa+bb)*.5;aa,bb=np.concatenate([aa,mid]),np.concatenate([mid,bb]);rr=np.r_[rr,rr]
  if unresolved:break
 # Root containment checked against full actual target mesh; ambiguous negative FWN is CXM, not a fake PASS.
 root_sdf,_,_=pcu.signed_distance_to_mesh(np.ascontiguousarray(roots),V,F);negative_roots=int((root_sdf<=0).sum());np.savez(folder/(domain['name']+'_supported.npz'),world=curve,radii=radii);rows.append(dict(name=domain['name'],curves=C,points=C*N,poly_segments=C*(N-1),front_curves=int(front.sum()),support_envelope_queries=envelope_queries,projection_moved_counts=moved_counts,conservatively_separated_leaf_intervals=certified,distance_queries=queries,unresolved_intervals=unresolved,unresolved_examples=examples[:5],negative_or_ambiguous_root_sdf_count=negative_roots,minimum_root_sdf_mm=float(root_sdf.min()*1000),root_max_delta_mm=float(np.linalg.norm(curve[:,0]-roots,axis=1).max()*1000),status='PASS' if unresolved==0 and negative_roots==0 else 'CXM',maximum_displacement_mm=float(np.linalg.norm(curve-base,axis=2).max()*1000)))
 print('GROOM_DOMAIN_FINISHED',json.dumps(rows[-1]),flush=True)
report=dict(status='PASS' if all(q['status']=='PASS' for q in rows) else 'CXM',method='Every native POLY segment is enclosed by a midpoint sphere plus physical maximum endpoint radius plus 10um. Exact point-triangle distance greater than enclosure proves separation; otherwise bisect up to 12 levels. Roots FWN must be outside; final independent parity/containment remains required.',domains=rows,seconds=time.time()-started,targets_file_sha256=hashlib.sha256((folder/'targets.npz').read_bytes()).hexdigest().upper(),scope='Static groom vs exported actual actor; not final likeness/material or render-depsgraph QA',goal_achieved=False);(folder/'support_report.json').write_text(json.dumps(report,indent=2));print('GROOM_SUPPORT_RESULT',report['status'],flush=True)
