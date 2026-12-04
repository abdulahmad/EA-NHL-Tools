#!/usr/bin/env python3
"""Refit the 95 PC skater on the joint centres, one pose per animation step.

Bone lengths and radii stay at the Nov 2026 model. A previous refit pinned them at their
minimums and the legs disappeared. The root pitch (`lean`) may sit anywhere from -90
(face up, along -z) to +90 (face down, along +z). It is not a band around the old pose.
The facings of one SPA step share that root pitch. Each facing keeps its own limb
angles when that still meets the side-view axis. When it does not (a lying frame whose
old legs still point at the ice), the legs follow the shared pose: tmpl.joints does not
parent the legs to `lean`, and the bone lengths stay as they are.

The score weights the side facings and adds the body-axis error in degrees (head to the
ankles, and the trunk from neck to the hips). An upright body on a lying frame loses on
the side views even when the end-on silhouette matches. The stick is the previous one,
rendered in the reported numbers and left out of the search.

Writes data/fit_joints95.json. Tags and frame pixels are not written.
"""
import os, sys, json, math, base64
import numpy as np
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
    pts, cls, joints = build_pts(x, stick)
    best = None
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            img = render(pts, cls, d, ax, ay, (off[0] + dx, off[1] + dy), lab.shape)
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

def _shape_at(x, f, d, off):
    pts, cls, _ = body_cloud(x)
    lab = labels_body(f)
    ax, ay = _OR[str(int(f))]
    img = render(pts, cls, d, ax, ay, off, lab.shape)
    m = metrics_of(img, lab)
    return m['wrong'] + 0.55 * (1.0 - m['iou']), m

def refine_facing(old, shared, f, d, views):
    """This facing's limbs, the step's lean. The side-view axis stops the legs standing back up."""
    lean = float(shared[NI['lean']])
    base = np.asarray(old, float)
    x0 = base.copy()
    x0[NI['lean']] = lean
    x0 = _clip_pose(x0, base)
    starts = [x0]
    leg = with_leg_seed(x0, base, lean)
    if leg is not None:
        starts.append(leg)
    best = None
    for st in starts:
        off = align_offs(st, [(f, d)])[int(f)]

        def L(z, off=off):
            sh, m = _shape_at(z, f, d, off)
            side = side_body_error(z, views)
            axis = 0.0 if side is None else min(0.30, 0.004 * side)
            return sh + axis, side

        z = st.copy()
        z[NI['lean']] = lean
        cur, side = L(z)
        for _ in range(2):
            for n in POSE:
                if n == 'lean':
                    continue
                i = NI[n]
                bz, bc = z, cur
                for delta in _deltas(n):
                    trial = z.copy()
                    trial[i] = z[i] + delta
                    trial = _clip_pose(trial, base)
                    trial[NI['lean']] = lean
                    if abs(trial[i] - z[i]) < 1e-9:
                        continue
                    c, _ = L(trial)
                    if c < bc - 1e-4:
                        bc, bz = c, trial
                z, cur = bz, bc
        cur, side = L(z)
        if best is None or cur < best[0]:
            best = (cur, z, side)
    return best[1], best[2]

_ARMS = ('Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2', 'tx', 'y0', 'zp')

def polish_arms(shared, f, d):
    """Move the arms of a shared lying pose. The legs and the root pitch stay."""
    lean = float(shared[NI['lean']])
    legs = {n: float(shared[NI[n]]) for n in LEG_PITCH + LEG_YAW}
    x0 = np.asarray(shared, float).copy()
    off = align_offs(x0, [(f, d)])[int(f)]
    z = x0.copy()

    def L(z, off=off):
        return _shape_at(z, f, d, off)[0]

    cur = L(z)
    for _ in range(2):
        for n in _ARMS:
            i = NI[n]
            bz, bc = z, cur
            for delta in _deltas(n):
                trial = z.copy()
                trial[i] = z[i] + delta
                trial = _clip_pose(trial, x0)
                trial[NI['lean']] = lean
                for n2, v in legs.items():
                    trial[NI[n2]] = v
                if abs(trial[i] - z[i]) < 1e-9:
                    continue
                c = L(trial)
                if c < bc - 1e-4:
                    bc, bz = c, trial
            z, cur = bz, bc
    return z

def main():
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
        print(' %s  base frame %d  seed %s' % (st['name'], src,
              '%.0f' % seed_lean(st['views']) if seed_lean(st['views']) is not None else '-'), flush=True)
        x = fit_step(st['views'], x_base)
        side_new = side_body_error(x, st['views'])
        print('   lean %.1f  side-axis %.1f' % (x[NI['lean']], side_new if side_new is not None else float('nan')), flush=True)
        for f, d in fitted:
            k = base_k[f]
            old_x = np.array(base_xv[k], float)
            old_stick = base_stick[k]
            x_face, side_face = refine_facing(old_x, x, f, d, st['views'])
            # a facing whose own legs cannot lie down takes the shared legs
            if side_new is not None and side_face is not None and side_face > side_new + 12.0:
                x_use = polish_arms(x, f, d)
                tag = 'root+arms'
            else:
                x_use = x_face
                tag = 'root+limbs'
            m_old, off_old, here_old = framed_metrics(old_x, old_stick, f, d)
            m_new, off_new, here_new = framed_metrics(x_use, old_stick, f, d)
            side_old = side_body_error(old_x, st['views'])
            side_use = side_body_error(x_use, st['views'])
            # end-on frames report the side-view error, which is the pitch. A lone drawing reports its own.
            axis_old = side_old if side_old is not None else here_old
            axis_new = side_use if side_use is not None else here_new
            xv[k] = x_use.tolist()
            stick_out[k] = old_stick
            rows[k] = dict(frame=f, dir=d, tag=tag, step=st['name'],
                           lean_old=round(float(old_x[NI['lean']]), 2),
                           lean_new=round(float(x_use[NI['lean']]), 2),
                           old=_pack(m_old, axis_old), new=_pack(m_new, axis_new),
                           axis_here_old=None if here_old is None else round(float(here_old), 2),
                           axis_here_new=None if here_new is None else round(float(here_new), 2),
                           off=[round(float(off_new[0]), 1), round(float(off_new[1]), 1)])
            print('   %4d  old %.3f/%.3f  axis %s   new %.3f/%.3f  axis %s' % (
                f, m_old['wrong'], m_old['iou'],
                '-' if axis_old is None else '%.1f' % axis_old,
                m_new['wrong'], m_new['iou'],
                '-' if axis_new is None else '%.1f' % axis_new), flush=True)

    rows = [r for r in rows if r is not None]
    held = held_facing(steps, base_xv, base_stick, base_k)
    old_m = dict(wrong=_mean(rows, 'old', 'wrong'), iou=_mean(rows, 'old', 'iou'),
                 axis=_mean(rows, 'old', 'axis'), n=len(rows))
    new_m = dict(wrong=_mean(rows, 'new', 'wrong'), iou=_mean(rows, 'new', 'iou'),
                 axis=_mean(rows, 'new', 'axis'), n=len(rows))
    print('MEAN old wrong %.4f iou %.4f axis %.2f' % (old_m['wrong'], old_m['iou'], old_m['axis']))
    print('MEAN new wrong %.4f iou %.4f axis %.2f' % (new_m['wrong'], new_m['iou'], new_m['axis']))
    shape_beats = new_m['wrong'] < old_m['wrong'] and new_m['iou'] > old_m['iou']
    axis_beats = new_m['axis'] < old_m['axis'] - 1.0
    out = dict(format='nhl-fit-tilt',
               about=__doc__,
               metric='wrong-colour / silhouette IoU (stick rendered, offset ±3) and side-view body-axis error in degrees',
               old=old_m, new=new_m,
               beats=shape_beats, axis_beats=axis_beats,
               frames=[{k: r[k] for k in ('frame', 'dir', 'tag', 'step', 'lean_old', 'lean_new',
                                          'old', 'new', 'axis_here_old', 'axis_here_new', 'off')}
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
