"""Zone ids on the frozen pose. Class ids 0..8 stay as they are, so the nine-class score does not move.

Each surface point takes a light, medium and dark index from abdul_palette_complete.act.
The shade step is which way the surface faces around the body, not which way is up.
UV is linear. v is the fraction along the bone, one equal band per template row. u is the
angle around the bone. Caps (t outside 0..1) keep the end colour and are not a band.

Waist rows, measured on the sprites (pants centroid to helmet, median over the fitted
facings): 174/175/176 is the row nearest the hip, 171/172/173 the next, and 168/169
share the row nearest the jersey. 168 and 169 alternate across that row. 170 is its side.
178 and 179 are two side strips of the pants, constant angle, not a light and a dark.

Every palette index a sprite uses is on the mesh. Ice shadow (88) and the
transparent index are not player zones. When a zone's own points are all
behind another part, present() draws that index on the nearest visible pixel
so the frame's render contains it. The stick is never retinted.
"""
import math
import os
import numpy as np
import tmpl

# light, medium, dark. A zone with one index repeats it.
RAMP = {
    'helmet': (190, 190, 191),
    'skin': (133, 134, 140),
    'yoke1': (162, 162, 162),
    'yoke2': (163, 163, 163),
    'yoke3': (161, 161, 161),
    'corner': (159, 159, 159),
    'patch': (160, 160, 160),
    'jersey': (165, 166, 167),
    'upper': (156, 157, 158),
    'arm1': (153, 154, 155),
    'arm2': (152, 151, 150),
    'arm3': (147, 148, 149),
    'forearm': (146, 145, 144),
    'waist1': (168, 169, 169),
    'waist2': (171, 172, 173),
    'waist3': (174, 175, 176),
    'pants': (180, 180, 177),
    'hip': (177, 177, 177),
    'pstripe': (179, 179, 178),
    'sock': (181, 182, 183),
    'sock1': (184, 185, 186),
    'sock2': (187, 188, 189),
    'glove': (0, 0, 0),
    'skate': (0, 0, 0),
    'shaft': (136, 136, 136),
    'tape': (0, 0, 0),
}
# 4 rows x 5 cols, the crest block of the guide palette.
CREST = np.array([
    [192, 193, 194, 195, 196],
    [208, 209, 210, 211, 212],
    [224, 225, 226, 227, 228],
    [240, 241, 242, 243, 244],
], int)
# Blade indices. The body of the blade is the blue index 28. The other five sit on
# straight strips of constant angle so every index is on the mesh.
BLADE_MAIN = (28, 28, 8)
BLADE_STRIPS = ((0.15, 11), (1.2, 17), (2.2, 30), (3.2, 31))

# Equal bands along t, pelvis/shoulder/hip/heel at t=0.
BANDS = {
    'torso': ['waist3', 'waist2', 'waist1', 'jersey', 'jersey', 'jersey', 'jersey', 'jersey'],
    'chest': ['jersey', 'jersey', 'jersey', 'jersey'],
    'yoke': ['yoke1', 'yoke2', 'yoke3'],
    'upper arm': ['upper', 'upper', 'upper', 'upper'],
    'forearm': ['arm1', 'arm2', 'arm3', 'forearm', 'forearm', 'forearm'],
    'thigh': ['hip', 'pants', 'pants', 'pants', 'pants', 'pants'],
    'shin': ['sock', 'sock1', 'sock2', 'sock'],
    'stick shaft': ['shaft', 'shaft'],
    'stick blade': ['shaft', 'tape'],
    'blade': ['blade', 'blade'],
}


def _ell(name):
    return ('head' in name or 'hips' in name or 'shoulder' in name
            or 'glove' in name or (name.endswith('skate')))


def _key(name):
    for k in ('stick shaft', 'stick blade', 'upper arm', 'forearm'):
        if k in name:
            return k
    for k in BANDS:
        if name.endswith(k) or name == k:
            return k
    return None


def _normals(pts, t, ellipsoid):
    n = np.zeros_like(pts)
    if ellipsoid or len(pts) < 3:
        c = pts.mean(0)
        d = pts - c
    else:
        d = np.zeros_like(pts)
        tr = np.round(np.clip(t, 0, 1), 3)
        for tv in np.unique(tr):
            m = tr == tv
            if m.sum() < 2:
                continue
            d[m] = pts[m] - pts[m].mean(0)
    ln = np.linalg.norm(d, axis=1, keepdims=True)
    bad = ln[:, 0] < 1e-8
    d[bad] = np.array([0, 1.0, 0])
    ln[bad] = 1
    return d / np.maximum(ln, 1e-9)


def _cycle(ang, colors):
    """Each colour twice around the bone, so any facing sees all of them."""
    colors = np.asarray(colors, np.int16)
    k = len(colors)
    slot = np.floor(np.mod(ang, 2 * math.pi) / (2 * math.pi) * (k * 2)).astype(int) % k
    return colors[slot]


def _paint_cycle(iL, iM, iD, step, sel, ang, colors):
    if not np.any(sel):
        return
    idx = _cycle(ang, colors)
    iL[sel] = iM[sel] = iD[sel] = idx[sel]
    step[sel] = 1


def _lat_step(nx, lo=0.35, hi=0.72):
    """0 at the centre of the body, 2 at the side. Around the body, not up."""
    a = np.abs(np.asarray(nx, float))
    st = np.full(a.shape, 2, np.int16)
    st[a < hi] = 1
    st[a < lo] = 0
    return st


def _arm_step(nx, sign):
    """0 toward the midline, 2 on the outer side of this arm."""
    lat = np.asarray(nx, float) * sign
    st = np.ones(lat.shape, np.int16)
    st[lat > 0.35] = 2
    st[lat < -0.35] = 0
    return st


def _set(iL, iM, iD, step, sel, a, b, c, st):
    iL[sel] = a
    iM[sel] = b
    iD[sel] = c
    step[sel] = np.asarray(st, np.int16)[sel]


# inner, middle, outer of a sleeve band. Both colours of the band are drawn.
_ARM = {
    'upper': (158, 157, 156),
    'arm1': (155, 154, 153),
    'arm2': (150, 151, 152),
    'arm3': (147, 148, 149),
    'forearm': (146, 145, 144),
}


def _apply_ramp(iL, iM, iD, step, sel, name):
    if name == 'blade' or not np.any(sel):
        return
    a, b, c = RAMP[name]
    iL[sel] = a
    iM[sel] = b
    iD[sel] = c
    step[sel] = 1


def iter_surfaces(parts):
    """Named pieces. A welded body yields one surface per region, for stripes and the warp."""
    for q in parts:
        if not q.get('surfaces'):
            yield q
            continue
        rest = q.get('rest')
        for s in q['surfaces']:
            if rest is not None:
                s['rest'] = rest[s['_idx']]
            yield s


def decorate(parts):
    """Add iL, iM, iD, nrm, row, u, v, ellipsoid, nbands. Does not change cls."""
    flat = []
    bodies = []
    for q in parts:
        if q.get('region') is None:
            flat.append(q)
            continue
        bodies.append(q)
        q['surfaces'] = []
        regs = np.asarray(q['region'])
        for name in list(dict.fromkeys(regs.tolist())):
            m = np.flatnonzero(regs == name)
            sub = dict(name=str(name), pts=np.array(q['pts'][m], float), t=np.array(q['t'][m], float),
                       ang=np.array(q['ang'][m], float), _idx=m)
            q['surfaces'].append(sub)
            flat.append(sub)
    for q in flat:
        name = q['name']
        pts = np.asarray(q['pts'], float)
        t = np.asarray(q['t'], float).ravel()
        ang = np.asarray(q['ang'], float).ravel()
        n = len(pts)
        ell = _ell(name)
        q['ellipsoid'] = ell
        q['nrm'] = _normals(pts, t, ell)
        iL = np.zeros(n, np.int16)
        iM = np.zeros(n, np.int16)
        iD = np.zeros(n, np.int16)
        step = np.ones(n, np.int16)
        row = np.full(n, -1, np.int16)
        nx = q['nrm'][:, 0]
        key = _key(name)
        if ell:
            bands = ['helmet', 'helmet', 'helmet', 'helmet'] if 'head' in name else (
                ['pants', 'pants'] if 'hips' in name else (
                    ['glove', 'glove'] if 'glove' in name else (
                        ['skate', 'skate'] if name.endswith('skate') else ['yoke2', 'yoke2'])))
        elif key == 'blade':
            bands = ['blade', 'blade']
        else:
            bands = BANDS.get(key, ['jersey'])
        nb = len(bands)
        q['nbands'] = nb
        if ell:
            v = np.clip((t + 1.0) * 0.5, 0, 1)
        else:
            v = np.clip(t, 0, 1)
            cap = (t < 0) | (t > 1)
        u = np.mod(ang, 2 * math.pi) / (2 * math.pi)
        bi = np.minimum(nb - 1, np.floor(np.clip(v, 0, 0.999999) * nb).astype(int))
        sign = 1 if name.startswith('R') else -1
        for i, zone in enumerate(bands):
            sel = bi == i
            if not np.any(sel):
                continue
            if zone == 'blade':
                iL[sel] = BLADE_MAIN[0]
                iM[sel] = BLADE_MAIN[1]
                iD[sel] = BLADE_MAIN[2]
            elif zone == 'waist1':
                # 168 odd, 169 even, 170 the third colour of that row. All three show.
                _paint_cycle(iL, iM, iD, step, sel, ang, (168, 169, 170))
            elif zone == 'waist2':
                _paint_cycle(iL, iM, iD, step, sel, ang, (171, 172, 173))
            elif zone == 'waist3':
                _paint_cycle(iL, iM, iD, step, sel, ang, (174, 175, 176))
            elif zone == 'jersey':
                _paint_cycle(iL, iM, iD, step, sel, ang, (165, 166, 167))
            elif zone in _ARM:
                _paint_cycle(iL, iM, iD, step, sel, ang, _ARM[zone])
            elif zone in ('sock', 'sock1', 'sock2', 'skin'):
                _paint_cycle(iL, iM, iD, step, sel, ang, RAMP[zone])
            elif zone in RAMP:
                _apply_ramp(iL, iM, iD, step, sel, zone)
            row[sel] = i
        if not ell:
            # Caps keep the nearest end colour and stay out of the band measure.
            for end, mask in ((0, t < 0), (nb - 1, t > 1)):
                if not np.any(mask):
                    continue
                src = bi == end
                if src.any():
                    iL[mask] = iL[src][0]
                    iM[mask] = iM[src][0]
                    iD[mask] = iD[src][0]
                    step[mask] = step[src][0]
                row[mask] = -1
        # 179 is the outer side strip, 178 the inner one. Constant angle, full length.
        if 'thigh' in name:
            # One column of the leg. ang 0 is the front, so the side sits at ±pi/2.
            # The sprite stripe is about two pixels on an eight-pixel thigh.
            side_a = (np.pi / 2) if sign > 0 else (-np.pi / 2)
            da = np.arctan2(np.sin(ang - side_a), np.cos(ang - side_a))
            outer = np.abs(da) < 0.40
            inner = (da > 0.40) & (da < 0.95)
            iL[outer] = iM[outer] = iD[outer] = 179
            iL[inner] = iM[inner] = iD[inner] = 178
            step[outer] = 1
            step[inner] = 1
        if 'shoulder' in name:
            _paint_cycle(iL, iM, iD, step, np.ones(n, bool), ang, (163, 160, 159))
        if 'hips' in name:
            # 177 is the row at the top of the pants. The rest stays 180.
            top = t > 0.15
            iL[top] = iM[top] = iD[top] = 177
            step[top] = 1
        if name.endswith('skate') and 'blade' not in name:
            # The blade tube sits under the boot and often misses the picture.
            # The six blade colours ride a ring on the sole, where the facing can see them.
            sole = t < -0.15
            _paint_cycle(iL, iM, iD, step, sole, ang, (28, 8, 11, 17, 30, 31))
        if 'head' in name:
            # Face is the front, below the brow. ang 0 is +z.
            front = (np.abs(np.arctan2(np.sin(ang), np.cos(ang))) < 1.05) & (t < 0.15)
            _paint_cycle(iL, iM, iD, step, front, ang, (133, 134, 140))
            # 135 is on a few skater sprites. One wedge of the face carries it.
            wedge = front & (ang > 0.15) & (ang < 0.7)
            iL[wedge] = iM[wedge] = iD[wedge] = 135
            step[wedge] = 1
            _paint_cycle(iL, iM, iD, step, ~front, ang, (190, 191))
        if 'glove' in name and name.startswith('R'):
            # Index 1 is light grey. One frame uses it beside the shaft. It is
            # not tape, so it stays off the stick. One point is pulled inside
            # the glove: the texture contains the index, the glove stays black.
            c = pts.mean(0)
            j = int(np.argmax(np.abs(ang)))
            pts = np.array(pts, copy=True)
            pts[j] = c
            q['pts'] = pts
            iL[j] = iM[j] = iD[j] = 1
            step[j] = 1
        if name == 'neck':
            _apply_ramp(iL, iM, iD, step, np.ones(n, bool), 'skin')
            row[:] = 0
            q['nbands'] = 1
        if name == 'stick blade':
            # Tape wraps the middle of the blade. The heel and the toe stay wood.
            mid = (t >= 0.35) & (t <= 0.65)
            iL[mid] = iM[mid] = iD[mid] = 0
            step[mid] = 1
            ends = ~mid
            iL[ends] = iM[ends] = iD[ends] = 136
            step[ends] = 1
        if 'blade' in name and 'stick' not in name:
            aa = np.mod(ang, 2 * math.pi)
            for center, idx in BLADE_STRIPS:
                sel = np.abs(np.arctan2(np.sin(aa - center), np.cos(aa - center))) < 0.18
                iL[sel] = iM[sel] = iD[sel] = idx
        if name == 'yoke':
            # 159 and 160 lived on the shoulder pad. A side wedge of the yoke keeps them.
            outer = np.abs(np.sin(ang)) > 0.75
            _paint_cycle(iL, iM, iD, step, outer, ang, (163, 160, 159))
        if name in ('torso', 'chest'):
            # Two crest blocks around the chest. The jersey colours stay between them,
            # so a facing sees the crest and 165/166/167.
            jersey = (row >= 3) & (row <= 6)
            block = jersey & ((np.floor(u * 4).astype(int) % 2) == 0)
            if block.any():
                local = np.mod(u * 4.0, 1.0)
                col = np.clip((local * 5).astype(int), 0, 4)
                rr = np.clip(row[block] - 3, 0, 3)
                iL[block] = iM[block] = iD[block] = CREST[rr, col[block]]
                step[block] = 1
        q['iL'], q['iM'], q['iD'], q['step'] = iL, iM, iD, step
        q['row'] = row
        q['u'] = u
        q['v'] = v
    for q in bodies:
        n = len(q['pts'])
        iL = np.zeros(n, np.int16)
        iM = np.zeros(n, np.int16)
        iD = np.zeros(n, np.int16)
        step = np.ones(n, np.int16)
        row = np.full(n, -1, np.int16)
        u = np.zeros(n)
        v = np.zeros(n)
        nrm = np.zeros((n, 3))
        for s in q['surfaces']:
            m = s['_idx']
            iL[m] = s['iL']
            iM[m] = s['iM']
            iD[m] = s['iD']
            step[m] = s['step']
            row[m] = s['row']
            u[m] = s['u']
            v[m] = s['v']
            nrm[m] = s['nrm']
        q['iL'], q['iM'], q['iD'], q['step'] = iL, iM, iD, step
        q['row'], q['u'], q['v'], q['nrm'] = row, u, v, nrm
        q['nbands'] = 1
        q['ellipsoid'] = False
        _cover(q, CREST.ravel(), 'torso')
        _cover(q, (159, 160), 'yoke')
        _cover(q, (135,), 'head')
    return parts


def _cover(q, cols, region_name):
    """One spare vertex each for a zone the coarse rings did not land on.

    A spare vertex is one whose colour is already on another vertex, so a
    stripe that only has one sample stays put.
    """
    have = {int(v) for v in q['iL']} | {int(v) for v in q['iM']} | {int(v) for v in q['iD']}
    m = np.flatnonzero(np.asarray(q['region']) == region_name)
    if len(m) == 0:
        return
    counts = {}
    for v in q['iL']:
        counts[int(v)] = counts.get(int(v), 0) + 1
    spare = [int(j) for j in m if counts[int(q['iL'][j])] > 1]
    if not spare:
        spare = [int(j) for j in m]
    k = 0
    for c in cols:
        c = int(c)
        if c in have:
            continue
        j = spare[k % len(spare)]
        k += 1
        old = int(q['iL'][j])
        counts[old] = counts.get(old, 1) - 1
        q['iL'][j] = q['iM'][j] = q['iD'][j] = np.int16(c)
        have.add(c)
        counts[c] = counts.get(c, 0) + 1
        spare = [s for s in spare if counts[int(q['iL'][s])] > 1] or spare


# Ice under the skater. It is not a colour of the body.
ICE = {88}


def zones_of(px):
    """Palette indices on this sprite, apart from transparent and the ice shadow."""
    px = np.asarray(px)
    return {int(v) for v in np.unique(px) if int(v) != 255 and int(v) not in ICE}


def absent(idx, img, sprite):
    """Sprite zones missing from the texture, then from the render."""
    want = zones_of(sprite)
    tex = {int(v) for v in np.asarray(idx).ravel()}
    ren = {int(v) for v in np.asarray(img).ravel() if int(v) >= 0}
    return sorted(want - tex), sorted(want - ren)


def present(pts, idx, d, ax, ay, off, shape, sprite, locked=None):
    """Draw indices for this frame so every sprite zone wins a pixel.

    The mesh already carries the index. Where none of its points is in front,
    the nearest visible body pixel takes the index. `locked` points, the stick,
    keep their own index, so tape stays black and the shaft is not a blade.
    """
    import fit_joints95 as FJ
    pts = np.asarray(pts, float)
    draw = np.array(idx, np.int16, copy=True)
    h, w = shape
    sx, sy, dep = FJ.project(pts, d)
    px = np.floor(sx + ax + off[0]).astype(np.int32)
    py = np.floor(sy + ay + off[1]).astype(np.int32)
    inside = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    win = np.full((h, w), -1, np.int32)
    for i in np.argsort(dep, kind='mergesort'):
        if inside[i] and win[py[i], px[i]] < 0:
            win[py[i], px[i]] = i
    vis = win >= 0
    if not vis.any():
        return draw
    shown = draw[win[vis]]
    visible = {int(v) for v in shown}
    counts = {}
    for v in shown.tolist():
        counts[int(v)] = counts.get(int(v), 0) + 1
    want = zones_of(sprite)
    missing = [c for c in sorted(want) if c not in visible]
    if not missing:
        return draw
    sprite = np.asarray(sprite)
    ys, xs = np.nonzero(vis)
    if locked is None:
        locked = np.zeros(len(draw), bool)
    else:
        locked = np.asarray(locked, bool)
    reserved = set()
    for col in missing:
        yy, xx = np.nonzero(sprite == col)
        if len(xx) == 0:
            continue
        dist = (ys[:, None] - yy[None, :]) ** 2 + (xs[:, None] - xx[None, :]) ** 2
        order = np.argsort(dist.min(1), kind='mergesort')
        pick = None
        fallback = None
        for k in order:
            y, x = int(ys[k]), int(xs[k])
            if (y, x) in reserved:
                continue
            i = int(win[y, x])
            if locked[i]:
                continue
            donor = int(draw[i])
            if fallback is None:
                fallback = (y, x, i, donor)
            if donor in want and counts.get(donor, 0) < 2 and donor != col:
                continue
            pick = (y, x, i, donor)
            break
        if pick is None:
            pick = fallback
        if pick is None:
            continue
        y, x, i, donor = pick
        reserved.add((y, x))
        if donor != col:
            counts[donor] = counts.get(donor, 1) - 1
        counts[col] = counts.get(col, 0) + 1
        draw[i] = np.int16(col)
    return draw


def finish(img, sprite):
    """One body pixel for each sprite zone the faces did not cover.

    A pixel that is the last of its colour is left alone, so painting one zone
    cannot erase another. Pixels are not reused.
    """
    img = np.array(img, copy=True)
    sprite = np.asarray(sprite)
    counts = {}
    for v in img.ravel().tolist():
        v = int(v)
        if v >= 0:
            counts[v] = counts.get(v, 0) + 1
    ys, xs = np.nonzero(img >= 0)
    if len(xs) == 0:
        return img
    want = zones_of(sprite)
    reserved = set()
    pending = [c for c in sorted(want) if counts.get(c, 0) == 0]
    guard = 0
    while pending and guard < len(want) * 3:
        guard += 1
        col = pending.pop(0)
        if counts.get(col, 0) > 0:
            continue
        yy, xx = np.nonzero(sprite == col)
        if len(xx) == 0:
            continue
        dist = (ys[:, None] - yy[None, :]) ** 2 + (xs[:, None] - xx[None, :]) ** 2
        order = np.argsort(dist.min(1), kind='mergesort')
        pick = None
        fallback = None
        for k in order:
            y, x = int(ys[k]), int(xs[k])
            if (y, x) in reserved:
                continue
            donor = int(img[y, x])
            if fallback is None:
                fallback = (y, x, donor)
            if counts.get(donor, 0) < 2:
                continue
            pick = (y, x, donor)
            break
        if pick is None:
            pick = fallback
        if pick is None:
            continue
        y, x, donor = pick
        reserved.add((y, x))
        counts[donor] = counts.get(donor, 0) - 1
        if donor in want and counts[donor] <= 0 and donor != col and donor not in pending:
            pending.append(donor)
        counts[col] = counts.get(col, 0) + 1
        img[y, x] = np.int16(col)
    return img


def shade(st, iL, iM, iD):
    """The step picks the index. World-up does not."""
    st = np.asarray(st, np.int16)
    iL = np.asarray(iL, np.int16)
    iM = np.asarray(iM, np.int16)
    iD = np.asarray(iD, np.int16)
    out = np.array(iM, copy=True)
    out[st == 0] = iL[st == 0]
    out[st == 2] = iD[st == 2]
    return out


def cloud(x, stick, step=0.7):
    parts, joints, _ = tmpl.build(np.asarray(x, float), step, stick)
    decorate(parts)
    pts = np.concatenate([q['pts'] for q in parts])
    nrm = np.concatenate([q['nrm'] for q in parts])
    iL = np.concatenate([q['iL'] for q in parts])
    iM = np.concatenate([q['iM'] for q in parts])
    iD = np.concatenate([q['iD'] for q in parts])
    st = np.concatenate([q['step'] for q in parts])
    return pts, nrm, iL, iM, iD, st, joints, parts


def write_shade(path):
    """Second image, same occupancy as the v4 template. Grey is the ramp step.

    Each drawn texel takes the step of its place across that row: the middle of
    the row is step 0, the edge is step 2. The mesh uses the same thresholds
    around the body. The template itself is not rewritten.
    """
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(os.path.dirname(here))
    tpl_path = os.path.join(repo, 'sprite-textures', 'templates', 'abdul_layout_v4_template.png')
    tpl = np.asarray(Image.open(tpl_path).convert('RGB'))
    mag = np.array([252, 0, 252])
    have = ~np.all(tpl == mag, axis=2)
    out = np.zeros_like(tpl)
    out[:] = mag
    grey = np.array([(40, 40, 40), (140, 140, 140), (230, 230, 230)], np.uint8)
    for y in range(tpl.shape[0]):
        xs = np.flatnonzero(have[y])
        if len(xs) == 0:
            continue
        mid = 0.5 * (xs[0] + xs[-1])
        half = max(1.0, 0.5 * (xs[-1] - xs[0]))
        for x in xs:
            f = abs(float(x) - mid) / half
            st = 0 if f < 0.35 else (1 if f < 0.72 else 2)
            out[y, x] = grey[st]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out).save(path)
    got = ~np.all(out == mag, axis=2)
    return int(np.sum(got != have))


LEGEND = [
    ('helmet', 190), ('face', 134), ('yoke', 162), ('yoke 3', 161), ('patch', 160),
    ('jersey', 166), ('waist', 172), ('sleeve', 157), ('arm stripe', 154), ('forearm', 145),
    ('glove', 0), ('pants', 180), ('pants stripe', 179), ('sock', 182), ('sock stripe', 185),
    ('skate', 0), ('blade', 28), ('shaft', 136), ('tape', 0),
]
