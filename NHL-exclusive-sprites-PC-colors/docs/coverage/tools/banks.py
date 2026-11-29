import sys,os,json,struct,numpy as np,pandas as pd
sys.path[:0]=['/workspace/coverage','/workspace/g94-to-pc-zones/v5/final3j/exclusive/fight','/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/tools']
from PIL import Image
import ppv95
from hot import g94,pchot
from build_fight import decode_with_origin
OUT='/workspace/coverage/out/ppv/'; os.makedirs(OUT,exist_ok=True)
H=pchot()
CEN=pd.read_csv('/workspace/preview_v2/platform_unique/v2/frames_matrix.csv',low_memory=False)
def hdr_template(pcframe,w,h,xo,yo):
    ref=H.get(pcframe,H[0])
    return struct.pack('<4sHHhhhh',bytes([0xFB,0,0,0]),w,h,xo,yo,ref['xp'],ref['yp'])
def idx(path): return np.array(Image.open(path)).astype(np.uint8)
def bank(name,items):
    """items: [(tag, array, ox, oy, pc_ref)]"""
    pics=[];tbl=[]
    for tag,a,ox,oy,ref in items:
        h,w=a.shape; hd=hdr_template(ref,w,h,ox,oy)
        pics.append(dict(tag='%04d'%tag,bytes=ppv95.encode_pic(hd,w,h,a.tobytes())))
        tbl.append(dict(bank=name,tag='%04d'%tag,source_frame=tag,w=w,h=h,xoff=ox,yoff=oy,xpos=H.get(ref,H[0])['xp'],ypos=H.get(ref,H[0])['yp'],header_template_pc_frame=ref))
    b=ppv95.build(b'SPIT',pics); open(OUT+name,'wb').write(b)
    P=ppv95.parse(b); ok=True
    for p,(tag,a,ox,oy,ref) in zip(P['pics'],items):
        ok&=(p['tag']=='%04d'%tag and p['w']==a.shape[1] and p['h']==a.shape[0] and np.frombuffer(p['pixels'],np.uint8).reshape(a.shape)==a).all() and p['xoff']==ox and p['yoff']==oy
        ok&=ppv95.encode_pic(p['hdr'],p['w'],p['h'],p['pixels'])==p['raw']
    return tbl,bool(ok)
allt=[];res={}
# 94G: the 129 exclusives in PC zones (committed rendered_final3l_pc_locs/94g)
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
D94=os.path.join(REPO,'rendered_final3l_pc_locs','94g')+'/'
EXC=pd.read_csv(os.path.join(REPO,'exclusive_frames.csv'))
KEEP=list(EXC[EXC.section=='94G only'].frame)  # already sorted, same order as the old 813-frame manifest filter
items=[]
for n in KEEP:
    a=idx(D94+f'idx/g94_{n}_idx.png'); g=g94(n)
    assert a.shape==(g['H'],g['W']),(n,a.shape,g)
    cr=CEN[(CEN.set=='G94')&(CEN.frame==n)].iloc[0]; ref=int(cr.PC_best)-1 if pd.notna(cr.PC_best) else 0
    items.append((n,a,-g['x0'],-g['y0'],ref))
t,ok=bank('X94G.PPV',items); allt+=t; res['X94G.PPV']=(len(items),ok)
# 93G: 36 exclusives (final3l PC-locs set)
D93='/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/rendered_final3l_pc_locs/93g/idx/'
IDS=list(range(353,377))+list(range(633,645))
sp=decode_with_origin('/workspace/roms/nhlpa93retailRevB.bin' if False else '/workspace/NHLPA93Genesis/Extracted/Graphics/Sprites.anim',IDS)
items=[]
for n in IDS:
    a=idx(D93+f'g93_{n}_idx.png'); s=sp[n]; assert a.shape==s['img'].shape,(n,a.shape,s['img'].shape)
    items.append((n,a,-s['x0'],-s['y0'],0))
t,ok=bank('X93G.PPV',items); allt+=t; res['X93G.PPV']=(len(items),ok)
# SNES: 343 in PC zones
ST=pd.read_csv('/workspace/coverage/out/snes/frame_table.csv'); items=[]
for r in ST.itertuples():
    f=r.s94_frame; a=idx(f'/workspace/snes-to-pc/out/all/pc_idx/s94_{f}_pc_idx.png')
    assert a.shape==(r.canvas_h,r.canvas_w),(f,a.shape,r.canvas_h,r.canvas_w)
    items.append((f,a,r.origin_x_in_image,r.origin_y_in_image,0))
t,ok=bank('XSNS.PPV',items); allt+=t; res['XSNS.PPV']=(len(items),ok)
pd.DataFrame(allt).to_csv(OUT+'banks_index.csv',index=False); print(res)
