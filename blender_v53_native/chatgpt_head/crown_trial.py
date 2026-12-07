"""H01 root coverage diagnostic and bounded native hair radius A/B. No source save."""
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
# Existing groom; no new fibers, no moved control points.
hair_names=["DMV_Explicit_origin1_veil_v772","DMV_Explicit_left_sweep_v772","DMV_Explicit_posterior_v772"]
rig_ob=bpy.data.objects["Armature"]
inventory=dict(bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,deform=b.use_deform,pose_constraints=[c.type for c in rig_ob.pose.bones[b.name].constraints]) for b in rig_ob.data.bones],shape_keys=[dict(object=o.name,keys=[k.name for k in o.data.shape_keys.key_blocks]) for o in bpy.data.objects if o.type=="MESH" and o.data.shape_keys],rig_custom_properties=[k for k in rig_ob.keys() if k!="_RNA_UI"],drivers=[d.data_path for d in rig_ob.animation_data.drivers] if rig_ob.animation_data else [],scope="Inventory only; not functional facial rig certification")
(out/"facial_controls_inventory.json").write_text(json.dumps(inventory,indent=2))
# Nearest scalp/body surface distances, deterministic root sample. This is unsigned clearance, not collision proof.
tri=v32[f];sel=f[(tri[:,:,2].max(1)>=1.49)]
ids,inv=np.unique(sel,return_inverse=True);tree=BVHTree.FromPolygons(v32[ids].tolist(),inv.reshape(-1,3).tolist(),all_triangles=True)
def quant(a):
    return [float(q) for q in np.percentile(a,[0,10,50,90,99,100])]
def get_positions(d):
    raw=np.empty(len(d.points)*3,np.float32);d.attributes["position"].data.foreach_get("vector",raw);return raw.reshape(-1,3)
def get_radius(d):
    r=np.empty(len(d.points),np.float32);d.attributes["radius"].data.foreach_get("value",r);return r
records=[];data=[]
for name in hair_names:
    ob=bpy.data.objects[name];d=ob.data;assert ob.type=="CURVES" and not ob.hide_render and len(ob.modifiers)==0 and d.attributes.get("radius")
    count=len(d.curves);N=len(d.points)//count;assert N*count==len(d.points) and all(len(q.points)==N for q in d.curves)
    M=np.asarray(ob.matrix_world);scales=np.linalg.norm(M[:3,:3],axis=0);assert np.all(scales>0) and abs(np.linalg.det(M[:3,:3]))>1e-12
    p=get_positions(d);r=get_radius(d);assert np.all(np.isfinite(p)) and np.all(r>=0)
    root=p[::N]@M[:3,:3].T+M[:3,3]
    rng=np.random.default_rng(20261207);sample=np.sort(rng.choice(count,min(count,600),replace=False))
    distance=[];signed=[]
    for q in root[sample]:
        loc,n,_,dist=tree.find_nearest(Vector(q))
        if loc is not None:
            distance.append(dist*1000);signed.append(float((Vector(q)-loc).dot(n))*1000)
    assert distance
    # Target the high crown only, leave temple/forehead silhouette, lengths and root positions intact.
    mask=(root[:,2]>1.585)
    raw=dict(name=name,curves=count,points=len(p),points_per_curve=N,root_z_mm=quant(root[:,2]*1000),radius_local_units=quant(r),object_scale=scales.tolist(),world_matrix=M.tolist(),root_distance_mm=quant(distance),root_normal_signed_distance_mm=quant(signed),sample_count=len(distance),crown_curves=int(mask.sum()),position_sha256=digest(p),radius_sha256=digest(r),materials=[m.name for m in d.materials if m])
    records.append(raw);data.append((name,N,mask,raw))
    del p,r
(out/"hair_intake.json").write_text(json.dumps(dict(source_sha256=expected,domains=records,scope="Unsigned sampled root distance; signed normal projection diagnostic only; not continuous collision"),indent=2))
assert sum(q["crown_curves"] for q in records)>0
# Controlled camera above front to expose the broad part. Same settings for A/B.
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=512;scene.render.resolution_y=640;scene.render.image_settings.file_format="PNG"
cam=scene.camera;assert cam;cam.data.type="ORTHO";cam.data.ortho_scale=.29
target=Vector((0,-.04,1.56));cam.location=target+Vector((.15,-.95,.28)).normalized()*.9;cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
def render(name):
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True);assert (out/(name+".png")).stat().st_size>0
render("crown_before")
changes=[]
for name,N,mask,record in data:
    ob=bpy.data.objects[name];d=ob.data;p=get_positions(d);r=get_radius(d);assert digest(p)==record["position_sha256"] and digest(r)==record["radius_sha256"]
    # Arc-length-based taper within first 25 mm of each selected crown strand.
    pp=p.reshape(-1,N,3);rr=r.reshape(-1,N);new=rr.copy();changed=0;max_gain=1.;max_radius_delta=0.
    for start in range(0,len(mask),512):
        ii=np.flatnonzero(mask[start:start+512])+start
        if not len(ii):continue
        q=pp[ii]; world_segments=np.diff(q,axis=1)@np.asarray(ob.matrix_world)[:3,:3].T; arc=np.c_[np.zeros(len(ii)),np.cumsum(np.linalg.norm(world_segments,axis=2),axis=1)]
        t=np.clip(arc/.025,0,1);gain=1+.2*(1-t*t*(3-2*t))
        new[ii]=(rr[ii]*gain).astype(np.float32)
        assert np.array_equal(new[ii][arc>=.025],rr[ii][arc>=.025])
        changed+=int(np.count_nonzero(new[ii]!=rr[ii]))
        max_gain=max(max_gain,float(gain.max()));max_radius_delta=max(max_radius_delta,float((new[ii]-rr[ii]).max(initial=0)))
    assert np.array_equal(new[~mask],rr[~mask])
    d.attributes["radius"].data.foreach_set("value",new.ravel());d.update_tag()
    check=get_radius(d);assert np.array_equal(check,new.ravel())
    changes.append(dict(name=name,modified_radius_points=changed,maximum_gain=max_gain,max_radius_delta_local_units=max_radius_delta,object_transform_unchanged=np.array_equal(np.asarray(ob.matrix_world),np.asarray(record["world_matrix"])),position_sha256_unchanged=digest(get_positions(d))==record["position_sha256"],unselected_curves_unchanged=True,tail_radius_unchanged=True,radius_after_sha256=digest(check)))
    del p,r,pp,rr,new,check
bpy.context.view_layer.update()
render("crown_trial")
for name,a in base.items():
    b=capture(name);assert np.array_equal(a[0],b[0]) and np.array_equal(a[1],b[1]),name
assert all(q["position_sha256_unchanged"] and q["object_transform_unchanged"] for q in changes) and rig()==r0 and images()==im0 and sha(src)==expected
(out/"hair_trial.json").write_text(json.dumps(dict(status="TECHNICAL_GATES_PASS_VISUAL_REVIEW_REQUIRED",source_sha256=expected,changes=changes,geometry_unchanged=True,rig_unchanged=True,packed_images_unchanged=True,source_unchanged=True,render=dict(resolution=[512,640],samples=16,ortho_scale=.29),operation="Crown-only radius gain up to 20%, taper over first 25mm arc, no movement of strands",limitations=["Radius change may affect strand-surface collision; no continuous clearance validation","No candidate saved; no identity or hair acceptance","Root coverage geometry and parting design still unresolved"],goal_achieved=False),indent=2))
