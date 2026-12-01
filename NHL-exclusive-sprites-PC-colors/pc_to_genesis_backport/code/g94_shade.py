"""Re-shade backported team frames in the NHL 94 Genesis style (Abdul, 30 Nov 2026: the direct zone map looked flat/dark).

Reference: 94G frames 193, 194 (front) and 185, 186 (back), Chicago home (white jersey); Genesis frames count from 1.
What those frames do (Genesis line-2 indices):
  helmet   ramp D: 44 highlight on top, 43 middle, 45 rim at the bottom / one side  (about 35 / 30 / 34 %)
  face     38 light, 39 dark skin; EYES = 45, two pixels either side of a 38 nose pixel ("39 45 38 45 39")
  neck     38/39 skin between the collar (never stick colour)
  jersey   ramp D: mostly 44 (white), 43 on edges and lower body, 45 only in deep shadow (about 54 / 43 / 4 %)
  yoke     42 band across the shoulders, 41 row under it, 40 at the shoulder ends; arm stripes 42 edged by 41/40
  belt     41/40 row (waist stripe), 36 at its ends; jersey hem 43 with 40 corners
  pants    ramp A: 36 base, 37 highlight strips, 35 only in the crotch fold (about 70 / 24 / 6 %)
  socks    44 white, stripes 42 with 41/40; skates 34, skate blade 33, shadow 47
  gloves   34; stick 46 everywhere, no tape colour
Elsewhere (all 94G frames): ramp D 44/43/45 = 37/44/18 %, ramp A 37/36/35 = 28/44/28 %, ramp B 41/40 = 51/49 %.

Rules applied on top of direct_map.py (which picks the ramp from the PC zone):
  shading  in each ramp group (helmet, rest of ramp D incl. crest, ramp A, ramp B) the pixels are ranked by the PC shade
           (light > medium > dark), then by depth inside the sprite (interior lighter than the outline), then top first,
           and the ranks are cut at the 94G proportions above (front-view reference numbers for the standing anthem
           frames in ANTHEM, all-frame numbers elsewhere). Option A in the renders.
           Option B (renders only): fixed rules instead of proportions (PC light/medium -> 44, dark -> 43, dark on the
           outline -> 45; helmet 190 -> 44, 191 -> 43, bottom rim -> 45; pants 36 with 37 on the 2nd/3rd pixel of each leg
           run and 35 on dark pixels at the leg gap).
  eyes     PC 140 within 3 px of the helmet -> 45
  neck     PC 136 (stick colour) blobs touching skin -> 39 skin dark
  waist    the TOP waist stripe (PC waist 1, 168-170: red on Chicago home, gold on Boston home in NHL 95 PC, the stripe
           colour, which the arm stripes carry as ramp B here) is solid 40, ramp B's dark shade, across the whole stripe,
           no alternating dots (Abdul, 30 Nov 2026, with option A). Where the hanging sleeves' stripe pixels (arm stripe 1 / 3,
           147-149, 153-155) continue that row (same row, an unbroken run through waist / arm-stripe pixels) they are 40 too,
           so the line is solid from end to end. An earlier pass made PC waist 2 (171-173, the middle row) solid 40 by mistake; waist 2 keeps option A.
  tape     black (PC 0) blobs of <= 12 px touching the stick, touching no team / skin / skate pixel and at least
           3 px from the arms and skin (nearer = a glove) -> 46 stick
Crest pixels join the jersey (94G has no crest).
"""
import numpy as np
from scipy import ndimage
from direct_map import G, PCGROUPS, ZONE_RAMP
ANTHEM={369,370,371,380,381,1104,1105}
REF={'helmet':{44:.35,43:.31,45:.34},'D':{44:.54,43:.42,45:.04},'A':{37:.24,36:.70,35:.06},'B':{41:.5,40:.5}}
ALL={'helmet':{44:.37,43:.45,45:.18},'D':{44:.37,43:.45,45:.18},'A':{37:.28,36:.44,35:.28},'B':{41:.51,40:.49}}
LVL={};GRP={}
for name,ix,sh in PCGROUPS:
  for i,s in zip(ix,sh):
    LVL[i]={'light':2,'medium':1,'dark':0}[s]; GRP[i]=ZONE_RAMP[name]
for i in (190,191): GRP[i]='helmet'
for i in range(192,255):
  if G[i]==43: LVL[i]=1; GRP[i]='D'
SKIN=[132,133,134,135,140]; WAIST1=[168,169,170]; WAIST2=[171,172,173]; ARMB=[147,148,149,153,154,155]; TOPDARK=40; K8=np.ones((3,3),bool)

def fixes(a,new):
  """eyes, neck, stick tape; returns masks"""
  helm=np.isin(a,[190,191])
  near=ndimage.binary_dilation(helm,K8,iterations=3)
  eyes=(a==140)&near
  lab,k=ndimage.label(a==136,K8); skin=ndimage.binary_dilation(np.isin(a,SKIN),K8)
  neck=np.zeros(a.shape,bool); stick=np.zeros(a.shape,bool)
  for i in range(1,k+1):
    c=lab==i
    if (c&skin).any() and c.sum()<=10: neck|=c
    else: stick|=c
  tape=np.zeros(a.shape,bool); lab,k=ndimage.label(a==0,K8); st=ndimage.binary_dilation(stick,K8)
  body=ndimage.binary_dilation(((a>=144)&(a<=254))|np.isin(a,SKIN+[8,28,31]),K8)   # gloves touch the arm, skates the socks
  arm=((a>=144)&(a<=158))|np.isin(a,SKIN); armdist=ndimage.distance_transform_cdt(~arm,metric='chessboard')
  for i in range(1,k+1):
    c=lab==i
    # tape sits at the stick ends, away from the hands: a black blob 3+ px from any arm / skin pixel is tape, nearer it is a glove
    if c.sum()<=12 and (c&st).any() and not (c&body).any() and armdist[c].min()>=3: tape|=c
  return eyes,neck,tape

def shade_A(a,new,props):
  op=a!=255; depth=ndimage.distance_transform_cdt(op,metric='taxicab')
  H,W=a.shape; yy,xx=np.mgrid[0:H,0:W]
  for grp,pr in props.items():
    m=np.isin(a,[i for i,g in GRP.items() if g==grp])&(new>=33)&(new<=47)
    ys,xs=np.nonzero(m); n=len(ys)
    if not n: continue
    lv=np.array([LVL[int(a[y,x])] for y,x in zip(ys,xs)])
    sc=lv*10+np.minimum(depth[ys,xs],3)*1.0-ys*0.01-xs*0.0001
    order=np.argsort(-sc,kind='stable')
    idx=sorted(pr,key=lambda k:-(k in (44,37,41)) )   # light first
    light={'helmet':44,'D':44,'A':37,'B':41}[grp]; dark={'helmet':45,'D':45,'A':35,'B':40}[grp]; med={'helmet':43,'D':43,'A':36,'B':None}[grp]
    nl=int(round(pr[light]*n)); nd=int(round(pr[dark]*n))
    if med is None: nl=n-nd
    vals=np.full(n,med if med else light); vals[order[:nl]]=light; vals[order[n-nd:]]=dark
    new[ys,xs]=vals
  return new

def shade_B(a,new):
  op=a!=255; tr=ndimage.binary_dilation(~op,np.array([[0,1,0],[1,1,1],[0,1,0]],bool))
  m=np.isin(a,[i for i,g in GRP.items() if g=='D'])&(new>=33)
  for y,x in zip(*np.nonzero(m)):
    l=LVL[int(a[y,x])]; new[y,x]=44 if l>=1 else (45 if tr[y,x] else 43)
  helm=np.isin(a,[190,191])&(new>=33)
  if helm.any():
    low=np.nonzero(helm.any(1))[0].max()
    for y,x in zip(*np.nonzero(helm)):
      below=a[y+1,x] if y+1<a.shape[0] else 255
      new[y,x]=45 if (y==low or (below!=255 and below not in (190,191))) else (44 if a[y,x]==190 else 43)
  pa=np.isin(a,[i for i,g in GRP.items() if g=='A'])&(new>=33)
  for y in range(a.shape[0]):
    x=0
    while x<a.shape[1]:
      if pa[y,x]:
        x0=x
        while x<a.shape[1] and pa[y,x]: x+=1
        for xx in range(x0,x):
          v=36
          if x-x0>=4 and xx-x0 in (1,2): v=37
          if a[y,xx] in (177,) and ((xx==x-1 and x<a.shape[1] and a[y,x]==255) or (xx==x0 and x0>0 and a[y,x0-1]==255)) and 0.3<xx/a.shape[1]<0.7: v=35
          new[y,xx]=v
      else: x+=1
  return new

def top_stripe(a):
  """PC waist 1 pixels, plus arm-stripe pixels continuing the same row in an unbroken run of waist / arm-stripe pixels"""
  w1=np.isin(a,WAIST1); ch=np.isin(a,WAIST1+WAIST2+ARMB); arm=np.isin(a,ARMB); m=w1.copy()
  for y in np.nonzero(w1.any(1))[0]:
    x=0; W=a.shape[1]
    while x<W:
      if not ch[y,x]: x+=1; continue
      x0=x
      while x<W and ch[y,x]: x+=1
      if w1[y,x0:x].any(): m[y,x0:x]|=arm[y,x0:x]
  return m

def reshade(a,base,n,option='A'):
  new=base.copy()
  new=shade_A(a,new,REF if n in ANTHEM else ALL) if option=='A' else shade_B(a,new)
  eyes,neck,tape=fixes(a,new)
  ok=new>=33   # only pixels already on palette line 2
  new[top_stripe(a)&ok]=TOPDARK
  new[eyes&ok]=45; new[neck&ok]=39; new[tape&ok]=46
  return new

def main(apply=True,tag='g94_shade'):
  import sys,os,struct
  import pandas as pd
  from PIL import Image
  import conv, pack as PK
  from sheet import paint
  from direct_map import pc_pics,pcarr,zone_rgb,BK
  ZRGB=zone_rgb(conv)
  P=pc_pics(); man=pd.read_csv(BK+'manifest.csv'); ft=pd.read_csv(BK+'frame_table.csv').set_index('pc_frame')
  log=[]; BEFORE=BK+f'validation/{tag}/before_idx/'; os.makedirs(BEFORE,exist_ok=True)
  for r in man[man.kind!='fixed'].itertuples():
    n=r.pc_frame; a=pcarr(P[n]); oldim=Image.open(BK+f'idx/pc_{n}_g94idx.png'); old=np.array(oldim).astype(int)
    new=reshade(a,old,n,'A'); ch=new!=old
    if not ch.any(): continue
    eyes,neck,tape=fixes(a,new); ok_,pk=PK.roundtrip(new)
    assert pk['sprites'] and ok_, n
    log.append(dict(pc_frame=n,kind=r.kind,anthem_props=n in ANTHEM,changed_px=int(ch.sum()),waist_px=int((ch&np.isin(a,WAIST1)).sum()),sleeve_px=int((ch&top_stripe(a)&~np.isin(a,WAIST1)).sum()),eye_px=int((ch&eyes).sum()),
      neck_skin_px=int((ch&neck).sum()),stick_tape_px=int((ch&tape).sum()),shading_px=int((ch&~eyes&~neck&~tape).sum()),roundtrip_ok=ok_))
    if not apply: continue
    if not os.path.exists(BEFORE+f'pc_{n}_g94idx.png'): oldim.save(BEFORE+f'pc_{n}_g94idx.png')
    im=Image.fromarray(new.astype(np.uint8),'P'); im.putpalette(oldim.getpalette()); im.save(BK+f'idx/pc_{n}_g94idx.png',transparency=0)
    Image.fromarray(paint(new,conv.GRGB,transp=(0,))).save(BK+f'preview_bos_h/pc_{n}_g94_bos_h.png')
    Image.fromarray(paint(new,ZRGB,transp=(0,))).save(BK+f'preview_zones/pc_{n}_g94_zones.png')
    open(BK+f'pack/pc_{n}_tiles.bin','wb').write(pk['tiles']); open(BK+f'pack/pc_{n}_sprites.bin','wb').write(PK.sprite_bytes(pk))
    xo,yo=int(ft.loc[n,'pc_xoff']),int(ft.loc[n,'pc_yoff'])
    open(BK+f'frames/pc_{n}_sprites_org.bin','wb').write(b''.join(struct.pack('>hhHBB',x-xo,y-yo,t,p_,s) for x,y,t,p_,s in pk['sprites']))
    ft.loc[n,'pieces']=len(pk['sprites']); ft.loc[n,'tiles']=pk['ntiles']; ft.loc[n,'palette_line']=pk['line']
    i=man.index[man.pc_frame==n][0]
    man.loc[i,'g94_indices']=' '.join(str(int(v)) for v in np.unique(new) if v); man.loc[i,'opaque_px']=int((new>0).sum())
    man.loc[i,'tiles']=pk['ntiles']; man.loc[i,'hw_sprites']=len(pk['sprites']); man.loc[i,'roundtrip_ok']=ok_; man.loc[i,'palette_line']=pk['line']
    man.loc[i,'method']=f'{r.kind}: direct zone map + 94G shading'
  L=pd.DataFrame(log)
  if apply:
    L.to_csv(BK+f'validation/{tag}/changes.csv',index=False)
    man.to_csv(BK+'manifest.csv',index=False); ft.reset_index().to_csv(BK+'frame_table.csv',index=False)
  print(L.groupby('kind')[['changed_px','waist_px']].agg(['count','sum']))
  return L
if __name__=='__main__':
  import sys; main(apply='--dry' not in sys.argv,tag=next((v[6:] for v in sys.argv if v.startswith('--tag=')),'g94_shade'))
