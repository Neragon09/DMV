"""H06-A: editable bilateral gaze prototype. Preserve armature, neutral geometry and all other actor objects. No production promotion."""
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
tests=[]
for val in (0,-1,1,0):
    tests.append(qa(val))
    (out/"gaze_test_progress.json").write_text(json.dumps(tests,indent=2))
# Save neutral candidate to disposable local runner file; reopen and retest actual control.
candidate=out.parent/"DMV_HEAD_GAZE_PROTOTYPE.blend"
assert not candidate.exists();bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True,copy=True)
candidate_sha=sha(candidate);candidate_bytes=candidate.stat().st_size
bpy.ops.wm.open_mainfile(filepath=str(candidate),use_scripts=False)
reopened=[qa(val) for val in (0,-1,1,0)]
(out/"gaze_qa.json").write_text(json.dumps(dict(status="FUNCTIONAL_PROTOTYPE_NEUTRAL_ROUNDTRIP_PASS_NOT_APPROVED",source_sha256=expected,disposable_candidate_sha256=candidate_sha,disposable_candidate_bytes=candidate_bytes,source_unchanged=True,pivot_fits=fits,initial_tests=tests,reopen_tests=reopened,limitations=["Estimated pivot; ±5 degree endpoints only","Intermediate linear shape key blend not exact rigid rotation","No continuous eye-lid/cornea collision QA or dynamic head pose test","Not final facial rig or appearance approval","Disposable .blend not uploaded; source recipe retained"]),indent=2))
# Same close-up camera, neutral and endpoint render; no production save after diagnostic render.
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.cycles.seed=0;scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=640;scene.render.resolution_y=426;scene.render.image_settings.file_format="PNG"
cam=scene.camera;cam.data.type="ORTHO";cam.data.ortho_scale=.15;target=Vector((0,-.115,1.525));cam.location=target+Vector((0,-.8,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
for label,val in [("gaze_neutral",0),("gaze_positive",1),("gaze_negative",-1)]:
    set_gaze(val);scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True);assert (out/(label+".png")).stat().st_size>0
set_gaze(0);assert sha(src)==expected
(out/"render_receipt.json").write_text(json.dumps(dict(status="RENDERED",views=["gaze_neutral","gaze_positive","gaze_negative"],samples=12,source_unchanged=True),indent=2))
