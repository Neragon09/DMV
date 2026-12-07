from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,trimesh
ROOT=Path(__file__).parent
# Reuse verified CPU rasterizer, with different crop framing for neck/shoulders.
code=(ROOT/'render_review_base.py').read_text().split("if __name__")[0]
headscope={};exec(code,headscope)
upperscope={};exec(code.replace('v[:,2]-=1.524','v[:,2]-=1.45').replace('scale=1640','scale=1000'),upperscope)
head=trimesh.load(ROOT/'v4.7.2/head.obj',process=False); upper=trimesh.load(ROOT/'v4.8/preview_upper.obj',process=False)
canvas=Image.new('RGB',(1260,1190),'white');d=ImageDraw.Draw(canvas);f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bf='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';F=lambda s:ImageFont.truetype(f,s);B=lambda s:ImageFont.truetype(bf,s)
d.text((25,17),'DMV v4.8 | Experimental integration',font=B(30),fill='#17212d');d.text((25,59),'Actual mesh rasterization • no AI portrait • identity and seam approval pending',font=F(17),fill='#4e5862')
for j,(m,fn,label) in enumerate([(head,headscope['render'],'v4.7.2 head candidate'),(upper,upperscope['render'],'v4.8 welded geometry (cropped to upper body)')]):
 y=105+j*535;d.text((20,y-22),label,font=B(17),fill='#17212d')
 for i,(a,n) in enumerate([(0,'Front'),(45,'Three-quarter'),(90,'Profile')]):
  x=20+i*413;canvas.paste(fn(m,a),(x,y));d.text((x+200,y+497),n,anchor='mm',font=B(17),fill='#17212d')
canvas.save(ROOT/'DMV_v48_actual_review.png')
