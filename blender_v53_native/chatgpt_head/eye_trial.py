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
eye=bpy.data.objects["Eyes_v288"]; mat=bpy.data.materials["Iris.001"]
assert mat in [s.material for s in eye.material_slots] and mat.use_nodes
users=[ob.name for ob in bpy.data.objects if hasattr(ob,"material_slots") and any(s.material==mat for s in ob.material_slots)]
assert users==["Eyes_v288"],users
def socket_info(s):
    row={"name":s.name,"identifier":s.identifier,"links":[[l.from_node.name,l.from_socket.identifier] for l in s.links]}
    if hasattr(s,"default_value"):
        v=s.default_value
        try: row["default"]=list(v)
        except TypeError:
            if isinstance(v,(int,float,str,bool)):row["default"]=v
    return row
def describe(m):
    return dict(name=m.name,nodes=[dict(name=n.name,type=n.bl_idname,inputs=[socket_info(s) for s in n.inputs],image=n.image.name if n.type=="TEX_IMAGE" and n.image else None) for n in m.node_tree.nodes] if m.use_nodes else [])
audit=[describe(m) for m in [s.material for s in eye.material_slots if s.material]+[bpy.data.objects["DMV_Cornea_Left_v288"].material_slots[0].material]]
(out/"shader_audit.json").write_text(json.dumps(audit,indent=2))
nt=mat.node_tree
outputs=[n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output]
assert len(outputs)==1 and len(outputs[0].inputs["Surface"].links)==1
pr=outputs[0].inputs["Surface"].links[0].from_node
assert pr.type=="BSDF_PRINCIPLED",pr.type
sock=pr.inputs["Base Color"]; assert len(sock.links)<=1
original=sock.links[0].from_socket if sock.links else None
old=tuple(sock.default_value)
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.cycles.seed=0
scene.render.threads_mode="FIXED";scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.resolution_x=768;scene.render.resolution_y=512
scene.render.image_settings.file_format="PNG"
cam=bpy.data.objects.new("DMV_H02_diagnostic_camera",bpy.data.cameras.new("DMV_H02_diagnostic_camera"));scene.collection.objects.link(cam);scene.camera=cam
target=Vector((0,-.115,1.525));cam.location=target+Vector((0,-.8,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=.15
def render(label):
    scene.render.filepath=str(out/(label+".png"));bpy.ops.render.render(write_still=True)
    assert (out/(label+".png")).stat().st_size>0
render("eye_baseline")
# Maintain source texture and alpha. Only bounded linear RGB gain on iris.
gain=nt.nodes.new("ShaderNodeVectorMath");gain.name="DMV_CHATGPT_H02_IRIS_GAIN";gain.operation="SCALE";gain.inputs["Scale"].default_value=1.5
if original:
    nt.links.new(original,gain.inputs[0])
else:
    gain.inputs[0].default_value=old[:3]
nt.links.new(gain.outputs["Vector"],sock)
bpy.context.view_layer.update()
render("eye_trial_gain150")
after={n:mesh_sig(bpy.data.objects[n]) for n in names}
assert after==base and rig_sig()==rig and image_sig()==images and sha(src)==expected
receipt=dict(status="TRIAL_RENDERED_NOT_VISUALLY_ACCEPTED",source_sha256=expected,material=mat.name,material_users=users,source_socket=[original.node.name,original.identifier] if original else None,source_default=old,operation="linear RGB scale on iris base color",gain=1.5,geometry_and_topology_unchanged=True,rig_unchanged=True,packed_images_unchanged=True,source_unchanged=True,geometry=after,render=dict(resolution=[768,512],samples=24,seed=0,ortho_scale=.15,views=["eye_baseline","eye_trial_gain150"]),limitations=["No collision or identity approval","No candidate .blend saved: reproducible material operation only","No claim that this replaces Local FACE002"])
(out/"trial.json").write_text(json.dumps(receipt,indent=2))
