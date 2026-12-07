"""Read-only native scene audit. Run via Blender 5.3 in background, autoexec disabled."""
import bpy, json, sys, pathlib, hashlib
from mathutils import Vector

def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

args = sys.argv[sys.argv.index("--")+1:]
out = pathlib.Path(args[0])
mode = args[1]
out.mkdir(parents=True, exist_ok=True)
src = pathlib.Path(bpy.data.filepath)
before = sha(src)
assert tuple(bpy.app.version) == (5,3,0), bpy.app.version_string
scene = bpy.context.scene
if mode == "audit":
    dg = bpy.context.evaluated_depsgraph_get()
    objects = []
    for ob in scene.objects:
        row = dict(name=ob.name, type=ob.type, hidden_render=ob.hide_render,
                   modifiers=[dict(name=m.name,type=m.type,show_render=m.show_render) for m in ob.modifiers])
        if ob.type == "MESH":
            row.update(vertices=len(ob.data.vertices), polygons=len(ob.data.polygons),
                       material_slots=[s.name for s in ob.material_slots])
            points = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
            row["world_bbox_m"] = [[min(p[i] for p in points),max(p[i] for p in points)] for i in range(3)]
            ev = ob.evaluated_get(dg)
            mesh = ev.to_mesh()
            try:
                row["evaluated_vertices"] = len(mesh.vertices)
                row["evaluated_polygons"] = len(mesh.polygons)
            finally:
                ev.to_mesh_clear()
        elif ob.type == "ARMATURE":
            row["bones"] = len(ob.data.bones)
        elif ob.type == "CURVES":
            row["curves"] = len(ob.data.curves)
            row["points"] = len(ob.data.points)
        objects.append(row)
    images = [dict(name=i.name, size=list(i.size), packed=bool(i.packed_file or len(i.packed_files)),source=i.source) for i in bpy.data.images]
    report = dict(status="NATIVE_READ_OK", version=bpy.app.version_string,
                  build_hash=bpy.app.build_hash.decode(errors="replace"), source=src.name,
                  source_sha256=before, scene=scene.name, camera=scene.camera.name if scene.camera else None,
                  engine=scene.render.engine, objects=objects, images=images,
                  counts={k:len(getattr(bpy.data,k)) for k in ("scenes","objects","meshes","materials","images","armatures","curves","hair_curves","cameras","lights","node_groups","libraries") if hasattr(bpy.data,k)},
                  limitations=["Native scene intake only; no independent geometry, identity or collision acceptance","No source save; no project scripts or autoexec"])
    assert sha(src)==before
    (out/"scene_audit.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print("DMV_NATIVE_READ_OK", src.name, len(objects), flush=True)
elif mode == "render":
    assert scene.camera is not None, "No saved camera"
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_percentage=100
    w,h=scene.render.resolution_x,scene.render.resolution_y
    scale=768/max(w,h)
    scene.render.resolution_x=max(1,round(w*scale))
    scene.render.resolution_y=max(1,round(h*scale))
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath=str(out/"native_preview.png")
    bpy.ops.render.render(write_still=True)
    assert (out/"native_preview.png").stat().st_size>0
    assert sha(src)==before
    (out/"render_receipt.json").write_text(json.dumps(dict(status="RENDER_OK",source_sha256=before,version=bpy.app.version_string,engine="CYCLES",device="CPU",samples=8,dimensions=[scene.render.resolution_x,scene.render.resolution_y],camera=scene.camera.name,source_saved=False),indent=2))
else:
    raise ValueError(mode)
