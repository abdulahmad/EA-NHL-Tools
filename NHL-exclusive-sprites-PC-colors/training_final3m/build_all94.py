#!/usr/bin/env python3
"""All non-empty 94G frames in 95 PC zone indices (PC arm/sock locations).
skaters: final3m hybrid (same code path as build_sister_sets.py, FORCE_ARM='P', FORCE_SOCK='P').
goalies: the final3j goalie conversion (goalies stay on J, as in the sister sets).
Every index PNG must SPIT + PNG/SH round-trip and use valid 95 PC indices."""
import sys,os,json,csv
import numpy as np
sys.path[:0]=['/workspace/g94-to-pc-zones/v5/final3m/work']
import build_sister_sets as B
from eval_and_build import _build_with_kpred, init_valid, J3
import armmodels, socks3i
DEST='/workspace/g94-to-pc-zones/v5/final3m/all94_pc_zones/'
init_valid()
R={r['g94']:r for r in json.load(open(J3+'final3j_frames.json'))}
ns=sorted(R)
UNC=set(__import__('pandas').read_csv('/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/exclusive_frames.csv').query("section=='uncertain'").frame)
recs=[]
armmodels.FORCE_ARM[0]='P'; socks3i.FORCE_SOCK[0]='P'
try:
  for i,n in enumerate(ns):
    kind=R[n]['kind']
    try:
      if kind=='goalie': out=np.load(J3+f'npy/g94_{n}_pcidx.npy').astype(np.int16); src='J-goalie'
      else:
        out=np.asarray(_build_with_kpred(n)[0]).astype(np.int16); src='final3m-hybrid'
      np.save(DEST+f'npy/g94_{n}_pcidx.npy',out)
      okp,oks,bad=B.write_idx_preview(out,DEST+f'idx/g94_{n}_idx.png',DEST+f'preview_bos_h/g94_{n}_bos_h.png' if n in UNC else '/tmp/_p.png')
      recs.append(dict(g94=n,kind=kind,source=src,uncertain_set=n in UNC,spit=oks,png=okp,invalid=','.join(map(str,bad)),opaque=int((out!=255).sum())))
    except Exception as e:
      recs.append(dict(g94=n,kind=kind,source='ERR '+repr(e)[:100],uncertain_set=n in UNC,spit=False,png=False,invalid='',opaque=0))
    if i%50==0: print(i,len(ns),flush=True)
finally:
  armmodels.FORCE_ARM[0]=None; socks3i.FORCE_SOCK[0]=None
import pandas as pd
pd.DataFrame(recs).to_csv(DEST+'manifest.csv',index=False)
df=pd.DataFrame(recs); print('total',len(df),'spit',df.spit.sum(),'png',df.png.sum(),'invalid',(df.invalid!='').sum(),'err',df.source.str.startswith('ERR').sum())
