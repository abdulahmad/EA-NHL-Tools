"""Hotspot/frame-table data for the 520 PC->94G backport frames.
Origin rule (measured, see hotspot_validation.json): a 95 PC picture's (xoff,yoff) is the pixel position of the player's origin inside the
picture, and 94G's piece coordinates are relative to that same origin, so piece x = tile_x*8 - xoff, y = tile_y*8 - yoff."""
import sys,struct,json,numpy as np,pandas as pd
sys.path[:0]=['/workspace/coverage','/workspace/g94-to-pc-zones/v5/backport/out/code']
from PIL import Image
from hot import pchot
import pack as PK
BK='/workspace/g94-to-pc-zones/v5/backport/out/'
OUT=sys.argv[1]
import os; os.makedirs(OUT,exist_ok=True)
H=pchot()
m=pd.read_csv(BK+'manifest.csv')
def decode_org(sprites_org,tiles):
    """ROM-style decode: pieces relative to origin; returns (img on bbox of pieces, x0, y0)."""
    sp=[struct.unpack('>hhHBB',sprites_org[i:i+8]) for i in range(0,len(sprites_org),8)]
    x0=min(s[0] for s in sp); y0=min(s[1] for s in sp)
    W=max(s[0]+PK.DIM[s[4]&15][0]*8 for s in sp)-x0; Hh=max(s[1]+PK.DIM[s[4]&15][1]*8 for s in sp)-y0
    pk=dict(tiles=tiles,sprites=[(x-x0,y-y0,t,p,s) for x,y,t,p,s in sp],W=W,H=Hh)
    return PK.unpack(pk),x0,y0
rows=[];bad=[]
for r in m.itertuples():
    n=r.pc_frame; h=H[n]
    idx=np.array(Image.open(BK+f'idx/pc_{n}_g94idx.png')).astype(int)
    ok,pk=PK.roundtrip(idx)
    sp_org=[(x-h['xo'],y-h['yo'],t,p,s) for x,y,t,p,s in pk['sprites']]
    b=b''.join(struct.pack('>hhHBB',*s) for s in sp_org)
    open(OUT+f'pc_{n}_sprites_org.bin','wb').write(b)
    img,x0,y0=decode_org(b,pk['tiles'])
    # compare to the idx PNG padded to tile grid, cropped to the used-piece bbox
    full=np.zeros((pk['H'],pk['W']),int); full[:idx.shape[0],:idx.shape[1]]=idx
    ox=x0+h['xo']; oy=y0+h['yo']   # bbox position inside the picture
    ref=full[oy:oy+img.shape[0],ox:ox+img.shape[1]]
    same=bool(ref.shape==img.shape and (ref==img).all() and (full>0).sum()==(img>0).sum())
    if not(ok and same): bad.append(n)
    rows.append(dict(pc_frame=n,census_key=r.census_key,kind=r.kind,x0=x0,y0=y0,w=img.shape[1],h=img.shape[0],origin_x_in_image=-x0,origin_y_in_image=-y0,
        pc_xoff=h['xo'],pc_yoff=h['yo'],pieces=len(sp_org),tiles=pk['ntiles'],palette_line=r.palette_line,tiles_file=f'pack/pc_{n}_tiles.bin',pieces_file=f'frames/pc_{n}_sprites_org.bin',decode_ok=ok and same))
pd.DataFrame(rows).to_csv(OUT+'../frame_table.csv',index=False)
print('frames',len(rows),'bad',bad[:10],len(bad))
