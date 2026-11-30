"""Box men (crowd frames) through the final3l per-colour model (convert_93, as snes_to_pc does for Genesis-style frames)."""
import sys,json,numpy as np
T='/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/training_final3l'
sys.path[:0]=[T,'/workspace/g94-to-pc-zones/v5/final3l/work','/workspace/g94-to-pc-zones/v5/final3j/work','/workspace/g94-to-pc-zones/v5/final3j/exclusive/fight','/workspace/g94-to-pc-zones/v5/final3c/work','/workspace/g94-to-pc-zones/v4/work']
from anim import decode
from eval_and_build import convert_93, init_valid, VALID
init_valid()
S=decode('/workspace/NHL94Genesis/Extracted/NHL94/Graphics/Crowd.anim',[0x1d,0x3c])
for k,s in S.items():
  g=s['img'].astype(np.int16); g=np.where(g>=48,g-16,g)
  out=np.asarray(convert_93(g.astype(np.uint8))).astype(np.int16)
  np.save(f'boxman_{k:02x}_auto.npy',out)
  print(hex(k)); print('\n'.join(' '.join('%3d'%v if v!=255 else '  .' for v in row) for row in out))
  print('invalid',sorted(set(np.unique(out))-VALID-{255}))
json.dump(sorted(int(v) for v in VALID),open('valid.json','w'))
