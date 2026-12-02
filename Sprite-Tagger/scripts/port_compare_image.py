"""samples/34_palette_ports_compare.png: one census-matched frame in 94G, 94S and 95 PC under each guide palette
(Abdul's Genesis palette, 95 PC guide, 94S guide), each system using its native or ported version. Unmapped pixels
are drawn as a dark checker. Run from Sprite-Tagger/ after build_palette_ports.py."""
import json,base64,sys
from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
J=lambda f:json.load(open(f))
G94=int(sys.argv[1]) if len(sys.argv)>1 else 6
fm=J('data/frame_matches.json')['games']['94G'];s94=fm['94S'][str(G94)][0];pc=fm['95PC'][str(G94)][0]
def fr(fn,k):
    d=J(fn);f=d['frames'][str(k)];return f['w'],f['h'],base64.b64decode(f['b64']),d['transparent']
FR={'94G':fr('frames/94g.frames.json',G94),'94S':fr('frames/94s.anim.frames.json',s94),'95PC':fr('frames/95pc.frames.json',pc)}
cols=lambda f:{int(k):v for k,v in J(f)['colours'].items()}
abd=cols('palettes/abdul_genesis_fight_psd.json');pcg={e['index']:e['rgb'] for e in J('zones/pc95.json')['entries']}
sg=cols('palettes/snes94_guide.json');pmap=J('palettes/pc_to_genesis_map.json')['map']
pc_from_gen=lambda P:{p:P[g] for p,g in enumerate(pmap) if g>=0 and g in P}
ROWS=[("Abdul's Genesis",{'94G':abd,'94S':cols('palettes/port_abdulgen_to_94s.json'),'95PC':pc_from_gen(abd)}),
      ('95 PC guide',{'94G':cols('palettes/unique_pc_to_genesis.json'),'94S':cols('palettes/port_pcguide_to_94s.json'),'95PC':pcg}),
      ('94S guide (new)',{'94G':cols('palettes/port_snesguide_to_94g.json'),'94S':sg,'95PC':cols('palettes/port_snesguide_to_95pc.json')})]
NOTE={'94G':'native / ported','94S':'','95PC':''}
S=4;CW=300;RH=236;W=1000;H=110+RH*3+50
im=Image.new('RGB',(W,H),(20,22,28));dr=ImageDraw.Draw(im)
dr.text((14,8),'Guide palettes ported across systems  (94G %d = 94S %d = 95 PC %d)'%(G94,s94,pc),font=F(22),fill=(255,255,255))
for c,g in enumerate(['94G','94S','95PC']):dr.text((150+c*CW+40,44),{'94G':'GENESIS 94','94S':'SNES 94','95PC':'PC 95'}[g],font=F(34),fill=(255,230,0))
for r,(name,P) in enumerate(ROWS):
    y=100+r*RH;dr.text((10,y+90),name.replace(' ','\n',1),font=F(18),fill=(255,255,255))
    for c,g in enumerate(['94G','94S','95PC']):
        w,h,px,tr=FR[g];x=150+c*CW;pal=P[g];used=[]
        cell=Image.new('RGB',(w,h),(58,58,58));cp=cell.load()
        for i,v in enumerate(px):
            if v==tr:continue
            X,Y=i%w,i//w
            if v in pal:cp[X,Y]=tuple(pal[v])
            else:cp[X,Y]=(40,40,40) if (X+Y)%2 else (110,110,110)
            if v not in used:used.append(v)
        s=min(S,200//max(w,h)) or 1;cell=cell.resize((w*s,h*s),Image.NEAREST)
        dr.rectangle([x,y,x+204,y+RH-16],fill=(58,58,58));im.paste(cell,(x+2+(200-w*s)//2,y+2+(RH-20-h*s)//2))
        used=sorted(used)[:20]
        for k,v in enumerate(used):
            sy=y+k*11;c2=tuple(pal[v]) if v in pal else None
            if c2:dr.rectangle([x+210,sy,x+228,sy+9],fill=c2,outline=(200,200,200))
            else:dr.rectangle([x+210,sy,x+228,sy+9],fill=(40,40,40),outline=(255,140,0))
            dr.text((x+232,sy-2),str(v),font=F(10),fill=(220,220,220))
dr.text((10,H-46),'Swatches: palette indices used by each frame (first 20).',font=F(15),fill=(220,220,220))
dr.text((10,H-24),'Dark checker / orange-outlined swatch = unmapped (ambiguous zone, see palettes/zone_map.json).',font=F(15),fill=(220,220,220))
im.save('samples/34_palette_ports_compare.png');print(G94,s94,pc)
