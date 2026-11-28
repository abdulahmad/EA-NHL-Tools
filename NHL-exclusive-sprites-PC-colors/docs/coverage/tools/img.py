import sys,pandas as pd
sys.path.insert(0,'/workspace/coverage')
import groups
from PIL import Image,ImageDraw,ImageFont
tag=sys.argv[1]; out=sys.argv[2]; title=sys.argv[3]
F=pd.read_csv(f'/workspace/coverage/frame_coverage_{tag}.csv',keep_default_na=False)
F['group']=F.spa.map(groups.group)
u=F.drop_duplicates(['group','engine','frame','mode'])
fb=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
W=1000; rowh=58; head=120; names=list(groups.G)
H=head+rowh*(len(names)+1)+110
im=Image.new('RGB',(W,H),(255,255,255)); d=ImageDraw.Draw(im)
d.text((12,8),title,font=fb(26),fill=(0,0,0))
d.text((12,44),'Frames needed by each animation group (all engines: 95 PC, 94G, 93G, 94S)',font=fb(15),fill=(40,40,40))
x1,x2,x3=12,500,750
d.text((x2+6,84),'A  GENESIS mode',font=fb(19),fill=(0,0,0)); d.text((x3+6,84),'B  PC mode',font=fb(19),fill=(0,0,0))
def cell(x,y,w,sub):
    sub=sub[sub.status!='n/a']; n=len(sub); c=(sub.status=='covered').sum()
    if n==0: bg=(235,235,235); fg=(0,0,0); t='n/a'; hatch=False
    elif c==n: bg=(190,215,245); fg=(0,0,0); t=f'OK  {c}/{n}'; hatch=False
    elif c==0: bg=(40,40,40); fg=(255,255,255); t=f'GAP {c}/{n}'; hatch=False
    else: bg=(255,235,150); fg=(0,0,0); t=f'PART {c}/{n}'; hatch=True
    d.rectangle([x,y,x+w-6,y+rowh-6],fill=bg,outline=(0,0,0),width=2)
    if hatch:
        hs=Image.new('RGB',(w-6,rowh-6),bg); hd=ImageDraw.Draw(hs)
        for k in range(-rowh,w,14): hd.line([k,rowh-6,k+rowh-6,0],fill=(215,160,0),width=3)
        hd.rectangle([0,0,w-7,rowh-7],outline=(0,0,0),width=2)
        im.paste(hs,(x,y)); d.rectangle([x+8,y+6,x+w-16,y+30],fill=bg)
    d.text((x+14,y+6),t,font=fb(21),fill=fg)
    conv=sub.source.str.contains('backport|snes_to_pc|rendered|SNES->',regex=True)&(sub.status=='covered')
    d.text((x+14,y+33),f'auto-converted art: {int(conv.sum())}',font=fb(13),fill=fg if c!=n or hatch is False else (0,0,0))
    return n,c
tot={'gen':[0,0],'pc':[0,0]}
y=head
for g in names+['ALL ANIMATION GROUPS']:
    sub=u if g.startswith('ALL') else u[u.group==g]
    d.rectangle([x1,y,x2-8,y+rowh-6],fill=(245,245,245) if not g.startswith('ALL') else (220,220,220),outline=(90,90,90))
    d.text((x1+6,y+9),g,font=fb(16),fill=(0,0,0))
    for x,w,m in ((x2,x3-x2,'gen'),(x3,W-x3-10,'pc')):
        cell(x,y,w,sub[sub['mode']==m])
    y+=rowh
d.text((12,y+8),'OK = every frame has art in this mode.  PART = some frames missing or only a weak look-alike.',font=fb(14),fill=(0,0,0))
d.text((12,y+30),'GAP = none.  Counts are unique frames (engine + frame number). n/a = empty slots, SNES fonts/rink.',font=fb(14),fill=(0,0,0))
d.text((12,y+52),'Genesis mode = 94G palette (line 2 = team).  PC mode = 95 PC zone indices 144-191.',font=fb(14),fill=(0,0,0))
im=im.crop((0,0,W,y+80)); im.save(out); print(im.size)
