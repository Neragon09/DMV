"""HEAD-005/H02: bounded iris material experiment on v791. No source save or new private images."""
import bpy,sys,json,pathlib,hashlib,numpy as np
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
src=pathlib.Path(bpy.data.filepath)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
expected="250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb"
assert sha(src)==expected and tuple(bpy.app.version)==(5,3,0)
def hash_array(a):return hashlib.sha256(a.tobytes()).hexdigest()
def mesh_sig(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    try:
        v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",v)
        m.calc_loop_triangles();f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
        M=np.asarray(ev.matrix_world);w=(v.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        return dict(vertices=len(w),triangles=len(f)//3,world_sha256=hash_array(w),triangles_sha256=hash_array(f))
    finally:ev.to_mesh_clear()
def rig_sig():
    a=bpy.data.objects["Armature"]
    return hashlib.sha256(json.dumps(dict(world=[list(r) for r in a.matrix_world],bones=[(b.name,[list(r) for r in b.matrix_local]) for b in a.data.bones],pose=[(b.name,[list(r) for r in b.matrix_basis]) for b in a.pose.bones]),sort_keys=True).encode()).hexdigest()
def image_sig():
    return {im.name:dict(colorspace=im.colorspace_settings.name,packed=[hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in im.packed_files]) for im in bpy.data.images}
names=["Body","DMV_CSG_Head_v289","DMV_Gray_Unitard","Eyes_v288","DMV_Cornea_Left_v288","DMV_Cornea_Right_v288","DMV_Origin_Aligned_Lashes_v658"]
base={n:mesh_sig(bpy.data.objects[n]) for n in names};rig=rig_sig();images=image_sig()
# Separate material edit from render-created transient image datablocks.
def compare_images(reference,current):
    missing=sorted(set(reference)-set(current))
    added=sorted(set(current)-set(reference))
    changed=[k for k in reference if k in current and reference[k]!=current[k]]
    return dict(missing=missing,added=[dict(name=k,source=bpy.data.images[k].source,type=bpy.data.images[k].type,packed=current[k]["packed"]) for k in added],changed=[dict(name=k,before=reference[k],after=current[k]) for k in changed])
def snapshot(label):
    curr={n:mesh_sig(bpy.data.objects[n]) for n in names}
    diff=compare_images(images,image_sig())
    return dict(label=label,geometry_equal=curr==base,geometry_changed=[n for n in names if curr[n]!=base[n]],rig_equal=rig_sig()==rig,source_equal=sha(src)==expected,images=diff,original_images_preserved=not(diff["missing"] or diff["changed"]),added_images_are_render_results=all(not a["packed"] and a["type"] in ("RENDER_RESULT","COMPOSITING") for a in diff["added"]))
eye=bpy.data.objects["Eyes_v288"];mat=bpy.data.materials["Iris.001"];nt=mat.node_tree
output=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
pr=output.inputs["Surface"].links[0].from_node;assert pr.type=="BSDF_PRINCIPLED"
sock=pr.inputs["Base Color"];original=sock.links[0].from_socket
assert original.node.name=="Image Texture.002"
assert [ob.name for ob in bpy.data.objects if any(s.material==mat for s in ob.material_slots)]==["Eyes_v288"]
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=384;scene.render.resolution_y=256
scene.render.image_settings.file_format="PNG"
cam=bpy.data.objects.new("DMV_H02_QA_camera",bpy.data.cameras.new("DMV_H02_QA_camera"));scene.collection.objects.link(cam);scene.camera=cam
target=Vector((0,-.115,1.525));cam.location=target+Vector((0,-.8,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=.15
def render(label):
    scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True)
    assert (out/(label+".png")).stat().st_size>0
checks=[]
render("qa_eye_baseline")
checks.append(snapshot("after_baseline_render"))
gain=nt.nodes.new("ShaderNodeVectorMath");gain.name="DMV_CHATGPT_H02_IRIS_GAIN";gain.operation="SCALE";gain.inputs["Scale"].default_value=1.5
nt.links.new(original,gain.inputs[0]);nt.links.new(gain.outputs["Vector"],sock)
bpy.context.view_layer.update()
checks.append(snapshot("after_material_edit_before_render"))
render("qa_eye_gain")
checks.append(snapshot("after_trial_render"))
nt.nodes.remove(gain);nt.links.new(original,sock);bpy.context.view_layer.update()
checks.append(snapshot("after_revert"))
# Explicitly evaluate original-data and transient-result criteria, never ignore changes to source images.
passed=all(c["geometry_equal"] and c["rig_equal"] and c["source_equal"] and c["original_images_preserved"] and c["added_images_are_render_results"] for c in checks)
(out/"H02_diagnostic.json").write_text(json.dumps(dict(status="PASS_ORIGINAL_DATA" if passed else "FAIL_ORIGINAL_DATA_OR_UNEXPECTED_TRANSIENT",checks=checks,scope="Independent reduced-resolution repeat of failed QA, no visual acceptance",source_sha256=expected),indent=2))
# Reload original before face diagnostic. Geometry-only clay override is for separation of shading vs shape.
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=512;scene.render.resolution_y=640
scene.render.image_settings.file_format="PNG"
cam=scene.camera;assert cam
cam.data.type="ORTHO";cam.data.ortho_scale=.36
import math
target=Vector((0,-.045,1.525));a=math.radians(35)
cam.location=target+Vector((math.sin(a),-math.cos(a),0))*.9
cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
body=bpy.data.objects["Body"]
materials=[]
for s in body.material_slots:
    m=s.material
    if not m: continue
    materials.append(dict(name=m.name,nodes=[dict(name=n.name,type=n.bl_idname) for n in m.node_tree.nodes] if m.use_nodes else []))
(out/"face_material_graph.json").write_text(json.dumps(materials,indent=2))
render("jaw_original")
# Override only rendered body material slots in a disposable in-memory scene; not production material.
clay=bpy.data.materials.new("DMV_DIAGNOSTIC_CLAY");clay.use_nodes=True
p=next(n for n in clay.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
p.inputs["Base Color"].default_value=(.42,.42,.42,1);p.inputs["Roughness"].default_value=.65
# Geometry Nodes may assign material later; override layer rather than change Body slots.
bpy.context.view_layer.material_override=clay
render("jaw_clay")
bpy.context.view_layer.material_override=None
assert sha(src)==expected
(out/"jaw_receipt.json").write_text(json.dumps(dict(status="DIAGNOSTIC_RENDER_ONLY",source_sha256=expected,view="35_degree",clay_scope="entire view layer material override; may affect transparency and hair appearance; no geometry or source edit",samples=12,resolution=[512,640],source_unchanged=True),indent=2))
assert passed,"Original data or unexpected transient changes; consult H02_diagnostic.json"
