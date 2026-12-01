"""Direct PC zone -> Genesis zone backport (Abdul, 30 Nov 2026: "it should be a really simple mapping of PC color zones to
genesis color zones"), plus removal of the ice-glint dots in the shadows.

Before: team pixels came from a gradient-boosted model with 5x5 context (conv.py), so one PC zone could land on several
Genesis indices and the result did not follow the zone design. Now every pixel whose PC index is a team zone, crest or a
stock fixed part maps straight to one Genesis index:
  zone -> ramp: the approved uniform table (g94-to-pc-zones v4 zone_to_ramp.json + fix1 overrides, uniform.py OVERRIDE):
     forearm D, upper arm D, jersey D, waist 1 D, socks D, helmet D, goalie mask D,
     arm stripe 1 B, arm stripe 2 C, arm stripe 3 B, yoke 1 C, yoke 2 C, yoke 3 / corner / shoulder patch B,
     waist 2 B, waist 3 A (PC's extra bottom row = pants), pants A, pants stripe 1 B, pants stripe 2 C,
     socks stripe 1 B, socks stripe 2 C
  shade (the PC zone's light / medium / dark, generateJerseyPalette.js groups) -> Genesis index:
     A 37 / 36 / 35, B 41 / 41 / 40, C 42, D 44 / 43 / 45   (A and D are exact +-36 ramps on both machines)
  crest 192-254 -> 43 (jersey medium; Genesis has no crest colours)
  fixed parts -> Genesis stock: 0 -> 34 black, 8/28/31 -> 33 blade, 133 -> 38 skin light, 132/134/135/140 -> 39 skin dark,
     136 -> 46 stick, 82/88/99/100 -> 47 shadow
Other PC indices (rink colours: goalie-pad greys, cup, puck ...) keep the earlier choice. Referee / item frames have no team
zones and are left as they were (their shadow greys already come out as the same greys on palette line 0, and several are
the snow spray of a stop, which is deliberate art).

Shadow dots (skater and goalie frames): 95 PC sprinkles ice glints (rink colour 1 = (232,232,232), white) and a few grey rink colours into the skate
shadows. The old converter treated colour 1 as a non-team object colour (palette line 0/1) and the tile rule then forced it
onto line 2's nearest stock colour, 38 skin light, so they showed as pink dots. Now a small component (<= 3 px) of a
non-stock rink colour that touches the shadow (88/82/99/100) becomes transparent if it is ice white (1, 89) or if at least
half of its non-clear neighbours are shadow.
"""
import sys,os,glob,re,struct,json
import numpy as np,pandas as pd
from scipy import ndimage
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path[:0]=[HERE,os.path.join(BK,'..','tools')]
import ppv95
from PIL import Image
PCISO=os.environ.get('NHL95_DIR','/workspace/nhl95iso/iso/')

ZONE_RAMP={'forearm':'D','arm stripe 3':'B','arm stripe 2':'C','arm stripe 1':'B','upper arm':'D','yoke corner':'B',
 'shoulder patch':'B','yoke 3':'B','yoke 1':'C','yoke 2':'C','goalie mask':'D','jersey':'D','waist 1':'D','waist 2':'B',
 'waist 3':'A','pants':'A','pants stripe 2':'C','pants stripe 1':'B','socks':'D','socks stripe 1':'B','socks stripe 2':'C','helmet':'D'}
PCGROUPS=[('forearm',[144,145,146],['dark','medium','light']),('arm stripe 3',[147,148,149],['light','medium','dark']),
 ('arm stripe 2',[150,151,152],['dark','medium','light']),('arm stripe 1',[153,154,155],['light','medium','dark']),
 ('upper arm',[156,157,158],['light','medium','dark']),('yoke corner',[159],['medium']),('shoulder patch',[160],['medium']),
 ('yoke 3',[161],['medium']),('yoke 1',[162],['medium']),('yoke 2',[163],['medium']),('goalie mask',[164],['medium']),
 ('jersey',[165,166,167],['light','medium','dark']),('waist 1',[168,169,170],['light','medium','dark']),
 ('waist 2',[171,172,173],['light','medium','dark']),('waist 3',[174,175,176],['light','medium','dark']),
 ('pants',[177,180],['dark','medium']),('pants stripe 2',[178],['medium']),('pants stripe 1',[179],['medium']),
 ('socks',[181,182,183],['light','medium','dark']),('socks stripe 1',[184,185,186],['light','medium','dark']),
 ('socks stripe 2',[187,188,189],['light','medium','dark']),('helmet',[190,191],['medium','dark'])]
RAMP_IDX={'A':{'light':37,'medium':36,'dark':35},'B':{'light':41,'medium':41,'dark':40},'C':{'light':42,'medium':42,'dark':42},
          'D':{'light':44,'medium':43,'dark':45}}
G=np.full(256,-1,int)
for name,ix,sh in PCGROUPS:
  for i,s in zip(ix,sh): G[i]=RAMP_IDX[ZONE_RAMP[name]][s]
G[192:255]=43
for i,v in {0:34,8:33,28:33,31:33,133:38,132:39,134:39,135:39,140:39,136:46,82:47,88:47,99:47,100:47}.items(): G[i]=v
ZONE_OF={i:name for name,ix,_ in PCGROUPS for i in ix}

SH=[82,88,99,100]; STOCKPC=set([0,8,28,31,82,88,99,100,132,133,134,135,136,140,255]); ICEWHITE={1,89}
def dots(a):
  out=np.zeros(a.shape,bool)
  cand=(a<128)&~np.isin(a,list(STOCKPC))
  shn=ndimage.binary_dilation(np.isin(a,SH),np.ones((3,3)))
  lab,k=ndimage.label(cand,np.ones((3,3)))
  for i in range(1,k+1):
    c=lab==i
    if c.sum()>3 or not (c&shn).any(): continue
    if int(a[c][0]) in ICEWHITE: out|=c; continue
    ring=ndimage.binary_dilation(c,np.ones((3,3)))&~c; rv=a[ring]; inside=int((rv!=255).sum())
    if inside and np.isin(rv,SH).sum()/inside>=0.5: out|=c
  return out

def pc_pics():
  P={}
  for f in sorted(glob.glob(PCISO+'*.PPV')):
    if re.match(r'^(\d{3}_\d{3}|\d{8})\.PPV$',os.path.basename(f)):
      for p in ppv95.parse(open(f,'rb').read())['pics']: P[int(p['tag'])]=p
  return P
def pcarr(p): return np.frombuffer(p['pixels'],np.uint8).reshape(p['h'],p['w']).astype(int)

def convert(a,old,kind):
  """a: PC indices (255 clear); old: earlier Genesis idx (0 clear). Returns new idx, mapped mask, dot mask."""
  new=old.copy(); mapped=np.zeros(a.shape,bool)
  if kind!='fixed':
    m=(a!=255)&(G[a]>=0); new[m]=G[a[m]]; mapped=m
  # a hardware-sprite tile has one palette line: where the earlier tile was on line 0/1 (cup, puck ...), its pixels stay
  H,W=a.shape
  for ty in range(0,H,8):
    for tx in range(0,W,8):
      o=old[ty:ty+8,tx:tx+8]; lines=set((o[o>0]>>4).tolist())
      if lines and 2 not in lines:
        blk=new[ty:ty+8,tx:tx+8]; mb=mapped[ty:ty+8,tx:tx+8]; blk[mb]=o[mb]; mb[:]=False
      elif len(lines)>1: raise ValueError('mixed tile before')
  d=dots(a) if kind!='fixed' else np.zeros(a.shape,bool); new[d]=0
  return new,mapped,d

def zone_rgb(conv):
  """zone-view colours, as run_backport.py"""
  import zones as ZN
  GRGB=conv.GRGB
  ZRGB=np.zeros((64,3),np.uint8)
  for k,(n,c) in ZN.Z.items():
      if k:ZRGB[32+k]=c
  ZRGB[1:32]=GRGB[1:32]
  return ZRGB

def main(apply=True):
  import conv, pack as PK
  from sheet import paint
  ZRGB=zone_rgb(conv)
  P=pc_pics(); man=pd.read_csv(BK+'manifest.csv'); ft=pd.read_csv(BK+'frame_table.csv').set_index('pc_frame')
  log=[]; BEFORE=BK+'validation/direct_map/before_idx/'; os.makedirs(BEFORE,exist_ok=True)
  for r in man.itertuples():
    n=r.pc_frame; a=pcarr(P[n]); oldim=Image.open(BK+f'idx/pc_{n}_g94idx.png'); old=np.array(oldim).astype(int)
    new,mapped,d=convert(a,old,r.kind)
    ch=new!=old
    if not ch.any(): continue
    ok,pk=PK.roundtrip(new)
    log.append(dict(pc_frame=n,kind=r.kind,changed_px=int(ch.sum()),mapping_px=int((ch&~d).sum()),shadow_dot_px=int((ch&d).sum()),
                    dot_pc_indices=' '.join(str(int(v)) for v in sorted(set(a[d].tolist()))),roundtrip_ok=ok))
    if not apply: continue
    if not os.path.exists(BEFORE+f'pc_{n}_g94idx.png'): oldim.save(BEFORE+f'pc_{n}_g94idx.png')
    im=Image.fromarray(new.astype(np.uint8),'P'); im.putpalette(oldim.getpalette()); im.save(BK+f'idx/pc_{n}_g94idx.png',transparency=0)
    Image.fromarray(paint(new,conv.GRGB,transp=(0,))).save(BK+f'preview_bos_h/pc_{n}_g94_bos_h.png')
    Image.fromarray(paint(new,ZRGB,transp=(0,))).save(BK+f'preview_zones/pc_{n}_g94_zones.png')
    open(BK+f'pack/pc_{n}_tiles.bin','wb').write(pk['tiles']); open(BK+f'pack/pc_{n}_sprites.bin','wb').write(PK.sprite_bytes(pk))
    xo,yo=int(ft.loc[n,'pc_xoff']),int(ft.loc[n,'pc_yoff'])
    org=b''.join(struct.pack('>hhHBB',x-xo,y-yo,t,p_,s) for x,y,t,p_,s in pk['sprites'])
    open(BK+f'frames/pc_{n}_sprites_org.bin','wb').write(org)
    sp=[(x-xo,y-yo) for x,y,*_ in pk['sprites']]
    ft.loc[n,'pieces']=len(pk['sprites']); ft.loc[n,'tiles']=pk['ntiles']; ft.loc[n,'palette_line']=pk['line']
    used=sorted(int(v) for v in np.unique(new) if v)
    i=man.index[man.pc_frame==n][0]
    man.loc[i,'g94_indices']=' '.join(map(str,used)); man.loc[i,'opaque_px']=int((new>0).sum()); man.loc[i,'tiles']=pk['ntiles']
    man.loc[i,'hw_sprites']=len(pk['sprites']); man.loc[i,'roundtrip_ok']=ok; man.loc[i,'palette_line']=pk['line']
    if r.kind!='fixed': man.loc[i,'method']=f'{r.kind}: direct zone map'
  L=pd.DataFrame(log)
  if apply:
    L.to_csv(BK+'validation/direct_map/changes.csv',index=False)
    man.to_csv(BK+'manifest.csv',index=False); ft.reset_index().to_csv(BK+'frame_table.csv',index=False)
  print(L.groupby('kind')[['changed_px','mapping_px','shadow_dot_px']].agg(['count','sum']) if len(L) else 'nothing')
  print('roundtrip fails',L[~L.roundtrip_ok].pc_frame.tolist() if len(L) else [])
  return L
if __name__=='__main__': main(apply='--dry' not in sys.argv)
