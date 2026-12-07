"""H06-B: evaluate gaze under head rotation and sampled surface contact. No promotion."""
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
results=[];passed=True
try:
    for angle in (0,15,-15):
        set_pose(angle);neutral=actor();neutral_contact=contacts(neutral)
        transport={};fits=[]
        for name in eye_names:
            a=base[name][0];b,f=neutral[name];assert np.array_equal(f,base[name][1])
            for s,idx,R0,t0 in models[name][3]:
                R,t,err=fit_transport(a[idx],b[idx]);motion=float(np.linalg.norm(a[idx]-b[idx],axis=1).max())
                transport[(name,s)]=(R,t)
                fits.append(dict(object=name,side=s,rigid_fit_max_error_mm=err*1000,pose_motion_max_mm=motion*1000))
                passed &= err<.00008 and (angle==0 or motion>.001)
        pose_rig=rig()
        for value in (-1,-.5,0,.5,1):
            set_gaze(value);p=actor();cc=contacts(p);eye_rows=[]
            for name in eye_names:
                q,tri=p[name];a,ft=neutral[name];same=np.array_equal(tri,ft)
                # Linear endpoint interpolation is the actual shape-key implementation.
                target=base[name][0].astype(np.float64)*(1-abs(value))+expected_points(name,5 if value>=0 else -5)*abs(value)
                for s,idx,R0,t0 in models[name][3]:
                    R,t=transport[(name,s)];target[idx]=target[idx]@R+t
                err=float(np.linalg.norm(q-target,axis=1).max());motion=float(np.linalg.norm(q-a,axis=1).max())
                eye_rows.append(dict(object=name,topology_same=bool(same),max_transport_error_mm=err*1000,max_gaze_motion_mm=motion*1000,baseline_surface_overlap_pairs=len(neutral_contact[name]),current_surface_overlap_pairs=len(cc[name]),new_overlap_pairs=len(cc[name]-neutral_contact[name]),removed_overlap_pairs=len(neutral_contact[name]-cc[name])))
                passed &= bool(same and err<.00008 and (motion>.00005 if value else motion<.000003))
            untouched=all(np.array_equal(p[n][0],neutral[n][0]) and np.array_equal(p[n][1],neutral[n][1]) for n in names if n not in eye_names)
            passed &= untouched and rig()==pose_rig
            results.append(dict(head_local_y_rotation_deg=angle,gaze=value,neutral_pose_transport=fits,eyes=eye_rows,other_actor_meshes_equal_to_same_pose_neutral=untouched,pose_rig_unchanged=rig()==pose_rig))
            (out/"pose_contact_progress.json").write_text(json.dumps(results,indent=2))
finally:
    head_bone.matrix_basis=orig;bpy.context.view_layer.update();set_gaze(0)
restored=all(np.array_equal(a,b) for n in names for a,b in zip(base[n],capture(n)))
assert restored and rig()==r0 and images()==im0 and sha(src)==expected
(out/"gaze_pose_contact_qa.json").write_text(json.dumps(dict(status="TRANSPORT_GATES_PASS_CONTACT_REVIEW_REQUIRED" if passed else "TRANSPORT_GATES_FAIL",source_sha256=expected,tests=results,source_unchanged=True,neutral_restored_exact=True,transport_gates_pass=bool(passed),scope="15 discrete pose/control combinations. BVH surface overlap pairs are diagnostic, not strict intersection depth, penetration volume, or continuous collision. Existing eye/socket contact can be intentional. No production save or promotion."),indent=2))
assert passed,"Pose transport gate failed; inspect report"
