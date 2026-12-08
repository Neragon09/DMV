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


def native_review(body0,body1,body_tri,lash_name,eye_arrays,eye_roi,arrays,capture,render,receipt,report,label):
    """Optional disposable neutral Blender diagnostic after a Body gate passes.
    Never save the scene or use evaluated indices under pose. Always restore
    lash geometry. Caller owns Body restoration and all identity decisions.
    """
    import bpy
    ob=bpy.data.objects[lash_name];scene=bpy.context.scene
    before=capture(lash_name);lash0,lf=arrays(lash_name)
    delta,diagnostic,anchors=plan(body0,body1,body_tri,body_tri,lash0,lf,eye_roi)
    report.setdefault("lash_reviews",{})[label]=diagnostic;receipt()
    if not anchors or not np.any(np.linalg.norm(delta,axis=1)>1e-6):
        diagnostic["native_status"]="NO_NONZERO_MAPPED_COMPONENTS";receipt();return
    matrix=np.asarray(ob.matrix_world,dtype=float)[:3,:3]
    assert np.isfinite(matrix).all() and abs(np.linalg.det(matrix))>1e-12
    local=delta@np.linalg.inv(matrix).T
    data=helper=ng=mod=None
    try:
        data=bpy.data.meshes.new("NT01_TEMP_Lash_Field");data.vertices.add(len(lash0))
        attr=data.attributes.new("NT01_Lash_Offset","FLOAT_VECTOR","POINT")
        attr.data.foreach_set("vector",np.zeros_like(local,dtype=np.float32).ravel());data.update()
        helper=bpy.data.objects.new(data.name,data);scene.collection.objects.link(helper);helper.hide_render=True
        ng=bpy.data.node_groups.new("NT01_TEMP_Lash_Attach","GeometryNodeTree")
        ng.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        ng.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        n,l=ng.nodes,ng.links;gi=n.new("NodeGroupInput");go=n.new("NodeGroupOutput")
        info=n.new("GeometryNodeObjectInfo");info.inputs["Object"].default_value=helper;info.inputs["As Instance"].default_value=False
        na=n.new("GeometryNodeInputNamedAttribute");na.data_type="FLOAT_VECTOR";na.inputs["Name"].default_value="NT01_Lash_Offset"
        idx=n.new("GeometryNodeInputIndex");sample=n.new("GeometryNodeSampleIndex");sample.data_type="FLOAT_VECTOR";sample.domain="POINT";sample.clamp=False
        l.new(info.outputs["Geometry"],sample.inputs["Geometry"]);l.new(na.outputs["Attribute"],sample.inputs["Value"]);l.new(idx.outputs["Index"],sample.inputs["Index"])
        pos=n.new("GeometryNodeSetPosition");l.new(gi.outputs["Geometry"],pos.inputs["Geometry"]);l.new(sample.outputs["Value"],pos.inputs["Offset"]);l.new(pos.outputs["Geometry"],go.inputs["Geometry"])
        mod=ob.modifiers.new("NT01_TEMP_Lash_Attach","NODES");mod.node_group=ng
        bpy.context.view_layer.update()
        assert capture(lash_name)==before,"zero lash modifier changes baseline"
        # Preserve exact baseline triangulation. If rigid translation changes
        # floating-point tessellation, pin the entire implicated lash component.
        # Never accept changed triangle IDs or distort individual lash strands.
        groups=_components(len(lash0),lf)
        owner=np.empty(len(lash0),np.int32)
        for k,ids in enumerate(groups):owner[ids]=k
        def polygons():
            ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
            try:
                m.calc_loop_triangles()
                loops=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",loops)
                sizes=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("loop_total",sizes)
                pi=np.empty(len(m.loop_triangles),np.int32);m.loop_triangles.foreach_get("polygon_index",pi)
                return loops,sizes,pi
            finally:ev.to_mesh_clear()
        bl,bs,bpi=polygons();starts=np.r_[0,np.cumsum(bs)]
        # R11: search rigid component translations at decreasing amplitude.
        # Compare actual native tessellation and skin/eye contact pairs at every
        # step. Never loosen topology or silently accept new skin contacts.
        desired=delta.copy();factors=np.ones(len(groups));history=[]
        skin0=set(_tree(lash0,lf).overlap(_tree(body0,body_tri)))
        skin_tree=_tree(body1,body_tri)
        eye_trees={n:_tree(p,f) for n,(p,f) in eye_arrays.items()}
        eye0={n:set(_tree(lash0,lf).overlap(t)) for n,t in eye_trees.items()}
        for step in range(48):
            delta=desired*factors[owner,None];local=delta@np.linalg.inv(matrix).T
            attr.data.foreach_set("vector",local.astype(np.float32).ravel());data.update();helper.update_tag();ob.update_tag();bpy.context.view_layer.update()
            lash1,lf1=arrays(lash_name);pl,ps,pi=polygons()
            same=bool(np.array_equal(lf,lf1) and lash1.shape==lash0.shape)
            poly_same=bool(np.array_equal(bl,pl) and np.array_equal(bs,ps))
            row=dict(step=step,triangle_same=same,polygon_same=poly_same)
            history.append(row);diagnostic.update(native_topology_same=same,native_polygon_same=poly_same,tessellation_history=history)
            if not poly_same or not np.array_equal(pi,bpi) or lf1.shape!=lf.shape:receipt();break
            bad=set()
            if not same:
                changed=np.unique(bpi[np.any(lf1!=lf,axis=1)])
                ids=np.concatenate([bl[starts[k]:starts[k+1]] for k in changed])
                bad.update(map(int,owner[ids]))
            else:
                lt=_tree(lash1,lf)
                skin_new=set(lt.overlap(skin_tree))-skin0
                eye_new={n:set(lt.overlap(t))-eye0[n] for n,t in eye_trees.items()}
                row.update(new_skin_pairs=len(skin_new),new_eye_pairs={n:len(v) for n,v in eye_new.items()})
                for pairs in [skin_new,*eye_new.values()]:
                    for i,j in pairs:bad.update(map(int,owner[lf[i]]))
                if not bad:receipt();break
            receipt()
            movable=[k for k in bad if factors[k]>0 and np.any(desired[groups[k]])]
            if not movable:break
            for k in movable:
                factors[k]*=.75
                if factors[k]<.03:factors[k]=0
        diagnostic["component_factors"]=factors.tolist()
        diagnostic["pinned_components"]=np.flatnonzero(factors==0).tolist()
        diagnostic["moving_components"]=sum(bool(np.any(np.linalg.norm(delta[ids],axis=1)>1e-6)) for ids in groups)
        if not same or not poly_same or not diagnostic["moving_components"]:
            diagnostic["native_status"]="REJECTED_TOPOLOGY_OR_NO_MOTION";receipt();return
        error=float(np.linalg.norm((lash1-lash0)-delta,axis=1).max(initial=0))
        q=verify(body0,body1,body_tri,lash0,lash1,lf,eye_arrays,anchors)
        diagnostic.update(native_writeback_error_mm=error*1000,native_checks=q)
        # These are only minimum technical diagnostic gates. Skin contact changes,
        # unmapped roots and relative drift are disclosed for review, not approved.
        ok=error<=3e-6 and q["new_skin_pairs"]==0 and q["normal_flips"]==0 and q["degenerate_moved"]==0 and not any(q["new_eye_pairs"].values()) and q["new_nonadjacent_self_pairs"]==0 and q["max_edge_length_change_mm"]<=.003
        diagnostic["native_status"]="RENDERABLE_DIAGNOSTIC_NOT_APPROVED" if ok else "REJECTED_NATIVE_QA";receipt()
        if ok:
            render(label+"_lash_sync_front",0,0,0,0)
            render(label+"_lash_sync_uv",uv=True)
            render(label+"_lash_sync_threequarter_left",45,0,0,0)
            render(label+"_lash_sync_threequarter_right",-45,0,0,0)
    finally:
        if mod is not None:ob.modifiers.remove(mod)
        if helper is not None:bpy.data.objects.remove(helper,do_unlink=True)
        if data is not None:bpy.data.meshes.remove(data)
        if ng is not None:bpy.data.node_groups.remove(ng)
        bpy.context.view_layer.update()
        diagnostic["lash_restored"]=capture(lash_name)==before;receipt()
        assert diagnostic["lash_restored"],"lash restoration failed"
