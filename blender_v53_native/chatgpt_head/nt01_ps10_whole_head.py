"""PS10: inspect actual reopened PS09 candidate, compare whole-head forms.
Read-only analysis of candidate and source scenes, no save or pose use.
Run only after exact fresh-process reopen QA. Metrics describe meshes, not
measured anatomy. Rear/top views have no independent reference.
"""
import bpy,sys,pathlib,json,hashlib,math,numpy as np
from mathutils import Vector,Matrix
out=pathlib.Path(sys.argv[sys.argv.index("--")+1])
rp=out/"nt01_receipt.json"
r=json.loads(rp.read_text());c=r["candidate"]
assert c["status"]=="FRESH_PROCESS_REOPEN_GEOMETRY_PASS_NEUTRAL_ONLY"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
assert sha(pathlib.Path(bpy.data.filepath))==c["sha256"]
source=bpy.data.scenes[c["source_scene"]];sculpt=bpy.data.scenes[c["sculpt_scene"]]
assert bpy.context.window is not None
def activate(sc):
    bpy.context.window.scene=sc;bpy.context.view_layer.update()
def geom(sc,n):
    activate(sc);ob=sc.objects[n];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
        M=np.asarray(ev.matrix_world);p=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
        return p,f.reshape(-1,3)
    finally:ev.to_mesh_clear()
p,f=geom(source,"Body");q,g=geom(sculpt,c["copies"]["Body"])
assert digest(p)==c["source_geometry"]["Body"]["world_sha256"]
assert digest(f)==c["source_geometry"]["Body"]["triangle_sha256"]
assert digest(q)==c["expected_geometry"]["Body"]["world_sha256"]
assert digest(g)==c["expected_geometry"]["Body"]["triangle_sha256"]
assert np.array_equal(f,g) and p.shape==q.shape
head=p[p[:,2]>1.39];assert len(head)>100
zmin=1.39;zmax=float(head[:,2].max());assert zmax>1.55
edges=np.unique(np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1),axis=0)
def section(a,z):
    # Exact mesh-edge/plane intersections, not selected vertex samples.
    u=a[edges[:,0]].astype(float);v=a[edges[:,1]].astype(float)
    hit=((u[:,2]<=z)&(v[:,2]>z))|((v[:,2]<=z)&(u[:,2]>z))
    u=u[hit];v=v[hit]
    if not len(u):return {"intersections":0}
    t=(z-u[:,2])/(v[:,2]-u[:,2]);xy=u[:,:2]+t[:,None]*(v[:,:2]-u[:,:2])
    lo=xy.min(0);hi=xy.max(0)
    return {"intersections":int(len(xy)),"width_mm":float((hi[0]-lo[0])*1000),"depth_mm":float((hi[1]-lo[1])*1000),"left_x_mm":float(lo[0]*1000),"right_x_mm":float(hi[0]*1000),"front_y_mm":float(lo[1]*1000),"back_y_mm":float(hi[1]*1000)}
d=np.linalg.norm(q.astype(float)-p.astype(float),axis=1)
bands=[]
for lo,hi in zip(np.linspace(zmin,zmax,9)[:-1],np.linspace(zmin,zmax,9)[1:]):
    mask=(p[:,2]>=lo)&(p[:,2]<=hi)
    bands.append({"z_range_mm":[float(lo*1000),float(hi*1000)],"vertices":int(mask.sum()),"moved":int((d[mask]>1e-8).sum()),"max_delta_mm":float(d[mask].max(initial=0)*1000)})
r["whole_head_review"]={"status":"IN_PROGRESS","source_candidate_exact_hashes":True,"same_triangles":True,"height_domain_mm":[zmin*1000,zmax*1000],"baseline_height_band_deltas":bands,"sections":[{"z_mm":float(z*1000),"source":section(p,z),"candidate":section(q,z)} for z in np.linspace(zmin+.006,zmax-.004,16)],"views":[],"limitations":["Cross-section extents describe evaluated Body mesh; they may include neck and ears, not semantic landmarks.","Rear and top are anatomy plausibility only; no independent reference.","UV camera is retained projection, not calibrated photo pose.","Neither this comparison nor exact hash validation establishes identity or production readiness."]}
review=r["whole_head_review"]
def receipt():rp.write_text(json.dumps(r,indent=2))
receipt()
target=Vector((0,float((head[:,1].min()+head[:,1].max())/2),float((zmin+zmax)/2)))
scale=max(.34,(zmax-zmin)*1.35,float(np.ptp(head[:,0]))*1.30,float(np.ptp(head[:,1]))*1.30)
clay=bpy.data.materials.new("PS10_WHOLE_HEAD_CLAY");clay.use_nodes=True
shader=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value=(.42,.42,.42,1);shader.inputs["Roughness"].default_value=.65
uv=Matrix(((.979474517908724,-.197637851905376,.03960995154883462,.03410968262936022),(.0754722481101956,.17737529875812208,-.981245098411024,-.642880282592844),(.1869053464528652,.9640940218073625,.18865075823499622,1.4845271322407056),(0,0,0,1)))
def run_scene(sc,label,visible):
    activate(sc)
    for ob in sc.objects:ob.hide_render=ob.name not in visible
    camd=bpy.data.cameras.new("PS10_"+label);cam=bpy.data.objects.new("PS10_"+label,camd);sc.collection.objects.link(cam);sc.camera=cam
    world=bpy.data.worlds.new("PS10_"+label);world.use_nodes=True
    bg=world.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.18,.18,.18,1);bg.inputs["Strength"].default_value=.35;sc.world=world
    for name,offset,energy,size in [("key",(-.5,-.7,.5),45,.45),("fill",(.5,-.5,.15),15,.6),("rim",(.1,.4,.45),30,.4),("rear_fill",(-.4,.6,.4),12,.55)]:
        ld=bpy.data.lights.new("PS10_"+label+"_"+name,"AREA");ld.energy=energy;ld.shape="DISK";ld.size=size
        light=bpy.data.objects.new(ld.name,ld);sc.collection.objects.link(light);light.location=target+Vector(offset);light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.material_override=clay
    sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.cycles.seed=0
    sc.render.threads_mode="FIXED";sc.render.threads=4;sc.render.resolution_percentage=100;sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
    sc.render.use_border=False;sc.render.use_compositing=False;sc.render.use_sequencer=False;sc.render.film_transparent=True;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=0;sc.view_settings.gamma=1
    for tag,yaw,pitch in [("front",0,0),("threequarter_l",45,0),("threequarter_r",-45,0),("profile_l",90,0),("profile_r",-90,0),("rear",180,0),("top_oblique",0,75),("uv",0,0)]:
        if tag=="uv":
            camd.type="PERSP";camd.sensor_fit="HORIZONTAL";camd.sensor_width=36;camd.lens=49.971046447753906;camd.shift_x=.0027506656479090452;camd.shift_y=-.0022148399148136377;cam.matrix_world=uv
            sc.render.resolution_x=612;sc.render.resolution_y=915
        else:
            a,b=math.radians(yaw),math.radians(pitch)
            camd.type="ORTHO";camd.ortho_scale=scale;camd.sensor_fit="VERTICAL";camd.shift_x=camd.shift_y=0
            cam.location=target+.9*Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
            sc.render.resolution_x=640;sc.render.resolution_y=800
        bpy.context.view_layer.update()
        path=out/("ps10_"+label+"_"+tag+".png");sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert path.is_file() and path.stat().st_size>0
        review["views"].append({"label":path.stem,"sha256":sha(path),"bytes":path.stat().st_size,"camera_matrix":[list(x) for x in cam.matrix_world],"ortho_scale":camd.ortho_scale,"camera_type":camd.type})
        receipt()
run_scene(source,"source",set(c["copies"]))
run_scene(sculpt,"candidate",set(c["copies"].values()))
# No file save; verify file hash still exact.
assert sha(pathlib.Path(bpy.data.filepath))==c["sha256"]
review.update(status="WHOLE_HEAD_REVIEW_PENDING_VISUAL_DECISION",candidate_file_unchanged=True,view_count=len(review["views"]))
receipt()
