"""Fresh Blender process verification of PS07 local candidate. No source mutation."""
import bpy,sys,json,pathlib,hashlib,numpy as np
out=pathlib.Path(sys.argv[sys.argv.index("--")+1])
receipt=out/"nt01_receipt.json"
r=json.loads(receipt.read_text());c=r["candidate"]
p=pathlib.Path(bpy.data.filepath)
with p.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==c["sha256"]
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
def geo(ob,m,M):
    m.calc_loop_triangles()
    co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
    M=np.asarray(M);v=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
    f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
    return dict(vertices=len(v),triangles=len(f)//3,world_sha256=digest(v),triangle_sha256=digest(f))
assert bpy.context.scene.name==c["source_scene"]
deps=bpy.context.evaluated_depsgraph_get()
for n,expected in c["source_geometry"].items():
    ob=bpy.data.objects[n];ev=ob.evaluated_get(deps);m=ev.to_mesh()
    try:assert geo(ob,m,ev.matrix_world)==expected,n
    finally:ev.to_mesh_clear()
o=bpy.data.objects["Armature"]
rig=hashlib.sha256(json.dumps(dict(world=[list(x) for x in o.matrix_world],bones=[(b.name,[list(x) for x in b.matrix_local]) for b in o.data.bones],pose=[(b.name,[list(x) for x in b.matrix_basis]) for b in o.pose.bones]),sort_keys=True).encode()).hexdigest()
assert rig==c["source_rig_sha256"]
sc=bpy.data.scenes[c["sculpt_scene"]]
for n,q in c["copies"].items():
    ob=sc.objects[q];assert not ob.modifiers and ob["neutral_only"]
    actual=geo(ob,ob.data,ob.matrix_world)
    expected=c["expected_geometry"][n]
    c.setdefault("reopen_checks",{})[n]={"actual":actual,"expected":expected,"matrix_world":[list(x) for x in ob.matrix_world],"exact_match":actual==expected}
    receipt.write_text(json.dumps(r,indent=2))
    assert actual==expected,q
c["status"]="FRESH_PROCESS_REOPEN_GEOMETRY_PASS_NEUTRAL_ONLY"
receipt.write_text(json.dumps(r,indent=2))
