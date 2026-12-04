"""Per-zone boundary distance. The acceptance number for the tilt fit.

Both ways: each sprite boundary pixel to the nearest model boundary pixel, and
the reverse. A component under 8 pixels is not a boundary. A zone with fewer
than 8 boundary pixels is listed and is not a pass or a fail.
"""
import numpy as np
from scipy import ndimage as ndi

_N4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], int)


def outlines(mask):
    """Outer outline of each 4-connected component of at least 8 pixels."""
    mask = np.asarray(mask, bool)
    out = np.zeros(mask.shape, bool)
    if not mask.any():
        return out
    lab, n = ndi.label(mask, structure=_N4)
    for i in range(1, n + 1):
        comp = lab == i
        if int(comp.sum()) < 8:
            continue
        filled = ndi.binary_fill_holes(comp)
        edge = filled & ~ndi.binary_erosion(filled, structure=_N4)
        out |= edge & mask
    return out


def _one_way(src, dst):
    if not src.any() or not dst.any():
        return None
    return ndi.distance_transform_edt(~dst)[src]


def deviation(sprite_mask, model_mask):
    """(p95, max, n_boundary) or None when either outline has fewer than 8 pixels."""
    a, b = outlines(sprite_mask), outlines(model_mask)
    if int(a.sum()) < 8 or int(b.sum()) < 8:
        return None
    d1, d2 = _one_way(a, b), _one_way(b, a)
    if d1 is None or d2 is None:
        return None
    d = np.concatenate([d1, d2])
    return float(np.percentile(d, 95)), float(np.max(d)), int(a.sum() + b.sum())


def _keep(mask, min_n=8):
    lab, n = ndi.label(mask, structure=_N4)
    out = np.zeros(mask.shape, bool)
    for i in range(1, n + 1):
        comp = lab == i
        if int(comp.sum()) >= min_n:
            out |= comp
    return out


def shade_edges(img, group):
    """Pixels of a ramp whose 4-neighbour is a different index of the same ramp.

    The edge itself is the boundary, so it is not eroded. A run under 8 pixels
    is dropped.
    """
    img = np.asarray(img)
    group = [int(i) for i in group]
    m = np.isin(img, group)
    edges = np.zeros(img.shape, bool)
    for dy, dx in ((0, 1), (1, 0)):
        sh = np.roll(np.roll(img, dy, 0), dx, 1)
        sm = np.roll(np.roll(m, dy, 0), dx, 1)
        hit = m & sm & (img != sh)
        if dy:
            hit[-1, :] = False
        else:
            hit[:, -1] = False
        edges |= hit
    return _keep(edges)
