"""NT-01 native baseline evidence. Diagnostic only; no identity acceptance or source save.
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
    return dict(type=cam.data.type,world_matrix=[list(row) for row in cam.matrix_world],lens_mm=cam.data.lens,sensor_width_mm=cam.data.sensor_width,ortho_scale=cam.data.ortho_scale,shift=[cam.data.shift_x,cam.data.shift_y],resolution=[scene.render.resolution_x,scene.render.resolution_y])
original_camera=cam_info()
hair_names=["DMV_Explicit_origin1_veil_v772","DMV_Explicit_left_sweep_v772","DMV_Explicit_posterior_v772"]
# Inventory the actual scene before visibility changes. Do not hide eyebrows or lashes.
inventory=[dict(name=o.name,type=o.type,hide_render=bool(o.hide_render)) for o in scene.objects if o.type in ("CURVES","CURVE","HAIR") or "hair" in o.name.lower()]
report=dict(status="IN_PROGRESS_NOT_IDENTITY_APPROVAL",source_sha256=expected,reference_sha256="43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab",original_camera=original_camera,hair_inventory=inventory,base_geometry=base,views=[],reference_angle="NOT_CALIBRATED",nt01="NOT_CHECKED",limitations=["Orthographic engineering views are not the original photo camera.","Hair-off clay views need human inspection; cornea opacity may differ under clay override.","No identity claim from mesh hashes."])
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
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_x=512;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
scene.render.use_compositing=False;scene.render.use_sequencer=False;scene.render.film_transparent=True
cam.data.type="ORTHO";cam.data.ortho_scale=.36;cam.data.shift_x=0;cam.data.shift_y=0
target=Vector((0,-.045,1.525))
clay=bpy.data.materials.new("DMV_NT01_CLAY_DIAGNOSTIC");clay.use_nodes=True
p=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
p.inputs["Base Color"].default_value=(.42,.42,.42,1);p.inputs["Roughness"].default_value=.65
layer=bpy.context.view_layer;old_override=layer.material_override;layer.material_override=clay
try:
    # Standard views plus near-frontal camera hypotheses, not measured photo pose.
    views=[("front",0,0,0),("yaw_plus_45",45,0,0),("yaw_minus_45",-45,0,0),("yaw_plus_90",90,0,0),("yaw_minus_90",-90,0,0),
           ("hyp_a",-10,0,8),("hyp_b",10,0,8),("hyp_c",0,5,8),("hyp_d",0,-5,8),("hyp_e",0,0,-8)]
    for label,angle,pitch,roll in views:
        a,b=math.radians(angle),math.radians(pitch)
        cam.location=target+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*.9
        q=(target-cam.location).to_track_quat("-Z","Y") @ Quaternion((0,0,1),math.radians(roll))
        cam.rotation_euler=q.to_euler()
        bpy.context.view_layer.update()
        path=out/(label+".png");scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert path.is_file() and path.stat().st_size>0
        report["views"].append(dict(label=label,yaw_deg=angle,pitch_deg=pitch,roll_deg=roll,sha256=sha(path),bytes=path.stat().st_size,camera=cam_info()))
        receipt()
finally:
    layer.material_override=old_override
    for n,val in visibility.items():scene.objects[n].hide_render=val
    bpy.context.view_layer.update()
assert {n:capture(n) for n in names}==base and rig()==r0 and sha(src)==expected
report.update(status="DIAGNOSTIC_RENDERS_COMPLETE_REVIEW_PENDING",source_unchanged=True,geometry_unchanged=True,rig_unchanged=True,visibility_restored=True,source_saved=False)
receipt()
