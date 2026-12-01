"""Flag pixels whose neighbours break the observed adjacency rules (data/adjacency_<game>.json).

  python scripts/validate_adjacency.py --game 94G --class player sprite.png [more.png ...] [--min 1] [--overlay out_dir]
  python scripts/validate_adjacency.py --game 95PC --frames 352-400          (check frames in frames/95pc.frames.json)
  python scripts/validate_adjacency.py --game 94G --class player --mode 8 sprite.png

PNG input must hold raw palette values (mode P or L; 94G may use 32-47 or 0-15 = line 2). A pair is a violation when
it was seen fewer than --min times in the reference sheet (default 1 = never seen). --mode 4 (default) uses 4-neighbour
rules (up/down/left/right, the pairs table). --mode 8 uses 8-neighbour rules (includes diagonals, the pairs8 table).
Existing invocations with no --mode stay on 4-neighbour. --overlay writes a 4x PNG with flagged pixels boxed in yellow."""
import os,sys,json,argparse,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
from PIL import Image,ImageDraw
DIRS4=((0,1,'right'),(1,0,'below'),(0,-1,'left'),(-1,0,'above'))
DIRS8=DIRS4+((1,1,'below-right'),(1,-1,'below-left'),(-1,1,'above-right'),(-1,-1,'above-left'))
def check(a,rules,tr,mn,mode=4):
    bad=[];H,W=a.shape
    dirs=DIRS8 if int(mode)==8 else DIRS4
    for y in range(H):
        for x in range(W):
            v=int(a[y,x])
            if v==tr:continue
            for dy,dx,dn in dirs:
                yy,xx=y+dy,x+dx;u=tr if not(0<=yy<H and 0<=xx<W) else int(a[yy,xx])
                if u==v:continue
                n=rules.get(str(v),{}).get(str(u),0)
                if n<mn:bad.append((x,y,v,u,n,dn))
    return bad
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--game',required=True,choices=list(GAMES));ap.add_argument('--class',dest='cls',default='player')
    ap.add_argument('--min',type=int,default=1);ap.add_argument('--frames');ap.add_argument('--overlay');ap.add_argument('png',nargs='*')
    ap.add_argument('--mode',choices=('4','8'),default='4',help='Neighbourhood: 4 (up/down/left/right, default) or 8 (includes diagonals). Default stays 4 so existing use is unchanged.')
    a=ap.parse_args();tr=GAMES[a.game]['transparent']
    blob=json.load(open(os.path.join(DATA,'adjacency_%s.json'%a.game.lower())))['classes'][a.cls]
    if a.mode=='8':
        R=blob.get('pairs8')
        if not R:
            raise SystemExit('No pairs8 in the adjacency file. Re-run python scripts/adjacency.py.')
    else:
        R=blob['pairs']
    items=[]
    for p in a.png:
        im=np.array(Image.open(p))
        if a.game=='94G' and im.max()<=15:im=np.where(im==0,0,im+32)
        items.append((os.path.basename(p),im))
    if a.frames:
        F=load_frames(a.game);lo,_,hi=a.frames.partition('-');hi=hi or lo
        items+=[('frame %d'%f,F[f]) for f in range(int(lo),int(hi)+1) if f in F]
    total=0
    for name,im in items:
        bad=check(im,R,tr,a.min,a.mode);total+=len(bad)
        print('%s: %d flagged pixel-neighbour pairs'%(name,len(bad)))
        for x,y,v,u,n,dn in bad[:20]:print('   x%d y%d value %d, %s is %s (pair seen %d times)'%(x,y,v,dn,'transparent' if u==tr else u,n))
        if a.overlay and bad:
            os.makedirs(a.overlay,exist_ok=True);z=4;img=Image.fromarray(((im!=tr)*180).astype(np.uint8)).convert('RGB').resize((im.shape[1]*z,im.shape[0]*z),0)
            d=ImageDraw.Draw(img)
            for x,y,*_ in bad:d.rectangle([x*z,y*z,x*z+z-1,y*z+z-1],outline=(255,212,0))
            img.save(os.path.join(a.overlay,name.replace(' ','_')+'_adj.png'))
    print('total',total);sys.exit(1 if total else 0)
if __name__=='__main__':main()
