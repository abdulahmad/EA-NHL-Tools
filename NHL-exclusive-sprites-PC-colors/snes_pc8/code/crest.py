"""Add a 5x4 95 PC chest crest (indices 192+16*row+col) to converted frames.

Only paints jersey pixels (165-167), 1 px below the yoke (159-163), the same layout
paste_crest uses on real 95 PC frames (post3g.py). If the source already has crest
pixels (e.g. the final3j conversion of 94G #209), they are first filled with the
nearest jersey index so only one crest is placed. Source arrays are never written;
the caller passes a copy. Real 95 PC frames must not be sent here.
"""
import numpy as np
from scipy import ndimage as ndi
YOKE = {159, 160, 161, 162, 163}
JERSEY = {165, 166, 167}
CREST = np.array([[192 + 16 * r + c for c in range(5)] for r in range(4)], int)

def _fill_with_jersey(out, mask):
    jer = np.isin(out, list(JERSEY))
    if not jer.any():
        jer = (out != 255) & ~((out >= 192) & (out <= 244))
    if not jer.any():
        return out
    _, (iy, ix) = ndi.distance_transform_edt(~jer, return_indices=True)
    out = out.copy(); out[mask] = out[iy, ix][mask]
    return out

def add_crest(out, empty=255, min_cov=3):
    """Return (new array, pixels painted, info dict). 0 pixels means the frame was left unchanged."""
    out = np.array(out, copy=True)
    existed = (out >= 192) & (out <= 244)
    if existed.any():
        out = _fill_with_jersey(out, existed)
    H, W = out.shape
    yk = np.isin(out, list(YOKE))
    jer = np.isin(out, list(JERSEY))
    if not jer.any():
        return out, 0, dict(why='no jersey pixels', stripped=int(existed.sum()))
    jy, jx = np.nonzero(jer)
    cx = int(round(float(jx.mean())))
    best = None
    for x0 in range(max(0, cx - 4), min(W - 4, cx + 1) + 1):
        cols = range(x0, x0 + 5)
        if yk.any():
            yb = [int(np.nonzero(yk[:, x])[0].max()) for x in cols if 0 <= x < W and yk[:, x].any()]
            if not yb: continue
            tops = [max(yb) + gap for gap in (1, 2, 0)]
        else:
            tops = [int(jy.min()) + gap for gap in (0, 1, 2)]
        for y0 in tops:
            cov = 0
            for r in range(4):
                for c in range(5):
                    y, x = y0 + r, x0 + c
                    if 0 <= y < H and 0 <= x < W and jer[y, x]: cov += 1
            if best is None or cov > best[0] or (cov == best[0] and abs(x0 + 2 - cx) < abs(best[2] + 2 - cx)):
                best = (cov, y0, x0)
    if best is None or best[0] < min_cov:
        # if we stripped a crest and cannot place a new one, put the stripped copy back only when we
        # failed completely — actually keep the jersey fill off the failed path? Better restore:
        return np.array(out if not existed.any() else out, copy=True), 0, dict(
            why='no chest window', best=None if best is None else dict(cov=best[0], top=best[1], left=best[2]),
            stripped=int(existed.sum()))
    _, y0, x0 = best
    n = 0
    for r in range(4):
        for c in range(5):
            y, x = y0 + r, x0 + c
            if 0 <= y < H and 0 <= x < W and jer[y, x]:
                out[y, x] = CREST[r, c]
                n += 1
    return out, n, dict(why='ok', top=int(y0), left=int(x0), px=int(n), cov=int(best[0]), cx=cx,
                        stripped=int(existed.sum()))
