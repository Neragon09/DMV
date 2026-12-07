"""Constrained symmetric photo-plane sculpt. Requires numpy, scipy, trimesh.
Usage: python sculpt.py BASE_OBJ BASE_QA OUTPUT_DIR
All 3D coordinates are mm internally; source OBJ is metres, Z-up, -Y forward.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
import trimesh

def main(src,report,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);raw=Path(src).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert blob=='472d851ee66a62086a744fbe8c987a6c0e4d87e6'
 lines=raw.decode().splitlines(); V=np.array([list(map(float,l.split()[1:4])) for l in lines if l.startswith('v ')])*1000;F=np.array([[int(x.split('/')[0])-1 for x in l.split()[1:]] for l in lines if l.startswith('f ')]); assert V.shape==(4264,3) and F.shape==(4238,4)
 q=json.loads(Path(report).read_text()); yaw,pitch,roll,s,tx,ty=q['camera']['parameters']; cy,sy,cp,sp,cr,sr=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch),np.cos(roll),np.sin(roll)
 rx=np.array([cy,-sy,0]);rz=np.array([sp*sy,sp*cy,cp]);M=s*np.array([cr*rx+sr*rz,sr*rx-cr*rz]);C=np.array([0,-85,1480]);T=np.array([tx,ty]);project=lambda v:(v-C)@M.T+T
 edges=np.sort(np.concatenate([F[:,[i,(i+1)%4]] for i in range(4)]),axis=1);edges,counts=np.unique(edges,axis=0,return_counts=True);boundary=np.unique(edges[counts==1]);tri=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]);assert len(boundary)==50
 old=[dict(name=a['name'],id=a['vertex_id_zero_based'],px=a['target_px'],weight=a['weight'],kind='inherited',sigma=10) for a in q['landmarks']]
 # Additional photo observations: visually estimated, not exact 3D; eyelid and lip rim mapping is approximate.
 new=[dict(name='upper_eyelid_peak',id=2188,px=[382,222],weight=.85,kind='new_feature',sigma=8),dict(name='lower_eyelid_peak',id=2231,px=[379,246],weight=.75,kind='new_feature',sigma=8),dict(name='upper_lip_mid',id=466,px=[300,309],weight=.65,kind='new_feature',sigma=9),dict(name='lower_lip_mid',id=492,px=[300,354],weight=.65,kind='new_feature',sigma=10),dict(name='far_cheek_outline',id=1628,px=[219,336],weight=.22,kind='approx_silhouette',sigma=21),dict(name='far_lower_cheek_outline',id=737,px=[225,347],weight=.20,kind='approx_silhouette',sigma=18),dict(name='far_jaw_outline',id=743,px=[253,382],weight=.18,kind='approx_silhouette',sigma=16)]
 A=old+new; ids=np.array([a['id'] for a in A]);targets=np.array([a['px'] for a in A]); weights=np.array([a['weight'] for a in A]);
 # Mirror tied smooth RBF fields. No depth deformation. Boundary and lower neck fixed.
 cols=[]; names=[];fade=np.clip((V[:,2]-1417)/15,0,1);fade=fade*fade*(3-2*fade);fade[boundary]=0
 for a in A:
  c=V[a['id']].copy();c[0]=abs(c[0]);m=c.copy();m[0]*=-1;d=np.exp(-np.sum((V-c)**2,axis=1)/(2*a['sigma']**2));e=np.exp(-np.sum((V-m)**2,axis=1)/(2*a['sigma']**2));
  if c[0]>2:
   field=np.zeros_like(V);field[:,0]=(d-e)*fade;cols.append(field);names.append(a['name']+':x')
  field=np.zeros_like(V);field[:,2]=(d+e if c[0]>2 else d)*fade;cols.append(field);names.append(a['name']+':z')
 B=np.stack(cols,axis=2);D=np.einsum('ab,ibk->iak',M,B[ids]).reshape(len(A)*2,-1);W=np.repeat(np.sqrt(weights),2);rhs=(targets-project(V[ids])).ravel();reg=.45
 c=lsq_linear(np.vstack([W[:,None]*D,reg*np.eye(len(cols))]),np.r_[W*rhs,np.zeros(len(cols))],bounds=(-5.,5.),lsmr_tol='auto').x
 disp=np.einsum('ijk,k->ij',B,c);maxd=np.linalg.norm(disp,axis=1).max();disp*=min(1,6/max(maxd,1e-9));
 def geom(P):
  lens=lambda p:np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1); r=lens(P)/lens(V);normal=lambda p:np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]);n=normal(P);n0=normal(V)
  return dict(edge_ratio_min=float(r.min()),edge_ratio_max=float(r.max()),degenerate_triangles=int(np.sum(np.linalg.norm(n,axis=1)<1e-8)),normal_flips=int(np.sum(np.sum(n*n0,axis=1)<=0)),max_displacement_mm=float(np.linalg.norm(P-V,axis=1).max()),max_boundary_displacement_mm=float(np.linalg.norm((P-V)[boundary],axis=1).max()),max_depth_displacement_mm=float(np.max(abs(P[:,1]-V[:,1]))))
 def errors(P):return np.linalg.norm(project(P[ids])-targets,axis=1)
 def rmse(e,ix):return float(np.sqrt(np.average(e[ix]**2,weights=weights[ix])))
 before=errors(V); ix=np.arange(len(A)); orig=np.arange(len(old)); extra=np.arange(len(old),len(A)); features=np.arange(len(old),len(old)+4)
 for alpha in [1,.75,.5,.375,.25,.125,.0625]:
  P=V+alpha*disp;g=geom(P);after=errors(P)
  if g['edge_ratio_min']>=.55 and g['edge_ratio_max']<=1.8 and not g['degenerate_triangles'] and not g['normal_flips'] and rmse(after,ix)<rmse(before,ix) and rmse(after,orig)<=rmse(before,orig)+.75:break
 else:raise RuntimeError('no candidate passes')
 obj='# DMV v4.7.1 photo-constrained sculpt candidate; metres Z up -Y forward; open neck\n'+'\n'.join('v '+' '.join(f'{x/1000:.9f}' for x in p) for p in P)+'\n'+'\n'.join('f '+' '.join(str(i+1) for i in f) for f in F)+'\n';(out/'DMV_Head_candidate.obj').write_text(obj)
 result=dict(status='SCULPT_CANDIDATE_NOT_VISUALLY_APPROVED',source_blob=blob,photo_sha256=q['source_photo_sha256'],vertices=len(V),quads=len(F),boundary_edges=len(boundary),nonmanifold_edges=int(sum(counts>2)),fixed_camera=q['camera'],body_modified=False,shape_scale=alpha,**g,rmse_px={k:{'before':rmse(before,i),'after':rmse(after,i)} for k,i in [('all',ix),('original',orig),('new',extra),('new_features_only',features)]},landmarks=[dict(**a,before_px=project(V[a['id']]).tolist(),after_px=project(P[a['id']]).tolist(),before_error_px=float(before[i]),after_error_px=float(after[i])) for i,a in enumerate(A)],limitations=['Manual approximate semantic and silhouette correspondences; silhouette is pose-dependent and low-weight','In-sample RMSE, not facial identity score','Single photo; depth and hidden regions not reconstructed','No eyeballs, teeth, skin, hair or expression solving','No self-intersection, collision, neck weld or Blender test'])
 (out/'fit_report.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['landmarks','fixed_camera']},indent=2))
if __name__=='__main__': main(*sys.argv[1:])
