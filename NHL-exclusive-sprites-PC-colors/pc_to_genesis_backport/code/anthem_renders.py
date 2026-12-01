"""Anthem sprite (PC 369) check renders for Abdul, 30 Nov 2026.
 A  PC 369, PC indices, palette = the unique-colour Genesis palette ported to PC (each PC index gets the colour of the
    Genesis index direct_map.G sends it to; PC-only colour 1, the ice glint, keeps its PC ice white)
 B  Genesis backport of 369 (idx/pc_369_g94idx.png), Genesis unique-colour palette  -> must equal A
 C  PC 369, Bruins home PC palette
 D  Genesis backport, Bruins PC palette backported to Genesis: each Genesis index takes the Bruins PC colour of the PC
    index that most often lands on it across all backported team frames, rounded to the Genesis 36-step levels
Also: before/after of 369 with the removed shadow dots ringed in yellow."""
import sys,os,collections
import numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path[:0]=[HERE,os.path.join(BK,'..','pc_sprite_gaps')]
from direct_map import G,pc_pics,pcarr,dots,ZONE_OF
from pal import teamact,GP,RINK
OUT=BK+'validation/direct_map/anthem369/'; os.makedirs(OUT,exist_ok=True)
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
BG=(236,236,228); YEL=(255,230,0); N=369; Z=10
GIDX=list(range(33,48))
GNAME={33:'blade',34:'black',35:'ramp A dark',36:'ramp A med',37:'ramp A light',38:'skin light',39:'skin dark',40:'ramp B dark',
 41:'ramp B light',42:'colour C',43:'ramp D med',44:'ramp D light',45:'ramp D dark',46:'stick',47:'shadow'}
P=pc_pics(); a=pcarr(P[N]); g=np.array(Image.open(BK+f'idx/pc_{N}_g94idx.png')).astype(int)
g_old=np.array(Image.open(BK+f'validation/direct_map/before_idx/pc_{N}_g94idx.png')).astype(int)
BOS=teamact('bos','h')
# A palette: unique Genesis palette ported to PC
PA=np.zeros((256,3),int); PA[:]=RINK
for i in range(256):
  if G[i]>=0: PA[i]=GP[G[i]]
# D palette: Bruins PC colours backported to Genesis
man=pd.read_csv(BK+'manifest.csv'); cnt={k:collections.Counter() for k in GIDX}
for r in man[man.kind!='fixed'].itertuples():
  pa=pcarr(P[r.pc_frame]); pg=np.array(Image.open(BK+f'idx/pc_{r.pc_frame}_g94idx.png')).astype(int)
  m=(pa!=255)&(G[pa]>=0)&(pg==G[pa])
  for i,c in collections.Counter(pa[m].tolist()).items(): cnt[G[i]][i]+=c
CANON={k:cnt[k].most_common(1)[0][0] for k in GIDX if cnt[k]}
q=lambda c: np.clip(np.round(np.asarray(c)/36.0)*36,0,252).astype(int)
GD=np.zeros((256,3),int)
for k in GIDX: GD[k]=q(BOS[CANON[k]])
pd.DataFrame([dict(genesis_index=k,name=GNAME[k],genesis_unique_rgb=' '.join(map(str,GP[k])),canonical_pc_index=CANON[k],
  canonical_pc_zone=ZONE_OF.get(CANON[k],'fixed'),bos_pc_rgb=' '.join(map(str,BOS[CANON[k]])),bos_on_genesis_rgb=' '.join(map(str,GD[k])),
  pc_indices_in_369=' '.join(str(i) for i in sorted(set(a[(a!=255)].tolist())) if G[i]==k)) for k in GIDX]).to_csv(OUT+'palettes_369.csv',index=False)

def pc_rgb(pal,arr): o=np.zeros(arr.shape+(3,),np.uint8); o[:]=BG; m=arr!=255; o[m]=pal[arr[m]]; return o
def g_rgb(pal,arr): o=np.zeros(arr.shape+(3,),np.uint8); o[:]=BG; m=arr>0; o[m]=pal[arr[m]]; return o
def big(o,z=Z): im=Image.fromarray(o.astype(np.uint8)); return im.resize((im.width*z,im.height*z),Image.NEAREST)
def rings(im,pts,z=Z):
  d=ImageDraw.Draw(im)
  for y,x in pts:
    cx,cy=x*z+z//2,y*z+z//2; r=z*1.6
    d.ellipse([cx-r-2,cy-r-2,cx+r+2,cy+r+2],outline=(0,0,0),width=2); d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=YEL,width=4)
  return im
def table(d,x,y,gpal,pcpal=None,title='palette'):
  """palette beside the renders: Genesis index | Genesis colour | name | PC indices of 369 that map to it
  (as swatches in the PC palette when given, else as a count)"""
  d.text((x,y),title,font=FB(17),fill=(0,0,0)); y+=26
  for k in GIDX:
    pcs=[i for i in sorted(set(a[a!=255].tolist())) if G[i]==k]
    d.text((x,y+1),str(k),font=FB(17),fill=(0,0,0))
    d.rectangle([x+32,y,x+62,y+20],fill=tuple(int(v) for v in gpal[k]),outline=(0,0,0))
    d.text((x+68,y+2),GNAME[k],font=FB(14),fill=(0,0,0))
    xx=x+178
    if pcpal is None: d.text((xx,y+2),f'{len(pcs)} PC idx',font=FB(14),fill=(0,0,0))
    else:
      for i in pcs[:10]: d.rectangle([xx,y+3,xx+11,y+17],fill=tuple(int(v) for v in pcpal[i]),outline=(0,0,0)); xx+=13
      if len(pcs)>10: d.text((xx+2,y+2),'+%d'%(len(pcs)-10),font=FB(13),fill=(0,0,0))
    y+=25
  return y
def page(fn,title,lines,panels,tab):
  W=1000; y0=52+24*len(lines); H=y0+60+max(p[1].height for p in panels)+20
  H=max(H,y0+60+26+25*15+10)
  im=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(im)
  d.text((12,8),title,font=FB(26),fill=(0,0,0))
  for k,t in enumerate(lines): d.text((12,46+24*k),t,font=FB(17),fill=(0,0,0))
  x=12
  for lab,sp in panels:
    d.text((x,y0),lab,font=FB(44),fill=(0,0,0)); im.paste(sp,(x,y0+60)); x+=sp.width+24
  tab(d,x,y0+60)
  assert x+330<=W, x
  im.save(OUT+fn); return OUT+fn

dm=dots(a)
A=pc_rgb(PA,a); B=g_rgb(GP,g)
diff=np.any(A!=B,axis=2); dpts=list(zip(*np.nonzero(diff)))
A2=pc_rgb(PA,np.where(dm,255,a)); n2=int(np.any(A2!=B,axis=2).sum())
C=pc_rgb(BOS,a); D=g_rgb(GD,g); cd=np.any(np.abs(C.astype(int)-D.astype(int))>18,axis=2)  # beyond Genesis rounding
res=dict(A_vs_B_mismatch_px=len(dpts),A_vs_B_mismatch_where=' '.join(f'({x},{y})' for y,x in dpts),
  A_vs_B_mismatch_pc_indices=' '.join(str(int(a[y,x])) for y,x in dpts),A_without_dots_vs_B=n2,
  C_vs_D_differ_px=int(cd.sum()),opaque_px=int((a!=255).sum()))
pd.Series(res).to_csv(OUT+'diff_369.csv',header=False); print(res)
# A-diff panel: mismatches in yellow on grey silhouette
DF=np.zeros(a.shape+(3,),np.uint8); DF[:]=BG; DF[(a!=255)|(g>0)]=(110,110,110); DF[diff]=YEL
files=[]
files.append(page('anthem369_A_B.png','PC 369 anthem: A (PC) vs B (Genesis)',
 ['A = PC sprite (PC indices), Genesis unique palette ported to PC.',
  'B = Genesis backport (Genesis indices), Genesis unique palette.',
  f'A vs B: {len(dpts)} of {res["opaque_px"]} px differ (yellow, ringed): the 3 PC ice-glint',
  'dots in the skate shadow (PC colour 1, no Genesis zone), now',
  f'transparent on Genesis. Every other pixel is identical ({n2} differ without the dots).'],
 [('A',rings(big(A),dpts)),('B',rings(big(B),dpts)),('diff',rings(big(DF,6),dpts,6))],
 lambda d,x,y: table(d,x,y,GP,None,'Palette (A and B)')))
files.append(page('anthem369_C_D.png','PC 369 anthem: C (PC Bruins) vs D (Genesis Bruins)',
 ['C = PC sprite, Bruins home PC palette.',
  'D = Genesis backport, Bruins PC palette backported to Genesis: each',
  'Genesis index gets the Bruins colour of the PC index that most often maps to it.',
  f'{int(cd.sum())} of {res["opaque_px"]} px differ by more than Genesis rounding: PC zones that share',
  'one Genesis index (e.g. white yoke + gold arm stripes -> ramp B), crest, the 3 dots.'],
 [('C',big(C)),('D',big(D))],
 lambda d,x,y: table(d,x,y,GD,BOS,'Genesis idx | D colour | C colours')))
O=g_rgb(GP,g_old); dd=list(zip(*np.nonzero(dm)))
files.append(page('anthem369_before_after_dots.png','PC 369 on Genesis: before / after',
 ['YELLOW RINGS = 3 shadow dots, PC colour 1 (ice-white glint), x,y (9,31) (16,31) (11,32).',
  'Before: Genesis 38 (skin light). They have no team zone, so they went to palette line 0/1',
  'and the one-line-per-tile rule pushed them to the nearest line-2 colour.',
  'After: transparent, the shadow shows through. Genesis unique palette.'],
 [('BEFORE',rings(big(O),dd)),('AFTER',rings(big(B),dd))],
 lambda d,x,y: table(d,x,y,GP,None,'Palette')))
print('\n'.join(files))
