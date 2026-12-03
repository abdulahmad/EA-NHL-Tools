"""SNES #209 (SPFpump+8, the S-facing fist pump start) is pixel-identical to 94G #209 in the census and has no 95 PC
match, so it was never in the SNES exclusive set. Convert the 94G frame with the same zone step (convert_93, final3l)
the SNES pipeline uses for its Genesis-style arrays. Output: ../out/extra_pc_idx/s94_209_pc_idx.png (+ round trips)."""
import sys,os,json,base64,numpy as np
sys.path.insert(0,'/workspace/geo52/NHL-exclusive-sprites-PC-colors/snes_to_pc/code')
from pcexp import convert_93, spit_rt, png_rt
import eval_and_build as EB
fr=json.load(open('/workspace/geo52/Sprite-Tagger/frames/94g.frames.json'))
base=fr['frame_base']; f=fr['frames'][str(209)]
g=np.frombuffer(base64.b64decode(f['b64']),np.uint8).reshape(f['h'],f['w']).astype(np.int16)
print('94G 209 values',sorted(set(g.ravel().tolist())),'base',base,'transparent',fr['transparent'])
C=convert_93(g).astype(np.int16)
os.makedirs('../out/extra_pc_idx',exist_ok=True)
okp=png_rt(C,'../out/extra_pc_idx/s94_209_pc_idx.png');oks=spit_rt(C)
bad=sorted(set(int(v) for v in np.unique(C) if v!=255 and v not in EB.VALID))
json.dump(dict(frame=209,source='94G #209 (census match to SNES #209), convert_93 final3l',png_rt=bool(okp),spit_rt=bool(oks),invalid=bad),open('../out/extra_pc_idx/s94_209.json','w'),indent=1)
print('rt',okp,oks,'invalid',bad,C.shape)
