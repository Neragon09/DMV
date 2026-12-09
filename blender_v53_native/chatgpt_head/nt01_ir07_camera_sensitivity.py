"""IR07: re-evaluate R13 eyelid and lash method on the actual reopened PS09 neutral sculpt. Do not reuse old evaluated vertex offsets. Disposable, neutral-only, no source save or likeness approval."""
import bpy,sys,pathlib,hashlib,json,math,numpy as np
from mathutils import Vector, Quaternion, Matrix
args=sys.argv[sys.argv.index("--")+1:];assert len(args)==2,"output dir and previously passing R8 amplitude required"
out=pathlib.Path(args[0]);out.mkdir(parents=True,exist_ok=True)
selected=float(args[1]);assert selected in (.75,1.5,2.25)
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from nt01_lash_attachment import native_review
src=pathlib.Path(bpy.data.filepath)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
prior=json.loads((out/"nt01_receipt.json").read_text())
candidate=prior["candidate"]
expected=candidate["sha256"]
assert candidate["status"]=="FRESH_PROCESS_REOPEN_GEOMETRY_PASS_NEUTRAL_ONLY"
assert sha(src)==expected and tuple(bpy.app.version)==(5,3,0)
assert bpy.context.scene.name==candidate["source_scene"]
source_scene=bpy.context.scene
copies=candidate["copies"]
assert bpy.context.window is not None
def actor(n):return bpy.data.objects[copies.get(n,n)]

def capture(name):
    ob=actor(name);ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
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
r0=rig();assert r0==candidate["source_rig_sha256"]
scene=bpy.data.scenes[candidate["sculpt_scene"]]
bpy.context.window.scene=scene;bpy.context.view_layer.update()
names=["Body","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"]
base={n:capture(n) for n in names}
assert base==candidate["expected_geometry"],"PS09 reopened sculpt geometry mismatch"
assert rig()==r0
camd=bpy.data.cameras.new("IR07_Review_Camera");cam=bpy.data.objects.new(camd.name,camd)
scene.collection.objects.link(cam);scene.camera=cam
def cam_info():
    return dict(type=cam.data.type,world_matrix=[list(row) for row in cam.matrix_world],lens_mm=cam.data.lens,sensor_width_mm=cam.data.sensor_width,sensor_height_mm=cam.data.sensor_height,sensor_fit=cam.data.sensor_fit,ortho_scale=cam.data.ortho_scale,shift=[cam.data.shift_x,cam.data.shift_y],resolution=[scene.render.resolution_x,scene.render.resolution_y])
original_camera=cam_info()
hair_names=[] # PS09 sculpt scene contains no groom; source scene retains original hair.
# Inventory the actual scene before visibility changes. Do not hide eyebrows or lashes.
inventory=[dict(name=o.name,type=o.type,hide_render=bool(o.hide_render)) for o in scene.objects if o.type in ("CURVES","CURVE","HAIR") or "hair" in o.name.lower()]
report=dict(status="IN_PROGRESS_NOT_IDENTITY_APPROVAL",source_sha256=expected,original_v791_sha256=prior["source_sha256"],primary_candidate_status=candidate["status"],phase="WP04_IR07",reference_sha256="43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab",original_camera=original_camera,hair_inventory=inventory,base_geometry=base,views=[],reference_angle="NOT_CALIBRATED",nt01="NOT_CHECKED",limitations=["Camera hypotheses are not measured photo pose or exact calibration.","All-clay cornea opacity can obscure eyelids; paired cornea-hidden diagnostics are not anatomy changes or acceptance evidence.","No identity claim from mesh hashes."])
def receipt():
    (out/"ir07_receipt.json").write_text(json.dumps(report,indent=2))
receipt()
assert all(n in scene.objects and scene.objects[n].type=="CURVES" and not actor(n).hide_render for n in hair_names)
visibility={n:actor(n).hide_render for n in hair_names}
for n in hair_names:actor(n).hide_render=True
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
for n in light_visibility:actor(n).hide_render=True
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
cornea_visibility={n:actor(n).hide_render for n in cornea_names}
layer=bpy.context.view_layer;old_override=layer.material_override;layer.material_override=clay
# Trial on the upstream CSG head, not evaluated Body indices. This avoids
# assuming vertex IDs survive a posed Boolean. Pose validation remains NT-02.
from mathutils.bvhtree import BVHTree
def arrays(name):
    ob=actor(name);ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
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
bp,bf=arrays("Body")
eye_names=["Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288"]
eye_arrays={n:arrays(n) for n in eye_names}
eye=actor("Eyes_v288");ep,ef=eye_arrays["Eyes_v288"]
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
report["field_variant"]={"eye_mm":.75,"nose_mm":.8,"mouth_mm":.8,"scope":"combined exploratory selected fields on PS09; not measured anatomy or approval"}
report["trial_scope"]="Neutral combined secondary diagnostic. Recompute all anchors, preserve primary geometry outside union of feature envelopes. Internal oral anatomy unresolved."
def eye_field(p,mm):
    # Move lid skin along the globe, not straight through the eye surface.
    # The field is a local angular displacement about the fitted globe center.
    # This is a trial parameter, not a measured human eye dimension.
    x,y,z=p.astype(float).T;d=np.zeros_like(p,dtype=float)
    for side,c in centers.items():
        arr=rims[side];x0,x1=arr[0,0],arr[-1,0]
        u=(x-x0)/(x1-x0)
        lo=np.interp(x,arr[:,0],arr[:,1]);hi=np.interp(x,arr[:,0],arr[:,2]);mid=(lo+hi)/2
        lateral=smooth(u,0,.23)*(1-smooth(u,.77,1))
        blend=smooth(z,mid-.0025,mid+.0025)
        upper=np.exp(-.5*((z-hi)/.006)**2)*blend
        lower=np.exp(-.5*((z-lo)/.006)**2)*(1-blend)
        front=smooth(c[1]-y,-.003,.006)
        vertical=1-smooth(abs(z-c[2]),.012,.020)
        angle=-(mm/1000/radii[side])*lateral*front*vertical*(.45*upper-.55*lower)
        yy=y-c[1];zz=z-c[2]
        d[:,1]+=yy*(np.cos(angle)-1)-zz*np.sin(angle)
        d[:,2]+=yy*np.sin(angle)+zz*(np.cos(angle)-1)
    d[(z<=1.39)|(z>=1.645)]=0
    d[np.linalg.norm(d,axis=1)<1e-6]=0
    return d
# Identify a central anterior nose apex from the actual sculpt surface.
# This geometric heuristic does not establish semantic/anatomical ground truth.
eye_z=float(np.mean([c[2] for c in centers.values()]))
nose_samples=[]
for zz in np.linspace(eye_z-.054,eye_z-.022,65):
    yy=ray_y(bt,0,float(zz))
    if yy is not None:nose_samples.append((float(zz),yy))
assert len(nose_samples)>20
nose_z,nose_y=min(nose_samples,key=lambda v:v[1])
assert eye_z-.0535<nose_z<eye_z-.0225,"nose apex at scan boundary; review anchor"
report["nose_anchor"]={"world_z_mm":nose_z*1000,"world_y_mm":nose_y*1000,"eye_center_z_mm":eye_z*1000,"method":"central anterior ray profile; exploratory, not semantic ground truth","samples":[[z*1000,y*1000] for z,y in nose_samples]}
def nose_field(p,mm):
    x,y,z=p.astype(float).T
    # Keep bridge and center tip, gently move lateral alar surface inward.
    lateral=smooth(abs(x),.002,.009)*(1-smooth(abs(x),.012,.022))
    vertical=smooth(z,nose_z-.014,nose_z-.005)*(1-smooth(z,nose_z+.006,min(nose_z+.016,eye_z-.015)))
    front=1-smooth(y,nose_y+.004,nose_y+.018)
    d=np.zeros_like(p,dtype=float)
    d[:,0]=-mm/1000*np.sign(x)*lateral*vertical*front
    d[np.linalg.norm(d,axis=1)<1e-6]=0
    return d
# SS03B: actual center profile has a 16.25 mm peak separation (SS03
# receipt). The old 16 mm search window rejected it before sculpting.
# Search neighboring sections and require spatially consistent evidence;
# the search range is not an acceptance tolerance or a measured target.
eye_z=float(np.mean([c[2] for c in centers.values()]))
def lip_profile(xx):
    zs=np.linspace(eye_z-.085,eye_z-.045,161)
    ray=[ray_y(bt,float(xx),float(zz)) for zz in zs]
    if any(v is None for v in ray):return None
    ys=np.asarray(ray);ys_s=np.convolve(np.pad(ys,(2,2),mode="edge"),np.ones(5)/5,mode="valid")
    peaks=[i for i in range(3,len(zs)-3) if ys_s[i]<=ys_s[i-1] and ys_s[i]<ys_s[i+1]]
    pairs=[]
    for i in peaks:
        for j in peaks:
            sep=zs[j]-zs[i]
            if .003<=sep<=.020:
                k=i+int(np.argmax(ys_s[i:j+1]))
                prom=min(ys_s[k]-ys_s[i],ys_s[k]-ys_s[j])
                if i<k<j and prom>.00015:
                    pairs.append(dict(lower=float(zs[i]),seam=float(zs[k]),upper=float(zs[j]),front=float(min(ys[i],ys[j])),prominence=float(prom),separation=float(sep)))
    return dict(x=float(xx),samples=[[float(z),float(y)] for z,y in zip(zs,ys)],pairs=pairs)
profiles=[lip_profile(xx) for xx in (-.008,-.004,0,.004,.008)]
report["mouth_anchor_scan"]={"profiles":profiles,"search_separation_mm":[3,20],"scope":"exploratory actual-mesh search, not target measurement or geometry tolerance"}
receipt()
assert profiles[2] is not None and profiles[2]["pairs"],"no central lip pair in expanded exploratory search"
central=max(profiles[2]["pairs"],key=lambda q:q["prominence"])
supported=[(0.,central)]
for prof in profiles:
    if prof is None or prof["x"]==0:continue
    matches=[q for q in prof["pairs"] if all(abs(q[k]-central[k])<=.004 for k in ("lower","seam","upper"))]
    if matches:supported.append((prof["x"],max(matches,key=lambda q:q["prominence"])))
supported.sort(key=lambda item:item[0])
report["mouth_anchor_scan"]["supported_sections"]=[{"x":xx,**v} for xx,v in supported]
receipt()
assert any(xx<0 for xx,v in supported) and any(xx>0 for xx,v in supported),"lip pair lacks bilateral section support"
mouth_z=central["seam"];mouth_y=central["front"]
seam_x=np.array([xx for xx,v in supported]);seam_z=np.array([v["seam"] for xx,v in supported])
report["mouth_anchor"]={"seam_z_mm":mouth_z*1000,"front_y_mm":mouth_y*1000,"lower_peak_z_mm":central["lower"]*1000,"upper_peak_z_mm":central["upper"]*1000,"prominence_mm":central["prominence"]*1000,"peak_separation_mm":central["separation"]*1000,"supported_sections":len(supported),"status":"GEOMETRIC_HYPOTHESIS_REQUIRES_VISUAL_REVIEW"}
receipt()
def mouth_field(p,mm):
    x,y,z=p.astype(float).T
    # Gently reduce external lip projection. Keep the seam and corners
    # protected, avoid opening/closing the mouth or moving the jaw.
    horizontal=1-smooth(abs(x),.004,.012)
    local_seam=np.interp(x,seam_x,seam_z)
    vertical=1-smooth(abs(z-local_seam),.005,.014)
    seam=smooth(abs(z-local_seam),.0015,.0035)
    depth=1-smooth(y,mouth_y+.003,mouth_y+.014)
    d=np.zeros_like(p,dtype=float)
    d[:,1]=mm/1000*horizontal*vertical*seam*depth
    d[np.linalg.norm(d,axis=1)<1e-6]=0
    return d
def field(p,mm):
    return eye_field(p,.75)+nose_field(p,.8)+mouth_field(p,.8)
# R5 upstream Shape Keys changed evaluated triangle topology at all amplitudes.
# R6: append a disposable neutral-only GN offset to the actual evaluated Body.
# No saved rig or posed mapping: index use is permitted only with exact baseline
# verification in this one neutral diagnostic. Remove all helper data afterwards.
body=actor("Body")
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
report["method"]="Reproduce SS04C and IR06 exactly; retain expanded geometry and lash QA. Compare fixed geometry under bounded camera hypotheses, no new sculpt amplitudes, no photo calibration, no pose use or save."
receipt()
# Body affected area envelope is deliberately broader than CSG field; exact neck/body/crown frozen.
def eye_envelope(p):
    x,y,z=p.T;roi=np.zeros(len(p),bool)
    for side,c in centers.items():roi|=(abs(x-c[0])<.023)&(abs(z-c[2])<.024)&(y<c[1]+.012)
    return roi&(z>1.39)&(z<1.645)
def nose_envelope(p):
    x,y,z=p.T
    return (abs(x)<.022)&(z>nose_z-.014)&(z<min(nose_z+.016,eye_z-.015))&(y<nose_y+.018)
def mouth_envelope(p):
    x,y,z=p.T
    local_seam=np.interp(x,seam_x,seam_z)
    return (abs(x)<.012)&(abs(z-local_seam)<.014)&(y<mouth_y+.014)&(abs(z-local_seam)>.0015)
eye_roi=eye_envelope(bp);nose_roi=nose_envelope(bp);mouth_roi=mouth_envelope(bp)
roi=eye_roi|nose_roi|mouth_roi
x,y,z=bp.T
fixed=~roi
eye_tri=np.concatenate([p for p,f in eye_arrays.values()])
lo=eye_tri.min(0)-.012;hi=eye_tri.max(0)+.012
tri=bp[bf];base_triangle_mask=(np.all(tri.max(1)>=lo,axis=1)&np.all(tri.min(1)<=hi,axis=1))|np.any(roi[bf],axis=1)
tri_ids=np.flatnonzero(base_triangle_mask);sel=bf[base_triangle_mask];ids,inv=np.unique(sel,return_inverse=True);lf=inv.reshape(-1,3)
eye_trees={n:tree(*eye_arrays[n]) for n in eye_names}
def contact(p):
    t=tree(p[ids],lf)
    return {n:{(int(tri_ids[i]),int(j)) for i,j in t.overlap(et)} for n,et in eye_trees.items()}
def self_pairs(p):
    t=tree(p[ids],lf)
    return {(min(i,j),max(i,j)) for i,j in t.overlap(t) if i!=j and not np.intersect1d(lf[i],lf[j]).size}
base_contact=contact(bp);base_self=self_pairs(bp)
oral_names=[o.name for o in scene.objects if o.type=="MESH" and any(k in o.name.lower() for k in ("teeth","tooth","tongue","gum","dent","oral","mouth"))]
oral_trees={n:tree(*arrays(n)) for n in oral_names}
def oral_pairs(p):
    t=tree(p[ids],lf)
    return {n:set(t.overlap(q)) for n,q in oral_trees.items()}
oral_base=oral_pairs(bp)
# Exact SS01 eye-local BVH inventory for the solver; keep the larger union
# inventory as an independent mandatory acceptance gate.
union_context=(tri_ids,sel,ids,lf,base_contact,base_self,oral_base)
eye_mask=(np.all(tri.max(1)>=lo,axis=1)&np.all(tri.min(1)<=hi,axis=1))|np.any(eye_roi[bf],axis=1)
tri_ids=np.flatnonzero(eye_mask);sel=bf[eye_mask];ids,inv=np.unique(sel,return_inverse=True);lf=inv.reshape(-1,3)
base_contact=contact(bp);base_self=self_pairs(bp);oral_base=oral_pairs(bp)
eye_context=(tri_ids,sel,ids,lf,base_contact,base_self,oral_base)
tri_ids,sel,ids,lf,base_contact,base_self,oral_base=union_context
report["oral_inventory"]={"named_meshes":oral_names,"status":"PRELIMINARY" if oral_names else "UNRESOLVED_NO_NAMED_MESHES","scope":"No assertion of oral safety for embedded or absent anatomy."}
receipt()


report["trials"]=[]
# R7 recovered projection, pinned from actual receipt, not independent calibration.
uv_pose=Matrix(((.979474517908724,-.197637851905376,.03960995154883462,.03410968262936022),(.0754722481101956,.17737529875812208,-.981245098411024,-.642880282592844),(.1869053464528652,.9640940218073625,.18865075823499622,1.4845271322407056),(0,0,0,1)))
report["camera_provenance"]=dict(run=47995394345,receipt_artifact=16139510912,heldout_median_px=.08883924452682959,heldout_p95_px=11.249578199805063,scope="retained UV projection, not photo calibration")
def render(label,angle=0,pitch=0,roll=0,distance=0,uv=False,frame_height=.36):
    if uv:
        cam.data.type="PERSP";cam.data.sensor_fit="HORIZONTAL";cam.data.sensor_width=36
        cam.data.lens=49.971046447753906;cam.data.shift_x=.0027506656479090452;cam.data.shift_y=-.0022148399148136377
        cam.matrix_world=uv_pose;scene.render.resolution_x=612;scene.render.resolution_y=915
    else:
        a,b=math.radians(angle),math.radians(pitch)
        cam.data.type="PERSP" if distance else "ORTHO"
        cam.data.sensor_fit="VERTICAL";cam.data.sensor_height=24;cam.data.shift_x=0;cam.data.shift_y=0
        if distance:cam.data.lens=24*distance/frame_height
        cam.location=target+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*(distance or .9)
        cam.rotation_euler=((target-cam.location).to_track_quat("-Z","Y")@Quaternion((0,0,1),math.radians(roll))).to_euler()
        scene.render.resolution_x=640;scene.render.resolution_y=800
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    bpy.context.view_layer.update()
    path=out/("ir07_"+label+".png");scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    assert path.is_file() and path.stat().st_size>0
    report["views"].append(dict(label="ir07_"+label,sha256=sha(path),bytes=path.stat().st_size,camera=cam_info()))
    receipt()
def eye_detail(label):
    # Same orthographic camera, lighting and clay, with controlled cornea
    # visibility. These are anatomy diagnostics, not reference photographs.
    old_target=target.copy();old_scale=cam.data.ortho_scale
    old_samples=scene.cycles.samples
    saved={n:actor(n).hide_render for n in cornea_names}
    try:
        target[:]=Vector((0,-.045,float(np.mean([c[2] for c in centers.values()]))))
        cam.data.ortho_scale=.13
        scene.cycles.samples=48
        for hidden in (False,True):
            for n in cornea_names:actor(n).hide_render=hidden or saved[n]
            render(label+("_cornea_off" if hidden else "_cornea_on")+"_front")
            render(label+("_cornea_off" if hidden else "_cornea_on")+"_threequarter",45)
    finally:
        target[:]=old_target;cam.data.ortho_scale=old_scale
        scene.cycles.samples=old_samples
        for n,val in saved.items():actor(n).hide_render=val
        bpy.context.view_layer.update()

def identity_context(label):
    # Entire head, same cameras and lighting. Procedural materials only:
    # no original photo, texture image or shader is rendered.
    def flat(name,color,roughness=.65):
        mat=bpy.data.materials.new("IR07_"+name);mat.use_nodes=True
        shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value=(*color,1)
        shader.inputs["Roughness"].default_value=roughness
        return mat
    sclera=flat("Sclera",(.65,.65,.65))
    iris=flat("Iris",(.065,.065,.065))
    pupil=flat("Pupil",(.015,.015,.015))
    lash=flat("Lash",(.075,.075,.075))
    # A cornea shell is also embedded in Eyes_v288 (IR01 inventory).
    # Give only explicitly named cornea slots a transparent diagnostic shader.
    clear=bpy.data.materials.new("IR07_Clear_Cornea");clear.use_nodes=True
    nodes=clear.node_tree.nodes;nodes.clear()
    trans=nodes.new("ShaderNodeBsdfTransparent")
    surface=nodes.new("ShaderNodeOutputMaterial")
    clear.node_tree.links.new(trans.outputs[0],surface.inputs["Surface"])
    saved_override=layer.material_override
    allowed={actor(n).name for n in names}
    visibility_snapshot={o.name:bool(o.hide_render) for o in scene.objects}
    before={n:capture(n) for n in names}
    slot_snapshot=[];added=[]
    inventory=[dict(index=i,name=m.name) for i,m in enumerate(eye.material_slots)]
    report["identity_material_inventory"]=inventory
    # Distinguish actual material-region semantics only where slot names support it.
    # Unknown eye regions remain gray; never infer or synthesize iris geometry.
    eye_roles={}
    for i,m in enumerate(eye.material_slots):
        n=m.name.lower()
        eye_roles[i]="cornea" if "cornea" in n else "sclera" if "sclera" in n else "pupil" if "pupil" in n else "iris" if "iris" in n else "unclassified"
    report["identity_eye_material_roles"]=eye_roles
    report["identity_context_scope"]="Texture-free procedural contrast; separate cornea actors hidden and named embedded cornea material transparent. No measured camera or likeness claim."
    assert {"sclera","iris","cornea"}.issubset(set(eye_roles.values())), "expected IR01 semantic eye slots absent"
    # Read evaluated polygon material indices and actual neutral geometry.
    # BVH samples are front-view world-grid diagnostics, not photo landmarks.
    ev=eye.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        roles=np.array([eye_roles.get(mesh.polygons[q.polygon_index].material_index,"unclassified") for q in mesh.loop_triangles])
        tris=np.array([tuple(q.vertices) for q in mesh.loop_triangles],dtype=np.int32)
        assert np.array_equal(tris,ef),"eye material triangle inventory mismatch"
    finally:
        ev.to_mesh_clear()
    assert np.any(roles=="iris") and np.any(roles=="cornea"),"no evaluated iris or embedded cornea triangles"
    kept=roles!="cornea"
    full_tree=tree(ep,ef);inner_tree=tree(ep,ef[kept])
    kept_roles=roles[kept]
    current_body,current_tri=arrays("Body")
    skin_tree=tree(current_body,current_tri)
    def samples(t,material_roles,center):
        counts={"eye_only":{},"body_visible":{}}
        for xx in np.linspace(center[0]-.016,center[0]+.016,97):
            for zz in np.linspace(center[2]-.014,center[2]+.014,85):
                loc,_,idx,_=t.ray_cast(Vector((float(xx),-.35,float(zz))),Vector((0,1,0)),.7)
                if loc is None:continue
                role=str(material_roles[idx])
                counts["eye_only"][role]=counts["eye_only"].get(role,0)+1
                by=ray_y(skin_tree,xx,zz)
                if by is None or loc.y<by-.00005:
                    counts["body_visible"][role]=counts["body_visible"].get(role,0)+1
        return counts
    report.setdefault("iris_visibility_diagnostic",{})[label]={
        "triangle_counts":{str(k):int(np.sum(roles==k)) for k in np.unique(roles)},
        "sampling_grid":[97,85],
        "scope":"orthographic front grid per globe; excludes separate cornea actors and lashes; not human measurements or acceptance gate",
        "sides":{str(side):{"embedded_cornea_opaque":samples(full_tree,roles,center),"embedded_cornea_excluded":samples(inner_tree,kept_roles,center)} for side,center in centers.items()}}

    receipt()
    try:
        for ob in scene.objects:
            if ob.name not in allowed and ob.type not in ("LIGHT","CAMERA","EMPTY"):ob.hide_render=True
        for n in cornea_names:actor(n).hide_render=True
        for n in names:
            ob=actor(n)
            if not len(ob.material_slots):
                ob.data.materials.append(clay);added.append(ob)
            else:
                for i,slot in enumerate(ob.material_slots):
                    slot_snapshot.append((ob,i,slot.link,slot.material))
                    mat=clay
                    if n=="Eyes_v288":
                        mat={"sclera":sclera,"iris":iris,"pupil":pupil,"cornea":clear}.get(eye_roles[i],clay)
                    elif n==names[-1]:mat=lash
                    slot.link="OBJECT";slot.material=mat
        layer.material_override=None
        bpy.context.view_layer.update()
        assert {n:capture(n) for n in names}==before and rig()==r0
        render(label+"_front")
        render(label+"_uv",uv=True)
        render(label+"_threequarter_left",45)
        render(label+"_threequarter_right",-45)
        old_target=target.copy();old_scale=cam.data.ortho_scale
        try:
            # Fixed matched face crop, not photo calibration; same for all variants.
            target[:]=Vector((0,-.045,(eye_z+mouth_z)/2-.006))
            cam.data.ortho_scale=.235
            render(label+"_face_front")
            render(label+"_face_threequarter",45)
            # The sources have unknown camera intrinsics and expression.
            # Freeze geometry and sample a small, explicitly labeled set of
            # projection hypotheses, not a fit to private photo pixels.
            if label in ("identity_combined","identity_lower_face_trial"):
                from bpy_extras.object_utils import world_to_camera_view
                poses=[
                    ("far_front",0,0,0,.85),
                    ("near_front",0,0,0,.40),
                    ("near_yaw_left",12,0,0,.40),
                    ("near_yaw_right",-12,0,0,.40),
                    ("near_pitch_up",0,8,0,.40),
                    ("near_pitch_down",0,-8,0,.40),
                ]
                # Project verified scene-derived anchor proxies only.
                # These are not semantic photo landmarks and are not a score.
                anchor_points={str(side)+"_globe_center":Vector(tuple(float(q) for q in center)) for side,center in centers.items()}
                anchor_points["nose_profile_apex"]=Vector((0,nose_y,nose_z))
                anchor_points["mouth_profile_seam"]=Vector((0,mouth_y,mouth_z))
                audit=[]
                fixed_camera_geometry={n:capture(n) for n in names}
                for suffix,yaw,pitch,roll,dist in poses:
                    render(label+"_camera_"+suffix,yaw,pitch,roll,dist,frame_height=.235)
                    assert {n:capture(n) for n in names}==fixed_camera_geometry and rig()==r0,"camera test changed evaluated geometry"
                    coords={}
                    for key,point in anchor_points.items():
                        co=world_to_camera_view(scene,cam,point)
                        coords[key]=[float(co.x),float(co.y),float(co.z)]
                    audit.append({"label":suffix,"yaw_deg":yaw,"pitch_deg":pitch,"roll_deg":roll,"distance_m":dist,"nominal_vertical_frame_m":.235,"projected_geometry_proxies":coords,"camera":cam_info()})
                report.setdefault("camera_sensitivity",{})[label]={"scope":"illustrative camera hypotheses; exact same mesh and diagnostic lighting, no source pixels or calibrated photo pose","views":audit,"geometry_unchanged":True}
                receipt()
            target[:]=Vector((0,-.045,mouth_z))
            cam.data.ortho_scale=.105
            render(label+"_mouth_front")
            render(label+"_mouth_threequarter",45)
            target[:]=Vector((0,-.045,float(np.mean([c[2] for c in centers.values()]))))
            cam.data.ortho_scale=.13
            render(label+"_eye_detail_front")
            render(label+"_eye_detail_threequarter",45)
        finally:
            target[:]=old_target;cam.data.ortho_scale=old_scale
    finally:
        layer.material_override=saved_override
        for ob,i,link,mat in reversed(slot_snapshot):
            slot=ob.material_slots[i]
            slot.material=mat;slot.link=link
        for ob in added:ob.data.materials.pop(index=len(ob.data.materials)-1)
        for n,val in visibility_snapshot.items():scene.objects[n].hide_render=val
        bpy.context.view_layer.update()
    assert {n:capture(n) for n in names}==before and rig()==r0
    report.setdefault("identity_context_checks",{})[label]={"geometry_unchanged":True,"rig_unchanged":True,"visibility_restored":True,"procedural_only":True}
    receipt()
def review_render(label,*args,**kwargs):
    render(label,*args,**kwargs)
    if label.endswith("_lash_sync_front"):
        eye_detail(label+"_detail")
        identity_context("identity_lower_face_trial" if label.startswith("lower_face_trial_") else "identity_combined")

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
parts={"eye":eye_field(bp,.75),"nose":nose_field(bp,.8),"mouth":mouth_field(bp,.8)}
for k,vertex_mask in (("eye",eye_roi),("nose",nose_roi),("mouth",mouth_roi)):parts[k][~vertex_mask]=0
# SS01 used a 2.25 mm exploratory probe to define the graph support,
# even when applying only .75 mm. Restore that exact support rule.
# This probe is not a deformation applied to the mesh or an anatomical target.
eye_probe=eye_field(bp,2.25);eye_probe[~eye_roi]=0
probes={"eye":eye_probe,"nose":parts["nose"],"mouth":parts["mouth"]}
probe=sum(np.abs(v) for v in probes.values())
report["probe_support"]={k:int(np.count_nonzero(np.linalg.norm(v,axis=1)>0)) for k,v in probes.items()}
report["component_support"]={k:int((np.linalg.norm(v,axis=1)>0).sum()) for k,v in parts.items()}
report["overlap_support_vertices"]=int((sum((np.linalg.norm(v,axis=1)>0).astype(int) for v in parts.values())>1).sum())
receipt()
front_weight=np.zeros(len(bp))
for i in np.flatnonzero(np.linalg.norm(probe,axis=1)>0):
    yy=ray_y(bt,bp[i,0],bp[i,2])
    if yy is not None:front_weight[i]=1-smooth(abs(bp[i,1]-yy),.0005,.006)
active=(np.linalg.norm(probe,axis=1)>0)&(front_weight>0)
assert active.sum()>30
edges=np.unique(np.sort(np.concatenate([bf[:,[0,1]],bf[:,[1,2]],bf[:,[2,0]]]),axis=1),axis=0)
edges=edges[active[edges[:,0]]&active[edges[:,1]]]
ii=np.r_[edges[:,0],edges[:,1]];jj=np.r_[edges[:,1],edges[:,0]]
degree=np.bincount(ii,minlength=len(bp))
affected_ids=np.flatnonzero(np.any(active[bf],axis=1));af=bf[affected_ids]
q0=bp[af].astype(float);n0=np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0]);n0sq=np.einsum("ij,ij->i",n0,n0)
starts=np.r_[0,np.cumsum(bs)]
def attenuate(factors,vertices,hard=False,scope=None):
    scope=active if scope is None else scope
    vertices=np.unique(vertices);vertices=vertices[scope[vertices]]
    if not len(vertices):return False
    old=factors.copy()
    ei=scope[ii]&scope[jj];si=ii[ei];sj=jj[ei]
    sd=np.bincount(si,minlength=len(bp))
    factors[vertices]*=0 if hard else .65
    # Conservative diffusion: factors can only decrease. Exact hard pins stay zero.
    for k in range(4):
        avg=np.bincount(si,weights=factors[sj],minlength=len(bp))/np.maximum(sd,1)
        valid=scope&(sd>0)
        factors[valid]=np.minimum(factors[valid],.55*factors[valid]+.45*avg[valid])
        limit=np.ones(len(bp));np.minimum.at(limit,si,.65+.35*factors[sj]);factors[:]=np.minimum(factors,limit)
    return bool(np.any(old!=factors))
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
    row["oral_new_pairs"]={n:len(v-oral_base[n]) for n,v in oral_pairs(p).items()}
    row["geometry_gate"]=bool(not any(row["oral_new_pairs"].values()) and not flips.any() and not deg.any() and not weak.any() and not any(new.values()) and not sp and d[fixed].max(initial=0)<=3e-6 and d[~roi].max(initial=0)<=3e-6 and other and rig()==r0)
    return row,np.concatenate(bad),False
try:
    render("baseline_front",0,0,0,0)
    render("baseline_uv",uv=True)
    eye_detail("baseline_eye_detail")
    identity_context("identity_ps09")
    report["component_trials"]={}
    accepted={}
    # Each field is solved independently against the identical neutral PS09.
    # Use full union contact/normal QA even in isolation; never reuse posed IDs.
    for k,component in parts.items():
        if k=="eye":
            tri_ids,sel,ids,lf,base_contact,base_self,oral_base=eye_context
        world_field=component*front_weight[:,None]
        scope=(np.linalg.norm(probes[k],axis=1)>0)&active
        world_field[~scope]=0
        factors=np.ones(len(bp));history=[];row={}
        for step in range(36):
            delta=world_field*factors[:,None]
            set_delta(delta);p,f=arrays("Body")
            row,bad,hard=assess(p,f)
            row["iteration"]=step;history.append(row.copy())
            report["active_trial"]=dict(component=k,history=history);receipt()
            if row.get("geometry_gate"):break
            if bad is None or not attenuate(factors,bad,hard,scope=scope):break
        row["history"]=history
        row["attenuated_vertices"]=int((scope&(factors<.999)).sum())
        row["probe_active_vertices"]=int(scope.sum())
        row["technical_gate"]=False
        if k=="eye":
            row["ss01_local_geometry_gate"]=bool(row.get("geometry_gate"))
            tri_ids,sel,ids,lf,base_contact,base_self,oral_base=union_context
            # The local result is diagnostic only. Never accept a field that
            # fails the larger collision inventory, even if SS01 scope passes.
            if row["ss01_local_geometry_gate"]:
                union_row,_,_=assess(p,f)
                row["union_recheck"]=union_row
                row["geometry_gate"]=bool(union_row.get("geometry_gate"))
        if row.get("geometry_gate"):
            err=float(np.linalg.norm((p-bp)-delta,axis=1).max())
            vis=aperture(p,f,"isolated_"+k)
            outside=float(np.linalg.norm((p-bp)[~scope],axis=1).max(initial=0))
            aperture_ok=all(vis[q]>base_aperture[q] for q in vis) if k=="eye" else vis==base_aperture
            row.update(writeback_error_mm=err*1000,visible_ray_samples=vis,component_outside_support_mm=outside*1000,delta_sha256=digest(delta.astype(np.float32)))
            row["technical_gate"]=bool(err<3e-7 and outside<=3e-6 and row["max_delta_mm"]>.05 and aperture_ok)
            if row["technical_gate"]:accepted[k]=delta.copy()
        set_delta(np.zeros_like(bp))
        row["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
        report["component_trials"][k]=row
        report.pop("active_trial",None);receipt()
        assert row["neutral_restored"]
    if len(accepted)==len(parts):
        delta=sum(accepted.values())
        assert digest(delta.astype(np.float32))=="39862793318f2ad31c7288fe7e094eca22cb6372836c9f16a45ef9d1667ba746","SS04C combined field reproduction mismatch"
        set_delta(delta);p,f=arrays("Body")
        row,bad,hard=assess(p,f)
        row["technical_gate"]=False
        row["combined_delta_sha256"]=digest(delta.astype(np.float32))
        row["component_effective_max_mm"]={k:float(np.linalg.norm(v,axis=1).max()*1000) for k,v in accepted.items()}
        if bad is not None:
            row["failing_vertex_counts_by_component"]={k:int(np.count_nonzero(np.linalg.norm(v[np.unique(bad)],axis=1)>0)) for k,v in accepted.items()}
        if row.get("geometry_gate"):
            err=float(np.linalg.norm((p-bp)-delta,axis=1).max())
            vis=aperture(p,f,"combined_trial")
            row.update(writeback_error_mm=err*1000,visible_ray_samples=vis)
            row["technical_gate"]=bool(all(v>.05 for v in row["component_effective_max_mm"].values()) and err<3e-7 and row["max_delta_mm"]>.05 and all(vis[k]>base_aperture[k] for k in vis))
        report["trials"].append(row);receipt()
        if row["technical_gate"]:
            label="combined_selected"
            render(label+"_front",0,0,0,0)
            render(label+"_uv",uv=True)
            render(label+"_threequarter_left",45,0,0,0)
            render(label+"_threequarter_right",-45,0,0,0)
            render(label+"_profile_left",90,0,0,0)
            render(label+"_profile_right",-90,0,0,0)
            native_review(bp,p,bf,copies[names[-1]],eye_arrays,eye_roi,arrays,capture,review_render,receipt,report,label)
            assert {n:capture(n) for n in names[1:]}=={n:base[n] for n in names[1:]} and rig()==r0
        set_delta(np.zeros_like(bp))
        row["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
        receipt();assert row["neutral_restored"]
        # IR05 lip projection passed technical QA but not the visual selection.
        # Whole-face review points to the comparatively long lower face.
        # Test a single broad chin/jaw compression hypothesis; all dimensions
        # are exploratory, not measurements derived from either reference.
        if row["technical_gate"]:
            control_delta=delta.copy();control_vis=row["visible_ray_samples"]
            control_lash=report.get("lash_reviews",{}).get("combined_selected",{})
            assert control_lash.get("native_status")=="RENDERABLE_DIAGNOSTIC_NOT_APPROVED" and control_lash.get("lash_restored"),"control lash QA unavailable"
            set_delta(control_delta);cp,cf=arrays("Body")
            assert np.array_equal(cf,bf)
            ax=np.abs(cp[:,0]);yy=cp[:,1];zz=cp[:,2]
            # Below mouth support, taper smoothly into the neck and posterior
            # jaw. No movement of lip, eye or nose field support.
            upper=mouth_z-.014
            assert 1.425<upper<1.49
            neck=smooth(zz,1.39,1.425)
            top=1-smooth(zz,upper-.014,upper)
            front=1-smooth(yy,mouth_y+.018,mouth_y+.055)
            lateral=1-smooth(ax,.052,.078)
            weight=neck*top*front*lateral
            form_extra=np.zeros_like(control_delta)
            form_extra[:,2]=.004*weight
            # Soft lateral taper integrated into the same broad jaw field;
            # do not narrow the center of the chin.
            form_extra[:,0]=-.0015*np.clip(cp[:,0]/.05,-1,1)*weight*smooth(ax,.018,.045)
            form_extra[np.linalg.norm(form_extra,axis=1)<1e-6]=0
            scope=np.linalg.norm(form_extra,axis=1)>0
            assert np.count_nonzero(scope)>30 and np.all(np.isfinite(form_extra))
            assert not np.any(scope&(np.linalg.norm(control_delta,axis=1)>0)),"lower face overlaps locked secondary fields"
            assert not np.any(scope&(bp[:,2]<=1.39)),"frozen neck/body support"
            report["lower_face_hypothesis"]={"scope":"broad chin/lower-jaw compression, smooth neck and posterior transition, external mouth geometry frozen","superior_parameter_mm":4.0,"lateral_taper_parameter_mm":1.5,"upper_world_z_mm":float(upper*1000),"active_vertices":int(scope.sum()),"control_hash":digest(control_delta.astype(np.float32)),"status":"EXPLORATORY_NOT_REFERENCE_MEASUREMENT"}
            # Preserve original union and prior cheek inventory, then extend
            # collision inventory to lower face and surrounding static surfaces.
            cheek_lower=mouth_z+.004;cheek_upper=eye_z-.024
            cheek_margin=(np.abs(bp[:,0])>.014)&(np.abs(bp[:,0])<.075)&(bp[:,2]>cheek_lower-.010)&(bp[:,2]<cheek_upper+.010)
            jaw_margin=(bp[:,2]>1.375)&(bp[:,2]<upper+.020)&(np.abs(bp[:,0])<.090)&(bp[:,1]<mouth_y+.075)
            roi=roi|scope;fixed=~roi;active=active|scope
            assert base_triangle_mask.shape==(len(bf),) and roi.shape==(len(bp),)
            expanded_mask=base_triangle_mask|np.any((roi|cheek_margin|jaw_margin)[bf],axis=1)
            assert expanded_mask.shape==(len(bf),) and np.all(expanded_mask[base_triangle_mask])
            tri_ids=np.flatnonzero(expanded_mask);sel=bf[expanded_mask];ids,inv=np.unique(sel,return_inverse=True);lf=inv.reshape(-1,3)
            base_contact=contact(bp);base_self=self_pairs(bp);oral_base=oral_pairs(bp)
            edges=np.unique(np.sort(np.concatenate([bf[:,[0,1]],bf[:,[1,2]],bf[:,[2,0]]]),axis=1),axis=0)
            edges=edges[active[edges[:,0]]&active[edges[:,1]]]
            ii=np.r_[edges[:,0],edges[:,1]];jj=np.r_[edges[:,1],edges[:,0]]
            degree=np.bincount(ii,minlength=len(bp))
            affected_ids=np.flatnonzero(np.any(active[bf],axis=1));af=bf[affected_ids]
            q0=bp[af].astype(float);n0=np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0]);n0sq=np.einsum("ij,ij->i",n0,n0)
            cr,_,_=assess(cp,cf)
            cr["aperture"]=aperture(cp,cf,"expanded_control") if cr.get("geometry_gate") else None
            report["expanded_control_qa"]=cr
            # Record measured mesh profiles only, not an inferred reference scale.
            def lower_profiles(vertices,faces):
                tt=tree(vertices,faces)
                sections=[]
                for z0 in np.linspace(1.405,eye_z-.018,25):
                    q=vertices[(abs(vertices[:,2]-z0)<.0015)&(vertices[:,1]<mouth_y+.035)]
                    depth=ray_y(tt,0,float(z0))
                    sections.append(dict(z_mm=float(z0*1000),samples=int(len(q)),front_width_mm=float(np.ptp(q[:,0])*1000) if len(q)>1 else None,center_anterior_y_mm=None if depth is None else float(depth*1000)))
                return sections
            report["control_lower_face_profiles"]=lower_profiles(cp,cf);receipt()
            if cr.get("geometry_gate") and cr["aperture"]==control_vis:
                factors=np.ones(len(bp));history=[]
                for step in range(36):
                    extra=form_extra*factors[:,None];alt=control_delta+extra
                    set_delta(alt);p,f=arrays("Body")
                    ar,bad,hard=assess(p,f)
                    ar["iteration"]=step;history.append(ar.copy())
                    report["active_lower_face_trial"]={"history":history};receipt()
                    if ar.get("geometry_gate"):break
                    if bad is None or not attenuate(factors,bad,hard,scope=scope):break
                ar["history"]=history;ar["attenuated_vertices"]=int((scope&(factors<.999)).sum());ar["technical_gate"]=False
                if ar.get("geometry_gate"):
                    err=float(np.linalg.norm((p-bp)-alt,axis=1).max())
                    vis=aperture(p,f,"lower_face_trial_combined")
                    outside=float(np.linalg.norm((p-cp)[~scope],axis=1).max(initial=0))
                    form_actual=float(np.linalg.norm(p-cp,axis=1).max()*1000)
                    ar.update(writeback_error_mm=err*1000,visible_ray_samples=vis,control_aperture=control_vis,lower_face_max_delta_mm=form_actual,control_outside_lower_face_max_delta_mm=outside*1000,combined_delta_sha256=digest(alt.astype(np.float32)),lower_face_adjustment_sha256=digest(extra.astype(np.float32)))
                    ar["technical_gate"]=bool(err<3e-7 and outside<=3e-6 and form_actual>.05 and vis==control_vis)
                report["alternative_lower_face_trial"]=ar;report.pop("active_lower_face_trial",None);receipt()
                if ar["technical_gate"]:
                    assert ar["combined_delta_sha256"]=="f881cc89a7ab037f9ac8d5d2fb19dbfff90ce48fec6c9ab39deaff2f5da57007","IR06 exact alternative reproduction mismatch"
                    report["alternative_lower_face_profiles"]=lower_profiles(p,f);receipt()
                    for label,angle in (("front",0),("threequarter_left",45),("threequarter_right",-45),("profile_left",90),("profile_right",-90)):
                        render("lower_face_trial_"+label,angle)
                    render("lower_face_trial_uv",uv=True)
                    native_review(bp,p,bf,copies[names[-1]],eye_arrays,eye_roi,arrays,capture,review_render,receipt,report,"lower_face_trial")
                    assert {n:capture(n) for n in names[1:]}=={n:base[n] for n in names[1:]} and rig()==r0
                    ld=report.get("lash_reviews",{}).get("lower_face_trial",{})
                    ar["lash_renderable"]=ld.get("native_status")=="RENDERABLE_DIAGNOSTIC_NOT_APPROVED" and bool(ld.get("lash_restored"))
                    ar["reviewable"]=bool(ar["lash_renderable"])
                set_delta(np.zeros_like(bp));ar["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
                receipt();assert ar["neutral_restored"]
            else:
                report["lower_face_trial_blocker"]="Control failed expanded QA; no lower face alternative evaluated."
                set_delta(np.zeros_like(bp));assert {n:capture(n) for n in names}==base and rig()==r0
                receipt()
    else:
        report["integration_blocker"]="One or more independent fields failed full union QA; no complete combined candidate evaluated."
        receipt()
        # Useful partial whole-head comparison without pretending it contains
        # all three features. Never count partial output as an IR07 pass.
        if set(accepted)=={"nose","mouth"}:
            delta=accepted["nose"]+accepted["mouth"]
            set_delta(delta);p,f=arrays("Body")
            partial,_,_=assess(p,f)
            partial["scope"]="nose and mouth only; eye excluded; not a complete candidate"
            partial["delta_sha256"]=digest(delta.astype(np.float32))
            if partial.get("geometry_gate"):
                err=float(np.linalg.norm((p-bp)-delta,axis=1).max())
                vis=aperture(p,f,"partial_nose_mouth")
                partial.update(writeback_error_mm=err*1000,visible_ray_samples=vis)
                partial["diagnostic_gate"]=bool(err<3e-7 and vis==base_aperture and partial["max_delta_mm"]>.05)
                if partial["diagnostic_gate"]:
                    for label,angle in (("front",0),("threequarter_left",45),("threequarter_right",-45),("profile_left",90),("profile_right",-90)):
                        render("partial_nose_mouth_"+label,angle)
                    render("partial_nose_mouth_uv",uv=True)
            set_delta(np.zeros_like(bp))
            partial["neutral_restored"]={n:capture(n) for n in names}==base and rig()==r0
            report["partial_diagnostic"]=partial;receipt();assert partial["neutral_restored"]
finally:
    body.modifiers.remove(mod);bpy.data.objects.remove(helper,do_unlink=True);bpy.data.meshes.remove(data);bpy.data.node_groups.remove(ng)
    layer.material_override=old_override
    for n,val in cornea_visibility.items():actor(n).hide_render=val
    for n,val in light_visibility.items():actor(n).hide_render=val
    for ob in new_lights:bpy.data.objects.remove(ob,do_unlink=True)
    scene.world=old_world
    for n,val in visibility.items():actor(n).hide_render=val
    bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0 and sha(src)==expected
bpy.context.window.scene=source_scene;bpy.context.view_layer.update()
assert rig()==r0
report.update(status="IR07_CAMERA_SENSITIVITY_PENDING_REVIEW",source_unchanged=True,geometry_restored=True,rig_unchanged=True,visibility_restored=True,source_saved=False,nt01="NOT_PASSED",passing_trials=sum(bool(r["technical_gate"]) for r in report["trials"]))
receipt()
