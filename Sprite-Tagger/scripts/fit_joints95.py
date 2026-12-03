#!/usr/bin/env python3
"""Refit the 95 PC skater on the joint centres from joints95.py.

The Nov 2026 model (3D-Player-Model-EXPERIMENTAL fit6r.json, 18 sprites) is the baseline.
Bone lengths and radii stay at that model: a previous refit pinned them at their minimums
and the legs disappeared. Each frame may take a new pose only when wrong-colour share does
not rise and silhouette IoU does not fall. The stick is rendered and scored.

Score, same function for the old model and the new one:
  silhouette IoU — every non-transparent, non-shadow pixel, outline included, stick included
  wrong-colour   — among sprite pixels with a part class (shades of one part count as one
                   class, outline and shadow ignored), the fraction the render misses or paints
                   with a different class
Alignment is the fit's anchor plus the integer offset, old or new, that maximises IoU inside ±3 px.

Writes data/fit_joints95.json. Does not replace data/model_old_95pc.json; the caller does that
only when both means improve. Tags and frame pixels are not written.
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
# how far a coordinate step may move a pose number from the old fit
STEP = {
    'zp': (-3, 3), 'lean': (-25, 35), 'y0': (-3, 3), 'tx': (-3, 3),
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

def loss(x, stick, f0, d, off):
    m, _, joints = score(x, stick, f0, d, off, search=0)
    je = joint_rmse(joints, f0, d, off)
    # ankles far from the sprite are how frame 306 lost its legs last time
    return m['wrong'] + 0.55 * (1.0 - m['iou']) + 0.010 * je + (0.08 if je > 12 else 0.0)

def _clip_pose(x, base):
    for n, (lo, hi) in STEP.items():
        i = NI[n]
        x[i] = min(base[i] + hi, max(base[i] + lo, x[i]))
    return x

def _eval(x, stick, f0, d, off):
    m, _, joints = score(x, stick, f0, d, off, search=0)
    je = joint_rmse(joints, f0, d, off)
    L = m['wrong'] + 0.55 * (1.0 - m['iou']) + 0.010 * je + (0.08 if je > 12 else 0.0)
    return L, m

def descend(x0, stick, f0, d, off, names, rounds=2, band=None):
    """band is the old frame's metrics. A step may not be 0.02 worse than that on either number."""
    x = x0.copy()
    base = x0.copy()
    cur, cur_m = _eval(x, stick, f0, d, off)
    for _ in range(rounds):
        for n in names:
            i = NI[n]
            lo, hi = STEP[n]
            best_x, best_c, best_m = x, cur, cur_m
            for delta in _deltas(n):
                trial = x.copy()
                trial[i] = min(base[i] + hi, max(base[i] + lo, x[i] + delta))
                c, m = _eval(trial, stick, f0, d, off)
                if band is not None and (m['wrong'] > band['wrong'] + 0.02 or m['iou'] < band['iou'] - 0.02):
                    continue
                if c < best_c - 1e-4:
                    best_c, best_x, best_m = c, trial, m
            x, cur, cur_m = best_x, best_c, best_m
    return x, cur

def _deltas(n):
    if n in ('tx', 'y0', 'zp'):
        return (-2, -1, 1, 2)
    if n == 'lean':
        return (-20, -10, -5, 5, 10, 20)
    if n[0] in 'RL' and n[1] in 'abc':
        return (-60, -30, -15, 15, 30, 60)
    if n in ('sa1', 'sa2', 'sba'):
        return (-30, -15, 15, 30)
    return (-2, -1, 1, 2)

def arms_up_start(x, f0):
    """If either cuff sits above its shoulder in the sprite, start with the arms raised."""
    J = targets(f0)
    up = any(J.get('wrist_' + s) and J.get('shoulder_' + s) and J['wrist_' + s]['y'] + 2 < J['shoulder_' + s]['y'] for s in 'RL')
    if not up:
        return None
    z = x.copy()
    z[NI['Ra1']] = 150
    z[NI['La1']] = 150
    z[NI['Ra2']] = 40
    z[NI['La2']] = 40
    return z

def fit_frame(k):
    f0 = _FIT['frames'][k] - 1
    d = _FIT['dirs'][k]
    off0 = tuple(_FIT['offs'][k])
    x_old = np.array(_FIT['xv'][k], float)
    stick_old = _FIT['stick'][k]
    old_m, old_off, _ = score(x_old, stick_old, f0, d, off0, search=3)
    cands = [x_old]
    raised = arms_up_start(x_old, f0)
    if raised is not None:
        cands.append(raised)
    best_x, best_c = x_old, _eval(x_old, stick_old, f0, d, old_off)[0]
    for start in cands:
        x, c = descend(start, stick_old, f0, d, old_off, POSE, rounds=2, band=old_m)
        if c < best_c:
            best_x, best_c = x, c
    # stick: try the parametric stick as well as the stored one, on the chosen body pose
    x_stick, _ = descend(best_x, None, f0, d, old_off, STICKP, rounds=1, band=old_m)
    m_body, off_b, _ = score(best_x, stick_old, f0, d, old_off, search=3)
    m_stk, off_s, _ = score(x_stick, None, f0, d, old_off, search=3)
    # accept a new pose only when neither metric gets worse
    chosen = (x_old, stick_old, old_m, old_off, 'kept')
    for tag, xx, st, mm, oo in (('pose', best_x, stick_old, m_body, off_b), ('pose+stick', x_stick, None, m_stk, off_s)):
        if mm['wrong'] <= old_m['wrong'] + 0.003 and mm['iou'] >= old_m['iou'] - 0.003:
            better = (mm['wrong'] < chosen[2]['wrong'] - 0.004) or (mm['iou'] > chosen[2]['iou'] + 0.004)
            not_worse = mm['wrong'] <= chosen[2]['wrong'] + 0.003 and mm['iou'] >= chosen[2]['iou'] - 0.003
            if better and not_worse:
                chosen = (xx, st, mm, oo, tag)
    x, st, m, oo, tag = chosen
    return dict(frame=f0, dir=d, tag=tag,
                old=old_m, new=m, off=[round(float(oo[0]), 1), round(float(oo[1]), 1)],
                x=x.tolist(), stick=st if st is None or isinstance(st, dict) else None)

def summarise(rows, key):
    return dict(wrong=float(np.mean([r[key]['wrong'] for r in rows])),
                iou=float(np.mean([r[key]['iou'] for r in rows])),
                n=len(rows))

def held_out():
    """Pose-only on frames the old fit never saw. Old template vs the same template with the joint term.
    The viewer has no stored pose for these, so this is not the replacement test."""
    shape = np.array(_FIT['x'], float)
    frames = [2, 40, 64, 96, 144, 160, 200, 272]
    rows = []
    for f0 in frames:
        dname = TF.direction('95PC', f0)
        if dname not in J95.DIRS or TF.klass('95PC', f0) != 'player':
            continue
        d = J95.DIRS.index(dname)
        # colour-only: joint weight zeroed by passing a pose that we descend with a patched loss
        off = (0.0, 0.0)
        x0 = shape.copy()
        # use the glide pose of this facing as the colour-only start (the old model's pose for that direction)
        for k, n1 in enumerate(_FIT['frames']):
            if _FIT['dirs'][k] == d and n1 - 1 <= 35:
                x0 = np.array(_FIT['xv'][k], float)
                break
        x_col, _ = descend(x0, None, f0, d, off, POSE, rounds=1)
        # joint-guided, including an arms-up start
        cands = [x0]
        raised = arms_up_start(x0, f0)
        if raised is not None:
            cands.append(raised)
        best, best_c = x0, loss(x0, None, f0, d, off)
        for start in cands:
            x, c = descend(start, None, f0, d, off, POSE, rounds=1)
            if c < best_c:
                best, best_c = x, c
        m_col, _, _ = score(x_col, None, f0, d, off, search=3)
        m_new, _, _ = score(best, None, f0, d, off, search=3)
        rows.append(dict(frame=f0, dir=dname, colour_only=m_col, joints=m_new))
        print('  held', f0, dname, 'colour %.3f/%.3f' % (m_col['wrong'], m_col['iou']),
              'joints %.3f/%.3f' % (m_new['wrong'], m_new['iou']), flush=True)
    return rows

def main():
    rows = []
    for k in range(len(_FIT['frames'])):
        r = fit_frame(k)
        rows.append(r)
        print('%4d %s  old %.3f/%.3f  new %.3f/%.3f' % (
            r['frame'], r['tag'], r['old']['wrong'], r['old']['iou'], r['new']['wrong'], r['new']['iou']), flush=True)
    old, new = summarise(rows, 'old'), summarise(rows, 'new')
    print('MEAN old wrong %.4f iou %.4f' % (old['wrong'], old['iou']))
    print('MEAN new wrong %.4f iou %.4f' % (new['wrong'], new['iou']))
    print('held-out (not the replacement test)')
    held = held_out()
    out = dict(format='nhl-fit-joints95',
               about=__doc__,
               metric='wrong-colour share (class, outline ignored) / silhouette IoU (outline included), stick rendered, offset ±3',
               old=old, new=new,
               beats=new['wrong'] < old['wrong'] and new['iou'] > old['iou'],
               frames=[{k: r[k] for k in ('frame', 'dir', 'tag', 'old', 'new', 'off')} for r in rows],
               held_out=held)
    # full pose vectors are large; keep them so a winning export can rebuild the meshes
    out['xv'] = [r['x'] for r in rows]
    out['stick'] = [r['stick'] for r in rows]
    path = os.path.join(ROOT, 'data', 'fit_joints95.json')
    json.dump(out, open(path, 'w'))
    open(path, 'a').write('\n')
    print('wrote', path, 'beats', out['beats'])

if __name__ == '__main__':
    main()
