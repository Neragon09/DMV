"""HEAD-002/003: native material edit/save/reopen smoke test and immutable close-up reference renders."""
import bpy, sys, json, pathlib, hashlib, math, numpy as np
from mathutils import Vector

out=pathlib.Path(sys.argv[sys.argv.index("--")+1]); out.mkdir(parents=True,exist_ok=True)
src=pathlib.Path(bpy.data.filepath)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
source_sha=sha(src)
assert source_sha=="250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb"
assert tuple(bpy.app.version)==(5,3,0)
def capture(name):
    ob=bpy.data.objects[name]; ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        co=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get("co",co)
        mat=np.asarray(ev.matrix_world); v=(co.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]).astype(np.float32)
        tri=np.empty(len(m.loop_triangles)*3,np.int32); m.loop_triangles.foreach_get("vertices",tri)
        return v,tri.reshape(-1,3)
    finally:ev.to_mesh_clear()
def rig():
    ob=bpy.data.objects["Armature"]
    r=dict(world=[list(row) for row in ob.matrix_world],bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,matrix=[list(row) for row in b.matrix_local]) for b in ob.data.bones],pose=[dict(name=b.name,matrix=[list(row) for row in b.matrix_basis]) for b in ob.pose.bones])
    return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
names=["Body","DMV_CSG_Head_v289","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"]
base={n:capture(n) for n in names}; r0=rig()
v,f=base["Body"]; fixed=(v[:,2]<=1.39)|(v[:,2]>=1.645); neck=(v[:,2]>=1.36)&(v[:,2]<=1.39)
head=bpy.data.objects["DMV_CSG_Head_v289"]
mats=[m for m in head.data.materials if m is not None]
assert mats
# Deliberate material edit on disposable copy, not a proposed visual improvement.
mat=mats[0]; old=list(mat.diffuse_color); new=old.copy(); new[0]=0.2 if abs(old[0]-0.2)>0.01 else 0.4
mat.diffuse_color=new; mat_name=mat.name
head["DMV_CHATGPT_ROUNDTRIP_TEST"]="disposable only"
copy=out.parent/"disposable_roundtrip.blend"
assert not copy.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,copy=True)
copy_sha=sha(copy)
bpy.ops.wm.open_mainfile(filepath=str(copy))
assert bpy.data.objects[head.name if False else "DMV_CSG_Head_v289"]["DMV_CHATGPT_ROUNDTRIP_TEST"]=="disposable only"
assert max(abs(a-b) for a,b in zip(bpy.data.materials[mat_name].diffuse_color,new))<1e-6
comparisons={}
for n,(p,t) in base.items():
    q,u=capture(n); same=p.shape==q.shape and np.array_equal(t,u)
    delta=float(np.linalg.norm(p-q,axis=1).max(initial=0)) if same else None
    comparisons[n]=dict(vertices=len(p),triangles=len(t),same_index_topology=bool(same),max_world_delta_m=delta,world_sha256=digest(p),triangles_sha256=digest(t))
    assert same and delta<=3e-6,(n,delta)
assert rig()==r0 and sha(src)==source_sha
receipt=dict(status="PASS_DISPOSABLE_EDIT_SAVE_REOPEN",source_sha256=source_sha,copy_sha256=copy_sha,copy_bytes=copy.stat().st_size,edit=dict(material=mat_name,property="diffuse_color",before=old,after=new),geometry=comparisons,rig_unchanged=True,frozen_body_vertices=int(fixed.sum()),neck_band_vertices=int(neck.sum()),source_unchanged=True,scope="Native edit/save/reopen smoke test, not a facial correction")
(out/"roundtrip.json").write_text(json.dumps(receipt,indent=2))
# Restore original before render; do not expose full modified scene in public artifact.
bpy.ops.wm.open_mainfile(filepath=str(src))
copy.unlink()
scene=bpy.context.scene
scene.render.engine="CYCLES"; scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_x=512;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
cam=scene.camera; assert cam
cam.data.type="ORTHO";cam.data.ortho_scale=.36
target=Vector((0,-.045,1.525))
# Same camera scale, center, and native studio lights for all views.
for label,angle in [("front",0),("three_quarter",35),("right",90)]:
    a=math.radians(angle); cam.location=target+Vector((math.sin(a),-math.cos(a),0))*.9
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/f"head_{label}.png")
    bpy.ops.render.render(write_still=True)
    assert (out/f"head_{label}.png").stat().st_size>0
assert sha(src)==source_sha
(out/"render_receipt.json").write_text(json.dumps(dict(status="PASS_NATIVE_BASELINE_RENDER",source_sha256=source_sha,views=["front","three_quarter","right"],resolution=[512,640],samples=12,engine="CYCLES_CPU",ortho_scale_m=.36,source_saved=False),indent=2))
