"""Draw samples/33_snes94_guide_palette.png (swatches, roles, shade groups)
and samples/37_snes94_guide_vs_abdulgen.png (94S frames beside 94G in Abdul's Genesis palette).
Run from Sprite-Tagger/ after build_snes_guide.py."""
import json,base64
from PIL import Image,ImageDraw,ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
d=json.load(open('palettes/snes94_guide.json'))
by={e['index']:e for e in d['entries']}
# one short word per line under the swatch (must fit in 100 px at 16px bold)
LINE1={32:'',33:'dark',34:'',35:'lighter',36:'dark',37:'mid-light',38:'dark',39:'',
       40:'medium',41:'light',42:'mid-dark',43:'medium',44:'light',45:'mid-dark',46:'',47:''}
LINE2={32:'transparent',33:'skate blade',34:'black outline',35:'sleeves',36:'pants',
       37:'socks',38:'inner yoke',39:'skin',40:'top stripe',41:'bot. stripe',
       42:'mid stripe',43:'jersey',44:'jersey',45:'outer yoke',46:'stick',47:'ice shadow'}

def swatches():
    W=1000;sw,gap=100,28
    groups=d['shade_groups']
    H=90+sum(38+sw+48 for _ in groups)+80
    im=Image.new('RGB',(W,H),(20,22,28));dr=ImageDraw.Draw(im)
    dr.text((18,10),'NHL 94 SNES guide palette',font=F(32),fill=(255,255,255))
    dr.text((18,48),'One hue per part; light / medium / dark are brightness steps of that hue.',font=F(17),fill=(220,220,220))
    dr.text((18,68),'LOCK = game colour kept.    GUESS = ambiguous zone, closest-role colour from Abdul\'s Genesis guide.',font=F(16),fill=(220,220,220))
    y=100
    for g in groups:
        dr.text((18,y),g['part']+'   ·   '+g['hue'],font=F(22),fill=(255,220,80))
        y+=36
        x=18
        for idx in g['indices']:
            e=by[idx];col=tuple(e['rgb'])
            dr.rectangle([x,y,x+sw,y+sw],fill=col,outline=(255,255,255),width=2)
            ink=(0,0,0) if sum(col)>400 else (255,255,255)
            if e['locked']:
                dr.rectangle([x,y,x+sw,y+sw],outline=(255,255,255),width=5)
                dr.rectangle([x+4,y+4,x+64,y+28],fill=(0,0,0));dr.text((x+8,y+6),'LOCK',font=F(16),fill=(255,255,255))
            if e.get('guess'):
                dr.rectangle([x+4,y+4,x+80,y+28],fill=(30,20,0));dr.text((x+8,y+6),'GUESS',font=F(16),fill=(255,210,80))
            dr.text((x+8,y+sw-40),'%d'%idx,font=F(32),fill=ink)
            if LINE1[idx]:
                dr.text((x,y+sw+6),LINE1[idx],font=F(16),fill=(240,240,240))
                dr.text((x,y+sw+24),LINE2[idx],font=F(16),fill=(200,200,200))
            else:
                dr.text((x,y+sw+6),LINE2[idx],font=F(16),fill=(240,240,240))
            x+=sw+gap
        y+=sw+52
    dr.rectangle([16,H-70,984,H-12],outline=(120,120,120))
    dr.text((26,H-64),'Locked: 32 transparent, 34 black, 39 skin, 46 stick, 47 shadow  (setplayercolors.asm, 56 palettes).',font=F(16),fill=(255,255,255))
    dr.text((26,H-40),'Guesses: 33 skate, 36 pants.  38 / 45 yoke and 40 / 41 / 42 stripes are confirmed roles.',font=F(16),fill=(220,220,220))
    im.save('samples/33_snes94_guide_palette.png');print('33',im.size)

def compare():
    snes=json.load(open('frames/94s.anim.frames.json'))['frames']
    gen=json.load(open('frames/94g.frames.json'))['frames']
    abdul={int(k):tuple(v) for k,v in json.load(open('palettes/abdul_genesis_fight_psd.json'))['colours'].items()}
    sg={int(k):tuple(v) for k,v in d['colours'].items()}
    def render(fr,fid,pal,scale):
        f=fr[str(fid)];w,h,px=f['w'],f['h'],base64.b64decode(f['b64'])
        im=Image.new('RGB',(w,h),(24,26,32));p=im.load()
        for yy in range(h):
            for xx in range(w):
                v=px[yy*w+xx]
                if v and v!=32 and v in pal:p[xx,yy]=pal[v]
        return im.resize((w*scale,h*scale),Image.Resampling.NEAREST)
    FRAMES=[(62,'skate S'),(64,'skate S'),(52,'skate E'),(53,'skate E'),(42,'skate N'),(43,'skate N')]
    scale=6
    imgs=[(fid,lab,render(snes,fid,sg,scale),render(gen,fid,abdul,scale)) for fid,lab in FRAMES]
    # 3 columns, 2 rows. Each cell: label, then A+sprite and B+sprite. Row height from that row's sprites.
    cols=3
    col_w=max(a.size[0]+b.size[0]+40 for *_,a,b in imgs)
    if 24+cols*col_w>1000:
        scale=5
        imgs=[(fid,lab,render(snes,fid,sg,scale),render(gen,fid,abdul,scale)) for fid,lab in FRAMES]
        col_w=max(a.size[0]+b.size[0]+40 for *_,a,b in imgs)
    # per-row height
    def row_h(row):
        sl=imgs[row*cols:(row+1)*cols]
        return 56+max(max(a.size[1],b.size[1]) for *_,a,b in sl)+12
    pad_top=118;W=1000
    H=pad_top+row_h(0)+row_h(1)+16
    im=Image.new('RGB',(W,H),(20,22,28));dr=ImageDraw.Draw(im)
    dr.text((16,8),'A    94S   new guide palette',font=F(34),fill=(255,230,0))
    dr.text((16,48),'B    94G   Abdul\'s Genesis guide',font=F(34),fill=(255,230,0))
    dr.text((16,88),'Same skate frames, nearest-neighbour.  Locked SNES skin / stick / shadow kept.',font=F(16),fill=(220,220,220))
    x0=max(16,(W-cols*col_w)//2)
    y=pad_top
    for r in range(2):
        rh=row_h(r)
        for c in range(cols):
            fid,lab,a,b=imgs[r*cols+c]
            x=x0+c*col_w
            dr.text((x,y),'f%d  %s'%(fid,lab),font=F(18),fill=(220,220,220))
            dr.text((x,y+22),'A',font=F(28),fill=(255,230,0))
            im.paste(a,(x,y+52))
            bx=x+a.size[0]+16
            dr.text((bx,y+22),'B',font=F(28),fill=(255,230,0))
            im.paste(b,(bx,y+52))
        y+=rh
    im.save('samples/37_snes94_guide_vs_abdulgen.png');print('37',im.size)

if __name__=='__main__':
    swatches();compare()
