"""Triangle contact classifier for sampled facial rig QA.

Pure Python; units metres. A transverse intersection segment is NOT penetration
depth or continuous collision certification. Degenerate and near-parallel cases
are reported separately, not silently accepted.
"""
import math

def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.sqrt(dot(a,a))
def normal(t):
    q=cross(sub(t[1],t[0]),sub(t[2],t[0]))
    n=norm(q)
    return mul(q,1/n) if n>1e-14 else None

def slice_interval(t,d,axis,eps):
    pts=[]
    for i in range(3):
        j=(i+1)%3
        if abs(d[i])<=eps:pts.append(t[i])
        if d[i]*d[j]<0:
            u=d[i]/(d[i]-d[j])
            pts.append(add(t[i],mul(sub(t[j],t[i]),u)))
    vals=[dot(p,axis) for p in pts]
    return (min(vals),max(vals)) if vals else None

def classify(a,b,eps=1e-7,min_length=5e-5):
    a,b=tuple(map(tuple,a)),tuple(map(tuple,b))
    if len(a)!=3 or len(b)!=3 or any(len(v)!=3 or not all(math.isfinite(x) for x in v) for v in a+b):
        raise ValueError("Expected finite 3D triangles")
    na,nb=normal(a),normal(b)
    if na is None or nb is None:return "degenerate",0.
    da=[dot(sub(p,b[0]),nb) for p in a]
    db=[dot(sub(p,a[0]),na) for p in b]
    if min(da)>eps or max(da)<-eps or min(db)>eps or max(db)<-eps:
        return "separate",0.
    axis=cross(na,nb);n=norm(axis)
    if n<1e-6:return "parallel_or_coplanar_ambiguous",0.
    axis=mul(axis,1/n)
    ia,ib=slice_interval(a,da,axis,eps),slice_interval(b,db,axis,eps)
    if ia is None or ib is None:return "near_plane_ambiguous",0.
    length=min(ia[1],ib[1])-max(ia[0],ib[0])
    if length < -eps:return "separate",0.
    length=max(0.,length)
    strict=min(da)<-eps<max(da) and max(da)>eps and min(db)<-eps and max(db)>eps
    if strict and length>=min_length:return "transverse_crossing",length
    return "touch_or_short_ambiguous",length

def summarize(vertices_a, triangles_a, vertices_b, triangles_b, pairs):
    counts={};crossings=[];max_length=0.
    for i,j in sorted(set((int(i),int(j)) for i,j in pairs)):
        kind,length=classify(vertices_a[triangles_a[i]],vertices_b[triangles_b[j]])
        counts[kind]=counts.get(kind,0)+1
        if kind=="transverse_crossing":
            crossings.append((i,j))
            max_length=max(max_length,length)
    return dict(counts=counts,transverse_pairs=crossings,max_intersection_segment_mm=max_length*1000,
                scope="Sampled triangle intersection segment length, not penetration depth; ambiguous cases require review.")

if __name__=="__main__":
    import unittest
    class ContactTests(unittest.TestCase):
        a=((0.,0.,0.),(.01,0.,0.),(0.,.01,0.))
        b=((.002,.002,-.004),(.002,.002,.004),(.002,.008,0.))
        def test_cross(self):
            k,l=classify(self.a,self.b);self.assertEqual(k,"transverse_crossing");self.assertAlmostEqual(l,.006)
        def test_symmetry(self):
            self.assertEqual(classify(self.a,self.b)[0],classify(self.b,self.a)[0])
        def test_separate(self):
            self.assertEqual(classify(self.a,tuple(add(p,(.02,0,0)) for p in self.b))[0],"separate")
        def test_touch(self):
            b=((.002,.002,0.),(.002,.005,0.),(.002,.002,.004))
            self.assertEqual(classify(self.a,b)[0],"touch_or_short_ambiguous")
        def test_coplanar(self):
            self.assertEqual(classify(self.a,self.a)[0],"parallel_or_coplanar_ambiguous")
        def test_degenerate(self):
            self.assertEqual(classify(self.a,((0,0,0),(0,0,0),(0,0,0)))[0],"degenerate")
    unittest.main()
