#!/usr/bin/env python3
"""One 3D pose per animation step, scored jointly on every facing.

Leg and torso lengths may stretch together, from 85% to 120% of the Nov 2026
length, and only as far as the skates require. Radii stay put. Root pitch (`lean`) may sit anywhere
from -90 (face up) to +90 (face down). The facings of one SPA step share that whole pose.
No facing is fit on its own, and no single view is allowed to set a limb's depth.

A glove joint has to land on the black pixels of that hand. The hand is the black blob
that meets the sleeve; the part name (glove_L / glove_R) says which hand, and a black
blob on the stick blade is not a hand. Skate joints land on skate pixels, the head on
the helmet, hips in the pants and knees in the pants or the socks. A miss is recorded
per frame and facing. It is not a term in the colour score. When the torso lies flat
the feet follow the body line and the legs stay side by side. The stick is read from
its pixels and passes through the hand.

Writes data/fit_joints95.json. Tags and frame pixels are not written.
"""
import os, sys, json, math, base64
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))
import tmpl
import joints95 as J95
import tags_final as TF

PHI = 25.0
HEAD = {190, 191}
SKIN = set(range(133, 144)) - {136}
STICK = {136}
BLADE = {8, 11, 17, 28, 30, 31}
SHADOW = {82, 88, 99}
UPPER = {156, 157, 158}
FORE = {144, 145, 146}
ASTRIPE = set(range(147, 156))
YOKE = {159, 161, 162, 163}
PATCH = {160}
JERSEY = set(range(164, 168)) | set(range(192, 251))
WAIST = set(range(168, 177)) - {170}
PANTS = {177, 178, 179, 180}
SOCK = set(range(181, 190))
# template joint name for each joints95 name
TJOINT = {
    'head': 'head', 'neck': 'neck',
    'shoulder_R': 'R shoulder', 'elbow_R': 'R elbow', 'wrist_R': 'R wrist',
    'hip_R': 'R hip', 'knee_R': 'R knee', 'ankle_R': 'R ankle',
    'shoulder_L': 'L shoulder', 'elbow_L': 'L elbow', 'wrist_L': 'L wrist',
    'hip_L': 'L hip', 'knee_L': 'L knee', 'ankle_L': 'L ankle',
}
POSE = ['zp', 'lean', 'y0', 'tx',
        'Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2',
        'Rb1', 'Rb2', 'Rc1', 'Rc2', 'Lb1', 'Lb2', 'Lc1', 'Lc2']
STICKP = ['sA', 'sB', 'sa1', 'sa2', 'sba', 'sbl']
NI = {n: i for i, n in enumerate(tmpl.NAMES)}
# lean is absolute degrees in [-90, +90], not a band around the old pose.
# Every other range is how far that number may move from the old fit. Lengths are not here.
STEP = {
    'zp': (-3, 3), 'lean': (-90, 90), 'y0': (-3, 3), 'tx': (-3, 3),
    'Ra1': (-160, 160), 'Ra2': (-70, 70), 'Rf1': (-140, 140), 'Rf2': (-70, 70),
    'La1': (-160, 160), 'La2': (-70, 70), 'Lf1': (-140, 140), 'Lf2': (-70, 70),
    'Rb1': (-80, 80), 'Rb2': (-50, 50), 'Rc1': (-70, 70), 'Rc2': (-50, 50),
    'Lb1': (-80, 80), 'Lb2': (-50, 50), 'Lc1': (-70, 70), 'Lc2': (-50, 50),
    'sa1': (-50, 50), 'sa2': (-50, 50), 'sba': (-40, 40), 'sA': (-3, 3), 'sB': (-6, 6), 'sbl': (-2, 3),
}

_FR = json.load(open(os.path.join(ROOT, 'frames', '95pc.frames.json')))
_OR = json.load(open(os.path.join(ROOT, 'data', 'origins_95pc.json')))['origin']
_AU = json.load(open(os.path.join(ROOT, 'data', 'subzones_95pc.auto.json')))['frames']
_FIT = json.load(open(os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'nhl95pc', 'v5_mesh', 'fit6r.json')))
_LAB = {}

def _cells(runs):
    return [i for s, n in runs for i in range(s, s + n)]

def labels(f0):
    """Part class per pixel. -9 empty/shadow, -1 outline (silhouette only), 0..8 template class."""
    f0 = int(f0)
    if f0 in _LAB:
        return _LAB[f0]
    e = _FR['frames'][str(f0)]
    w, h = e['w'], e['h']
    px = np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(h, w)
    lab = np.full((h, w), -9, np.int16)
    parts = {}
    for name, runs in (_AU.get(str(f0), {}).get('px') or {}).items():
        parts.setdefault(name, []).extend(_cells(runs))
    mask = np.zeros(h * w, bool)
    for i in parts.get('mask', []):
        mask[i] = True
    for y in range(h):
        for x in range(w):
            v = int(px[y, x])
            if v == 255 or v in SHADOW:
                continue
            i = y * w + x
            lab[y, x] = -1
            if mask[i]:
                lab[y, x] = 0
            elif v in HEAD:
                lab[y, x] = 0
            elif v in SKIN:
                lab[y, x] = 1
            elif v in UPPER or v in FORE or v in ASTRIPE:
                lab[y, x] = 3
            elif v in YOKE or v in PATCH or v in JERSEY or v in WAIST:
                lab[y, x] = 2
            elif v in PANTS:
                lab[y, x] = 5
            elif v in SOCK:
                lab[y, x] = 6
            elif v in STICK:
                lab[y, x] = 8
            elif v in BLADE:
                lab[y, x] = 7
    for name, ixs in parts.items():
        c = None
        if name.startswith('glove') or name in ('blocker', 'catcher'):
            c = 4
        elif name.startswith('skate'):
            c = 7
        elif name.startswith('stick'):
            c = 8
        elif name.startswith('pad'):
            c = 5
        if c is None:
            continue
        for i in ixs:
            y, x = divmod(i, w)
            if lab[y, x] != -9:
                lab[y, x] = c
    _LAB[f0] = lab
    return lab

def project(pts, d):
    th = math.radians(45 * d)
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(math.radians(PHI)), math.sin(math.radians(PHI))
    X, Y, Z = pts[:, 0], pts[:, 1], pts[:, 2]
    sx = X * c + Z * s
    w = -X * s + Z * c
    sy = -(Y * cp + w * sp)
    dep = w * cp - Y * sp
    return sx, sy, dep

def raster(pts, faces, col, d, ax, ay, off, shape):
    """Fill triangles. The near depth wins. A colour that no face carried is one pixel."""
    sx, sy, dep = project(np.asarray(pts, float), d)
    x = sx + float(ax) + float(off[0])
    y = sy + float(ay) + float(off[1])
    h, w = shape
    img = np.full((h, w), -9, np.int16)
    zb = np.full((h, w), 1e9, np.float64)
    F = np.asarray(faces, np.int32)
    col = np.asarray(col)
    for tri in F:
        i0, i1, i2 = int(tri[0]), int(tri[1]), int(tri[2])
        x0, y0, z0 = x[i0], y[i0], dep[i0]
        x1, y1, z1 = x[i1], y[i1], dep[i1]
        x2, y2, z2 = x[i2], y[i2], dep[i2]
        minx = int(math.floor(min(x0, x1, x2)))
        maxx = int(math.ceil(max(x0, x1, x2)))
        miny = int(math.floor(min(y0, y1, y2)))
        maxy = int(math.ceil(max(y0, y1, y2)))
        if maxx < 0 or maxy < 0 or minx >= w or miny >= h:
            continue
        minx = 0 if minx < 0 else minx
        miny = 0 if miny < 0 else miny
        maxx = w - 1 if maxx >= w else maxx
        maxy = h - 1 if maxy >= h else maxy
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-8:
            continue
        c = int(col[i0])
        for py in range(miny, maxy + 1):
            for px in range(minx, maxx + 1):
                pxc, pyc = px + 0.5, py + 0.5
                w0 = ((y1 - y2) * (pxc - x2) + (x2 - x1) * (pyc - y2)) / den
                w1 = ((y2 - y0) * (pxc - x2) + (x0 - x2) * (pyc - y2)) / den
                if w0 < -0.001 or w1 < -0.001 or (w0 + w1) > 1.001:
                    continue
                zz = w0 * z0 + w1 * z1 + (1.0 - w0 - w1) * z2
                if zz < zb[py, px]:
                    zb[py, px] = zz
                    img[py, px] = c
    return img


def raster_parts(parts, col, d, ax, ay, off, shape):
    """col lines up with the parts' vertices, in part order."""
    pts, faces, cols = [], [], []
    base, o = 0, 0
    col = np.asarray(col)
    for q in parts:
        n = len(q['pts'])
        F = q.get('faces')
        if F is not None and len(F):
            pts.append(np.asarray(q['pts'], float))
            faces.append(np.asarray(F, np.int32) + base)
            cols.append(col[o:o + n])
            base += n
        o += n
    if not faces:
        return render(np.concatenate([q['pts'] for q in parts]), col, d, ax, ay, off, shape)
    return raster(np.concatenate(pts), np.concatenate(faces), np.concatenate(cols), d, ax, ay, off, shape)


def render(pts, cls, d, ax, ay, off, shape):
    sx, sy, dep = project(pts, d)
    h, w = shape
    px = np.floor(sx + ax + off[0]).astype(np.int32)
    py = np.floor(sy + ay + off[1]).astype(np.int32)
    img = np.full((h, w), -9, np.int16)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    if not ok.any():
        return img
    idx = np.flatnonzero(ok)[np.argsort(-dep[ok])]
    img[py[idx], px[idx]] = cls[idx]
    return img

def metrics_of(img, lab):
    sil_s = lab >= -1
    sil_m = img >= -1
    inter = np.logical_and(sil_s, sil_m).sum()
    union = np.logical_or(sil_s, sil_m).sum()
    iou = float(inter / max(1, union))
    cls_s = lab >= 0
    both = cls_s & (img >= 0)
    wrong = int((both & (lab != img)).sum())
    miss = int((cls_s & (img < 0)).sum())
    n = int(cls_s.sum())
    A = float((wrong + miss) / max(1, n))
    return dict(iou=iou, wrong=A)

def build_pts(x, stick):
    parts, joints, _ = tmpl.build(np.asarray(x, float), 0.7, stick)
    pts = np.concatenate([q['pts'] for q in parts])
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    return pts, cls, joints

def score(x, stick, f0, d, off, search=0):
    lab = labels(f0)
    ax, ay = _OR[str(int(f0))]
    parts, joints, _p = tmpl.build(np.asarray(x, float), 0.7, stick)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    best = None
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            img = raster_parts(parts, cls, d, ax, ay, (off[0] + dx, off[1] + dy), lab.shape)
            m = metrics_of(img, lab)
            if best is None or (m['iou'], -m['wrong']) > (best[0]['iou'], -best[0]['wrong']):
                best = (m, (off[0] + dx, off[1] + dy))
    return best[0], best[1], joints

_TGT = {}
def targets(f0):
    f0 = int(f0)
    if f0 not in _TGT:
        rec = J95.joints_of(f0)
        _TGT[f0] = (rec or {}).get('joints') or {}
    return _TGT[f0]

def joint_rmse(joints, f0, d, off):
    tgt = targets(f0)
    if not tgt:
        return 0.0
    ax, ay = _OR[str(int(f0))]
    names, pts = [], []
    want = []
    for k, tn in TJOINT.items():
        if k not in tgt or tn not in joints:
            continue
        names.append(tn)
        want.append((tgt[k]['x'], tgt[k]['y']))
    if not want:
        return 0.0
    P = np.stack([np.asarray(joints[n], float) for n in names])
    sx, sy, _ = project(P, d)
    err = 0.0
    for i, (x, y) in enumerate(want):
        err += (sx[i] + ax + off[0] - x) ** 2 + (sy[i] + ay + off[1] - y) ** 2
    return float(np.sqrt(err / len(want)))


# Side facings carry the pitch. End-on facings (N, S) hide a sagittal lean, so they
# weigh the silhouette only lightly and do not contribute an axis term.
FACE_W = (0.35, 1.0, 2.5, 1.0, 0.35, 1.0, 2.5, 1.0)  # N NE E SE S SW W NW
LEG_PITCH = ('Rb1', 'Lb1', 'Rc1', 'Lc1')
LEG_YAW = ('Rb2', 'Lb2', 'Rc2', 'Lc2')
# (label, SPA id, step index). 369 is one drawing, not eight facings of one pose.
STEP_SPECS = [
    ('SPAglide step 0', 'PCSPA@1298', 0),
    ('SPAcelebrate step 0', 'PCSPA@3682', 0),
    ('SPAfallback step 0', 'PCSPA@3506', 0),
    ('SPAfallback step 1', 'PCSPA@3506', 1),
    ('SPAfallback step 2', 'PCSPA@3506', 2),
    ('SPAfallfwd step 0', 'PCSPA@3330', 0),
    ('SPAfallfwd step 1', 'PCSPA@3330', 1),
    ('SPAfallfwd step 2', 'PCSPA@3330', 2),
]
# Hold out the east facing. The fit still sees the west view.
HOLDOUT = (
    ('SPAglide step 0', 2),
    ('SPAfallfwd step 0', 2),
    ('SPAfallfwd step 2', 2),
)

def _clip_pose(x, base):
    for n, (lo, hi) in STEP.items():
        i = NI[n]
        if n == 'lean':
            x[i] = min(90.0, max(-90.0, float(x[i])))
        else:
            x[i] = min(base[i] + hi, max(base[i] + lo, float(x[i])))
    return x

def _deltas(n):
    if n in ('tx', 'y0', 'zp'):
        return (-2, -1, 1, 2)
    if n == 'lean':
        return (-20, -10, -5, 5, 10, 20)
    if n[0] in 'RL' and n[1] in 'abc':
        return (-60, -30, -15, 15, 30, 60)
    return (-2, -1, 1, 2)

def arms_up_start(x, f0):
    """If either cuff sits above its shoulder in the sprite, start with the arms raised."""
    J = targets(f0)
    up = any(J.get('wrist_' + s) and J.get('shoulder_' + s)
             and J['wrist_' + s]['y'] + 2 < J['shoulder_' + s]['y'] for s in 'RL')
    if not up:
        return None
    z = x.copy()
    z[NI['Ra1']] = 150
    z[NI['La1']] = 150
    z[NI['Ra2']] = 40
    z[NI['La2']] = 40
    return z

def body_cloud(x):
    """Mesh without the stick. The search fits the body; the stick is scored afterwards."""
    pts, cls, joints = build_pts(x, None)
    keep = cls != 8
    return pts[keep], cls[keep], joints

_LAB_BODY = {}
def labels_body(f0):
    f0 = int(f0)
    if f0 not in _LAB_BODY:
        lab = labels(f0).copy()
        lab[lab == 8] = -9
        _LAB_BODY[f0] = lab
    return _LAB_BODY[f0]

_SVEC = {}
def sprite_vec(f0, kind):
    """Screen vector from the upper landmark to the lower one, y down. None if it is shorter than 6 px."""
    key = (int(f0), kind)
    if key in _SVEC:
        return _SVEC[key]
    J = targets(f0)
    if kind == 'body':
        up = J.get('head')
        lows = [J[k] for k in ('ankle_R', 'ankle_L') if k in J]
    else:
        up = J.get('neck')
        lows = [J[k] for k in ('hip_R', 'hip_L') if k in J]
    if up is None or not lows:
        _SVEC[key] = None
        return None
    lx = sum(p['x'] for p in lows) / len(lows)
    ly = sum(p['y'] for p in lows) / len(lows)
    v = (lx - up['x'], ly - up['y'])
    if math.hypot(*v) < 6.0:
        v = None
    _SVEC[key] = v
    return v

def model_vec(joints, d, kind):
    if kind == 'body':
        up = joints.get('head')
        lows = [joints[n] for n in ('R ankle', 'L ankle') if n in joints]
    else:
        up = joints.get('neck')
        lows = [joints[n] for n in ('R hip', 'L hip') if n in joints]
    if up is None or not lows:
        return None
    low = np.mean(np.stack([np.asarray(p, float) for p in lows]), axis=0)
    P = np.stack([np.asarray(up, float), low])
    sx, sy, _ = project(P, d)
    v = (float(sx[1] - sx[0]), float(sy[1] - sy[0]))
    if math.hypot(*v) < 1.0:
        return None
    return v

def ang_err(v, w):
    """Absolute angle between two screen vectors, in degrees, in [0, 180]."""
    if v is None or w is None:
        return None
    a = math.atan2(v[0], v[1])
    b = math.atan2(w[0], w[1])
    return abs(math.degrees(math.atan2(math.sin(a - b), math.cos(a - b))))

def axis_cost(eb, et, d):
    """Degrees of body-axis and trunk error, capped, and only where the facing can see a pitch."""
    if d in (0, 4):
        return 0.0
    cost = 0.0
    if eb is not None:
        cost += min(0.35, 0.005 * eb)
    if et is not None:
        cost += min(0.18, 0.0025 * et)
    return cost

def step_loss(x, views, offs):
    pts, cls, joints = body_cloud(x)
    total, wsum = 0.0, 0.0
    for f, d in views:
        lab = labels_body(f)
        ax, ay = _OR[str(int(f))]
        off = offs.get(int(f), (0.0, 0.0))
        img = render(pts, cls, d, ax, ay, off, lab.shape)
        m = metrics_of(img, lab)
        je = joint_rmse(joints, f, d, off)
        eb = ang_err(sprite_vec(f, 'body'), model_vec(joints, d, 'body'))
        et = ang_err(sprite_vec(f, 'trunk'), model_vec(joints, d, 'trunk'))
        L = (m['wrong'] + 0.55 * (1.0 - m['iou']) + 0.010 * je
             + (0.08 if je > 12 else 0.0) + axis_cost(eb, et, d))
        w = FACE_W[d]
        total += w * L
        wsum += w
    return total / max(wsum, 1e-9)

def side_body_error(x, views):
    """Mean absolute body-axis error, degrees, on the east and west sprites of this pose."""
    _, _, joints = body_cloud(x)
    errs = []
    for f, d in views:
        if d not in (2, 6):
            continue
        e = ang_err(sprite_vec(f, 'body'), model_vec(joints, d, 'body'))
        if e is not None:
            errs.append(e)
    if not errs:
        return None
    return float(sum(errs) / len(errs))

def seed_lean(views):
    """Ice pitch from the east and west body axes. + is face-down. None when neither side is usable."""
    est = []
    cp = math.cos(math.radians(PHI))
    for f, d in views:
        if d not in (2, 6):
            continue
        v = sprite_vec(f, 'body')
        if v is None:
            continue
        dx, dy = v
        s = math.sin(math.radians(45 * d))
        if abs(s) < 0.2:
            continue
        if abs(dy) < 1.0:
            alpha = 90.0 if (-dx / s) > 0 else -90.0
        else:
            alpha = math.degrees(math.atan(-(dx / dy) * cp / s))
            if dy < 0:
                alpha = math.copysign(90.0, (-dx / s) if abs(dx) > 1e-6 else alpha)
        est.append(max(-90.0, min(90.0, alpha)))
    if not est:
        return None
    return float(np.median(est))

def with_leg_seed(x, base, lean):
    """Point the thighs and shins along the spine. tmpl keeps those angles in the body frame, not on `lean`."""
    if lean is None or abs(lean) < 25:
        return None
    z = np.array(x, float)
    z[NI['lean']] = lean
    for n in LEG_PITCH:
        i = NI[n]
        lo, hi = STEP[n]
        z[i] = min(base[i] + hi, max(base[i] + lo, -lean))
    for n in LEG_YAW:
        i = NI[n]
        lo, hi = STEP[n]
        z[i] = min(base[i] + hi, max(base[i] + lo, 0.0))
    return _clip_pose(z, base)

def align_offs(x, views):
    pts, cls, _ = body_cloud(x)
    out = {}
    for f, d in views:
        lab = labels_body(f)
        ax, ay = _OR[str(int(f))]
        best = None
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                img = render(pts, cls, d, ax, ay, (dx, dy), lab.shape)
                m = metrics_of(img, lab)
                key = (m['iou'], -m['wrong'])
                if best is None or key > best[0]:
                    best = (key, (float(dx), float(dy)))
        out[int(f)] = best[1]
    return out

def descend_step(x0, base, views, offs, rounds=2):
    x = _clip_pose(x0.copy(), base)
    cur = step_loss(x, views, offs)
    for _ in range(rounds):
        improved = False
        for n in POSE:
            i = NI[n]
            best_x, best_c = x, cur
            for delta in _deltas(n):
                trial = x.copy()
                trial[i] = x[i] + delta
                trial = _clip_pose(trial, base)
                if trial[i] == x[i]:
                    continue
                c = step_loss(trial, views, offs)
                if c < best_c - 1e-4:
                    best_c, best_x = c, trial
            if best_c < cur - 1e-4:
                x, cur = best_x, best_c
                improved = True
        if not improved:
            break
    return x

def fit_step(views, x_base):
    """One pose for every facing in `views`. Root pitch is free. Side facings dominate the score."""
    base = np.asarray(x_base, float).copy()
    offs = {int(f): (0.0, 0.0) for f, _ in views}
    seed = seed_lean(views)
    best = None
    leans = list(range(-90, 91, 10))
    if seed is not None:
        leans.append(int(round(seed)))
    # a step with no side view (frame 369) must not sweep lean: every pitch looks alike end-on
    if seed is None:
        leans = [float(base[NI['lean']])]
    for lean in leans:
        z = base.copy()
        z[NI['lean']] = lean
        z = _clip_pose(z, base)
        trials = [z]
        leg = with_leg_seed(z, base, lean)
        if leg is not None:
            trials.append(leg)
        for trial in trials:
            L = step_loss(trial, views, offs)
            if best is None or L < best[0]:
                best = (L, trial.copy())
    raised = None
    for f, _d in views:
        raised = arms_up_start(base, f)
        if raised is not None:
            break
    if raised is not None:
        raised = _clip_pose(raised, base)
        raised[NI['lean']] = best[1][NI['lean']]
        L = step_loss(raised, views, offs)
        if L < best[0]:
            best = (L, raised)
    x = best[1]
    offs = align_offs(x, views)
    x = descend_step(x, base, views, offs, rounds=2)
    offs = align_offs(x, views)
    x = descend_step(x, base, views, offs, rounds=1)
    return _clip_pose(x, base)

def framed_metrics(x, stick, f, d):
    """Wrong-colour and IoU with the stick, plus this facing's body-axis error in degrees."""
    m, off, joints = score(x, stick, f, d, (0.0, 0.0), search=3)
    eb = ang_err(sprite_vec(f, 'body'), model_vec(joints, d, 'body'))
    return m, off, eb

def _anim_views(spa, step):
    anims = json.load(open(os.path.join(ROOT, 'data', 'anims_95pc.json')))['anims']
    a = next(x for x in anims if x['name'] == spa)
    out = []
    for i in range(8):
        f = int(a['dirs'][str(i)]['f'][step])
        if TF.is_final('95PC', f, 'direction') and TF.direction('95PC', f) != J95.DIRS[i]:
            # a human direction wins. Do not score this slot under the other yaw.
            continue
        out.append((f, i))
    return out

def _load_baseline():
    path = os.path.join(ROOT, 'data', 'fit_joints95.json')
    doc = json.load(open(path))
    if doc.get('format') == 'nhl-fit-tilt' and 'baseline_xv' in doc:
        return doc['baseline_xv'], doc['baseline_stick'], doc['baseline_off']
    offs = [r['off'] for r in doc['frames']]
    return doc['xv'], doc['stick'], offs

def _mean(rows, key, field):
    vals = [r[key][field] for r in rows if r[key].get(field) is not None]
    return float(np.mean(vals)) if vals else None

def _base_pose(views, base_xv, base_k):
    """Previous pose of the longer side facing, else the first fitted facing of the step."""
    fitted = [(f, d) for f, d in views if f in base_k]
    pool = [fd for fd in fitted if fd[1] in (2, 6)] or fitted
    if not pool:
        raise RuntimeError('step has none of the 18 fitted frames')

    def leng(fd):
        v = sprite_vec(fd[0], 'body')
        return 0.0 if v is None else math.hypot(*v)

    f, _d = max(pool, key=leng)
    return np.array(base_xv[base_k[f]], float), f

def _pack(m, axis):
    return dict(wrong=m['wrong'], iou=m['iou'],
                axis=None if axis is None else round(float(axis), 2))

# A projected joint is on its part when it falls within 1 px of that part's pixels.
_ON = 1.0
_PARTS = (
    ('R glove', 'gR', 'glove'), ('L glove', 'gL', 'glove'),
    ('head', 'helm', 'helmet'),
    ('R ankle', 'sR', 'skate'), ('L ankle', 'sL', 'skate'),
    ('R hip', 'pants', 'pants'), ('L hip', 'pants', 'pants'),
    ('R knee', 'leg', 'knee'), ('L knee', 'leg', 'knee'),
)
_REPORT = ('glove', 'helmet', 'skate')

def _triangulate(obs):
    """Least-squares 3D point from (facing, frame, sprite x, sprite y) observations."""
    if len(obs) < 2:
        return None
    A, b = [], []
    cp, sp = math.cos(math.radians(PHI)), math.sin(math.radians(PHI))
    for d, f, qx, qy in obs:
        ax, ay = _OR[str(int(f))]
        u, v = qx - ax, qy - ay
        th = math.radians(45 * d)
        c, s = math.cos(th), math.sin(th)
        A.append([c, 0.0, s]); b.append(u)
        A.append([s * sp, -cp, -c * sp]); b.append(v)
    xyz, *_ = np.linalg.lstsq(np.array(A, float), np.array(b, float), rcond=None)
    return xyz

def _cent(mask):
    ys, xs = np.nonzero(mask)
    return float(xs.mean() + 0.5), float(ys.mean() + 0.5)

def _hand_side(cx, cy, f, d, tag):
    """Which hand a sleeve blob is. The facing says which screen way is the player's right.

    A glove tag that lands on the hand is kept when it agrees. A tag on the wrong side of
    the body (one facing's glove names swapped) does not rename the hand, because the other
    facings name the same hand the other way. A blob near the midline keeps its tag.
    """
    if d is None:
        return tag
    P = J95._parts(f, *J95.sprite(f).shape)
    mid = J95._midline(P)
    if mid is None and P.get('helmet') is not None and P['helmet'].any():
        mid = J95._cent(P['helmet'])
    rvec = J95.right_vector(J95.DIRS[int(d)])
    if mid is None or rvec is None:
        return tag
    side = (cx - mid[0]) * rvec[0] + (cy - mid[1]) * rvec[1]
    geo = 'R' if side >= 0 else 'L'
    if tag is None or tag == geo or abs(side) < 1.5:
        return tag or geo
    return geo

_MASK = {}
def part_masks(f, d=None):
    """Hand, skate, helmet, pants and sock masks. Hands are sleeve-adjacent black pixels.

    The glove part name says left from right when it sits on the hand. A black blob that
    meets the sleeve is the hand. A glove-named blob out on the stick blade is the blade,
    and is not a hand. `d` is the facing, so an untagged hand is the player's own side.
    """
    f = int(f)
    key = (f, None if d is None else int(d))
    if key in _MASK:
        return _MASK[key]
    M = J95.body_masks(f)
    px = J95.sprite(f)
    sleeve = M['upper'] | M['fore'] | M['stripe']
    hands = {'R': np.zeros(px.shape, bool), 'L': np.zeros(px.shape, bool)}
    if sleeve.any():
        black = (px == 0) & ndi.binary_dilation(sleeve, iterations=2)
        lab, n = ndi.label(black)
        comps = []
        for i in range(1, n + 1):
            m = lab == i
            if int(m.sum()) < 3:
                continue
            tag = None
            for s in 'RL':
                if int((m & M['gloves'][s]).sum()) >= 2:
                    tag = s
            cx, cy = _cent(m)
            comps.append((_hand_side(cx, cy, f, d, tag), m))
        # two blobs must not share a side; the one already named by a tag keeps it
        claimed = {}
        for tag, m in comps:
            if tag and tag not in claimed:
                claimed[tag] = m
        for tag, m in comps:
            if tag in claimed and claimed[tag] is m:
                hands[tag] |= m
            else:
                for s in 'RL':
                    if s not in claimed:
                        hands[s] |= m
                        claimed[s] = m
                        break
    out = dict(gR=hands['R'], gL=hands['L'], helm=M['helmet'],
               sR=M['skates']['R'], sL=M['skates']['L'],
               pants=M['pants'], leg=M['pants'] | M['sock'])
    _MASK[key] = out
    return out

def _proj(P, d, f, off):
    sx, sy, _ = project(np.asarray(P, float).reshape(1, 3), d)
    ax, ay = _OR[str(int(f))]
    return float(sx[0] + ax + off[0]), float(sy[0] + ay + off[1])

def _dist(mask, x, y):
    if mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return float(np.min((xs + 0.5 - x) ** 2 + (ys + 0.5 - y) ** 2) ** 0.5)

def joint_misses(x, views, offs=None):
    """Misses of a joint against its own part. `report` is gloves, skates and the helmet."""
    Jn, _ = tmpl.joints(np.asarray(x, float))
    misses, dist = [], 0.0
    for f, d in views:
        off = (0.0, 0.0) if not offs else offs.get(int(f), (0.0, 0.0))
        masks = part_masks(f, d)
        for jname, key, kind in _PARTS:
            dd = _dist(masks[key], *_proj(Jn[jname], d, f, off))
            if dd is None:
                continue
            dist += dd
            if dd > _ON:
                misses.append(dict(frame=int(f), dir=int(d), joint=jname, kind=kind,
                                    px=round(dd, 2)))
    report = [m for m in misses if m['kind'] in _REPORT]
    return misses, report, dist

def anatomy_ok(x):
    """Human knee bend, legs on their own sides, and feet along a flat torso."""
    Jn, _ = tmpl.joints(np.asarray(x, float))
    lean = float(x[NI['lean']])
    if Jn['R ankle'][0] < Jn['L ankle'][0] - 0.5:
        return False
    if Jn['R knee'][0] < Jn['L knee'][0] - 0.5:
        return False
    dy = abs(float(Jn['R ankle'][1] - Jn['L ankle'][1]))
    dx = abs(float(Jn['R ankle'][0] - Jn['L ankle'][0]))
    if dy > 3.0 and dx < 2.0:
        return False
    for side in 'RL':
        if abs(float(x[NI[side + 'b2']])) > 45 or abs(float(x[NI[side + 'c2']])) > 45:
            return False
        thigh = Jn[side + ' knee'] - Jn[side + ' hip']
        shin = Jn[side + ' ankle'] - Jn[side + ' knee']
        nt, ns = float(np.linalg.norm(thigh)), float(np.linalg.norm(shin))
        if nt < 1e-6 or ns < 1e-6:
            return False
        flex = math.degrees(math.acos(float(np.clip(np.dot(thigh, shin) / (nt * ns), -1, 1))))
        if flex > 150:
            return False
    if abs(lean) >= 45:
        axis = -Jn['spine']
        for side in 'RL':
            for a, b in ((side + ' hip', side + ' knee'), (side + ' knee', side + ' ankle')):
                d = Jn[b] - Jn[a]
                d = d / np.linalg.norm(d)
                ang = math.degrees(math.acos(float(np.clip(np.dot(d, axis), -1, 1))))
                if ang > 28:
                    return False
        if abs(float(Jn['R ankle'][1] - Jn['L ankle'][1])) > 2.2:
            return False
        if abs(float(Jn['R ankle'][2] - Jn['L ankle'][2])) > 2.2:
            return False
    return True

def _lock_legs(x, base, splay=0.0):
    """Flat torso: both legs along the spine, side by side. `splay` opens the feet without stacking them.

    Upright keeps the shared stride, with the yaws limited.
    """
    lean = float(x[NI['lean']])
    if abs(lean) >= 45:
        for n in LEG_PITCH:
            x[NI[n]] = -lean
        # positive yaw is outward: limb() multiplies x by the side sign
        x[NI['Rb2']] = x[NI['Rc2']] = float(splay)
        x[NI['Lb2']] = x[NI['Lc2']] = float(splay)
    else:
        for n in LEG_PITCH:
            x[NI[n]] = float(base[NI[n]])
        for n in LEG_YAW:
            x[NI[n]] = min(40.0, max(-40.0, float(base[NI[n]])))
    return x

def _splay_legs(x, base, views):
    """Open the feet just enough that the ankles can reach the two skates. Same height, same depth."""
    if abs(float(x[NI['lean']])) < 45:
        return _lock_legs(x, base)
    best = None
    for splay in (0, 8, 16, 22, 26):
        t = _lock_legs(x.copy(), base, splay)
        if not anatomy_ok(t):
            continue
        key, _ = _key(t, views)
        if best is None or key < best[0]:
            best = (key, t)
    return x if best is None else best[1]

def _place_head(x, views):
    """Shift the body so the head meets the helmet point agreed by the facings."""
    obs = []
    for f, d in views:
        m = part_masks(f)['helm']
        if m.any():
            obs.append((d, f, *_cent(m)))
    H = _triangulate(obs)
    if H is None:
        return x
    x = x.copy()
    x[NI['tx']] = x[NI['y0']] = x[NI['zp']] = 0.0
    Jn, _ = tmpl.joints(x)
    delta = H - Jn['head']
    x[NI['tx']] = float(delta[0])
    x[NI['y0']] = float(delta[1])
    x[NI['zp']] = float(delta[2])
    return x

def _angles_of(sgn, direction):
    d = np.asarray(direction, float)
    n = float(np.linalg.norm(d))
    if n < 1e-8:
        return []
    d = d / n
    s2 = float(np.clip(sgn * d[0], -1, 1))
    sols = []
    for a2 in (math.degrees(math.asin(s2)), 180.0 - math.degrees(math.asin(s2))):
        c2 = math.cos(math.radians(a2))
        a1 = 0.0 if abs(c2) < 1e-6 else math.degrees(math.atan2(d[2] / c2, -d[1] / c2))
        got = tmpl.limb(sgn, a1, a2)
        if float(np.linalg.norm(got - d)) < 0.08:
            sols.append((a1, a2))
    return sols

def _ik_arm(sgn, shoulder, target, L1, L2):
    delta = np.asarray(target - shoulder, float)
    want = float(np.linalg.norm(delta))
    if want < 1e-6:
        return []
    dist = min(max(want, abs(L1 - L2) + 0.05), L1 + L2 - 0.05)
    direc = delta / want
    cos_a = float(np.clip((L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist), -1, 1))
    sin_a = math.sqrt(max(0.0, 1 - cos_a * cos_a))
    outward = np.array([float(sgn), 0.3, 0.0])
    bend = outward - direc * float(np.dot(outward, direc))
    if float(np.linalg.norm(bend)) < 1e-3:
        bend = np.array([0.0, 1.0, 0.0])
        bend = bend - direc * float(np.dot(bend, direc))
    bend = bend / np.linalg.norm(bend)
    goal = shoulder + direc * dist
    outs = []
    for sign in (1.0, -1.0):
        elbow = shoulder + direc * (L1 * cos_a) + bend * (L1 * sin_a) * sign
        ua = _angles_of(sgn, elbow - shoulder)
        fa = _angles_of(sgn, goal - elbow)
        if ua and fa:
            outs.append((ua[0][0], ua[0][1], fa[0][0], fa[0][1]))
    return outs

def _arm_targets(views):
    """3D hand point from the facings that agree. A facing several pixels off the rest is dropped."""
    out = {}
    for side, key in (('R', 'gR'), ('L', 'gL')):
        obs = []
        for f, d in views:
            m = part_masks(f, d)[key]
            if m.any():
                obs.append((d, f, *_cent(m)))
        while len(obs) > 4:
            xyz = _triangulate(obs)
            worst, wi = -1.0, None
            for i, (d, f, qx, qy) in enumerate(obs):
                sx, sy, _ = project(xyz.reshape(1, 3), d)
                ax, ay = _OR[str(int(f))]
                err = math.hypot(float(sx[0]) + ax - qx, float(sy[0]) + ay - qy)
                if err > worst:
                    worst, wi = err, i
            if worst < 4.5:
                break
            obs.pop(wi)
        out[side] = _triangulate(obs)
    return out

def _arm_travel(z, base):
    """How far the arm angles moved from the previous pose. The branch that reaches with the
    smaller move wins a tie, so a glove under the shoulder does not throw the elbow up."""
    s = 0.0
    for n in ('Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2'):
        d = (float(z[NI[n]]) - float(base[NI[n]]) + 180.0) % 360.0 - 180.0
        s += abs(d)
    return s

def _apply_arms(x, base, views):
    """Put each glove on the 3D point the facings agree on, inside the arm's reach."""
    targets = _arm_targets(views)
    L1 = float(x[NI['Lua']])
    L2 = float(x[NI['Lfa']]) + 1.3
    Jn, _ = tmpl.joints(x)
    best = None
    choices = []
    for side, sgn in (('R', 1), ('L', -1)):
        tgt = targets[side]
        if tgt is None:
            choices.append([None])
            continue
        sols = _ik_arm(sgn, Jn[side + ' shoulder'], tgt, L1, L2)
        choices.append(sols or [None])
    for ra in choices[0]:
        for la in choices[1]:
            z = x.copy()
            if ra:
                z[NI['Ra1']], z[NI['Ra2']], z[NI['Rf1']], z[NI['Rf2']] = ra
            if la:
                z[NI['La1']], z[NI['La2']], z[NI['Lf1']], z[NI['Lf2']] = la
            if not anatomy_ok(z):
                continue
            key, _ = _key(z, views)
            key = key + (_arm_travel(z, base),)
            if best is None or key < best[0]:
                best = (key, z)
    return x if best is None else best[1]

_ARM_N = ('Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2', 'tx', 'y0', 'zp')

def _key(x, views):
    """Gloves first, then skates and the helmet, then every other joint."""
    misses, report, dist = joint_misses(x, views)
    gloves = sum(1 for m in report if m['kind'] == 'glove')
    return (gloves, len(report), len(misses), dist), report

def _nudge(x, views):
    """Slide the whole body a couple of pixels so more joints land on their parts."""
    best = None
    for tx in np.linspace(-2, 2, 9):
        for y0 in np.linspace(-2, 2, 9):
            for zp in np.linspace(-2, 2, 9):
                t = x.copy()
                t[NI['tx']] = float(x[NI['tx']]) + float(tx)
                t[NI['y0']] = float(x[NI['y0']]) + float(y0)
                t[NI['zp']] = float(x[NI['zp']]) + float(zp)
                key, _ = _key(t, views)
                if best is None or key < best[0]:
                    best = (key, t)
    return best[1]

def _descend_joints(x, base, views):
    """Small arm moves. A step that adds a glove, skate or helmet miss is refused."""
    z = x.copy()
    if abs(float(z[NI['lean']])) >= 45:
        for n in LEG_PITCH:
            z[NI[n]] = -float(z[NI['lean']])
    cur, _ = _key(z, views)
    for step in (8, 4):
        for n in _ARM_N:
            i = NI[n]
            bz, bk = z, cur
            for delta in (-step, step):
                trial = z.copy()
                trial[i] = float(z[i]) + delta
                if n in ('tx', 'y0', 'zp') and abs(float(trial[i])) > 14:
                    continue
                if not anatomy_ok(trial):
                    continue
                key, _ = _key(trial, views)
                if key < bk:
                    bk, bz = key, trial
            z, cur = bz, bk
    return z

def fit_pose(views, base):
    """One pose. Lean comes from the side views; the limbs have to satisfy every facing."""
    base = np.asarray(base, float).copy()
    seed = seed_lean(views)
    if seed is None:
        leans = [float(base[NI['lean']])]
    else:
        leans = [max(-90, min(90, v)) for v in range(int(round(seed)) - 10, int(round(seed)) + 11, 5)]
        leans.append(max(-90.0, min(90.0, float(seed))))
    best = None
    for lean in leans:
        z = base.copy()
        z[NI['lean']] = float(max(-90, min(90, lean)))
        z = _lock_legs(z, base)
        z = _place_head(z, views)
        z = _splay_legs(z, base, views)
        z = _apply_arms(z, base, views)
        if not anatomy_ok(z):
            continue
        key, _ = _key(z, views)
        if best is None or key < best[0]:
            best = (key, z.copy())
    if best is None:
        z = _lock_legs(base.copy(), base)
        z = _place_head(z, views)
    else:
        z = best[1]
    z = _nudge(z, views)
    z = _descend_joints(z, base, views)
    return z

def _stick_2d(f):
    """Shaft line and blade end, in sprite pixels. Hand pixels are not the blade."""
    px = J95.sprite(f)
    fg = (px != 255) & ~np.isin(px, list(SHADOW))
    sh = (px == 136) & fg
    if int(sh.sum()) < 4:
        return None
    ys, xs = np.nonzero(sh)
    pts = np.stack([xs + 0.5, ys + 0.5], 1)
    step = max(1, len(pts) // 36)
    sample = pts[::step]
    best = (0, 0.0, None)
    for i in range(len(sample)):
        for j in range(i + 1, len(sample)):
            u = sample[j] - sample[i]
            L = float(np.linalg.norm(u))
            if L < 3:
                continue
            u = u / L
            off = np.abs((pts - sample[i]) @ np.array([-u[1], u[0]]))
            inl = off < 1.0
            if int(inl.sum()) < 4:
                continue
            t = (pts[inl] - sample[i]) @ u
            sc = (int(inl.sum()), float(t.max() - t.min()))
            if sc > best[:2]:
                best = (sc[0], sc[1], (sample[i], u, inl))
    if best[2] is None:
        return None
    c, u, inl = best[2]
    t = (pts[inl] - c) @ u
    ends = [c + u * float(t.min()), c + u * float(t.max())]
    hands = part_masks(f)['gR'] | part_masks(f)['gL']
    by, bx = np.nonzero((px == 0) & fg & ~hands)
    bp = np.stack([bx + 0.5, by + 0.5], 1) if len(by) else np.zeros((0, 2))
    cnt = [int((np.linalg.norm(bp - e, axis=1) < 6.5).sum()) if len(bp) else 0 for e in ends]
    if max(cnt) == 0:
        e = int(ends[1][1] > ends[0][1])
        return dict(heel=ends[e], butt=ends[1 - e], toe=None)
    e = int(np.argmax(cnt))
    heel = ends[e]
    q = bp[np.linalg.norm(bp - heel, axis=1) < 6.5]
    toe = q[int(np.argmax(np.linalg.norm(q - heel, axis=1)))]
    return dict(heel=heel, butt=ends[1 - e], toe=toe)

def _lift(sx, sy, w, d):
    th = math.radians(45 * d)
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(math.radians(PHI)), math.sin(math.radians(PHI))
    return np.array([sx * c - w * s, -(sy + w * sp) / cp, sx * s + w * c])

def _depth(P, d):
    th = math.radians(45 * d)
    return float(-P[0] * math.sin(th) + P[2] * math.cos(th))

def solve_stick(x, f, d):
    """The stick drawn on this sprite, shifted so the shaft passes through the hand."""
    s = _stick_2d(f)
    if s is None:
        return None
    Jn, _ = tmpl.joints(np.asarray(x, float))
    ax, ay = _OR[str(int(f))]

    def pr(name):
        sx, sy, _ = project(np.asarray(Jn[name], float).reshape(1, 3), d)
        return np.array([float(sx[0] + ax), float(sy[0] + ay)])

    h, b = np.asarray(s['heel'], float), np.asarray(s['butt'], float)
    axis = b - h
    L2 = float(np.dot(axis, axis))
    if L2 < 1:
        return None
    best = None
    for name in ('R glove', 'L glove'):
        q = pr(name)
        t = float(np.clip(np.dot(q - h, axis) / L2, 0, 1))
        dist = float(np.linalg.norm(q - (h + t * axis)))
        if best is None or dist < best[0]:
            best = (dist, name, t, h + t * axis)
    _, gname, t, q2 = best
    G = np.asarray(Jn[gname], float)
    spine = np.asarray(Jn['spine'], float)
    nrm = np.cross(spine, np.array([1.0, 0.0, 0.0]))
    if np.linalg.norm(nrm) < 0.25:
        nrm = np.cross(spine, np.array([0.0, 0.0, 1.0]))
    nrm = nrm / max(float(np.linalg.norm(nrm)), 1e-9)

    def up(q):
        # Depth varies so the point lies in the plane of the spine. A screen-vertical
        # shaft then stays in that plane instead of standing up.
        return _lift_plane(float(q[0] - ax), float(q[1] - ay), nrm, G, d)

    heel, butt = up(h), up(b)
    shift = G - up(q2)
    heel, butt = heel + shift, butt + shift
    heel, butt = _toward_spine(heel, butt, G, spine, d, ax, ay)
    if s['toe'] is not None:
        toe = up(s['toe']) + shift
    else:
        side = np.cross(nrm, butt - heel)
        if np.linalg.norm(side) < 1e-6:
            side = np.array([0.0, 1.0, 0.0])
        toe = heel + side / np.linalg.norm(side) * 3.0
    if float(np.linalg.norm(toe - heel)) > 5:
        toe = heel + (toe - heel) / np.linalg.norm(toe - heel) * 5
    return dict(heel=heel.tolist(), butt=butt.tolist(), toe=toe.tolist(), hand=gname)


def _toward_spine(heel, butt, G, spine, d, ax, ay):
    """Pull the shaft toward the spine, but not by more than 2 px on this frame.

    The drawing often sits off the spine. Closing that whole gap would move the
    shaft off its pixels. Two pixels is as far as this step reaches.
    """
    shaft = butt - heel
    L = float(np.linalg.norm(shaft))
    if L < 1:
        return heel, butt
    u = shaft / L
    sp = np.asarray(spine, float)
    sp = sp / max(float(np.linalg.norm(sp)), 1e-9)
    if float(np.dot(u, sp)) < 0:
        sp = -sp
    ang = math.degrees(math.acos(float(np.clip(abs(np.dot(u, sp)), -1, 1))))
    if ang <= 14:
        return heel, butt

    def screen(P):
        sx, sy, _ = project(np.asarray(P, float).reshape(1, 3), d)
        return np.array([float(sx[0] + ax), float(sy[0] + ay)])

    h0, b0 = screen(heel), screen(butt)
    tt = float(np.clip(np.dot(G - heel, shaft) / (L * L), 0, 1))
    best = (heel, butt)
    for a in np.linspace(0.05, 1.0, 20):
        direc = u * (1 - a) + sp * a
        direc = direc / np.linalg.norm(direc)
        nh = G - tt * L * direc
        nb = G + (1 - tt) * L * direc
        move = max(float(np.linalg.norm(screen(nh) - h0)), float(np.linalg.norm(screen(nb) - b0)))
        if move > 2.05:
            break
        best = (nh, nb)
        nang = math.degrees(math.acos(float(np.clip(abs(np.dot(direc, sp)), -1, 1))))
        if nang <= 14:
            break
    return best


def _lift_plane(sx, sy, nrm, G, d):
    """The 3D point that projects to (sx, sy) and lies in the plane through G."""
    th = math.radians(45 * d)
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(math.radians(PHI)), math.sin(math.radians(PHI))
    A = np.array([sx * c, -sy / cp, sx * s], float)
    B = np.array([-s, -sp / cp, c], float)
    denom = float(np.dot(nrm, B))
    w = _depth(G, d) if abs(denom) < 1e-5 else float(np.dot(nrm, G - A) / denom)
    return A + w * B

# One scale for the whole step, shared by every facing. 1.0 is the Nov 2026 length.
_BONE = ('Lt', 'Lth', 'Lsh')
_SCALE_MIN, _SCALE_MAX = 0.85, 1.20

def _apply_scale(x, scale):
    z = np.array(x, float).copy()
    for n in _BONE:
        z[NI[n]] = float(x[NI[n]]) * float(scale)
    return z

def _hold_colour(x, views, fitted):
    """Nudge the shared pose toward the sprites. A move that adds a glove, skate or helmet miss is refused."""
    z = np.array(x, float).copy()

    def rank(p):
        _, report, _ = joint_misses(p, views)
        gloves = sum(m['kind'] == 'glove' for m in report)
        skates = sum(m['kind'] == 'skate' for m in report)
        helmet = sum(m['kind'] == 'helmet' for m in report)
        wrong = iou = 0.0
        for f, d in fitted:
            m, _, _ = score(p, None, f, d, (0.0, 0.0), search=0)
            wrong += m['wrong']
            iou += m['iou']
        n = max(1, len(fitted))
        return gloves, skates, helmet, wrong / n, -iou / n

    cur = rank(z)
    for step in (2.0, 1.0):
        for n in ('tx', 'y0', 'zp', 'Ra1', 'Ra2', 'La1', 'La2'):
            i = NI[n]
            bz, bk = z, cur
            for delta in (-step, step):
                trial = z.copy()
                trial[i] = float(z[i]) + delta
                if n in ('tx', 'y0', 'zp') and abs(float(trial[i])) > 14:
                    continue
                if not anatomy_ok(trial):
                    continue
                key = rank(trial)
                if key[0] > cur[0] or key[1] > cur[1] or key[2] > cur[2]:
                    continue
                if key[3:] < bk[3:]:
                    bk, bz = key, trial
            z, cur = bz, bk
    return z

def _stretch(x, views):
    """Lengthen the torso and the legs together until the ankles stop getting closer to the skates.

    The smallest scale that reaches that miss count wins, so a length stays at the base when
    stretching does not put another ankle on a skate.
    """
    best = None
    for scale in np.linspace(1.0, _SCALE_MAX, 5):
        z = _apply_scale(x, scale)
        if abs(float(z[NI['lean']])) >= 45:
            z = _place_head(z, views)
        if not anatomy_ok(z):
            continue
        key, report = _key(z, views)
        skates = sum(m['kind'] == 'skate' for m in report)
        helmet = sum(m['kind'] == 'helmet' for m in report)
        rank = (key[0], skates, helmet, abs(float(scale) - 1.0), key[3])
        if best is None or rank < best[0]:
            best = (rank, z, float(scale))
    if best is None:
        return x, 1.0
    return best[1], best[2]

def _upright_scales(fitted, base_xv, base_k, base_stick):
    """One scale for an upright step. Each facing keeps its own run-1 angles.

    Those drawings do not share one arm pose. A scale is kept only when it removes a skate
    miss without moving the mean wrong-colour or IoU off the run-1 scores.
    """
    poses = {f: np.array(base_xv[base_k[f]], float) for f, _d in fitted}
    sticks = {f: base_stick[base_k[f]] for f, _d in fitted}

    def measure(scale):
        gloves = skates = helmet = 0
        wrong = iou = 0.0
        for f, d in fitted:
            z = _apply_scale(poses[f], scale)
            m, off, _ = score(z, sticks[f], f, d, (0.0, 0.0), search=3)
            _, report, _ = joint_misses(z, [(f, d)], {int(f): off})
            gloves += sum(m['kind'] == 'glove' for m in report)
            skates += sum(m['kind'] == 'skate' for m in report)
            helmet += sum(m['kind'] == 'helmet' for m in report)
            wrong += m['wrong']
            iou += m['iou']
        n = max(1, len(fitted))
        return skates, gloves, helmet, wrong / n, iou / n

    base_m = measure(1.0)
    best = (base_m[0], base_m[1], base_m[2], 0.0), 1.0
    for scale in np.linspace(_SCALE_MIN, _SCALE_MAX, 8):
        if abs(scale - 1.0) < 1e-6:
            continue
        skates, gloves, helmet, wrong, iou = measure(float(scale))
        if wrong > base_m[3] + 0.02 or iou < base_m[4] - 0.02:
            continue
        rank = (skates, gloves, helmet, abs(float(scale) - 1.0))
        if rank < best[0]:
            best = (rank, float(scale))
    scale = best[1]
    return {f: _apply_scale(p, scale) for f, p in poses.items()}, scale

def seat_off(x, f, d, stick=None):
    """±3 px. Fewest glove, then skate, then helmet misses. Colour breaks the remaining ties."""
    raw, bestj = [], None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            off = (float(dx), float(dy))
            _, report, dist = joint_misses(x, [(f, d)], {int(f): off})
            gloves = sum(1 for m in report if m['kind'] == 'glove')
            skates = sum(1 for m in report if m['kind'] == 'skate')
            helmet = sum(1 for m in report if m['kind'] == 'helmet')
            key = (gloves + skates + helmet, gloves, skates, helmet)
            raw.append((key, dist, off, report))
            if bestj is None or key < bestj:
                bestj = key
    best = None
    for key, dist, off, report in raw:
        if key != bestj:
            continue
        if stick is None:
            colour = (dist,)
        else:
            m, _, _ = score(x, stick, f, d, off, search=0)
            colour = (round(m['wrong'], 4), round(-m['iou'], 4), dist)
        if best is None or colour < best[0]:
            best = (colour, off, report)
    return best[1], best[2]

def main():
    prev = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    run3 = {int(r['frame']): r for r in prev.get('frames') or []}
    base_xv, base_stick, base_off = _load_baseline()
    base_k = {_FIT['frames'][k] - 1: k for k in range(len(_FIT['frames']))}
    steps = []
    for name, spa, idx in STEP_SPECS:
        views = _anim_views(spa, idx)
        steps.append(dict(name=name, spa=spa, step=idx, views=views))
    steps.append(dict(name='frame 369', spa=None, step=None, views=[(369, 4)]))
    by_frame = {}
    for st in steps:
        for f, d in st['views']:
            if f in base_k:
                by_frame[f] = st

    xv = [None] * len(base_xv)
    stick_out = [None] * len(base_xv)
    rows = [None] * len(base_xv)
    print('fitting %d steps' % len(steps), flush=True)
    for st in steps:
        fitted = [(f, d) for f, d in st['views'] if f in base_k]
        if not fitted:
            continue
        x_base, src = _base_pose(st['views'], base_xv, base_k)
        seed = seed_lean(st['views'])
        upright = seed is None or abs(seed) < 35
        print(' %s  base frame %d  seed %s  %s' % (st['name'], src,
              '-' if seed is None else '%.0f' % seed,
              'upright angles kept' if upright else 'one pose'), flush=True)
        if upright:
            posed, scale = _upright_scales(fitted, base_xv, base_k, base_stick)
            x_shared = None
        else:
            x_shared, scale = _stretch(fit_pose(st['views'], x_base), st['views'])
            x_shared = _hold_colour(x_shared, st['views'], fitted)
            posed = {f: x_shared for f, _d in fitted}
        print('   bone scale %.3f' % scale, flush=True)
        for f, d in fitted:
            k = base_k[f]
            x = posed[f]
            old_x = np.array(base_xv[k], float)
            old_stick = base_stick[k]
            m_old, _, here_old = framed_metrics(old_x, old_stick, f, d)
            if upright:
                # same stick and the colour offset, so a scale of 1 reproduces the run-1 scores
                new_stick = old_stick
                m_new, off_new, _ = score(x, new_stick, f, d, (0.0, 0.0), search=3)
                _, rep_new, _ = joint_misses(x, [(f, d)], {int(f): off_new})
            else:
                new_stick = solve_stick(x, f, d) or old_stick
                off_new, rep_new = seat_off(x, f, d, new_stick)
                m_new, _, _ = score(x, new_stick, f, d, off_new, search=0)
            _, rep_old, _ = joint_misses(old_x, [(f, d)])
            side_old = side_body_error(old_x, st['views'])
            side_use = side_body_error(x, st['views'])
            axis_old = side_old if side_old is not None else here_old
            axis_new = side_use if side_use is not None else ang_err(
                sprite_vec(f, 'body'), model_vec(tmpl.joints(x)[0], d, 'body'))
            xv[k] = x.tolist()
            stick_out[k] = new_stick
            r3 = run3.get(int(f))
            rows[k] = dict(frame=f, dir=d, tag='upright' if upright else 'shared',
                           step=st['name'], scale=round(float(scale), 3),
                           lean_old=round(float(old_x[NI['lean']]), 2),
                           lean_new=round(float(x[NI['lean']]), 2),
                           old=_pack(m_old, axis_old), new=_pack(m_new, axis_new),
                           run3=None if r3 is None else r3.get('new'),
                           viol_old=len(rep_old), viol_new=len(rep_new),
                           viol=rep_new,
                           axis_here_old=None if here_old is None else round(float(here_old), 2),
                           axis_here_new=None if axis_new is None else round(float(axis_new), 2),
                           off=[round(float(off_new[0]), 1), round(float(off_new[1]), 1)])
            ng = sum(m['kind'] == 'glove' for m in rep_new)
            ns = sum(m['kind'] == 'skate' for m in rep_new)
            nh = sum(m['kind'] == 'helmet' for m in rep_new)
            print('   %4d  r1 %.3f/%.3f  axis %s  viol %d   new %.3f/%.3f  axis %s  g%d s%d h%d' % (
                f, m_old['wrong'], m_old['iou'],
                '-' if axis_old is None else '%.1f' % axis_old, len(rep_old),
                m_new['wrong'], m_new['iou'],
                '-' if axis_new is None else '%.1f' % axis_new, ng, ns, nh), flush=True)

    rows = [r for r in rows if r is not None]
    held = []
    old_m = dict(wrong=_mean(rows, 'old', 'wrong'), iou=_mean(rows, 'old', 'iou'),
                 axis=_mean(rows, 'old', 'axis'),
                 viol=float(np.mean([r['viol_old'] for r in rows])), n=len(rows))
    new_m = dict(wrong=_mean(rows, 'new', 'wrong'), iou=_mean(rows, 'new', 'iou'),
                 axis=_mean(rows, 'new', 'axis'),
                 viol=float(np.mean([r['viol_new'] for r in rows])), n=len(rows))
    print('MEAN old wrong %.4f iou %.4f axis %.2f' % (old_m['wrong'], old_m['iou'], old_m['axis']))
    print('MEAN new wrong %.4f iou %.4f axis %.2f' % (new_m['wrong'], new_m['iou'], new_m['axis']))
    shape_beats = new_m['wrong'] < old_m['wrong'] and new_m['iou'] > old_m['iou']
    axis_beats = new_m['axis'] < old_m['axis'] - 1.0
    out = dict(format='nhl-fit-tilt',
               about=__doc__,
               metric='wrong-colour / silhouette IoU (stick from its pixels), side-view body-axis error in degrees, and glove/skate/helmet joints off their pixels',
               old=old_m, new=new_m,
               beats=shape_beats, axis_beats=axis_beats,
               frames=[{k: r[k] for k in ('frame', 'dir', 'tag', 'step', 'scale', 'lean_old', 'lean_new',
                                          'old', 'new', 'run3', 'viol_old', 'viol_new', 'viol',
                                          'axis_here_old', 'axis_here_new', 'off')}
                       for r in rows],
               held_out=held,
               baseline_xv=base_xv, baseline_stick=base_stick, baseline_off=base_off)
    out['xv'] = xv
    out['stick'] = stick_out
    path = os.path.join(ROOT, 'data', 'fit_joints95.json')
    json.dump(out, open(path, 'w'))
    open(path, 'a').write('\n')
    print('wrote', path, 'shape_beats', shape_beats, 'axis_beats', axis_beats)

def held_facing(steps, base_xv, base_stick, base_k):
    """Fit each named step again with the east facing removed, then score that facing."""
    by_name = {st['name']: st for st in steps}
    # which fitted frame's stick to borrow when the held-out frame has none of its own
    rows = []
    for name, drop in HOLDOUT:
        st = by_name[name]
        kept = [(f, d) for f, d in st['views'] if d != drop]
        held = next((f, d) for f, d in st['views'] if d == drop)
        x_base, src = _base_pose(kept, base_xv, base_k)
        print(' hold out %s dir %d (frame %d), base %d' % (name, drop, held[0], src), flush=True)
        x = fit_step(kept, x_base)
        f, d = held
        stick = base_stick[base_k[f]] if f in base_k else base_stick[base_k[src]]
        m, off, eb = framed_metrics(x, stick, f, d)
        # the previous pose, turned to this facing: the fitted frame we would have shown before
        old_src = src if f not in base_k else f
        old_x = np.array(base_xv[base_k[old_src]], float)
        m_old, _, eb_old = framed_metrics(old_x, stick, f, d)
        row = dict(step=name, frame=f, dir=J95.DIRS[d],
                   old=_pack(m_old, eb_old), new=_pack(m, eb),
                   lean_new=round(float(x[NI['lean']]), 2))
        rows.append(row)
        print('   held %d %s  old %.3f/%.3f axis %s   new %.3f/%.3f axis %s' % (
            f, J95.DIRS[d], m_old['wrong'], m_old['iou'],
            '-' if eb_old is None else '%.1f' % eb_old,
            m['wrong'], m['iou'], '-' if eb is None else '%.1f' % eb), flush=True)
    return rows

if __name__ == '__main__':
    main()
