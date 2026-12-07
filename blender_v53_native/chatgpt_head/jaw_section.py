"""H03-B: trace jaw surface across native modifier stages, read only.
Multiple ray hits are not a proof of self-intersection or anatomical error.
No production geometry change and no raw reference imagery."""
import bpy,sys,pathlib,hashlib,json,math,csv,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out=pathlib.Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
src=pathlib.Path(bpy.data.filepath)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
expected="250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb"
assert sha(src)==expected and tuple(bpy.app.version)==(5,3,0)
body=bpy.data.objects["Body"];head=bpy.data.objects["DMV_CSG_Head_v289"]
def capture(ob,raw=False):
    ev=ob if raw else ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data if raw else ev.to_mesh()
    try:
        m.calc_loop_triangles()
        co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
        M=np.asarray(ev.matrix_world);v=(co.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32)
        f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get("vertices",f)
        return v,f.reshape(-1,3)
    finally:
        if not raw:ev.to_mesh_clear()
def fingerprint(v,f):
    return dict(vertices=len(v),triangles=len(f),world_sha256=digest(v),triangle_sha256=digest(f))
v0,f0=capture(body)
assert digest(v0)=="975df28d35dd058928e586ea184f17d80b6a42fc211b282ec0b4e4707f46d7b2"
mods=list(body.modifiers)
stack=[dict(index=i,name=m.name,type=m.type,show_viewport=m.show_viewport,show_render=m.show_render,operand=getattr(getattr(m,"object",None),"name",None),node_group=getattr(getattr(m,"node_group",None),"name",None)) for i,m in enumerate(mods)]
(out/"modifier_stack.json").write_text(json.dumps(stack,indent=2))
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
stages=[];allrows=[]
def add(ob,label,raw=False):
    v,f=capture(ob,raw);s,r=scan(v,f,label);stages.append(s);allrows.extend(r);print("PROFILE_STAGE",label,s["vertices"],s["roi_more_than_two"],flush=True)
add(body,"final")
add(head,"csg_head_operand")
# Disable only suffix modifiers, and restore exact original flags. Actual visibility settings are recorded.
flags=[m.show_viewport for m in mods]
selected=sorted(set([i for i,m in enumerate(mods) if m.type=="BOOLEAN" and flags[i]]+[i-1 for i,m in enumerate(mods) if m.type=="BOOLEAN" and flags[i] and i>0]+[i for i,m in enumerate(mods) if m.type=="NODES" and flags[i]]))
# Up to eight checkpoints, preserving Boolean before/after when present.
if len(selected)>8:
    boolean_checks=[i for i in selected if mods[i].type=="BOOLEAN" or i+1<len(mods) and mods[i+1].type=="BOOLEAN"]
    selected=sorted(set(boolean_checks+selected[-3:]))
try:
    add(body,"raw_body",True)
    for stop in selected:
        if stop==len(mods)-1:continue
        for i,m in enumerate(mods):m.show_viewport=flags[i] and i<=stop
        bpy.context.view_layer.update()
        add(body,f"after_{stop:02d}_{mods[stop].type}")
finally:
    for m,flag in zip(mods,flags):m.show_viewport=flag
    bpy.context.view_layer.update()
v1,f1=capture(body);assert np.array_equal(v0,v1) and np.array_equal(f0,f1) and sha(src)==expected
# Compare final profile with each checkpoint, only common visible front hits.
final={(r["x_mm"],r["z_mm"]):r for r in allrows if r["stage"]=="final"}
for s in stages:
    if s["stage"]=="final":continue
    d=[]
    for r in allrows:
        if r["stage"]!=s["stage"] or not 1397<=r["z_mm"]<=1480:continue
        q=final[(r["x_mm"],r["z_mm"])]
        if r["front_y_mm"] is not None and q["front_y_mm"] is not None:
            d.append((abs(r["front_y_mm"]-q["front_y_mm"]),r["x_mm"],r["z_mm"]))
    s["vs_final_front_p95_mm"]=float(np.percentile([x[0] for x in d],95)) if d else None
    s["vs_final_largest_differences"]=[dict(abs_delta_mm=a,x_mm=x,z_mm=z) for a,x,z in sorted(d,reverse=True)[:5]]
# Final mesh incidence (triangulated), whole mesh and local selection; not full strict collision QA.
e=np.sort(np.concatenate([f0[:,[0,1]],f0[:,[1,2]],f0[:,[2,0]]]),axis=1)
edges,counts=np.unique(e,axis=0,return_counts=True)
mid=v0[edges].mean(1);roi=(mid[:,2]>=1.397)&(mid[:,2]<=1.48)&(abs(mid[:,0])<=.085)
incidence=dict(all_boundary_edges=int((counts==1).sum()),all_nonmanifold_edges=int((counts>2).sum()),roi_boundary_edges=int(((counts==1)&roi).sum()),roi_nonmanifold_edges=int(((counts>2)&roi).sum()))
with (out/"profiles.csv").open("w",newline="") as stream:
    wr=csv.DictWriter(stream,fieldnames=["stage","x_mm","z_mm","front_y_mm","hits"]);wr.writeheader()
    for row in allrows:wr.writerow(dict(row,hits=json.dumps(row["hits"],separators=(",",":"))))
report=dict(status="PROFILE_DIAGNOSTIC_COMPLETE",source_sha256=expected,source_unchanged=True,restored_evaluated_geometry_exact=True,head_operand_hidden_render=head.hide_render,modifier_stack=stack,stages=stages,edge_incidence=incidence,ray_step_mm=1,ray_epsilon_mm=eps*1000,scope="Sampled sagittal ray profiles and triangle incidence; not continuous collision, full anatomical measurements, or identity approval",geometry_edit=False,goal_achieved=False)
(out/"section_report.json").write_text(json.dumps(report,indent=2))
# Lightweight vector plot, exact sampled front surface at midline and lateral sections.
import html
W,H=1040,680;left,top,pw,ph=90,72,900,505
allfront=[r["front_y_mm"] for r in allrows if r["stage"]=="final" and r["front_y_mm"] is not None]
ymin=math.floor(min(allfront)/10)*10;ymax=math.ceil(max(allfront)/10)*10
if ymax==ymin:ymax+=10
def X(y):return left+(y-ymin)/(ymax-ymin)*pw
def Y(z):return top+(1500-z)/115*ph
colors={0:"#1e293b",15:"#2563eb",30:"#0f766e",45:"#c2410c",60:"#9333ea"}
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#172033"><text x="28" y="30" font-size="20" font-weight="bold">DMV v791 | evaluated anterior jaw profiles</text><text x="28" y="52" font-size="12">Native mesh samples, 1 mm Z spacing; front toward negative Y. Not a photographic fit.</text>']
for z in range(1390,1501,10):
    py=Y(z);svg.append(f'<line x1="{left}" y1="{py}" x2="{left+pw}" y2="{py}" stroke="#dbe2ea"/><text x="42" y="{py+4}" font-size="12">{z}</text>')
for y in range(ymin,ymax+1,10):
    px=X(y);svg.append(f'<line x1="{px}" y1="{top}" x2="{px}" y2="{top+ph}" stroke="#e7ebef"/><text x="{px}" y="{top+ph+20}" font-size="12" text-anchor="middle">{y}</text>')
for i,x in enumerate([0,15,30,45,60]):
    pts=[r for r in allrows if r["stage"]=="final" and r["x_mm"]==x];segments=[];current=[]
    for r in pts:
        if r["front_y_mm"] is None:
            if current:segments.append(current);current=[]
        else:current.append(f'{X(r["front_y_mm"]):.2f},{Y(r["z_mm"]):.2f}')
    if current:segments.append(current)
    for seg in segments:svg.append(f'<polyline points="{" ".join(seg)}" stroke="{colors[x]}" stroke-width="2" fill="none"/>')
    lx=90+i*170;svg.append(f'<line x1="{lx}" y1="635" x2="{lx+28}" y2="635" stroke="{colors[x]}" stroke-width="3"/><text x="{lx+34}" y="639" font-size="13">X={x} mm</text>')
svg.append('<text x="540" y="614" font-size="14" text-anchor="middle">Y coordinate (mm)</text><text x="22" y="315" transform="rotate(-90 22 315)" font-size="14" text-anchor="middle">Z coordinate (mm)</text></g></svg>')
(out/"jaw_profiles.svg").write_text("".join(svg))
print("H03_PROFILE_COMPLETE",len(stages),len(allrows),flush=True)
