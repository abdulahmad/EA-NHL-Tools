"""Close-up of the TOP waist stripe on the anthem frames, before (option A) / after (solid 40), Chicago and Boston home.
BEFORE = option A as Abdul picked it (the middle row, PC waist 2, is back to this); AFTER = the top stripe (PC waist 1 and the
sleeve-stripe pixels continuing its row) solid 40. Yellow outline = the changed pixels."""
import sys,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
import fix_sheets as FS
from g94_sheets import CHI,BOS,rgb,BG
from direct_map import pc_pics,pcarr
P=pc_pics()
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
OUT=BK+'validation/g94_top_shade/'; OPTA=BK+'validation/g94_waist/before_idx/'; ANTH=[369,370,371,380,381]; Z=9
def crop(n):
  old=np.array(Image.open(OPTA+f'pc_{n}_g94idx.png')).astype(int); new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
  m=np.isin(pcarr(P[n]),[168,169,170]); ys,xs=np.nonzero(m); y0=max(ys.min()-4,0); y1=ys.max()+5; x0=max(xs.min()-3,0); x1=xs.max()+4
  return old[y0:y1,x0:x1],new[y0:y1,x0:x1],m[y0:y1,x0:x1]
def outline(im,m,z,col=(255,230,0)):
  """bright yellow outline (black edged) around the pixels in mask m"""
  d=ImageDraw.Draw(im); H,W=m.shape
  for y,x in zip(*np.nonzero(m)):
    for dy,dx,e in ((-1,0,'t'),(1,0,'b'),(0,-1,'l'),(0,1,'r')):
      if 0<=y+dy<H and 0<=x+dx<W and m[y+dy,x+dx]: continue
      X0,Y0,X1,Y1=x*z,y*z,(x+1)*z-1,(y+1)*z-1
      seg={'t':(X0,Y0,X1,Y0),'b':(X0,Y1,X1,Y1),'l':(X0,Y0,X0,Y1),'r':(X1,Y0,X1,Y1)}[e]
      d.line(seg,fill=(0,0,0),width=5); d.line(seg,fill=col,width=3)
  return im
def tile(g,pal):
  c=rgb(g,pal).copy(); c[g==0]=BG; return FS.big(c,Z)
W=1000; colw=192
im=Image.new('RGB',(W,1200),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'TOP waist stripe: one solid shade (43), anthem frames',font=FB(24),fill=(0,0,0))
for k,t in enumerate(['BEFORE = option A (top stripe alternates 44 / 43).  AFTER = 43 (jersey medium) across the whole stripe.',
                      'Yellow outline = the top stripe (PC waist 1).  Nothing outside it changes; no colour changes.',
                      'Blue-grey = transparent.  PC frames count from 0.']):
  d.text((12,42+20*k),t,font=FB(14),fill=(0,0,0))
y=110
for pal,tn in ((CHI,'Chicago home'),(BOS,'Boston home')):
  for lab in ('BEFORE','AFTER'):
    d.text((12,y),lab,font=FB(30),fill=(0,0,0)); d.text((180,y+8),tn,font=FB(18),fill=(0,0,0)); y+=40; h=0
    for i,n in enumerate(ANTH):
      o,nw,m=crop(n); g=o if lab=='BEFORE' else nw
      t=outline(tile(g,pal),m,Z); cx=12+i*colw
      d.text((cx,y),f'PC {n}',font=FB(16),fill=(0,0,0)); im.paste(t,(cx+(colw-10-t.width)//2,y+22)); h=max(h,t.height)
    y+=22+h+12
  d.text((12,y),f'{tn}:',font=FB(15),fill=(0,0,0))
  for j,(k,nm) in enumerate(((44,'jersey light'),(43,'jersey medium'),(45,'jersey dark'))):
    d.rectangle([150+j*210,y,176+j*210,y+18],fill=pal[k],outline=(0,0,0)); d.text((182+j*210,y+1),f'{k} {nm}',font=FB(14),fill=(0,0,0))
  y+=34
im.crop((0,0,W,y)).save(OUT+'top_stripe_closeup.png'); print(OUT+'top_stripe_closeup.png')
