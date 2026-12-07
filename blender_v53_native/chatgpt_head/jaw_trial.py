"""H03 bounded ridge-specific normal correction. Reuses native head-bound delta applicator.
No source file edits; not a full collision, likeness, or pose test."""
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
# Use actual 35-degree diagnostic projection. Brush centered on visible under-jaw line;
# no inference of true anatomy from pixels. Mirror region for symmetry, exclude mouth and neck.
a=math.radians(35);scale=640/.36
u=256+(np.cos(a)*abs(x)+np.sin(a)*(y+.045))*scale
w=320-(z-1.525)*scale
def smooth(t,lo,hi):
    q=np.clip((t-lo)/(hi-lo),0,1);return q*q*(3-2*q)
brush=1-smooth(np.sqrt(((u-258)/105)**2+((w-487)/60)**2),.55,1)
region=brush*smooth(z,1.397,1.414)*(1-smooth(z,1.46,1.48))*(1-smooth(y,-.045,.015))*(1-smooth(abs(x),.065,.085))
# Protect anterior lip/chin identity landmarks; keep chin contour rather than reshape whole lower face.
region[(z<=1.39)|(z>=1.48)|((abs(x)<.038)&(z>=1.43)&(y<-.105))]=0
edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
s=np.r_[edges[:,0],edges[:,1]];t=np.r_[edges[:,1],edges[:,0]]
degree=np.bincount(s,minlength=len(v))
def lap(p):
    return np.column_stack([np.bincount(s,weights=p[t,j],minlength=len(v)) for j in range(3)])/np.maximum(degree[:,None],1)-p
def normal(p):
    tri=p[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    n=np.zeros_like(p)
    for j in range(3):np.add.at(n,f[:,j],cross)
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-15)
n0=normal(v);curv=np.einsum("ij,ij->i",lap(v),n0)
roi=region>.1;assert roi.sum()>100
qlo,qhi=np.percentile(abs(curv[roi]),[70,95]);assert qhi>qlo
# Restrict normal movement to measured ridge outliers and short geodesic neighbourhood.
seed=smooth(abs(curv),qlo,qhi)*(region>0)
for i in range(3):
    grow=seed.copy();np.maximum.at(grow,s,seed[t]*.7);seed=grow
weight=seed*region;weight[weight<.01]=0
active=weight>0;assert active.sum()>30
p=v.copy();cap=.0006
for i in range(12):
    L=lap(p);n=normal(p);height=np.einsum("ij,ij->i",L,n)
    p+=.30*weight[:,None]*height[:,None]*n
    d=p-v;p=v+d*np.minimum(1,cap/np.maximum(np.linalg.norm(d,axis=1),1e-15))[:,None]
delta=(p-v).astype(np.float32);assert np.all(delta[~active]==0)
assert not np.any(delta[z<=1.39]) and not np.any(delta[z>=1.48])
fixed=(z<=1.39)|(z>=1.645)
# Measure geometry before any writeback, retain full precision diagnostics.
def tri_cross(p):
    q=p[f];return np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
affected=np.any(active[f],axis=1)
c0=tri_cross(v)[affected];c1=tri_cross(p)[affected]
area0=np.linalg.norm(c0,axis=1);area1=np.linalg.norm(c1,axis=1)
assert np.all(area0>1e-14) and np.all(area1>1e-14)
flips=int(np.sum(np.einsum("ij,ij->i",c0,c1)<=0))
sel=np.any(active[edges],axis=1);e=edges[sel]
ratio=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)/np.maximum(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1),1e-15)
before_abs=np.abs(curv[active]);after_abs=np.abs(np.einsum("ij,ij->i",lap(p),normal(p))[active])
stats=dict(roi_vertices=int(roi.sum()),active_vertices=int(active.sum()),affected_triangles=int(affected.sum()),curvature_proxy_threshold_mm=[float(qlo*1000),float(qhi*1000)],proxy_p95_mm_before=float(np.percentile(before_abs,95)*1000),proxy_p95_mm_after=float(np.percentile(after_abs,95)*1000),max_delta_mm=float(np.linalg.norm(delta,axis=1).max()*1000),normal_flips=flips,edge_ratio_range=[float(ratio.min()),float(ratio.max())],min_affected_triangle_double_area_m2=float(area1.min()),method="normal-only local ridge relaxation, measured normal-Laplacian outlier weights, cap 0.6mm",scope="proxy not intrinsic curvature or identity metric")
(out/"geometry_preflight.json").write_text(json.dumps(stats,indent=2))
assert flips==0 and ratio.min()>.5 and ratio.max()<2
# Reuse local head-space delta integration verbatim, with actual evaluated index hash.
file=out.parent/"h03_trial_delta.npy";np.save(file,delta)
helper=pathlib.Path(__file__).resolve().parents[1]/"specs/OCI_HEAD/tools/apply_head_local_delta.py"
spec=importlib.util.spec_from_file_location("retained_delta",helper);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
proof=mod.apply(dict(delta=str(file.resolve()),delta_sha256=sha(file).upper(),body_world_sha256=digest(v32).upper()))
after,ff=capture("Body");d=np.linalg.norm(after-v32,axis=1)
assert np.array_equal(ff,f) and d[fixed].max(initial=0)<=3e-6 and d[~active].max(initial=0)<=3e-6
for name in names[1:]:
    a0,b0=base[name];a1,b1=capture(name);assert np.array_equal(a0,a1) and np.array_equal(b0,b1),name
assert rig()==r0 and images()==im0 and sha(src)==expected
receipt=dict(status="TRIAL_TECHNICAL_GATES_PASS_NOT_ACCEPTED",source_sha256=expected,helper_sha256=sha(helper),delta_sha256=sha(file),geometry=stats,writeback=proof,frozen_vertices=int(fixed.sum()),frozen_max_delta_m=float(d[fixed].max(initial=0)),other_actor_meshes_unchanged=True,rig_unchanged=True,original_images_unchanged=True,source_unchanged=True,limitations=["No global self-intersection/collision check","Neutral pose only; no expression or pose certification","No production candidate saved or merged","Not a likeness metric"])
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
render("jaw_trial_native")
clay=bpy.data.materials.new("DMV_DIAGNOSTIC_CLAY");clay.use_nodes=True
pr=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED");pr.inputs["Base Color"].default_value=(.42,.42,.42,1);pr.inputs["Roughness"].default_value=.65
bpy.context.view_layer.material_override=clay
render("jaw_trial_clay")
bpy.context.view_layer.material_override=None
assert sha(src)==expected
(out/"render_receipt.json").write_text(json.dumps(dict(status="RENDERED",source_sha256=expected,views=["jaw_trial_native","jaw_trial_clay"],resolution=[512,640],samples=12,source_saved=False),indent=2))
