import sys,pickle,json,numpy as np,pandas as pd,collections
sys.path[:0]=['/workspace/coverage','/workspace/g94-to-pc-zones/work']
from common import A
from hot import g94,pchot
snes=pickle.load(open('/workspace/preview_v2/platform_unique/snes94.pkl','rb'))
d=pd.read_csv('/workspace/preview_v2/platform_unique/v2/frames_matrix.csv',low_memory=False)
S=d[d.set=='S94']
M=S[(S.G94_class=='match')&(S.G94_score>=0.85)&(S.G94_mirror==False)&(S['empty']==False)]
ex=collections.Counter();ey=collections.Counter();n=0
for r in M.itertuples():
    f=r.frame;g=int(r.G94_best)
    s=A['S94'][f]>0;gg=A['G94'][g]>0
    if s.sum()==0 or gg.sum()==0:continue
    best=None
    for dy in range(-8,9):
        for dx in range(-8,9):
            # place s on gg grid shifted by dy,dx
            H,W=gg.shape;m=np.zeros_like(gg)
            ys,xs=np.nonzero(s);ys=ys+dy;xs=xs+dx;k=(ys>=0)&(ys<H)&(xs>=0)&(xs<W);m[ys[k],xs[k]]=True
            iou=(m&gg).sum()/max((m|gg).sum(),1)
            if best is None or iou>best[0]:best=(iou,dy,dx)
    iou,dy,dx=best
    if iou<0.75:continue
    a=np.array(snes[f-1]);y0s,x0s=int(a[:,0].min()),int(a[:,1].min())
    pred=(-y0s+dy,-x0s+dx);gh=g94(g);real=(-gh['y0'],-gh['x0'])
    ey[pred[0]-real[0]]+=1;ex[pred[1]-real[1]]+=1;n+=1
print('pairs',n);print('origin err y',sorted(ey.items()));print('origin err x',sorted(ex.items()))
json.dump(dict(pairs=n,err_y={str(k):v for k,v in ey.items()},err_x={str(k):v for k,v in ex.items()}),open('/workspace/coverage/snes_origin_val.json','w'))
