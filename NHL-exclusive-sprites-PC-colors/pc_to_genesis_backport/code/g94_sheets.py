"""Before / after contact sheets for g94_shade.py (Chicago home 94G palette), plus the anthem comparison pages."""
import sys,os,glob,pickle
import numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
import fix_sheets as FS
import g94_shade as S
from direct_map import pc_pics,pcarr
# 94G team palettes, line 2 (Genesis 3-bit levels x36), from CHIh.pal / BOSh.pal
CHI={33:(36,36,36),34:(0,0,0),35:(0,0,0),36:(0,0,36),37:(36,36,36),38:(216,144,144),39:(180,108,108),40:(0,0,0),41:(36,36,36),
     42:(144,0,0),43:(216,216,216),44:(252,252,252),45:(180,180,180),46:(216,144,72),47:(72,144,180)}
BOS={33:(36,36,36),34:(0,0,0),35:(0,0,0),36:(36,0,36),37:(72,36,36),38:(216,144,144),39:(180,108,108),40:(216,144,0),41:(252,144,0),
     42:(216,216,216),43:(180,180,180),44:(216,216,216),45:(144,144,144),46:(216,144,72),47:(72,144,180)}
BG=(120,140,170); YEL=(255,230,0); BLU=(0,90,200); GREY=(110,110,110)   # BG blue-grey = transparent (no green next to red stripes)
def rgb(g,pal):
  o=np.zeros(g.shape+(3,),np.uint8); o[:]=BG
  for k,c in pal.items(): o[g==k]=c
  return o
OUT=BK+'validation/g94_shade/sheets/'
def cell(old,new,fx,z):
  ch=new!=old; pts=list(zip(*np.nonzero(fx&ch)))
  a=FS.ring(FS.big(rgb(old,CHI),z),pts,z); b=FS.ring(FS.big(rgb(new,CHI),z),pts,z)
  c=np.zeros(old.shape+(3,),np.uint8); c[:]=(236,236,228); c[(old>0)|(new>0)]=GREY; c[ch&~fx]=YEL; c[ch&fx]=BLU
  return [a,b,FS.ring(FS.big(c,z),pts,z)]
def waist_sheets():
  """before / after of the solid top waist line (validation/g94_waist)"""
  out_dir=BK+'validation/g94_waist/sheets/'; os.makedirs(out_dir,exist_ok=True); [os.remove(f) for f in glob.glob(out_dir+'*.png')]
  FS.OUT=out_dir; FS.ICE=BG
  FS.LEG=['A = before (option A shading)   B = after (solid dark top waist line)',
          'C = what changed:  YELLOW = top waist line pixel set to 40 (dark),  GREY = unchanged.',
          'Yellow rings = the changed waist line.   Chicago home 94G palette.   Blue-grey = transparent.',
          'PC frame numbers count from 0.']
  L=pd.read_csv(BK+'validation/g94_waist/changes.csv'); out=[]
  for sel,title,stem,z in [(L[L.kind=='skater'],'Solid waist line: skaters','skaters',2),(L[L.kind=='goalie'],'Solid waist line: goalies','goalies',2)]:
    items=[]
    for r in sel.itertuples():
      n=r.pc_frame
      old=np.array(Image.open(BK+f'validation/g94_waist/before_idx/pc_{n}_g94idx.png')).astype(int)
      new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
      ch=new!=old; pts=list(zip(*np.nonzero(ch)))
      c=np.zeros(old.shape+(3,),np.uint8); c[:]=(236,236,228); c[(old>0)|(new>0)]=GREY; c[ch]=YEL
      items.append((f'PC {n}',[FS.ring(FS.big(rgb(old,CHI),z),pts,z),FS.ring(FS.big(rgb(new,CHI),z),pts,z),FS.ring(FS.big(c,z),pts,z)]))
    out+=FS.pages(title,items,stem,z)
  return out
def top_stripe_sheets():
  """before (option A) / after of the TOP waist stripe in one shade (validation/g94_top_shade)"""
  out_dir=BK+'validation/g94_top_shade/sheets/'; os.makedirs(out_dir,exist_ok=True); [os.remove(f) for f in glob.glob(out_dir+'*.png')]
  FS.OUT=out_dir; FS.ICE=BG
  FS.LEG=['A = before (option A shading)   B = after (TOP waist stripe one solid shade, 43)',
          'C = what changed:  YELLOW = top waist stripe pixel set to 43 (jersey medium),  GREY = unchanged.',
          'Yellow rings = the changed stripe.   Chicago home 94G palette.   Blue-grey = transparent.',
          'PC frame numbers count from 0.']
  L=pd.read_csv(BK+'validation/g94_top_shade/changes.csv'); L=L[L.top_stripe_px>0]; out=[]
  def opta(n):
    for d in ('validation/g94_waist/before_idx/','validation/g94_top_stripe/before_idx/','validation/g94_top_shade/before_idx/','idx/'):
      if os.path.exists(BK+d+f'pc_{n}_g94idx.png'): return np.array(Image.open(BK+d+f'pc_{n}_g94idx.png')).astype(int)
  for sel,title,stem,z in [(L[L.kind=='skater'],'Top waist stripe, one shade: skaters','skaters',2),(L[L.kind=='goalie'],'Top waist stripe, one shade: goalies','goalies',2)]:
    items=[]
    for r in sel.itertuples():
      n=r.pc_frame; old=opta(n); new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
      ch=new!=old; pts=list(zip(*np.nonzero(ch)))
      c=np.zeros(old.shape+(3,),np.uint8); c[:]=(236,236,228); c[(old>0)|(new>0)]=GREY; c[ch]=YEL
      items.append((f'PC {n}',[FS.ring(FS.big(rgb(old,CHI),z),pts,z),FS.ring(FS.big(rgb(new,CHI),z),pts,z),FS.ring(FS.big(c,z),pts,z)]))
    out+=FS.pages(title,items,stem,z)
  return out
if __name__=='__main__' and '--top-stripe' in sys.argv:
  print('\n'.join(top_stripe_sheets()))
elif __name__=='__main__' and '--waist' in sys.argv:
  print('\n'.join(waist_sheets()))
elif __name__=='__main__':
  os.makedirs(OUT,exist_ok=True); [os.remove(f) for f in glob.glob(OUT+'*.png')]
  FS.OUT=OUT; FS.ICE=BG
  FS.LEG=['A = before (direct zone map)   B = after (94G shading)   Chicago home 94G palette',
          'C = what changed:  YELLOW = re-shaded in the 94G style,',
          '     BLUE = eyes added / stick tape -> stick / stick colour on the neck -> skin,',
          '     GREY = unchanged.   Yellow rings = the blue pixels.   Blue-grey = transparent.  PC frames from 0.']
  L=pd.read_csv(BK+'validation/g94_shade/changes.csv'); P=pc_pics(); out=[]
  L['fx']=L.eye_px+L.neck_skin_px+L.stick_tape_px
  for sel,title,stem,z in [(L[L.anthem_props],'94G shading: anthem / standing frames','anthem',5),
                           (L[(L.kind=='skater')&~L.anthem_props],'94G shading: skaters','skaters',2),
                           (L[L.kind=='goalie'],'94G shading: goalies','goalies',2)]:
    items=[]
    for r in sel.itertuples():
      n=r.pc_frame; a=pcarr(P[n])
      old=np.array(Image.open(BK+f'validation/g94_shade/before_idx/pc_{n}_g94idx.png')).astype(int)
      new=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
      e,ne,ta=S.fixes(a,new); items.append((f'PC {n}',cell(old,new,e|ne|ta,z)))
    out+=FS.pages(title,items,stem,z)
  print('\n'.join(out))
