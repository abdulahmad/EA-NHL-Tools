#!/usr/bin/env python3
"""Anatomical joint centres for NHL 95 PC sprites.

The sub-zone skeleton (skeleton3d.py) treats a surface landmark as a joint: the pant-stripe
centroid is not the hip, the arm-stripe centroid is not the elbow, the glove centroid is not
the wrist, the skate centroid is not the ankle, and the helmet centroid is not the head centre.
This module reads the same pixels and Abdul's tags (tags_final.py) and places the joint inside
the limb.

Coordinates are sprite pixels, origin at the top-left, y downward, stored at the pixel centre
(column + 0.5, row + 0.5). Player left / right follow tags_final direction (his tag when he
set one). est=True means the point is inferred (the limb is hidden or the two legs stack in a
side view), not read off a boundary.

Joints
  head        Centre of the head oval: halfway from the top of the helmet to the chin.
              Back views have no face, so the centre is the helmet box. A goalie uses the
              mask box (the cage around the head), never the skater helmet oval.
  neck        One pixel under the chin (or under the helmet / mask), on the midline of the
              yoke. It is the base of the neck, where the shoulders hang from.
              face_down, face_up and in_between do not use screen y for this. The neck is
              the yoke end nearer the head along the head-to-pants axis.
  shoulder    Inside the top of the upper arm, just out from where that sleeve meets the
              torso. Not the arm stripe and not the outer seam. If the sleeve is hidden,
              the yoke's outer edge on that side, marked estimated.
  elbow       Centre of that arm's stripe band (the band sits on the elbow). If the stripe
              is missing, the junction of upper arm and forearm.
  wrist       The cuff: forearm pixels that touch the glove. Not the middle of the glove.
              Blocker and catcher use the same cuff rule (their centre is the hand).
  hip         Centre of the top of that thigh, just under the waist band. Not the pant
              stripe on the outer seam. A goalie pad that covers the thigh uses the top of
              the pad only when no pants sit above it. On a frame that is not upright the
              "top" is the end nearer the head along the body axis, not the top of the screen.
  knee        The pants / sock boundary on that leg (the pant hem is the knee). On a goalie
              pad, about a third of the way down the pad, where the pad bends. Order is
              along the body axis when the frame is not upright.
  ankle       The top of the skate, where the sock or the pad meets the boot. Not the
              middle of the boot and not the blade. On a frame that is not upright that
              end is the boot edge toward the hip. A skate mask that is a tall thin strip
              (frame 322's left skate) is ignored.

Tags and frame pixels are only read. Direction, orientation and class come from tags_final.
"""
import os, json, base64
import numpy as np
from scipy import ndimage as ndi
import tags_final as TF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
ACT = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'abdul', 'act', 'abdul_palette_complete.act')
DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
JOINTS = ['head', 'neck',
          'shoulder_R', 'elbow_R', 'wrist_R', 'shoulder_L', 'elbow_L', 'wrist_L',
          'hip_R', 'knee_R', 'ankle_R', 'hip_L', 'knee_L', 'ankle_L']
BONES = [('head', 'neck'),
         ('neck', 'shoulder_R'), ('shoulder_R', 'elbow_R'), ('elbow_R', 'wrist_R'),
         ('neck', 'shoulder_L'), ('shoulder_L', 'elbow_L'), ('elbow_L', 'wrist_L'),
         ('neck', 'hip_R'), ('hip_R', 'knee_R'), ('knee_R', 'ankle_R'),
         ('neck', 'hip_L'), ('hip_L', 'knee_L'), ('knee_L', 'ankle_L')]
# review set: required 0, 288, 304, 306, plus a side, a front stride, a back control,
# the front control, a face-up lie, and two goalie views (no pads, and pads)
REVIEW = [0, 10, 20, 35, 184, 369, 288, 304, 306, 290, 407, 419]

HEAD_I = {190, 191}
SKIN_I = {133, 134, 135, 140}
UPPER_I = {156, 157, 158}
FORE_I = {144, 145, 146}
STRIPE_I = set(range(147, 156))
YOKE_I = {159, 161, 162, 163}
PATCH_I = {160}
JERSEY_I = set(range(164, 168)) | set(range(192, 251))
WAIST_I = set(range(168, 177)) - {170}
PANTS_I = {177, 178, 179, 180}
SOCK_I = set(range(181, 190))
STICK_I = {136}
BLADE_I = {8, 11, 17, 28, 30, 31}
SHADOW_I = {82, 88, 99}

_C = {}

def _j(path):
    if path not in _C:
        _C[path] = json.load(open(os.path.join(ROOT, path)))
    return _C[path]

def palette():
    """Abdul's 95 PC guide palette. Shadow slots 82 and 88 show slot 99, as the game does."""
    if 'pal' not in _C:
        raw = np.frombuffer(open(ACT, 'rb').read()[:768], np.uint8).reshape(256, 3).copy()
        raw[82] = raw[99]
        raw[88] = raw[99]
        _C['pal'] = raw
    return _C['pal']

def _frames():
    return _j('frames/95pc.frames.json')

def _auto():
    return _j('data/subzones_95pc.auto.json')['frames']

def sprite(f):
    e = _frames()['frames'][str(int(f))]
    px = np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w']).copy()
    return px

def _runs(runs):
    return [i for s, n in runs for i in range(s, s + n)]

def _mask_from(h, w, idxs):
    m = np.zeros(h * w, bool)
    if idxs:
        m[list(idxs)] = True
    return m.reshape(h, w)

def _parts(f, h, w):
    e = _auto().get(str(int(f)), {})
    out = {}
    for name, runs in (e.get('px') or {}).items():
        out[name] = _mask_from(h, w, _runs(runs))
    return out

def _colour(px, idxs):
    m = np.zeros(px.shape, bool)
    for i in idxs:
        m |= px == i
    return m

def _largest(mask):
    lab, n = ndi.label(mask)
    if n == 0:
        return mask
    counts = np.bincount(lab.ravel())
    counts[0] = 0
    return lab == int(np.argmax(counts))

def _comps(mask, min_n=3):
    lab, n = ndi.label(mask)
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) >= min_n:
            out.append(m)
    return out

def _xy(mask):
    ys, xs = np.nonzero(mask)
    return xs.astype(float), ys.astype(float)

def _cent(mask):
    xs, ys = _xy(mask)
    if len(xs) == 0:
        return None
    return float(xs.mean()) + 0.5, float(ys.mean()) + 0.5

def _closest(mask, x, y):
    xs, ys = _xy(mask)
    if len(xs) == 0:
        return None
    i = np.argmin((xs + 0.5 - x) ** 2 + (ys + 0.5 - y) ** 2)
    return float(xs[i]) + 0.5, float(ys[i]) + 0.5

def _near(a, b, rad=1):
    if not b.any():
        return np.zeros(a.shape, bool)
    return a & ndi.binary_dilation(b, iterations=rad)

def right_vector(direction):
    """Screen vector (x right, y down) of the player's right. None if the facing is unknown."""
    if direction not in DIRS:
        return None
    ang = np.deg2rad(45 * DIRS.index(direction))
    fx, fy = np.sin(ang), -np.cos(ang)   # N is up the screen
    return float(-fy), float(fx)

def _side_value(x, y, mid, rvec):
    return (x - mid[0]) * rvec[0] + (y - mid[1]) * rvec[1]

def _pt(x, y, est, how):
    return dict(x=round(float(x), 2), y=round(float(y), 2), est=bool(est), how=how)

def _midline(masks):
    acc = None
    for k in ('yoke', 'jersey', 'waist', 'helmet', 'mask'):
        m = masks.get(k)
        if m is not None and m.any():
            acc = m if acc is None else (acc | m)
    if acc is None or not acc.any():
        return None
    return _cent(acc)

def body_masks(f):
    """Boolean masks for one frame. Goalie mask pixels are taken out of the sock colours,
    and pad pixels out of the pants, so a surface colour is not also a limb."""
    px = sprite(f)
    h, w = px.shape
    P = _parts(f, h, w)
    mask = np.zeros((h, w), bool)
    for k in ('mask',):
        if k in P:
            mask |= P[k]
    pad = np.zeros((h, w), bool)
    pad_r = P.get('pad_R', np.zeros((h, w), bool))
    pad_l = P.get('pad_L', np.zeros((h, w), bool))
    pad = pad_r | pad_l
    gloves = {}
    for side, names in (('R', ('glove_R', 'blocker', 'hand_R')), ('L', ('glove_L', 'catcher', 'hand_L'))):
        m = np.zeros((h, w), bool)
        for n in names:
            if n in P:
                m |= P[n]
        gloves[side] = m
    skates = {}
    for side in 'RL':
        m = P.get('skate_' + side, np.zeros((h, w), bool)).copy()
        m |= P.get('skate_blade_' + side, np.zeros((h, w), bool))
        skates[side] = m
    stripes = {}
    for side in 'RL':
        stripes[side] = P.get('arm_stripe_' + side, np.zeros((h, w), bool))
    socks_named = {}
    for side in 'RL':
        socks_named[side] = P.get('sock_stripe_' + side, np.zeros((h, w), bool))
    pants_named = {}
    for side in 'RL':
        pants_named[side] = P.get('pant_stripe_' + side, np.zeros((h, w), bool))
    helmet = _colour(px, HEAD_I) & ~mask
    face = _colour(px, SKIN_I) & ~mask
    upper = _colour(px, UPPER_I)
    fore = _colour(px, FORE_I)
    stripe = _colour(px, STRIPE_I)
    yoke = _colour(px, YOKE_I)
    jersey = _colour(px, JERSEY_I | PATCH_I)
    waist = _colour(px, WAIST_I)
    pants = _colour(px, PANTS_I) & ~pad & ~mask
    sock = _colour(px, SOCK_I) & ~mask & ~pad
    stick = _colour(px, STICK_I)
    for n, m in P.items():
        if n.startswith('stick'):
            stick |= m
    M = dict(helmet=helmet, face=face, mask=mask, upper=upper, fore=fore, stripe=stripe,
             yoke=yoke, jersey=jersey, waist=waist, pants=pants, sock=sock, pad=pad,
             pad_R=pad_r, pad_L=pad_l, stick=stick, px=px)
    M['gloves'] = gloves
    M['skates'] = skates
    M['stripes_named'] = stripes
    M['socks_named'] = socks_named
    M['pants_named'] = pants_named
    M['torso'] = yoke | jersey | waist
    return M

def _arm_side(comp, stripes, rvec, mid):
    nR = int((comp & stripes['R']).sum())
    nL = int((comp & stripes['L']).sum())
    if nR > nL and nR >= 2:
        return 'R'
    if nL > nR and nL >= 2:
        return 'L'
    if rvec is None or mid is None:
        return None
    c = _cent(comp)
    return 'R' if _side_value(c[0], c[1], mid, rvec) >= 0 else 'L'

def _split_both(comp, stripes, rvec, mid):
    """One connected sleeve that actually holds both stripes: cut it by the named stripes."""
    nR = int((comp & stripes['R']).sum())
    nL = int((comp & stripes['L']).sum())
    if nR < 2 or nL < 2 or rvec is None or mid is None:
        return None
    ys, xs = np.nonzero(comp)
    side = np.array(['L'] * len(xs))
    cR = _cent(comp & stripes['R'])
    cL = _cent(comp & stripes['L'])
    for i, (x, y) in enumerate(zip(xs, ys)):
        dR = (x + 0.5 - cR[0]) ** 2 + (y + 0.5 - cR[1]) ** 2
        dL = (x + 0.5 - cL[0]) ** 2 + (y + 0.5 - cL[1]) ** 2
        side[i] = 'R' if dR <= dL else 'L'
    out = {}
    for s in 'RL':
        m = np.zeros(comp.shape, bool)
        m[ys[side == s], xs[side == s]] = True
        if m.sum() >= 3:
            out[s] = m
    return out if len(out) == 2 else None

def _shoulders_from_torso(M, neck, rvec, have, axis=None):
    """Outer yoke edge when that sleeve is not visible. Estimated."""
    out = {}
    torso = M['torso']
    if neck is None or rvec is None or not torso.any():
        return out
    ys, xs = np.nonzero(torso)
    if axis is None:
        # the shoulder line is a couple of pixels under the neck
        band = np.abs((ys + 0.5) - (neck[1] + 2.0)) <= 2.5
    else:
        # the same couple of pixels, along the body toward the feet rather than down the screen
        ax = np.asarray(axis, float)
        t = (xs + 0.5 - neck[0]) * ax[0] + (ys + 0.5 - neck[1]) * ax[1]
        band = np.abs(t - 2.0) <= 2.5
    if band.sum() < 4:
        band = np.ones(len(ys), bool)
    pts = np.stack([xs[band] + 0.5, ys[band] + 0.5], 1)
    proj = (pts[:, 0] - neck[0]) * rvec[0] + (pts[:, 1] - neck[1]) * rvec[1]
    for s, sign in (('R', 1.0), ('L', -1.0)):
        if s in have:
            continue
        pick = proj * sign
        if pick.max() < 1.5:
            continue
        i = int(np.argmax(pick))
        # one pixel back toward the neck so the joint sits inside the shoulder, not on the outline
        x = pts[i, 0] - sign * rvec[0] * 1.2
        y = pts[i, 1] - sign * rvec[1] * 1.2
        out[s] = _pt(x, y, True, 'yoke-edge')
    return out

def _arms(M, neck, rvec, mid, axis=None):
    # pad paint and the stick are not a sleeve
    pad = M['pad']
    M['upper'] = M['upper'] & ~pad
    M['fore'] = M['fore'] & ~pad
    M['stripe'] = M['stripe'] & ~pad & ~ndi.binary_dilation(M['stick'], iterations=1)
    sleeves = M['upper'] | M['fore'] | M['stripe']
    named = M['stripes_named']
    groups = {}
    for comp in _comps(sleeves, 4):
        upper = comp & M['upper']
        fore = comp & M['fore']
        named_hit = max(int((comp & named[s]).sum()) for s in 'RL')
        glove_hit = any((M['gloves'][s].any() and _near(comp, M['gloves'][s], 2).any()) for s in 'RL')
        # a patch of stripe colour that never meets a sleeve or a glove is pad paint
        if not upper.any() and named_hit < 2 and not (fore.any() and glove_hit):
            continue
        both = _split_both(comp, named, rvec, mid)
        if both:
            for s, m in both.items():
                groups.setdefault(s, m)
                if m.sum() > groups[s].sum():
                    groups[s] = m
            continue
        s = _arm_side(comp, named, rvec, mid)
        if s is None:
            continue
        if s not in groups or comp.sum() > groups[s].sum():
            groups[s] = comp
    joints = {}
    torso = M['torso'] | M['pants'] | M['helmet'] | M['mask']
    for s, comp in groups.items():
        upper = comp & M['upper']
        fore = comp & M['fore']
        stripe = comp & (M['stripe'] | named[s])
        glove = M['gloves'][s]
        # shoulder: just inside the sleeve from the torso seam
        if upper.any() and torso.any() and _near(upper, torso, 2).any():
            seam = _near(upper, torso, 1)
            if not seam.any():
                seam = _near(upper, torso, 2)
            a = _cent(seam)
            b = _cent(upper)
            joints['shoulder_' + s] = _pt(a[0] * 0.45 + b[0] * 0.55, a[1] * 0.45 + b[1] * 0.55, False, 'upper-arm')
        elif upper.any() and neck is not None:
            joints['shoulder_' + s] = _pt(*_closest(upper, neck[0], neck[1]), False, 'upper-near-neck')
        elif neck is not None:
            # stripe-only sleeve: the end nearer the neck is the shoulder, and it is a guess
            joints['shoulder_' + s] = _pt(*_closest(comp, neck[0], neck[1]), True, 'sleeve-end')
        sh = joints.get('shoulder_' + s)
        # wrist: the cuff, where the sleeve meets the glove
        if fore.any() and glove.any() and _near(fore, glove, 2).any():
            cuff = _near(fore, glove, 1)
            if not cuff.any():
                cuff = _near(fore, glove, 2)
            joints['wrist_' + s] = _pt(*_cent(cuff), False, 'cuff')
        elif fore.any() and glove.any():
            g = _cent(glove)
            joints['wrist_' + s] = _pt(*_closest(fore, g[0], g[1]), False, 'fore-near-glove')
        elif stripe.any() and glove.any():
            g = _cent(glove)
            joints['wrist_' + s] = _pt(*_closest(stripe, g[0], g[1]), False, 'stripe-near-glove')
        elif glove.any():
            # no sleeve: the glove edge toward the neck, marked estimated
            if neck is not None:
                joints['wrist_' + s] = _pt(*_closest(glove, neck[0], neck[1]), True, 'glove-edge')
        elif fore.any() and sh is not None:
            xs, ys = _xy(fore)
            i = np.argmax((xs + 0.5 - sh['x']) ** 2 + (ys + 0.5 - sh['y']) ** 2)
            joints['wrist_' + s] = _pt(xs[i] + 0.5, ys[i] + 0.5, True, 'fore-end')
        wr = joints.get('wrist_' + s)
        if stripe.any():
            joints['elbow_' + s] = _pt(*_cent(stripe), False, 'arm-stripe')
        elif upper.any() and fore.any() and sh is not None:
            # junction: distal upper-arm pixel and proximal forearm pixel
            if sh is not None:
                a = _xy(upper)
                i = np.argmax((a[0] + 0.5 - sh['x']) ** 2 + (a[1] + 0.5 - sh['y']) ** 2)
                b = _xy(fore)
                j = np.argmin((b[0] + 0.5 - (a[0][i] + 0.5)) ** 2 + (b[1] + 0.5 - (a[1][i] + 0.5)) ** 2)
                joints['elbow_' + s] = _pt((a[0][i] + b[0][j]) / 2 + 0.5, (a[1][i] + b[1][j]) / 2 + 0.5, False, 'upper-fore')
        elif sh is not None and wr is not None:
            joints['elbow_' + s] = _pt((sh['x'] + wr['x']) / 2, (sh['y'] + wr['y']) / 2, True, 'mid-arm')
        # the wrist is the far end of the arm. A glove on the near side of the elbow is the wrong blob.
        sh = joints.get('shoulder_' + s)
        el = joints.get('elbow_' + s)
        wr = joints.get('wrist_' + s)
        if sh is not None and el is not None and wr is not None:
            if _dist((wr['x'], wr['y']), (sh['x'], sh['y'])) + 0.6 < _dist((el['x'], el['y']), (sh['x'], sh['y'])):
                far = _farthest(comp, sh['x'], sh['y'])
                joints['wrist_' + s] = _pt(*far, False, 'sleeve-far')
        # a sleeve-end shoulder far from the neck is the top of a detached forearm, not the shoulder
        sh = joints.get('shoulder_' + s)
        if sh is not None and sh['how'] == 'sleeve-end' and neck is not None and _dist((sh['x'], sh['y']), neck) > 7:
            joints.pop('shoulder_' + s)
    have = {s for s in 'RL' if 'shoulder_' + s in joints}
    for s, pt in _shoulders_from_torso(M, neck, rvec, have, axis).items():
        joints['shoulder_' + s] = pt
    return joints

def _assign_legs(M, rvec, mid):
    """Pixels of each leg. Seeds are the labelled skates and pads; colour regions join the nearer seed.
    A side view with one skate still returns that one leg."""
    h, w = M['px'].shape
    seeds = {}
    for s in 'RL':
        m = M['skates'][s] | M['pad_' + s]
        if m.any():
            seeds[s] = _cent(m)
    legs = {s: dict(pants=np.zeros((h, w), bool), sock=np.zeros((h, w), bool),
                    skate=M['skates'][s], pad=M['pad_' + s]) for s in 'RL'}
    def give(mask, key, named):
        if not mask.any():
            return
        lab, n = ndi.label(mask)
        for i in range(1, n + 1):
            comp = lab == i
            side = None
            for s in 'RL':
                if named[s].any() and (comp & named[s]).sum() >= 1:
                    side = s
                    break
            if side is None and seeds:
                c = _cent(comp)
                side = min(seeds, key=lambda s: (c[0] - seeds[s][0]) ** 2 + (c[1] - seeds[s][1]) ** 2)
            elif side is None and rvec is not None and mid is not None:
                c = _cent(comp)
                side = 'R' if _side_value(c[0], c[1], mid, rvec) >= 0 else 'L'
            if side is None:
                continue
            legs[side][key] |= comp
    # named stripes can sit on a component; also split a single pants blob by side when both skates exist
    if len(seeds) == 2 and M['pants'].any():
        ys, xs = np.nonzero(M['pants'])
        dR = (xs + 0.5 - seeds['R'][0]) ** 2 + (ys + 0.5 - seeds['R'][1]) ** 2
        dL = (xs + 0.5 - seeds['L'][0]) ** 2 + (ys + 0.5 - seeds['L'][1]) ** 2
        # a pixel the named stripe claims stays on that side
        side = np.where(dR <= dL, 'R', 'L')
        for s in 'RL':
            claimed = M['pants_named'][s]
            if claimed.any():
                side[claimed[ys, xs]] = s
        for s in 'RL':
            legs[s]['pants'][ys[side == s], xs[side == s]] = True
    else:
        give(M['pants'], 'pants', M['pants_named'])
    if len(seeds) == 2 and M['sock'].any():
        ys, xs = np.nonzero(M['sock'])
        dR = (xs + 0.5 - seeds['R'][0]) ** 2 + (ys + 0.5 - seeds['R'][1]) ** 2
        dL = (xs + 0.5 - seeds['L'][0]) ** 2 + (ys + 0.5 - seeds['L'][1]) ** 2
        side = np.where(dR <= dL, 'R', 'L')
        for s in 'RL':
            claimed = M['socks_named'][s]
            if claimed.any():
                side[claimed[ys, xs]] = s
        for s in 'RL':
            legs[s]['sock'][ys[side == s], xs[side == s]] = True
    else:
        give(M['sock'], 'sock', M['socks_named'])
    return legs

def _legs(M, rvec, mid):
    joints = {}
    legs = _assign_legs(M, rvec, mid)
    for s, L in legs.items():
        pants, sock, skate, pad = L['pants'], L['sock'], L['skate'], L['pad']
        if not (pants.any() or sock.any() or skate.any() or pad.any()):
            continue
        # hip: top centre of this thigh. The pant stripe is the seam, so it is not the target.
        hip_m = pants
        if pad.any() and (not pants.any() or _cent(pad)[1] < _cent(pants)[1] - 1):
            hip_m = pad
        if hip_m.any():
            xs, ys = _xy(hip_m)
            top = ys.min()
            band = ys <= top + 2
            # keep the lateral half of that top band (away from the other leg) when the band is wide
            joints['hip_' + s] = _pt(xs[band].mean() + 0.5, ys[band].mean() + 0.5, False, 'thigh-top' if hip_m is pants else 'pad-top')
        # knee
        if pants.any() and sock.any() and _near(pants, sock, 2).any():
            boundary = _near(pants, sock, 1) | _near(sock, pants, 1)
            if not boundary.any():
                boundary = _near(pants, sock, 2) | _near(sock, pants, 2)
            joints['knee_' + s] = _pt(*_cent(boundary), False, 'hem')
        elif pad.any():
            xs, ys = _xy(pad)
            yk = ys.min() + 0.35 * (ys.max() - ys.min())
            band = np.abs(ys - yk) <= 1.2
            if not band.any():
                band = np.ones(len(ys), bool)
            joints['knee_' + s] = _pt(xs[band].mean() + 0.5, ys[band].mean() + 0.5, False, 'pad')
        elif pants.any() and skate.any():
            boundary = _near(pants, skate, 2)
            if boundary.any():
                joints['knee_' + s] = _pt(*_cent(boundary), True, 'pants-skate')
        # ankle: top of the boot
        if skate.any():
            xs, ys = _xy(skate & ~_colour(M['px'], BLADE_I)) if (skate & ~_colour(M['px'], BLADE_I)).any() else _xy(skate)
            top = ys.min()
            band = ys <= top + 1
            joints['ankle_' + s] = _pt(xs[band].mean() + 0.5, ys[band].mean() + 0.5, False, 'skate-top')
        elif sock.any():
            xs, ys = _xy(sock)
            bot = ys.max()
            band = ys >= bot - 1
            joints['ankle_' + s] = _pt(xs[band].mean() + 0.5, ys[band].mean() + 0.5, True, 'sock-end')
        elif pad.any():
            xs, ys = _xy(pad)
            bot = ys.max()
            band = ys >= bot - 1
            joints['ankle_' + s] = _pt(xs[band].mean() + 0.5, ys[band].mean() + 0.5, True, 'pad-end')
        hip, knee, ankle = joints.get('hip_' + s), joints.get('knee_' + s), joints.get('ankle_' + s)
        if hip and ankle and knee is None:
            joints['knee_' + s] = _pt(hip['x'] * 0.55 + ankle['x'] * 0.45, hip['y'] * 0.55 + ankle['y'] * 0.45, True, 'between-hip-ankle')
        # a knee or a hip that landed above the joint it hangs from is the wrong blob
        hip, knee, ankle = joints.get('hip_' + s), joints.get('knee_' + s), joints.get('ankle_' + s)
        if hip and knee and knee['y'] + 0.4 < hip['y']:
            joints.pop('knee_' + s, None)
        if knee and ankle and ankle['y'] + 0.4 < knee['y']:
            joints.pop('ankle_' + s, None)
    # a missing far leg in a side view: copy the measured leg, shifted one pixel along player's right, estimated
    if rvec is not None:
        for a, b in (('R', 'L'), ('L', 'R')):
            if 'hip_' + a in joints and 'hip_' + b not in joints and 'knee_' + a in joints:
                for name in ('hip', 'knee', 'ankle'):
                    src = joints.get(name + '_' + a)
                    if src is None:
                        continue
                    sign = 1.0 if b == 'R' else -1.0
                    joints[name + '_' + b] = _pt(src['x'] + sign * rvec[0] * 1.5, src['y'] + sign * rvec[1] * 1.5, True, 'other-leg')
    return joints

def _box(mask, pad=1):
    if mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return (int(xs.min()) - pad, int(ys.min()) - pad, int(xs.max()) + pad, int(ys.max()) + pad)

def _cut_box(mask, box):
    if box is None or not mask.any():
        return mask
    x0, y0, x1, y1 = box
    ys, xs = np.nonzero(mask)
    keep = ~((xs >= x0) & (xs <= x1) & (ys >= y0) & (ys <= y1))
    out = np.zeros(mask.shape, bool)
    out[ys[keep], xs[keep]] = True
    return out

def _cut_above(mask, y):
    if y is None or not mask.any():
        return mask
    ys, xs = np.nonzero(mask)
    keep = ys + 0.5 >= y
    out = np.zeros(mask.shape, bool)
    out[ys[keep], xs[keep]] = True
    return out

def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5

def _farthest(mask, x, y):
    xs, ys = _xy(mask)
    i = np.argmax((xs + 0.5 - x) ** 2 + (ys + 0.5 - y) ** 2)
    return float(xs[i]) + 0.5, float(ys[i]) + 0.5

def _skate_ok(mask, shape):
    """A skate box taller than about half the sprite and much taller than it is wide is not a boot.
    Frame 322's left skate is a one-pixel strip from the top of the sprite to the hands."""
    if mask is None or not mask.any():
        return False
    ys, xs = np.nonzero(mask)
    bh = int(ys.max() - ys.min() + 1)
    bw = int(xs.max() - xs.min() + 1)
    if bh > 0.45 * shape[0] and bh > 2.5 * max(bw, 1):
        return False
    return int(mask.sum()) >= 4

def _axis_unit(M, klass):
    """Unit screen vector from the head toward the pants (or the skates). None when it is too short to trust.
    y is downward. This is the body's own axis, not down the screen."""
    if klass == 'goalie' and M['mask'].any():
        head_m = M['mask']
    elif M['helmet'].any():
        head_m = M['helmet']
    elif M['face'].any():
        head_m = M['face']
    else:
        return None
    hc = _cent(head_m)
    far = None
    if M['pants'].any():
        far = _cent(M['pants'])
    else:
        pts = []
        for s in 'RL':
            if _skate_ok(M['skates'][s], M['px'].shape):
                pts.append(_cent(M['skates'][s]))
        if pts:
            far = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        elif M['pad'].any():
            far = _cent(M['pad'])
    if far is None or hc is None:
        return None
    v = np.array([far[0] - hc[0], far[1] - hc[1]], float)
    n = float(np.hypot(v[0], v[1]))
    if n < 3.0:
        return None
    return v / n

def _proj_pts(mask, axis):
    ys, xs = np.nonzero(mask)
    p = np.stack([xs.astype(float) + 0.5, ys.astype(float) + 0.5], 1)
    t = p @ np.asarray(axis, float)
    return p, t

def _end_centroid(mask, axis, toward_head, frac=0.40):
    """Centroid of the `frac` of the mask nearest the head (low projection) or nearest the feet."""
    if mask is None or not mask.any():
        return None
    p, t = _proj_pts(mask, axis)
    if toward_head:
        cut = np.percentile(t, frac * 100.0)
        keep = p[t <= cut + 1e-6]
    else:
        cut = np.percentile(t, (1.0 - frac) * 100.0)
        keep = p[t >= cut - 1e-6]
    if len(keep) < 1:
        keep = p
    return float(keep[:, 0].mean()), float(keep[:, 1].mean())

def _band_end(mask, axis, toward_head, tol):
    """Centroid of the pixels within `tol` of the head end or the feet end of the mask."""
    if mask is None or not mask.any():
        return None
    p, t = _proj_pts(mask, axis)
    if toward_head:
        band = t <= (t.min() + tol)
    else:
        band = t >= (t.max() - tol)
    if not band.any():
        band = np.ones(len(t), bool)
    return float(p[band, 0].mean()), float(p[band, 1].mean())

def _t_of(pt, axis):
    return float(pt['x']) * float(axis[0]) + float(pt['y']) * float(axis[1])

def _cut_head_side(mask, axis, t_cut):
    """Drop pixels nearer the head than t_cut. The waist stays; the helmet does not become a thigh."""
    if t_cut is None or not mask.any():
        return mask
    ys, xs = np.nonzero(mask)
    t = (xs.astype(float) + 0.5) * float(axis[0]) + (ys.astype(float) + 0.5) * float(axis[1])
    keep = t >= t_cut
    out = np.zeros(mask.shape, bool)
    out[ys[keep], xs[keep]] = True
    return out

def _head_neck_along(M, klass, axis):
    """Head and neck along the body axis. The chin is the head end toward the body, not the bottom of the screen."""
    mask = M['mask']
    helmet = _largest(M['helmet']) if M['helmet'].any() else M['helmet']
    face = M['face']
    ax = np.asarray(axis, float)
    if klass == 'goalie' and mask.any():
        p, t = _proj_pts(mask, ax)
        # the cage, not a dangling bib: the 75% of the mask toward the top of the head
        t1 = float(t.min() + 0.75 * (t.max() - t.min()))
        band = t <= t1
        if band.sum() < 2:
            band = np.ones(len(t), bool)
        hx, hy = float(p[band, 0].mean()), float(p[band, 1].mean())
        chin_t = float(t[band].max())
        chin = p[band][np.argmax(t[band])]
        head = _pt(hx, hy, False, 'mask')
    elif helmet.any():
        p, t = _proj_pts(helmet, ax)
        top = _end_centroid(helmet, ax, True, 0.25)
        chin_src = helmet
        if face.any():
            near = face & ndi.binary_dilation(helmet, iterations=3)
            if near.any():
                chin_src = near
        chin = _end_centroid(chin_src, ax, False, 0.20)
        hx = (top[0] + chin[0]) / 2.0
        hy = (top[1] + chin[1]) / 2.0
        head = _pt(hx, hy, False, 'helmet' if not face.any() else 'helmet-face')
        chin_t = chin[0] * ax[0] + chin[1] * ax[1]
    else:
        return None, None
    torso = M['yoke'] if M['yoke'].any() else M['torso']
    if torso.any():
        nx, ny = _end_centroid(torso, ax, True, 0.40)
    else:
        nx, ny = head['x'] + ax[0], head['y'] + ax[1]
    # the neck is just past the chin toward the body, not back inside the helmet
    if (nx - chin[0]) * ax[0] + (ny - chin[1]) * ax[1] < 0.4:
        nx = float(chin[0]) + float(ax[0]) * 1.0
        ny = float(chin[1]) + float(ax[1]) * 1.0
    neck = _pt(nx, ny, False, 'along-axis')
    return head, neck

def _legs_along(M, rvec, mid, axis):
    """Same joints as _legs, measured along `axis` (head toward feet) instead of down the screen."""
    joints = {}
    shape = M['px'].shape
    skates = {}
    for s in 'RL':
        m = M['skates'][s]
        skates[s] = m if _skate_ok(m, shape) else np.zeros(shape, bool)
    saved = M['skates']
    M['skates'] = skates
    try:
        legs = _assign_legs(M, rvec, mid)
    finally:
        M['skates'] = saved
    ax = np.asarray(axis, float)
    for s, L in legs.items():
        pants, sock, skate, pad = L['pants'], L['sock'], L['skate'], L['pad']
        # the copied skate may be the bad strip; do not hang an ankle on it
        if skate.any() and not _skate_ok(skate, shape):
            skate = np.zeros(shape, bool)
        if not (pants.any() or sock.any() or skate.any() or pad.any()):
            continue
        hip_m = pants
        # a pad that reaches closer to the head than the pants do is the thigh
        if pad.any() and (not pants.any() or _t_of(_pt(*_cent(pad), False, ''), ax) < _t_of(_pt(*_cent(pants), False, ''), ax) - 1):
            hip_m = pad
        if hip_m.any():
            xy = _band_end(hip_m, ax, True, 2.0)
            how = 'axis-thigh' if hip_m is pants else 'axis-pad'
            joints['hip_' + s] = _pt(xy[0], xy[1], False, how)
        if pants.any() and sock.any() and _near(pants, sock, 2).any():
            boundary = _near(pants, sock, 1) | _near(sock, pants, 1)
            if not boundary.any():
                boundary = _near(pants, sock, 2) | _near(sock, pants, 2)
            joints['knee_' + s] = _pt(*_cent(boundary), False, 'hem')
        elif pad.any():
            p, t = _proj_pts(pad, ax)
            yk = float(t.min() + 0.35 * (t.max() - t.min()))
            band = np.abs(t - yk) <= 1.2
            if not band.any():
                band = np.ones(len(t), bool)
            joints['knee_' + s] = _pt(float(p[band, 0].mean()), float(p[band, 1].mean()), False, 'pad')
        elif pants.any() and skate.any():
            boundary = _near(pants, skate, 2)
            if boundary.any():
                joints['knee_' + s] = _pt(*_cent(boundary), True, 'pants-skate')
        boot = skate & ~_colour(M['px'], BLADE_I)
        if skate.any() and not boot.any():
            boot = skate
        # a skate on the head side of the hip is not this leg's boot (frame 322's compact blob sits by the hands)
        if boot.any() and 'hip_' + s in joints:
            bc = _cent(boot)
            if _t_of(_pt(bc[0], bc[1], False, ''), ax) + 1.0 < _t_of(joints['hip_' + s], ax):
                boot = np.zeros(shape, bool)
        if boot.any():
            xy = _band_end(boot, ax, True, 1.0)
            joints['ankle_' + s] = _pt(xy[0], xy[1], False, 'axis-skate')
        elif sock.any():
            xy = _band_end(sock, ax, False, 1.0)
            joints['ankle_' + s] = _pt(xy[0], xy[1], True, 'axis-sock')
        elif pad.any():
            xy = _band_end(pad, ax, False, 1.0)
            joints['ankle_' + s] = _pt(xy[0], xy[1], True, 'axis-pad')
        hip, knee, ankle = joints.get('hip_' + s), joints.get('knee_' + s), joints.get('ankle_' + s)
        if hip and ankle and knee is None:
            joints['knee_' + s] = _pt(hip['x'] * 0.55 + ankle['x'] * 0.45, hip['y'] * 0.55 + ankle['y'] * 0.45, True, 'between-hip-ankle')
        hip, knee, ankle = joints.get('hip_' + s), joints.get('knee_' + s), joints.get('ankle_' + s)
        # a knee nearer the head than the hip, or an ankle nearer the head than the knee, is the wrong blob
        if hip and knee and _t_of(knee, ax) + 0.4 < _t_of(hip, ax):
            joints.pop('knee_' + s, None)
        hip, knee, ankle = joints.get('hip_' + s), joints.get('knee_' + s), joints.get('ankle_' + s)
        if knee and ankle and _t_of(ankle, ax) + 0.4 < _t_of(knee, ax):
            joints.pop('ankle_' + s, None)
    if rvec is not None:
        for a, b in (('R', 'L'), ('L', 'R')):
            if 'hip_' + a in joints and 'hip_' + b not in joints and 'knee_' + a in joints:
                for name in ('hip', 'knee', 'ankle'):
                    src = joints.get(name + '_' + a)
                    if src is None:
                        continue
                    sign = 1.0 if b == 'R' else -1.0
                    joints[name + '_' + b] = _pt(src['x'] + sign * rvec[0] * 1.5, src['y'] + sign * rvec[1] * 1.5, True, 'other-leg')
    return joints

def _head_neck(M, klass):
    mask = M['mask']
    helmet = _largest(M['helmet']) if M['helmet'].any() else M['helmet']
    face = M['face']
    if klass == 'goalie' and mask.any():
        xs, ys = _xy(mask)
        # the cage, not a dangling bib: use the top 75% of the mask box
        y1 = ys.min() + 0.75 * (ys.max() - ys.min() + 1)
        band = ys <= y1
        hx = float(xs[band].mean()) + 0.5
        hy = (float(ys.min()) + float(min(ys.max(), y1))) / 2 + 0.5
        head = _pt(hx, hy, False, 'mask')
        chin_y = float(ys[band].max()) + 0.5
    elif helmet.any():
        xs, ys = _xy(helmet)
        top = float(ys.min())
        if face.any():
            # face pixels that belong to this head: near the helmet, in the upper half of the body
            near = face & ndi.binary_dilation(helmet, iterations=3)
            if near.any():
                chin = float(np.nonzero(near)[0].max())
            else:
                chin = float(ys.max())
        else:
            chin = float(ys.max())
        hx = float(np.median(xs)) + 0.5
        hy = (top + chin) / 2 + 0.5
        head = _pt(hx, hy, False, 'helmet' if not face.any() else 'helmet-face')
        chin_y = chin + 0.5
    else:
        return None, None
    # neck: just under the chin, on the yoke midline
    torso = M['yoke'] if M['yoke'].any() else M['torso']
    ny = chin_y + 1.0
    nx = head['x']
    if torso.any():
        xs, ys = _xy(torso)
        # the neck is under the head, not at the middle of a leaning torso
        band = (np.abs((ys + 0.5) - ny) <= 2.0) & (np.abs((xs + 0.5) - head['x']) <= 4.0)
        if band.sum() >= 2:
            nx = float(np.median(xs[band])) + 0.5
        ny = max(ny, chin_y + 0.4)
    neck = _pt(nx, ny, False, 'under-chin')
    return head, neck

def joints_of(f):
    """Joint dict for one 95 PC frame, or None when the frame is not a player or a goalie."""
    f = int(f)
    klass = TF.klass('95PC', f)
    if klass not in ('player', 'goalie'):
        return None
    direction = TF.direction('95PC', f)
    orient = TF.orientation('95PC', f)
    M = body_masks(f)
    if not (M['helmet'].any() or M['mask'].any() or M['pants'].any() or M['upper'].any()):
        return None
    # upright keeps the screen-down rules. Anything else is measured along the body.
    # A missing orientation is not a guess: it stays on the upright path.
    axis = _axis_unit(M, klass) if orient in ('face_down', 'face_up', 'in_between') else None
    head, neck = _head_neck_along(M, klass, axis) if axis is not None else _head_neck(M, klass)
    # mask paint uses pants and sock colours. It is not a thigh. Limb colours inside the head box are not limbs.
    head_m = M['mask'] if klass == 'goalie' and M['mask'].any() else (M['helmet'] | M['face'])
    box = _box(head_m, 1)
    for k in ('pants', 'sock', 'upper', 'fore', 'stripe'):
        M[k] = _cut_box(M[k], box)
    if neck and axis is None:
        for k in ('pants', 'sock'):
            M[k] = _cut_above(M[k], neck['y'] + 2.0)
    elif neck and axis is not None:
        t_cut = _t_of(neck, axis) + 1.0
        for k in ('pants', 'sock'):
            M[k] = _cut_head_side(M[k], axis, t_cut)
    mid = _midline(M)
    rvec = right_vector(direction)
    J = {}
    if head:
        J['head'] = head
    if neck:
        J['neck'] = neck
    neck_xy = (neck['x'], neck['y']) if neck else None
    mid_xy = (mid[0], mid[1]) if mid else None
    J.update(_arms(M, neck_xy, rvec, mid_xy, axis))
    if axis is None:
        J.update(_legs(M, rvec, mid_xy))
    else:
        J.update(_legs_along(M, rvec, mid_xy, axis))
    if neck:
        for s in 'RL':
            hip = J.get('hip_' + s)
            if hip is None:
                continue
            # upright: a hip above the neck is the wrong blob. Along the axis: a hip on the head side of the neck is.
            wrong = hip['y'] < neck['y'] + 3 if axis is None else _t_of(hip, axis) + 1.0 < _t_of(neck, axis)
            if wrong:
                for name in ('hip', 'knee', 'ankle'):
                    J.pop(name + '_' + s, None)
    return dict(frame=f, direction=direction, orientation=orient, klass=klass,
                human={k: TF.is_final('95PC', f, k) for k in ('direction', 'orientation', 'class')},
                joints=J)

def all_joints():
    frames = _frames()['frames']
    out = {}
    for k in frames:
        rec = joints_of(int(k))
        if rec and rec['joints']:
            out[str(int(k))] = rec
    return out

def main():
    data = all_joints()
    doc = dict(format='nhl-joints95', about=__doc__,
               coords='sprite pixels, top-left origin, y down, pixel centres',
               review=REVIEW, n=len(data), frames=data)
    path = os.path.join(ROOT, 'data', 'joints95.json')
    json.dump(doc, open(path, 'w'), indent=1)
    open(path, 'a').write('\n')
    # upright controls keep hip, knee, ankle in screen order. A frame that is not upright
    # keeps that order along the body axis (head toward the feet), which is not screen y.
    bad = []
    for f in (0, 369, 184, 306, 314, 322):
        rec = data[str(f)]
        J = rec['joints']
        along = rec['orientation'] in ('face_down', 'face_up', 'in_between') and 'head' in J
        axis = None
        if along:
            ends = [J[k] for k in ('ankle_R', 'ankle_L', 'hip_R', 'hip_L') if k in J]
            if ends:
                head = J['head']
                far = max(ends, key=lambda p: (p['x'] - head['x']) ** 2 + (p['y'] - head['y']) ** 2)
                v = np.array([far['x'] - head['x'], far['y'] - head['y']], float)
                nrm = float(np.hypot(v[0], v[1]))
                if nrm >= 2:
                    axis = v / nrm
        for chain in (('hip_R', 'knee_R', 'ankle_R'), ('hip_L', 'knee_L', 'ankle_L')):
            if all(n in J for n in chain):
                if axis is None:
                    ys = [J[n]['y'] for n in chain]
                    if ys != sorted(ys):
                        bad.append((f, chain, [round(y, 1) for y in ys]))
                else:
                    ts = [_t_of(J[n], axis) for n in chain]
                    if any(ts[i] > ts[i + 1] + 0.4 for i in range(len(ts) - 1)):
                        bad.append((f, chain, [round(t, 1) for t in ts]))
        for s in 'RL':
            sh, el, wr = (J.get(n + '_' + s) for n in ('shoulder', 'elbow', 'wrist'))
            if sh and el and wr:
                d = lambda a, b: ((a['x'] - b['x']) ** 2 + (a['y'] - b['y']) ** 2) ** 0.5
                if d(wr, sh) + 0.8 < d(el, sh):
                    bad.append((f, 'wrist-behind-elbow', s))
        if along:
            for s in 'RL':
                an = J.get('ankle_' + s)
                for w in ('wrist_R', 'wrist_L'):
                    if an and w in J and _dist((an['x'], an['y']), (J[w]['x'], J[w]['y'])) < 3:
                        bad.append((f, 'ankle-on-hand', s, w))
    J = data['306']['joints']
    if 'ankle_R' not in J or 'ankle_L' not in J:
        bad.append((306, 'legs', sorted(J)))
    if 'wrist_R' in J and 'shoulder_R' in J and not J['wrist_R']['y'] < J['shoulder_R']['y']:
        bad.append((306, 'arms-up', (J['wrist_R']['y'], J['shoulder_R']['y'])))
    print(len(data), 'frames', path)
    n14 = sum(1 for r in data.values() if all(j in r['joints'] for j in JOINTS))
    nsh = sum(1 for r in data.values() if 'shoulder_R' in r['joints'] and 'shoulder_L' in r['joints'])
    print('both shoulders', nsh, '/', len(data), '  all 14 joints', n14)
    print('review checks', 'ok' if not bad else bad)
    for f in REVIEW:
        J = data[str(f)]['joints']
        miss = [j for j in JOINTS if j not in J]
        est = [j for j, v in J.items() if v['est']]
        print(f, data[str(f)]['direction'], data[str(f)]['orientation'], data[str(f)]['klass'],
              'missing', miss or '-', 'estimated', est or '-')

if __name__ == '__main__':
    main()
