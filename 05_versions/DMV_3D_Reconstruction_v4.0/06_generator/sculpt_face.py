"""Local head refinement of v3 mesh. Meters, Z up, anterior -Y."""
import numpy as np, trimesh, json, sys
from scipy.interpolate import PchipInterpolator
from pathlib import Path
R=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'DMV_3D_Reconstruction_v3.0/02_mesh'
def refine(v,f,zmin):
    chosen=v[f,2].min(axis=1)>zmin
    ed=np.sort(f[:,[[0,1],[1,2],[2,0]]],axis=2); n=len(v); code=ed[:,:,0].astype(np.int64)*n+ed[:,:,1]
    keys=np.unique(code[chosen].ravel()); a,b=keys//n,keys%n
    nv=np.vstack((v,(v[a]+v[b])*.5)); ids=np.searchsorted(keys,code); valid=(ids<len(keys)); valid &= keys[np.minimum(ids,len(keys)-1)]==code
    mids=np.where(valid,ids+n,-1); count=valid.sum(1); out=[f[count==0]]
    a,b,c=f[count==3].T; d,e,g=mids[count==3].T
    out.extend([np.column_stack(t) for t in [(a,d,g),(d,b,e),(g,e,c),(d,e,g)]])
    for i in np.flatnonzero((count>0)&(count<3)):
        vs=list(f[i]); ms=list(mids[i]); j=next(j for j in range(3) if (ms[j]>=0)==(count[i]==1)); a,b,c=vs[j:]+vs[:j]
        if count[i]==1:
            d=ms[j]; out.append(np.array([[a,d,c],[d,b,c]]))
        else:
            e=ms[(j+1)%3]; g=ms[(j+2)%3]; out.append(np.array([[a,b,g],[b,e,g],[e,c,g]]))
    return nv,np.vstack(out)
def smooth(x):
    x=np.clip(x,0,1); return x*x*(3-2*x)
def G(x,z,cx,cz,sx,sz): return np.exp(-((x-cx)/sx)**2-((z-cz)/sz)**2)
def sculpt(v):
    p=v.copy()*100; x,y,z=p.T.copy(); a=np.abs(x)
    front=smooth((-y-1.2)/4); vertical=smooth((z-139.8)/2)*smooth((161.5-z)/3.5)
    baseline=PchipInterpolator([139,141,143,145,147,149,151,153,155,158,161,165],[-4.3,-5.54,-7.36,-8.17,-8.54,-8.70,-8.71,-8.61,-8.44,-8.01,-6.88,0])(np.clip(z,139,165))
    target=PchipInterpolator([139,140.4,141.5,143,145,147,149,151,153,155,158,161,165],[-4.3,-5,-7.15,-7.7,-7.65,-7.25,-7.45,-7.65,-8.1,-8.25,-8,-6.88,0])(np.clip(z,139,165))
    d=(target-baseline)*np.exp(-(a/5.4)**4)
    d-=.60*G(a,z,4.2,148.8,1.95,2); d+=.35*G(a,z,4.65,145,1.45,1.9)
    d-=.35*G(a,z,0,142.05,1.65,.95); d+=.34*G(a,z,0,143.25,1.45,.44)
    u=a-3.2; dz=z-(151.4+.075*u); taper=np.sqrt(np.clip(1-(u/1.43)**2,0,1)); env=np.exp(-(u/1.48)**8)
    d+=1.05*np.exp(-(u/1.85)**2-(dz/1.15)**2); d-=.48*np.exp(-(u/1.35)**4-(dz/.48)**2)
    d-=.25*env*np.exp(-((dz-.40*taper)/.15)**2)+.19*env*np.exp(-((dz+.30*taper)/.15)**2); d+=.16*env*np.exp(-((dz-.015)/.10)**2)
    d-=.44*G(a,z,3.05,153,1.7,.52)
    d-=1.32*G(a,z,0,149.75,.79,2.65)+1.72*G(a,z,0,147.7,.84,.72)+.72*G(a,z,1.04,147.1,.52,.52)
    d+=.34*G(a,z,.82,146.78,.29,.20); d-=.25*G(a,z,.38,146.25,.24,.72); d+=.17*G(a,z,0,146.05,.24,.64)
    u=x/2.65; env=np.exp(-np.abs(u)**6); cupid=.18*np.exp(-((a-.65)/.42)**2)-.07*np.exp(-(a/.24)**2); seam=144.55+.10*np.clip(np.abs(u),0,1)**2
    d-=.53*env*np.exp(-((z-seam-.34-cupid)/.37)**2)+.65*env*np.exp(-((z-seam+.48)/.44)**2); d+=.32*env*np.exp(-((z-seam)/.105)**2)+.20*G(a,z,2.62,144.67,.30,.33)
    p[:,1]+=d*front*vertical; p[:,0]*=1-.065*G(a,z,4.3,143.7,3,2.2)*front*vertical
    p[:,0]+=smooth((a-4.8)/1.8)*np.sign(x)*(1.08*G(y,z,.15,150,1.12,2.65)-.45*G(y,z,-.1,150.1,.52,1.25)+.32*G(y,z,.1,147.75,.73,.6))*vertical
    return p/100
def qa(m,o):
    mask=o.vertices[:,2]<=1.398
    d={'vertices':len(m.vertices),'triangles':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'connected_components':len(m.split(only_watertight=False)),'euler':int(m.euler_number),'height_cm':float(m.extents[2]*100),'max_body_vertex_delta_mm':float(np.max(np.linalg.norm(m.vertices[:len(o.vertices)][mask]-o.vertices[mask],axis=1))*1000),'cross_sections':{}}
    for name,z,t in [('bust',1.19593,92),('waist',1.04671,58),('hip',.87616,94)]:
        loops=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]).discrete; p=max(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()*100 for l in loops if l[:,0].min()<0<l[:,0].max());d['cross_sections'][name]={'target_cm':t,'actual_cm':float(p),'error_cm':float(p-t),'pass':bool(abs(p-t)<=.5)}
    return d
rep={'version':'4.0','status':'procedural facial relief prototype, identity not verified','weight_kg_metadata':49,'checks_not_performed':['self-intersection','anatomist review','identity similarity','Blender execution','animation deformation']}
for key,filename,levels in [('dense','DMV_Anatomical_dense.obj',[1.401,1.407]),('standard','DMV_Anatomical_120k.obj',[1.401,1.407,1.412])]:
    o=trimesh.load(source/filename,force='mesh',process=False); v,f=o.vertices.copy(),o.faces.copy()
    for z in levels: v,f=refine(v,f,z)
    m=trimesh.Trimesh(sculpt(v),f,process=False); assert m.is_watertight and m.is_winding_consistent and m.euler_number==2
    name='DMV_Facial_v4'+('_dense' if key=='dense' else ''); m.export(R/'02_mesh'/f'{name}.obj'); rep[key]=qa(m,o);print(key,rep[key],flush=True)
    if key=='standard':
        g=m.copy();g.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]));g.visual.vertex_colors=[156,164,176,255];g.export(R/'02_mesh'/f'{name}.glb')
for ext in ['obj','glb']:
    q=trimesh.load(R/'02_mesh'/f'DMV_Facial_v4.{ext}',force='mesh');rep.setdefault('roundtrip',{})[ext]={'faces':len(q.faces),'watertight':bool(q.is_watertight)}
(R/'04_qa/validation.json').write_text(json.dumps(rep,indent=2))
landmarks={'eye_center_R':[-3.2,-7.3,151.4],'eye_center_L':[3.2,-7.3,151.4],'nose_tip':[0,-10.1,147.7],'nose_ala_R':[-1.05,-8.7,147.1],'nose_ala_L':[1.05,-8.7,147.1],'mouth_corner_R':[-2.65,-7,144.67],'mouth_corner_L':[2.65,-7,144.67],'upper_lip_mid':[0,-8.2,144.89],'lower_lip_mid':[0,-8.3,144.07],'chin_surface':[0,-7.5,142.05],'brow_R':[-3.05,-7.7,153],'brow_L':[3.05,-7.7,153],'ear_center_R':[-7.7,.15,150],'ear_center_L':[7.7,.15,150]}
(R/'01_source/facial_sculpt_parameters.json').write_text(json.dumps({'status':'H: manually designed procedural hypothesis; guides, not measured surface landmarks','units':'cm','coordinate_system':'X image right in front view, Y posterior, Z up','landmarks':landmarks,'limitations':['closed eye relief, no separate eyeballs','closed lips, no oral cavity','ear relief only','hair omitted','no identity similarity score']},indent=2))
