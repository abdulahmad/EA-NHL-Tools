"""Close-up of the top waist line on the anthem frames, before (option A) / after (solid 40), Chicago and Boston home."""
import sys,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
import fix_sheets as FS
from g94_sheets import CHI,BOS,rgb
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
OUT=BK+'validation/g94_waist/'; ANTH=[369,370,371,380,381]; Z=10
def crop(n):
  old=np.array(Image.open(OUT+f'before_idx/pc_{n}_g94idx.png')).astype(int); new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
  ys,xs=np.nonzero(new!=old); y0=max(ys.min()-3,0); y1=ys.max()+4; x0=max(xs.min()-2,0); x1=xs.max()+3
  return old[y0:y1,x0:x1],new[y0:y1,x0:x1]
W=1000; colw=190
im=Image.new('RGB',(W,1000),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Top waist line: solid dark (40), anthem frames',font=FB(24),fill=(0,0,0))
for k,t in enumerate(['BEFORE = option A (41/40 alternating dots).  AFTER = solid 40 across the whole line.',
                      'Yellow rings = the changed line.  Blue-grey = transparent.  PC frames count from 0.']):
  d.text((12,42+22*k),t,font=FB(15),fill=(0,0,0))
y=96
for pal,tn in ((CHI,'Chicago home'),(BOS,'Boston home')):
  for lab in ('BEFORE','AFTER'):
    d.text((12,y),f'{lab}',font=FB(30),fill=(0,0,0)); d.text((180,y+8),tn,font=FB(18),fill=(0,0,0)); y+=40; h=0
    for i,n in enumerate(ANTH):
      o,nw=crop(n); g=o if lab=='BEFORE' else nw; pts=list(zip(*np.nonzero(o!=nw)))
      t=FS.ring(FS.big(rgb(g,pal),Z),pts,Z); cx=12+i*colw
      d.text((cx,y),f'PC {n}',font=FB(16),fill=(0,0,0)); im.paste(t,(cx+(colw-10-t.width)//2,y+22)); h=max(h,t.height)
    y+=22+h+14
  # palette strip for the two waist colours
  d.text((12,y),f'{tn}:',font=FB(15),fill=(0,0,0))
  for j,k in enumerate((40,41)):
    d.rectangle([150+j*230,y,176+j*230,y+18],fill=pal[k],outline=(0,0,0)); d.text((182+j*230,y+1),f'{k} ramp B {"dark" if k==40 else "light"}',font=FB(15),fill=(0,0,0))
  y+=34
im.crop((0,0,W,y)).save(OUT+'waist_closeup.png'); print(OUT+'waist_closeup.png')
