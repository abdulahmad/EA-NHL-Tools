import sys,struct,pickle,numpy as np,pandas as pd
sys.path[:0]=['/workspace/g94-to-pc-zones/work']
from common import A,PR
sys.path.insert(0,'/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/tools'); import ppv95
ROM=open('/workspace/NHL94Genesis/nhl94retail.bin','rb').read()
B=ROM[0x5DE7A:]
DIM=[(1,1),(1,2),(1,3),(1,4),(2,1),(2,2),(2,3),(2,4),(3,1),(3,2),(3,3),(3,4),(4,1),(4,2),(4,3),(4,4)]
def g94(n):
    b=B; L=struct.unpack('>I',b[4:8])[0]; ft=L
    if struct.unpack('>H',b[ft:ft+2])[0]==0: ft+=2
    i=n-1
    o=struct.unpack('>H',b[ft+2*i:ft+2*i+2])[0]+L; o2=struct.unpack('>H',b[ft+2*i+2:ft+2*i+4])[0]+L
    sp=[struct.unpack('>hhHBB',b[o+8*k:o+8*k+8]) for k in range((o2-o)//8)]
    if not sp: return None
    x0=min(s[0] for s in sp); y0=min(s[1] for s in sp)
    W=max(s[0]+DIM[s[4]&15][0]*8 for s in sp)-x0; H=max(s[1]+DIM[s[4]&15][1]*8 for s in sp)-y0
    return dict(x0=x0,y0=y0,W=W,H=H,np=len(sp))
def pchot():
    import glob,os
    out={}
    for f in sorted(glob.glob('/workspace/nhl95iso/iso/*.PPV')):
        nm=os.path.basename(f)
        import re
        if not re.match(r'^(\d{3}_\d{3}|\d{8})\.PPV$',nm): continue
        P=ppv95.parse(open(f,'rb').read())
        for p in P['pics']:
            out[int(p['tag'])]=dict(w=p['w'],h=p['h'],xo=p['xoff'],yo=p['yoff'],xp=p['xpos'],yp=p['ypos'])
    return out
if __name__=='__main__':
    H=pchot(); print(len(H)); print(H[0],H[100],H[600])
    chk=0
    for n in [1,2,100,300]:
        g=g94(n); a=A['G94'][n]; print(n,g,a.shape)
