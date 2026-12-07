"""Fit a separately supplied head OBJ using named landmark vertices. Does not weld to DMV.
Requires numpy, scipy, trimesh. Source OBJ must contain ONLY head/neck, no hair/eyes/teeth.
Example: python fit_template.py head.obj landmarks.json --out fitted_head.obj
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.interpolate import RBFInterpolator
import trimesh
R=Path(__file__).resolve().parents[1]
def align(p,q,w):
 w=np.array(w,float);w/=w.sum();a=(w[:,None]*p).sum(0);b=(w[:,None]*q).sum(0);x=p-a;y=q-b
 U,s,Vt=np.linalg.svd((x*w[:,None]).T@y);fix=np.eye(3);fix[-1,-1]=np.sign(np.linalg.det(U@Vt));rot=U@fix@Vt;scale=(s*np.diag(fix)).sum()/(w*np.sum(x*x,axis=1)).sum()
 if scale<=0:raise ValueError('Nonpositive scale')
 return scale,rot,b-scale*a@rot

def deform(v,ids,q,w,anchors):
 p=v[ids];s,rot,t=align(p,q,w);a=s*v@rot+t;err=q-a[ids]; ctrl=np.vstack([a[ids],a[anchors]]);disp=np.vstack([err,np.zeros((len(anchors),3))]); sm=np.r_[.0005/np.maximum(w,.1),np.full(len(anchors),.0002)]
 # Normalize in units of 10cm so the smoothing value is dimensionless.
 origin=a[ids].mean(0);rbf=RBFInterpolator((ctrl-origin)/.1,disp,smoothing=sm,kernel='thin_plate_spline',degree=1)
 delta=rbf((a-origin)/.1);mag=np.linalg.norm(delta,axis=1);delta*=np.minimum(1,.025/np.maximum(mag,1e-15))[:,None]
 # Keep template neck base stable in aligned coordinates; blend over 2cm.
 z=a[:,2]; fade=np.clip((z-z.min())/.02,0,1);delta*=fade[:,None];out=a+delta
 return a,out,{'scale_to_meters':float(s),'rigid_rotation':rot.tolist(),'translation_m':t.tolist(),'max_nonrigid_delta_mm':float(np.linalg.norm(delta,axis=1).max()*1000),'rmse_before_mm':float(np.sqrt(np.mean(np.sum((a[ids]-q)**2,axis=1)))*1000),'rmse_after_mm':float(np.sqrt(np.mean(np.sum((out[ids]-q)**2,axis=1)))*1000)}

def selftest():
 rng=np.random.default_rng(12);v=rng.uniform(-.1,.1,(80,3));ids=np.arange(8); anchors=np.arange(8,24);theta=.25;rot=np.array([[np.cos(theta),-np.sin(theta),0],[np.sin(theta),np.cos(theta),0],[0,0,1]]);q=1.2*v[ids]@rot+[.03,-.04,1.5];q[0,1]+=.003
 a,b,r=deform(v,ids,q,np.ones(len(ids)),anchors);assert r['rmse_after_mm']<=r['rmse_before_mm'];assert np.isfinite(b).all();return r

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('mesh',nargs='?');ap.add_argument('mapping',nargs='?');ap.add_argument('--out',default='fitted_head.obj');ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
 if args.self_test: print(json.dumps({'synthetic_test':selftest()},indent=2));return
 if not args.mesh or not args.mapping:ap.error('mesh and mapping required')
 m=trimesh.load(args.mesh,force='mesh',process=False);mapping=json.loads(Path(args.mapping).read_text());targets=json.loads((R/'07_template/target_landmarks.json').read_text())['landmarks']; names=[n for n,i in mapping['landmark_vertices'].items() if i is not None];ids=np.array([mapping['landmark_vertices'][n] for n in names],int);anchors=np.array(mapping['anchor_vertices'],int)
 if len(names)<7 or len(anchors)<4:raise ValueError('Provide >=7 facial landmarks and >=4 back/crown/neck anchors')
 if len(np.unique(np.r_[ids,anchors]))!=len(ids)+len(anchors) or np.min(np.r_[ids,anchors])<0 or np.max(np.r_[ids,anchors])>=len(m.vertices):raise ValueError('Indices invalid or duplicated')
 q=np.array([targets[n]['xyz_m'] for n in names]);w=np.array([targets[n]['weight'] for n in names]);a,v,qa=deform(m.vertices,ids,q,w,anchors)
 if not np.isfinite(v).all():raise ValueError('Nonfinite output')
 # Preserve original triangle/vertex indexing; no topology claim beyond face connectivity.
 new=trimesh.Trimesh(v,m.faces.copy(),process=False);new.export(args.out);qa.update({'status':'candidate only; no neck weld or new image camera fitting','template_vertices':len(v),'triangles':len(m.faces),'watertight':bool(new.is_watertight),'winding_consistent':bool(new.is_winding_consistent),'landmarks':names,'unverified':['collision','silhouette','identity','neck seam','Blender runtime']});Path(args.out).with_suffix('.qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
