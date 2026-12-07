import numpy as np, trimesh, cv2, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
m=trimesh.load(R/'02_mesh/DMV_Facial_v41_body.obj',force='mesh')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def render(m,eye,up,w,h,bounds=None):
 eye=np.array(eye,dtype=float);eye/=np.linalg.norm(eye);up=np.array(up,dtype=float);right=np.cross(up,eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 v=m.vertices; xy=np.column_stack([v@right,v@up]); dep=v@eye
 if bounds is None: bounds=(xy.min(0),xy.max(0))
 lo,hi=np.array(bounds);center=(lo+hi)/2;sc=min((w-20)/(hi[0]-lo[0]),(h-20)/(hi[1]-lo[1]));points=(xy-center)*sc;points[:,0]+=w/2;points[:,1]=h/2-points[:,1];points=np.rint(points).astype(np.int32)
 fn=m.face_normals; fc=m.faces; n=fn@eye; visible=np.flatnonzero(n>0); order=visible[np.argsort(dep[fc[visible]].mean(1))]; light=eye*.7+up*.55-right*.4;light/=np.linalg.norm(light);smoothn=m.vertex_normals[fc].mean(axis=1); shade=np.clip(.40+.60*(smoothn@light),.25,1); colors=m.visual.vertex_colors[fc,:3].mean(axis=1); shades=np.clip(colors*shade[:,None]+9,0,255).astype(np.uint8)
 canvas=np.full((h,w,3),[232,236,240],np.uint8)
 for j in order: cv2.fillConvexPoly(canvas,points[fc[j]],tuple(map(int,shades[j])),lineType=cv2.LINE_8)
 return Image.fromarray(canvas)

def head(m):
 return m.submesh([np.flatnonzero((m.vertices[:,2]>1.376)[m.faces].all(axis=1))],append=True,repair=False)
m.visual.vertex_colors=[192,200,214,255];hm=head(m);old=head(trimesh.load(R.parent/'DMV_3D_Reconstruction_v4.0/02_mesh/DMV_Facial_v4.obj',force='mesh'));old.visual.vertex_colors=[192,200,214,255]
es=[]
for n in ['Eye_R','Eye_L']:
    e=trimesh.load(R/'02_mesh'/f'{n}.obj',force='mesh');es.append(e)
hm=trimesh.util.concatenate([hm]+es)
W,H=1600,965;im=Image.new('RGB',(W,H),'#f3f5f7');d=ImageDraw.Draw(im);d.text((26,20),'DMV v4.1 | FACIAL REFINEMENT PROTOTYPE',font=ImageFont.truetype(bold,32),fill='#172334');d.text((27,65),'Actual mesh • softened relief • separate eye geometry • identity not verified',font=ImageFont.truetype(font,20),fill='#526274')
for i,(name,obj,eye) in enumerate([('v4.0 FRONT',old,[0,-1,0]),('v4.1 FRONT',hm,[0,-1,0]),('v4.1 3/4',hm,[-.65,-.76,0]),('v4.1 RIGHT',hm,[-1,0,0])]):
    x=20+i*395;im.paste(render(obj,eye,[0,0,1],375,570),(x,105));d.text((x+188,695),name,font=ImageFont.truetype(bold,21),fill='#172334',anchor='mt')
for i,(fn,label) in enumerate([('face_front_crop.png','Original turnaround: front'),('face_right_crop.png','Original turnaround: right')]):
    img=Image.open(R/'01_source'/fn);img.thumbnail((165,195));img=img.resize((int(img.width*1.4),int(img.height*1.4))) if img.height<135 else img;x=30+i*415;im.paste(img,(x,745));d.text((x+185,775),label,font=ImageFont.truetype(font,15),fill='#526274')
d.text((880,770),'Geometry prototype only',font=ImageFont.truetype(bold,24),fill='#172334');d.text((880,807),'Embedded eye spheres; closed skin relief.\nNo hair, skin textures or true eyelid topology.\nNew photo not available for file-based fitting.',font=ImageFont.truetype(font,18),fill='#526274',spacing=10)
im.save(R/'05_preview/DMV_v41_face_preview.png')
