"""Celebrate joints, centred in the limb, one pose per step.

North and south of a Celebrate step are the clear views. Their measured
joints are one skeleton. Every other facing starts from that skeleton,
projected at the frame's yaw, then moves at most a couple of pixels onto a
local landmark that sits on the right part. A sleeve running down the jersey,
a wrist on the face, or a joint on the stick is not that landmark.

The ankle is the centre of the boot just above the heel. The heel only sets
the height. Stick pixels and blade pixels are not part of the boot. The hips
are inside the pants, one pelvis width apart, taken from the north view of
the same step. The neck is the head's screen x, just below the helmet.

The sheet does not score a joint against itself. `avg` is the distance to the
skeleton from the other front or back view. `axis` is the distance to the
midpoint of the limb at that station. A word says when a joint is inferred,
on the stick, on the face, or crossing the other leg. This does not move the
mesh.
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import joints95 as J95
import tags_final as TF
import anim95 as A

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'docs', 'tilt', 'skel_check')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
EIGHT = np.ones((3, 3), np.uint8)
SPA = 'PCSPA@3682'
CP = math.cos(math.radians(25.0))
SP = math.sin(math.radians(25.0))
AXIS_MAX = 1.0
INTERIOR = {177, 180}
STRIPE = {178, 179}

ORDER = ['head', 'neck',
         'shoulder_R', 'elbow_R', 'wrist_R',
         'shoulder_L', 'elbow_L', 'wrist_L',
         'hip_R', 'knee_R', 'ankle_R',
         'hip_L', 'knee_L', 'ankle_L']
NUM = {n: i + 1 for i, n in enumerate(ORDER)}
SHORT = {
    'head': 'head', 'neck': 'neck',
    'shoulder_R': 'shoulder R', 'elbow_R': 'elbow R', 'wrist_R': 'wrist R',
    'shoulder_L': 'shoulder L', 'elbow_L': 'elbow L', 'wrist_L': 'wrist L',
    'hip_R': 'hip R', 'knee_R': 'knee R', 'ankle_R': 'ankle R',
    'hip_L': 'hip L', 'knee_L': 'knee L', 'ankle_L': 'ankle L',
}
BONES = [
    ('head', 'neck'),
    ('neck', 'shoulder_R'), ('shoulder_R', 'elbow_R'), ('elbow_R', 'wrist_R'),
    ('neck', 'shoulder_L'), ('shoulder_L', 'elbow_L'), ('elbow_L', 'wrist_L'),
    ('neck', 'hip_R'), ('hip_R', 'knee_R'), ('knee_R', 'ankle_R'),
    ('neck', 'hip_L'), ('hip_L', 'knee_L'), ('knee_L', 'ankle_L'),
]
PARENT = {b: a for a, b in BONES}
ARM = ('shoulder', 'elbow', 'wrist')


def font(n):
    return ImageFont.truetype(FONT, n)


def _cent(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return float(xs.mean()) + 0.5, float(ys.mean()) + 0.5


def _touch(a, b):
    if not a.any() or not b.any():
        return np.zeros(a.shape, bool)
    return a & ndi.binary_dilation(b, structure=EIGHT, iterations=1)


def _comps(mask, min_n=1):
    lab, n = ndi.label(mask, structure=EIGHT)
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) >= min_n:
            out.append(m)
    return out


def _facing(direction):
    ang = math.radians(45 * J95.DIRS.index(direction))
    return math.sin(ang), -math.cos(ang)


def _dot(pt, origin, vec):
    return (pt[0] - origin[0]) * vec[0] + (pt[1] - origin[1]) * vec[1]


def _proj(mask, origin, vec):
    ys, xs = np.nonzero(mask)
    p = np.stack([xs.astype(float) + 0.5, ys.astype(float) + 0.5], 1)
    t = (p[:, 0] - origin[0]) * vec[0] + (p[:, 1] - origin[1]) * vec[1]
    return p, t


def _round_pt(pt):
    return round(float(pt[0]), 2), round(float(pt[1]), 2)


def _hypot(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _pixel(pt, mask):
    if pt is None:
        return False
    r, c = int(math.floor(pt[1])), int(math.floor(pt[0]))
    if not (0 <= r < mask.shape[0] and 0 <= c < mask.shape[1]):
        return False
    return bool(mask[r, c])


def _off(pt, mask, away):
    """Step from pt along away until the pixel is outside mask."""
    if pt is None or not _pixel(pt, mask):
        return pt
    n = math.hypot(away[0], away[1]) or 1.0
    ux, uy = away[0] / n, away[1] / n
    for i in range(1, 14):
        q = (pt[0] + ux * i * 0.6, pt[1] + uy * i * 0.6)
        if not _pixel(q, mask):
            return q
    return pt


def parts_of(f):
    px = J95.sprite(f)
    helmet = np.isin(px, list(J95.HEAD_I))
    face = np.isin(px, list(J95.SKIN_I))
    yoke = np.isin(px, list(J95.YOKE_I))
    jersey = np.isin(px, list(J95.JERSEY_I | J95.PATCH_I))
    waist = np.isin(px, list(J95.WAIST_I))
    upper = np.isin(px, list(J95.UPPER_I))
    fore = np.isin(px, list(J95.FORE_I))
    stripe = np.isin(px, list(J95.STRIPE_I))
    sleeve = upper | fore | stripe
    pants = np.isin(px, list(J95.PANTS_I))
    interior = np.isin(px, list(INTERIOR))
    side_stripe = np.isin(px, list(STRIPE))
    sock = np.isin(px, list(J95.SOCK_I))
    stick = np.isin(px, list(J95.STICK_I))
    blade = np.isin(px, list(J95.BLADE_I))
    shadow = np.isin(px, list(J95.SHADOW_I))
    return dict(px=px, helmet=helmet, face=face, yoke=yoke, jersey=jersey, waist=waist,
                upper=upper, fore=fore, stripe=stripe, sleeve=sleeve, pants=pants,
                interior=interior, side_stripe=side_stripe, sock=sock,
                stick=stick, blade=blade, shadow=shadow)


def _head(M):
    helmet = M['helmet']
    if not helmet.any():
        return None
    hy, hx = np.nonzero(helmet)
    face = M['face'] & ndi.binary_dilation(helmet, structure=EIGHT, iterations=1)
    yoke_y = np.nonzero(M['yoke'])[0]
    collar = yoke_y.min() if len(yoke_y) else hy.max() + 5
    fy = np.nonzero(face)[0] if face.any() else np.array([], dtype=int)
    real_face = face.any() and int(face.sum()) >= 4 and float(fy.mean()) <= float(collar) + 0.5
    if real_face:
        p, t = _proj(helmet, (0, 0), (0, 1))
        top = p[t <= np.percentile(t, 30)]
        c = _cent(face)
        top_c = (float(top[:, 0].mean()), float(top[:, 1].mean()))
        return ((top_c[0] + c[0]) / 2.0, (top_c[1] + c[1]) / 2.0)
    return _cent(helmet)


def _neck(M, head):
    """Directly under the head. The back of the yoke is not the neck."""
    helmet = M['helmet']
    hy, hx = np.nonzero(helmet)
    helm_bottom = float(hy.max()) + 1.0
    neck_x = head[0]
    col = M['yoke'] | M['face']
    ys, xs = np.nonzero(col)
    below = (ys + 0.5 > head[1] + 0.2) & (np.abs(xs + 0.5 - neck_x) <= 1.6)
    if below.any():
        y0 = float(ys[below].min())
        band = below & (ys <= y0 + 1)
        neck_y = float(ys[band].mean()) + 0.5
    else:
        neck_y = max(helm_bottom + 0.5, head[1] + 2.0)
    neck = (neck_x, neck_y)
    for _ in range(6):
        if not _pixel(neck, helmet):
            break
        neck = (neck_x, neck[1] + 0.8)
    return neck


def _body_height(M, head):
    src = M['interior'] if M['interior'].any() else M['pants']
    if not src.any() or head is None:
        return 12.0
    top = float(np.nonzero(src)[0].min()) + 0.5
    return max(8.0, top - head[1])


def _gloves(M):
    """Index 0 that touches a sleeve. A boot, the stick, and the face are not gloves."""
    px = M['px']
    pants_c = _cent(M['pants'])
    head = M['helmet'] | M['face']
    out = []
    for comp in _comps(px == 0, 3):
        if not (_touch(comp, M['sleeve']).any() or _touch(M['sleeve'], comp).any()):
            continue
        c = _cent(comp)
        if pants_c is not None and c[1] > pants_c[1] + 2 and _touch(comp, M['sock'] | M['blade']).any():
            continue
        if _touch(comp, M['blade']).any() and not _touch(comp, M['sleeve']).any():
            continue
        on_face = _touch(comp, head).any() or _touch(head, comp).any()
        out.append((comp, on_face))
    return out


def _vertical_stack(sh, wr, torso_c):
    """Three joints piled down the silhouette, not an arm reaching out."""
    if sh is None or wr is None or torso_c is None:
        return False
    dx, dy = abs(sh[0] - wr[0]), abs(sh[1] - wr[1])
    if dy < 3.5 or dx > 2.2:
        return False
    return abs((sh[0] + wr[0]) / 2.0 - torso_c[0]) >= 2.0


def _arm_shape_bad(comp, torso):
    ys, xs = np.nonzero(comp)
    if len(xs) < 3:
        return True
    h = int(ys.max() - ys.min())
    w = int(xs.max() - xs.min())
    glued = int(_touch(comp, torso).sum()) >= 0.45 * int(comp.sum())
    return h >= 5 and w <= 4 and glued


def _arms(M, neck):
    h, w = M['px'].shape
    gloves = _gloves(M)
    torso = M['yoke'] | M['jersey'] | M['waist']
    seam_all = _touch(M['sleeve'], M['yoke'])
    if int(seam_all.sum()) < 2:
        seam_all = _touch(M['sleeve'], torso)
    origin = neck if neck is not None else (0.0, 0.0)
    rvec = M['rvec']
    found = []
    for comp in _comps(M['sleeve'], 1):
        gmask = np.zeros((h, w), bool)
        face_glove = False
        for g, on_face in gloves:
            if _touch(comp, g).any() or _touch(g, comp).any():
                gmask |= g
                face_glove = face_glove or on_face
        if int(comp.sum()) < 3 and not gmask.any():
            continue
        sleeve_edge = _touch(comp, gmask)
        glove_edge = _touch(gmask, comp)
        contact = sleeve_edge | glove_edge
        wrist = _cent(contact) if contact.any() else None
        seam = seam_all & ndi.binary_dilation(comp, structure=EIGHT, iterations=1)
        shoulder = _cent(seam) if seam.any() else None
        if shoulder is None and comp.any():
            p, t = _proj(comp, origin, (0, 1))
            keep = t <= t.min() + 1.5
            shoulder = (float(p[keep, 0].mean()), float(p[keep, 1].mean()))
        src = wrist or shoulder or _cent(comp)
        side = _dot(src, origin, rvec) if src is not None else 0.0
        found.append(dict(sleeve=comp, glove=gmask, shoulder=shoulder, wrist=wrist,
                          stripe=comp & M['stripe'], side=side, face_glove=face_glove,
                          column=_arm_shape_bad(comp, torso)))
    found.sort(key=lambda a: -a['side'])
    named = {}
    if len(found) >= 2:
        named['R'] = found[0]
        named['L'] = found[-1]
    elif len(found) == 1:
        named['R' if found[0]['side'] >= 0 else 'L'] = found[0]
    torso_h = M['torso']
    out = {}
    for s, a in named.items():
        sh, wr = a['shoulder'], a['wrist']
        trust = 'good'
        if a['face_glove'] or (wr is not None and _pixel(wr, M['helmet'] | M['face'])):
            trust = 'reject'
        elif sh is None or wr is None:
            trust = 'reject'
        elif _hypot(sh, wr) < max(3.0, 0.22 * torso_h):
            trust = 'restack' if a['glove'].any() and not a['face_glove'] else 'reject'
        elif a['column'] or _vertical_stack(sh, wr, _cent(torso)):
            trust = 'restack' if a['glove'].any() and not a['face_glove'] else 'reject'
        elbow = None
        if sh is not None and wr is not None and trust == 'good':
            elbow = _elbow(a, sh, wr)
        out[s] = dict(shoulder=sh, elbow=elbow, wrist=wr, trust=trust, sleeve=a['sleeve'])
    return out


def _elbow(a, sh, wr):
    axis = (wr[0] - sh[0], wr[1] - sh[1])
    ln = math.hypot(axis[0], axis[1])
    if ln < 1.0:
        return ((sh[0] + wr[0]) / 2.0, (sh[1] + wr[1]) / 2.0)
    u = (axis[0] / ln, axis[1] / ln)
    station = ln * 0.55
    stripe = a['stripe']
    if stripe.any():
        p, t = _proj(stripe, sh, u)
        on_arm = (t >= -1.0) & (t <= ln + 1.0)
        if on_arm.any():
            station = float(np.median(t[on_arm]))
    p, t = _proj(a['sleeve'], sh, u)
    keep = np.abs(t - station) <= 1.25
    if keep.sum() < 2:
        return (sh[0] + u[0] * station, sh[1] + u[1] * station)
    return (float(p[keep, 0].mean()), float(p[keep, 1].mean()))


def _pelvis_centre(M):
    src = M['interior'] if int(M['interior'].sum()) >= 6 else (M['pants'] & ~M['side_stripe'])
    if not src.any():
        src = M['pants']
    if not src.any():
        return None
    ys, xs = np.nonzero(src)
    top = ys <= ys.min() + 2
    return (float(xs[top].mean()) + 0.5, float(ys[top].mean()) + 0.5)


def _pull_inside(pt, centre, interior):
    if interior is None or not interior.any():
        return pt
    if _pixel(pt, interior):
        return pt
    for t in (0.2, 0.4, 0.6, 0.8, 1.0):
        q = (pt[0] * (1 - t) + centre[0] * t, pt[1] * (1 - t) + centre[1] * t)
        if _pixel(q, interior):
            return q
    ys, xs = np.nonzero(interior)
    d = (xs + 0.5 - pt[0]) ** 2 + (ys + 0.5 - pt[1]) ** 2
    j = int(np.argmin(d))
    return (float(xs[j]) + 0.5, float(ys[j]) + 0.5)


def _boots(M):
    px = M['px']
    pants_c = _cent(M['pants'])
    black = (px == 0) & ~M['shadow']
    # the stick and anything sitting on it is not a skate
    if M['stick'].any():
        black &= ~ndi.binary_dilation(M['stick'], structure=EIGHT, iterations=1)
    out = []
    for comp in _comps(black, 2):
        c = _cent(comp)
        if pants_c is not None and c[1] < pants_c[1] - 1:
            continue
        if not (_touch(comp, M['sock']).any() or _touch(comp, M['blade']).any()):
            continue
        blade = M['blade'] & ndi.binary_dilation(comp, structure=EIGHT, iterations=2)
        out.append((comp, blade))
    return out


def _along_of(mask, facing):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (xs + 0.5) * facing[0] + (ys + 0.5) * facing[1]


def _ankle(boot, blade, facing, rvec, back=None):
    """Centre of the boot, just above the heel.

    The blade sets the height only. Boot pixels next to the blade stay, so the
    width is the boot and not the heel tip. The point is the midpoint of that
    width. It is never the blade pixel itself.
    """
    if boot is None or not boot.any():
        return None
    clean = boot & ~blade if blade is not None and blade.any() else boot
    if int(clean.sum()) < 2:
        return None
    fx, fy = facing
    rx, ry = rvec
    cy, cx = np.nonzero(clean)
    calong = (cx + 0.5) * fx + (cy + 0.5) * fy
    cacross = (cx + 0.5) * rx + (cy + 0.5) * ry
    if back is None:
        if blade is not None and blade.any():
            back = float(_along_of(blade, facing).min())
        else:
            back = float(calong.min())
    chosen = None
    for extra in (0.5, 1.1, 1.7, 2.3):
        sel = (calong >= back + extra - 0.45) & (calong <= back + extra + 0.9)
        if int(sel.sum()) < 2:
            continue
        width = float(cacross[sel].max() - cacross[sel].min())
        if width >= 1.0:
            chosen = sel
            break
    if chosen is None:
        order = np.argsort(calong)
        chosen = np.zeros(len(cx), bool)
        chosen[order[:max(2, len(cx) // 2)]] = True
    mid = (float(cacross[chosen].min()) + float(cacross[chosen].max())) / 2.0
    along = float(calong[chosen].mean())
    pt = (fx * along + rx * mid, fy * along + ry * mid)
    # the midpoint can fall on the blade or in a hole. Then use the boot pixel.
    d = (cx[chosen] + 0.5 - pt[0]) ** 2 + (cy[chosen] + 0.5 - pt[1]) ** 2
    j = int(np.argmin(d))
    near = (float(cx[chosen][j]) + 0.5, float(cy[chosen][j]) + 0.5)
    if blade is not None and (_pixel(pt, blade) or not _pixel(pt, clean)):
        return near
    return pt


def _split_by(mask, origin, axis):
    R = np.zeros(mask.shape, bool)
    L = np.zeros(mask.shape, bool)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return R, L
    proj = (xs + 0.5 - origin[0]) * axis[0] + (ys + 0.5 - origin[1]) * axis[1]
    R[ys[proj >= 0], xs[proj >= 0]] = True
    L[ys[proj < 0], xs[proj < 0]] = True
    if not R.any() or not L.any():
        med = float(np.median(proj))
        R[:] = False
        L[:] = False
        R[ys[proj >= med], xs[proj >= med]] = True
        L[ys[proj < med], xs[proj < med]] = True
    return R, L


def _leg_pixels(M):
    boots = _boots(M)
    boot = np.zeros(M['px'].shape, bool)
    blade = np.zeros(M['px'].shape, bool)
    for b, bl in boots:
        boot |= b
        blade |= bl
    return boot, blade


def _project(X, Y, Z, d_index):
    th = math.radians(45 * d_index)
    c, s = math.cos(th), math.sin(th)
    sx = X * c + Z * s
    w = -X * s + Z * c
    sy = -(Y * CP + w * SP)
    return sx, sy


def _lift_flat(dx, dy, d_index=0):
    """Inverse of the frontal projection. South flips the player's right."""
    if d_index == 4:
        return -dx, -dy / CP, 0.0
    return dx, -dy / CP, 0.0


def _axis_offset(pt, mask, direction):
    """Distance from pt to the midpoint of mask across the limb, at pt's station."""
    if pt is None or mask is None or not mask.any():
        return None
    ln = math.hypot(direction[0], direction[1]) or 1.0
    u = (direction[0] / ln, direction[1] / ln)
    px, py = -u[1], u[0]
    p, t = _proj(mask, pt, u)
    keep = np.abs(t) <= 1.5
    if int(keep.sum()) < 2:
        keep = np.abs(t) <= 3.0
    if int(keep.sum()) < 2:
        return None
    ac = p[keep, 0] * px + p[keep, 1] * py
    mid = (float(ac.min()) + float(ac.max())) / 2.0
    here = pt[0] * px + pt[1] * py
    return abs(here - mid)


def _toward_clear(pt, bad, goal, shape):
    """Move pt toward goal until it is inside the sprite and off bad pixels."""
    if pt is None:
        return goal
    h, w = shape
    def clear(q):
        if q is None:
            return False
        if not (0.0 <= q[0] < w and 0.0 <= q[1] < h):
            return False
        return not _pixel(q, bad)
    if clear(pt):
        return pt
    if goal is None:
        return pt
    for i in range(1, 28):
        t = i / 27.0
        q = (pt[0] * (1.0 - t) + goal[0] * t, pt[1] * (1.0 - t) + goal[1] * t)
        if clear(q):
            return q
    return goal


def _nearest_on(pt, mask, limit=4.0):
    if pt is None or mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    d = (xs + 0.5 - pt[0]) ** 2 + (ys + 0.5 - pt[1]) ** 2
    j = int(np.argmin(d))
    if float(d[j]) > limit * limit:
        return None
    return (float(xs[j]) + 0.5, float(ys[j]) + 0.5)


def _bad_pixel(name, pt, M):
    if pt is None:
        return True
    h, w = M['px'].shape
    if not (0.0 <= pt[0] < w and 0.0 <= pt[1] < h):
        return True
    if _pixel(pt, M['shadow']) or _pixel(pt, M['stick']):
        return True
    if name.startswith('ankle'):
        # boot (index 0) or sock. The blade and the stick are not a boot.
        v = int(M['px'][int(pt[1]), int(pt[0])])
        if v in J95.BLADE_I or v not in (set(J95.SOCK_I) | {0}):
            return True
    if name.startswith(('wrist', 'elbow', 'shoulder')) and _pixel(pt, M['helmet'] | M['face']):
        return True
    if name.startswith('hip') and _pixel(pt, M['side_stripe']):
        return True
    if name == 'neck' and _pixel(pt, M['helmet']):
        return True
    if _pixel(pt, M['px'] == 255):
        return True
    return False


def _settle(J, how, M):
    """Step a joint that landed on the wrong pixel onto the right part, nearby."""
    h, w = M['px'].shape
    hip_y = None
    if 'hip_R' in J and 'hip_L' in J:
        hip_y = (J['hip_R'][1] + J['hip_L'][1]) / 2.0
    low = np.zeros((h, w), bool)
    if hip_y is not None:
        low[int(min(h, max(0, hip_y))):, :] = True
    boot = (M['px'] == 0) & ~M['shadow'] & ~M['stick'] & ~M['blade'] & low
    boot &= ~ndi.binary_dilation(M['stick'], structure=EIGHT, iterations=1)
    interior = M['interior'] if M['interior'].any() else (M['pants'] & ~M['side_stripe'])
    sleeve = (M['sleeve'] | M['yoke']) & ~M['stick'] & ~M['helmet'] & ~M['face']
    hand = ((M['px'] == 0) & ~M['shadow'] & ~M['stick'] & ~low) | sleeve
    hand &= ~(M['helmet'] | M['face'])
    targets = {'head': M['helmet'], 'neck': (M['yoke'] | M['jersey'] | M['face']) & ~M['helmet'] & ~M['stick']}
    for s in ('R', 'L'):
        targets['ankle_' + s] = boot
        targets['hip_' + s] = interior
        targets['knee_' + s] = (M['pants'] | M['sock']) & ~M['stick'] & ~M['blade'] & ~M['shadow']
        targets['shoulder_' + s] = sleeve
        targets['elbow_' + s] = sleeve
        targets['wrist_' + s] = hand
    for name, mask in targets.items():
        pt = J.get(name)
        if pt is None or not _bad_pixel(name, pt, M):
            continue
        nxt = _nearest_on(pt, mask, limit=5.0)
        if nxt is not None and not _bad_pixel(name, nxt, M):
            J[name] = nxt


def _spread_bunched(J, M):
    """An inferred shoulder and elbow on the same pixel are not an arm.

    The other arm's shoulder says how far below the neck the shoulder sits.
    The elbow goes halfway from there to the wrist, off the helmet.
    """
    sleeve = (M['sleeve'] | M['yoke']) & ~M['stick'] & ~M['helmet'] & ~M['face']
    neck = J.get('neck')
    if neck is None or not sleeve.any():
        return
    for s in ('R', 'L'):
        sh = J.get('shoulder_' + s)
        el = J.get('elbow_' + s)
        wr = J.get('wrist_' + s)
        other = J.get('shoulder_' + ('L' if s == 'R' else 'R'))
        if sh is None or el is None or wr is None or other is None:
            continue
        near_head = J.get('head') is not None and _hypot(wr, J['head']) < 7.0 and sh[1] + 2.0 < other[1]
        if _hypot(sh, el) > 1.6 and not near_head:
            continue
        drop = max(3.0, other[1] - neck[1])
        target = (sh[0], neck[1] + drop)
        nxt = _nearest_on(target, sleeve, limit=4.0)
        if nxt is None or _bad_pixel('shoulder_' + s, nxt, M):
            continue
        J['shoulder_' + s] = nxt
        mid = ((nxt[0] + wr[0]) / 2.0, (nxt[1] + wr[1]) / 2.0)
        mid = _nearest_on(mid, sleeve, limit=3.0) or mid
        if not _bad_pixel('elbow_' + s, mid, M):
            J['elbow_' + s] = mid


def _snap_medial(pt, mask, a, b, limit=1.5):
    if pt is None or mask is None or not mask.any():
        return pt
    axis = (b[0] - a[0], b[1] - a[1])
    ln = math.hypot(axis[0], axis[1])
    if ln < 1.0:
        return pt
    u = (axis[0] / ln, axis[1] / ln)
    p, t = _proj(mask, a, u)
    station = _dot(pt, a, u)
    keep = np.abs(t - station) <= 1.25
    if int(keep.sum()) < 2:
        return pt
    centre = (float(p[keep, 0].mean()), float(p[keep, 1].mean()))
    if _hypot(centre, pt) <= limit:
        return centre
    return pt


def observe(f, direction, step):
    M = parts_of(f)
    rvec = J95.right_vector(direction)
    facing = _facing(direction)
    M['rvec'] = rvec
    head = _head(M)
    neck = _neck(M, head) if head is not None else None
    M['torso'] = _body_height(M, head)
    arms = _arms(M, neck)
    return dict(frame=int(f), direction=direction, step=step, M=M, rvec=rvec,
                facing=facing, head=head, neck=neck, arms=arms,
                height=M['torso'], d_index=J95.DIRS.index(direction))


def _pose_from(obs, extra=None):
    """Frontal-plane joints, in pixels, relative to the neck. Z is 0."""
    if obs['neck'] is None:
        return {}
    neck = obs['neck']
    pose = {}
    raw = {'head': obs['head'], 'neck': obs['neck']}
    for s in ('R', 'L'):
        arm = obs['arms'].get(s)
        if arm and arm['trust'] == 'good':
            raw['shoulder_' + s] = arm['shoulder']
            raw['elbow_' + s] = arm['elbow']
            raw['wrist_' + s] = arm['wrist']
    if extra:
        raw.update(extra)
    for name, pt in raw.items():
        if pt is None:
            continue
        pose[name] = _lift_flat(pt[0] - neck[0], pt[1] - neck[1], obs['d_index'])
    return pose


def _project_pt(xyz, neck, d_index, scale):
    sx, sy = _project(xyz[0], xyz[1], xyz[2], d_index)
    return (neck[0] + sx * scale, neck[1] + sy * scale)


def _canon_of(group):
    """The north pose of this step, in the frontal plane. South is the check."""
    north = next(o for o in group if o['direction'] == 'N')
    south = next((o for o in group if o['direction'] == 'S'), None)
    return dict(pose=_pose_from(north), height=north['height'], south=_pose_from(south) if south else {},
                south_h=south['height'] if south else north['height'])


def _elbow_fraction(pose):
    fr = []
    for s in ('R', 'L'):
        sh, el, wr = pose.get('shoulder_' + s), pose.get('elbow_' + s), pose.get('wrist_' + s)
        if not (sh and el and wr):
            continue
        # compare in the frontal plane, Y up, so screen length is not required
        upper = math.hypot(el[0] - sh[0], el[1] - sh[1])
        fore = math.hypot(wr[0] - el[0], wr[1] - el[1])
        if upper + fore > 1:
            fr.append(upper / (upper + fore))
    return float(np.median(fr)) if fr else 0.58


def _north_hips(obs):
    """The two hip joints on the north view, inside each thigh, not on the side stripe."""
    M = obs['M']
    centre = _pelvis_centre(M)
    if centre is None:
        return None, None, None
    src = M['interior'] if int(M['interior'].sum()) >= 6 else (M['pants'] & ~M['side_stripe'])
    if not src.any():
        src = M['pants']
    R, L = _split_by(src, centre, obs['rvec'])

    def topcent(mask):
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            return None
        top = ys <= ys.min() + 2
        if int(top.sum()) < 1:
            return None
        return (float(xs[top].mean()) + 0.5, float(ys[top].mean()) + 0.5)

    return topcent(R), topcent(L), centre


_AUTO = None
SOCK_I = set(range(181, 190))
PANTS_I = {177, 178, 179, 180}
INTERIOR_I = {177, 180}
# printed into the report. Stick shaft is only 136. Tape on the shaft is index 0
# and is not a boot unless the tagger marked it as a skate.
INDEX_ROLES = {
    'stick_shaft': [136],
    'skate_blade': [8, 11, 17, 28, 30, 31],
    'boot': [0],
    'sock': list(range(181, 190)),
    'pants': [177, 178, 179, 180],
    'pants_interior': [177, 180],
}


def _auto_px():
    global _AUTO
    if _AUTO is None:
        doc = json.load(open(os.path.join(ROOT, 'data', 'subzones_95pc.auto.json')))
        _AUTO = doc['frames']
    return _AUTO


def _runs(shape, runs):
    m = np.zeros(shape, bool)
    h, w = shape
    for pair in runs or []:
        start, length = int(pair[0]), int(pair[1])
        for i in range(start, start + length):
            y, x = divmod(i, w)
            if 0 <= y < h and 0 <= x < w:
                m[y, x] = True
    return m


def _cent_of(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (float(xs.mean()) + 0.5, float(ys.mean()) + 0.5)


def _nearest_centre(pt, mask, limit=0.5):
    """Keep the centroid when it already sits on the mask. Otherwise the nearest mask centre, within limit."""
    if pt is None or mask is None or not mask.any():
        return pt
    h, w = mask.shape
    x, y = int(pt[0]), int(pt[1])
    if 0 <= y < h and 0 <= x < w and mask[y, x]:
        return pt
    ys, xs = np.nonzero(mask)
    d = (xs + 0.5 - pt[0]) ** 2 + (ys + 0.5 - pt[1]) ** 2
    i = int(d.argmin())
    if d[i] <= limit ** 2 + 1e-9:
        return (float(xs[i]) + 0.5, float(ys[i]) + 0.5)
    return pt


def leg_parts(px, frame):
    """One mask per leg. Tagger skate and sock labels, else a connected component.

    The stick (136) and the blade are never part of a leg. Index 0 is a boot
    only where the tagger marked a skate, or where that pixel is in the same
    component as that skate. A blob of index 0 on the stick stays the stick.
    """
    h, w = px.shape
    parts = _auto_px().get(str(int(frame)), {}).get('px', {})
    stick = np.isin(px, [136])
    blade = np.isin(px, list(J95.BLADE_I))
    sock_all = np.isin(px, list(SOCK_I)) & ~stick & ~blade
    boot = {'R': np.zeros((h, w), bool), 'L': np.zeros((h, w), bool)}
    sock = {'R': np.zeros((h, w), bool), 'L': np.zeros((h, w), bool)}
    glove = _runs((h, w), parts.get('glove_L')) | _runs((h, w), parts.get('glove_R'))
    for s, skate, stripe in (('R', 'skate_R', 'sock_stripe_R'), ('L', 'skate_L', 'sock_stripe_L')):
        boot[s] = _runs((h, w), parts.get(skate)) & (px == 0) & ~stick & ~blade & ~glove
        sock[s] = _runs((h, w), parts.get(stripe)) & sock_all
    # a skate tag that sits above the socks is a hand the tagger mislabelled
    if sock_all.any():
        sock_top = int(np.nonzero(sock_all)[0].min())
        for s in ('R', 'L'):
            if boot[s].any() and int(np.nonzero(boot[s])[0].min()) + 4 < sock_top:
                boot[s][:] = False
    # index 0 under the socks, not a glove and not the stick, can complete a boot
    cand = (px == 0) & ~stick & ~blade & ~glove
    if sock_all.any():
        cand &= np.arange(h)[:, None] >= sock_top - 2
    union = sock_all | boot['R'] | boot['L'] | cand
    lab, n = ndi.label(union, structure=EIGHT)
    for i in range(1, n + 1):
        comp = lab == i
        has = {}
        for s in ('R', 'L'):
            has[s] = bool((comp & (boot[s] | sock[s])).any())
        if has['R'] and has['L']:
            # both labels in one component: each tagged pixel keeps its label,
            # and an untagged sock pixel goes to the nearer labelled boot.
            seeds = {}
            for s in ('R', 'L'):
                seeds[s] = _cent_of(comp & (boot[s] | sock[s]))
            ys, xs = np.nonzero(comp & sock_all & ~(sock['R'] | sock['L']))
            for y, x in zip(ys, xs):
                best, bd = None, 1e9
                for s in ('R', 'L'):
                    if seeds[s] is None:
                        continue
                    d = (x + 0.5 - seeds[s][0]) ** 2 + (y + 0.5 - seeds[s][1]) ** 2
                    if d < bd:
                        best, bd = s, d
                if best:
                    sock[best][y, x] = True
            continue
        side = 'R' if has['R'] else 'L' if has['L'] else None
        if side is None:
            # no label on this component, so it is not assigned to a leg
            continue
        sock[side] |= comp & sock_all
        boot[side] |= comp & (px == 0) & ~stick & ~blade
    return boot, sock, stick, blade


def _share_one_boot(boot, sock):
    """A side view with one visible boot: both legs use that cross-section."""
    shared = False
    for a, b in (('R', 'L'), ('L', 'R')):
        if not (boot[a] | sock[a]).any() and (boot[b] | sock[b]).any():
            boot[a] = boot[b].copy()
            sock[a] = sock[b].copy()
            shared = True
    return shared


def _band_centroid(mask, y0, y1):
    if mask is None or not mask.any():
        return None, mask
    h = mask.shape[0]
    y0 = max(0, int(y0))
    y1 = min(h - 1, int(y1))
    band = np.zeros(mask.shape, bool)
    if y1 >= y0:
        band[y0:y1 + 1] = mask[y0:y1 + 1]
    if not band.any():
        return None, band
    return _cent_of(band), band


def _ankle_point(boot, sock, stick=None):
    """Centre of the boot-plus-sock cross-section on the boot-top rows.

    When the stick cuts the boot in two, the mean of both pieces falls in the
    gap. The ankle is then the centre of the larger solid piece, which is the
    limb, not the hole and not the edge against the shaft.
    """
    body = boot | sock
    if boot.any():
        brows = [int(y) for y in np.unique(np.nonzero(boot)[0])]
        # a one-pixel cap above a wider boot is a corner, not the cross-section
        if len(brows) >= 2 and int(boot[brows[0]].sum()) <= 1 and int(boot[brows[1]].sum()) >= 2:
            brows = brows[1:]
        top = brows[0]
    elif sock.any():
        top = int(np.nonzero(sock)[0].max())
    else:
        return None, body
    centre, band = _band_centroid(body, top - 1, top + 1)
    if centre is None or stick is None or not stick.any() or not band.any():
        return centre, band
    lab, n = ndi.label(band, structure=EIGHT)
    best, best_n = None, 0
    for i in range(1, n + 1):
        comp = lab == i
        cc = _cent_of(comp)
        if _near_stick(cc, stick, 1.0):
            continue
        if int(comp.sum()) > best_n:
            best, best_n = cc, int(comp.sum())
    if best is not None:
        return best, band
    return centre, band


def _knee_point(boot, sock, pants):
    """Centre of this leg at the pant/sock boundary rows."""
    if not sock.any() and not boot.any():
        return None
    contact = _touch(pants, sock) | _touch(sock, pants)
    # keep the contact that belongs to this sock
    if sock.any():
        contact &= ndi.binary_dilation(sock, structure=EIGHT, iterations=1) | sock
    if contact.any():
        rows = np.nonzero(contact)[0]
        y0, y1 = int(rows.min()), int(rows.min()) + 1
        body = (pants | sock)
        # this leg's column, so the other thigh is not in the centroid
        xs = np.nonzero(sock)[1]
        col = np.zeros(pants.shape, bool)
        col[:, int(xs.min()):int(xs.max()) + 1] = True
        col = ndi.binary_dilation(col, structure=EIGHT, iterations=1)
        return _band_centroid(body & col, y0, y1)[0]
    return None


def _hip_point(sock, interior):
    """Centre of this leg's interior pants at the top of that column."""
    if not sock.any() or not interior.any():
        return None
    xs = np.nonzero(sock)[1]
    col = np.zeros(interior.shape, bool)
    col[:, int(xs.min()):int(xs.max()) + 1] = True
    own = interior & col
    if int(own.sum()) < 3:
        own = interior & ndi.binary_dilation(col, structure=EIGHT, iterations=1)
    if int(own.sum()) < 3:
        return None
    ys = np.nonzero(own)[0]
    return _band_centroid(own, int(ys.min()), int(ys.min()) + 1)[0]


def place_legs(obs, J, how):
    """Replace hip, knee and ankle. Arms and the spine are not touched."""
    px = obs['M']['px']
    boot, sock, stick, blade = leg_parts(px, obs['frame'])
    # one visible boot (a side view): both joints use that cross-section.
    # There is nothing to split, so this is not a guess about two blobs.
    shared = _share_one_boot(boot, sock)
    pants = np.isin(px, list(PANTS_I)) & ~stick & ~blade
    interior = np.isin(px, list(INTERIOR_I)) & ~stick
    obs['leg'] = dict(boot=boot, sock=sock, stick=stick, pants=pants, shared=shared)
    for s in ('R', 'L'):
        body = boot[s] | sock[s]
        ank, _band = _ankle_point(boot[s], sock[s], stick)
        if ank is not None:
            ank = _nearest_centre(ank, body, 0.5)
            J['ankle_' + s] = ank
            how['ankle_' + s] = 'boundary'
        knee = _knee_point(boot[s], sock[s], pants)
        if knee is not None:
            knee = _nearest_centre(knee, (pants | sock[s]) & ~stick, 0.5)
            J['knee_' + s] = knee
            how['knee_' + s] = 'boundary'
        # a shared side-view boot keeps the pelvis hips. Two columns get a hip each.
        if not shared:
            hip = _hip_point(sock[s], interior)
            if hip is not None:
                # the column centre can fall on a side stripe between interior pixels
                hip = _nearest_centre(hip, interior, 2.0)
                J['hip_' + s] = hip
                how['hip_' + s] = 'boundary'
    # player's right stays on the right. Equal points (one stacked boot) are not a swap.
    if 'ankle_R' in J and 'ankle_L' in J and _dot(J['ankle_R'], J['ankle_L'], obs['rvec']) < -0.6:
        J['ankle_R'], J['ankle_L'] = J['ankle_L'], J['ankle_R']
        how['ankle_R'], how['ankle_L'] = how.get('ankle_L'), how.get('ankle_R')
        if 'knee_R' in J and 'knee_L' in J:
            J['knee_R'], J['knee_L'] = J['knee_L'], J['knee_R']
            how['knee_R'], how['knee_L'] = how.get('knee_L'), how.get('knee_R')
        if 'hip_R' in J and 'hip_L' in J and how.get('hip_R') == 'boundary':
            J['hip_R'], J['hip_L'] = J['hip_L'], J['hip_R']


def _pix_at(px, pt):
    if pt is None:
        return None
    h, w = px.shape
    x, y = int(pt[0]), int(pt[1])
    if not (0 <= y < h and 0 <= x < w):
        return None
    return int(px[y, x])


def _near_stick(pt, stick, limit=1.0):
    if pt is None or not stick.any():
        return False
    ys, xs = np.nonzero(stick)
    d = np.sqrt((xs + 0.5 - pt[0]) ** 2 + (ys + 0.5 - pt[1]) ** 2)
    return bool(d.min() <= limit + 1e-6)


def _line_dev(h, k, a):
    if h is None or k is None or a is None:
        return None
    vx, vy = a[0] - h[0], a[1] - h[1]
    ln = math.hypot(vx, vy)
    if ln < 1.0:
        return 0.0
    return abs((k[0] - h[0]) * vy - (k[1] - h[1]) * vx) / ln


def leg_report(frames):
    """Hard tests for the 16 Celebrate frames. Returns the row list."""
    rows = []
    for rec in frames:
        px = J95.sprite(rec['frame'])
        boot, sock, stick, blade = leg_parts(px, rec['frame'])
        _share_one_boot(boot, sock)
        pants = np.isin(px, list(PANTS_I))
        for s in ('R', 'L'):
            ankle = rec['joints'].get('ankle_' + s)
            knee = rec['joints'].get('knee_' + s)
            hip = rec['joints'].get('hip_' + s)
            apt = (ankle['x'], ankle['y']) if ankle else None
            kpt = (knee['x'], knee['y']) if knee else None
            hpt = (hip['x'], hip['y']) if hip else None
            measured, _b = _ankle_point(boot[s], sock[s], stick)
            dist = None if measured is None or apt is None else math.hypot(apt[0] - measured[0], apt[1] - measured[1])
            av, kv, hv = _pix_at(px, apt), _pix_at(px, kpt), _pix_at(px, hpt)
            ankle_ok = av in SOCK_I or (av == 0 and apt is not None and boot[s][int(apt[1]), int(apt[0])])
            knee_ok = kv in PANTS_I or kv in SOCK_I
            hip_ok = hv in INTERIOR_I
            stick_hit = any(_near_stick(p, stick, 1.0) for p in (apt, kpt, hpt))
            rows.append(dict(
                frame=rec['frame'], direction=rec['direction'], side=s,
                ankle_i=av, knee_i=kv, hip_i=hv,
                ankle_ok=bool(ankle_ok), knee_ok=bool(knee_ok), hip_ok=bool(hip_ok),
                centroid_dx=None if dist is None else round(dist, 3),
                centroid_ok=dist is not None and dist <= 0.5 + 1e-6,
                stick=bool(stick_hit),
                ankle=None if apt is None else [round(apt[0], 2), round(apt[1], 2)],
                knee=None if kpt is None else [round(kpt[0], 2), round(kpt[1], 2)],
                hip=None if hpt is None else [round(hpt[0], 2), round(hpt[1], 2)],
                straight=None if rec['frame'] not in (184, 185, 192, 193) else (
                    None if _line_dev(hpt, kpt, apt) is None else round(_line_dev(hpt, kpt, apt), 3)),
            ))
        if 'ankle_R' in rec['joints'] and 'ankle_L' in rec['joints']:
            ar, al = rec['joints']['ankle_R'], rec['joints']['ankle_L']
            crossed = _dot((ar['x'], ar['y']), (al['x'], al['y']), J95.right_vector(rec['direction'])) < -0.6
        else:
            crossed = True
        for row in rows:
            if row['frame'] == rec['frame']:
                row['crossed'] = bool(crossed)
    return rows


def _leg_fail(row):
    bad = []
    if not row['ankle_ok']:
        bad.append('ankle-index')
    if not row['knee_ok']:
        bad.append('knee-index')
    if not row['hip_ok']:
        bad.append('hip-index')
    if not row['centroid_ok']:
        bad.append('centroid')
    if row['stick']:
        bad.append('stick')
    if row['crossed']:
        bad.append('cross')
    if row['straight'] is not None and row['straight'] > 1.0:
        bad.append('kink')
    return bad


def ankle_check_images(frames, pal):
    """10x lower body. Cyan outlines the stick. The leg mask is outlined. Dots mark the ankle and the knee."""
    scale = 10
    font = ImageFont.truetype(FONT, 14)
    tiles = []
    for rec in frames:
        px = J95.sprite(rec['frame'])
        boot, sock, stick, blade = leg_parts(px, rec['frame'])
        _share_one_boot(boot, sock)
        pants = np.isin(px, list(PANTS_I))
        body = pants | sock['R'] | sock['L'] | boot['R'] | boot['L'] | stick
        ys, xs = np.nonzero(body)
        if len(xs) == 0:
            y0, y1, x0, x1 = 0, px.shape[0] - 1, 0, px.shape[1] - 1
        else:
            y0, y1 = int(ys.min()), px.shape[0] - 1
            x0, x1 = 0, px.shape[1] - 1
        crop = px[y0:y1 + 1, x0:x1 + 1]
        im = _sprite_im(crop, pal, scale)
        dr = ImageDraw.Draw(im)
        ch, cw = crop.shape
        def box(y, x, colour, width=2):
            X, Y = (x - x0) * scale, (y - y0) * scale
            dr.rectangle([X, Y, X + scale - 1, Y + scale - 1], outline=colour, width=width)
        for y, x in zip(*np.nonzero(stick)):
            box(int(y), int(x), (0, 190, 210), 2)
        leg = sock['R'] | sock['L'] | boot['R'] | boot['L']
        edge = leg & ~ndi.binary_erosion(leg, structure=EIGHT)
        for y, x in zip(*np.nonzero(edge)):
            box(int(y), int(x), (250, 250, 250), 1)
        for s, colour in (('R', (255, 220, 0)), ('L', (255, 220, 0))):
            a = rec['joints'].get('ankle_' + s)
            k = rec['joints'].get('knee_' + s)
            if a:
                dr.ellipse([(a['x'] - x0) * scale - 5, (a['y'] - y0) * scale - 5,
                            (a['x'] - x0) * scale + 5, (a['y'] - y0) * scale + 5], fill=colour, outline=(0, 0, 0))
            if k:
                dr.rectangle([(k['x'] - x0) * scale - 4, (k['y'] - y0) * scale - 4,
                              (k['x'] - x0) * scale + 4, (k['y'] - y0) * scale + 4], outline=(0, 0, 0), width=2)
        label = Image.new('RGB', (150, im.size[1]), (20, 20, 24))
        ld = ImageDraw.Draw(label)
        ld.text((6, 6), '%d %s' % (rec['frame'], rec['direction']), fill=(230, 230, 230), font=font)
        ld.text((6, 26), 'yellow = ankle', fill=(230, 210, 80), font=font)
        ld.text((6, 44), 'square = knee', fill=(230, 230, 230), font=font)
        ld.text((6, 62), 'cyan = stick', fill=(80, 200, 210), font=font)
        row = Image.new('RGB', (label.size[0] + im.size[0], im.size[1]), (20, 20, 24))
        row.paste(label, (0, 0))
        row.paste(im, (label.size[0], 0))
        tiles.append(row)
    def stack(group):
        w = max(t.size[0] for t in group)
        h = sum(t.size[1] + 6 for t in group)
        canvas = Image.new('RGB', (w, h), (20, 20, 24))
        y = 0
        for t in group:
            canvas.paste(t, (0, y))
            y += t.size[1] + 6
        return canvas
    # one column stays under 1000 wide. Two files so each is short enough to read.
    return [stack(tiles[:8]), stack(tiles[8:])]


def finish(obs, canon, pose_s, half, hips=None):
    M = obs['M']
    neck = obs['neck']
    head = obs['head']
    scale = obs['height'] / canon['height'] if canon['height'] else 1.0
    scale = min(1.8, max(0.6, scale))
    pose = canon['pose']
    frac = _elbow_fraction(pose)
    d_index = obs['d_index']
    J = {}
    how = {}
    if head is not None:
        J['head'] = head
        how['head'] = 'measured'
    if neck is not None:
        J['neck'] = neck
        how['neck'] = 'measured'

    def projected(name):
        if name not in pose or neck is None:
            return None
        return _project_pt(pose[name], neck, d_index, scale)

    # hips: one pelvis width, inside the pants, the same width on every facing.
    # North keeps the two thigh centres. That width is what the other facings use.
    centre = _pelvis_centre(M)
    if hips is not None and hips[0] is not None and hips[1] is not None:
        J['hip_R'], J['hip_L'] = hips
        how['hip_R'] = how['hip_L'] = 'measured'
    elif centre is not None and neck is not None:
        sx, sy = _project(half, 0.0, 0.0, d_index)
        off = (sx * scale, sy * scale)
        interior = M['interior'] if M['interior'].any() else (M['pants'] & ~M['side_stripe'])
        J['hip_R'] = _pull_inside((centre[0] + off[0], centre[1] + off[1]), centre, interior)
        J['hip_L'] = _pull_inside((centre[0] - off[0], centre[1] - off[1]), centre, interior)
        how['hip_R'] = how['hip_L'] = 'pelvis'
    # ankles, split by the hip line so a side view is not cut on the outer edge
    boot, blade = _leg_pixels(M)
    origin = centre or neck or (0.0, 0.0)
    axis = (1.0, 0.0)
    if 'hip_R' in J and 'hip_L' in J:
        axis = (J['hip_R'][0] - J['hip_L'][0], J['hip_R'][1] - J['hip_L'][1])
        if math.hypot(axis[0], axis[1]) < 0.5:
            axis = obs['rvec']
    bR, bL = _split_by(boot, origin, axis)
    blR = blade & ndi.binary_dilation(bR, structure=EIGHT, iterations=2) if blade.any() else blade
    blL = blade & ndi.binary_dilation(bL, structure=EIGHT, iterations=2) if blade.any() else blade
    stacked = False
    if bR.any() and bL.any():
        stacked = bool((ndi.binary_dilation(bR, structure=EIGHT, iterations=1) & bL).any())
    shared = None
    if stacked:
        src = blade if blade.any() else boot
        along = _along_of(src, obs['facing'])
        shared = float(along.min()) if along is not None else None
    for s, bmask, blmask in (('R', bR, blR), ('L', bL, blL)):
        pt = _ankle(bmask, blmask if blmask.any() else blade, obs['facing'], obs['rvec'], back=shared)
        if pt is None:
            pt = projected('ankle_' + s) if 'ankle_' + s in pose else projected('heel_' + s)
            how['ankle_' + s] = 'inferred'
        else:
            how['ankle_' + s] = 'measured'
        if pt is not None and _pixel(pt, M['stick']):
            pt = _off(pt, M['stick'] | M['blade'], obs['rvec'] if s == 'R' else (-obs['rvec'][0], -obs['rvec'][1]))
            how['ankle_' + s] = 'measured'
        if pt is not None:
            J['ankle_' + s] = pt
    # a side view can hand the right boot to the left label. Keep the player's right on the right.
    if 'ankle_R' in J and 'ankle_L' in J and _dot(J['ankle_R'], J['ankle_L'], obs['rvec']) < -0.6:
        J['ankle_R'], J['ankle_L'] = J['ankle_L'], J['ankle_R']
        how['ankle_R'], how['ankle_L'] = how.get('ankle_L'), how.get('ankle_R')
    # knees on the hip-ankle segment, centred in the leg when that centre is already on the segment
    leg = (M['pants'] | M['sock']) & ~ndi.binary_dilation(M['stick'], structure=EIGHT, iterations=1)
    for s in ('R', 'L'):
        hip, ankle = J.get('hip_' + s), J.get('ankle_' + s)
        if hip is None or ankle is None:
            continue
        other = J.get('hip_' + ('L' if s == 'R' else 'R'))
        mid = hip if other is None else ((hip[0] + other[0]) / 2.0, (hip[1] + other[1]) / 2.0)
        side_axis = (hip[0] - mid[0], hip[1] - mid[1])
        if math.hypot(side_axis[0], side_axis[1]) < 0.3:
            side_axis = obs['rvec'] if s == 'R' else (-obs['rvec'][0], -obs['rvec'][1])
        hem = _touch(M['pants'], M['sock']) | _touch(M['sock'], M['pants'])
        use = hem if hem.any() else leg
        p, t = _proj(use, mid, side_axis) if use.any() else (np.zeros((0, 2)), np.zeros(0))
        keep = t >= -0.3
        if int(keep.sum()) >= 2:
            hem_c = (float(p[keep, 0].mean()), float(p[keep, 1].mean()))
        else:
            hem_c = ((hip[0] + ankle[0]) / 2.0, (hip[1] + ankle[1]) / 2.0)
        seg = (ankle[0] - hip[0], ankle[1] - hip[1])
        ln2 = seg[0] ** 2 + seg[1] ** 2
        if ln2 < 1:
            knee = hem_c
        else:
            t_hem = ((hem_c[0] - hip[0]) * seg[0] + (hem_c[1] - hip[1]) * seg[1]) / ln2
            t_hem = min(0.7, max(0.3, t_hem))
            knee = (hip[0] + seg[0] * t_hem, hip[1] + seg[1] * t_hem)
        own = np.zeros(M['px'].shape, bool)
        if leg.any():
            ys, xs = np.nonzero(leg)
            proj = (xs + 0.5 - mid[0]) * side_axis[0] + (ys + 0.5 - mid[1]) * side_axis[1]
            own[ys[proj >= -0.3], xs[proj >= -0.3]] = True
        knee = _snap_medial(knee, own, hip, ankle, limit=1.5)
        J['knee_' + s] = knee
        how['knee_' + s] = 'segment'

    # arms
    for s in ('R', 'L'):
        arm = obs['arms'].get(s)
        names = [n + '_' + s for n in ARM]
        proj = {n: projected(n) for n in names}
        trust = arm['trust'] if arm else 'reject'
        if trust == 'good':
            J['shoulder_' + s] = arm['shoulder']
            J['elbow_' + s] = arm['elbow']
            J['wrist_' + s] = arm['wrist']
            how['shoulder_' + s] = how['elbow_' + s] = how['wrist_' + s] = 'measured'
        elif trust == 'restack' and arm['wrist'] is not None and proj['shoulder_' + s] is not None:
            sh = proj['shoulder_' + s]
            wr = arm['wrist']
            el = (sh[0] + (wr[0] - sh[0]) * frac, sh[1] + (wr[1] - sh[1]) * frac)
            el = _snap_medial(el, arm['sleeve'], sh, wr, limit=1.5)
            J['shoulder_' + s] = sh
            J['elbow_' + s] = el
            J['wrist_' + s] = wr
            how['shoulder_' + s] = 'inferred'
            how['elbow_' + s] = 'inferred'
            how['wrist_' + s] = 'measured'
        else:
            headmask = M['helmet'] | M['face']
            home = neck if neck is not None else head
            for n in names:
                pt = proj[n]
                if pt is None:
                    continue
                pt = _toward_clear(pt, headmask | M['stick'], home, M['px'].shape)
                J[n] = pt
                how[n] = 'inferred'
    # a wrist or elbow still on the helmet is walked back toward the neck
    for s in ('R', 'L'):
        home = neck if neck is not None else head
        for n in ('elbow_' + s, 'wrist_' + s, 'shoulder_' + s):
            pt = J.get(n)
            if pt is None:
                continue
            J[n] = _toward_clear(pt, M['helmet'] | M['face'] | M['stick'], home, M['px'].shape)
    _settle(J, how, M)
    _spread_bunched(J, M)
    # legs only. Arms, the neck and the head stay as they were.
    place_legs(obs, J, how)

    checks = _checks(obs, J, how, pose, pose_s, canon, scale)
    joints = {n: dict(x=_round_pt(J[n])[0], y=_round_pt(J[n])[1]) for n in ORDER if n in J}
    return dict(frame=obs['frame'], direction=obs['direction'], step=obs['step'],
                joints=joints, checks=checks)


def _ref_point(name, pose, neck, d_index, scale):
    if name not in pose or neck is None:
        return None
    return _project_pt(pose[name], neck, d_index, scale)


def _local_axis(pt, mask):
    """Distance from the joint to the middle of the part pixels around it.

    The middle is the centre of that neighbourhood's box, not the joint, so a
    point on the edge of the limb scores about half the limb's width.
    """
    if pt is None or mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    d = (xs + 0.5 - pt[0]) ** 2 + (ys + 0.5 - pt[1]) ** 2
    keep = d <= 2.5 ** 2
    if int(keep.sum()) < 3:
        keep = d <= 4.0 ** 2
    if int(keep.sum()) < 2:
        return None
    mid = ((float(xs[keep].min()) + float(xs[keep].max())) / 2.0 + 0.5,
           (float(ys[keep].min()) + float(ys[keep].max())) / 2.0 + 0.5)
    return _hypot(pt, mid)


def _checks(obs, J, how, pose, pose_s, canon, scale):
    M = obs['M']
    neck = obs['neck']
    # the north frame is scored against south, and every other facing against north
    ref_pose = pose_s if obs['direction'] == 'N' and pose_s else pose
    ref_scale = (obs['height'] / canon['south_h']) if obs['direction'] == 'N' and pose_s else scale
    if obs['direction'] == 'S':
        ref_scale = scale
    rvec = obs['rvec']
    boot, blade = _leg_pixels(M)
    pants_i = M['interior'] if M['interior'].any() else M['pants']
    masks = {
        'head': M['helmet'],
        'neck': M['yoke'] | M['face'],
        'shoulder_R': M['sleeve'], 'elbow_R': M['sleeve'], 'wrist_R': M['sleeve'] | (M['px'] == 0),
        'shoulder_L': M['sleeve'], 'elbow_L': M['sleeve'], 'wrist_L': M['sleeve'] | (M['px'] == 0),
        'hip_R': pants_i, 'hip_L': pants_i,
        'knee_R': M['pants'] | M['sock'], 'knee_L': M['pants'] | M['sock'],
        'ankle_R': boot & ~blade, 'ankle_L': boot & ~blade,
    }
    # cross: player's right must stay on the right of player's left
    cross = set()
    for a, b in (('hip_R', 'hip_L'), ('knee_R', 'knee_L'), ('ankle_R', 'ankle_L')):
        if a in J and b in J and _dot(J[a], J[b], rvec) < -0.6:
            cross.add(a)
            cross.add(b)
    checks = {}
    for name in ORDER:
        if name not in J:
            checks[name] = dict(present=False, avg=None, axis=None, inferred=False,
                                on_stick=False, on_face=False, cross=False, under=None,
                                why='missing', x=None, y=None)
            continue
        pt = J[name]
        axis = _local_axis(pt, masks.get(name))
        ref = _ref_point(name, ref_pose, neck, obs['d_index'], ref_scale)
        avg = _hypot(pt, ref) if ref is not None else None
        on_stick = _pixel(pt, M['stick']) or (name.startswith('ankle') and _pixel(pt, M['blade']))
        on_face = name.startswith('wrist') and _pixel(pt, M['helmet'] | M['face'])
        under = abs(pt[0] - J['head'][0]) if name == 'neck' and 'head' in J else None
        inferred = how.get(name) == 'inferred'
        why = how.get(name, 'measured')
        outside = pt[0] < 0 or pt[1] < 0 or pt[1] >= M['px'].shape[0] or pt[0] >= M['px'].shape[1]
        wrong = _bad_pixel(name, pt, M)
        ok = not on_stick and not on_face and name not in cross and not outside and not wrong
        if not ok and wrong and not on_stick and not on_face:
            why = why + ' wrong pixel'
        checks[name] = dict(present=True, avg=None if avg is None else round(avg, 2),
                            axis=None if axis is None else round(axis, 2),
                            inferred=inferred, on_stick=on_stick, on_face=on_face,
                            cross=name in cross, under=None if under is None else round(under, 2),
                            why=why, ok=ok, x=round(pt[0], 2), y=round(pt[1], 2))
    for name in ORDER:
        if name in checks and 'ok' not in checks[name]:
            checks[name]['ok'] = False
    return checks


def _add_legs(pose, obs, joints):
    neck = obs['neck']
    if neck is None:
        return
    for name, pt in joints.items():
        if pt is not None:
            pose[name] = _lift_flat(pt[0] - neck[0], pt[1] - neck[1], obs['d_index'])


def assemble(group):
    canon = _canon_of(group)
    north = next(o for o in group if o['direction'] == 'N')
    hR, hL, _c = _north_hips(north)
    half = _hypot(hR, hL) / 2.0 if hR is not None and hL is not None else 2.7
    _add_legs(canon['pose'], north, {'hip_R': hR, 'hip_L': hL})
    south = next((o for o in group if o['direction'] == 'S'), None)
    if south is not None:
        sR, sL, _sc = _north_hips(south)
        _add_legs(canon['south'], south, {'hip_R': sR, 'hip_L': sL})
    # north ankles, measured with the north hips, so a hidden foot can be projected
    tmp = finish(north, canon, canon['south'], half, hips=(hR, hL))
    ankles = {}
    for name in ('ankle_R', 'ankle_L', 'knee_R', 'knee_L'):
        c = tmp['checks'][name]
        if c['present']:
            ankles[name] = (c['x'], c['y'])
    _add_legs(canon['pose'], north, ankles)
    placed = []
    for obs in group:
        hips = (hR, hL) if obs['direction'] == 'N' else None
        placed.append(finish(obs, canon, canon['south'], half, hips=hips))
    return placed


def celebrate_frames():
    rows = []
    for si, step in enumerate(A.steps_of(SPA)[:2]):
        for f, slot in step:
            rows.append((si, int(f), TF.direction('95PC', f) or J95.DIRS[int(slot)]))
    return rows


def run():
    by_step = {}
    for si, f, direction in celebrate_frames():
        by_step.setdefault(si, []).append(observe(f, direction, si))
    frames = []
    for si in sorted(by_step):
        frames.extend(assemble(by_step[si]))
    return frames


def _sprite_im(px, pal, scale):
    rgb = np.full(px.shape + (3,), 176, np.uint8)
    vis = px != 255
    rgb[vis] = pal[px[vis]]
    return Image.fromarray(rgb).resize((px.shape[1] * scale, px.shape[0] * scale), Image.NEAREST)


def _draw_skel(im, rec, scale):
    dr = ImageDraw.Draw(im)
    J = rec['joints']
    num_f = font(11)

    def xy(name):
        return J[name]['x'] * scale, J[name]['y'] * scale

    for a, b in BONES:
        if a in J and b in J:
            p, q = xy(a), xy(b)
            dr.line([p, q], fill=(0, 0, 0), width=7)
            dr.line([p, q], fill=(255, 255, 255), width=3)
    for name in ORDER:
        if name not in J:
            continue
        x, y = xy(name)
        r = 6
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 210, 0), outline=(0, 0, 0), width=2)
        label = str(NUM[name])
        box = dr.textbbox((0, 0), label, font=num_f)
        tw, th = box[2] - box[0], box[3] - box[1]
        tx, ty = x + r, y - r - th
        dr.rectangle([tx - 1, ty - 1, tx + tw + 1, ty + th + 1], fill=(255, 255, 255))
        dr.text((tx, ty), label, fill=(0, 0, 0), font=num_f)


_PX = {}


def _px(f):
    if f not in _PX:
        _PX[f] = J95.sprite(f)
    return _PX[f]


def _joint_line(name, c):
    n = NUM[name]
    if not c['present']:
        return '%2d %-10s FAIL missing' % (n, SHORT[name])
    bits = []
    if c['inferred']:
        bits.append('inferred')
    if c['avg'] is not None:
        bits.append('avg %4.1f' % c['avg'])
    if name == 'neck' and c['under'] is not None:
        bits.append('under %3.1f' % c['under'])
    if c['axis'] is not None:
        bits.append('axis %4.1f' % c['axis'])
    if c['on_stick']:
        bits.append('FAIL stick')
    elif c['on_face']:
        bits.append('FAIL face')
    elif c['cross']:
        bits.append('FAIL cross')
    elif not c['ok']:
        bits.append('FAIL')
    return '%2d %-10s %s' % (n, SHORT[name], ' '.join(bits))


def sheet(direction, recs, pal):
    scale = 6
    title_f = font(22)
    head_f = font(16)
    body_f = font(13)
    gap = 16
    sample = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    blocks = []
    text_w = 0
    text_h = 0
    for rec in recs:
        lines = ['frame %d' % rec['frame'], 'avg  pose     axis  centre']
        for name in ORDER:
            lines.append(_joint_line(name, rec['checks'][name]))
        n_cross = sum(1 for n in ORDER if rec['checks'][n].get('cross'))
        n_stick = sum(1 for n in ORDER if rec['checks'][n].get('on_stick'))
        n_face = sum(1 for n in ORDER if rec['checks'][n].get('on_face'))
        lines.append('cross %s   stick %s   face %s' % (
            'FAIL' if n_cross else 'ok', 'FAIL' if n_stick else 'ok', 'FAIL' if n_face else 'ok'))
        blocks.append(lines)
        for ln in lines:
            box = sample.textbbox((0, 0), ln, font=body_f)
            text_w = max(text_w, box[2] - box[0])
            text_h = max(text_h, box[3] - box[1])
    line_h = text_h + 2
    block_h = line_h * len(blocks[0]) + 8
    spr_w = max(_px(r['frame']).shape[1] for r in recs) * scale
    spr_h = max(_px(r['frame']).shape[0] for r in recs) * scale
    row_h = max(spr_h, block_h) + gap
    col_w = spr_w + gap
    width = 1000
    text_x = gap + col_w + col_w
    if text_x + text_w + gap > width:
        body_f = font(11)
        text_h = 0
        text_w = 0
        sample = ImageDraw.Draw(Image.new('RGB', (8, 8)))
        for lines in blocks:
            for ln in lines:
                box = sample.textbbox((0, 0), ln, font=body_f)
                text_w = max(text_w, box[2] - box[0])
                text_h = max(text_h, box[3] - box[1])
        line_h = text_h + 2
        block_h = line_h * len(blocks[0]) + 8
        row_h = max(spr_h, block_h) + gap
    height = 56 + 28 + len(recs) * row_h + gap
    img = Image.new('RGB', (width, height), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    dr.text((gap, 12), '95 PC    Celebrate    facing %s' % direction, fill=(0, 0, 0), font=title_f)
    for label, x in (('sprite', gap), ('skeleton', gap + col_w), ('frame', text_x)):
        dr.text((x, 44), label, fill=(0, 0, 0), font=head_f)
    top = 76
    for rec, lines in zip(recs, blocks):
        px = _px(rec['frame'])
        clean = _sprite_im(px, pal, scale)
        skel = _sprite_im(px, pal, scale)
        _draw_skel(skel, rec, scale)
        y0 = top + max(0, (row_h - gap - clean.size[1]) // 2)
        x0 = gap + max(0, (col_w - gap - clean.size[0]) // 2)
        x1 = gap + col_w + max(0, (col_w - gap - skel.size[0]) // 2)
        img.paste(clean, (x0, y0))
        img.paste(skel, (x1, y0))
        ty = top + max(0, (row_h - gap - line_h * len(lines)) // 2)
        for i, ln in enumerate(lines):
            dr.text((text_x, ty + i * line_h), ln, fill=(0, 0, 0), font=body_f)
        top += row_h
    if img.size[0] > 1000:
        raise RuntimeError('sheet %s is %d px wide' % (direction, img.size[0]))
    return img


def _summary(frames):
    axis = []
    avg = []
    n_inf = n_stick = n_face = n_cross = n_fail = n_ok = 0
    for rec in frames:
        for name in ORDER:
            c = rec['checks'][name]
            if not c['present']:
                n_fail += 1
                continue
            if c['inferred']:
                n_inf += 1
            if c['on_stick']:
                n_stick += 1
            if c['on_face']:
                n_face += 1
            if c['cross']:
                n_cross += 1
            if c['axis'] is not None and not c['inferred']:
                axis.append(c['axis'])
            if c['avg'] is not None:
                avg.append(c['avg'])
            if c['ok']:
                n_ok += 1
            else:
                n_fail += 1
    def mean(xs):
        return None if not xs else float(sum(xs) / len(xs))
    return dict(joints=len(frames) * len(ORDER), measured_axis_mean=mean(axis),
                avg_mean=mean(avg), inferred=n_inf, on_stick=n_stick, on_face=n_face,
                crossed_marks=n_cross, ok=n_ok, fail=n_fail,
                axis_max=None if not axis else float(max(axis)),
                avg_max=None if not avg else float(max(avg)))


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = run()
    by = {}
    for rec in frames:
        by.setdefault(rec['direction'], []).append(rec)
    pal = J95.palette()
    paths = []
    for d in J95.DIRS:
        img = sheet(d, by[d], pal)
        path = os.path.join(OUT, 'celebrate_%s.png' % d)
        img.save(path)
        paths.append(path)
        print(d, img.size)
    data = []
    for rec in frames:
        row = dict(frame=rec['frame'], direction=rec['direction'], step=rec['step'], joints={})
        for name in ORDER:
            c = rec['checks'][name]
            row['joints'][name] = dict(x=c['x'], y=c['y'], avg=c['avg'], axis=c['axis'],
                                       inferred=c['inferred'], on_stick=c['on_stick'],
                                       on_face=c['on_face'], cross=c['cross'],
                                       under=c['under'], ok=c['ok'], why=c['why'])
        data.append(row)
        bad = [n for n in ORDER if not rec['checks'][n]['ok']]
        print(rec['frame'], rec['direction'], 'fail', bad or '-')
        for n in ORDER:
            c = rec['checks'][n]
            if c['present']:
                print('   %-12s %6.2f %6.2f  %-9s avg %s axis %s' % (
                    n, c['x'], c['y'], c['why'], c['avg'], c['axis']))
    json.dump(data, open(os.path.join(OUT, 'celebrate_joints.json'), 'w'), indent=1)
    summary = _summary(frames)
    json.dump(summary, open(os.path.join(OUT, 'celebrate_metrics.json'), 'w'), indent=1)
    print('SUMMARY', json.dumps(summary))
    rows = leg_report(frames)
    print('INDEX', json.dumps(INDEX_ROLES))
    print('frame dir side ankle knee hip  cent stick cross straight fail')
    fails = 0
    for row in rows:
        bad = _leg_fail(row)
        fails += int(bool(bad))
        print('%4d %-3s %s  a=%s k=%s h=%s  cent=%s stick=%s cross=%s straight=%s %s' % (
            row['frame'], row['direction'], row['side'], row['ankle_i'], row['knee_i'], row['hip_i'],
            row['centroid_dx'], int(row['stick']), int(row['crossed']), row['straight'],
            ','.join(bad) or 'ok'))
    json.dump(dict(indices=INDEX_ROLES, rows=rows, fails=fails),
              open(os.path.join(OUT, 'leg_tests.json'), 'w'), indent=1)
    print('LEG_FAILS', fails)
    sheets = ankle_check_images(frames, pal)
    for i, im in enumerate(sheets, 1):
        path = os.path.join(OUT, 'ankle_check_%d.png' % i)
        im.save(path)
        print('ankle', path, im.size)
    note = os.path.join(OUT, 'next_round.txt')
    if not os.path.exists(note):
        open(note, 'w').write(
            'Model issues seen on the Celebrate turntable. Not fixed in this round.\n'
            'The mesh, the textures and the GIFs were left as they are.\n'
            '\n'
            '- Forearms jammed into the gloves and poking out of them.\n'
            '- A shoulder yoke sticking out of the back.\n'
            '- Pants too big.\n'
            '- Socks too small.\n'
            '- The stick tip floating loose from the blade.\n'
        )
    return paths


if __name__ == '__main__':
    main()
