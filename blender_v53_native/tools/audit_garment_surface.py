"""Read-only self-intersection audit on the actual evaluated garment volume."""
import bpy,numpy as np,json,hashlib,sys,argparse
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[4];parser=argparse.ArgumentParser();parser.add_argument('--scene',required=True);parser.add_argument('--output',required=True);parser.add_argument('--garment',default='DMV_Gray_Unitard');parser.add_argument('--stage',choices=['final','pre_solidify'],default='final');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[]);source=root/args.scene;sha=hashlib.sha256(source.read_bytes()).hexdigest().upper();bpy.ops.wm.open_mainfile(filepath=str(source));cloth=bpy.data.objects[args.garment]
if args.stage=='pre_solidify':
    active=list(cloth.modifiers);index=next((i for i,m in enumerate(active) if m.type=='SOLIDIFY' and m.show_viewport),None)
    assert index is not None,'No active Solidify to isolate'
    for m in active[index:]:m.show_viewport=False
bpy.context.view_layer.update();ev=cloth.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();v=np.array([ev.matrix_world@p.co for p in mesh.vertices]);f=np.array([t.vertices[:]for t in mesh.loop_triangles]);ev.to_mesh_clear();tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);sets=[set(t)for t in f];pairs=[(i,j)for i,j in tree.overlap(tree)if i<j and not sets[i]&sets[j]];strict=[]
for i,j in pairs:
    x,y=v[f[i]],v[f[j]];na=np.cross(x[1]-x[0],x[2]-x[0]);nb=np.cross(y[1]-y[0],y[2]-y[0]);la,lb=np.linalg.norm(na),np.linalg.norm(nb)
    if min(la,lb)<1e-12:continue
    da=(y-x[0])@(na/la);db=(x-y[0])@(nb/lb);depth=min(-da.min(),da.max(),-db.min(),db.max())
    if depth>.00005:strict.append({'pair':[i,j],'excursion_mm':float(depth*1000),'center_cm':((x.mean(0)+y.mean(0))*50).tolist()})
area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);degen=int((area<1e-12).sum());r={'status':'PASS'if not strict and not degen else'FAIL','source_scene':args.scene,'source_scene_sha256':sha,'stage':args.stage,'diagnostic_only':args.stage!='final','tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'strict_crossing_center_bounds_cm':{'min':np.min([q['center_cm'] for q in strict],axis=0).tolist(),'max':np.max([q['center_cm'] for q in strict],axis=0).tolist()} if strict else None,'evaluated_vertices':len(v),'evaluated_triangles':len(f),'includes_actual_solidify_thickness':any(m.type=='SOLIDIFY'and m.show_render and m.show_viewport for m in cloth.modifiers),'overlap_pairs':len(pairs),'strict_crossings_over_0_05_mm':len(strict),'degenerate_triangles':degen,'largest':sorted(strict,key=lambda x:-x['excursion_mm'])[:10],'source_unchanged':hashlib.sha256(source.read_bytes()).hexdigest().upper()==sha,'scope':'actual evaluated garment, all active modifiers; report explicitly distinguishes single-surface preview and solidified geometry; saved pose, adjacent triangles excluded, no fabric-physics claim'};(root/args.output).write_text(json.dumps(r,indent=2));print('GARMENT_SURFACE_AUDIT',json.dumps(r),flush=True)
if r['status']!='PASS':raise RuntimeError('Garment self-intersection/degeneracy audit failed')
