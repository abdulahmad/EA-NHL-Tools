"""Draw samples/33_snes94_guide_palette.png from palettes/snes94_guide.json (run from Sprite-Tagger/)."""
import json
from PIL import Image,ImageDraw,ImageFont
d=json.load(open('palettes/snes94_guide.json'))
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
W=1000;im=Image.new('RGB',(W,700),(20,22,28));dr=ImageDraw.Draw(im)
dr.text((20,14),'NHL 94 SNES guide palette (sprite indices)',font=F(30),fill=(255,255,255))
dr.text((20,54),'Tagger value = 32 + SNES index.  LOCK = fixed game colour (same in all 56 team palettes)',font=F(18),fill=(220,220,220))
sw=112;x0=20;y0=100
for k,e in enumerate(d['entries'][1:]):
    r,c=divmod(k,8);x=x0+c*(sw+8);y=y0+r*250;col=tuple(e['rgb'])
    dr.rectangle([x,y,x+sw,y+sw],fill=col,outline=(255,255,255),width=2)
    if e['locked']:
        dr.rectangle([x,y,x+sw,y+sw],outline=(255,255,255),width=6)
        for q in range(0,sw,14):dr.line([x+q,y+sw-2,x+sw,y+q],fill=(255,255,255) if sum(col)<380 else (0,0,0),width=1)
        dr.rectangle([x+4,y+4,x+66,y+30],fill=(0,0,0));dr.text((x+8,y+5),'LOCK',font=F(20),fill=(255,255,255))
    dr.text((x,y+sw+6),'%d'%e['snes_index'],font=F(34),fill=(255,255,255))
    dr.text((x+52,y+sw+16),'(%d)'%e['index'],font=F(18),fill=(200,200,200))
    dr.text((x,y+sw+48),'%d,%d,%d'%tuple(col),font=F(15),fill=(200,200,200))
    lab=e.get('role') or ('varies: %d'%e['team_colours'] if not e['locked'] else '')
    dr.text((x,y+sw+70),lab[:16],font=F(14),fill=(200,200,200))
    if len(lab)>16:dr.text((x,y+sw+86),lab[16:32],font=F(13),fill=(200,200,200))
dr.rectangle([20,612,980,690],outline=(120,120,120))
dr.text((32,620),'Legend:  thick white border + LOCK + hatching = locked (game colour kept)',font=F(18),fill=(255,255,255))
dr.text((32,646),'varies: N = N different colours over the 56 team palettes (changeable)',font=F(15),fill=(220,220,220))
dr.text((32,667),'Locked: 2 black, 7 skin, 14 stick, 15 shadow; 0 transparent. Source: setplayercolors.asm',font=F(15),fill=(220,220,220))
im.save('samples/33_snes94_guide_palette.png')
