"""Neutral-only lash attachment diagnostics for NT-01.
No scene edits, no file writes, no acceptance decisions. Use exact same evaluated
Body triangle IDs before/after a technically passing neutral correction.
Do not use this mapping after a pose or topology change.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def _tree(p,f):
    return BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0)

def _components(n,f):
    parent=np.arange(n,dtype=np.int32)
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=int(parent[i])
        return i
    for a,b,c in f:
        ra,rb,rc=root(int(a)),root(int(b)),root(int(c))
        parent[rb]=ra;parent[rc]=ra
    groups={}
    for i in range(n):groups.setdefault(root(i),[]).append(i)
    return [np.asarray(v,dtype=np.int32) for v in groups.values()]

def _weights(q,t):
    a,b,c=t.astype(float);u=b-a;v=c-a;w=q-a
    uv=np.column_stack([u,v])
    x,_,rank,_=np.linalg.lstsq(uv,w,rcond=None)
    if rank!=2:return None
    weights=np.array([1-x.sum(),x[0],x[1]])
    if not np.isfinite(weights).all() or weights.min()<-1e-4 or weights.max()>1.0001:return None
    weights=np.clip(weights,0,1);weights/=weights.sum()
    if np.linalg.norm(weights@t-q)>3e-6:return None
    return weights

def plan(body0,body1,tri0,tri1,lash,lash_tri,eye_roi):
    """Return candidate rigid component offsets and diagnostics, not a PASS.
    Inputs are actual neutral evaluated world arrays; eye_roi is a boolean
    vertex mask from the existing Body eye QA. Root band 0.25 mm is an
    exploratory sampling parameter, not an anatomical or identity tolerance.
    """
    assert body0.shape==body1.shape and np.array_equal(tri0,tri1)
    assert eye_roi.shape==(len(body0),) and eye_roi.dtype==bool
    assert np.isfinite(body0).all() and np.isfinite(body1).all() and np.isfinite(lash).all()
    tree=_tree(body0,tri0);groups=_components(len(lash),lash_tri)
    delta=np.zeros_like(lash,dtype=float);rows=[];anchors=[]
    for ids in groups:
        near=[]
        for i in ids:
            loc,_,tid,dist=tree.find_nearest(Vector(lash[i]))
            if loc is None:continue
            q=np.asarray(loc,dtype=float);w=_weights(q,body0[tri0[tid]])
            if w is not None:near.append((float(dist),int(i),int(tid),w,q))
        row=dict(vertices=len(ids),first_vertex=int(ids[0]),span_mm=(np.ptp(lash[ids],axis=0)*1000).tolist())
        if not near:
            row["status"]="NO_VERIFIED_SURFACE_CORRESPONDENCE";rows.append(row);continue
        minimum=min(x[0] for x in near)
        roots=[x for x in near if x[0]<=minimum+.00025]
        row.update(nearest_skin_mm=minimum*1000,root_samples=len(roots))
        if not all(eye_roi[tri0[x[2]]].all() for x in roots):
            row["status"]="ROOT_OUTSIDE_EYE_ROI";rows.append(row);continue
        shifts=np.asarray([x[3]@(body1[tri0[x[2]]]-body0[tri0[x[2]]]) for x in roots])
        shift=np.median(shifts,axis=0)
        residual=np.linalg.norm(shifts-shift,axis=1)
        row.update(proposed_translation_mm=(shift*1000).tolist(),root_displacement_spread_mm=float(residual.max(initial=0)*1000),status="RIGID_COMPONENT_HYPOTHESIS")
        delta[ids]=shift
        for dist,i,tid,w,q in roots:
            anchors.append((i,tid,w,q))
        rows.append(row)
    return delta,dict(status="DIAGNOSTIC_ONLY",components=len(groups),mapped_components=sum(r["status"]=="RIGID_COMPONENT_HYPOTHESIS" for r in rows),root_band_mm=.25,rows=rows),anchors

def verify(body0,body1,body_tri,lash0,lash1,lash_tri,eye_arrays,anchors):
    """Compare actual proposed lash mesh to baseline. Pair sets are local
    sampled BVH witnesses, not continuous collision certification. No automatic
    acceptance: intended lash/skin contact and root ambiguity need visual review.
    """
    assert lash0.shape==lash1.shape
    l0=_tree(lash0,lash_tri);l1=_tree(lash1,lash_tri)
    b0=_tree(body0,body_tri);b1=_tree(body1,body_tri)
    skin0=set(l0.overlap(b0));skin1=set(l1.overlap(b1))
    eye_new={}
    for name,(p,f) in eye_arrays.items():
        e=_tree(p,f);eye_new[name]=len(set(l1.overlap(e))-set(l0.overlap(e)))
    def self_pairs(t):
        return {(min(i,j),max(i,j)) for i,j in t.overlap(t) if i!=j and not np.intersect1d(lash_tri[i],lash_tri[j]).size}
    edges=np.unique(np.sort(np.concatenate([lash_tri[:,[0,1]],lash_tri[:,[1,2]],lash_tri[:,[2,0]]]),axis=1),axis=0)
    edge_error=np.abs(np.linalg.norm(lash1[edges[:,0]]-lash1[edges[:,1]],axis=1)-np.linalg.norm(lash0[edges[:,0]]-lash0[edges[:,1]],axis=1))
    drift=[]
    for i,tid,w,q in anchors:
        old=lash0[i]-q;new=lash1[i]-w@body1[body_tri[tid]]
        drift.append(float(np.linalg.norm(new-old)))
    t0=lash0[lash_tri].astype(float);t1=lash1[lash_tri].astype(float)
    n0=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]);n1=np.cross(t1[:,1]-t1[:,0],t1[:,2]-t1[:,0])
    moved=np.any((np.linalg.norm(lash1-lash0,axis=1)>1e-8)[lash_tri],axis=1)
    return dict(status="DIAGNOSTIC_ONLY",new_skin_pairs=len(skin1-skin0),lost_skin_pairs=len(skin0-skin1),new_eye_pairs=eye_new,new_nonadjacent_self_pairs=len(self_pairs(l1)-self_pairs(l0)),normal_flips=int((moved&(np.einsum("ij,ij->i",n0,n1)<=0)).sum()),degenerate_moved=int((moved&(np.linalg.norm(n1,axis=1)<1e-14)).sum()),max_edge_length_change_mm=float(edge_error.max(initial=0)*1000),root_relative_drift_max_mm=max(drift,default=0)*1000,root_relative_drift_p95_mm=float(np.percentile(drift,95)*1000) if drift else None,root_samples=len(drift))
