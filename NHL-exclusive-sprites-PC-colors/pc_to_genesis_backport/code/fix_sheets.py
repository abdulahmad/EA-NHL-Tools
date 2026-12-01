"""Contact sheets of every frame direct_map.py changed: A before, B after (Genesis, BOS home), C what changed.
Reads validation/direct_map/before_idx/ (the earlier idx PNGs) and idx/."""
import sys,os
import numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
import conv
from direct_map import pc_pics,pcarr,dots
OUT=BK+'validation/direct_map/sheets/'; os.makedirs(OUT,exist_ok=True)
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
ICE=(236,236,228); YEL=(255,230,0); BLU=(0,90,200); GREY=(110,110,110)
def rgb(g):
  o=np.zeros(g.shape+(3,),np.uint8); o[:]=ICE; m=g>0; o[m]=conv.GRGB[g[m]]; return o
def big(o,z): im=Image.fromarray(o); return im.resize((im.width*z,im.height*z),Image.NEAREST)
def ring(im,pts,z):
  """one ring per blob of marked pixels (blobs = 8-connected after a 1 px merge)"""
  d=ImageDraw.Draw(im)
  if not len(pts): return im
  from scipy import ndimage
  ys,xs=zip(*pts); m=np.zeros((max(ys)+2,max(xs)+2),bool); m[list(ys),list(xs)]=True
  lab,k=ndimage.label(ndimage.binary_dilation(m,np.ones((3,3),bool)),np.ones((3,3),bool))
  for i in range(1,k+1):
    by,bx=np.nonzero((lab==i)&m)
    cx,cy=(bx.min()+bx.max()+1)*z/2,(by.min()+by.max()+1)*z/2; r=max(np.ptp(bx)+1,np.ptp(by)+1)*z/2+max(5,z)
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=YEL,width=3); d.ellipse([cx-r-2,cy-r-2,cx+r+2,cy+r+2],outline=(0,0,0),width=1)
  return im
def cell(n,old,new,dmask,z):
  ch=new!=old
  a=ring(big(rgb(old),z),list(zip(*np.nonzero(dmask&ch))),z)
  b=ring(big(rgb(new),z),list(zip(*np.nonzero(dmask&ch))),z)
  c=np.zeros(old.shape+(3,),np.uint8); c[:]=ICE; c[(old>0)|(new>0)]=GREY; c[ch&~dmask]=YEL; c[ch&dmask]=BLU
  c=ring(big(c,z),list(zip(*np.nonzero(dmask&ch))),z)
  return [a,b,c]
LEG=['A = before (earlier backport)   B = after (direct zone map)',
     'C = what changed:  YELLOW = recoloured by the zone map,',
     '     BLUE = shadow dot made transparent,  GREY = unchanged',
     'Yellow rings = shadow dots (95 PC ice glints in the skate shadow)',
     'Colours: Genesis Bruins home palette.  PC frame numbers count from 0.']
def pages(title,items,stem,z):
  W=1000; top=56+24*len(LEG); files=[]; pad=8
  boxes=[]
  for lab,ims in items:
    w=max(sum(t.width for t in ims)+pad*4,170); h=max(t.height for t in ims)+58; boxes.append((lab,ims,w,h))
  # flow layout into rows, rows into pages of <= 1000 px tall
  rows=[];cur=[];x=10
  for b in boxes:
    if cur and x+b[2]>W-10: rows.append(cur);cur=[];x=10
    cur.append(b); x+=b[2]+10
  if cur: rows.append(cur)
  pgs=[];cur=[];y=top
  for r in rows:
    h=max(b[3] for b in r)+10
    if cur and y+h>990: pgs.append(cur);cur=[];y=top
    cur.append(r); y+=h
  if cur: pgs.append(cur)
  for pg,rs in enumerate(pgs,1):
    H=top+sum(max(b[3] for b in r)+10 for r in rs)+6
    im=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((12,8),f'{title}  (page {pg}/{len(pgs)})',font=FB(24),fill=(0,0,0))
    for k,t in enumerate(LEG): d.text((12,42+24*k),t,font=FB(17),fill=(0,0,0))
    y=top
    for r in rs:
      rh=max(b[3] for b in r); x=10
      for lab,ims,w,h in r:
        d.rectangle([x,y,x+w,y+rh],outline=(0,0,0),width=2); d.text((x+6,y+2),lab,font=FB(24),fill=(0,0,0))
        cx=x+pad; ih=rh-58
        for j,t in enumerate(ims):
          d.text((cx,y+30),'ABC'[j],font=FB(16),fill=(0,0,0)); im.paste(t,(cx,y+50+(ih-t.height)//2)); cx+=t.width+pad
        x+=w+10
      y+=rh+10
    f=OUT+f'{stem}_{pg:02d}.png'; im.save(f); files.append(f)
  return files
if __name__=='__main__':
  L=pd.read_csv(BK+'validation/direct_map/changes.csv'); P=pc_pics(); out=[]
  import glob
  for f in glob.glob(OUT+'*.png'): os.remove(f)
  groups=[(L[L.shadow_dot_px>0],'Shadow dots removed (+ zone map)','dots',5),
          (L[L.kind=='skater'],'Zone map fix: skaters','skaters',2),(L[L.kind=='goalie'],'Zone map fix: goalies','goalies',2)]
  for sel,title,stem,z in groups:
    items=[]
    for r in sel.itertuples():
      n=r.pc_frame; old=np.array(Image.open(BK+f'validation/direct_map/before_idx/pc_{n}_g94idx.png')).astype(int)
      new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int); dm=dots(pcarr(P[n]))
      items.append((f'PC {n}',cell(n,old,new,dm,z)))
    if items: out+=pages(title,items,stem,z)
  print('\n'.join(out))
