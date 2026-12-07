"""H03-C: bounded inverse-profile Hermite transition study. Native v791, no production promotion."""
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
def fingerprint(v,f):
    return dict(vertices=len(v),triangles=len(f),world_sha256=digest(v),triangle_sha256=digest(f))
xs=np.array([-60,-45,-30,-15,0,15,30,45,60],dtype=float)/1000
zs=np.arange(1385,1501,1,dtype=float)/1000
eps=.00001
def scan(v,f,label):
    # BVH restricted to triangles intersecting the region of interest (not a topology edit).
    tri=v[f];keep=(tri[:,:,2].max(1)>=zs.min()-.002)&(tri[:,:,2].min(1)<=zs.max()+.002)&(tri[:,:,0].max(1)>=xs.min()-.002)&(tri[:,:,0].min(1)<=xs.max()+.002)
    selected=f[keep];assert len(selected)>0
    ids,inv=np.unique(selected,return_inverse=True);faces=inv.reshape(-1,3)
    bvh=BVHTree.FromPolygons(v[ids].tolist(),faces.tolist(),all_triangles=True,epsilon=0)
    rows=[]
    for x in xs:
        for z in zs:
            origin=Vector((float(x),-.35,float(z)));direction=Vector((0,1,0))
            hits=[]
            for _ in range(24):
                rem=.35-origin.y
                if rem<=0:break
                loc,n,idx,dist=bvh.ray_cast(origin,direction,rem)
                if loc is None:break
                hits.append([float(loc.y*1000),float(n.y)])
                origin=Vector((float(x),loc.y+eps,float(z)))
            rows.append(dict(stage=label,x_mm=round(x*1000),z_mm=round(z*1000),hits=hits,front_y_mm=hits[0][0] if hits else None))
    # A 4-mm chord residual is a broad-profile proxy, not a curvature or defect certification.
    residuals=[]
    for x in xs:
        rr=[r for r in rows if r["x_mm"]==round(x*1000)]
        for i in range(4,len(rr)-4):
            a,b,c=rr[i-4],rr[i],rr[i+4]
            if all(r["front_y_mm"] is not None for r in (a,b,c)) and 1397<=b["z_mm"]<=1480:
                residuals.append(dict(x_mm=b["x_mm"],z_mm=b["z_mm"],residual_mm=b["front_y_mm"]-.5*(a["front_y_mm"]+c["front_y_mm"]),front_y_mm=b["front_y_mm"],hit_count=len(b["hits"])))
    sorted_r=sorted(residuals,key=lambda r:abs(r["residual_mm"]),reverse=True)
    counts=[len(r["hits"]) for r in rows if 1397<=r["z_mm"]<=1480]
    summary=dict(stage=label,**fingerprint(v,f),rays=len(rows),roi_rays=len(counts),roi_hit_histogram={str(k):counts.count(k) for k in sorted(set(counts))},roi_more_than_two=sum(k>2 for k in counts),profile_residual_abs_p95_mm=float(np.percentile([abs(r["residual_mm"]) for r in residuals],95)) if residuals else None,largest_profile_residuals=sorted_r[:10])
    return summary,rows

before_summary,rows=scan(v32,f,"baseline")
# Fit z as a function of anterior depth s=-y, avoiding the nearly horizontal
# under-chin profile being mislabeled as abnormal by y(z) chord residual alone.
stations=np.array([-45,-30,-15,0,15,30,45],float)
curves=[];grid=np.arange(1385,1501,dtype=float);dz_grid=[]
for xx in stations:
    rr=[r for r in rows if r["x_mm"]==xx and r["front_y_mm"] is not None]
    zz=np.array([r["z_mm"] for r in rr],float);ss=-np.array([r["front_y_mm"] for r in rr],float)
    score=abs(ss[4:-4]-.5*(ss[:-8]+ss[8:]))
    idx=int(np.argmax(np.where((zz[4:-4]>=1397)&(zz[4:-4]<=1435),score,-1)))+4
    lo,hi=idx-6,idx+7
    assert zz[lo]>1390 and zz[hi]<1435 and np.all(np.diff(ss[lo-1:hi+2])>0)
    a,b=ss[lo],ss[hi];za,zb=zz[lo],zz[hi];slope=(zb-za)/(b-a)
    m0=(zz[lo+1]-zz[lo-1])/(ss[lo+1]-ss[lo-1])
    m1=(zz[hi+1]-zz[hi-1])/(ss[hi+1]-ss[hi-1])
    slopes=np.clip([m0,m1],0,3*slope);q=np.linalg.norm(slopes/slope)
    slopes*=min(1,3/max(q,1e-9));m0,m1=slopes
    t=(ss[lo:hi+1]-a)/(b-a)
    goal=(2*t**3-3*t**2+1)*za+(t**3-2*t**2+t)*(b-a)*m0+(-2*t**3+3*t**2)*zb+(t**3-t**2)*(b-a)*m1
    d=goal-zz[lo:hi+1]
    d[[0,-1]]=0
    dz_grid.append(np.interp(grid,zz[lo:hi+1],d,left=0,right=0))
    curves.append(dict(x_mm=float(xx),transition_z_mm=float(zz[idx]),anchor_z_mm=[float(za),float(zb)],anchor_depth_mm=[float(a),float(b)],endpoint_slopes=[float(m0),float(m1)],target_max_delta_mm=float(abs(d).max())))
# Smoothly interpolate adjacent profile recipes, taper lateral support.
def smooth(a,b,c):
    t=np.clip((a-b)/(c-b),0,1);return t*t*(3-2*t)
xm=x*1000;zm=z*1000
station_values=np.column_stack([np.interp(zm,grid,d) for d in dz_grid])
ix=np.clip(np.searchsorted(stations,xm)-1,0,len(stations)-2)
alpha=np.clip((xm-stations[ix])/(stations[ix+1]-stations[ix]),0,1)
alpha=alpha*alpha*(3-2*alpha)
d=(1-alpha)*station_values[np.arange(len(v)),ix]+alpha*station_values[np.arange(len(v)),ix+1]
d*=1-smooth(abs(xm),45,55)
d*=smooth(zm,1390,1396)
d[(zm<=1390)|(zm>=1435)]=0
d[(abs(xm)<38)&(zm>=1430)&(y<-.105)]=0
# Restrict to first anterior surface, including underside, excluding any back/inner shell.
tri=v32[f];keep=(tri[:,:,2].max(1)>=1.389)&(tri[:,:,2].min(1)<=1.436)&(tri[:,:,0].max(1)>=-.056)&(tri[:,:,0].min(1)<=.056)
sel=f[keep];ids,inv=np.unique(sel,return_inverse=True)
tree=BVHTree.FromPolygons(v32[ids].tolist(),inv.reshape(-1,3).tolist(),all_triangles=True)
for k in np.flatnonzero(abs(d)>1e-7):
    loc,n,_,_=tree.ray_cast(Vector((float(x[k]),-.35,float(z[k]))),Vector((0,1,0)),.7)
    if loc is None:d[k]=0
    else:d[k]*=1-float(smooth(abs(float(loc.y)-y[k])*1000,.25,3.0))
# Limited 1.8 mm, with global line search for affected triangle quality.
delta=np.zeros_like(v);delta[:,2]=np.clip(d,-1.8,1.8)/1000
active=np.linalg.norm(delta,axis=1)>0
assert active.sum()>50 and not np.any(delta[z<=1.39]) and not np.any(delta[z>=1.435])
edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
affected=np.any(active[f],axis=1);e=edges[np.any(active[edges],axis=1)]
def crosses(p):
    a=p[f[affected]];return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
c0=crosses(v);area0=np.linalg.norm(c0,axis=1);el0=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
assert np.all(area0>1e-14) and np.all(el0>1e-10)
attempts=[]
for fac in [1,.75,.5,.25,.125]:
    p=v+fac*delta;c1=crosses(p);area1=np.linalg.norm(c1,axis=1)
    ratio=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)/el0
    flips=int((np.einsum("ij,ij->i",c0,c1)<=0).sum())
    ok=bool(flips==0 and area1.min()>1e-14 and ratio.min()>.5 and ratio.max()<2)
    attempts.append(dict(factor=fac,normal_flips=flips,min_double_area_m2=float(area1.min()),edge_ratio_range=[float(ratio.min()),float(ratio.max())],passed=ok))
    if ok:break
(out/"profile_preflight.json").write_text(json.dumps(dict(curves=curves,attempts=attempts,active_vertices=int(active.sum()),scope="artist-parameterized profile fairing, not measured anatomy"),indent=2))
assert ok,"No bounded valid profile trial"
delta=(fac*delta).astype(np.float32);active=np.linalg.norm(delta,axis=1)>0
fixed=(z<=1.39)|(z>=1.645)
stats=dict(active_vertices=int(active.sum()),affected_triangles=int(affected.sum()),max_delta_mm=float(np.linalg.norm(delta,axis=1).max()*1000),factor=fac,attempts=attempts,curves=curves,method="inverse depth profile cubic Hermite, pinned endpoints, surface-only Z displacement",scope="Profile continuity experiment; not anatomical truth")
# Reuse local head-space delta integration verbatim, with actual evaluated index hash.
file=out.parent/"h03c_trial_delta.npy";np.save(file,delta)
helper=pathlib.Path(__file__).resolve().parents[1]/"specs/OCI_HEAD/tools/apply_head_local_delta.py"
spec=importlib.util.spec_from_file_location("retained_delta",helper);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
proof=mod.apply(dict(delta=str(file.resolve()),delta_sha256=sha(file).upper(),body_world_sha256=digest(v32).upper()))
after,ff=capture("Body");d=np.linalg.norm(after-v32,axis=1)
assert np.array_equal(ff,f) and d[fixed].max(initial=0)<=3e-6 and d[~active].max(initial=0)<=3e-6
for name in names[1:]:
    a0,b0=base[name];a1,b1=capture(name);assert np.array_equal(a0,a1) and np.array_equal(b0,b1),name
assert rig()==r0 and images()==im0 and sha(src)==expected
after_summary,after_rows=scan(after,ff,"trial")
# Matched-ray counts and both original profile residuals, not identity.
receipt=dict(profile_before=before_summary,profile_after=after_summary,status="TRIAL_TECHNICAL_GATES_PASS_NOT_ACCEPTED",source_sha256=expected,helper_sha256=sha(helper),delta_sha256=sha(file),geometry=stats,writeback=proof,frozen_vertices=int(fixed.sum()),frozen_max_delta_m=float(d[fixed].max(initial=0)),other_actor_meshes_unchanged=True,rig_unchanged=True,original_images_unchanged=True,source_unchanged=True,limitations=["No global self-intersection/collision check","Neutral pose only; no expression or pose certification","No production candidate saved or merged","Not a likeness metric"])
(out/"trial_report.json").write_text(json.dumps(receipt,indent=2))
# Same as previous native clay diagnostic, camera, settings.
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=512;scene.render.resolution_y=640;scene.render.image_settings.file_format="PNG"
cam=scene.camera;assert cam;cam.data.type="ORTHO";cam.data.ortho_scale=.36
target=Vector((0,-.045,1.525));angle=math.radians(35)
cam.location=target+Vector((math.sin(angle),-math.cos(angle),0))*.9
cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
def render(name):
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True);assert (out/(name+".png")).stat().st_size>0
render("jaw_profile_native")
clay=bpy.data.materials.new("DMV_DIAGNOSTIC_CLAY");clay.use_nodes=True
pr=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED");pr.inputs["Base Color"].default_value=(.42,.42,.42,1);pr.inputs["Roughness"].default_value=.65
bpy.context.view_layer.material_override=clay
render("jaw_profile_clay")
bpy.context.view_layer.material_override=None
assert sha(src)==expected
(out/"render_receipt.json").write_text(json.dumps(dict(status="RENDERED",source_sha256=expected,views=["jaw_profile_native","jaw_profile_clay"],resolution=[512,640],samples=12,source_saved=False),indent=2))
