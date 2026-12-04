"""Zone ids on the frozen pose. Class ids 0..8 stay as they are, so the nine-class score does not move.

Each surface point takes a light, medium and dark index from abdul_palette_complete.act.
The shade is the up-component of the tube normal: a face toward the ice is the dark index.
UV is linear. v is the fraction along the bone, one equal band per template row. u is the
angle around the bone. Caps (t outside 0..1) keep the end colour and are not a band.
"""
import math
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
    'pstripe': (179, 179, 178),
    'sock': (181, 182, 183),
    'sock1': (184, 185, 186),
    'sock2': (187, 188, 189),
    'glove': (0, 0, 0),
    'skate': (0, 0, 0),
    'shaft': (136, 136, 136),
    'tape': (1, 1, 1),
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
    'thigh': ['pants', 'pants', 'pants', 'pants', 'pants', 'pants'],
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


def _apply_ramp(iL, iM, iD, sel, name):
    if name == 'blade':
        return
    a, b, c = RAMP[name]
    iL[sel] = a
    iM[sel] = b
    iD[sel] = c


def decorate(parts):
    """Add iL, iM, iD, nrm, row, u, v, ellipsoid, nbands. Does not change cls."""
    for q in parts:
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
        row = np.full(n, -1, np.int16)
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
        for i, zone in enumerate(bands):
            sel = bi == i
            if zone == 'blade':
                iL[sel] = BLADE_MAIN[0]
                iM[sel] = BLADE_MAIN[1]
                iD[sel] = BLADE_MAIN[2]
            elif zone in RAMP:
                _apply_ramp(iL, iM, iD, sel, zone)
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
                row[mask] = -1
        # Outer pants stripe: a constant angle, the side away from the midline.
        if 'thigh' in name:
            sign = 1 if name.startswith('R') else -1
            stripe = q['nrm'][:, 0] * sign > 0.65
            _apply_ramp(iL, iM, iD, stripe, 'pstripe')
        if 'shoulder' in name:
            sign = 1 if name.startswith('R') else -1
            outer = q['nrm'][:, 0] * sign > 0.35
            inner = q['nrm'][:, 0] * sign < -0.25
            _apply_ramp(iL, iM, iD, ~outer & ~inner, 'yoke2')
            _apply_ramp(iL, iM, iD, outer, 'patch')
            _apply_ramp(iL, iM, iD, inner, 'corner')
        if 'head' in name:
            # Face is the front, below the brow. ang 0 is +z.
            front = (np.abs(np.arctan2(np.sin(ang), np.cos(ang))) < 1.05) & (t < 0.15)
            _apply_ramp(iL, iM, iD, front, 'skin')
            _apply_ramp(iL, iM, iD, ~front, 'helmet')
        if name == 'neck':
            _apply_ramp(iL, iM, iD, np.ones(n, bool), 'skin')
            row[:] = 0
            q['nbands'] = 1
        if 'blade' in name and 'stick' not in name:
            aa = np.mod(ang, 2 * math.pi)
            for center, idx in BLADE_STRIPS:
                sel = np.abs(np.arctan2(np.sin(aa - center), np.cos(aa - center))) < 0.18
                iL[sel] = iM[sel] = iD[sel] = idx
        if name == 'torso':
            front = (row >= 3) & (row <= 6) & (q['nrm'][:, 2] > 0.45) & (np.abs(pts[:, 0]) < 3.2)
            if front.any():
                cr = np.clip(row[front] - 3, 0, 3)
                cx = np.clip(((pts[front, 0] + 3.2) / 6.4 * 5).astype(int), 0, 4)
                iL[front] = iM[front] = iD[front] = CREST[cr, cx]
        q['iL'], q['iM'], q['iD'] = iL, iM, iD
        q['row'] = row
        q['u'] = u
        q['v'] = v
    return parts


def shade(ny, iL, iM, iD):
    """Up-facing is light, ice-facing is dark, the rest is the medium index."""
    ny = np.asarray(ny, float)
    out = np.array(iM, np.int16, copy=True)
    out[ny > 0.35] = np.asarray(iL, np.int16)[ny > 0.35]
    out[ny < -0.35] = np.asarray(iD, np.int16)[ny < -0.35]
    return out


def cloud(x, stick, step=0.7):
    parts, joints, _ = tmpl.build(np.asarray(x, float), step, stick)
    decorate(parts)
    pts = np.concatenate([q['pts'] for q in parts])
    nrm = np.concatenate([q['nrm'] for q in parts])
    iL = np.concatenate([q['iL'] for q in parts])
    iM = np.concatenate([q['iM'] for q in parts])
    iD = np.concatenate([q['iD'] for q in parts])
    return pts, nrm, iL, iM, iD, joints, parts


LEGEND = [
    ('helmet', 190), ('face', 134), ('yoke', 162), ('yoke 3', 161), ('patch', 160),
    ('jersey', 166), ('waist', 172), ('sleeve', 157), ('arm stripe', 154), ('forearm', 145),
    ('glove', 0), ('pants', 180), ('pants stripe', 179), ('sock', 182), ('sock stripe', 185),
    ('skate', 0), ('blade', 28), ('shaft', 136), ('tape', 1),
]
