import numpy as np, trimesh, cv2, math
from numba import njit
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
m=trimesh.load(R/'02_mesh/DMV_Facial_v43_body.obj',force='mesh')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
@njit(cache=True)
def raster(canvas, points, dep, fc, visible, shades):
    h,w=canvas.shape[:2]; zbuf=np.full((h,w),-1.e20)
    for j in visible:
        i0,i1,i2=fc[j]; ax,ay=points[i0]; bx,by=points[i1]; cx,cy=points[i2]
        den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(den)<1.e-8:continue
        for yy in range(max(0,int(np.floor(min(ay,by,cy)))),min(h,int(np.ceil(max(ay,by,cy)))+1)):
            for xx in range(max(0,int(np.floor(min(ax,bx,cx)))),min(w,int(np.ceil(max(ax,bx,cx)))+1)):
                p=xx+.5;q=yy+.5;u=((by-cy)*(p-cx)+(cx-bx)*(q-cy))/den;vv=((cy-ay)*(p-cx)+(ax-cx)*(q-cy))/den;ww=1-u-vv
                if min(u,vv,ww)<-1.e-6:continue
                zz=u*dep[i0]+vv*dep[i1]+ww*dep[i2]
                if zz>zbuf[yy,xx]:
                    zbuf[yy,xx]=zz;canvas[yy,xx]=shades[j]
    return canvas

def render(m,eye,up,w,h,bounds=None):
 eye=np.array(eye,dtype=float);eye/=np.linalg.norm(eye);up=np.array(up,dtype=float);right=np.cross(up,eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 v=m.vertices; xy=np.column_stack([v@right,v@up]); dep=v@eye
 if bounds is None: bounds=(xy.min(0),xy.max(0))
 lo,hi=np.array(bounds);center=(lo+hi)/2;sc=min((w-20)/(hi[0]-lo[0]),(h-20)/(hi[1]-lo[1]));points=(xy-center)*sc;points[:,0]+=w/2;points[:,1]=h/2-points[:,1];points=points.astype(np.float64)
 fn=m.face_normals; fc=m.faces; n=fn@eye; visible=np.flatnonzero(n>0); order=visible[np.argsort(dep[fc[visible]].mean(1))]; light=eye*.7+up*.55-right*.4;light/=np.linalg.norm(light);smoothn=m.vertex_normals[fc].mean(axis=1); shade=np.clip(.40+.60*(smoothn@light),.25,1); colors=m.visual.vertex_colors[fc,:3].mean(axis=1); shades=np.clip(colors*shade[:,None]+9,0,255).astype(np.uint8)
 canvas=np.full((h,w,3),[232,236,240],np.uint8)
 canvas=raster(canvas,points,dep,fc,visible,shades)
 return Image.fromarray(canvas)

def head(m):
 return m.submesh([np.flatnonzero((m.vertices[:,2]>1.376)[m.faces].all(axis=1))],append=True,repair=False)

from sys import argv
P=Path(argv[1]) if len(argv)>1 else R.parent/'DMV_3D_Reconstruction_v4.2'
def loadhead(path,version):
    body=trimesh.load(path/'02_mesh'/f'DMV_Facial_{version}_body.obj',force='mesh');body.visual.vertex_colors=[192,200,214,255];h=head(body);names=['Eye_R','Eye_L']+(['Teeth_Upper','Teeth_Lower'] if version=='v43' else []);es=[trimesh.load(path/'02_mesh'/f'{n}.obj',force='mesh') for n in names];return trimesh.util.concatenate([h]+es)
old=loadhead(P,'v42');new=loadhead(R,'v43');W,H=1600,900;im=Image.new('RGB',(W,H),'#f3f5f7');d=ImageDraw.Draw(im);d.text((25,20),'DMV v4.3 | LOCAL FACIAL TOPOLOGY',font=ImageFont.truetype(bold,32),fill='#172334');d.text((25,65),'Actual mesh render | recessed eyes & mouth | identity not yet accepted',font=ImageFont.truetype(font,20),fill='#526274')
for i,(label,obj,eye) in enumerate([('v4.2 FRONT',old,[0,-1,0]),('v4.3 FRONT',new,[0,-1,0]),('v4.3 3/4',new,[-.65,-.76,0]),('v4.3 PROFILE',new,[-1,0,0])]):
    x=20+i*395;im.paste(render(obj,eye,[0,0,1],375,570),(x,105));d.text((x+188,690),label,font=ImageFont.truetype(bold,21),fill='#172334',anchor='mt')
ref=Image.open(R/'01_source/primary_face.jpg').crop((175,85,470,435));ref.thumbnail((160,170));im.paste(ref,(25,722));d.text((195,739),'Primary reference (original crop)',font=ImageFont.truetype(bold,20),fill='#172334');d.text((195,775),'v4.2 fit inherited; no new photometric fit.\nExternal template could not be downloaded.',font=ImageFont.truetype(font,18),fill='#526274',spacing=8);d.text((940,739),'Prototype only',font=ImageFont.truetype(bold,22),fill='#172334');d.text((940,775),'Triangulated rings; no rig or skin texture.\nCollision & identity require review.',font=ImageFont.truetype(font,18),fill='#526274',spacing=8)
im.save(R/'05_preview/DMV_v43_face_preview.png')
