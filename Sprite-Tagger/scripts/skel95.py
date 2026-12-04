"""Pixel-first skeletons for 95 PC.

The 2D joints are read off the sprite. Colour zones and the tagger's final
part masks say which pixels a joint may sit on. A bone that would cross
palette 255 is moved onto the limb until it does not. The eight facings of
one pose are one 3D pose: screen motion across the turntable solves left,
right and depth. Each frame then takes a small nudge so the joint sits on
its own pixels. The model is fitted to that skeleton.
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), '3D-Player-Model-EXPERIMENTAL', 'scripts'))
import tmpl
import fit_joints95 as FJ
import joints95 as J95
import tags_final as TF
import warp95 as W
import zones95 as Z
import overlay95 as OV
import model_compare95 as MC

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'docs', 'tilt', 'anim')
MASK_I = {189, 185, 186, 184, 187, 164, 0, 188}
HEAD_I = {190, 191}
FACE_I = {133, 134, 135, 140}
STICK_I = {136}
BLADE_I = {8, 11, 17, 28, 30, 31}
# Known dual-use indices. They are flagged, not treated as a new zone.
EXCEPTIONS = {
    0: 'shared by skates, gloves, stick tape and eyes',
    164: 'pads and gmask6',
    177: 'pants dark and gmask2',
}
JOINTS = ['head', 'neck',
          'shoulder_R', 'elbow_R', 'wrist_R', 'shoulder_L', 'elbow_L', 'wrist_L',
          'hip_R', 'knee_R', 'ankle_R', 'hip_L', 'knee_L', 'ankle_L',
          'stick_grip', 'stick_tip']
BONES = [
    ('neck', 'head'),
    ('neck', 'shoulder_R'), ('shoulder_R', 'elbow_R'), ('elbow_R', 'wrist_R'),
    ('neck', 'shoulder_L'), ('shoulder_L', 'elbow_L'), ('elbow_L', 'wrist_L'),
    ('neck', 'hip_R'), ('hip_R', 'knee_R'), ('knee_R', 'ankle_R'),
    ('neck', 'hip_L'), ('hip_L', 'knee_L'), ('knee_L', 'ankle_L'),
    ('wrist_R', 'stick_grip'), ('stick_grip', 'stick_tip'),
]
MODEL = {
    'head': 'head', 'neck': 'neck',
    'shoulder_R': 'R shoulder', 'elbow_R': 'R elbow', 'wrist_R': 'R glove',
    'shoulder_L': 'L shoulder', 'elbow_L': 'L elbow', 'wrist_L': 'L glove',
    'hip_R': 'R hip', 'knee_R': 'R knee', 'ankle_R': 'R ankle',
    'hip_L': 'L hip', 'knee_L': 'L knee', 'ankle_L': 'L ankle',
    'stick_grip': 'stick butt', 'stick_tip': 'stick toe',
}
PHI = math.radians(FJ.PHI)


def _pix(x, y):
    return int(math.floor(x)), int(math.floor(y))


def _on(px, x, y, mask=None):
    xi, yi = _pix(x, y)
    h, w = px.shape
    if not (0 <= yi < h and 0 <= xi < w) or int(px[yi, xi]) == 255:
        return False
    if mask is None:
        return True
    return bool(mask[yi, xi])


def _clear(px, a, b):
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1])))
    h, w = px.shape
    bad = 0
    for i in range(n + 1):
        t = i / float(n)
        if not _on(px, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t):
            bad += 1
    return bad


def _named(P, names, shape):
    m = np.zeros(shape, bool)
    for n in names:
        if n in P:
            m |= P[n]
    return m


def masks_of(f, px, lab):
    h, w = px.shape
    P = J95._parts(f, h, w)
    klass = TF.klass('95PC', f)
    glove = {s: _named(P, (('glove_' + s, 'blocker', 'hand_' + s) if s == 'R'
                           else ('glove_' + s, 'catcher', 'hand_' + s)), (h, w))
             for s in 'RL'}
    for s in 'RL':
        if int(glove[s].sum()) < 3:
            glove[s] = lab == 4
    skate = {}
    for s in 'RL':
        skate[s] = _named(P, ('skate_' + s, 'skate_blade_' + s), (h, w))
        if int(skate[s].sum()) < 3:
            skate[s] = lab == 7
    sleeve = lab == 3
    pants = lab == 5
    torso = lab == 2
    if klass == 'goalie':
        head = np.isin(px, list(MASK_I | HEAD_I | FACE_I)) | (lab == 0)
    else:
        head = np.isin(px, list(HEAD_I | FACE_I)) | (lab == 0)
    stick = np.zeros((h, w), bool)
    for n, m in P.items():
        if str(n).startswith('stick'):
            stick |= m
    stick |= np.isin(px, list(STICK_I | BLADE_I)) & (lab == 8)
    stick |= px == 136
    return dict(glove=glove, skate=skate, sleeve=sleeve, pants=pants, torso=torso,
                head=head, stick=stick, lab=lab)


def _want(M, name):
    if name == 'head':
        return M['head']
    if name == 'neck':
        return M['torso'] | M['head']
    if name.startswith('wrist'):
        return M['glove'][name[-1]]
    if name.startswith('ankle'):
        return M['skate'][name[-1]]
    if name.startswith('elbow') or name.startswith('shoulder'):
        return M['sleeve']
    if name.startswith('hip') or name.startswith('knee'):
        return M['pants'] | M['skate'][name[-1]]
    if name.startswith('stick'):
        return M['stick']
    return None


def _best(px, mask, prefer, parent):
    """A mask pixel close to prefer whose segment from parent stays on the sprite."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    cx = xs.astype(float) + 0.5
    cy = ys.astype(float) + 0.5
    dist = (cx - prefer[0]) ** 2 + (cy - prefer[1]) ** 2
    order = np.argsort(dist)
    # The nearest few hundred are enough; the limb is small.
    for i in order[:400]:
        pt = (float(cx[i]), float(cy[i]))
        if parent is not None and _clear(px, parent, pt):
            continue
        return pt
    return None


def _put(J, name, pt, inferred, how):
    J[name] = dict(x=round(pt[0], 2), y=round(pt[1], 2), est=bool(inferred), how=how)


def _repair_joint(px, J, name, mask, parent_name):
    if name not in J or mask is None or int(mask.sum()) == 0:
        return
    cur = (J[name]['x'], J[name]['y'])
    parent = (J[parent_name]['x'], J[parent_name]['y']) if parent_name in J else None
    on = _on(px, cur[0], cur[1], mask)
    clear = parent is None or _clear(px, parent, cur) == 0
    if on and clear:
        return
    pt = _best(px, mask, cur, parent)
    if pt is None and parent is not None:
        pt = _best(px, mask, cur, None)
        if pt is not None and _clear(px, parent, pt):
            # No zone pixel keeps the bone on the sprite. Park it on the
            # last opaque step from the parent toward that pixel.
            n = max(1, int(math.hypot(pt[0] - parent[0], pt[1] - parent[1])))
            last = parent
            for i in range(1, n + 1):
                t = i / float(n)
                q = (parent[0] + (pt[0] - parent[0]) * t, parent[1] + (pt[1] - parent[1]) * t)
                if not _on(px, q[0], q[1]):
                    break
                last = q
            pt = last
            _put(J, name, pt, True, 'inferred-on-sprite')
            return
    if pt is None:
        _put(J, name, cur, True, 'inferred-unmoved')
        return
    # A pixel on the joint's own zone was read, not guessed.
    _put(J, name, pt, False, 'zone')


def stick_of(px, M, J):
    m = M['stick']
    if int(m.sum()) < 4:
        return
    ys, xs = np.nonzero(m)
    pts = np.stack([xs.astype(float) + 0.5, ys.astype(float) + 0.5], 1)
    # Ends of the stick: the pair farthest apart, grip nearer a hand.
    i0 = int(np.argmin(pts[:, 1]))
    d = ((pts - pts[i0]) ** 2).sum(1)
    tip = pts[int(np.argmax(d))]
    grip_seed = tip
    hands = [J[n] for n in ('wrist_R', 'wrist_L') if n in J]
    if hands:
        h = np.array([[p['x'], p['y']] for p in hands], float)
        k = int(np.argmin(((pts[:, None, :] - h[None, :, :]) ** 2).sum(2).min(1)))
        grip_seed = pts[k]
        far = ((pts - grip_seed) ** 2).sum(1)
        tip = pts[int(np.argmax(far))]
    parent = (J['wrist_R']['x'], J['wrist_R']['y']) if 'wrist_R' in J else None
    grip = _best(px, m, (float(grip_seed[0]), float(grip_seed[1])), parent)
    gap = False
    if grip is None or (parent is not None and _clear(px, parent, grip)):
        # The shaft does not touch the hand. Keep the grip on the stick and
        # do not draw a bone across the gap.
        grip = (float(grip_seed[0]), float(grip_seed[1]))
        gap = parent is not None
    tip_pt = _best(px, m, (float(tip[0]), float(tip[1])), grip)
    if tip_pt is None:
        tip_pt = (float(tip[0]), float(tip[1]))
    _put(J, 'stick_grip', grip, gap, 'stick-gap' if gap else 'stick')
    _put(J, 'stick_tip', tip_pt, False, 'stick')


def frame_joints(f):
    f = int(f)
    rec = J95.joints_of(f)
    if not rec:
        return None
    px = J95.sprite(f)
    lab = FJ.labels(f)
    M = masks_of(f, px, lab)
    J = {k: dict(v) for k, v in rec['joints'].items()}
    order = [
        ('head', None), ('neck', 'head'),
        ('shoulder_R', 'neck'), ('elbow_R', 'shoulder_R'), ('wrist_R', 'elbow_R'),
        ('shoulder_L', 'neck'), ('elbow_L', 'shoulder_L'), ('wrist_L', 'elbow_L'),
        ('hip_R', 'neck'), ('knee_R', 'hip_R'), ('ankle_R', 'knee_R'),
        ('hip_L', 'neck'), ('knee_L', 'hip_L'), ('ankle_L', 'knee_L'),
    ]
    for name, parent in order:
        _repair_joint(px, J, name, _want(M, name), parent)
    # Hands must be on the glove, feet on the skate, even if the first pass
    # parked them on the sleeve or the sock.
    for s in 'RL':
        _repair_joint(px, J, 'wrist_' + s, M['glove'][s], 'elbow_' + s)
        _repair_joint(px, J, 'ankle_' + s, M['skate'][s], 'knee_' + s)
    stick_of(px, M, J)
    return J


def bone_pixels(px, J):
    bad = 0
    drawn = 0
    seen = set()
    for a, b in BONES:
        if a not in J or b not in J:
            continue
        if (a, b) == ('wrist_R', 'stick_grip') and J.get('stick_grip', {}).get('how') == 'stick-gap':
            continue
        ax, ay = J[a]['x'], J[a]['y']
        bx, by = J[b]['x'], J[b]['y']
        n = max(1, int(math.hypot(bx - ax, by - ay)))
        for i in range(n + 1):
            t = i / float(n)
            key = _pix(ax + (bx - ax) * t, ay + (by - ay) * t)
            if key in seen:
                continue
            seen.add(key)
            drawn += 1
            if not _on(px, key[0] + 0.5, key[1] + 0.5):
                bad += 1
    return bad, drawn


def zone_hits(px, J, M):
    hit = 0
    n = 0
    flags = []
    for name, p in J.items():
        if name.startswith('stick'):
            mask = M['stick']
        else:
            mask = _want(M, name)
        n += 1
        xi, yi = _pix(p['x'], p['y'])
        if _on(px, p['x'], p['y'], mask):
            hit += 1
        if 0 <= yi < px.shape[0] and 0 <= xi < px.shape[1]:
            idx = int(px[yi, xi])
            if idx in EXCEPTIONS and name in ('head', 'wrist_R', 'wrist_L', 'ankle_R', 'ankle_L'):
                flags.append(dict(joint=name, index=idx, note=EXCEPTIONS[idx]))
    return hit, n, flags


def _project_rel(xyz, d):
    th = math.radians(45 * int(d))
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(PHI), math.sin(PHI)
    x, y, z = xyz
    sx = x * c + z * s
    w = -x * s + z * c
    sy = -(y * cp + w * sp)
    return sx, sy


def solve_pose(views):
    """One 3D point per joint from the eight facings. Neck is the origin."""
    names = [n for n in JOINTS if n != 'neck']
    acc = {n: [] for n in names}
    necks = {}
    for f, d, J in views:
        if 'neck' not in J:
            continue
        necks[(f, d)] = (J['neck']['x'], J['neck']['y'])
        for n in names:
            if n not in J or J[n].get('est'):
                continue
            acc[n].append((d, J[n]['x'] - J['neck']['x'], J[n]['y'] - J['neck']['y']))
    xyz = {'neck': np.zeros(3)}
    for n, obs in acc.items():
        if len(obs) < 2:
            xyz[n] = None
            continue
        A, b = [], []
        cp, sp = math.cos(PHI), math.sin(PHI)
        for d, sx, sy in obs:
            th = math.radians(45 * int(d))
            c, s = math.cos(th), math.sin(th)
            A.append([c, 0.0, s])
            b.append(sx)
            A.append([s * sp, -cp, -c * sp])
            b.append(sy)
        xyz[n] = np.linalg.lstsq(np.asarray(A, float), np.asarray(b, float), rcond=None)[0]
    return xyz


def average_lengths(poses):
    """Median bone length, in the solved 3D, across poses."""
    keys = [('neck', 'head'), ('neck', 'shoulder_R'), ('shoulder_R', 'elbow_R'), ('elbow_R', 'wrist_R'),
            ('neck', 'shoulder_L'), ('shoulder_L', 'elbow_L'), ('elbow_L', 'wrist_L'),
            ('neck', 'hip_R'), ('hip_R', 'knee_R'), ('knee_R', 'ankle_R'),
            ('neck', 'hip_L'), ('hip_L', 'knee_L'), ('knee_L', 'ankle_L')]
    cols = {k: [] for k in keys}
    for xyz in poses:
        for a, b in keys:
            if xyz.get(a) is None or xyz.get(b) is None:
                continue
            cols[(a, b)].append(float(np.linalg.norm(xyz[b] - xyz[a])))
    return {('%s-%s' % k): round(float(np.median(v)), 3) for k, v in cols.items() if v}


def _dir_angles(vec, sgn):
    x, y, z = [float(v) for v in vec]
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    x, y, z = x / n, y / n, z / n
    s2 = max(-1.0, min(1.0, sgn * x))
    a2 = math.degrees(math.asin(s2))
    c2 = math.cos(math.radians(a2))
    if abs(c2) < 1e-3:
        a1 = 0.0 if y < 0 else 170.0
    else:
        a1 = math.degrees(math.atan2(z / c2, -y / c2))
    return a1, a2


def pose_from_xyz(base, xyz):
    """Write the solved directions into a model parameter vector. Lengths stay in band."""
    x = np.array(base, float, copy=True)
    ni = {n: i for i, n in enumerate(tmpl.NAMES)}

    def put(name, val):
        if name in ni:
            x[ni[name]] = float(val)

    def bone(a, b):
        if xyz.get(a) is None or xyz.get(b) is None:
            return None
        return xyz[b] - xyz[a]

    spine = bone('neck', 'neck')
    # Neck is the origin. Hips sit below it.
    hip = None
    for n in ('hip_R', 'hip_L'):
        if xyz.get(n) is not None:
            hip = xyz[n] if hip is None else hip + xyz[n]
    if hip is not None:
        hip = hip / 2.0
        put('lean', math.degrees(math.atan2(float(hip[2]), float(-hip[1] if hip[1] != 0 else -1))))
        put('Lt', float(np.linalg.norm(hip)))
    for s, sgn in (('R', 1.0), ('L', -1.0)):
        up = bone('shoulder_' + s, 'elbow_' + s)
        fo = bone('elbow_' + s, 'wrist_' + s)
        th = bone('hip_' + s, 'knee_' + s)
        sh = bone('knee_' + s, 'ankle_' + s)
        if up is not None:
            a1, a2 = _dir_angles(up, sgn)
            put(s + 'a1', a1)
            put(s + 'a2', a2)
            put('Lua', float(np.linalg.norm(up)))
        if fo is not None:
            a1, a2 = _dir_angles(fo, sgn)
            put(s + 'f1', a1)
            put(s + 'f2', a2)
            put('Lfa', float(np.linalg.norm(fo)))
        if th is not None:
            a1, a2 = _dir_angles(th, sgn)
            put(s + 'b1', a1)
            put(s + 'b2', a2)
            put('Lth', float(np.linalg.norm(th)))
        if sh is not None:
            a1, a2 = _dir_angles(sh, sgn)
            put(s + 'c1', a1)
            put(s + 'c2', a2)
            put('Lsh', float(np.linalg.norm(sh)))
    grip = bone('wrist_R', 'stick_tip')
    if grip is not None and xyz.get('wrist_R') is not None and xyz.get('stick_tip') is not None:
        v = xyz['stick_tip'] - xyz['wrist_R']
        # sa1, sa2 match tmpl's stick direction roughly: x ~ cos(sa1)*sin(sa2), y ~ sin(sa1)
        n = float(np.linalg.norm(v)) or 1.0
        v = v / n
        put('sa1', math.degrees(math.asin(max(-1.0, min(1.0, float(v[1]))))))
        put('sa2', math.degrees(math.atan2(float(v[0]), float(-v[2] if v[2] != 0 else -1))))
    # Skin radii back toward the sprite so the silhouette can sit inside it.
    for k in ('rua', 'rfa', 'rg', 'rth', 'rsh', 'rxw', 'rzw', 'rxc', 'rzc', 'rh'):
        if k in ni:
            x[ni[k]] *= 0.72
    return x


def align_off(x, f, d, J):
    """Translation that puts the projected model joints on the pixel joints."""
    mj, _ = tmpl.joints(np.asarray(x, float))
    ax, ay = FJ._OR[str(int(f))]
    names, pts, tgt = [], [], []
    for n, src in MODEL.items():
        if n not in J or src not in mj:
            continue
        names.append(src)
        tgt.append((J[n]['x'], J[n]['y']))
    if not names:
        return (0.0, 0.0)
    P = np.asarray([mj[n] for n in names], float)
    sx, sy, _ = FJ.project(P, int(d))
    dx = np.array([t[0] - (sx[i] + ax) for i, t in enumerate(tgt)])
    dy = np.array([t[1] - (sy[i] + ay) for i, t in enumerate(tgt)])
    return float(np.median(dx)), float(np.median(dy))


def joint_err(x, views):
    mj, _ = tmpl.joints(np.asarray(x, float))
    err = 0.0
    n = 0.0
    for f, d, J, _off in views:
        ax, ay = FJ._OR[str(int(f))]
        names, tgt, keys = [], [], []
        for nm, src in MODEL.items():
            if nm not in J or src not in mj:
                continue
            names.append(src)
            keys.append(nm)
            tgt.append((J[nm]['x'], J[nm]['y']))
        if not names:
            continue
        sx, sy, _ = FJ.project(np.asarray([mj[s] for s in names], float), int(d))
        dx = np.array([t[0] - (sx[i] + ax) for i, t in enumerate(tgt)])
        dy = np.array([t[1] - (sy[i] + ay) for i, t in enumerate(tgt)])
        ox, oy = float(np.median(dx)), float(np.median(dy))
        for i, nm in enumerate(keys):
            w = 3.0 if ('wrist' in nm or 'stick' in nm or 'ankle' in nm or 'knee' in nm) else 1.0
            err += w * (abs(dx[i] - ox) + abs(dy[i] - oy))
            n += w
    return err / max(n, 1)


def descend(x0, views, span=18.0, steps=(12.0, 6.0, 3.0)):
    x = np.array(x0, float, copy=True)
    ni = {n: i for i, n in enumerate(tmpl.NAMES)}
    names = ['lean', 'Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2',
             'Rb1', 'Rb2', 'Rc1', 'Rc2', 'Lb1', 'Lb2', 'Lc1', 'Lc2', 'sa1', 'sa2']
    base = {n: float(x[ni[n]]) for n in names if n in ni}
    best = joint_err(x, views)
    for _pass in range(8):
        improved = False
        for step in steps:
            for n in names:
                if n not in ni:
                    continue
                i = ni[n]
                cur = float(x[i])
                for trial in (cur - step, cur + step):
                    if abs(trial - base[n]) > span and n != 'lean':
                        continue
                    if n == 'lean' and not -90 <= trial <= 90:
                        continue
                    x[i] = trial
                    e = joint_err(x, views)
                    if e < best - 0.02:
                        best = e
                        cur = trial
                        improved = True
                    else:
                        x[i] = cur
        if not improved:
            break
    return x, best


def model_transparent(x, stick, f, d, off, goalie=False):
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    parts, Jn, p = tmpl.build(np.asarray(x, float), 0.7, None if goalie else stick)
    if goalie:
        Z.decorate(parts)
        tmpl.dress_goalie(parts)
        parts = [q for q in parts if 'stick' not in q['name']] + tmpl.goalie(Jn, p, 0.7)
    else:
        Z.decorate(parts)
    W.apply(parts, d, ax, ay, off, lab.shape, f)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    img = FJ.raster_parts(parts, cls, d, ax, ay, off, lab.shape)
    px = J95.sprite(f)
    return int(((img >= 0) & (px == 255)).sum())


def sheet(rows, path, title):
    pal = J95.palette()
    font, small = MC.font(22), MC.font(18)
    tiles = []
    for rec in rows:
        f = int(rec['frame'])
        px = J95.sprite(f)
        rgb = np.full(px.shape + (3,), 176, np.uint8)
        vis = px != 255
        rgb[vis] = pal[px[vis]]
        im = Image.fromarray(rgb).resize((px.shape[1] * 4, px.shape[0] * 4), Image.NEAREST)
        dr = ImageDraw.Draw(im)
        J = rec['joints']
        def pt(n):
            return J[n]['x'] * 4, J[n]['y'] * 4
        for a, b in BONES:
            if a in J and b in J and not ((a, b) == ('wrist_R', 'stick_grip') and J.get('stick_grip', {}).get('how') == 'stick-gap'):
                dr.line([pt(a), pt(b)], fill=(0, 90, 200), width=2)
        for n, p in J.items():
            x, y = pt(n)
            col = (0, 174, 239) if p.get('est') else (230, 159, 0)
            dr.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)
        tiles.append((rec, im))
    lab_w, head = 48, 52
    row_h = max(im.height for _, im in tiles) + 6
    width = lab_w + tiles[0][1].width + 12
    canvas = Image.new('RGB', (min(1000, width), head + row_h * len(tiles)), (255, 255, 255))
    drw = ImageDraw.Draw(canvas)
    drw.text((8, 4), title, font=font, fill=(0, 0, 80))
    drw.text((8, 28), '95 PC   orange on zone   cyan inferred', font=small, fill=(0, 0, 0))
    y = head
    for rec, im in tiles:
        drw.text((4, y + 8), rec['facing'], font=small, fill=(0, 0, 0))
        canvas.paste(im, (lab_w, y))
        y += row_h
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas.save(path)
    print(path, canvas.size)
    return canvas


def collect(spa):
    import anim95 as A
    out = []
    for si, step in enumerate(A.steps_of(spa)):
        views = []
        for f, d in step:
            J = frame_joints(f)
            if J:
                views.append((f, d, J))
        # Step 0 and step 2 of Celebrate are the same sprites. Solve once.
        if spa == 'PCSPA@3682' and si == 2:
            xyz = out[0]['xyz']
        else:
            xyz = solve_pose(views)
        out.append(dict(step=si, views=views, xyz=xyz))
    return out


def rows_of(group, anim):
    rows = []
    for block in group:
        xyz = block['xyz']
        for f, d, J in block['views']:
            px = J95.sprite(f)
            M = masks_of(f, px, FJ.labels(f))
            hit, n, flags = zone_hits(px, J, M)
            bad, drawn = bone_pixels(px, J)
            adj = {}
            if 'neck' in J:
                nx, ny = J['neck']['x'], J['neck']['y']
                for name, p in J.items():
                    if name == 'neck' or xyz.get(name) is None:
                        continue
                    sx, sy = _project_rel(xyz[name], d)
                    adj[name] = [round(p['x'] - (nx + sx), 2), round(p['y'] - (ny + sy), 2)]
            rows.append(dict(frame=int(f), dir=int(d), facing=J95.DIRS[d], anim=anim,
                             step=block['step'], joints=J,
                             joints_on_zone=hit, joints_n=n,
                             bones_transparent=bad, bone_pixels=drawn,
                             exceptions=flags, adjustment=adj,
                             inferred=[k for k, v in J.items() if v.get('est')]))
    return rows


def fit_group(group, base, goalie=False):
    """One pose per step, from that step's turntable, then a small per-frame nudge."""
    per = []
    x_last = np.array(base, float)
    for block in group:
        if block['step'] == 2 and not goalie:
            continue
        x = pose_from_xyz(base, block['xyz'])
        views = []
        for f, d, J in block['views']:
            off = align_off(x, f, d, J)
            views.append((f, d, J, off))
        x, _err = descend(x, views, span=50.0, steps=(20.0, 10.0, 5.0, 2.0))
        x_last = x
        for f, d, J, off in views:
            off = align_off(x, f, d, J)
            xf, e1 = descend(x, [(f, d, J, off)], span=30.0, steps=(15.0, 8.0, 4.0, 2.0))
            off = align_off(xf, f, d, J)
            st = None if goalie else FJ.solve_stick(xf, f, d)
            trans = model_transparent(xf, st, f, d, off, goalie)
            per.append(dict(frame=int(f), dir=int(d), off=[round(off[0], 2), round(off[1], 2)],
                            xv=xf.tolist(), stick=st, joint_px=round(e1, 2),
                            model_transparent=trans, step=block['step']))
    return x_last, per


def main():
    import anim95 as A
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    base = np.array(fit['xv'][0], float)
    cel = collect('PCSPA@3682')
    goal = collect('PCSPA@354')
    lengths = average_lengths([b['xyz'] for b in cel[:2]] + [goal[0]['xyz']])
    cel_rows = rows_of(cel, 'celebrate')
    goal_rows = rows_of(goal, 'goalie')
    # Sheets: one PNG per pose, all 8 directions. Not a GIF.
    by_step = {}
    for r in cel_rows:
        by_step.setdefault(r['step'], []).append(r)
    for si, rows in by_step.items():
        sheet(rows, os.path.join(OUT, 'celebrate_skel_s%d.png' % si),
              '95 PC   celebrate skeleton   step %d' % si)
    sheet(goal_rows, os.path.join(OUT, 'goalie_skel.png'), '95 PC   goalie skeleton')
    # Fit. Celebrate step 2 is the same sprites as step 0, so one pose covers both.
    gbase = np.array(fit.get('goalie_x') or base, float)
    xcel, per_c = fit_group(cel, base, False)
    xg, per_g = fit_group(goal, gbase, True)
    # Attach model metrics onto the pixel rows (step 2 uses step 0's fit).
    got = {(r['frame'], r['dir']): r for r in per_c}
    for r in cel_rows:
        m = got.get((r['frame'], r['dir']))
        if m:
            r['model_transparent'] = m['model_transparent']
            r['joint_px'] = m['joint_px']
            r['off'] = m['off']
    for r, m in zip(goal_rows, per_g):
        r['model_transparent'] = m['model_transparent']
        r['joint_px'] = m['joint_px']
        r['off'] = m['off']
    measured = []
    for m in per_c + per_g:
        try:
            extra = tmpl.goalie(*tmpl.joints(np.array(m['xv'], float))[:2], 0.7) if m in per_g else None
            rows, _img, _idx, info = OV.measure(
                m['frame'], np.array(m['xv'], float), m['stick'], m['dir'], tuple(m['off']),
                extra=extra, drop_stick=m in per_g)
            w = OV._worst(rows)
            measured.append(dict(frame=m['frame'], dir=m['dir'],
                                 worst=None if w is None else [w[0], round(w[1][0], 2), round(w[1][1], 2)],
                                 warp=round(float(info.get('warp', 0)), 2),
                                 model_transparent=m['model_transparent']))
        except Exception as e:
            measured.append(dict(frame=m['frame'], dir=m['dir'], error=str(e),
                                 model_transparent=m['model_transparent']))
    doc = dict(average=lengths,
               note='2D joints are read from the sprite zones and the tagger masks. '
                    'The 3D pose of a step is the turntable solve of its eight facings. '
                    'adjustment is the per-frame pixel nudge from that projection onto the zone. '
                    'bones_transparent counts bone pixels on palette 255. '
                    'model_transparent counts rendered model pixels on palette 255.',
               celebrate=[{k: v for k, v in r.items() if k != 'joints'} | {
                   'joints': {n: dict(x=p['x'], y=p['y'], est=p['est'], how=p['how']) for n, p in r['joints'].items()}
               } for r in cel_rows],
               goalie=[{k: v for k, v in r.items() if k != 'joints'} | {
                   'joints': {n: dict(x=p['x'], y=p['y'], est=p['est'], how=p['how']) for n, p in r['joints'].items()}
               } for r in goal_rows],
               fit=measured)
    # The dict-merge above needs the joints copied before the comprehension. Do it plainly.
    def dump(rows):
        out = []
        for r in rows:
            item = {k: v for k, v in r.items() if k != 'joints'}
            item['joints'] = {n: dict(x=p['x'], y=p['y'], est=bool(p['est']), how=p['how'])
                              for n, p in r['joints'].items()}
            out.append(item)
        return out
    doc['celebrate'] = dump(cel_rows)
    doc['goalie'] = dump(goal_rows)

    def slim(rows):
        return [{k: r[k] for k in ('frame', 'dir', 'off', 'xv', 'joint_px', 'model_transparent', 'step') if k in r}
                for r in rows]

    doc['model_pose'] = dict(celebrate=slim(per_c), goalie=slim(per_g))
    path = os.path.join(ROOT, 'data', 'skeletons_95pc.json')
    json.dump(doc, open(path, 'w'))
    open(path, 'a').write('\n')
    # Keep the fitted poses for the GIF.
    json.dump(dict(celebrate=per_c, goalie=per_g, goalie_x=xg.tolist()),
              open('/tmp/skel_fit.json', 'w'))
    play('celebrate', per_c, False, [12, 40, 5])
    # The goalie stance is one held pose (32 ticks), so the directions stay a PNG.
    pal = J95.palette()
    _pair_frame(per_g, pal, True, 3).save(os.path.join(OUT, 'goalie_dirs.png'))
    turntable(np.array(per_c[0]['xv'], float), os.path.join(OUT, 'turntable.gif'))
    texture_sheet()
    def brief(rows, name):
        z = sum(r['joints_on_zone'] for r in rows)
        n = sum(r['joints_n'] for r in rows)
        b = [r['bones_transparent'] for r in rows]
        m = [r.get('model_transparent', -1) for r in rows]
        print(name, 'joints on zone %d/%d (%.0f%%)' % (z, n, 100.0 * z / max(n, 1)),
              'bones transparent mean %.1f max %d' % (float(np.mean(b)), max(b)),
              'model transparent mean %.1f max %d' % (float(np.mean(m)), max(m)))
    brief(cel_rows, 'celebrate')
    brief(goal_rows, 'goalie')
    print('lengths', lengths)
    print('wrote', path)


def _pair_frame(scored, pal, goalie, scale=3):
    """One timestep: every facing, model beside the sprite."""
    import anim95 as A
    tiles = []
    for rec in sorted(scored, key=lambda r: r['dir']):
        a, b = A.cell(np.array(rec['xv'], float), rec['stick'], rec['frame'], rec['dir'],
                      tuple(rec['off']), pal, scale, goalie)
        tiles.append((rec, a, b))
    font, small = MC.font(22), MC.font(18)
    gap, lab_w, head = 8, 48, 56
    row_h = max(t[1].height for t in tiles)
    width = lab_w + tiles[0][1].width + gap + tiles[0][2].width + 12
    im = Image.new('RGB', (min(1000, width), head + row_h * len(tiles)), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.text((8, 2), '95 PC', font=font, fill=(0, 0, 80))
    mw, sw = tiles[0][1].width, tiles[0][2].width
    dr.text((lab_w + 4, 30), 'model', font=small, fill=(0, 0, 0))
    dr.text((lab_w + mw + gap + 4, 30), 'sprite', font=small, fill=(0, 0, 0))
    y = head
    for rec, a, b in tiles:
        dr.text((4, y + 6), J95.DIRS[rec['dir']], font=small, fill=(0, 0, 0))
        im.paste(a, (lab_w, y))
        im.paste(b, (lab_w + a.width + gap, y))
        y += row_h
    return im


def play(name, per, goalie, ticks):
    """The animation in time, model beside sprite. Not a skeleton slideshow."""
    pal = J95.palette()
    by = {}
    for rec in per:
        by.setdefault(rec['step'], []).append(rec)
    order = sorted(by)
    # Celebrate returns to its first sprite for the last tick.
    if name == 'celebrate' and order[:1] == [0]:
        seq = [0, 1, 0][:len(ticks)]
    else:
        seq = order
    pics = []
    scale = 3
    for si in seq:
        pics.append(_pair_frame(by[si], pal, goalie, scale))
    while pics[0].width > 1000 and scale > 2:
        scale -= 1
        pics = [_pair_frame(by[si], pal, goalie, scale) for si in seq]
    ms = [max(40, int(round(abs(t) / 60.0 * 1000))) for t in ticks]
    stem = os.path.join(OUT, name)
    pics[0].save(stem + '.gif', save_all=True, append_images=pics[1:] or [pics[0]],
                 duration=ms, loop=0, disposal=2)
    pics[0].save(stem + '_dirs.png')
    print(stem + '.gif', pics[0].size, 'ms', ms)


def turntable(x, path):
    """The fitted pose, one full turn, no sprite."""
    pal = J95.palette()
    font = MC.font(18)
    pics = []
    shape = (64, 48)
    for d in range(8):
        parts, _Jn, _p = tmpl.build(np.asarray(x, float), 0.55, None)
        Z.decorate(parts)
        cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
        img = FJ.raster_parts(parts, cls, d, 24, 46, (0, 0), shape)
        rgb = np.full(shape + (3,), 176, np.uint8)
        vis = img >= 0
        # Colour is the class raster here; repaint from the part indices.
        cols = np.concatenate([np.asarray(q['iL']).ravel() for q in parts])
        painted = FJ.raster_parts(parts, cols, d, 24, 46, (0, 0), shape)
        use = painted >= 0
        rgb[use] = pal[painted[use]]
        im = Image.fromarray(rgb).resize((shape[1] * 4, shape[0] * 4), Image.NEAREST)
        canvas = Image.new('RGB', (im.width + 16, im.height + 28), (255, 255, 255))
        dr = ImageDraw.Draw(canvas)
        dr.text((4, 2), '95 PC  turntable  ' + J95.DIRS[d], font=font, fill=(0, 0, 80))
        canvas.paste(im, (8, 24))
        pics.append(canvas)
    pics[0].save(path, save_all=True, append_images=pics[1:], duration=160, loop=0, disposal=2)
    print(path, pics[0].size)


def texture_sheet():
    """Every texture the model samples, labelled with its path and palette."""
    act_name = 'NHL-exclusive-sprites-PC-colors/abdul/act/abdul_palette_complete.act'
    act = np.frombuffer(open(os.path.join(os.path.dirname(ROOT), act_name), 'rb').read()[:768], np.uint8).reshape(256, 3)
    items = [
        ('sprite-textures/templates/abdul_layout_v4_template.png',
         'skater body / jersey / helmet / gloves / stick UV', act_name),
        ('sprite-textures/templates/derived/shade_v4.png',
         'skater shade', act_name),
        ('sprite-textures/v2_38x32/goalie10/goalie_texture_v2_indexed.png',
         'goalie mask, catcher, blocker, pads (zone indices)', act_name),
    ]
    font, small = MC.font(16), MC.font(14)
    blocks = []
    for path, what, palette in items:
        im = Image.open(os.path.join(os.path.dirname(ROOT), path))
        if im.mode == 'P':
            idx = np.array(im)
            rgb = act[idx]
            pic = Image.fromarray(rgb)
        else:
            pic = im.convert('RGB')
        scale = 8 if pic.width < 40 else (4 if pic.width < 80 else 2)
        pic = pic.resize((pic.width * scale, pic.height * scale), Image.NEAREST)
        cap = '%s\n%s\npalette %s' % (what, path, palette)
        blocks.append((cap, pic))
    width = 1000
    y = 8
    heights = []
    for cap, pic in blocks:
        heights.append(44 + pic.height + 12)
    canvas = Image.new('RGB', (width, 8 + sum(heights)), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    y = 6
    for (cap, pic), h in zip(blocks, heights):
        dr.text((8, y), cap.split('\n')[0], font=font, fill=(0, 0, 80))
        dr.text((8, y + 18), cap.split('\n')[1], font=small, fill=(0, 0, 0))
        dr.text((8, y + 34), cap.split('\n')[2], font=small, fill=(40, 40, 40))
        canvas.paste(pic, (8, y + 52))
        y += h
    out = os.path.join(ROOT, 'docs', 'tilt', 'textures_used.png')
    canvas.save(out)
    print(out, canvas.size)


if __name__ == '__main__':
    main()
