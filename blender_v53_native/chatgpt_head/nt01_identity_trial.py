"""NT-01 neutral eyelid geometry A/B trial on editable CSG head shape key. No source save.
Usage: blender --background --factory-startup --disable-autoexec study.blend
  --python-exit-code 17 --python nt01_neutral_review.py -- PRIVATE_OUTPUT_DIR
Render only untextured head diagnostics from the existing released baseline. No source photo is needed or exported here.
"""
import bpy,sys,pathlib,hashlib,json,math,numpy as np
from mathutils import Vector, Quaternion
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
        return dict(vertices=len(v),triangles=len(f)//3,world_sha256=digest(v),triangle_sha256=digest(f))
    finally:ev.to_mesh_clear()
def rig():
    o=bpy.data.objects["Armature"]
    return hashlib.sha256(json.dumps(dict(world=[list(r) for r in o.matrix_world],bones=[(b.name,[list(r) for r in b.matrix_local]) for b in o.data.bones],pose=[(b.name,[list(r) for r in b.matrix_basis]) for b in o.pose.bones]),sort_keys=True).encode()).hexdigest()
names=["Body","DMV_CSG_Head_v289","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"]
base={n:capture(n) for n in names};r0=rig()
assert base["Body"]["world_sha256"]=="975df28d35dd058928e586ea184f17d80b6a42fc211b282ec0b4e4707f46d7b2"
scene=bpy.context.scene
cam=scene.camera;assert cam
def cam_info():
    return dict(type=cam.data.type,world_matrix=[list(row) for row in cam.matrix_world],lens_mm=cam.data.lens,sensor_width_mm=cam.data.sensor_width,sensor_height_mm=cam.data.sensor_height,sensor_fit=cam.data.sensor_fit,ortho_scale=cam.data.ortho_scale,shift=[cam.data.shift_x,cam.data.shift_y],resolution=[scene.render.resolution_x,scene.render.resolution_y])
original_camera=cam_info()
hair_names=["DMV_Explicit_origin1_veil_v772","DMV_Explicit_left_sweep_v772","DMV_Explicit_posterior_v772"]
# Inventory the actual scene before visibility changes. Do not hide eyebrows or lashes.
inventory=[dict(name=o.name,type=o.type,hide_render=bool(o.hide_render)) for o in scene.objects if o.type in ("CURVES","CURVE","HAIR") or "hair" in o.name.lower()]
report=dict(status="IN_PROGRESS_NOT_IDENTITY_APPROVAL",source_sha256=expected,reference_sha256="43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab",original_camera=original_camera,hair_inventory=inventory,base_geometry=base,views=[],reference_angle="NOT_CALIBRATED",nt01="NOT_CHECKED",limitations=["Camera hypotheses are not measured photo pose or exact calibration.","All-clay cornea opacity can obscure eyelids; paired cornea-hidden diagnostics are not anatomy changes or acceptance evidence.","No identity claim from mesh hashes."])
def receipt():
    (out/"nt01_receipt.json").write_text(json.dumps(report,indent=2))
receipt()
assert all(n in scene.objects and scene.objects[n].type=="CURVES" and not scene.objects[n].hide_render for n in hair_names)
visibility={n:scene.objects[n].hide_render for n in hair_names}
for n in hair_names:scene.objects[n].hide_render=True
bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0
report["hidden_groom_objects"]=hair_names
report["other_render_visible_curve_or_hair_candidates"]=[q for q in inventory if not q["hide_render"] and q["name"] not in hair_names]
receipt()
# Neutral geometry-only views, not reference-camera reconstruction.
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_x=640;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
scene.render.use_compositing=False;scene.render.use_sequencer=False;scene.render.film_transparent=True
cam.data.type="ORTHO";cam.data.ortho_scale=.36;cam.data.shift_x=0;cam.data.shift_y=0
target=Vector((0,-.045,1.525))
clay=bpy.data.materials.new("DMV_NT01_CLAY_DIAGNOSTIC");clay.use_nodes=True
p=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
p.inputs["Base Color"].default_value=(.42,.42,.42,1);p.inputs["Roughness"].default_value=.65
# Controlled lighting, to separate actual contours from washed-out previous renders.
# All modifications are in memory only. No source save.
light_visibility={o.name:bool(o.hide_render) for o in scene.objects if o.type=="LIGHT"}
for n in light_visibility:scene.objects[n].hide_render=True
old_world=scene.world
world=bpy.data.worlds.new("NT01_Diagnostic_World");world.use_nodes=True
bg=world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.18,.18,.18,1);bg.inputs["Strength"].default_value=.35
scene.world=world
new_lights=[]
for name,offset,energy,size in [("key",(-.5,-.7,.5),45,.45),("fill",(.5,-.5,.15),15,.6),("rim",(.1,.4,.45),30,.4)]:
    data=bpy.data.lights.new("NT01_"+name,"AREA");data.energy=energy;data.shape="DISK";data.size=size
    ob=bpy.data.objects.new("NT01_"+name,data);scene.collection.objects.link(ob)
    ob.location=target+Vector(offset);ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
    new_lights.append(ob)
scene.view_settings.exposure=0
scene.view_settings.gamma=1
report["lighting"]=dict(mode="controlled clay",world_strength=.35,area_lights=[dict(name=o.name,energy=o.data.energy,size=o.data.size,location=list(o.location)) for o in new_lights])
cornea_names=["DMV_Cornea_Left_v288","DMV_Cornea_Right_v288"]
cornea_visibility={n:scene.objects[n].hide_render for n in cornea_names}
layer=bpy.context.view_layer;old_override=layer.material_override;layer.material_override=clay
# Trial on the upstream CSG head, not evaluated Body indices. This avoids
# assuming vertex IDs survive a posed Boolean. Pose validation remains NT-02.
from mathutils.bvhtree import BVHTree
def arrays(name):
    ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        m.calc_loop_triangles();co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
        M=np.asarray(ev.matrix_world);v=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
        return v,f.reshape(-1,3)
    finally:ev.to_mesh_clear()
def tree(p,f):return BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0)
def smooth(a,lo,hi):
    q=np.clip((a-lo)/(hi-lo),0,1);return q*q*(3-2*q)
def ray_y(t,x,z):
    loc,_,_,_=t.ray_cast(Vector((float(x),-.35,float(z))),Vector((0,1,0)),.7)
    return None if loc is None else float(loc.y)
bp,bf=arrays("Body");hp,hf=arrays("DMV_CSG_Head_v289")
eye_names=["Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288"]
eye_arrays={n:arrays(n) for n in eye_names}
eye=bpy.data.objects["Eyes_v288"];ep,ef=eye_arrays[eye.name]
assert len(ep)==len(eye.data.vertices)
sclera_slots={i for i,m in enumerate(eye.material_slots) if "sclera" in m.name.lower()}
assert sclera_slots
sclera_ids=np.unique([k for p in eye.data.polygons if p.material_index in sclera_slots for k in p.vertices])
centers={}
for side in (-1,1):
    pts=ep[sclera_ids[ep[sclera_ids,0]*side>0]].astype(float);assert len(pts)>30
    mean=pts.mean(0);q=pts-mean
    fit=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],np.sum(q*q,axis=1),rcond=None)[0]
    c=mean+fit[:3];radius=float(np.median(np.linalg.norm(pts-c,axis=1)))
    assert .008<radius<.020
    centers[side]=c
bt=tree(bp,bf);et=tree(ep,ef)
rims={}
for side,c in centers.items():
    cols=[]
    for xx in np.linspace(c[0]-.014,c[0]+.014,41):
        visible=[]
        for zz in np.linspace(c[2]-.012,c[2]+.012,97):
            by=ray_y(bt,xx,zz);ey=ray_y(et,xx,zz)
            if ey is not None and (by is None or ey<by-.00005):visible.append(float(zz))
        if len(visible)>=4:cols.append((float(xx),min(visible),max(visible)))
    assert len(cols)>=5,(side,len(cols))
    rims[side]=np.asarray(cols)
report["baseline_aperture_columns"]={str(s):a.tolist() for s,a in rims.items()}
report["trial_scope"]="Neutral only. Camera hypotheses and sculpt amplitudes are experimental, not measured anatomy. No likeness approval or pose certification. Lashes must be checked/synchronized before selecting a candidate."
def field(p):
    x,y,z=p.astype(float).T;d=np.zeros_like(p,dtype=float)
    for side,c in centers.items():
        arr=rims[side];x0,x1=arr[0,0],arr[-1,0]
        u=(x-x0)/(x1-x0)
        lo=np.interp(x,arr[:,0],arr[:,1]);hi=np.interp(x,arr[:,0],arr[:,2]);mid=(lo+hi)/2
        # Continuous, broad skin falloff, fixed canthi, no hard per-vertex ray discontinuity.
        lateral=smooth(u,0,.25)*(1-smooth(u,.75,1))
        blend=smooth(z,mid-.0018,mid+.0018)
        upper=np.exp(-.5*((z-hi)/.0045)**2)*blend
        lower=np.exp(-.5*((z-lo)/.0045)**2)*(1-blend)
        front=smooth(c[1]-y,-.003,.006)
        vertical=1-smooth(abs(z-c[2]),.012,.017)
        d[:,2]+=lateral*front*vertical*(.75*upper-.25*lower)
    d[(z<=1.39)|(z>=1.645)]=0
    d[abs(d[:,2])<1e-6]=0
    return d
head=bpy.data.objects["DMV_CSG_Head_v289"];assert head.data.shape_keys and head.data.shape_keys.use_relative

key=None
def raw(k):
    a=np.empty(len(k.data)*3,np.float32);k.data.foreach_get("co",a);return a.reshape(-1,3).astype(float)
mix=head.shape_key_add(name="NT01_TEMP_MIX",from_mix=True);mix.value=0
raw_mix=raw(mix);head.shape_key_remove(mix);bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base
# Find the last topology-preserving modifier prefix. Do not assume evaluated
# CSG indices correspond to raw shape-key indices after subdivision/remesh.
def connectivity(m):
    a=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",a)
    b=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("loop_total",b)
    return len(m.vertices),digest(a),digest(b)
raw_conn=connectivity(head.data);mods=list(head.modifiers);flags=[m.show_viewport for m in mods]
prefix=None;prefix_rows=[]
try:
    for k in range(len(mods)+1):
        for j,m in enumerate(mods):m.show_viewport=bool(flags[j] and j<k)
        bpy.context.view_layer.update()
        ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
        try:
            conn=connectivity(mesh);same=conn==raw_conn
            prefix_rows.append(dict(prefix=k,modifier=mods[k-1].name if k else None,vertices=len(mesh.vertices),same_raw_connectivity=same))
            if not same:break
            co=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get("co",co)
            M=np.asarray(ev.matrix_world);prefix=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        finally:ev.to_mesh_clear()
finally:
    for m,flag in zip(mods,flags):m.show_viewport=flag
    bpy.context.view_layer.update()
report["modifier_prefix"]=prefix_rows;receipt()
assert prefix is not None and len(prefix)==len(raw_mix)
assert {n:capture(n) for n in names}==base and rig()==r0
world_field=field(prefix);active=np.linalg.norm(world_field,axis=1)>0
assert active.sum()>30
near=(prefix[:,2]>1.49)&(prefix[:,2]<1.60)
X=np.c_[raw_mix,np.ones(len(raw_mix))]
coef=np.linalg.lstsq(X[near],prefix[near].astype(float),rcond=None)[0]
pred=X@coef;mapping_error=float(np.linalg.norm(pred[active]-prefix[active],axis=1).max())
report["upstream_mapping"]=dict(active_vertices=int(active.sum()),max_active_error_mm=mapping_error*1000,head_modifiers=[m.type for m in mods],raw_vertices=len(raw_mix),full_evaluated_vertices=len(hp),method="verified raw polygon connectivity before first topology-changing modifier")
receipt()
assert mapping_error<.00005,"CSG raw/prefix mapping not verified"
local_field=world_field@np.linalg.inv(coef[:3,:])
basis=raw(head.data.shape_keys.key_blocks[0])
# Body affected area envelope is deliberately broader than CSG field; exact neck/body/crown frozen.
def envelope(p):
    x,y,z=p.T;roi=np.zeros(len(p),bool)
    for side,c in centers.items():roi|=(abs(x-c[0])<.023)&(abs(z-c[2])<.024)&(y<c[1]+.012)
    return roi&(z>1.39)&(z<1.645)
roi=envelope(bp);csg_roi=envelope(hp)
x,y,z=bp.T
fixed=(z<=1.39)|(z>=1.645)
eye_tri=np.concatenate([p for p,f in eye_arrays.values()])
lo=eye_tri.min(0)-.012;hi=eye_tri.max(0)+.012
tri=bp[bf];mask=np.all(tri.max(1)>=lo,axis=1)&np.all(tri.min(1)<=hi,axis=1)
tri_ids=np.flatnonzero(mask);sel=bf[mask];ids,inv=np.unique(sel,return_inverse=True);lf=inv.reshape(-1,3)
eye_trees={n:tree(*eye_arrays[n]) for n in eye_names}
def contact(p):
    t=tree(p[ids],lf)
    return {n:{(int(tri_ids[i]),int(j)) for i,j in t.overlap(et)} for n,et in eye_trees.items()}
def self_pairs(p):
    t=tree(p[ids],lf)
    return {(min(i,j),max(i,j)) for i,j in t.overlap(t) if i!=j and not np.intersect1d(lf[i],lf[j]).size}
base_contact=contact(bp);base_self=self_pairs(bp)
report["trials"]=[]
def render(label,angle,pitch,roll,distance):
    a,b=math.radians(angle),math.radians(pitch)
    cam.data.type="PERSP" if distance else "ORTHO"
    cam.data.sensor_fit="VERTICAL";cam.data.sensor_height=24
    if distance:cam.data.lens=24*distance/.36
    cam.location=target+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*(distance or .9)
    cam.rotation_euler=((target-cam.location).to_track_quat("-Z","Y")@Quaternion((0,0,1),math.radians(roll))).to_euler()
    bpy.context.view_layer.update()
    path=out/(label+".png");scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size>0
    report["views"].append(dict(label=label,sha256=sha(path),bytes=path.stat().st_size,camera=cam_info()))
    receipt()
def aperture(p,f):
    t=tree(p,f);result={}
    for side,c in centers.items():
        cols=rims[side];counts=[]
        for xx in cols[:,0]:
            vis=[]
            for zz in np.linspace(c[2]-.012,c[2]+.012,97):
                by=ray_y(t,xx,zz);ey=ray_y(et,xx,zz)
                if ey is not None and (by is None or ey<by-.00005):vis.append(float(zz))
            counts.append(len(vis))
        result[str(side)]=sum(counts)
    return result
base_aperture=aperture(bp,bf);report["baseline_visible_ray_samples"]=base_aperture;receipt()
try:
    render("baseline_front",0,0,0,0)
    render("baseline_match_a",10,0,8,.9)
    for mm in (.5,1.,1.5):
        key=head.shape_key_add(name="DMV_NT01_Eyelid_Open_Trial",from_mix=False)
        key.relative_key=head.data.shape_keys.key_blocks[0]
        key.data.foreach_set("co",(basis+local_field*(mm/1000)).astype(np.float32).ravel())
        key.value=1.;head.data.update();bpy.context.view_layer.update()
        p,f=arrays("Body");hh,hft=arrays(head.name)
        row=dict(amplitude_parameter_mm=mm,topology_same=bool(np.array_equal(f,bf)),csg_topology_same=bool(np.array_equal(hft,hf)),body_vertices=len(p))
        if row["topology_same"] and row["csg_topology_same"] and p.shape==bp.shape:
            d=np.linalg.norm(p-bp,axis=1);hd=hh-hp
            raw_error=float(np.linalg.norm((raw(key)-basis)@coef[:3,:]-world_field*(mm/1000),axis=1).max())
            csg_d=np.linalg.norm(hd,axis=1);csg_outside=float(csg_d[~csg_roi].max(initial=0))
            cs=np.any((csg_d>1e-8)[hf],axis=1);ca=hp[hf[cs]].astype(float);cb=hh[hf[cs]].astype(float)
            cn0=np.cross(ca[:,1]-ca[:,0],ca[:,2]-ca[:,0]);cn1=np.cross(cb[:,1]-cb[:,0],cb[:,2]-cb[:,0])
            csg_flips=int((np.einsum("ij,ij->i",cn0,cn1)<=0).sum());csg_deg=int((np.linalg.norm(cn1,axis=1)<1e-14).sum())
            affected=np.any((d>1e-8)[bf],axis=1);a=bp[bf[affected]].astype(float);b=p[bf[affected]].astype(float)
            n0=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);n1=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
            flips=int((np.einsum("ij,ij->i",n0,n1)<=0).sum());deg=int((np.linalg.norm(n1,axis=1)<1e-14).sum())
            cc=contact(p);new={n:len(cc[n]-base_contact[n]) for n in eye_names};new_self=len(self_pairs(p)-base_self)
            other=all(capture(n)==base[n] for n in names[2:])
            vis=aperture(p,f)
            row.update(raw_key_writeback_error_mm=raw_error*1000,csg_outside_roi_mm=csg_outside*1000,csg_normal_flips=csg_flips,csg_degenerate=csg_deg,normal_flips=flips,degenerate=deg,new_eye_pairs=new,new_local_nonadjacent_self_pairs=new_self,
                max_delta_mm=float(d.max()*1000),frozen_max_mm=float(d[fixed].max(initial=0)*1000),outside_roi_max_mm=float(d[~roi].max(initial=0)*1000),
                other_actor_meshes_unchanged=other,rig_unchanged=rig()==r0,visible_ray_samples=vis)
            row["technical_gate"]=bool(raw_error<3e-7 and csg_outside<=3e-6 and csg_flips==0 and csg_deg==0 and flips==0 and deg==0 and not any(new.values()) and new_self==0 and d[fixed].max(initial=0)<=3e-6 and d[~roi].max(initial=0)<=3e-6 and other and rig()==r0 and d.max()>.00005 and all(vis[k]>base_aperture[k] for k in vis))
        else:row["technical_gate"]=False
        report["trials"].append(row);receipt()
        if row["technical_gate"]:
            label="trial_"+str(mm).replace(".","p")
            render(label+"_front",0,0,0,0)
            render(label+"_match_a",10,0,8,.9)
        head.shape_key_remove(key);key=None;head.data.update();bpy.context.view_layer.update()
        row["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
        receipt();assert row["neutral_restored"]
finally:
    if key is not None:head.shape_key_remove(key)
    layer.material_override=old_override
    for n,val in cornea_visibility.items():scene.objects[n].hide_render=val
    for n,val in light_visibility.items():scene.objects[n].hide_render=val
    for ob in new_lights:bpy.data.objects.remove(ob,do_unlink=True)
    scene.world=old_world
    for n,val in visibility.items():scene.objects[n].hide_render=val
    bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0 and sha(src)==expected
report.update(status="NEUTRAL_EYELID_TRIAL_COMPLETE_REVIEW_PENDING",source_unchanged=True,geometry_restored=True,rig_unchanged=True,visibility_restored=True,source_saved=False,nt01="NOT_PASSED",passing_trials=sum(bool(r["technical_gate"]) for r in report["trials"]))
receipt()
