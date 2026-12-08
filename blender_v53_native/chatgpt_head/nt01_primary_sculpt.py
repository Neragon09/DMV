"""PS01 reversible primary-form lower face trial from immutable v791. No source save.
Usage: blender --background --factory-startup --disable-autoexec study.blend
  --python-exit-code 17 --python nt01_neutral_review.py -- PRIVATE_OUTPUT_DIR
Render only untextured head diagnostics from the existing released baseline. No source photo is needed or exported here.
"""
import bpy,sys,pathlib,hashlib,json,math,numpy as np
from mathutils import Vector, Quaternion, Matrix
args=sys.argv[sys.argv.index("--")+1:];assert len(args)==2,"output dir and previously passing R8 amplitude required"
out=pathlib.Path(args[0]);out.mkdir(parents=True,exist_ok=True)
selected=float(args[1]);assert selected==2.0
sys.path.insert(0,str(pathlib.Path(__file__).parent))
# Primary form trials; no local eyelid or lash modification.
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
centers={};radii={}
for side in (-1,1):
    pts=ep[sclera_ids[ep[sclera_ids,0]*side>0]].astype(float);assert len(pts)>30
    mean=pts.mean(0);q=pts-mean
    fit=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],np.sum(q*q,axis=1),rcond=None)[0]
    c=mean+fit[:3];radius=float(np.median(np.linalg.norm(pts-c,axis=1)))
    assert .008<radius<.020
    centers[side]=c;radii[side]=radius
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
report["primary_scope"]="PS09 reproduce selected PS06-A with hybrid exact neutral mesh copies and build separate editable frozen-neutral sculpt scene. No production rig or likeness approval."
report["prior_review"]={"run":48009181975,"passing_trials":2,"views_verified":21,"oral_inventory":"UNRESOLVED_NO_NAMED_MESHES_OR_MATERIALS","visual":"2mm jaw taper retained as working hypothesis, not approved"}
eye_y=float(np.mean([c[1] for c in centers.values()]))
def smoother(a,lo,hi):
    t=np.clip((a-lo)/(hi-lo),0,1);return t*t*t*(10+t*(-15+6*t))
def field(p,mm):
    x,y,z=p.astype(float).T
    anchor=min(float(c[2]) for c in centers.values())-.012
    neck=smoother(z,1.39,1.44)
    upper=1-smoother(z,anchor-.014,anchor)
    depth=1-smoother(y,eye_y-.020,eye_y+.040)
    d=np.zeros_like(p,dtype=float)
    compression=.08*np.maximum(anchor-z,0)*neck*upper*depth
    # Retain broad lower-face change while independently tapering the jaw.
    vertical=smoother(z,1.405,1.443)*(1-smoother(z,1.451,min(anchor,1.510)))
    lateral=smoother(abs(x),.018,.050)
    d[:,0]=-.002*np.clip(x/.055,-1,1)*vertical*lateral*depth
    if mm in (2.0,4.0):
        # Smoothly reduce compression of central lip/nasolabial region.
        # Coordinates are exploratory, not certified semantic landmarks.
        oral=(1-smoother(abs(x),.014,.038))*smoother(z,1.445,1.475)
        compression*=1-.55*oral
    d[:,2]=compression
    if mm==4.0:
        # Broad cheek volume, not a localized feature edit. Keep eye and central
        # nose/lip regions outside this additional field, fade toward ear.
        band=smoother(z,anchor-.064,anchor-.038)*(1-smoother(z,anchor-.018,anchor))
        cheek=smoother(abs(x),.022,.041)*(1-smoother(abs(x),.056,.072))
        front=1-smoother(y,eye_y-.015,eye_y+.024)
        w=band*cheek*front
        d[:,0]+=.002*np.sign(x)*w
        d[:,1]-=.001*w
    d[(z<=1.39)|(z>=anchor)]=0
    d[np.linalg.norm(d,axis=1)<1e-6]=0
    return d
# R5 upstream Shape Keys changed evaluated triangle topology at all amplitudes.
# R6: append a disposable neutral-only GN offset to the actual evaluated Body.
# No saved rig or posed mapping: index use is permitted only with exact baseline
# verification in this one neutral diagnostic. Remove all helper data afterwards.
body=bpy.data.objects["Body"]
assert np.allclose(np.asarray(body.matrix_world),np.eye(4),atol=1e-7)
def polygon_snapshot():
    ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        loop=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",loop)
        sizes=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("loop_total",sizes)
        poly=np.empty(len(m.loop_triangles),np.int32);m.loop_triangles.foreach_get("polygon_index",poly)
        tri=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",tri)
        return loop,sizes,poly,tri.reshape(-1,3)
    finally:ev.to_mesh_clear()
bl,bs,bpi,btri=polygon_snapshot();assert np.array_equal(btri,bf)
report["baseline_polygon_inventory"]=dict(polygons=len(bs),triangles=int((bs==3).sum()),quads=int((bs==4).sum()),ngons=int((bs>4).sum()),modifier_stack=[dict(name=m.name,type=m.type) for m in body.modifiers])
# Single modifier and helper for all trials. Offsets are evaluated natively.
data=bpy.data.meshes.new("NT01_TEMP_Field");data.vertices.add(len(bp))
attr=data.attributes.new("NT01_Offset","FLOAT_VECTOR","POINT");data.update()
helper=bpy.data.objects.new(data.name,data);scene.collection.objects.link(helper);helper.hide_render=True;helper.display_type="WIRE"
ng=bpy.data.node_groups.new("NT01_TEMP_Neutral_Only","GeometryNodeTree")
ng.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
ng.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
n,l=ng.nodes,ng.links;gi=n.new("NodeGroupInput");go=n.new("NodeGroupOutput")
info=n.new("GeometryNodeObjectInfo");info.inputs["Object"].default_value=helper;info.inputs["As Instance"].default_value=False
na=n.new("GeometryNodeInputNamedAttribute");na.data_type="FLOAT_VECTOR";na.inputs["Name"].default_value="NT01_Offset"
idx=n.new("GeometryNodeInputIndex");sample=n.new("GeometryNodeSampleIndex");sample.data_type="FLOAT_VECTOR";sample.domain="POINT";sample.clamp=False
l.new(info.outputs["Geometry"],sample.inputs["Geometry"]);l.new(na.outputs["Attribute"],sample.inputs["Value"]);l.new(idx.outputs["Index"],sample.inputs["Index"])
pos=n.new("GeometryNodeSetPosition");l.new(gi.outputs["Geometry"],pos.inputs["Geometry"]);l.new(sample.outputs["Value"],pos.inputs["Offset"]);l.new(pos.outputs["Geometry"],go.inputs["Geometry"])
mod=body.modifiers.new("NT01_TEMP_Neutral_Only","NODES");mod.node_group=ng
def set_delta(delta):
    data.attributes["NT01_Offset"].data.foreach_set("vector",delta.astype(np.float32).ravel())
    data.update();helper.update_tag();body.update_tag();bpy.context.view_layer.update()
set_delta(np.zeros_like(bp));assert {n:capture(n) for n in names}==base and rig()==r0
report["method"]="Primary lower-face form exploratory post-Boolean neutral sculpt, exact topology, local self/contact QA, fixed outside ROI. No save or pose use."
receipt()
# Body affected area envelope is deliberately broader than CSG field; exact neck/body/crown frozen.
def envelope(p):
    x,y,z=p.T
    return (z>1.39)&(z<min(float(c[2]) for c in centers.values())-.012)&(y<eye_y+.040)
roi=envelope(bp);csg_roi=envelope(hp)
x,y,z=bp.T
fixed=~roi
eye_tri=np.concatenate([p for p,f in eye_arrays.values()])
lo=eye_tri.min(0)-.012;hi=eye_tri.max(0)+.012
tri=bp[bf];mask=(np.all(tri.max(1)>=lo,axis=1)&np.all(tri.min(1)<=hi,axis=1))|np.any(roi[bf],axis=1)
tri_ids=np.flatnonzero(mask);sel=bf[mask];ids,inv=np.unique(sel,return_inverse=True);lf=inv.reshape(-1,3)
eye_trees={n:tree(*eye_arrays[n]) for n in eye_names}
def contact(p):
    t=tree(p[ids],lf)
    return {n:{(int(tri_ids[i]),int(j)) for i,j in t.overlap(et)} for n,et in eye_trees.items()}
def self_pairs(p):
    t=tree(p[ids],lf)
    return {(min(i,j),max(i,j)) for i,j in t.overlap(t) if i!=j and not np.intersect1d(lf[i],lf[j]).size}
base_contact=contact(bp);base_self=self_pairs(bp)
# Inventory oral actors by explicit names; lack of a separate matching mesh
# is an unresolved evidence gap, never proof of oral safety.
oral_names=[o.name for o in scene.objects if o.type=="MESH" and any(k in o.name.lower() for k in ("teeth","tooth","tongue","gum","dent","oral","mouth")) and o.name not in names]
oral_trees={n:tree(*arrays(n)) for n in oral_names}
oral_baseline={n:capture(n) for n in oral_names}
def oral_contact(p):
    t=tree(p[ids],lf)
    return {n:set(t.overlap(q)) for n,q in oral_trees.items()}
oral_base=oral_contact(bp)
report["oral_inventory"]={"named_meshes":oral_names,"scope":"name-based preliminary inventory; internal structures may be embedded or unnamed; not oral certification"}
# Inspect actual evaluated head-region material assignments, including embedded
# oral structures that cannot be found by object names. Counts are not proof
# of semantic correctness or complete internal anatomy.
def material_inventory(name):
    ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        mat=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("material_index",mat)
        co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
        M=np.asarray(ev.matrix_world);p=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        lower=np.array([any(1.39<p[i,2]<1.51 for i in poly.vertices) for poly in m.polygons],bool)
        return [{"slot":i,"name":slot.name,"all_polygons":int((mat==i).sum()),"lower_head_polygons":int(((mat==i)&lower).sum())} for i,slot in enumerate(m.materials) if slot is not None]
    finally:ev.to_mesh_clear()
report["oral_inventory"]["evaluated_materials"]={n:material_inventory(n) for n in ("Body","DMV_CSG_Head_v289")}
receipt()


report["trials"]=[]
# R7 recovered projection, pinned from actual receipt, not independent calibration.
uv_pose=Matrix(((.979474517908724,-.197637851905376,.03960995154883462,.03410968262936022),(.0754722481101956,.17737529875812208,-.981245098411024,-.642880282592844),(.1869053464528652,.9640940218073625,.18865075823499622,1.4845271322407056),(0,0,0,1)))
report["camera_provenance"]=dict(run=47995394345,receipt_artifact=16139510912,heldout_median_px=.08883924452682959,heldout_p95_px=11.249578199805063,scope="retained UV projection, not photo calibration")
def render(label,angle=0,pitch=0,roll=0,distance=0,uv=False):
    if uv:
        cam.data.type="PERSP";cam.data.sensor_fit="HORIZONTAL";cam.data.sensor_width=36
        cam.data.lens=49.971046447753906;cam.data.shift_x=.0027506656479090452;cam.data.shift_y=-.0022148399148136377
        cam.matrix_world=uv_pose;scene.render.resolution_x=612;scene.render.resolution_y=915
    else:
        a,b=math.radians(angle),math.radians(pitch)
        cam.data.type="PERSP" if distance else "ORTHO"
        cam.data.sensor_fit="VERTICAL";cam.data.sensor_height=24;cam.data.shift_x=0;cam.data.shift_y=0
        if distance:cam.data.lens=24*distance/.36
        cam.location=target+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*(distance or .9)
        cam.rotation_euler=((target-cam.location).to_track_quat("-Z","Y")@Quaternion((0,0,1),math.radians(roll))).to_euler()
        scene.render.resolution_x=640;scene.render.resolution_y=800
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    bpy.context.view_layer.update()
    path=out/(label+".png");scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size>0
    report["views"].append(dict(label=label,sha256=sha(path),bytes=path.stat().st_size,camera=cam_info()))
    receipt()
def face_crop(label):
    # Use the identical UV projection and render a pixel crop, not a new
    # perspective fit. Blender crop coordinates correspond to full image.
    old=(scene.render.use_border,scene.render.use_crop_to_border,scene.render.border_min_x,scene.render.border_max_x,scene.render.border_min_y,scene.render.border_max_y,scene.render.resolution_percentage)
    try:
        scene.render.use_border=True;scene.render.use_crop_to_border=True
        scene.render.border_min_x=.28;scene.render.border_max_x=.86
        scene.render.border_min_y=.49;scene.render.border_max_y=.99
        scene.render.resolution_percentage=200
        render(label,uv=True)
        report["views"][-1]["full_frame_crop_normalized"]=[.28,.86,.49,.99]
        report["views"][-1]["resolution_percentage"]=200;receipt()
    finally:
        (scene.render.use_border,scene.render.use_crop_to_border,scene.render.border_min_x,scene.render.border_max_x,scene.render.border_min_y,scene.render.border_max_y,scene.render.resolution_percentage)=old
def eye_detail(label):
    # Same orthographic camera, lighting and clay, with controlled cornea
    # visibility. These are anatomy diagnostics, not reference photographs.
    old_target=target.copy();old_scale=cam.data.ortho_scale
    old_samples=scene.cycles.samples
    saved={n:scene.objects[n].hide_render for n in cornea_names}
    try:
        target[:]=Vector((0,-.045,float(np.mean([c[2] for c in centers.values()]))))
        cam.data.ortho_scale=.13
        scene.cycles.samples=48
        for hidden in (False,True):
            for n in cornea_names:scene.objects[n].hide_render=hidden or saved[n]
            render(label+("_cornea_off" if hidden else "_cornea_on")+"_front")
            render(label+("_cornea_off" if hidden else "_cornea_on")+"_threequarter",45)
    finally:
        target[:]=old_target;cam.data.ortho_scale=old_scale
        scene.cycles.samples=old_samples
        for n,val in saved.items():scene.objects[n].hide_render=val
        bpy.context.view_layer.update()

def review_render(label,*args,**kwargs):
    render(label,*args,**kwargs)
    if label.endswith("_lash_sync_front"):eye_detail(label+"_detail")

def aperture(p,f,detail_key=None):
    t=tree(p,f);result={}
    for side,c in centers.items():
        cols=rims[side];counts=[];profile=[]
        for xx in cols[:,0]:
            vis=[]
            for zz in np.linspace(c[2]-.012,c[2]+.012,97):
                by=ray_y(t,xx,zz);ey=ray_y(et,xx,zz)
                if ey is not None and (by is None or ey<by-.00005):vis.append(float(zz))
            counts.append(len(vis))
            profile.append(dict(x_mm=float(xx*1000),samples=len(vis),lower_z_mm=min(vis)*1000 if vis else None,upper_z_mm=max(vis)*1000 if vis else None))
        result[str(side)]=sum(counts)
        if detail_key is not None:report.setdefault("aperture_profiles",{}).setdefault(detail_key,{})[str(side)]=profile
    return result
base_aperture=aperture(bp,bf,"baseline");report["baseline_visible_ray_samples"]=base_aperture;receipt()
# Build smooth candidate field on the actual evaluated surface.
# The eye-front mask is continuous in depth relative to the fitted globe.
# A second smooth falloff avoids moving rear eyelid/head surfaces.
# Fixed continuous front mask computed once. Graph propagation reduces abrupt
# attenuation gradients around risky triangles instead of creating isolated spikes.
probe=np.abs(field(bp,2.0))+np.abs(field(bp,4.0));probe[~roi]=0
front_weight=np.ones(len(bp))
active=(np.linalg.norm(probe,axis=1)>0)&roi
assert active.sum()>30
edges=np.unique(np.sort(np.concatenate([bf[:,[0,1]],bf[:,[1,2]],bf[:,[2,0]]]),axis=1),axis=0)
edges=edges[active[edges[:,0]]&active[edges[:,1]]]
ii=np.r_[edges[:,0],edges[:,1]];jj=np.r_[edges[:,1],edges[:,0]]
degree=np.bincount(ii,minlength=len(bp))
affected_ids=np.flatnonzero(np.any(active[bf],axis=1));af=bf[affected_ids]
q0=bp[af].astype(float);n0=np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0]);n0sq=np.einsum("ij,ij->i",n0,n0)
starts=np.r_[0,np.cumsum(bs)]
def attenuate(factors,vertices,hard=False):
    vertices=np.unique(vertices);vertices=vertices[active[vertices]]
    if not len(vertices):return False
    old=factors.copy()
    factors[vertices]*=0 if hard else .65
    # Conservative diffusion: factors can only decrease. Exact hard pins stay zero.
    for k in range(4):
        avg=np.bincount(ii,weights=factors[jj],minlength=len(bp))/np.maximum(degree,1)
        valid=active&(degree>0)
        factors[valid]=np.minimum(factors[valid],.55*factors[valid]+.45*avg[valid])
        limit=np.ones(len(bp));np.minimum.at(limit,ii,.65+.35*factors[jj]);factors[:]=np.minimum(factors,limit)
    return bool(np.any(old!=factors))
def form_profile(p):
    # Actual evaluated mesh samples only. Not measured human anatomy and
    # not a substitute for visual review. Record front-half cross-section
    # width and anterior depth at fixed world-space heights for comparison.
    anchor=min(float(c[2]) for c in centers.values())-.012
    rows=[]
    for z0 in np.linspace(1.425,anchor-.005,9):
        q=p[(np.abs(p[:,2]-z0)<.0015)&(p[:,1]<eye_y+.01)]
        rows.append(dict(z_mm=float(z0*1000),samples=int(len(q)),width_mm=float(np.ptp(q[:,0])*1000) if len(q) else None,front_y_mm=float(q[:,1].min()*1000) if len(q) else None))
    return rows
report["baseline_form_profile"]=form_profile(bp)
def assess(p,f):
    pl,ps,pi,pt=polygon_snapshot()
    same_poly=bool(np.array_equal(pl,bl) and np.array_equal(ps,bs))
    same_tri=bool(np.array_equal(f,bf))
    row=dict(topology_same=same_tri,polygon_connectivity_same=same_poly,body_vertices=len(p))
    if p.shape!=bp.shape or not same_poly:return row,None,True
    if not same_tri:
        # Same polygons, but Blender may choose another diagonal. Pin only
        # vertices of changed polygons, preserving the exact original triangles.
        changed=[]
        if len(pi)==len(bpi) and np.array_equal(pi,bpi):
            changed=np.unique(bpi[np.any(pt!=bf,axis=1)])
        else:
            # Do not infer triangle identity if polygon association differs.
            row["tessellation_mapping_unverified"]=True;return row,None,True
        row["changed_tessellation_polygons"]=len(changed)
        verts=np.concatenate([bl[starts[k]:starts[k+1]] for k in changed]) if len(changed) else np.array([],np.int32)
        return row,verts,True
    d=np.linalg.norm(p-bp,axis=1)
    q=p[af].astype(float);n1=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    dot=np.einsum("ij,ij->i",n0,n1)
    moved=np.any((d>1e-8)[af],axis=1)
    flips=moved&(dot<=0);deg=moved&(np.linalg.norm(n1,axis=1)<1e-14)
    weak=moved&(dot<=.15*n0sq)
    cc=contact(p);new={n:cc[n]-base_contact[n] for n in eye_names};sp=self_pairs(p)-base_self
    bad=[af[flips|deg|weak].ravel()]
    for pairs in new.values():
        if pairs:bad.append(bf[np.unique([i for i,j in pairs])].ravel())
    if sp:bad.append(sel[np.unique([k for pair in sp for k in pair])].ravel())
    other=all(capture(n)==base[n] for n in names[1:])
    row.update(normal_flips=int(flips.sum()),degenerate=int(deg.sum()),low_normal_margin=int(weak.sum()),new_eye_pairs={n:len(q) for n,q in new.items()},new_local_nonadjacent_self_pairs=len(sp),
        max_delta_mm=float(d.max()*1000),frozen_max_mm=float(d[fixed].max(initial=0)*1000),outside_roi_max_mm=float(d[~roi].max(initial=0)*1000),other_actor_meshes_unchanged=other,rig_unchanged=rig()==r0)
    oral_now=oral_contact(p)
    row["oral_new_pairs"]={n:len(oral_now[n]-oral_base[n]) for n in oral_names}
    row["oral_meshes_unchanged"]=all(capture(n)==oral_baseline[n] for n in oral_names)
    row["oral_inventory_status"]="NAMED_MESHES_SAMPLED" if oral_names else "UNRESOLVED_NO_NAMED_MESHES"
    row["geometry_gate"]=bool(not any(row["oral_new_pairs"].values()) and row["oral_meshes_unchanged"] and not flips.any() and not deg.any() and not weak.any() and not any(new.values()) and not sp and d[fixed].max(initial=0)<=3e-6 and d[~roi].max(initial=0)<=3e-6 and other and rig()==r0)
    return row,np.concatenate(bad),False
try:
    render("baseline_front",0,0,0,0)
    render("baseline_uv",uv=True)
    face_crop("baseline_uv_detail")
    render("baseline_threequarter_left",45)
    render("baseline_threequarter_right",-45)
    render("baseline_profile_left",90)
    render("baseline_profile_right",-90)
    for mm in (selected,):
        world_field=field(bp,mm)*front_weight[:,None];world_field[~active]=0
        factors=np.ones(len(bp));history=[];row={}
        for step in range(36):
            delta=world_field*factors[:,None]
            set_delta(delta);p,f=arrays("Body")
            row,bad,hard=assess(p,f)
            row["iteration"]=step;history.append(row.copy())
            report["active_trial"]=dict(amplitude_parameter_mm=mm,history=history);receipt()
            if row.get("geometry_gate"):break
            if bad is None or not attenuate(factors,bad,hard):break
        row["trial_id"]=int(mm);row["trial_description"]="ps05_selected_reproduction" if mm==2.0 else "ps05_plus_broad_cheek_volume"
        row["history"]=history
        row["attenuated_vertices"]=int((active&(factors<.999)).sum())
        if row.get("geometry_gate"):
            err=float(np.linalg.norm((p-bp)-delta,axis=1).max())
            vis=aperture(p,f,"primary_"+str(mm));row.update(writeback_error_mm=err*1000,visible_ray_samples=vis)
            row["form_profile"]=form_profile(p)
            row["technical_gate"]=bool(err<3e-7 and row["max_delta_mm"]>.05 and all(vis[k]==base_aperture[k] for k in vis))
        else:row["technical_gate"]=False
        report["trials"].append(row);report.pop("active_trial",None);receipt()
        if row["technical_gate"]:
            chosen_p=p.copy();chosen_f=f.copy()
            label="selected_form"
            render(label+"_front",0,0,0,0)
            render(label+"_uv",uv=True)
            face_crop(label+"_uv_detail")
            render(label+"_threequarter_left",45,0,0,0)
            render(label+"_threequarter_right",-45,0,0,0)
            render(label+"_profile_left",90,0,0,0)
            render(label+"_profile_right",-90,0,0,0)
            # No lash movement; compare only broad form changes.
            assert {n:capture(n) for n in names[1:]}=={n:base[n] for n in names[1:]} and rig()==r0
        set_delta(np.zeros_like(bp))
        row["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
        receipt();assert row["neutral_restored"]
finally:
    body.modifiers.remove(mod);bpy.data.objects.remove(helper,do_unlink=True);bpy.data.meshes.remove(data);bpy.data.node_groups.remove(ng)
    layer.material_override=old_override
    for n,val in cornea_visibility.items():scene.objects[n].hide_render=val
    for n,val in light_visibility.items():scene.objects[n].hide_render=val
    for ob in new_lights:bpy.data.objects.remove(ob,do_unlink=True)
    scene.world=old_world
    for n,val in visibility.items():scene.objects[n].hide_render=val
    bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0 and sha(src)==expected
report.update(status="PRIMARY_SCULPT_PS09_REVIEW_PENDING",source_unchanged=True,geometry_restored=True,rig_unchanged=True,visibility_restored=True,source_saved=False,nt01="NOT_PASSED",passing_trials=sum(bool(r["technical_gate"]) for r in report["trials"]))
receipt()

# Reopen immutable source so render diagnostics never enter the candidate.
# Store a separate editable evaluated neutral sculpt, not a persistent index-
# driven modifier on the animated source. The original source scene remains
# unchanged inside the candidate; this scene is NOT production topology or rig.
assert len(report["trials"])==1 and report["trials"][0]["technical_gate"]
assert sha(src)==expected
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
assert {n:capture(n) for n in names}==base and rig()==r0
original_scene=bpy.context.scene
sculpt_scene=bpy.data.scenes.new("DMV_PS07_NEUTRAL_SCULPT")
sculpt_scene["status"]="WORKING_PRIMARY_FORM_NOT_APPROVED_NEUTRAL_ONLY"
sculpt_scene["source_sha256"]=expected
sculpt_scene["source_scene"]=original_scene.name
deps=bpy.context.evaluated_depsgraph_get()
copies={}
for n in ("Body","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"):
    src_ob=bpy.data.objects[n];ev=src_ob.evaluated_get(deps)
    mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=deps)
    mesh.calc_loop_triangles()
    # PS09: retain the proven world bake for Body, clothing and eye actors.
    # Lashes failed exact tessellation on world bake in PS08. Preserve their
    # evaluated local mesh coordinates and full matrix as an explicit parent
    # inverse on an identity empty; do not decompose the matrix into TRS.
    world,triangles=arrays(n)
    if n=="Body":world,triangles=chosen_p,chosen_f
    assert len(mesh.vertices)==len(world)
    local_matrix=ev.matrix_world.copy()
    is_lash=n=="DMV_Origin_Aligned_Lashes_v658"
    if not is_lash:
        mesh.vertices.foreach_set("co",world.astype(np.float32).ravel());mesh.update()
    mesh.calc_loop_triangles()
    f=np.empty(len(mesh.loop_triangles)*3,np.int32);mesh.loop_triangles.foreach_get("vertices",f)
    report.setdefault("copy_checks",{})[n]={"method":"local_mesh_full_parent_inverse" if is_lash else "world_bake_identity","triangle_same":bool(np.array_equal(f.reshape(-1,3),triangles)),"vertex_count":len(world),"source_matrix":[list(v) for v in local_matrix]}
    receipt()
    assert np.array_equal(f.reshape(-1,3),triangles),"copy tessellation changed: "+n
    ob=bpy.data.objects.new("PS07_"+n,mesh);sculpt_scene.collection.objects.link(ob)
    if is_lash:
        carrier=bpy.data.objects.new("PS09_Lash_Transform_Carrier",None)
        sculpt_scene.collection.objects.link(carrier);carrier.matrix_basis=Matrix.Identity(4)
        ob.parent=carrier;ob.matrix_parent_inverse=local_matrix;ob.matrix_basis=Matrix.Identity(4)
    else:
        ob.matrix_basis=Matrix.Identity(4)
    ob["source_object"]=n
    ob["neutral_only"]=True
    copies[n]=ob.name
# Keep source scene active for original rig/geometry verification.
assert {n:capture(n) for n in names}==base and rig()==r0
def raw_geometry(ob):
    m=ob.data;m.calc_loop_triangles()
    co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
    M=np.asarray(ob.matrix_world)
    v=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
    f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
    return dict(vertices=len(v),triangles=len(f)//3,world_sha256=digest(v),triangle_sha256=digest(f))
# Activate the actual sculpt scene so transforms and dependency graph have
# been evaluated in their owning scene. Inactive-scene cached matrix_world
# is not evidence of what Blender will evaluate after a fresh load.
assert bpy.context.window is not None
bpy.context.window.scene=sculpt_scene
bpy.context.view_layer.update()
expected_candidate={n:raw_geometry(bpy.data.objects[q]) for n,q in copies.items()}
expected_polygons={}
for n,q in copies.items():
    ob=bpy.data.objects[q];m=ob.data
    loops=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",loops)
    sizes=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("loop_total",sizes)
    expected_polygons[n]={"loop_sha256":digest(loops),"size_sha256":digest(sizes)}
    report["copy_checks"][n].update(active_scene_matrix=[list(v) for v in ob.matrix_world],actual=expected_candidate[n])
receipt()
assert expected_candidate["Body"]["world_sha256"]==digest(chosen_p)
assert expected_candidate["Body"]["triangle_sha256"]==digest(chosen_f)
assert all(expected_candidate[n]==base[n] for n in copies if n!="Body")
bpy.context.window.scene=original_scene
bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0
candidate=out.parent/"DMV_PS09_Neutral_Sculpt_WORKING.blend"
assert candidate.resolve()!=src.resolve() and candidate.parent!=out
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
assert candidate.is_file() and sha(src)==expected
report["candidate"]={"status":"SAVED_PENDING_FRESH_PROCESS_REOPEN","file":candidate.name,"sha256":sha(candidate),"bytes":candidate.stat().st_size,"source_scene":original_scene.name,"sculpt_scene":sculpt_scene.name,"copies":copies,"expected_geometry":expected_candidate,"expected_polygons":expected_polygons,"source_geometry":base,"source_rig_sha256":r0,"scope":"editable frozen-neutral duplicate only; not production rig, not identity approval, not exported publicly"}
receipt()
