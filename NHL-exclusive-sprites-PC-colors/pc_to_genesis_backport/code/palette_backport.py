"""Palette renders (Abdul, 30 Nov 2026).
1. genesis_palette_roundtrip.png: the unique-colour Genesis palette (line 2, 33-47, the zone-view colours) as the 94G frames
   were ported to 95 PC zones (X94G.PPV + XGAP.PPV against the decoded 94G frames: which PC index each Genesis index became),
   then backported with the current zone map (direct_map.G); flags indices that do not come back; PC 369 drawn with it.
2. boston_pc_palette_on_genesis.png: NHL 95 PC's Boston home palette backported to a Genesis line-2 palette, on PC 369's
   backport and 94G frames 194 and 186 (Genesis frames count from 1), beside the cartridge's own Boston home palette.
   Derivation: for each Genesis index, every pixel of the current backport (idx/, 520 frames) with that index, looked up in
   its source PC frame, gives a PC index and so a Boston PC colour; the colours are grouped into families (black / white /
   grey / a hue within 28 degrees), the family with most pixels wins, its pixel-weighted mean is rounded to the Genesis's
   3 bits a channel (0, 36 ... 252). Families that lose with >= 15 % of the pixels are listed: that information is lost.
   Fixed parts (blade 33, black 34, skin 38/39, stick 46, shadow 47) are not derived from PC: they use the Genesis stock
   colours, which are the same on every 94G team line (taken from the cartridge palette already loaded as BOS / CHI).
3. unique_pc_palette_on_genesis.png: Abdul's unique 95 PC guide palette (ACT, zones 144-191 all unique) backported the
   same way as (2), on PC 369's backport and 94G 194 / 186.  B is the unique guide palette on the PC frame (PC 369).
   Fixed parts again use Genesis stock.  The swatch table lists the PC zones that fed each Genesis index and what was
   lost.  The guide has red and green: swatches are spaced so a red is not placed directly beside a green."""
import sys,os,json,pickle,colorsys,collections,csv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path[:0]=[HERE,os.path.join(BK,'..','tools')]
from direct_map import pc_pics,pcarr,G,ZONE_OF
import ppv95, zones, paths
from g94_sheets import BOS,CHI,BG
# Fixed parts share one stock colour on every 94G team line (CHI and BOS agree).
STOCK_FIXED=(33,34,38,39,46,47)
assert all(CHI[k]==BOS[k] for k in STOCK_FIXED)
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
OUT=BK+'validation/palette_backport/'; os.makedirs(OUT,exist_ok=True)
G94=pickle.load(open(os.environ.get('G94_FRAMES','/workspace/preview_v2/platform_unique/v2/all.pkl'),'rb'))[0]['G94']
PCPAL={t:{int(k):tuple(v) for k,v in d.items()} for t,d in json.load(open(HERE+'/pc_home_pal.json')).items()}
UNI={32+k:c for k,(n,c) in zones.Z.items() if k}; NAME={32+k:n for k,(n,c) in zones.Z.items() if k}
GUIDE,_=paths.guide()
RAMP={35:'A',36:'A',37:'A',40:'B',41:'B',42:'C',43:'D',44:'D',45:'D'}
SHORT={33:'skate blade',34:'black',35:'pants dark',36:'pants medium',37:'pants light',38:'skin light',39:'skin dark',40:'ramp B dark',
       41:'ramp B light',42:'colour C',43:'jersey medium',44:'jersey light',45:'jersey dark',46:'stick',47:'ice shadow'}
def pcname(p): return ZONE_OF.get(p,{0:'black',8:'blade',28:'blade',31:'blade',132:'skin',133:'skin',134:'skin',135:'skin',140:'skin',136:'stick',82:'shadow',88:'shadow',99:'shadow',100:'shadow'}.get(p,'other'))
def sw(d,x,y,c,w=26,h=20): d.rectangle([x,y,x+w,y+h],fill=tuple(int(v) for v in c),outline=(0,0,0),width=2)
def big(g,pal,z):
  c=np.zeros(g.shape+(3,),np.uint8); c[:]=BG
  for k,v in pal.items(): c[g==k]=v
  return Image.fromarray(c).resize((g.shape[1]*z,g.shape[0]*z),Image.NEAREST)
def g369(): return np.array(Image.open(BK+'idx/pc_369_g94idx.png')).astype(int)

# ---------- 1. Genesis -> PC -> Genesis ----------
pair=collections.Counter()
for bank in ('X94G.PPV','XGAP.PPV'):
  for p in ppv95.parse(open(BK+'../ppv_banks/'+bank,'rb').read())['pics']:
    f=int(p['tag']); a=np.frombuffer(p['pixels'],np.uint8).reshape(p['h'],p['w']).astype(int); g=np.array(G94[f]).astype(int)
    if a.shape!=g.shape: continue
    m=(a!=255)&(g>=33)
    for x,y in zip(g[m],a[m]): pair[(int(x),int(y))]+=1
rows=[]; back={}
for k in range(33,48):
  tot=sum(v for (g,p),v in pair.items() if g==k)
  top=sorted([(v,p) for (g,p),v in pair.items() if g==k],reverse=True)
  bk=collections.Counter()
  for v,p in top: bk[int(G[p])]+=v
  b=bk.most_common(1)[0][0]; back[k]=b
  same=bk[k]/tot; ramp=sum(v for i,v in bk.items() if RAMP.get(i,i)==RAMP.get(k,k))/tot
  rows.append(dict(genesis=k,name=SHORT[k],pixels=tot,pc_top=[(p,round(v/tot,3)) for v,p in top[:3]],back_top=[(i,round(v/tot,3)) for i,v in bk.most_common(3)],
                   same_index=round(same,3),same_ramp=round(ramp,3),back=b))
with open(OUT+'genesis_roundtrip.csv','w',newline='') as f:
  w=csv.writer(f); w.writerow(['genesis_index','name','pixels','pc_indices_top3','backported_top3','same_index_share','same_ramp_share'])
  for r in rows: w.writerow([r['genesis'],r['name'],r['pixels'],' '.join(f'{p}:{s}' for p,s in r['pc_top']),' '.join(f'{i}:{s}' for i,s in r['back_top']),r['same_index'],r['same_ramp']])
W=1000; im=Image.new('RGB',(W,2000),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Genesis palette -> 95 PC zones -> back to Genesis',font=FB(26),fill=(0,0,0))
for i,t in enumerate(['Colours = the unique zone-view colours (one per Genesis index), PC swatches = Abdul\'s guide palette.',
  'PC zones = what each Genesis index became when the 94G frames were ported to 95 PC (X94G + XGAP banks, % of pixels).',
  'Back = the current zone map applied to those PC indices.  SAME INDEX / SAME RAMP = share of pixels that come back.',
  'Rows marked  >> = do not round-trip as the same index (most pixels).  The backport\'s shading then re-picks shades in a ramp.']):
  d.text((12,44+19*i),t,font=FB(13),fill=(0,0,0))
y=128; X=[12,262,642,800]
for x,t in zip(X,['GENESIS','PC ZONES IT BECAME','BACK TO','SAME INDEX / RAMP']): d.text((x,y),t,font=FB(16),fill=(0,0,0))
y+=26
for r in rows:
  k=r['genesis']; bad=r['back']!=k
  if bad: d.rectangle([4,y-3,W-4,y+41],fill=(255,240,150))
  d.text((X[0]-2,y+6),'>>' if bad else '',font=FB(18),fill=(0,0,0))
  sw(d,X[0]+24,y+2,UNI[k],34,30); d.text((X[0]+64,y+1),str(k),font=FB(20),fill=(0,0,0)); d.text((X[0]+64,y+24),r['name'],font=FB(12),fill=(0,0,0))
  for j,(p,s) in enumerate(r['pc_top']):
    xx=X[1]+j*126; sw(d,xx,y+2,GUIDE[p],22,18); d.text((xx+26,y+1),f'{p} {int(round(s*100))}%',font=FB(13),fill=(0,0,0)); d.text((xx,y+24),pcname(p)[:15],font=FB(11),fill=(0,0,0))
  for j,(i,s) in enumerate(r['back_top'][:2]):
    xx=X[2]+j*78; sw(d,xx,y+2,UNI[i],22,18); d.text((xx+26,y+1),str(i),font=FB(14),fill=(0,0,0)); d.text((xx,y+24),f'{int(round(s*100))}%',font=FB(12),fill=(0,0,0))
  d.text((X[3],y+2),f"{int(round(r['same_index']*100))}%  /  {int(round(r['same_ramp']*100))}%",font=FB(18),fill=(0,0,0))
  y+=46
y+=10
d.text((12,y),'PC 369 backport in the unique colours: as it is, and with every index replaced by where it comes back to',font=FB(16),fill=(0,0,0)); y+=26
g=g369(); g2=g.copy()
for k,b in back.items(): g2[g==k]=b
z=6; A=big(g,UNI,z); B=big(g2,UNI,z); ch=g!=g2
C=np.zeros(g.shape+(3,),np.uint8); C[:]=(236,236,228); C[g>0]=(110,110,110); C[ch]=(255,230,0); C=Image.fromarray(C).resize(A.size,Image.NEAREST)
for j,(lab,t) in enumerate((('AS IS',A),('ROUND TRIP',B),(f'CHANGED (yellow): {int(ch.sum())} px',C))):
  x=12+j*250; d.text((x,y),lab,font=FB(18),fill=(0,0,0)); im.paste(t,(x,y+26))
yy=y+26
for j,k in enumerate(range(33,48)):
  xx=760+(j//8)*120; y2=yy+(j%8)*26; sw(d,xx,y2,UNI[k],22,18); d.text((xx+28,y2),str(k),font=FB(14),fill=(0,0,0))
y+=26+A.height+16
d.text((12,y),'Blue-grey = transparent.  Genesis frames count from 1, PC frames from 0.',font=FB(13),fill=(0,0,0)); y+=24
im.crop((0,0,W,y)).save(OUT+'genesis_palette_roundtrip.png'); print(OUT+'genesis_palette_roundtrip.png')

# ---------- 2. Boston home PC palette -> Genesis ----------
def kind(c):
  mx,mn=max(c),min(c)
  if mx<70: return 'black'
  if (mx-mn)/mx<0.22: return 'white' if mx>165 else 'grey'
  return colorsys.rgb_to_hsv(*(v/255 for v in c))[0]*360
def same(a,b): return a==b if isinstance(a,str) or isinstance(b,str) else min(abs(a-b),360-abs(a-b))<28
def fname(k): return k if isinstance(k,str) else ('gold' if 30<=k<70 else 'red' if k<15 or k>=340 else 'orange' if k<30 else 'blue' if 180<=k<260 else f'hue {int(k)}')
q=lambda v: min(252,int(round(v/36))*36)
P=pc_pics(); src=collections.defaultdict(collections.Counter)
for f in os.listdir(BK+'idx'):
  n=int(f.split('_')[1]); a=pcarr(P[n]); g=np.array(Image.open(BK+'idx/'+f)).astype(int); m=(g>=33)&(a!=255)
  for k,p in zip(g[m],a[m]): src[int(k)][int(p)]+=1
BPC={}; LOSS={}
for k in range(33,48):
  fams=[]
  for p,v in src[k].most_common():
    c=PCPAL['bos'][p]; kd=kind(c)
    for F in fams:
      if same(F['k'],kd): F['px']+=v; F['c'].append((c,v)); break
    else: fams.append(dict(k=kd,px=v,c=[(c,v)]))
  fams.sort(key=lambda F:-F['px']); tot=sum(F['px'] for F in fams); F=fams[0]
  mean=np.average(np.array([c for c,_ in F['c']],float),axis=0,weights=[v for _,v in F['c']])
  BPC[k]=tuple(q(v) for v in mean); LOSS[k]=[(fname(L['k']),round(L['px']/tot,2)) for L in fams[1:] if L['px']/tot>=0.15]
  LOSS[k]=(fname(F['k']),round(F['px']/tot,2),LOSS[k])
# Fixed parts must be Genesis stock, not a PC-derived colour (stick otherwise comes out pinkish).
DERIVED=dict(BPC)
for k in STOCK_FIXED:
  BPC[k]=BOS[k]
  print('STOCK',k,SHORT[k],'derived',DERIVED[k],'stock',BPC[k],'CHANGED' if DERIVED[k]!=BPC[k] else 'same')
with open(OUT+'boston_pc_to_genesis_palette.csv','w',newline='') as f:
  w=csv.writer(f); w.writerow(['genesis_index','name','boston_pc_backported_rgb','winning_family','share','lost_families','cartridge_boston_home_rgb','source'])
  for k in range(33,48):
    how='genesis_stock' if k in STOCK_FIXED else 'derived'
    fam,share,lost=('genesis_stock',1.0,[]) if k in STOCK_FIXED else (LOSS[k][0],LOSS[k][1],LOSS[k][2])
    w.writerow([k,SHORT[k],'%d,%d,%d'%BPC[k],fam,share,' '.join(f'{a}:{b}' for a,b in lost),'%d,%d,%d'%BOS[k],how])
im=Image.new('RGB',(W,1400),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Boston home: NHL 95 PC palette backported to Genesis',font=FB(26),fill=(0,0,0))
for i,t in enumerate(['A = Boston PC palette backported (per Genesis index: the PC colours its backport pixels came from,',
  '     the biggest colour family, averaged, rounded to Genesis 3-bit levels).  Fixed parts (blade, black, skin, stick,',
  '     shadow) use Genesis stock colours, not a PC derivation.  B = the cartridge\'s own Boston home palette.',
  'Blue-grey = transparent.  Genesis frames count from 1, PC frames from 0.  * = colours from other families are lost.']):
  d.text((12,44+19*i),t,font=FB(13),fill=(0,0,0))
spr=[('PC 369 backport',g369()),('94G 194',np.array(G94[194]).astype(int)),('94G 186',np.array(G94[186]).astype(int))]
z=4; colw=170; y=128
for lab,pal,txt in (('A',BPC,'Boston PC palette, backported'),('B',BOS,'cartridge Boston home (reference)')):
  d.text((12,y),lab,font=FB(46),fill=(0,0,0)); d.text((66,y+14),txt,font=FB(18),fill=(0,0,0)); y+=58; h=0
  for j,(n,g) in enumerate(spr):
    t=big(g,pal,z); x=12+j*colw; d.text((x+(colw-len(n)*9)//2,y),n,font=FB(15),fill=(0,0,0)); im.paste(t,(x+(colw-t.width)//2,y+22)); h=max(h,t.height)
  y+=22+h+16
# palette panel
px=530; py=128
d.text((px,py),'Genesis index     A        B',font=FB(15),fill=(0,0,0)); py+=24
for k in range(33,48):
  L=LOSS[k]; d.text((px,py+2),f'{k} {SHORT[k]}',font=FB(13),fill=(0,0,0)); sw(d,px+150,py,BPC[k],34,20); sw(d,px+200,py,BOS[k],34,20)
  if k in STOCK_FIXED: note='stock'
  else: note=('* ' if L[2] else '')+L[0]+(' (lost: '+', '.join(f'{a} {int(b*100)}%' for a,b in L[2])+')' if L[2] else '')
  d.text((px+244,py+2),note,font=FB(11),fill=(0,0,0)); py+=27
im.crop((0,0,W,max(y,py)+8)).save(OUT+'boston_pc_palette_on_genesis.png'); print(OUT+'boston_pc_palette_on_genesis.png')
for k in range(33,48): print(k,SHORT[k],BPC[k],LOSS[k],BOS[k])

# ---------- 3. Unique 95 PC guide palette -> Genesis ----------
def fname_u(k):
  if isinstance(k,str): return k
  if 30<=k<70: return 'gold'
  if k<15 or k>=340: return 'red'
  if k<30: return 'orange'
  if 70<=k<170: return 'green'
  if 180<=k<260: return 'blue'
  if 260<=k<340: return 'magenta'
  return f'hue {int(k)}'
def is_green(c):
  mx,mn=max(c),min(c)
  if mx<40 or (mx-mn)/max(mx,1)<0.22: return False
  return 70<=colorsys.rgb_to_hsv(*(v/255 for v in c))[0]*360<170
def is_red(c):
  mx,mn=max(c),min(c)
  if mx<40 or (mx-mn)/max(mx,1)<0.22: return False
  h=colorsys.rgb_to_hsv(*(v/255 for v in c))[0]*360
  return h<15 or h>=340
def arrange(items, prev=None):
  """Keep red swatches from sitting directly beside green. items = [(rgb,...)]. A (None,) is a gap."""
  left=list(items); out=[]
  while left:
    clash=lambda c: c is not None and prev is not None and ((is_red(prev) and is_green(c)) or (is_green(prev) and is_red(c)))
    pick=next((i for i,it in enumerate(left) if not clash(it[0])), None)
    if pick is None:
      out.append((None,)); out.append(left.pop(0))
    else:
      out.append(left.pop(pick))
    prev=out[-1][0]
  return out
CYAN=(0,220,220)
UPC={}; ULOSS={}; UTOP={}
for k in range(33,48):
  fams=[]
  for p,v in src[k].most_common():
    c=GUIDE[p]; kd=kind(c)
    for F in fams:
      if same(F['k'],kd): F['px']+=v; F['c'].append((c,v)); F['z'].append((p,v,c)); break
    else: fams.append(dict(k=kd,px=v,c=[(c,v)],z=[(p,v,c)]))
  fams.sort(key=lambda F:-F['px']); tot=sum(F['px'] for F in fams) or 1; F=fams[0]
  mean=np.average(np.array([c for c,_ in F['c']],float),axis=0,weights=[v for _,v in F['c']])
  UPC[k]=tuple(q(v) for v in mean)
  ULOSS[k]=(fname_u(F['k']),round(F['px']/tot,2),[(fname_u(L['k']),round(L['px']/tot,2)) for L in fams[1:] if L['px']/tot>=0.15])
  UTOP[k]=[(p,round(v/tot,3),c,pcname(p)) for p,v,c in sorted(((p,v,c) for F in fams for p,v,c in F['z']), key=lambda t:-t[1])[:6]]
DERIVED_U=dict(UPC)
for k in STOCK_FIXED:
  UPC[k]=BOS[k]
  print('UNIQUE STOCK',k,SHORT[k],'derived',DERIVED_U[k],'stock',UPC[k],'CHANGED' if DERIVED_U[k]!=UPC[k] else 'same')
with open(OUT+'unique_pc_to_genesis_palette.csv','w',newline='') as f:
  w=csv.writer(f); w.writerow(['genesis_index','name','unique_pc_backported_rgb','winning_family','share','lost_families','top_pc_zones','source'])
  for k in range(33,48):
    how='genesis_stock' if k in STOCK_FIXED else 'derived'
    fam,share,lost=('genesis_stock',1.0,[]) if k in STOCK_FIXED else (ULOSS[k][0],ULOSS[k][1],ULOSS[k][2])
    topz=' '.join(f'{p}:{name}:{s}' for p,s,_c,name in UTOP[k])
    w.writerow([k,SHORT[k],'%d,%d,%d'%UPC[k],fam,share,' '.join(f'{a}:{b}' for a,b in lost),topz,how])
def paint_pc(a,z):
  o=np.zeros(a.shape+(3,),np.uint8); o[:]=BG
  for p in map(int,np.unique(a)):
    if p==255: continue
    c=GUIDE[p]
    if p!=0 and c==(p,p,p): c=CYAN
    o[a==p]=c
  pic=Image.fromarray(o); return pic.resize((pic.width*z,pic.height*z),Image.NEAREST)
im=Image.new('RGB',(W,1600),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Unique 95 PC guide palette backported to Genesis',font=FB(24),fill=(0,0,0))
for i,t in enumerate(["A = Abdul's unique 95 PC guide palette (ACT, zones 144-191 all unique) backported: per Genesis index,",
  '     the guide colours its backport pixels came from, the biggest colour family, averaged, rounded to 3-bit levels.',
  '     Fixed parts (blade, black, skin, stick, shadow) use Genesis stock colours, not a PC derivation.',
  'B = the unique guide palette on PC 369 (the PC frame, for reference).  Grey placeholders (crest and any uncoloured',
  '     ACT entries) in cyan, as on the other guide sheets.  Blue-grey = transparent.  Genesis frames from 1, PC from 0.',
  '* = colours from other families are lost.  Swatches are spaced so a red is not placed directly beside a green.']):
  d.text((12,40+16*i),t,font=FB(13),fill=(0,0,0))
spr=[('PC 369 backport',g369()),('94G 194',np.array(G94[194]).astype(int)),('94G 186',np.array(G94[186]).astype(int))]
z=4; colw=170; y=148
d.text((12,y),'A',font=FB(46),fill=(0,0,0)); d.text((66,y+14),'unique PC palette, backported',font=FB(18),fill=(0,0,0)); y+=58; h=0
for j,(n,g) in enumerate(spr):
  t=big(g,UPC,z); x=12+j*colw; d.text((x+(colw-len(n)*9)//2,y),n,font=FB(15),fill=(0,0,0)); im.paste(t,(x+(colw-t.width)//2,y+22)); h=max(h,t.height)
y+=22+h+16
d.text((12,y),'B',font=FB(46),fill=(0,0,0)); d.text((66,y+14),'unique PC palette on the PC frame (reference)',font=FB(18),fill=(0,0,0)); y+=58
t=paint_pc(pcarr(P[369]),z); n='PC 369'; x=12; d.text((x+(colw-len(n)*9)//2,y),n,font=FB(15),fill=(0,0,0)); im.paste(t,(x+(colw-t.width)//2,y+22))
y_b=y+22+t.height+12
# swatch table (right of the sprites)
px=520; py=148
d.text((px,py),'Genesis index    A     PC zones that fed it (and what was lost)',font=FB(14),fill=(0,0,0)); py+=24
for k in range(33,48):
  L=ULOSS[k]; d.text((px,py),f'{k} {SHORT[k]}',font=FB(13),fill=(0,0,0))
  sw(d,px+148,py+1,UPC[k],28,20)
  src_note='stock' if k in STOCK_FIXED else (L[0]+f' {int(L[1]*100)}%')
  d.text((px+180,py),src_note,font=FB(11),fill=(0,0,0))
  items=[(c,p,s,name) for p,s,c,name in UTOP[k] if s>=0.02][:4]
  laid=arrange(items, prev=UPC[k])
  xx=px+148; yy=py+22
  for it in laid:
    if it[0] is None:
      xx+=12; continue
    c,p,s,name=it
    sw(d,xx,yy,c,16,14)
    lab=f'{p} {int(round(s*100))}%'
    d.text((xx+18,yy),lab,font=FB(10),fill=(0,0,0))
    xx+=18+int(d.textlength(lab,font=FB(10)))+8
  if k not in STOCK_FIXED and L[2]:
    lost='* lost: '+', '.join(f'{a} {int(b*100)}%' for a,b in L[2])
    d.text((px+180,py+38),lost,font=FB(11),fill=(0,0,0))
    py+=54
  else:
    py+=40
im.crop((0,0,W,max(y_b,py)+8)).save(OUT+'unique_pc_palette_on_genesis.png'); print(OUT+'unique_pc_palette_on_genesis.png')
for k in range(33,48): print(k,SHORT[k],UPC[k],ULOSS[k],'zones',UTOP[k][:4])
