#!/usr/bin/env python3
"""PC sprite gaps: the 94G frames and box men the C port's PC sprite mode still lacked, in 95 PC zone indices.

Inputs (no game data is stored in the repo):
  - 53 sprite frames: the final3l all-94G render (PC arm/sock locations; skaters = final3l hybrid,
    goalies = final3j goalie conversion), the same code path that made rendered_final3l_pc_locs/ and X94G.PPV
    (training_final3l/build_sister_sets.py, g94-to-pc-zones/v5/final3l/work/build_all94.py).
  - 2 box-man drawings from Crowd.anim (crowd frames 1Ah-1Fh: side view, 39h-3Eh: front view), converted by boxmen.py.
Outputs: idx/ (paletted index PNGs), preview_bos_h/, sheets/, frames.csv, banks_index.csv, and the banks
../ppv_banks/XGAP.PPV and ../ppv_banks/XBOX.PPV.
"""
import os,sys,csv,struct,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[HERE, os.path.join(HERE,'..','tools')]
import ppv95
from anim import decode
from pal import teamact, GP

ROM_PATH=os.environ.get('NHL94_ROM','/workspace/NHL94Genesis/nhl94retail.bin')
CROWD=os.environ.get('NHL94_CROWD','/workspace/NHL94Genesis/Extracted/NHL94/Graphics/Crowd.anim')
ALL94=os.environ.get('ALL94_PC_ZONES','/workspace/g94-to-pc-zones/v5/final3l/all94_pc_zones/')
PCISO=os.environ.get('NHL95_DIR','/workspace/nhl95iso/iso/')
CENSUS=os.environ.get('CENSUS','/workspace/preview_v2/platform_unique/v2/frames_matrix.csv')
OUT=os.environ.get('OUT',HERE+'/')
BANKS=os.environ.get('BANKS',os.path.join(HERE,'..','ppv_banks')+'/')

BATCH={
 2:('Batch 2  goalie ready (SPFgready 539-562)', list(range(539,563))),
 3:('Batch 3  goalie saves / moves', [658,660,661,662,668,672,709,674,675,676,679,685,699,702,703,704]),
 4:('Batch 4  box side view, board / bench falls', [381,382,383,771,772,773,777,785,746,754,755,756,802]),
}
BOX_TAGS=[0x1A,0x1B,0x1C,0x39,0x3A,0x3B]          # one drawing each group; 1Dh-1Fh and 3Ch-3Eh are the same drawing (home)
BOX_SRC={0x1A:0x1D,0x1B:0x1D,0x1C:0x1D,0x39:0x3C,0x3A:0x3C,0x3B:0x3C}   # crowd frame whose pixels (line 2) are converted
VALID=set(json.load(open(HERE+'/valid.json')))
FIXED_OK={0,8,28,31,88,133,134,135,136,140,76,78,89}

def sizes94(frames):
  rom=open(ROM_PATH,'rb').read()[0x5DE7A:]
  return decode(rom,frames)

def pc_headers():
  out={}
  for f in sorted(os.listdir(PCISO)):
    import re
    if not re.match(r'^(\d{3}_\d{3}|\d{8})\.PPV$',f): continue
    for p in ppv95.parse(open(PCISO+f,'rb').read())['pics']:
      out[int(p['tag'])]=dict(w=p['w'],h=p['h'],xo=p['xoff'],yo=p['yoff'],xp=p['xpos'],yp=p['ypos'])
  return out

def census_best():
  import pandas as pd
  C=pd.read_csv(CENSUS,low_memory=False); C=C[C.set=='G94']
  return {int(r.frame):(int(r.PC_best)-1 if pd.notna(r.PC_best) else 0) for r in C.itertuples()}

def write_bank(name, items, H):
  """items: (tag, array, xoff, yoff, pc_template)"""
  pics=[]; rows=[]
  for tag,a,ox,oy,ref in items:
    h,w=a.shape; t=H.get(ref,H[0])
    hd=struct.pack('<4sHHhhhh',bytes([0xFB,0,0,0]),w,h,ox,oy,t['xp'],t['yp'])
    pics.append(dict(tag='%04d'%tag,bytes=ppv95.encode_pic(hd,w,h,a.astype(np.uint8).tobytes())))
    rows.append(dict(bank=name,tag='%04d'%tag,source_frame=tag,w=w,h=h,xoff=ox,yoff=oy,xpos=t['xp'],ypos=t['yp'],header_template_pc_frame=ref))
  b=ppv95.build(b'SPIT',pics); open(BANKS+name,'wb').write(b)
  P=ppv95.parse(b); ok=len(P['pics'])==len(items)
  for p,(tag,a,ox,oy,ref) in zip(P['pics'],items):
    px=np.frombuffer(p['pixels'],np.uint8).reshape(p['h'],p['w'])
    ok&=p['tag']=='%04d'%tag and px.shape==a.shape and (px==a).all() and p['xoff']==ox and p['yoff']==oy
    ok&=ppv95.encode_pic(p['hdr'],p['w'],p['h'],p['pixels'])==p['raw']
  return rows,bool(ok)

def save_idx(a, path, ref_png=None):
  im=Image.fromarray(a.astype(np.uint8),'P')
  ref=Image.open(ref_png); im.putpalette(ref.getpalette()); im.info['transparency']=255
  im.save(path,transparency=255)
  back=np.array(Image.open(path)); return bool((back==a).all())

def paint(a, act, bg=(168,196,214)):
  o=np.zeros(a.shape+(3,),np.uint8); o[:]=bg; m=a!=255; o[m]=act[a[m]]; return o
def paint_g(g, bg=(168,196,214)):
  g=np.where(g>=48,g-16,g).astype(int)
  o=np.zeros(g.shape+(3,),np.uint8); o[:]=bg; m=g>0; o[m]=GP[g[m]]; return o

FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)

def sheet(title, items, path, cols_lbl=('A  Genesis','B  95 PC style, BOS home'), z=3, per_row=None, footer=()):
  """items: list of (label, [arrays painted RGB])"""
  W=1000; ncol=len(items[0][1])
  cw=max(max(im.shape[1] for im in ims) for _,ims in items)*z+16
  chh=max(max(im.shape[0] for im in ims) for _,ims in items)*z+16
  pw=cw*ncol+12
  per_row=per_row or max(1,(W-20)//(pw+14))
  rows=(len(items)+per_row-1)//per_row
  top=96; rh=chh+44
  H=top+rows*rh+22+30*len(footer)
  im=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(im)
  d.text((14,10),title,font=FB(26),fill=(0,0,0))
  d.text((14,50),'In each pair:  '+'   |   '.join(cols_lbl),font=FB(18),fill=(0,0,0))
  for k,(lab,ims) in enumerate(items):
    r,c=divmod(k,per_row); x0=14+c*(pw+14); y0=top+r*rh
    d.rectangle([x0,y0,x0+pw,y0+rh-8],outline=(0,0,0),width=2)
    d.text((x0+8,y0+4),lab,font=FB(22),fill=(0,0,0))
    for j,a in enumerate(ims):
      t=Image.fromarray(a).resize((a.shape[1]*z,a.shape[0]*z),Image.NEAREST)
      cx=x0+6+j*cw; cy=y0+34
      d.rectangle([cx,cy,cx+cw-6,cy+chh-6],fill=(168,196,214))
      im.paste(t,(cx+(cw-6-t.width)//2, cy+(chh-6-t.height)//2))
      d.text((cx+4,cy+2),'ABCD'[j],font=FB(16),fill=(0,0,0))
  y=top+rows*rh+8
  for f in footer: d.text((14,y),f,font=FB(17),fill=(0,0,0)); y+=30
  im.save(path); return im.size


ZONES=[('jersey  light / medium / dark',[165,166,167]),('helmet',[190,191]),('yoke 1 / 2 / 3, corner',[162,163,161,159]),
 ('upper arm  l / m / d',[156,157,158]),('arm stripe 1  l / m / d',[153,154,155]),('arm stripe 2  d / m / l',[150,151,152]),
 ('arm stripe 3  l / m / d',[147,148,149]),('forearm  d / m / l',[144,145,146]),('waist 1 / 2 / 3',[168,171,174]),
 ('pants  dark / medium',[177,180]),('pants stripe 1 / 2',[179,178]),('socks  l / m / d',[181,182,183]),
 ('sock stripe 1 / 2',[184,187]),('goalie mask',[164]),('crest (sample)',[192,193,208,209])]
FIXED=[('black 0',0),('blade 8',8),('steel 28',28),('skin 133',133),('skin 135',135),('stick 136',136),('shadow 88',88),('ice chips 89',89)]
def swatch(act,path,man):
  W=1000; H=120+44*len(ZONES)//2+44*4+60
  im=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(im)
  d.text((14,10),'95 PC sprite indices used, in BOS home colours',font=FB(26),fill=(0,0,0))
  d.text((14,50),'Team zones 144-191 and crest 192+ follow the team palette (home or away).  Fixed indices do not.',font=FB(16),fill=(0,0,0))
  y0=90
  for k,(nm,ix) in enumerate(ZONES):
    c,r=divmod(k,(len(ZONES)+1)//2); x=14+c*490; y=y0+r*44
    for j,i in enumerate(ix):
      d.rectangle([x+j*40,y,x+j*40+34,y+34],fill=tuple(int(v) for v in act[i]),outline=(0,0,0),width=2)
    d.text((x+len(ix)*40+8,y+2),nm,font=FB(17),fill=(0,0,0))
    d.text((x+len(ix)*40+8,y+21),' '.join(map(str,ix)),font=FB(12),fill=(60,60,60))
  y=y0+((len(ZONES)+1)//2)*44+14
  d.text((14,y),'Fixed (same for every team)',font=FB(20),fill=(0,0,0)); y+=32
  for k,(nm,i) in enumerate(FIXED):
    c,r=divmod(k,4); x=14+c*490; yy=y+r*44
    d.rectangle([x,yy,x+34,yy+34],fill=tuple(int(v) for v in act[i]),outline=(0,0,0),width=2)
    d.text((x+44,yy+6),nm,font=FB(18),fill=(0,0,0))
  im=im.crop((0,0,W,y+4*44+10)); im.save(path)


# ---- crest (Abdul, 30 Nov 2026: "PC is missing crest on chest") ----
# 95 PC front-facing skaters carry the full 5x4 crest block (192-196 / 208-212 / 224-228 / 240-244) centred on the
# chest, one plain jersey row under the yoke, waist under it (e.g. PC 369 / 370: crest rows 10-13, cols 8-12 of a
# 7-wide jersey). PC side views of a seated man (PC 382) and PC goalies (538-553, 649-700) have none.
CREST=[[192+16*r+c for c in range(5)] for r in range(4)]
GJ={43:166,44:165,45:167}     # Genesis jersey ramp -> PC jersey medium / light / dark
def boxman_front(auto, g):
  """front-view box man (16x24): crest rows 11-14, cols 5-9 (head / nose column 7 = body centre); row 10 and the
  jersey edge columns 4 and 10 back to jersey by the Genesis shade (the model had upper arm there)."""
  a=auto.copy(); g=np.where(g>=48,g-16,g)
  for y in range(10,15):
    for x in range(4,11):
      if g[y,x] in GJ: a[y,x]=GJ[g[y,x]]
  for r in range(4): a[11+r,5:10]=CREST[r]
  return a
STRAY={543:[(11,9)],383:[(12,18)]}   # lone crest pixels (a goalie; the seated box man): PC has no crest there
def fix_stray(n,a):
  a=a.copy(); log=[]
  for y,x in STRAY.get(n,[]):
    nb=[int(a[yy,xx]) for yy in range(y-1,y+2) for xx in range(x-1,x+2) if (yy,xx)!=(y,x) and 165<=a[yy,xx]<=167]
    v=max(set(nb),key=nb.count); log.append(f'{y},{x}:{a[y,x]}->{v}'); a[y,x]=v
  return a,' '.join(log)

def main():
  for sub in ('idx','preview_bos_h','sheets','npy'): os.makedirs(OUT+sub,exist_ok=True)
  BOS=teamact('bos','h'); BOSA=teamact('bos','a')
  frames=[n for b in BATCH.values() for n in b[1]]
  G=sizes94(frames); H=pc_headers(); best=census_best()
  ref_png=ALL94+'idx/g94_771_idx.png'
  man=[]; items=[]
  for b,(title,ns) in BATCH.items():
    for n in ns:
      a=np.load(ALL94+f'npy/g94_{n}_pcidx.npy').astype(np.int16); g=G[n]
      a,fx=fix_stray(n,a); np.save(OUT+f'npy/g94_{n}_pcidx.npy',a)
      assert a.shape==g['img'].shape,(n,a.shape,g['img'].shape)
      sil=int(((g['img']>0)!=(a!=255)).sum())
      bad=sorted(int(v) for v in set(np.unique(a))-VALID-{255})
      zone_bad=sorted(int(v) for v in set(np.unique(a)) if v!=255 and not (144<=v<=191 or 192<=v<=244 or v in FIXED_OK))
      okp=save_idx(a,OUT+f'idx/g94_{n}_idx.png',ref_png)
      Image.fromarray(paint(a,BOS)).save(OUT+f'preview_bos_h/g94_{n}_bos_h.png')
      items.append((n,a.astype(np.uint8),-g['x0'],-g['y0'],best.get(n,0)))
      man.append(dict(batch=b,kind='sprite',tag='%04d'%n,source=f'94G frame {n}',w=a.shape[1],h=a.shape[0],
                      xoff=-g['x0'],yoff=-g['y0'],silhouette_mismatch=sil,invalid=' '.join(map(str,bad)),
                      outside_zone_or_stock=' '.join(map(str,zone_bad)),png_roundtrip=okp,bank='XGAP.PPV',
                      crest_px=int(((a>=192)&(a<255)).sum()),fixes=fx))
  rows,ok=write_bank('XGAP.PPV',items,H); print('XGAP.PPV',len(items),'roundtrip',ok)
  # box men
  C=decode(CROWD,sorted(set(BOX_TAGS)|set(BOX_SRC.values())|{0x1D,0x1E,0x1F,0x3C,0x3D,0x3E}))
  bitems=[]
  np.save(HERE+'/boxman_1d.npy',np.load(HERE+'/boxman_1d_auto.npy'))
  np.save(HERE+'/boxman_3c.npy',boxman_front(np.load(HERE+'/boxman_3c_auto.npy').astype(np.int16),C[0x3C]['img'].astype(int)))
  for t in BOX_TAGS:
    a=np.load(HERE+f'/boxman_{BOX_SRC[t]:02x}.npy').astype(np.int16)
    g=C[t]['img']; assert a.shape==g.shape,(t,a.shape,g.shape)
    gh=C[BOX_SRC[t]]['img']; assert (np.where(g>=48,g-16,g)==gh).all() or t in (0x1A,0x1B,0x1C), t
    sil=int(((g>0)!=(a!=255)).sum())
    bad=sorted(int(v) for v in set(np.unique(a))-VALID-{255})
    zone_bad=sorted(int(v) for v in set(np.unique(a)) if v!=255 and not (144<=v<=191 or 192<=v<=244 or v in FIXED_OK))
    okp=save_idx(a,OUT+f'idx/crowd_{t:02X}_idx.png',ref_png)
    Image.fromarray(paint(a,BOS)).save(OUT+f'preview_bos_h/crowd_{t:02X}_bos_h.png')
    h,w=a.shape
    bitems.append((t,a.astype(np.uint8),w//2,h,382))
    man.append(dict(batch=1,kind='box man',tag='%04d'%t,source=f'Crowd.anim frame {t:02X}h (home twin {t+3:02X}h)',w=w,h=h,
                    xoff=w//2,yoff=h,silhouette_mismatch=sil,invalid=' '.join(map(str,bad)),
                    outside_zone_or_stock=' '.join(map(str,zone_bad)),png_roundtrip=okp,bank='XBOX.PPV',
                    crest_px=int(((a>=192)&(a<255)).sum()),fixes='chest crest 5x4 rows 11-14 cols 5-9' if BOX_SRC[t]==0x3C else ''))
  brows,bok=write_bank('XBOX.PPV',bitems,H); print('XBOX.PPV',len(bitems),'roundtrip',bok)
  with open(OUT+'frames.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(man[0])); w.writeheader(); w.writerows(sorted(man,key=lambda r:(r['batch'],)))
  with open(OUT+'banks_index.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows+brows)
  # sheets
  def mark(a):
    o=np.zeros(a.shape+(3,),np.uint8); o[:]=(168,196,214); o[a!=255]=(120,120,120)
    o[(a>=192)&(a<255)]=(230,159,0); return o
  bi=[]
  for t,nm in ((0x1A,'1Ah-1Ch (away) = 1Dh-1Fh (home), side view'),(0x39,'39h-3Bh (away) = 3Ch-3Eh (home), front view')):
    a=np.load(HERE+f'/boxman_{BOX_SRC[t]:02x}.npy').astype(np.int16)
    bi.append((nm,[paint_g(C[t+3]['img']),paint(a,BOS),paint(a,BOSA),mark(a)]))
  print(sheet('Batch 1  penalty box men (crowd frames)',bi,OUT+'sheets/batch1_box_men.png',
        cols_lbl=('A Genesis','B BOS home','C BOS away','D crest'),z=8,per_row=1,
        footer=('D: crest pixels (95 PC 192-196, 208-212, 224-228, 240-244) in ORANGE, rest grey.',
                'B / C draw them with Boston\'s real 5x4 chest crest colours from its team record.',
                'Front view: full 5x4 crest, as 95 PC front-facing skaters (PC 369/370).',
                'Side view: no crest, as 95 PC\'s seated box man (PC 382).',
                'Each drawing is one picture for all three box positions.')))
  for b,(title,ns) in BATCH.items():
    its=[(str(n),[paint_g(G[n]['img']),paint(np.load(OUT+f'npy/g94_{n}_pcidx.npy').astype(np.int16),BOS)]) for n in ns]
    mw=max(max(a.shape[1] for a in ims) for _,ims in its)
    z=max(zz for zz in (3,4,5) if (980)//(2*(mw*zz+16)+26)>=2 or zz==3)
    per=((980)//(2*(mw*z+16)+26))*3
    for p in range(0,len(its),per):
      pg=p//per+1; npg=(len(its)+per-1)//per
      print(sheet(f'{title}  ({pg}/{npg})' if npg>1 else title,its[p:p+per],OUT+f'sheets/batch{b}_{pg}.png',z=z,
                  footer=('Genesis frame numbers (from 1).  Each sprite is centred in its box.',)))
  swatch(BOS,OUT+'sheets/palette_swatch.png',man)
  bad=[r for r in man if r['invalid'] or r['outside_zone_or_stock'] or r['silhouette_mismatch'] or not r['png_roundtrip']]
  print('frames',len(man),'problems',bad)

if __name__=='__main__': main()
