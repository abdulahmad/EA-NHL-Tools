"""Hard crest rule (3 Dec 2026): Abdul's direction tags are final. On a frame Abdul tagged as facing away (N, NE, NW) and not lying face_up, the crest pixels (95 PC indices 192-244) are replaced with the surrounding jersey zone.
The away set is measured, not assumed: validate_crest_rule.py (95 PC, Abdul's tags) found 0 crest pixels on 40 human-tagged N / NE / NW
player frames and 1 to 3 % on E / SE / S / SW / W. Auto / table / model directions are NOT used for the hard rule (validate_crest_rule.py: 30 auto-away 95 PC frames carry 410 real crest pixels). Frames without a human direction keep the model's crest (paste_crest in run3g).
Only pixels the model produced are touched: never call this on Abdul's hand-painted frames."""
import os,sys
import numpy as np
from scipy import ndimage as ndi
from tags_final_loader import TF   # Abdul's tags are final (Sprite-Tagger/scripts/tags_final.py)
CREST=(192,244)
# lying face_up (on the back) can show the crest at any facing; 94G 303 NW/face_up is the held-out example (19 real 95 PC crest px).
UPRIGHT_OR_FALLING=('upright','in_between',None)

def applies(game, n):
    """True only when Abdul tagged the direction as away AND the frame is not lying face_up."""
    t=TF.final(game,n,'direction')
    if not (t['human'] and t['value'] in TF.AWAY_DIRS): return False
    o=TF.orientation(game,n)
    return o != 'face_up'
def crest_mask(out):
  return (out>=CREST[0])&(out<=CREST[1])
def jersey_fill(out, mask, jersey_mask):
  """value of the nearest jersey pixel for every pixel of mask (falls back to the nearest opaque non-crest pixel)"""
  if not jersey_mask.any(): jersey_mask=(out!=255)&~crest_mask(out)
  if not jersey_mask.any(): return None
  _,(iy,ix)=ndi.distance_transform_edt(~jersey_mask,return_indices=True)
  return out[iy,ix]
def strip_crest(out, game, n, famof=None):
  """(new out, crest pixels replaced). out: 2-D palette indices, 255 = transparent."""
  if not applies(game,n): return out,0
  m=crest_mask(out)
  if not m.any(): return out,0
  jm=(famof(out)=='jersey')&~m if famof is not None else (out!=255)&~m
  fill=jersey_fill(out,m,jm)
  if fill is None: return out,0
  res=out.copy(); res[m]=fill[m]
  return res,int(m.sum())
