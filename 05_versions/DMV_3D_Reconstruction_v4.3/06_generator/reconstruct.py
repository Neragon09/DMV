"""Local topology reconstruction on v4.2. No external template required. Units cm internally.
Usage: python reconstruct.py /path/to/extracted/v4.2
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
R=Path(__file__).resolve().parents[1]; P=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'DMV_3D_Reconstruction_v4.2'
source=P/'02_mesh/DMV_Facial_v42_body.obj';base=trimesh.load(source,force='mesh',process=False);v=base.vertices.copy()*100; f=base.faces.copy(); n0=len(v)
# cut on face centroids; extract directed boundary from retained triangles.
patches=[('Eye_R',-2.95241,151.1,1.48,.84,-1),('Eye_L',2.95241,151.1,1.48,.84,1),('Mouth',0,145.12,2.48,.54,0)]
cent=v[f].mean(1); cuts=[]
for name,cx,cz,a,b,sign in patches:
    x,y,z=cent.T; dz=z-cz-sign*.065*(x-cx); cuts.append((((x-cx)/a)**2+(dz/b)**2<1)&(y<-4.5))
keep=~np.any(cuts,axis=0); ff=f[keep]; allv=[p for p in v]; allf=[tuple(x) for x in ff]; report=[]; groups={}; ring_data={}
# boundary of each removed patch, oriented as retained triangles' boundary (opposite to removed triangles).
for (name,cx,cz,a,b,sign),cut in zip(patches,cuts):
    cf=f[cut]; e=cf[:,[[0,1],[1,2],[2,0]]].reshape(-1,2); _,ix,cnt=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True); ee=e[ix[cnt==1]]
    nxt={int(i):int(j) for i,j in ee}; assert len(nxt)==len(ee), (name,'boundary branches')
    start=int(ee[0,0]); loop=[start]; j=nxt[start]
    while j!=start:
        assert j not in loop and j in nxt; loop.append(j);j=nxt[j]
    assert len(loop)==len(ee),(name,len(loop),len(ee))
    loop=np.array(loop); p=v[loop]; theta=np.arctan2((p[:,2]-cz-sign*.065*(p[:,0]-cx))/b,(p[:,0]-cx)/a)
    # smooth angular sampling; retain original shared boundary vertices, interpolate outer surface depth.
    th=np.unwrap(theta); direction=np.sign(np.median(np.diff(th))); th0=th[0]; n=len(loop); ang=th0+direction*np.arange(n)*2*np.pi/n
    # use original loop angles for smooth correspondence, regularize gently to avoid crossings
    phase=np.clip(direction*(th-th0),0,2*np.pi*(n-1)/n); phase=np.maximum.accumulate(phase); ang=th0+direction*(.75*phase+.25*np.arange(n)*2*np.pi/n); cos=np.cos(ang); sin=np.sin(ang)
    def ring(x,y,z):
        start=len(allv);allv.extend(np.column_stack([x,y,z]).tolist());return np.arange(start,start+n)
    def bridge(l,r):
        for k in range(n):
            t=(k+1)%n;allf.extend([(int(l[k]),int(l[t]),int(r[t])),(int(l[k]),int(r[t]),int(r[k]))])
    # outer boundary depth interpolated smoothly around the cut (periodic)
    from scipy.ndimage import gaussian_filter1d
    outer_y=gaussian_filter1d(p[:,1],2,mode='wrap')
    if sign:
        # anatomically plausible tapered almond aperture; spherical lid margin follows eyeball.
        # move eyeball 1.1 mm forward to meet opening, sclera remains behind lids.
        ec=np.array([cx,-6.59,cz]); rad=1.24
        def eyeprofile(aa,hh):
            dx=aa*cos; dz=sign*.065*dx+np.where(sin>=0,hh,hh*.78)*sin*(.70+.30*np.abs(sin));return dx,dz
        dx,dz=eyeprofile(1.09,.35); surf=ec[1]-np.sqrt(np.maximum(rad**2-dx**2-dz**2,.0001)); margin_y=surf-.045
        midx=cx+1.28*cos; midz=cz+sign*.065*(midx-cx)+.55*sin; midy=.48*outer_y+.52*margin_y-.045
        r1=ring(midx,midy,midz);r2=ring(cx+dx,margin_y,cz+dz)
        # inner fold and socket pocket: closed skin mesh, separate sphere inside recess.
        r3=ring(cx+dx*.985,margin_y+.16,cz+dz*.98);r4=ring(cx+1.30*cos,np.full(n,-5.93),cz+.82*sin);r5=ring(cx+.72*cos,np.full(n,-5.03),cz+.50*sin)
        for l,r in zip([loop,r1,r2,r3,r4],[r1,r2,r3,r4,r5]):bridge(l,r)
        last=r5; cap=[cx,-4.89,cz]; ring_data[name]={'outer':loop.tolist(),'aperture':r2.tolist(),'eye_center_cm':ec.tolist()}
    else:
        # lips preserve overall projection; mouth slit and closed inner oral pocket.
        # upper bow + lower lip curvature; no external texture used.
        dx=2.12*cos; dz=np.where(sin>=0,.16,.20)*sin*(.72+.28*np.abs(sin));
        # deepest front at central lip, recedes at commissures
        lip_y=-7.90+.78*np.abs(cos)**1.6
        mx=2.29*cos; mz=cz+np.where(sin>=0,.34,.38)*sin; my=.55*outer_y+.45*lip_y-.035
        r1=ring(mx,my,mz);r2=ring(dx,lip_y,cz+dz);r3=ring(dx*.99,lip_y+.30,cz+dz*1.15);r4=ring(1.80*cos,np.full(n,-6.35),cz+.42*sin);r5=ring(1.05*cos,np.full(n,-5.52),cz+.35*sin)
        for l,r in zip([loop,r1,r2,r3,r4],[r1,r2,r3,r4,r5]):bridge(l,r)
        last=r5;cap=[0,-5.38,cz];ring_data[name]={'outer':loop.tolist(),'aperture':r2.tolist()}
    capid=len(allv);allv.append(cap)
    for k in range(n):allf.append((int(last[k]),int(last[(k+1)%n]),capid))
    report.append({'name':name,'removed_triangles':int(cut.sum()),'boundary_vertices':n,'added_triangles':n*11,'aperture_width_cm':2.18 if sign else 4.24,'aperture_height_cm':.623 if sign else .36,'topology':'5 sewn rings and closed inner pocket; triangulated strips, not production quad retopology'})
# remove unused original vertices while retaining correspondence
av=np.asarray(allv)/100; af=np.asarray(allf); used=np.unique(af); remap=np.full(len(av),-1);remap[used]=np.arange(len(used));m=trimesh.Trimesh(av[used],remap[af],process=False);m.visual.vertex_colors=[186,192,204,255]
for name,item in ring_data.items():
    for k in ['outer','aperture']:item[k]=remap[item[k]].tolist()
assert m.is_watertight and m.is_winding_consistent,(m.is_watertight,m.is_winding_consistent)
assert m.euler_number==2
locked=np.flatnonzero(v[:,2]<=139.8);assert np.all(remap[locked]>=0);delta=np.max(np.linalg.norm(m.vertices[remap[locked]]-base.vertices[locked],axis=1))*1000
m.export(R/'02_mesh/DMV_Facial_v43_body.obj');scene=trimesh.Scene();rot=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]);objects=[('DMV_Body',m)]
for name in ['Eye_R','Eye_L']:
    eye=trimesh.load(P/'02_mesh'/f'{name}.obj',force='mesh',process=False);eye.apply_translation([0,-.0011,0]);eye.export(R/'02_mesh'/f'{name}.obj');objects.append((name,eye))
# simple teeth proxy: separate geometric components, intentionally not anatomically validated.
for name,zc in [('Teeth_Upper',145.38),('Teeth_Lower',144.83)]:
    teeth=[]
    for i,x in enumerate(np.linspace(-1.56,1.56,8)):
        t=trimesh.creation.icosphere(subdivisions=2,radius=1); t.apply_scale([.00215,.0020,.0031]); t.apply_translation([x/100,(-6.91+.24*(abs(x)/1.56)**2)/100,zc/100]);teeth.append(t)
    t=trimesh.util.concatenate(teeth);t.visual.vertex_colors=[222,216,201,255];t.export(R/'02_mesh'/f'{name}.obj');objects.append((name,t))
for name,o in objects:
    g=o.copy();g.apply_transform(rot);scene.add_geometry(g,node_name=name,geom_name=name)
scene.export(R/'02_mesh/DMV_Facial_v43.glb')
# Separate head editing reference, intentionally open neck; unified body remains primary.
head=m.submesh([np.flatnonzero((m.vertices[:,2]>1.398)[m.faces].all(axis=1))],append=True,repair=False);head.export(R/'02_mesh/DMV_Head_edit_reference.obj')
# check actual final mesh dimensions and round-trip
qa={'version':'4.3','status':'local facial topology prototype; external template not used; identity not accepted','source_mesh_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'patches':report,'body':{'vertices':len(m.vertices),'triangles':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'euler':int(m.euler_number),'components':len(m.split(only_watertight=False)),'height_cm':float(m.extents[2]*100),'locked_vertices':len(locked),'locked_max_delta_mm':float(delta),'degenerate_faces_lt_1e-14_m2':int((m.area_faces<1e-14).sum()),'cross_sections':{}},'metadata_weight_kg':49,'unverified':['self intersection, including socket and teeth collision','facial identity and new fit error','ear anatomy and hair','true quad topology and deformation','Blender runtime'],'head_edit_reference':'open neck, not primary production mesh'}
for name,z,t in [('bust',1.19593,92),('waist',1.04671,58),('hip',.87616,94)]:
    loops=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]).discrete;q=max(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()*100 for l in loops if l[:,0].min()<0<l[:,0].max());qa['body']['cross_sections'][name]={'target_cm':t,'actual_cm':float(q),'pass':bool(abs(q-t)<=.5)}
rt=trimesh.load(R/'02_mesh/DMV_Facial_v43_body.obj',force='mesh');sc=trimesh.load(R/'02_mesh/DMV_Facial_v43.glb',force='scene');qa['roundtrip']={'obj_watertight':bool(rt.is_watertight),'obj_faces':len(rt.faces),'glb_geometry_names':list(sc.geometry.keys())};(R/'04_qa/validation.json').write_text(json.dumps(qa,indent=2));(R/'01_source/patch_rings.json').write_text(json.dumps(ring_data,indent=2));print(json.dumps(qa,indent=2))
