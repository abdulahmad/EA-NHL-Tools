"""Sample 80: clean frame beside detected black sub-zones for ~8 varied frames (GEO-45 step 1). Output 1000 px wide.
Run after scripts/detect_subzones.py. Read-only on data."""
import json,base64,os
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda p:json.load(open(os.path.join(R,p)))
SCH=J('data/subzones_schema.json')['subs']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F=lambda s:ImageFont.truetype(FONT,s)
GAME={'94g':('94G',34),'93g':('93G',34),'94s':('94S',34),'95pc':('95 PC',0)}
def pick():
    want=[('94g','player','S'),('94g','player','N'),('94s','player','E'),('94s','goalie',None),('95pc','player','W'),('95pc','goalie',None),('93g','player',None),('94g','goalie',None)]
    out=[];used=set()
    for g,cls,d in want:
        a=J('data/subzones_%s.auto.json'%g);t=J('data/%s.tags.json'%g)['frames']
        best=None
        for f,e in a['frames'].items():
            if (g,f) in used or not e['px'] or (t.get(f,{}).get('class') or {}).get('value')!=cls:continue
            if d and e.get('dir')!=d:continue
            n=len(e['px']);sc=(n>=4)*2+e['conf']+0.1*n
            if best is None or sc>best[0]:best=(sc,f)
        if best:out.append((g,best[1]));used.add((g,best[1]))
    return out
def main(items=None,fname='80_subzones_sample_sheet.png',title='Black colour zone split into sub-zones (auto-detected, step 1)'):
    items=items or pick();S=10;cols=2;W=1000;cw=W//cols;rows=(len(items)+1)//2
    cellh=400;head=70;leg=120
    im=Image.new('RGB',(W,head+rows*cellh+leg),(24,28,36));d=ImageDraw.Draw(im)
    d.text((14,10),title,font=F(21),fill='white')
    d.text((14,40),'Left: clean frame. Right: sub-zones (labels R/L = the player\'s own right/left, not the screen\'s). Hatched = left.',font=F(13),fill=(200,205,215))
    for k,(g,f) in enumerate(items):
        gm=J('frames/%s.frames.json'%g);fr=gm['frames'][f];w,h=fr['w'],fr['h'];px=base64.b64decode(fr['b64'])
        a=J('data/subzones_%s.auto.json'%g)['frames'][f];tg=J('data/%s.tags.json'%g)['frames'][f]
        cls=tg['class']['value'];tr=gm['transparent'];blk=GAME[g][1]
        sc=min(S,(cellh-80)//h,(cw//2-20)//w)
        ox=(k%2)*cw;oy=head+(k//2)*cellh
        d.rectangle([ox+4,oy+2,ox+cw-4,oy+cellh-4],outline=(60,66,80))
        d.text((ox+12,oy+8),'%s frame %s  %s  facing %s'%(GAME[g][0],f,cls,a.get('dir') or '?'),font=F(14),fill='white')
        cc=a['conf'];band='LOW' if cc<0.5 else ('CHECK' if cc<0.7 else 'LIKELY')
        d.text((ox+12,oy+28),'confidence %.2f (%s)'%(cc,band),font=F(13),fill=(255,230,80) if cc<0.5 else (230,235,240))
        lab={}
        for sid,runs in a['px'].items():
            for s,n in runs:
                for i in range(s,s+n):lab[i]=sid
        for pane in (0,1):
            x0=ox+14+pane*(cw//2);y0=oy+52
            for i in range(w*h):
                v=px[i]
                if v==tr:continue
                x,y=i%w,i//w;rect=[x0+x*sc,y0+y*sc,x0+(x+1)*sc-1,y0+(y+1)*sc-1]
                if v==blk:
                    if pane==0:c=(10,10,12)
                    else:
                        sid=lab.get(i)
                        if sid:
                            c=tuple(SCH[sid]['colour'])
                        else:c=(255,255,255)
                else:
                    gr=70+(v*37)%90 if pane==0 else 50+(v*37)%50
                    c=(gr,gr,gr+8) if pane==0 else (gr,gr,gr+6)
                d.rectangle(rect,fill=c)
                if pane==1 and v==blk and lab.get(i,'').endswith('_L'):
                    for t in range(0,sc,3):d.line([rect[0]+t,rect[3],rect[0]+t+0,rect[3]],fill=(0,0,0))
                    d.line([rect[0],rect[3],rect[2],rect[1]],fill=(0,0,0))
        # labels at component centroids
        for sid,runs in a['px'].items():
            cells=[i for s,n in runs for i in range(s,s+n)]
            if not cells:continue
            # split into connected chunks roughly by x gap: label each connected comp
            seen=set(cells);todo=set(cells)
            while todo:
                st=[todo.pop()];comp=[]
                while st:
                    i=st.pop();comp.append(i)
                    for dy in(-1,0,1):
                        for dx in(-1,0,1):
                            j=i+dy*w+dx
                            if j in todo and abs((j%w)-(i%w))<=1:todo.discard(j);st.append(j)
                cx=sum(i%w for i in comp)/len(comp);cy=sum(i//w for i in comp)/len(comp)
                t=SCH[sid]['short'];fnt=F(15)
                px_=ox+14+cw//2+int((cx+.5)*sc);py_=oy+52+int((cy+.5)*sc)
                tw=d.textlength(t,font=fnt)
                d.rectangle([px_-tw/2-3,py_-10,px_+tw/2+3,py_+10],fill=(0,0,0),outline='white')
                d.text((px_-tw/2,py_-9),t,font=fnt,fill='white')
    # legend
    y=head+rows*cellh+8;x=14
    d.text((x,y),'Legend',font=F(14),fill='white')
    x=80
    for sid,s in SCH.items():
        d.rectangle([x,y,x+20,y+20],fill=tuple(s['colour']),outline='white')
        d.text((x+26,y+2),'%s %s'%(s['short'],s['name']),font=F(13),fill='white');x+=int(d.textlength('%s %s'%(s['short'],s['name']),font=F(13)))+46
        if x>W-200:x=80;y+=26
    d.rectangle([14,y+30,34,y+50],fill='white');d.text((40,y+32),'black pixel with no sub-zone',font=F(13),fill='white')
    d.text((300,y+32),'grey = all other colours (not touched)',font=F(13),fill=(200,205,215))
    im=im.crop((0,0,W,y+60));im.save(os.path.join(R,'samples',fname));print(items,im.size)
def goalies():
    out=[]
    for g,n in (('94g',2),('94s',2),('95pc',2)):
        a=J('data/subzones_%s.auto.json'%g);t=J('data/%s.tags.json'%g)['frames'];c=[]
        for f,e in a['frames'].items():
            if (t.get(f,{}).get('class') or {}).get('value')!='goalie':continue
            k=set(e['px']);c.append((len(k&{'mask','pad_R','pad_L','catcher','blocker'})*2+e['conf'],f))
        c.sort(reverse=True);out+=[(g,f) for _,f in c[:n]]
    return out
main()
main(goalies(),'83_subzones_goalie_parts.png','Goalie parts: catching glove, blocker, mask, left/right pad (+ skates, eyes, tape)')
