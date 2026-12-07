import sys
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

def render(mesh,angle,w=400,h=485):
    v=mesh.vertices.copy(); v[:,2]-=1.524
    # front = looking from negative Y, rotate camera around Z
    a=np.deg2rad(angle); r=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    v=v@r.T; n=mesh.vertex_normals@r.T
    scale=1640; p=np.c_[w/2+v[:,0]*scale,h/2-v[:,2]*scale,-v[:,1]]
    light=np.array([-.30,-.87,.40]);light/=np.linalg.norm(light)
    shade=np.clip(.40+.60*(n@light),.25,1)
    bg=np.array([239,241,243],dtype=np.float32); out=np.tile(bg,(h,w,1)); zb=np.full((h,w),-np.inf)
    for face in mesh.faces:
        A,B,C=p[face]; x0=max(0,int(np.floor(min(A[0],B[0],C[0])))); x1=min(w-1,int(np.ceil(max(A[0],B[0],C[0])))); y0=max(0,int(np.floor(min(A[1],B[1],C[1])))); y1=min(h-1,int(np.ceil(max(A[1],B[1],C[1]))))
        if x1<x0 or y1<y0: continue
        den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
        if abs(den)<1e-12:continue
        Y,X=np.mgrid[y0:y1+1,x0:x1+1]; u=((B[1]-C[1])*(X-C[0])+(C[0]-B[0])*(Y-C[1]))/den; t=((C[1]-A[1])*(X-C[0])+(A[0]-C[0])*(Y-C[1]))/den; q=1-u-t
        depth=u*A[2]+t*B[2]+q*C[2]; z=zb[y0:y1+1,x0:x1+1]; mask=(u>=-1e-8)&(t>=-1e-8)&(q>=-1e-8)&(depth>z)
        lum=u*shade[face[0]]+t*shade[face[1]]+q*shade[face[2]]
        colors=np.clip(lum[...,None]*np.array([225,228,232]),0,255)
        z[mask]=depth[mask]; out[y0:y1+1,x0:x1+1][mask]=colors[mask]
    return Image.fromarray(out.astype('uint8'))


if __name__=='__main__':
    a,b,out=sys.argv[1:]; meshes=[trimesh.load(x,process=False) for x in [a,b]]
    canvas=Image.new('RGB',(1260,1190),'#ffffff');d=ImageDraw.Draw(canvas)
    f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bf='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    d.text((30,18),'DMV v4.7.1 | Actual mesh comparison',font=ImageFont.truetype(bf,30),fill='#17212d')
    d.text((30,60),'Same scale and lighting • no AI-generated portrait, hair or skin texture',font=ImageFont.truetype(f,17),fill='#4e5862')
    for j,m in enumerate(meshes):
        y=105+j*535;d.text((20,y-22),['v4.7 baseline','v4.7.1 sculpt candidate'][j],font=ImageFont.truetype(bf,17),fill='#17212d')
        for i,(a,label) in enumerate([(0,'Front'),(45,'Three-quarter'),(90,'Profile')]):
            x=20+i*413;canvas.paste(render(m,a),(x,y));d.text((x+200,y+497),label,anchor='mm',font=ImageFont.truetype(bf,17),fill='#17212d')
    canvas.save(out)
