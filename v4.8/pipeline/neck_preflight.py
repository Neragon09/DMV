"""Read-only DMV v4.8 neck preflight. Python: numpy, trimesh."""
import argparse, hashlib, io, json, zipfile
import numpy as np
import trimesh

def load_member(path, suffix):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError("bad ZIP CRC")
        names = [n for n in z.namelist() if n.endswith(suffix)]
        if len(names) != 1: raise ValueError(names)
        b = z.read(names[0])
    return b, trimesh.load(io.BytesIO(b), file_type="obj", process=False)

def section(m, z):
    s = m.section(plane_normal=[0,0,1], plane_origin=[0,0,z])
    loops = []
    if s is not None:
        for p in s.discrete:
            xy = p[:,:2]*1000
            lo, hi = xy.min(0), xy.max(0)
            loops.append(dict(points=len(p), bbox_center_mm=((lo+hi)/2).tolist(),
                              bbox_size_mm=(hi-lo).tolist(),
                              perimeter_mm=float(np.linalg.norm(np.diff(xy,axis=0),axis=1).sum())))
    return dict(z_m=z, closed=bool(s is not None and s.is_closed), loops=loops)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("body_zip")
    p.add_argument("head_zip")
    a=p.parse_args()
    bb,b=load_member(a.body_zip,"DMV_Refined_v44_body.obj")
    hb,h=load_member(a.head_zip,"DMV_Head_candidate.obj")
    sha=hashlib.sha1(b"blob "+str(len(hb)).encode()+b"\0"+hb).hexdigest()
    assert sha=="472d851ee66a62086a744fbe8c987a6c0e4d87e6"
    assert hashlib.sha256(bb).hexdigest()=="0f137d4ace065a60f77db740be96104aec75e27219805dee88d794a6529bc2e8"
    edges=h.edges_unique[np.bincount(h.edges_unique_inverse)==1]
    ids=np.unique(edges)
    degree=np.bincount(edges.ravel(),minlength=len(h.vertices))
    assert len(ids)==50 and np.all(degree[ids]==2)
    bs,hs=section(b,1.398),section(h,1.417)
    assert bs["closed"] and hs["closed"] and len(bs["loops"])==len(hs["loops"])==1
    bl,hl=bs["loops"][0],hs["loops"][0]
    print(json.dumps(dict(status="PREFLIGHT_ONLY", head_git_blob=sha,
        locked_vertex_count=int(np.count_nonzero(b.vertices[:,2]<=1.398)),
        body_watertight=bool(b.is_watertight),head_watertight=bool(h.is_watertight),
        boundary_edges=len(edges),boundary_z_range_mm=[float(h.vertices[ids,2].min()*1000),float(h.vertices[ids,2].max()*1000)],
        body_section=bs,head_section=hs,
        center_delta_xy_mm=(np.array(hl["bbox_center_mm"])-bl["bbox_center_mm"]).tolist(),
        perimeter_delta_mm=hl["perimeter_mm"]-bl["perimeter_mm"],
        candidate_sections=[section(h,z) for z in [1.4,1.408,1.416293,1.417,1.42,1.425,1.43]],
        weld_performed=False),indent=2))
if __name__=="__main__": main()
