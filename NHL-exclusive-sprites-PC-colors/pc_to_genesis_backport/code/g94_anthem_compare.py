"""Anthem comparison pages: 94G reference frames (Chicago home) beside the re-shaded anthem backports, plus shading options.
94G reference pixels come from the decoded 94G frames (Genesis frame numbers from 1): set G94_FRAMES to a pickle of
{frame: index array} (default: the box's decoded set)."""
import sys,os,pickle
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); BK=os.path.dirname(HERE)+'/'
sys.path.insert(0,HERE)
import g94_shade as S
from g94_sheets import CHI,BOS,rgb
from direct_map import pc_pics,pcarr
OUT=BK+'validation/g94_shade/anthem/'; os.makedirs(OUT,exist_ok=True)
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
G94=pickle.load(open(os.environ.get('G94_FRAMES','/workspace/preview_v2/platform_unique/v2/all.pkl'),'rb'))[0]['G94']
P=pc_pics(); ANTH=[369,370,371,380,381]
def big(g,pal,z): im=Image.fromarray(rgb(g,pal)); return im.resize((im.width*z,im.height*z),Image.NEAREST)
def palette(d,x,y,pal,title):
  d.text((x,y),title,font=FB(16),fill=(0,0,0)); y+=24
  names={33:'skate blade',34:'black',35:'pants dark',36:'pants',37:'pants light',38:'skin light',39:'skin dark / eyes',40:'ramp B dark',
         41:'ramp B light',42:'colour C',43:'jersey medium',44:'jersey light',45:'jersey dark / eyes',46:'stick',47:'shadow'}
  names[39]='skin dark'
  for k in range(33,48):
    d.rectangle([x,y,x+26,y+18],fill=pal[k],outline=(0,0,0)); d.text((x+32,y+1),f'{k} {names[k]}',font=FB(14),fill=(0,0,0)); y+=21
def row(im,d,y,letter,text,cells,colw,x0=12):
  d.text((x0,y),letter,font=FB(46),fill=(0,0,0)); d.text((x0+52,y+12),text,font=FB(18),fill=(0,0,0)); y+=60
  hmax=max(c.height for _,c in cells)
  for i,(lab,c) in enumerate(cells):
    cx=x0+i*colw; d.text((cx+(colw-len(lab)*10)//2,y),lab,font=FB(18),fill=(0,0,0))
    im.paste(c,(cx+(colw-c.width)//2,y+24+(hmax-c.height)//2))
  return y+24+hmax+14
def cur(n): return np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
def before(n): return np.array(Image.open(BK+f'validation/g94_shade/before_idx/pc_{n}_g94idx.png')).astype(int)
LEG=['Genesis frames count from 1, PC frames from 0.  Blue-grey = transparent.',
     'Eyes = 45 (jersey dark) either side of a 38 nose pixel, as on 94G 193/194.  Stick = 46 only, no tape.']
files=[]
# page 1: reference vs new (option A, applied), Chicago and Boston
z=4; W=1000; im=Image.new('RGB',(W,1000),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Anthem frames vs 94G reference (Chicago / Boston home)',font=FB(24),fill=(0,0,0))
for k,t in enumerate(LEG): d.text((12,42+22*k),t,font=FB(15),fill=(0,0,0))
y=96; colw=138
y=row(im,d,y,'A','94G reference 193 194 (front), 185 186 (back), Chicago home',[(str(n),big(G94[n],CHI,z)) for n in (193,194,185,186)],colw)
y=row(im,d,y,'B','new anthem backports, Chicago home',[(f'PC {n}',big(cur(n),CHI,z)) for n in ANTH],colw)
y=row(im,d,y,'C','new anthem backports, Boston home',[(f'PC {n}',big(cur(n),BOS,z)) for n in ANTH],colw)
palette(d,12+5*colw+20,110,CHI,'Chicago home'); palette(d,12+5*colw+20,110+24+21*15+20,BOS,'Boston home')
im=im.crop((0,0,W,max(y,110+2*(24+21*15)+40))); im.save(OUT+'anthem_vs_94g.png'); files.append(OUT+'anthem_vs_94g.png')
# page 2/3: shading options A (applied, 94G proportions) / B (fixed rules), with the direct-map result for reference
for pal,tn in ((CHI,'chicago'),(BOS,'boston')):
  im=Image.new('RGB',(W,1000),'white'); d=ImageDraw.Draw(im)
  d.text((12,8),f'Shading options, {"Chicago" if tn=="chicago" else "Boston"} home (pick A or B)',font=FB(24),fill=(0,0,0))
  L2=['before = direct zone map (last version).',
      'A = 94G proportions: PC shade order, cut at the 94G light/medium/dark shares (applied now).',
      'B = fixed rules: PC light+medium -> 44, dark -> 43 (45 on the outline), helmet rim 45,',
      '    pants 36 with 37 on the 2nd/3rd pixel of each leg.  Eyes, stick and neck fixes are in A and B.']
  for k,t in enumerate(L2): d.text((12,42+22*k),t,font=FB(15),fill=(0,0,0))
  y=140; colw=138
  y=row(im,d,y,'','before',[(f'PC {n}',big(before(n),pal,4)) for n in ANTH],colw)
  y=row(im,d,y,'A','94G proportions (applied)',[(f'PC {n}',big(cur(n),pal,4)) for n in ANTH],colw)
  y=row(im,d,y,'B','fixed rules',[(f'PC {n}',big(S.reshade(pcarr(P[n]),before(n),n,'B'),pal,4)) for n in ANTH],colw)
  palette(d,12+5*colw+20,150,pal,'Palette')
  im=im.crop((0,0,W,y)); f=OUT+f'shading_options_{tn}.png'; im.save(f); files.append(f)
# page 4: heads close up, 94G 193 vs PC 369 A / B
z=12; im=Image.new('RGB',(W,420),'white'); d=ImageDraw.Draw(im)
d.text((12,8),'Head and shoulders close up, Chicago home',font=FB(24),fill=(0,0,0))
d.text((12,42),'Eyes: 45 either side of a 38 nose pixel.  Neck: skin (was stick colour).  Stick: 46, no black tape.',font=FB(15),fill=(0,0,0))
b=before(369); cells=[('94G 193',G94[193][1:17,6:20]),('PC 369 before',b[0:16,2:16]),('PC 369 A',cur(369)[0:16,2:16]),
                      ('PC 369 B',S.reshade(pcarr(P[369]),b,369,'B')[0:16,2:16])]
x=12
for lab,g in cells:
  t=big(g,CHI,z//2*1+5) if False else big(g,CHI,17); d.text((x,70),lab,font=FB(18),fill=(0,0,0)); im.paste(t,(x,96)); x+=t.width+12
im=im.crop((0,0,W,96+16*17+12)); im.save(OUT+'heads_closeup.png'); files.append(OUT+'heads_closeup.png')
print('\n'.join(files))
