import numpy as np, trimesh, cv2, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
m=trimesh.load(R/'02_mesh/DMV_Anatomical_120k.obj',force='mesh')
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def render(m,eye,up,w,h,bounds=None):
 eye=np.array(eye,dtype=float);eye/=np.linalg.norm(eye);up=np.array(up,dtype=float);right=np.cross(up,eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 v=m.vertices; xy=np.column_stack([v@right,v@up]); dep=v@eye
 if bounds is None: bounds=(xy.min(0),xy.max(0))
 lo,hi=np.array(bounds);center=(lo+hi)/2;sc=min((w-20)/(hi[0]-lo[0]),(h-20)/(hi[1]-lo[1]));points=(xy-center)*sc;points[:,0]+=w/2;points[:,1]=h/2-points[:,1];points=np.rint(points).astype(np.int32)
 fn=m.face_normals; fc=m.faces; n=fn@eye; visible=np.flatnonzero(n>0); order=visible[np.argsort(dep[fc[visible]].mean(1))]; light=eye*.7+up*.55-right*.4;light/=np.linalg.norm(light);shade=np.clip(.32+.68*(fn@light),.22,1); shades=np.clip(np.array([192,200,214])[None,:]*shade[:,None]+10,0,255).astype(np.uint8)
 canvas=np.full((h,w,3),[232,236,240],np.uint8)
 for j in order: cv2.fillConvexPoly(canvas,points[fc[j]],tuple(map(int,shades[j])),lineType=cv2.LINE_8)
 return Image.fromarray(canvas)
views=[('FRONT',[0,-1,0]),('FRONT 3/4',[-.65,-.76,0]),('RIGHT',[-1,0,0]),('BACK',[0,1,0])]
W,H=1500,890;im=Image.new('RGB',(W,H),'#f3f5f7');d=ImageDraw.Draw(im);d.text((24,18),'DMV v3.0  |  ANATOMICAL MESH',font=ImageFont.truetype(bold,29),fill='#172334');d.text((25,55),'Actual exported geometry • procedural anatomy study • head remains a placeholder',font=ImageFont.truetype(font,18),fill='#526274')
for i,(name,eye) in enumerate(views):
 x=20+i*370;im.paste(render(m,eye,[0,0,1],350,730),(x,90));d.text((x+175,836),name,font=ImageFont.truetype(bold,20),fill='#172334',anchor='mt')
im.save(R/'05_preview/DMV_v3_mesh_preview.png')
# Detail panels, cropped mesh faces but no extra geometry; close-up actual export.
def crop(m,mask):
 return m.submesh([np.flatnonzero(mask[m.faces].all(axis=1))],append=True,repair=False)
v=m.vertices; hand=crop(m,(v[:,0]<-.19)&(v[:,2]<.83)&(v[:,2]>.64));foot=crop(m,(v[:,0]<0)&(v[:,2]<.125));
im=Image.new('RGB',(1200,690),'#f3f5f7');d=ImageDraw.Draw(im);d.text((24,15),'DMV v3.0  |  HAND & FOOT DETAIL',font=ImageFont.truetype(bold,29),fill='#172334');d.text((25,52),'Actual mesh geometry • generic digits • not a scan',font=ImageFont.truetype(font,18),fill='#526274')
for i,(name,obj,eye,up) in enumerate([('HAND FRONT',hand,[0,-1,0],[0,0,1]),('HAND 3/4',hand,[-.6,-.8,0],[0,0,1]),('FOOT TOP',foot,[0,0,1],[0,-1,0]),('FOOT 3/4',foot,[-.45,-.65,.6],[0,0,1])]):
 x=20+i*295;im.paste(render(obj,eye,up,280,550),(x,90));d.text((x+140,650),name,font=ImageFont.truetype(bold,17),fill='#172334',anchor='mt')
im.save(R/'05_preview/DMV_v3_digit_detail.png')
