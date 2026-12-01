"""Propose sub-zones of a palette zone and write them into the tag file as auto tags for review in the tool.

  python scripts/subdivide.py --game 95PC --rule lr --parent 160 --name shoulder_patch
      -> shoulder_patch_L / shoulder_patch_R: the player's own left / right, from the frame's direction tag
  python scripts/subdivide.py --game 95PC --rule top --parent 190,191,165,166,167 --name goalie_mask --frac 0.3 --class goalie
      -> goalie_mask: parent pixels in the top 30% of the sprite's height
  python scripts/subdivide.py --game 94G --rule components --parent 34 --name black_part --min-px 3
      -> black_part_1, _2, ...: one sub-zone per connected piece, biggest first

Never touches a frame's region if a person already edited or accepted it (src 'human' or reviewed true).
Use --dry-run to only print counts. Abdul: commit your tag file first, then ask for a new rule here."""
import os,sys,json,argparse,math,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
from scipy.ndimage import label
TORSO={'94G':[43,44,45,35,36,37],'95PC':list(range(144,192))}
COLS=[[255,255,0],[0,200,255],[255,140,0],[180,120,255],[255,255,255]]
def lr(a,mask,e,game,tr):
    d=e.get('direction') or {}
    if d.get('value') not in DIRS:return {}
    th=math.radians(45*DIRS.index(d['value']));fx,fy=math.sin(th),-math.cos(th);rx,ry=-fy,fx
    t=np.isin(a,TORSO[game]);ys,xs=np.nonzero(t if t.sum()>=4 else a!=tr);cy,cx=ys.mean(),xs.mean()
    lab,n=label(mask,structure=np.ones((3,3)));comps=[]
    for k in range(1,n+1):
        yy,xx=np.nonzero(lab==k);comps.append((((xx.mean()-cx)*rx+(yy.mean()-cy)*ry),lab==k))
    dconf=1.0 if (d.get('src')=='human' or d.get('reviewed')) else min(1.0,d.get('conf',0.5)/0.95)
    out={}
    sides=[('R' if p>0 else 'L') for p,_ in comps]
    if len(comps)>=2 and len(set(sides))==1:   # all on one side: split by order along the right vector
        o=sorted(range(len(comps)),key=lambda i:comps[i][0]);sides=['L' if i in o[:len(o)//2] else 'R' for i in range(len(comps))];same=True
    else:same=False
    for (p,m),s in zip(comps,sides):
        c=min(0.9,0.45+abs(p)/4)*dconf*(0.6 if same else 1.0)*(0.7 if len(comps)==1 else 1.0)
        if s in out:out[s]=(out[s][0]|m,min(out[s][1],c))
        else:out[s]=(m,c)
    return {s:(m,round(c,2),'%s; component offset %.1f px along the player\'s right'%('direction '+d['value'],p)) for s,(m,c) in out.items()}
def top(a,mask,e,game,tr,frac):
    ys,_=np.nonzero(a!=tr);y0,y1=ys.min(),ys.max();cut=y0+(y1-y0+1)*frac
    m=mask.copy();m[int(math.ceil(cut)):]=False
    return {'':(m,0.5,'parent pixels in the top %d%% of the sprite'%(frac*100))} if m.any() else {}
def components(a,mask,e,game,tr,minpx):
    lab,n=label(mask,structure=np.ones((3,3)));cs=sorted([(int((lab==k).sum()),k) for k in range(1,n+1)],reverse=True)
    return {str(i+1):(lab==k,0.5,'connected piece %d (%d px)'%(i+1,s)) for i,(s,k) in enumerate(cs) if s>=minpx}
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game',required=True,choices=list(GAMES));ap.add_argument('--rule',required=True,choices=['lr','top','components'])
    ap.add_argument('--parent',required=True,help='comma list of palette values');ap.add_argument('--name',required=True)
    ap.add_argument('--class',dest='cls',default='player,goalie');ap.add_argument('--frac',type=float,default=0.3);ap.add_argument('--min-px',type=int,default=3)
    ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args();g=GAMES[a.game];tr=g['transparent'];par=[int(x) for x in a.parent.split(',')]
    Tg=load_tags(a.game);F=load_frames(a.game);cls=a.cls.split(',')
    st=collections.Counter();made=set()
    for f,e in Tg['frames'].items():
        if e['class']['value'] not in cls:continue
        A=F[int(f)];mask=np.isin(A,par)
        if not mask.any():continue
        R=e.get('regions',{})
        if any(k.startswith(a.name) and is_human(v) for k,v in R.items()):st['kept (human)']+=1;continue
        if a.rule=='lr':P=lr(A,mask,e,a.game,tr);P={'_'+k:v for k,v in P.items()}
        elif a.rule=='top':P=top(A,mask,e,a.game,tr,a.frac)
        else:P=components(A,mask,e,a.game,tr,a.min_px);P={'_'+k:v for k,v in P.items()}
        for k in [k for k in R if k.startswith(a.name)]:del R[k]
        for suf,(m,c,why) in P.items():
            nm=a.name+suf;made.add(nm);R[nm]={'runs':runs_encode(m),'src':'auto','conf':c,'rule':a.rule,'why':why};st['frames with '+nm]+=1
        if R:e['regions']=R
        st['frames tagged']+=bool(P)
    for i,nm in enumerate(sorted(made)):
        Tg['subzones'].setdefault(nm,{'parent':par,'label':nm.replace('_',' '),'rgb':COLS[i%len(COLS)],'src':'auto','rule':a.rule})
    L=Tg['layers'].setdefault(a.name,{'kind':'region','subzones':[],'help':'auto sub-zones from subdivide.py --rule %s'%a.rule})
    L['subzones']=sorted(set(L.get('subzones',[]))|made);L.pop('status',None)
    print(dict(st))
    if not a.dry_run:save_json(os.path.join(DATA,g['tags']),Tg);print('wrote',g['tags'])
if __name__=='__main__':main()
