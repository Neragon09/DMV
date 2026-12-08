"""H06-D: topology-aware lid trial and posed expression integration QA. No production promotion."""
import bpy,sys,pathlib,hashlib,json,math,numpy as np,importlib.util
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
src=pathlib.Path(bpy.data.filepath)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
expected="250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb"
assert sha(src)==expected and tuple(bpy.app.version)==(5,3,0)
def capture(name):
    ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
        M=np.asarray(ev.matrix_world);v=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
        return v,f.reshape(-1,3)
    finally:ev.to_mesh_clear()
def rig():
    o=bpy.data.objects["Armature"]
    return hashlib.sha256(json.dumps(dict(world=[list(r) for r in o.matrix_world],bones=[(b.name,[list(r) for r in b.matrix_local]) for b in o.data.bones],pose=[(b.name,[list(r) for r in b.matrix_basis]) for b in o.pose.bones]),sort_keys=True).encode()).hexdigest()
def images():
    return {i.name:(i.colorspace_settings.name,[hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in i.packed_files]) for i in bpy.data.images if i.type not in ("RENDER_RESULT","COMPOSITING")}
names=["Body","DMV_CSG_Head_v289","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"]
base={n:capture(n) for n in names};r0=rig();im0=images()
v32,f=base["Body"];assert digest(v32)=="975df28d35dd058928e586ea184f17d80b6a42fc211b282ec0b4e4707f46d7b2"
v=v32.astype(np.float64);x,y,z=v.T

from mathutils.bvhtree import BVHTree
eye_names=names[3:6]
eye=bpy.data.objects[eye_names[0]]
# Fit separate eye pivots using sclera surface vertices, not corneal cap bounding box.
assert len(eye.data.vertices)==len(base[eye.name][0])
sclera_slots={i for i,s in enumerate(eye.material_slots) if "sclera" in s.name.lower()}
assert sclera_slots
sclera_ids=np.unique([k for poly in eye.data.polygons if poly.material_index in sclera_slots for k in poly.vertices])
ep=base[eye.name][0].astype(np.float64)
centers={};fits=[]
for side in (-1,1):
    ids=sclera_ids[ep[sclera_ids,0]*side>0];assert len(ids)>30
    pts=ep[ids];mean=pts.mean(0);q=pts-mean
    coef=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],np.sum(q*q,axis=1),rcond=None)[0]
    c=mean+coef[:3];radius=np.median(np.linalg.norm(pts-c,axis=1))
    err=np.linalg.norm(pts-c,axis=1)-radius
    fits.append(dict(side=side,points=len(ids),center_m=c.tolist(),median_radius_mm=float(radius*1000),sphere_fit_rms_mm=float(np.sqrt(np.mean(err**2))*1000),sphere_fit_p95_abs_mm=float(np.percentile(abs(err),95)*1000)))
    centers[side]=c
(out/"gaze_pivots.json").write_text(json.dumps(dict(fits=fits,scope="Estimated engineering pivots from existing sclera, not anatomical measurements"),indent=2))
assert all(8<r["median_radius_mm"]<20 and r["sphere_fit_p95_abs_mm"]<2.5 for r in fits),fits
assert .045<np.linalg.norm(centers[1]-centers[-1])<.085
def raw_positions(ob):
    raw=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get("co",raw);return raw.reshape(-1,3)
def parts(ob,p):
    if ob.name==eye_names[0]:return [(s,np.flatnonzero(p[:,0]*s>0)) for s in (-1,1)]
    return [(1 if p[:,0].mean()>0 else -1,np.arange(len(p)))]
def rot_z(a):
    a=math.radians(a);return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]],float)
# Rig preflight: raw->evaluated correspondence must be approximately rigid in each eye.
models={};preflight=[]
for name in eye_names:
    ob=bpy.data.objects[name];assert ob.data.shape_keys is None and ob.data.users==1
    local=raw_positions(ob).astype(np.float64);M=np.asarray(ob.matrix_world);A=M[:3,:3];t=M[:3,3];world=local@A.T+t
    ev,tri=base[name];ev=ev.astype(np.float64);assert ev.shape==world.shape
    mods=[m.type for m in ob.modifiers];assert all(m=="ARMATURE" for m in mods)
    blocks=[]
    for s,idx in parts(ob,ev):
        a,b=world[idx],ev[idx];am,bm=a.mean(0),b.mean(0)
        U,_,Vt=np.linalg.svd((a-am).T@(b-bm));R=U@Vt
        if np.linalg.det(R)<0:U[:,-1]*=-1;R=U@Vt
        trans=bm-am@R
        err=np.linalg.norm(a@R+trans-b,axis=1).max()
        blocks.append((s,idx,R,trans))
        preflight.append(dict(object=name,side=s,vertices=len(idx),rigid_fit_max_error_mm=float(err*1000)))
        assert err<.00005,(name,err)
    models[name]=(local,A,t,blocks)
(out/"gaze_preflight.json").write_text(json.dumps(preflight,indent=2))
ctrl=bpy.data.objects.new("DMV_Head_Gaze_CTRL",None);bpy.context.scene.collection.objects.link(ctrl);ctrl.empty_display_type="ARROWS";ctrl.empty_display_size=.025;ctrl.location=(0,-.19,1.55);ctrl.hide_render=True
ctrl["gaze_yaw"]=0.0;ctrl.id_properties_ui("gaze_yaw").update(min=-1.,max=1.,description="Experimental normalized horizontal gaze; ±1 = ±5 degrees")
ctrl["DMV_scope"]="H06-A prototype; neutral pose only; no facial rig approval"
def expected_points(name,angle):
    p=base[name][0].astype(np.float64).copy()
    for s,idx,R,trans in models[name][3]:
        c=centers[s];p[idx]=(p[idx]-c)@rot_z(angle).T+c
    return p
for name in eye_names:
    ob=bpy.data.objects[name];local,A,t,blocks=models[name];ob.shape_key_add(name="Basis",from_mix=False)
    for label,angle,expr in [("DMV_GazeYaw_Pos",5,"max(0,g)"),("DMV_GazeYaw_Neg",-5,"max(0,-g)")]:
        target=expected_points(name,angle);q=local.copy()
        for s,idx,R,trans in blocks:
            w=(target[idx]-trans)@R.T;q[idx]=(w-t)@np.linalg.inv(A).T
        key=ob.shape_key_add(name=label,from_mix=False);key.data.foreach_set("co",q.astype(np.float32).ravel())
        fc=key.driver_add("value");dr=fc.driver;dr.type="SCRIPTED";var=dr.variables.new();var.name="g";var.type="SINGLE_PROP";var.targets[0].id=ctrl;var.targets[0].data_path='["gaze_yaw"]';dr.expression=expr
def set_gaze(value):
    c=bpy.data.objects["DMV_Head_Gaze_CTRL"];c["gaze_yaw"]=float(value);c.update_tag();bpy.context.scene.frame_set(bpy.context.scene.frame_current);bpy.context.view_layer.update()
def qa(value):
    set_gaze(value);rr=[]
    for name in eye_names:
        p,f=capture(name);p0,f0=base[name];assert np.array_equal(f,f0)
        target=expected_points(name,value*5)
        err=float(np.linalg.norm(p-target,axis=1).max())
        motion=float(np.linalg.norm(p-p0,axis=1).max())
        rr.append(dict(object=name,max_target_error_mm=err*1000,max_motion_mm=motion*1000,key_values=[bpy.data.objects[name].data.shape_keys.key_blocks[k].value for k in ("DMV_GazeYaw_Pos","DMV_GazeYaw_Neg")]))
        assert err<.00008 and (motion>.0001 if abs(value)==1 else motion<.000003),(name,value,err,motion)
    for name in names:
        if name in eye_names:continue
        p,f=capture(name);assert np.array_equal(p,base[name][0]) and np.array_equal(f,base[name][1]),name
    assert rig()==r0 and images()==im0 and sha(src)==expected
    return dict(value=value,eyes=rr,other_actor_meshes_unchanged=True,rig_unchanged=True)

from mathutils import Matrix
arm=bpy.data.objects["Armature"];head_bone=arm.pose.bones["head"];orig=head_bone.matrix_basis.copy()
def fit_transport(a,b):
    a=a.astype(np.float64);b=b.astype(np.float64);am=a.mean(0);bm=b.mean(0)
    U,_,Vt=np.linalg.svd((a-am).T@(b-bm));R=U@Vt
    if np.linalg.det(R)<0:U[:,-1]*=-1;R=U@Vt
    t=bm-am@R;err=float(np.linalg.norm(a@R+t-b,axis=1).max())
    return R,t,err
def tree_from(p,f):
    return BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0)
# Restrict Body to eye vicinity at each tested pose, retaining original triangle IDs.
def contacts(actor):
    p,t=actor["Body"];eye_points=np.concatenate([actor[n][0] for n in eye_names])
    lower=eye_points.min(0)-.008;upper=eye_points.max(0)+.008
    tri=p[t];mask=np.all(tri.max(1)>=lower,axis=1)&np.all(tri.min(1)<=upper,axis=1)
    sel=t[mask];idx=np.flatnonzero(mask);ids,inv=np.unique(sel,return_inverse=True)
    body_tree=tree_from(p[ids],inv.reshape(-1,3))
    result={}
    for n in eye_names:
        v,f=actor[n];pairs=body_tree.overlap(tree_from(v,f))
        result[n]={(int(idx[i]),int(j)) for i,j in pairs}
    return result
def actor():
    return {n:capture(n) for n in names}
def set_pose(angle):
    head_bone.matrix_basis=orig@Matrix.Rotation(math.radians(angle),4,"Y")
    bpy.context.view_layer.update()
    set_gaze(0)

# Blender --python does not guarantee that the script directory is on sys.path.
_contact_path=pathlib.Path(__file__).resolve().with_name("contact_geometry.py")
_contact_spec=importlib.util.spec_from_file_location("dmv_contact_geometry",_contact_path)
assert _contact_spec is not None and _contact_spec.loader is not None, _contact_path
_contact_module=importlib.util.module_from_spec(_contact_spec)
_contact_spec.loader.exec_module(_contact_module)
summarize=_contact_module.summarize
# Use previously verified gaze prototype, quantify true transverse contacts rather than broad phase alone.
gaze_scan=[]
for angle in (0,15,-15):
    set_pose(angle);neutral=actor();bc=contacts(neutral)
    for g in (0,-.05,.05,-.1,.1,-.2,.2,-.5,.5,-1,1):
        set_gaze(g);state=actor();cc=contacts(state)
        row=dict(pose_deg=angle,gaze=g,eyes={})
        for name in eye_names:
            q=summarize(state["Body"][0],state["Body"][1],state[name][0],state[name][1],cc[name]-bc[name])
            q.pop("transverse_pairs")
            # Contact arithmetic may return NumPy scalars; retain the numeric value in JSON.
            q["max_intersection_segment_mm"]=float(q["max_intersection_segment_mm"])
            row["eyes"][name]=dict(new_bvh_pairs=len(cc[name]-bc[name]),**q)
        gaze_scan.append(row)
        (out/"gaze_contact_scan.json").write_text(json.dumps(gaze_scan,indent=2))
set_pose(0);head_bone.matrix_basis=orig;bpy.context.view_layer.update();set_gaze(0)
assert all(np.array_equal(a,b) for name in names for a,b in zip(base[name],capture(name)))
# Select largest contiguous sampled interval with ZERO new BVH pairs (conservative).
safe=0.
for g in (.05,.1,.2,.5,1):
    if all(all(e["new_bvh_pairs"]==0 for e in r["eyes"].values()) for r in gaze_scan if 0<abs(r["gaze"])<=g):safe=g
ctrl=bpy.data.objects["DMV_Head_Gaze_CTRL"];ctrl.id_properties_ui("gaze_yaw").update(min=-safe,max=safe,description="Sampled zero-new-overlap range only; not continuous collision certification")
for name in eye_names:
    for fc in bpy.data.objects[name].data.shape_keys.animation_data.drivers:
        fc.driver.expression=("max(0,min(g," if "Pos" in fc.data_path else "max(0,min(-g,")+str(safe)+"))"
(out/"gaze_range.json").write_text(json.dumps(dict(sampled_safe_normalized_range=[-safe,safe],sampled_safe_yaw_deg=safe*5,method="zero new broadphase pairs for all sampled lower amplitudes and three poses; no continuous certification",usable=safe>0),indent=2))
# Build small, separately controllable facial movement fields on evaluated Body.
# These are art-directed, bounded local motions, not calibrated FACS or anatomy.
body=bpy.data.objects["Body"];head=bpy.data.objects["DMV_CSG_Head_v289"]
tri=v32[f];sel=f[(tri[:,:,2].max(1)>=1.399)&(tri[:,:,2].min(1)<=1.59)]
ids,inv=np.unique(sel,return_inverse=True);surface=tree_from(v32[ids],inv.reshape(-1,3))
eye_tree=tree_from(*base["Eyes_v288"])
def first(tree,xx,zz):
    loc,n,idx,dist=tree.ray_cast(Vector((float(xx),-.35,float(zz))),Vector((0,1,0)),.7)
    return None if loc is None else float(loc.y)
def bump(a,lo,hi):
    t=np.clip((a-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def front_mask(field):
    active=np.flatnonzero(np.linalg.norm(field,axis=1)>1e-8)
    for i in active:
        yy=first(surface,x[i],z[i])
        if yy is None:field[i]=0
        else:field[i]*=1-float(bump(abs(y[i]-yy),.0004,.004))
    field[(z<=1.39)|(z>=1.645)]=0
    field[np.linalg.norm(field,axis=1)<1e-8]=0
    return field
# H06-D: local topology-aware attenuation, preserving the intended aperture field.
# Do not globally halve the field again. Restrict modifications to vertices in
# risky triangles and their immediate active neighbors; final native QA unchanged.
def regularize_lid(delta):
    original=delta.copy()
    active=np.linalg.norm(original,axis=1)>0
    affected=f[np.any(active[f],axis=1)]
    before=v[affected]
    n0=np.cross(before[:,1]-before[:,0],before[:,2]-before[:,0])
    n0sq=np.einsum("ij,ij->i",n0,n0)
    edges=np.unique(np.sort(np.concatenate([affected[:,[0,1]],affected[:,[1,2]],affected[:,[2,0]]]),axis=1),axis=0)
    edges=edges[active[edges[:,0]]&active[edges[:,1]]]
    ii=np.r_[edges[:,0],edges[:,1]]
    jj=np.r_[edges[:,1],edges[:,0]]
    factors=np.ones(len(v))
    def risks(q):
        changed=np.any(np.linalg.norm(q,axis=1)[affected]>0,axis=1)
        bad=np.zeros(len(affected),bool)
        for amount in (.25,.5,.75,1.):
            p=(v32+q*amount).astype(np.float32)[affected].astype(float)
            n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            dot=np.einsum("ij,ij->i",n0,n)
            # Positive margin against reversal; same absolute degeneracy gate as native QA.
            bad|=changed&((dot<=.15*n0sq)|(np.linalg.norm(n,axis=1)<1e-14))
        return bad
    counts=[]
    for _ in range(24):
        q=original*factors[:,None]
        bad=risks(q);counts.append(int(bad.sum()))
        if not bad.any():break
        ids=np.unique(affected[bad]);ids=ids[active[ids]]
        if not len(ids):break
        next_factors=factors.copy();next_factors[ids]*=.65
        # Propagate attenuation one edge, only within the original support.
        neighbor_limit=np.ones(len(v))
        np.minimum.at(neighbor_limit,ii,.5+.5*next_factors[jj])
        factors=np.minimum(next_factors,neighbor_limit)
    result=original*factors[:,None]
    remaining=int(risks(result).sum())
    return result,dict(iteration_risky_triangles=counts,remaining_risky_triangles=remaining,
        original_max_mm=float(np.linalg.norm(original,axis=1).max()*1000),
        regularized_max_mm=float(np.linalg.norm(result,axis=1).max()*1000),
        original_active_vertices=int(active.sum()),attenuated_vertices=int((active&(factors<.999)).sum()),
        scope="Preflight on source topology, sampled amplitudes only; native contact and deformation gates remain authoritative.")
fields={};rim_records=[];lid_regularization={}
# Detect visible eye aperture columns. Upper/lower boundary from actual body-vs-eyeball ray ordering.
# Use limited lid narrowing, NOT a full blink; lashes must follow before approval.
for side,c in centers.items():
    xs=np.linspace(c[0]-.012,c[0]+.012,25);zs=np.linspace(c[2]-.010,c[2]+.010,81)
    cols=[]
    for xx in xs:
        visible=[]
        for zz in zs:
            by=first(surface,xx,zz);ey=first(eye_tree,xx,zz)
            if ey is not None and (by is None or ey<by-.00005):visible.append(float(zz))
        if len(visible)>=4:cols.append((float(xx),min(visible),max(visible)))
    rim_records.append(dict(side=side,columns=cols))
    if len(cols)<5:continue
    arr=np.array(cols);xx0,xx1=arr[0,0],arr[-1,0]
    lo=np.interp(x,arr[:,0],arr[:,1]);hi=np.interp(x,arr[:,0],arr[:,2])
    width=hi-lo;xm=(x-xx0)/max(xx1-xx0,1e-9)
    lateral=bump(xm,0,.22)*(1-bump(xm,.78,1))
    # Smooth signed transition across aperture midpoint; avoid discontinuous opposite offsets.
    mid=(lo+hi)/2
    blend=bump(z,mid-.0015,mid+.0015)
    upper=np.exp(-.5*((z-hi)/.0035)**2)*blend
    lower=np.exp(-.5*((z-lo)/.0035)**2)*(1-blend)
    field=np.zeros_like(v);field[:,2]=lateral*np.minimum(width*.18,.0012)*(lower-upper)
    field*= (1-bump(np.abs(z-c[2]),.011,.014))[:,None]
    # Start at the original full target amplitude, attenuate only where topology requires.
    name="lid_narrow_neg" if side<0 else "lid_narrow_pos"
    fields[name],lid_regularization[name]=regularize_lid(front_mask(field))
(out/"lid_regularization.json").write_text(json.dumps(lid_regularization,indent=2))
# Brow lift, local forehead skin only; brow hair synchronization remains open.
for side,c in centers.items():
    field=np.zeros_like(v);rho=np.sqrt(((x-c[0])/.020)**2+((z-(c[2]+.017))/.012)**2)
    field[:,2]=.0015*(1-bump(rho,.15,1))
    fields["brow_lift_neg" if side<0 else "brow_lift_pos"]=front_mask(field)
# Lip corner lift and lower-lip depression use existing reviewed landmark positions in world space.
# These do not establish teeth, tongue, mandible mechanics or speech.
for side in (-1,1):
    field=np.zeros_like(v);rho=np.sqrt(((x-side*.0248)/.015)**2+((z-1.4594)/.011)**2)
    w=1-bump(rho,.15,1);field[:,0]=side*.0008*w;field[:,2]=.0015*w
    fields["corner_lift_neg" if side<0 else "corner_lift_pos"]=front_mask(field)
field=np.zeros_like(v);rho=np.sqrt((x/.026)**2+((z-1.449)/.012)**2)
field[:,2]=-.0018*(1-bump(rho,.1,1))*(1-bump(z,1.457,1.462))
fields["lip_lower"]=front_mask(field)
(out/"lid_aperture.json").write_text(json.dumps(rim_records,indent=2))
assert len(fields)>=5
# Geometry Nodes: indexed vectors stored in local helper, transformed into head space.
# Dynamic scalar socket controlled by same separate Empty; no rig skeleton edit.
M=np.asarray(head.matrix_world);invM=np.linalg.inv(M[:3,:3])
ctrl["DMV_scope"]="H06-D provisional facial controls; unapproved, no full blink/jaw/speech"
def install_field(name,delta):
    data=bpy.data.meshes.new("DMV_FacialField_"+name);data.vertices.add(len(delta))
    data.attributes.new("DMV_FacialDelta","FLOAT_VECTOR","POINT").data.foreach_set("vector",(delta@invM.T).astype(np.float32).ravel());data.update()
    helper=bpy.data.objects.new(data.name,data);bpy.context.scene.collection.objects.link(helper);helper.hide_render=True;helper.display_type="WIRE"
    ng=bpy.data.node_groups.new("DMV_Facial_"+name,"GeometryNodeTree")
    ng.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n,l=ng.nodes,ng.links;gi=n.new("NodeGroupInput");go=n.new("NodeGroupOutput")
    info=n.new("GeometryNodeObjectInfo");info.inputs["Object"].default_value=helper;info.inputs["As Instance"].default_value=False
    attr=n.new("GeometryNodeInputNamedAttribute");attr.data_type="FLOAT_VECTOR";attr.inputs["Name"].default_value="DMV_FacialDelta"
    index=n.new("GeometryNodeInputIndex");sample=n.new("GeometryNodeSampleIndex");sample.data_type="FLOAT_VECTOR";sample.domain="POINT";sample.clamp=False
    l.new(info.outputs["Geometry"],sample.inputs["Geometry"]);l.new(attr.outputs["Attribute"],sample.inputs["Value"]);l.new(index.outputs["Index"],sample.inputs["Index"])
    hi=n.new("GeometryNodeObjectInfo");hi.transform_space="RELATIVE";hi.inputs["Object"].default_value=head
    matrix=next((q for q in hi.outputs if q.type=="MATRIX"),None)
    if matrix is None:
        comb=n.new("FunctionNodeCombineTransform");l.new(hi.outputs["Rotation"],comb.inputs["Rotation"]);l.new(hi.outputs["Scale"],comb.inputs["Scale"]);matrix=next(q for q in comb.outputs if q.type=="MATRIX")
    direction=n.new("FunctionNodeTransformDirection");l.new(sample.outputs["Value"],next(q for q in direction.inputs if q.type=="VECTOR"));l.new(matrix,next(q for q in direction.inputs if q.type=="MATRIX"))
    scale=n.new("ShaderNodeVectorMath");scale.operation="SCALE";l.new(direction.outputs[0],scale.inputs[0]);amount=n.new("ShaderNodeValue");amount.name="DMV Amount";amount.outputs[0].default_value=0.;l.new(amount.outputs[0],scale.inputs["Scale"])
    pos=n.new("GeometryNodeSetPosition");l.new(gi.outputs["Geometry"],pos.inputs["Geometry"]);l.new(scale.outputs["Vector"],pos.inputs["Offset"]);l.new(pos.outputs["Geometry"],go.inputs["Geometry"])
    mod=body.modifiers.new("DMV Facial "+name,"NODES");mod.node_group=ng
    ctrl[name]=0.;ctrl.id_properties_ui(name).update(min=0.,max=1.,description="Experimental local movement, not certified expression")
    fc=amount.outputs[0].driver_add("default_value");dr=fc.driver;dr.type="SCRIPTED";var=dr.variables.new();var.name="a";var.type="SINGLE_PROP";var.targets[0].id=ctrl;var.targets[0].data_path='["'+name+'"]';dr.expression="max(0,min(a,1))"
    return mod
mods={};active_fields={}
for name,delta in fields.items():
    if np.linalg.norm(delta,axis=1).max()<.0001:continue
    mods[name]=install_field(name,delta);active_fields[name]=delta
def set_expr(values):
    for name in mods:ctrl[name]=float(values.get(name,0.))
    ctrl.update_tag();body.update_tag();bpy.context.scene.frame_set(bpy.context.scene.frame_current);bpy.context.view_layer.update()
set_expr({})
assert np.array_equal(capture("Body")[0],v32) and np.array_equal(capture("Body")[1],f)
# Per-field technical checks, evaluate actual native deformation and new eye contacts.
fixed=(z<=1.39)|(z>=1.645)
baseline_actor=actor();baseline_contact=contacts(baseline_actor)
tests=[];valid=[]
for name,delta in active_fields.items():
    row=dict(control=name,expected_max_mm=float(np.linalg.norm(delta,axis=1).max()*1000))
    try:
        set_expr({name:1});a=actor();p,t=a["Body"];d=p-v32;mask=np.linalg.norm(delta,axis=1)>0
        same=bool(np.array_equal(t,f));err=float(np.linalg.norm(d-delta,axis=1).max());frozen=float(np.linalg.norm(d[fixed],axis=1).max(initial=0));outside=float(np.linalg.norm(d[~mask],axis=1).max(initial=0))
        sel=np.any(mask[f],axis=1);before=v32[f[sel]].astype(float);after=p[f[sel]].astype(float)
        n0=np.cross(before[:,1]-before[:,0],before[:,2]-before[:,0]);n1=np.cross(after[:,1]-after[:,0],after[:,2]-after[:,0])
        flips=int((np.einsum("ij,ij->i",n0,n1)<=0).sum());deg=int((np.linalg.norm(n1,axis=1)<1e-14).sum())
        cc=contacts(a);new={n:len(cc[n]-baseline_contact[n]) for n in eye_names}
        others=all(np.array_equal(q,b) for n in names[1:] for q,b in zip(a[n],base[n]))
        ok=bool(same and err<3e-7 and frozen<=3e-6 and outside<=3e-6 and flips==0 and deg==0 and others and all(v==0 for v in new.values()) and rig()==r0)
        row.update(technical_gate=ok,topology_same=same,writeback_error_mm=err*1000,frozen_max_mm=frozen*1000,outside_max_mm=outside*1000,normal_flips=flips,degenerate=deg,new_eye_surface_pairs=new,other_meshes_unchanged=others,actual_max_mm=float(np.linalg.norm(d,axis=1).max()*1000))
        if ok:valid.append(name)
    finally:set_expr({})
    row["neutral_restored"]=bool(np.array_equal(capture("Body")[0],v32));assert row["neutral_restored"]
    tests.append(row)
    (out/"expression_progress.json").write_text(json.dumps(tests,indent=2))
# Disable failed fields; keep the source unchanged, allow diagnostic renders of valid fields only.
for name in mods:
    if name not in valid:mods[name].show_viewport=False;mods[name].show_render=False
set_expr({})
assert rig()==r0 and images()==im0 and sha(src)==expected
# Independently evaluate accepted controls at intermediate amplitudes and combined
# expressions on three actual head poses. Failed single fields stay disabled.
integrated=[]
groups={"brows":[n for n in valid if n.startswith("brow_")],
        "lips":[n for n in valid if n.startswith("corner_") or n=="lip_lower"],
        "lids":[n for n in valid if n.startswith("lid_")],
        "combined":list(valid)}
for angle in (0,15,-15):
    set_pose(angle);set_expr({});neutral=actor();pose_rig=rig();pose_contact=contacts(neutral)
    p0,t0=neutral["Body"];p0d=p0.astype(float)
    for label,group in groups.items():
        if not group:continue
        support=np.any([np.linalg.norm(active_fields[n],axis=1)>0 for n in group],axis=0)
        for amount in (.5,1.):
            set_expr({n:amount for n in group});a=actor();p,t=a["Body"];d=p.astype(float)-p0d
            same=bool(np.array_equal(t,t0))
            affected=t0[np.any(support[t0],axis=1)]
            q0=p0d[affected];q1=p.astype(float)[affected]
            n0=np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0])
            n1=np.cross(q1[:,1]-q1[:,0],q1[:,2]-q1[:,0])
            flips=int((np.einsum("ij,ij->i",n0,n1)<=0).sum());deg=int((np.linalg.norm(n1,axis=1)<1e-14).sum())
            cc=contacts(a);new={n:len(cc[n]-pose_contact[n]) for n in eye_names}
            frozen=float(np.linalg.norm(d[fixed],axis=1).max(initial=0))
            outside=float(np.linalg.norm(d[~support],axis=1).max(initial=0))
            others=all(np.array_equal(q,b) for n in names[1:] for q,b in zip(a[n],neutral[n]))
            motion=float(np.linalg.norm(d,axis=1).max())
            set_expr({});restored=all(np.array_equal(q,b) for n in names for q,b in zip(capture(n),neutral[n]))
            row=dict(pose_deg=angle,group=label,controls=group,amount=amount,topology_same=same,
                normal_flips=flips,degenerate=deg,new_eye_surface_pairs=new,frozen_max_mm=frozen*1000,
                outside_max_mm=outside*1000,max_motion_mm=motion*1000,other_meshes_unchanged=others,
                neutral_restored=restored,rig_unchanged=rig()==pose_rig)
            row["technical_gate"]=bool(same and flips==0 and deg==0 and all(v==0 for v in new.values()) and
                frozen<=3e-6 and outside<=3e-6 and others and motion>0.00005 and restored and row["rig_unchanged"])
            integrated.append(row)
            (out/"expression_integration.json").write_text(json.dumps(integrated,indent=2))
            assert restored
set_pose(0);head_bone.matrix_basis=orig;bpy.context.view_layer.update();set_gaze(0);set_expr({})
assert all(np.array_equal(q,b) for n in names for q,b in zip(capture(n),base[n]))
assert rig()==r0 and images()==im0 and sha(src)==expected
(out/"facial_prototype_qa.json").write_text(json.dumps(dict(status="PROVISIONAL_CONTROL_TEST_COMPLETE_NOT_MASTER",gaze_safe=safe,fields=tests,passing_fields=valid,integration_tests=len(integrated),integration_pass=sum(r["technical_gate"] for r in integrated),source_unchanged=True,scope="Sampled neutral and posed group checks; no full blink/jaw/FACS; lashes/brows do not follow yet; no full self-crossing, continuous collision or appearance approval"),indent=2))
# Save provisional scene locally, only after neutral preservation; no production output.
candidate=out.parent/"DMV_Facial_Prototype.blend";bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True,copy=True)
(out/"candidate_receipt.json").write_text(json.dumps(dict(sha256=sha(candidate),bytes=candidate.stat().st_size,scope="Disposable neutral prototype, failed fields disabled; not uploaded, not independently accepted"),indent=2))
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.cycles.seed=0;scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=512;scene.render.resolution_y=640;scene.render.image_settings.file_format="PNG"
cam=scene.camera;cam.data.type="ORTHO";cam.data.ortho_scale=.36;target=Vector((0,-.045,1.525));cam.location=target+Vector((0,-.9,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
def render(label,values):
    set_expr(values);scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True);assert (out/(label+".png")).stat().st_size>0
render("expression_neutral",{})
for name in valid:render(name,{name:1})
set_expr({});assert sha(src)==expected
(out/"render_receipt.json").write_text(json.dumps(dict(status="RENDERED",controls=valid,source_unchanged=True),indent=2))
