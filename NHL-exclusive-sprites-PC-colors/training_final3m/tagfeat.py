"""final3m: per-pixel Sprite Tagger features (sub-zone parts, part confidence, skeleton reprojection error,
direction/orientation tags) for a Genesis frame. Zeros when the frame has no tagger data."""
import json,numpy as np
import os,sys
from tags_final_loader import TF   # Abdul's tags are final (Sprite-Tagger/scripts/tags_final.py)
from scipy import ndimage as ndi
TD='/workspace/g94-to-pc-zones/v5/final3m/tagdata/'
PARTS=['arm_stripe_L','arm_stripe_R','blocker','catcher','eye_L','eye_R','face','glove_L','glove_R','helmet','mask','mouth','pad_L','pad_R','pant_stripe_L','pant_stripe_R','skate_L','skate_R','skate_blade_L','skate_blade_R','sock_stripe_L','sock_stripe_R','stick_blade','stick_shaft','waist_stripe','yoke_inner','yoke_outer']
DIRS=['N','NE','E','SE','S','SW','W','NW']
ORI=['upright','face_down','face_up','in_between']
LEAK={'arm_stripe_L','arm_stripe_R','pant_stripe_L','pant_stripe_R','sock_stripe_L','sock_stripe_R','waist_stripe','yoke_inner','yoke_outer'}  # Genesis stripes were learned from PC-linked frames: excluded so held-out PC labels cannot leak
DIM=len(PARTS)+1+len(PARTS)+3+8+4
_C={}
def _load(game):
  if game not in _C:
    sz=json.load(open(TD+f'subzones_{game.lower()}.auto.json'))['frames']
    tg=None   # direction / orientation come from tags_final (current Sprite-Tagger data, Abdul's tags final), not the old tagdata copy
    _C[game]=(sz,tg)
  return _C[game]
def tag_feats(g, game, n):
  H,W=g.shape; N=H*W
  X=np.zeros((N,DIM),np.float32)
  if n is None or int(n)<0: return X
  sz,tg=_load(game)
  f=sz.get(str(int(n)))
  if f:
    lab=np.full(N,len(PARTS),int); cf=np.zeros(N,np.float32); er=np.zeros(N,np.float32)
    cp=f.get('conf_parts',{}); se=(f.get('skel') or {}).get('err',{})
    dist=np.full((N,len(PARTS)),40.,np.float32)
    for pi,p in enumerate(PARTS):
      runs=None if p in LEAK else f.get('px',{}).get(p)
      if not runs: continue
      m=np.zeros(N,bool)
      for s,l in runs: m[s:s+l]=True
      if not m.any(): continue
      lab[m]=pi; cf[m]=cp.get(p,0); er[m]=0 if p.startswith('stick') else min(se.get(p,0),20)/20
      dist[:,pi]=np.minimum(ndi.distance_transform_edt(~m.reshape(H,W)).ravel(),40)
    X[np.arange(N),lab]=1; X[:,len(PARTS)+1:len(PARTS)+1+len(PARTS)]=dist/40
    o=len(PARTS)+1+len(PARTS)
    X[:,o]=cf; X[:,o+1]=er; 
  o=len(PARTS)+1+len(PARTS)+3
  d=TF.direction(game,int(n))
  if d in DIRS: X[:,o+DIRS.index(d)]=1
  r=TF.orientation(game,int(n))
  if r in ORI: X[:,o+8+ORI.index(r)]=1
  return X
