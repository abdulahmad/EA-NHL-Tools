import sys,pickle,json,numpy as np,pandas as pd,os,struct
sys.path[:0]=['/workspace/snes-to-pc','/workspace/coverage','/workspace/g94-to-pc-zones/v5/backport/out/code']
import s2g
from s2g import *
from pcexp import *
from PIL import Image
import pack as PK
from hot import g94
snes=pickle.load(open('/workspace/preview_v2/platform_unique/snes94.pkl','rb'))
REC={}
_orig=s2g.crop8
def crop8r(o):
    ys,xs=np.nonzero(o);REC['by0']=int(ys.min());REC['bx0']=int(xs.min())
    C=_orig(o); yy,xx=np.nonzero(C); REC['oy']=int(yy.min()); REC['ox']=int(xx.min()); return C
s2g.crop8=crop8r
import s2g as S2
OUTD=sys.argv[1]; os.makedirs(OUTD+'frames',exist_ok=True); os.makedirs(OUTD+'pack',exist_ok=True)
rf=pickle.load(open('/workspace/snes-to-pc/rf_all.pkl','rb'))
L=pd.read_csv('/workspace/snes-to-pc/out/snes_exclusive_list.csv')
ST=dict(zip(*[pd.read_csv('/workspace/snes-to-pc/out/all/manifest.csv')[c] for c in ('frame','status')]))
rows=[];bad=[]
for r in L[L.category!='nonplayer'].itertuples():
    f=int(r.frame); S=A['S94'][f]
    pts=snes[f-1]; a=np.array(pts); y0s,x0s=int(a[:,0].min()),int(a[:,1].min())
    assert S.shape==(a[:,0].max()-y0s+1,a[:,1].max()-x0s+1),f
    B,info=S2.convert(rf,S,r.category=='goalie')
    ref=np.array(Image.open(f'/workspace/snes-to-pc/out/all/genesis_idx/s94_{f}_g94style_idx.png'))
    same=bool(B.shape==ref.shape and (B==ref).all())
    oy=3-y0s-REC['by0']+REC['oy']; ox=3-x0s-REC['bx0']+REC['ox']   # origin inside B (row, col)
    ok,pk=PK.roundtrip(B.astype(int))
    sp=[(x-ox,y-oy,t,p,s) for x,y,t,p,s in pk['sprites']]
    open(OUTD+f'frames/s94_{f}_sprites_org.bin','wb').write(b''.join(struct.pack('>hhHBB',*s) for s in sp))
    open(OUTD+f'pack/s94_{f}_tiles.bin','wb').write(pk['tiles'])
    xs=[s[0] for s in sp]; ys=[s[1] for s in sp]
    rows.append(dict(s94_frame=f,category=r.category,status=ST[f],same_as_committed=same,pack_roundtrip=ok,origin_x_in_image=ox,origin_y_in_image=oy,
       x0=min(xs),y0=min(ys),canvas_w=pk['W'],canvas_h=pk['H'],pieces=len(sp),tiles=pk['ntiles'],palette_line=pk['line'],
       tiles_file=f'pack/s94_{f}_tiles.bin',pieces_file=f'frames/s94_{f}_sprites_org.bin',snes_x0=x0s,snes_y0=y0s))
    if not(same and ok): bad.append(f)
pd.DataFrame(rows).to_csv(OUTD+'frame_table.csv',index=False)
print('frames',len(rows),'bad',bad)
