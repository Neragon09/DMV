"""DMV v4.5 automatic head candidate; never overwrites or welds body. Python 3.10+.
Run --self-test to validate the pipeline without network. Actual hm08 requires Internet.
"""
import argparse, hashlib, json, urllib.request, tempfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh
R=Path(__file__).resolve().parents[1]
URL='https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj'

def read_skin(p, strict=True):
    verts=[]; faces=[]; group=[]; helpers=0
    with open(p,encoding='utf-8') as f:
        for line in f:
            a=line.split()
            if not a: continue
            if a[0]=='v': verts.append([float(x) for x in a[1:4]])
            elif a[0]=='g': group=a[1:]
            elif a[0]=='f':
                if 'body' not in group: helpers+=1; continue
                q=[int(x.split('/')[0]) for x in a[1:]]
                faces.append([x-1 if x>0 else len(verts)+x for x in q])
    v=np.asarray(verts,float)
    if not faces or not np.isfinite(v).all(): raise ValueError('No valid body group')
    if strict and (len(v)<10000 or len(faces)<5000): raise ValueError('Unexpected hm08 file; abort')
    used=np.unique(np.concatenate(faces)); b=v[used]; low,high=b[:,1].min(),b[:,1].max(); cut=high-(high-low)*.153
    f=[q for q in faces if np.all(v[q,1]>=cut)]
    if not f: raise ValueError('Empty head crop')
    used=np.unique(np.concatenate(f)); remap={int(j):i for i,j in enumerate(used)}; f=[np.array([remap[j] for j in q]) for q in f]; v=v[used]
    # hm08 Y-up, +Z front -> DMV Z-up, -Y front; proper rotation
    v=v[:,[0,2,1]]; v[:,1]*=-1
    return v,f,{'source_body_faces':len(faces),'excluded_nonbody_faces':helpers,'crop_y_source':float(cut),'source_vertex_ids':used.tolist()}

def graph(f,n):
    e=np.concatenate([np.column_stack([q,np.roll(q,-1)]) for q in f]); e=np.unique(np.sort(e,axis=1),axis=0)
    a=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr()
    return a,e

def fit(v,f,target):
    lo,hi=v.min(0),v.max(0); tl,th=target.min(0),target.max(0)
    scale=(th[2]-tl[2])/(hi[2]-lo[2]); a=(v-(lo+hi)/2)*scale+(tl+th)/2
    adj,e=graph(f,len(a)); comps,labels=connected_components(adj); degree=np.maximum(np.asarray(adj.sum(1)).ravel(),1)
    # Preserve the cut neck and limit surface matching to avoid destroying template anatomy.
    fade=np.clip((a[:,2]-a[:,2].min())/.03,0,1); fade=fade*fade*(3-2*fade)
    back=np.clip((a[:,1]-tl[1])/(th[1]-tl[1]),0,1); weight=fade*(1-.65*back)
    tree=cKDTree(target); d0,_=tree.query(a); out=a.copy()
    for _ in range(8):
        d,idx=tree.query(out); residual=target[idx]-out; residual*=np.minimum(1,.004/np.maximum(d,1e-10))[:,None]
        delta=residual*weight[:,None]*.40
        for _ in range(3): delta=.55*delta+.45*(adj@delta)/degree[:,None]
        delta*=fade[:,None]; out+=delta
        move=out-a; mag=np.linalg.norm(move,axis=1); out=a+move*np.minimum(1,.012/np.maximum(mag,1e-10))[:,None]
    d1,_=tree.query(out); tri=np.array([[q[0],q[i],q[i+1]] for q in f for i in range(1,len(q)-1)])
    m=trimesh.Trimesh(out,tri,process=False); base_lengths=np.linalg.norm(a[e[:,1]]-a[e[:,0]],axis=1); new_lengths=np.linalg.norm(out[e[:,1]]-out[e[:,0]],axis=1)
    ratio=new_lengths/np.maximum(base_lengths,1e-12)
    qa={'vertices':len(out),'polygons':len(f),'quads':sum(len(q)==4 for q in f),'components':int(comps),'scale_to_m':float(scale),'mean_nearest_target_before_mm':float(d0.mean()*1000),'mean_nearest_target_after_mm':float(d1.mean()*1000),'max_displacement_mm':float(np.linalg.norm(out-a,axis=1).max()*1000),'neck_base_max_delta_mm':float(np.linalg.norm((out-a)[fade==0],axis=1).max()*1000),'degenerate_triangles':int(np.sum(m.area_faces<1e-14)),'edge_ratio_min':float(ratio.min()),'edge_ratio_max':float(ratio.max()),'winding_consistent':bool(m.is_winding_consistent),'watertight':bool(m.is_watertight),'warnings':['Open neck expected; nearest surface fit is not semantic landmark fitting or identity verification.','No neck weld, eye collision, self-intersection, image reprojection or Blender runtime test.']}
    if not np.isfinite(out).all() or qa['degenerate_triangles'] or qa['edge_ratio_min']<.15 or qa['edge_ratio_max']>5 or d1.mean()>d0.mean()+1e-8: raise ValueError('Candidate QA failed: '+json.dumps(qa))
    return out,qa

def write_obj(p,v,f):
    with open(p,'w') as o:
        o.write('# DMV head candidate, meters, Z up, -Y forward; neck not welded\n')
        for x in v:o.write('v %.9f %.9f %.9f\n'%tuple(x))
        for q in f:o.write('f '+' '.join(str(i+1) for i in q)+'\n')

def self_test(target):
    # Synthetic Y-up full-height fixture; tests extraction and actual target cloud matching, not MakeHuman.
    sphere=trimesh.creation.icosphere(subdivisions=3); v=sphere.vertices*np.array([.70,.99,.80])+[0,7.1,.15]; body=trimesh.creation.box(extents=[2,12,1]); body.apply_translation([0,-.2,0]); verts=np.vstack([v,body.vertices]); faces=[q for q in sphere.faces]+[q+len(v) for q in body.faces]
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.obj'; write_obj(p,verts,[])
        with p.open('a') as o:
            o.write('g body\n');
            for q in faces:o.write('f '+' '.join(str(i+1) for i in q)+'\n')
            o.write('g helper-eye\nf 1 2 3\n')
        vv,ff,meta=read_skin(p,strict=False); out,qa=fit(vv,ff,target); assert meta['excluded_nonbody_faces']==1 and qa['components']==1 and qa['neck_base_max_delta_mm']==0
        dest=Path(t)/'candidate.obj';write_obj(dest,out,ff); reread=trimesh.load(dest,force='mesh',process=False);assert len(reread.vertices)==len(out)
    qa.update({'status':'PASS_SYNTHETIC_FIXTURE_ONLY','nonbody_filter_pass':True,'obj_roundtrip_pass':True});return qa

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args();target=np.load(R/'01_source/target_head_points.npz')['vertices'].astype(float)
    if a.self_test:
        q=self_test(target);(R/'04_qa/pipeline_self_test.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2));return
    src=a.source or R/'01_source/makehuman_base.obj'
    if not src.exists():
        with urllib.request.urlopen(URL,timeout=45) as r: data=r.read(12_000_001)
        if len(data)>12_000_000 or b'basemesh hm08' not in data[:2000]:raise ValueError('Unexpected download')
        src.write_bytes(data)
    if b'basemesh hm08' not in src.read_bytes()[:2000]:raise ValueError('Source not identified as hm08')
    v,f,meta=read_skin(src);out,qa=fit(v,f,target);qa.update({'status':'UNREVIEWED_HEAD_CANDIDATE','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_url':URL,'source_vertex_ids_file':'source_vertex_ids.json','excluded_nonbody_faces':meta['excluded_nonbody_faces']});
    (R/'02_mesh/source_vertex_ids.json').write_text(json.dumps(meta));write_obj(R/'02_mesh/DMV_Head_v45_candidate.obj',out,f);(R/'04_qa/candidate_qa.json').write_text(json.dumps(qa,indent=2));print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
