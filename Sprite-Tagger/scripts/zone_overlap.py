"""Zone co-occurrence between two games' palette values on census-matched frames (data/frame_matches.json).
Each matched pair is aligned on the frame origins (data/origins_*.json), mirrored when the census says so,
then nudged by up to 3 px to the shift with the most pixels whose fixed zones agree (outline, stick, shadow).
Usage: from zone_overlap import cooc; cooc('94S','94G') -> {(a_value,b_value): pixels}. Read-only."""
import os,json,base64,collections
from common import DATA,ROOT
FR={'94G':'frames/94g.frames.json','93G':'frames/93g.anim.frames.json','94S':'frames/94s.anim.frames.json','95PC':'frames/95pc.frames.json'}
OR={'94G':'origins_94g.json','93G':'origins_93g.json','94S':'origins_94s.json','95PC':'origins_95pc.json'}
def load(g):
    d=json.load(open(os.path.join(ROOT,FR[g])));o=json.load(open(os.path.join(DATA,OR[g])))['origin']
    return {int(k):(v['w'],v['h'],base64.b64decode(v['b64'])) for k,v in d['frames'].items()},d['transparent'],{int(k):v for k,v in o.items()}
def cooc(A,B,anchor=None,maxd=3):
    FA,ta,oa=load(A);FB,tb,ob=load(B);M=json.load(open(os.path.join(DATA,'frame_matches.json')))['games'][A][B]
    C=collections.Counter();used=0
    for f,(g,score,mir) in M.items():
        f=int(f);g=int(g)
        if f not in FA or g not in FB or f not in oa or g not in ob:continue
        aw,ah,ap=FA[f];bw,bh,bp=FB[g];ax,ay=oa[f];bx,by=ob[g]
        pts=[(x-ax,y-ay,ap[y*aw+x]) for y in range(ah) for x in range(aw) if ap[y*aw+x]!=ta]
        if mir:pts=[(-X-1,Y,v) for X,Y,v in pts]
        best=None
        for dx in range(-maxd,maxd+1):
            for dy in range(-maxd,maxd+1):
                hit=0;pairs=[]
                for X,Y,v in pts:
                    xx=X+bx+dx;yy=Y+by+dy
                    if 0<=xx<bw and 0<=yy<bh:
                        u=bp[yy*bw+xx]
                        if u!=tb:
                            pairs.append((v,u));hit+=1+(2 if anchor and anchor.get(v)==u else 0)
                if best is None or hit>best[0]:best=(hit,pairs)
        used+=1
        for p in best[1]:C[p]+=1
    return C,used
