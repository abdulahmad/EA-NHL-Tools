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


def _comps(mask):
    mask = np.asarray(mask, bool)
    lab, n = ndi.label(mask, structure=_N4)
    out = []
    for i in range(1, n + 1):
        comp = lab == i
        ys, xs = np.nonzero(comp)
        if len(xs) == 0:
            continue
        out.append((comp, int(len(xs)), np.array([float(xs.mean()), float(ys.mean())])))
    return out


def matched(sprite_mask, model_mask, min_n=8):
    """Pair each model part with the nearest sprite part.

    A part under min_n pixels is listed and is not scored against a different part.
    Returns ((p95, max, n) or None, note). The note is empty when nothing was listed.
    """
    sc, mc = _comps(sprite_mask), _comps(model_mask)
    dists, listed = [], []
    used_m, used_s, pair = set(), set(), {}
    by_size = sorted(range(len(mc)), key=lambda i: -mc[i][1])
    for i in by_size:
        if not sc:
            break
        cen = mc[i][2]
        choices = [(float(np.linalg.norm(cen - sc[j][2])), j) for j in range(len(sc)) if j not in used_s]
        if not choices:
            break
        _d, j = min(choices)
        used_m.add(i)
        used_s.add(j)
        pair[i] = j

    def _score(scomp, mcomp):
        a, b = outlines(scomp), outlines(mcomp)
        if int(a.sum()) < min_n or int(b.sum()) < min_n:
            return False
        d1, d2 = _one_way(a, b), _one_way(b, a)
        if d1 is None or d2 is None:
            return False
        dists.append(d1)
        dists.append(d2)
        return True

    for i, (comp, n, cen) in enumerate(mc):
        if n < min_n:
            listed.append('model %dpx' % n)
            continue
        if i not in pair:
            # A fragment sitting on a sprite part is not a second part.
            if sc:
                j = int(np.argmin([float(np.linalg.norm(cen - s[2])) for s in sc]))
                if np.any(comp & sc[j][0]):
                    listed.append('model %dpx' % n)
                    continue
                if sc[j][1] >= min_n and _score(sc[j][0], comp):
                    continue
            listed.append('model %dpx' % n)
            continue
        scomp, ns, _ = sc[pair[i]]
        if ns < min_n:
            listed.append('model %dpx sprite %dpx' % (n, ns))
            continue
        if not _score(scomp, comp):
            listed.append('model %dpx sprite %dpx' % (n, ns))
    for j, (scomp, ns, cen) in enumerate(sc):
        if j in used_s:
            continue
        if ns < min_n:
            listed.append('sprite %dpx' % ns)
            continue
        if mc:
            i = int(np.argmin([float(np.linalg.norm(cen - m[2])) for m in mc]))
            if mc[i][1] >= min_n and _score(scomp, mc[i][0]):
                continue
        listed.append('sprite %dpx' % ns)
    note = ', '.join(listed)
    if not dists:
        return None, note
    d = np.concatenate(dists)
    return (float(np.percentile(d, 95)), float(np.max(d)), int(sum(len(x) for x in dists))), note


def deviation(sprite_mask, model_mask):
    """(p95, max, n_boundary) or None. Each model part is matched to its own sprite part."""
    dev, _note = matched(sprite_mask, model_mask)
    return dev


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
