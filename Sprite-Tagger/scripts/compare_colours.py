"""95 PC frames side by side: A = body-part groups vs B = Abdul's 95 PC guide palette, each with its palette. Run from Sprite-Tagger/: python scripts/compare_colours.py out.png"""
import sys,json,numpy as np
sys.path.insert(0,'scripts');from common import load_frames
from PIL import Image,ImageDraw,ImageFont
F=load_frames('95PC');Z=json.load(open('zones/pc95.json'))['entries']
def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
GROUPC={'outline':(0,0,0),'skin':(255,200,160),'arm':(255,140,0),'yoke':(255,235,0),'jersey':(70,130,255),'pants':(190,60,255),'socks':(0,215,255),
 'helmet':(255,255,255),'crest':(150,150,255),'shadow':(120,120,120),'equipment':(215,170,95),'rink/other':(160,160,160),'transparent':(128,128,128)}
byG={}
for e in Z:byG.setdefault(e['group'],[]).append(e['index'])
A=np.zeros((256,3),int);B=np.zeros((256,3),int)
for e in Z:
    g=byG[e['group']];k=g.index(e['index']);n=len(g);c=GROUPC.get(e['group'],(160,160,160));f=1-0.55*k/(n-1) if n>1 else 1
    A[e['index']]=c if e['group']=='outline' else [round(x*f) for x in c];B[e['index']]=e['rgb']
FR=[(20,'S, 2 patches'),(108,'E, patches'),(13,''),(2,'N'),(409,'goalie')]
SC=4;W=1000;BG=(16,16,16)
def row(P,letter,panel):
    h=max(F[f].shape[0] for f,_ in FR)*SC+60;img=Image.new('RGB',(W,max(h,panel.height)+20),BG);d=ImageDraw.Draw(img)
    d.text((12,10),letter,font=font(72),fill=(255,255,255));x=90
    for f,lab in FR:
        a=F[f];rgb=P[a].astype(np.uint8);rgb[a==255]=(58,58,58)
        im=Image.fromarray(rgb).resize((a.shape[1]*SC,a.shape[0]*SC),Image.NEAREST);img.paste(im,(x,14))
        d.text((x,18+im.height),'#%d'%f,font=font(18),fill=(230,230,230))
        if lab:d.text((x,40+im.height),lab,font=font(13),fill=(200,200,200))
        x+=max(im.width,70,int(d.textlength(lab,font=font(13)))+4)+14
    img.paste(panel,(W-panel.width-6,10));return img
def panelA():
    gs=['outline','skin','arm','yoke','jersey','pants','socks','helmet','crest','shadow','equipment','rink/other']
    p=Image.new('RGB',(250,26*len(gs)+34),(30,30,30));d=ImageDraw.Draw(p);d.text((8,4),'A: body-part groups',font=font(17),fill=(255,255,255))
    for i,g in enumerate(gs):
        y=32+i*26;ix=byG[g];m=min(len(ix),6)
        for k in range(m):
            j=ix[round(k*(len(ix)-1)/max(1,m-1))];d.rectangle([8+k*14,y,8+k*14+13,y+20],fill=tuple(A[j]),outline=(255,255,255))
        d.text((100,y),g,font=font(16),fill=(255,255,255))
    return p
def panelB():
    rows=[('outline 0',[0]),('skin',[133,134,140]),('stick',[136]),('forearm',[144,145,146]),('arm stripes',list(range(147,156))),('upper arm',[156,157,158]),
          ('yoke + patch',[159,160,161,162,163]),('jersey',[165,166,167]),('waist',list(range(168,177))),('pants',[177,178,179,180]),
          ('socks',list(range(181,190))),('helmet',[190,191]),('shadow',[88])]
    p=Image.new('RGB',(300,24*len(rows)+34),(30,30,30));d=ImageDraw.Draw(p);d.text((8,4),'B: 95 PC guide palette',font=font(17),fill=(255,255,255))
    for i,(n,ix) in enumerate(rows):
        y=32+i*24
        for k,j in enumerate(ix):d.rectangle([8+k*15,y,8+k*15+14,y+19],fill=tuple(B[j]),outline=(255,255,255))
        d.text((150,y),n,font=font(15),fill=(255,255,255))
    return p
ra=row(A,'A',panelA());rb=row(B,'B',panelB())
out=Image.new('RGB',(W,ra.height+rb.height+50),BG);d=ImageDraw.Draw(out)
d.text((12,8),'95 PC frames: A = body-part groups   vs   B = guide palette',font=font(24),fill=(255,255,255))
out.paste(ra,(0,44));d.line([0,44+ra.height,W,44+ra.height],fill=(120,120,120),width=3);out.paste(rb,(0,48+ra.height))
out.save(sys.argv[1]);print(out.size)
