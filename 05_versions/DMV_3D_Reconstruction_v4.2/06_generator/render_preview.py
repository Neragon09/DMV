import numpy as np, trimesh, cv2, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
m=trimesh.load(R/'02_mesh/DMV_Facial_v42_body.obj',force='mesh')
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

from sys import argv
P=Path(argv[1]) if len(argv)>1 else R.parent/'DMV_3D_Reconstruction_v4.1'
def loadhead(path,version):
    m=trimesh.load(path/'02_mesh'/f'DMV_Facial_{version}_body.obj',force='mesh');m.visual.vertex_colors=[192,200,214,255];h=head(m);es=[trimesh.load(path/'02_mesh'/f'{n}.obj',force='mesh') for n in ['Eye_R','Eye_L']];return trimesh.util.concatenate([h]+es)
old=loadhead(P,'v41');new=loadhead(R,'v42');W,H=1600,900;im=Image.new('RGB',(W,H),'#f3f5f7');d=ImageDraw.Draw(im);d.text((25,20),'DMV v4.2 | PHOTO-GUIDED FACIAL FIT',font=ImageFont.truetype(bold,32),fill='#172334');d.text((25,65),'Actual mesh render | same body geometry | identity not yet accepted',font=ImageFont.truetype(font,20),fill='#526274')
for i,(label,obj,eye) in enumerate([('v4.1 FRONT',old,[0,-1,0]),('v4.2 FRONT',new,[0,-1,0]),('v4.2 3/4',new,[-.65,-.76,0]),('v4.2 PROFILE',new,[-1,0,0])]):
    x=20+i*395;im.paste(render(obj,eye,[0,0,1],375,570),(x,105));d.text((x+188,690),label,font=ImageFont.truetype(bold,21),fill='#172334',anchor='mt')
ref=Image.open(R/'01_source/primary_face.jpg').crop((175,85,470,435));ref.thumbnail((160,170));im.paste(ref,(25,722));d.text((195,739),'Primary photo (original crop)',font=ImageFont.truetype(bold,20),fill='#172334');d.text((195,775),'11 manually selected anchors; symmetric shape fit.\nOccluded eye and 3D depth remain uncertain.',font=ImageFont.truetype(font,18),fill='#526274',spacing=8);d.text((940,739),'Prototype only',font=ImageFont.truetype(bold,22),fill='#172334');d.text((940,775),'No true eyelid topology, hair, or skin texture.\nEmbedded eyeballs remain separate objects.',font=ImageFont.truetype(font,18),fill='#526274',spacing=8)
im.save(R/'05_preview/DMV_v42_face_preview.png')
