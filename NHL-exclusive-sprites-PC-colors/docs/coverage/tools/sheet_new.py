import sys,numpy as np,pandas as pd
sys.path[:0]=['/workspace/g94-to-pc-zones/v5/final3j/work','/workspace/g94-to-pc-zones/v5/final3c/work','/workspace/g94-to-pc-zones/v4/work','/workspace/g94-to-pc-zones/v5/final3j/exclusive/fight','/workspace/g94-to-pc-zones/work']
from PIL import Image,ImageDraw,ImageFont
from teams import teamact
from build_fight import paint,paint_g
from common import A
BOS=teamact('bos','h')
fb=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
D='/workspace/g94-to-pc-zones/v5/final3l/all94_pc_zones/'
m=pd.read_csv(D+'manifest.csv'); m=m[m.uncertain_set]
ex=pd.read_csv('/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/exclusive_frames.csv')
lab=dict(zip(ex.frame,ex.animation_spf))
Z=2;CW=84*Z//2*2
for kind in ('skater','goalie'):
    s=m[m.kind==kind]; cell_w=2*(40*Z)+30; cols=1000//cell_w; cell_h=40*Z+40
    rows=-(-len(s)//cols); im=Image.new('RGB',(1000,60+rows*cell_h),(255,255,255)); d=ImageDraw.Draw(im)
    d.text((8,6),f'{kind.title()} frames the 94G slot has but 95 PC does not match: now in PC zones',font=fb(18),fill=(0,0,0))
    d.text((8,34),'A = 94G original colours    P = 95 PC zone indices, BOS home',font=fb(15),fill=(0,0,0))
    for i,r in enumerate(s.itertuples()):
        cx=(i%cols)*cell_w+6; cy=60+(i//cols)*cell_h
        g=A['G94'][r.g94]; p=np.array(Image.open(D+f'idx/g94_{r.g94}_idx.png'))
        z=Z if g.shape[1]<=40 else 1
        a=Image.fromarray(paint_g(g)).resize((g.shape[1]*z,g.shape[0]*z),Image.NEAREST)
        b=Image.fromarray(paint(p.astype(int),BOS)).resize((p.shape[1]*z,p.shape[0]*z),Image.NEAREST)
        im.paste(a,(cx,cy+22)); im.paste(b,(cx+40*Z+10,cy+22))
        d.text((cx,cy),f'{r.g94}',font=fb(17),fill=(0,0,0)); d.text((cx+34*Z,cy+2),f'{lab.get(r.g94,"")[:10]}',font=fb(11),fill=(60,60,60))
        d.text((cx,cy+22+40*Z-14),'A',font=fb(14),fill=(0,0,0)); d.text((cx+40*Z+10,cy+22+40*Z-14),'P',font=fb(14),fill=(0,0,0))
    im.save(f'/workspace/coverage/new_pc_zones_{kind}.png'); print(im.size,len(s))
