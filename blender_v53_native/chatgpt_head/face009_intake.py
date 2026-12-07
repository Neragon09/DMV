"""Read-only inherited FACE009 compatibility and facial shape-key function probe."""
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

pkg=pathlib.Path(sys.argv[sys.argv.index("--")+2])
manifest=json.loads((pkg/"MANIFEST.json").read_text())
checks=[]
for a in manifest["included_in_git"]:
    p=pkg/a["name"]; raw=p.read_bytes()
    variants={"exact":raw}
    if p.suffix in (".md",".json",".py"):
        lf=raw.replace(b"\r\n",b"\n")
        variants.update(lf=lf,crlf=lf.replace(b"\n",b"\r\n"))
    matches=[name for name,b in variants.items() if len(b)==a["bytes"] and hashlib.sha256(b).hexdigest().upper()==a["sha256"].upper()]
    checks.append(dict(name=a["name"],actual_bytes=len(raw),manifest_bytes=a["bytes"],actual_sha256=hashlib.sha256(raw).hexdigest(),manifest_sha256=a["sha256"],verified_variants=matches,exact_match="exact" in matches))
(out/"package_integrity.json").write_text(json.dumps(dict(checks=checks,all_reconstructible=all(q["verified_variants"] for q in checks),scope="Byte verification or exact SHA reconstruction via line ending conversion; no files rewritten."),indent=2))
assert next(q for q in checks if q["name"]=="face009_fit_v002_delta.npy")["exact_match"],"Binary delta integrity failed"
# Even if text mismatches remain, compatibility read-only inspection may proceed; no code is executed or delta applied.

report=json.loads((pkg/"face009_fit_v002_report.json").read_text())
review=json.loads((pkg/"FACE009_fit_v002_review.json").read_text())
delta=np.load(pkg/"face009_fit_v002_delta.npy",allow_pickle=False)
assert delta.shape==v32.shape and np.isfinite(delta).all()
active=np.linalg.norm(delta,axis=1)>0;fixed=(z<=1.39)|(z>=1.645)
tri_hash=digest(f);body_hash=digest(v32)
expected_body=report["apply_helper_result"]["parameters"]["body_world_sha256"].lower()
review_body=review["accepted_operation"]["native_body_world_sha256"].lower()
anchors=[]
for name,a in report["post_apply_metrics"]["anchor_actuals"].items():
    k=a["vertex_id"];p=np.asarray(a["before_m"]);d0=np.asarray(a["actual_delta_mm"])
    anchors.append(dict(name=name,vertex_id=k,source_rounded_before_m=p.tolist(),canonical_before_m=v32[k].tolist(),coordinate_difference_mm=float(np.linalg.norm(v32[k]-p)*1000),delta_mm=(delta[k]*1000).tolist(),reported_delta_mm=d0.tolist()))
result=dict(status="BLOCKED_SOURCE_HASH_MISMATCH_NO_DELTA_APPLIED" if body_hash!=expected_body else "SOURCE_HASH_MATCH_OTHER_GATES_PENDING",package_checks=checks,package_all_reconstructible=all(q["verified_variants"] for q in checks),source_scene_sha256=expected,required_scene_sha256=review["source"]["sha256"],actual_body_world_sha256=body_hash,build_required_body_world_sha256=expected_body,review_native_body_world_sha256=review_body,hash_roles_require_reconciliation=expected_body!=review_body,actual_triangle_sha256=tri_hash,expected_triangle_sha256="b78bffed761be6d6c775e0de4be6589c7a36319546ada6994bc2ac4726b6f041",delta_sha256=sha(pkg/"face009_fit_v002_delta.npy"),delta_shape=list(delta.shape),delta_dtype=str(delta.dtype),active_vertices=int(active.sum()),max_delta_mm=float(np.linalg.norm(delta,axis=1).max()*1000),max_abs_dy_mm=float(abs(delta[:,1]).max()*1000),canonical_frozen_nonzero_vertices=int((fixed&active).sum()),anchor_comparisons=anchors,source_unchanged=sha(src)==expected,delta_applied=False,scope="Native compatibility only; anchor source coordinates rounded to five decimal places, not an exact source snapshot; no rebase or production save.")
(out/"FACE009_intake.json").write_text(json.dumps(result,indent=2))
# Independent facial controls audit: perturb each named legacy key, restore before moving to next.
rows=[]
for object_name,keynames in [("Body",["DMV_Standing_Mouth","DMV_Primary_3D_Face_v021","DMV_Origin1_Jaw_Width_v050"]),("DMV_CSG_Head_v289",["DMV_Jaw_Microfair_v673","DMV_Jaw_Microfair_v690"])]:
    ob=bpy.data.objects[object_name];ks=ob.data.shape_keys
    assert ks
    drivers=[d.data_path for d in ks.animation_data.drivers] if ks.animation_data else []
    for key_name in keynames:
        key=ks.key_blocks.get(key_name)
        if key is None:rows.append(dict(object=object_name,key=key_name,status="MISSING"));continue
        old=float(key.value);lo=float(key.slider_min);hi=float(key.slider_max)
        new=min(hi,old+.1) if old+.1<=hi else max(lo,old-.1)
        row=dict(object=object_name,key=key_name,original_value=old,trial_value=new,slider=[lo,hi],relative_key=key.relative_key.name,mute=key.mute,drivers=drivers)
        try:
            key.value=new;bpy.context.view_layer.update()
            observed=float(key.value);p,t=capture("Body");h,hf=capture("DMV_CSG_Head_v289")
            compatible=p.shape==v32.shape and np.array_equal(t,f)
            row.update(actual_value=observed,evaluated_body_topology_unchanged=bool(compatible),evaluated_head_topology_unchanged=bool(np.array_equal(hf,base["DMV_CSG_Head_v289"][1])))
            if compatible:
                d=np.linalg.norm(p-v32,axis=1)
                row.update(body_max_delta_mm=float(d.max()*1000),body_moved_vertices_over_1um=int((d>1e-6).sum()),frozen_max_delta_mm=float(d[fixed].max(initial=0)*1000))
            if h.shape==base["DMV_CSG_Head_v289"][0].shape:
                row["head_max_delta_mm"]=float(np.linalg.norm(h-base["DMV_CSG_Head_v289"][0],axis=1).max()*1000)
        finally:
            key.value=old;bpy.context.view_layer.update()
        p,t=capture("Body");h,hf=capture("DMV_CSG_Head_v289")
        row["restored_exact"]=bool(np.array_equal(p,v32) and np.array_equal(t,f) and np.array_equal(h,base["DMV_CSG_Head_v289"][0]) and np.array_equal(hf,base["DMV_CSG_Head_v289"][1]))
        rows.append(row)
        (out/"H06_shape_key_probe.json").write_text(json.dumps(dict(status="PROBE_IN_PROGRESS",tests=rows),indent=2))
        assert row["restored_exact"],row
assert rig()==r0 and images()==im0 and sha(src)==expected
(out/"H06_shape_key_probe.json").write_text(json.dumps(dict(status="PROBE_COMPLETE_SOURCE_RESTORED",tests=rows,source_unchanged=True,rig_unchanged=True,original_images_unchanged=True,scope="Temporary value perturbations only; no facial expression, collision, or production acceptance"),indent=2))
