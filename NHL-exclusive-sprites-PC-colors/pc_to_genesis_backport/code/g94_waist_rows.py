"""Diagnostic: the three waist stripes on the anthem frames (PC waist 1 / 2 / 3), Chicago and Boston home.
TOP STRIPE = PC waist 1 (168-170), MIDDLE = PC waist 2 (171-173), LOWER = PC waist 3 (174-176).
Per team: NHL 95 PC's own colours, the Genesis backport clean, and the backport marked. Pictures = the idx folder given
(default: validation/g94_top_stripe/before_idx/, the state before the top-stripe fix)."""
import sys,os,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
from g94_sheets import CHI,BOS,rgb,BG
from direct_map import pc_pics,pcarr
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
ROWS=[('TOP STRIPE',[168,169,170],(255,230,0)),('MIDDLE',[171,172,173],(0,90,255)),('LOWER',[174,175,176],(255,255,255))]
SRC=sys.argv[1] if len(sys.argv)>1 else BK+'validation/g94_top_stripe/before_idx/'
OUT=sys.argv[2] if len(sys.argv)>2 else BK+'validation/g94_top_stripe/waist_rows_diagnostic.png'
PCPAL={t:{int(k):tuple(v) for k,v in d.items()} for t,d in json.load(open(HERE+'/pc_home_pal.json')).items()}   # NHL 95 PC home palettes
P=pc_pics(); ANTH=[369,370,371,380,381]
def box(n):
  a=pcarr(P[n]); ys=np.nonzero(np.isin(a,[i for _,ix,_ in ROWS for i in ix]).any(1))[0]; xs=np.nonzero((a!=255).any(0))[0]
  return a,ys.min()-3,ys.max()+4,xs.min(),xs.max()+1
def pic(n,pal,z,mark,pcteam=None):
  a,y0,y1,x0,x1=box(n)
  if pcteam:
    c=np.array([[PCPAL[pcteam][int(v)] if v!=255 else BG for v in r] for r in a[y0:y1,x0:x1]],np.uint8)
  else:
    g=np.array(Image.open(SRC+f'pc_{n}_g94idx.png')).astype(int); c=rgb(g,pal)[y0:y1,x0:x1].copy(); c[g[y0:y1,x0:x1]==0]=BG
  im=Image.fromarray(c.astype(np.uint8)).resize(((x1-x0)*z,(y1-y0)*z),Image.NEAREST); d=ImageDraw.Draw(im); rowy={}
  for lab,ix,col in ROWS:
    m=np.isin(a,ix)[y0:y1,x0:x1]; yy=np.nonzero(m.any(1))[0]; rowy[lab]=(np.median(yy)+.5)*z if len(yy) else None
    if not mark: continue
    H,W=m.shape
    for y in range(H):
      for x in range(W):
        if not m[y,x]: continue
        for dy,dx,e in ((-1,0,'t'),(1,0,'b'),(0,-1,'l'),(0,1,'r')):
          if 0<=y+dy<H and 0<=x+dx<W and m[y+dy,x+dx]: continue
          X0,Y0,X1,Y1=x*z,y*z,(x+1)*z-1,(y+1)*z-1
          seg={'t':(X0,Y0,X1,Y0),'b':(X0,Y1,X1,Y1),'l':(X0,Y0,X0,Y1),'r':(X1,Y0,X1,Y1)}[e]
          d.line(seg,fill=(0,0,0),width=5); d.line(seg,fill=col,width=3)
  return im,rowy
def indices(n,ix):
  a=pcarr(P[n]); g=np.array(Image.open(SRC+f'pc_{n}_g94idx.png')).astype(int); v,c=np.unique(g[np.isin(a,ix)],return_counts=True)
  return ', '.join(f'{int(k)} x{int(m)}' for k,m in zip(v,c))
W=1000; im=Image.new('RGB',(W,2600),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Waist stripes on the anthem frames: which row is which',font=FB(26),fill=(0,0,0))
for k,t in enumerate(['PC = NHL 95 PC\'s own colours.  CLEAN = Genesis backport as it was.  MARKED = same, rows outlined.',
                      'TOP STRIPE = yellow outline (PC waist 1, 168-170: red on Chicago, gold on Boston in the PC game).',
                      'MIDDLE = blue outline (PC waist 2, 171-173).  LOWER = white outline (PC waist 3, 174-176).',
                      'The earlier fix wrongly changed MIDDLE.  Blue-grey = transparent.  PC frames count from 0.']):
  d.text((12,44+20*k),t,font=FB(14),fill=(0,0,0))
y=132
for pal,tn,pt in ((CHI,'Chicago home','chi'),(BOS,'Boston home','bos')):
  d.text((12,y),tn+'  -  PC 369 enlarged',font=FB(22),fill=(0,0,0)); y+=32
  z=14; pc,_=pic(369,pal,z,False,pt); cl,_=pic(369,pal,z,False); mk,ry=pic(369,pal,z,True)
  x=12
  for lab,c in (('PC',pc),('CLEAN',cl),('MARKED',mk)):
    d.text((x,y),lab,font=FB(20),fill=(0,0,0)); im.paste(c,(x,y+26)); x+=c.width+14
  mx=x-14-mk.width; ex=mx+mk.width; lx=ex+40; top=y+26
  for j,(lab,ix,col) in enumerate(ROWS):
    if ry[lab] is None: continue
    ty=top+int(ry[lab]); ly=top+20+j*60
    d.line((ex+2,ty,lx-6,ly),fill=(0,0,0),width=4); d.polygon([(ex+2,ty),(ex+14,ty-7),(ex+12,ty+8)],fill=(0,0,0))
    d.rectangle([lx,ly-12,lx+24,ly+12],fill=col,outline=(0,0,0),width=2)
    d.text((lx+32,ly-22),lab,font=FB(24),fill=(0,0,0)); d.text((lx+32,ly+6),'Genesis: '+indices(369,ix),font=FB(14),fill=(0,0,0))
  y=top+max(mk.height,200)+12
  d.text((12,y),'Same rows on the other anthem frames (marked):',font=FB(16),fill=(0,0,0)); y+=24; x=12; h=0
  for n in ANTH[1:]:
    mk,_=pic(n,pal,7,True); d.text((x,y),f'PC {n}',font=FB(16),fill=(0,0,0)); im.paste(mk,(x,y+22)); x+=mk.width+40; h=max(h,mk.height)
  y+=22+h+12
  d.text((12,y),'Palette:',font=FB(15),fill=(0,0,0))
  for j,k in enumerate((44,43,45,41,40,37,36,35)):
    xx=100+j*110; d.rectangle([xx,y,xx+24,y+18],fill=pal[k],outline=(0,0,0)); d.text((xx+30,y+1),str(k),font=FB(15),fill=(0,0,0))
  d.text((100,y+22),'44/43/45 = jersey ramp D (light/medium/dark)   41/40 = ramp B (light/dark)   37/36/35 = pants ramp A',font=FB(13),fill=(0,0,0))
  y+=54
os.makedirs(os.path.dirname(OUT),exist_ok=True); im.crop((0,0,W,y)).save(OUT); print(OUT)
