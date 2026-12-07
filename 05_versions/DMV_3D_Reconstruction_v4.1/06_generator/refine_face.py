"""DMV v4.1 facial prototype. Meters, Z up, anterior -Y."""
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
def qa(m,o):
    mask=o.vertices[:,2]<=1.398
    d={'vertices':len(m.vertices),'triangles':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'connected_components':len(m.split(only_watertight=False)),'euler':int(m.euler_number),'height_cm':float(m.extents[2]*100),'max_body_vertex_delta_mm':float(np.max(np.linalg.norm(m.vertices[:len(o.vertices)][mask]-o.vertices[mask],axis=1))*1000),'cross_sections':{}}
    for name,z,t in [('bust',1.19593,92),('waist',1.04671,58),('hip',.87616,94)]:
        loops=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1]).discrete; p=max(np.linalg.norm(np.diff(l,axis=0),axis=1).sum()*100 for l in loops if l[:,0].min()<0<l[:,0].max());d['cross_sections'][name]={'target_cm':t,'actual_cm':float(p),'error_cm':float(p-t),'pass':bool(abs(p-t)<=.5)}
    return d
from scipy.sparse import coo_matrix
EX,EY,EZ,ER=3.05,-6.48,151.65,1.24

def soften(v,f):
    e=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0);a,b=e.T
    A=coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),shape=(len(v),len(v))).tocsr(); deg=np.asarray(A.sum(1)).ravel();w=(smooth((v[:,2]-1.398)/.025)*smooth((1.649-v[:,2])/.012))[:,None];p=v.copy()
    for _ in range(7):
        for k in [.48,-.50]:p+=k*w*(A@p/deg[:,None]-p)
    return p

def sculpt(v):
    p=v.copy()*100;x,y,z=p.T.copy();a=np.abs(x); front=smooth((-y-1.4)/4.4);vertical=smooth((z-139.8)/2.1)*smooth((163.8-z)/4)
    knots=[139,141,143,145,147,149,151,153,155,158,161,165]
    base=PchipInterpolator(knots,[-4.3,-5.54,-7.36,-8.17,-8.54,-8.70,-8.71,-8.61,-8.44,-8.01,-6.88,0])(np.clip(z,139,165))
    target=PchipInterpolator(knots,[-4.3,-5.55,-7.35,-7.52,-7.32,-7.65,-7.72,-8.08,-8.23,-8.01,-6.88,0])(np.clip(z,139,165))
    d=(target-base)*np.exp(-(a/5.8)**4)
    d-=.40*G(a,z,3.8,149.1,2.2,1.9);d+=.13*G(a,z,4.7,145.3,1.7,2.2);d-=.22*G(a,z,0,142.3,1.75,1);d+=.17*G(a,z,0,143.35,1.6,.57)
    d-=.26*G(a,z,3,152.95,1.85,.67)+.26*G(a,z,0,152,.83,1.6)
    d-=.95*G(a,z,0,149.8,.78,2.4)+1.25*G(a,z,0,147.85,.88,.82)+.48*G(a,z,.94,147.27,.56,.54)
    d+=.22*G(a,z,.74,146.98,.33,.23);d-=.10*G(a,z,.39,146.35,.30,.73);d+=.10*G(a,z,0,146.18,.32,.66)
    u=x/2.42;env=np.exp(-np.abs(u)**6);cupid=.12*np.exp(-((a-.55)/.49)**2)-.055*np.exp(-(a/.28)**2);seam=144.68+.09*np.clip(np.abs(u),0,1)**2
    d-=.35*env*np.exp(-((z-seam-.31-cupid)/.46)**2)+.45*env*np.exp(-((z-seam+.43)/.50)**2);d+=.15*env*np.exp(-((z-seam)/.16)**2)+.09*G(a,z,2.37,144.78,.43,.40)
    p[:,1]+=d*front*vertical
    # Closed skin with an almond-shaped recessed region and separate embedded spheres.
    u=a-EX; dz=z-EZ-.075*u;rho2=u*u+(z-EZ)**2;sf=EY-np.sqrt(np.maximum(ER**2-rho2,0));q=np.sqrt((u/1.15)**2+(dz/.44)**2);s=smooth((q-.76)/.43);lid=sf+.27*(1-s)-.14*s
    w=smooth((1.62-np.sqrt(rho2))/.38)*front*vertical;outer=p[:,1].copy(); outside=(q>1.18)&(rho2<ER**2);outer[outside]=np.minimum(outer[outside],sf[outside]-.12);blend=smooth((q-1.04)/.6);p[:,1]+=w*((1-blend)*lid+blend*outer-p[:,1])
    p[:,0]*=1-.045*G(a,z,4.6,144,2.6,2.1)*front*vertical
    ear=1.0*G(y,z,.2,150.1,1.22,2.54)-.38*G(y,z,-.05,150.15,.58,1.42)+.20*G(y,z,.08,147.96,.72,.7);p[:,0]+=smooth((a-4.9)/1.75)*np.sign(x)*ear*vertical
    return p/100

def make_eyes():
    out=[]
    for sign,n in [(-1,'Eye_R'),(1,'Eye_L')]:
        e=trimesh.creation.icosphere(subdivisions=5,radius=ER/100);vv=e.vertices.copy();rad=np.sqrt(vv[:,0]**2+vv[:,2]**2)*100;colors=np.tile([225,225,222,255],(len(vv),1));front=vv[:,1]<0;colors[front&(rad<.59)]=[79,66,58,255];colors[front&(rad<.24)]=[24,25,27,255];e.visual.vertex_colors=colors.astype(np.uint8);e.apply_translation([sign*EX/100,EY/100,EZ/100]);out.append((n,e))
    return out

def main():
    src=Path(sys.argv[1]) if len(sys.argv)>1 else R.parent/'DMV_3D_Reconstruction_v3.0/02_mesh/DMV_Anatomical_120k.obj';o=trimesh.load(src,force='mesh',process=False);v=soften(o.vertices,o.faces);f=o.faces.copy()
    for z in [1.401,1.407,1.412]:v,f=refine(v,f,z)
    m=trimesh.Trimesh(sculpt(v),f,process=False);es=make_eyes();report=qa(m,o);assert report['watertight'] and report['winding_consistent'] and report['euler']==2 and report['max_body_vertex_delta_mm']<1e-6
    m.export(R/'02_mesh/DMV_Facial_v41_body.obj');m.visual.vertex_colors=[177,183,194,255];scene=trimesh.Scene();rot=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]);
    for name,obj in [('DMV_Body',m)]+es:
        if name!='DMV_Body':obj.export(R/'02_mesh'/f'{name}.obj')
        g=obj.copy();g.apply_transform(rot);scene.add_geometry(g,node_name=name,geom_name=name)
    scene.export(R/'02_mesh/DMV_Facial_v41.glb');loaded=trimesh.load(R/'02_mesh/DMV_Facial_v41.glb',force='scene');rt=trimesh.load(R/'02_mesh/DMV_Facial_v41_body.obj',force='mesh');results={'version':'4.1','status':'procedural refinement; identity not accepted','weight_kg_metadata':49,'body':report,'eye_objects':[{'name':n,'vertices':len(e.vertices),'triangles':len(e.faces),'watertight':bool(e.is_watertight)} for n,e in es],'roundtrip':{'obj_body_watertight':bool(rt.is_watertight),'obj_body_faces':len(rt.faces),'glb_geometry_names':list(loaded.geometry.keys()),'glb_geometry_count':len(loaded.geometry)},'not_verified':['new user photo unavailable as file at build time','metric identity similarity','true eyelid opening topology','body/eye intentional intersections','other self-intersection','Blender runtime','animation deformation']};(R/'04_qa/validation.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2),flush=True)
    (R/'01_source/refinement_parameters.json').write_text(json.dumps({'units':'cm','axis':'Z up, anterior -Y','eye_center_xyz':{'R':[-EX,EY,EZ],'L':[EX,EY,EZ]},'eye_radius':ER,'eye_aperture_semiaxes':[1.15,.44],'reference':'original DMV turnaround only; new attachment not available for file-based fit','status':'H: designed hypotheses, not measured'},indent=2))
if __name__=='__main__':main()
