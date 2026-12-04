"""Shared arm base, then a screen warp of at most 2 px.

The base is one set of arm angles per animation step. A vertex then moves at
most 2 px on that frame's screen, and the move does not change depth. If the
2 px is used and a zone is still past 2 px, the base changes. The cap does not.

Tape and the stick blade are not part of this loss.
"""
import math
import numpy as np
from scipy import ndimage as ndi
import tmpl
import fit_joints95 as FJ
import joints95 as J95

CAP = 2.0
ARM = ('Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2')
_SPEC = {name: (spa, idx) for name, spa, idx in FJ.STEP_SPECS}
_MASKS = {}
_JOINTS = {}


def _inv(d):
    th = math.radians(45 * d)
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(math.radians(FJ.PHI)), math.sin(math.radians(FJ.PHI))
    J = np.array([
        [c, 0.0, s],
        [sp * s, -cp, -sp * c],
        [-cp * s, -sp, cp * c],
    ], float)
    return np.linalg.inv(J)


def _masks(f):
    f = int(f)
    if f not in _MASKS:
        M = J95.body_masks(f)
        pm = FJ.part_masks(f)
        hands = pm['gR'] | pm['gL']
        sk = M['skates']['R'] | M['skates']['L']
        _MASKS[f] = {
            'upper': M['upper'],
            'fore': M['fore'] | M['stripe'],
            'hand': hands,
            'pants': M['pants'],
            'sock': M['sock'],
            'head': M['helmet'] | M['face'],
            'torso': M['jersey'] | M['waist'] | M['yoke'] | M['pants'],
            'skate': sk,
            'stick': M['stick'],
        }
    return _MASKS[f]


def _key(name):
    if 'upper arm' in name:
        return 'upper'
    if 'forearm' in name:
        return 'fore'
    if 'glove' in name:
        return 'hand'
    if 'thigh' in name or 'hips' in name:
        return 'pants'
    if 'shin' in name:
        return 'sock'
    if 'head' in name or name == 'neck' or 'mask' in name:
        return 'head'
    if 'trapper' in name or 'blocker' in name:
        return 'hand'
    if name in ('R pad', 'L pad'):
        return 'pants'
    if 'paddle' in name:
        return 'stick'
    if 'skate' in name or (name.endswith('blade') and 'stick' not in name):
        return 'skate'
    if 'stick' in name:
        return 'stick'
    if any(k in name for k in ('torso', 'chest', 'yoke', 'shoulder')):
        return 'torso'
    return None


def _shift(pts, d, ax, ay, off, shape, mask, cache, key):
    if mask is None or int(np.count_nonzero(mask)) < 8:
        return 0.0, 0.0
    if key not in cache:
        cache[key] = ndi.distance_transform_edt(~mask, return_indices=True)
    _, (iy, ix) = cache[key]
    sx, sy, _ = FJ.project(np.asarray(pts, float), d)
    px = np.floor(sx + ax + off[0]).astype(np.int32)
    py = np.floor(sy + ay + off[1]).astype(np.int32)
    h, w = shape
    inside = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    if not inside.any():
        return 0.0, 0.0
    dx = (ix[py[inside], px[inside]] + 0.5) - (sx[inside] + ax + off[0])
    dy = (iy[py[inside], px[inside]] + 0.5) - (sy[inside] + ay + off[1])
    mx, my = float(np.median(dx)), float(np.median(dy))
    L = math.hypot(mx, my)
    if L > CAP:
        mx, my = mx * CAP / L, my * CAP / L
    return mx, my


def apply(parts, d, ax, ay, off, shape, f):
    """Move each part at most 2 px on this frame. Depth stays. Returns the shifts."""
    masks = _masks(f)
    cache = {}
    Jinv = _inv(d)
    shifts = {}
    for q in parts:
        if q.get('region') is not None:
            pts = np.array(q['pts'], float)
            regs = np.asarray(q['region'])
            for name in list(dict.fromkeys(regs.tolist())):
                key = _key(str(name))
                m = regs == name
                mask = None if key is None else masks.get(key)
                dx, dy = _shift(pts[m], d, ax, ay, off, shape, mask, cache, key or name)
                shifts[str(name)] = (dx, dy)
                if dx or dy:
                    pts[m] = pts[m] + Jinv @ np.array([dx, dy, 0.0])
            q['pts'] = pts
            continue
        key = _key(q['name'])
        mask = None if key is None else masks.get(key)
        dx, dy = _shift(q['pts'], d, ax, ay, off, shape, mask, cache, key or '')
        shifts[q['name']] = (dx, dy)
        if dx or dy:
            q['pts'] = np.asarray(q['pts'], float) + Jinv @ np.array([dx, dy, 0.0])
    return shifts


def warp_px(shifts):
    return max((math.hypot(dx, dy) for dx, dy in shifts.values()), default=0.0)


def metrics(x, stick, f, d, off):
    """Nine-class wrong-colour and IoU after the warp, at the stored offset."""
    parts, _, _ = tmpl.build(np.asarray(x, float), 0.7, stick)
    ax, ay = FJ._OR[str(int(f))]
    lab = FJ.labels(f)
    apply(parts, d, ax, ay, off, lab.shape, f)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    img = FJ.raster_parts(parts, cls, d, ax, ay, off, lab.shape)
    return FJ.metrics_of(img, lab)


def _joints(f):
    f = int(f)
    if f not in _JOINTS:
        rec = J95.joints_of(f)
        _JOINTS[f] = None if rec is None else rec['joints']
    return _JOINTS[f]


def _angles(x):
    return {n: float(x[FJ.NI[n]]) for n in ARM}


def _with(x, angles):
    z = np.array(x, float, copy=True)
    for n, v in angles.items():
        z[FJ.NI[n]] = float(v)
    return z


def sleeve_angle(x):
    Jn, _ = tmpl.joints(np.asarray(x, float))
    out = []
    for s in 'RL':
        ua = Jn[s + ' elbow'] - Jn[s + ' shoulder']
        sl = Jn[s + ' wrist'] - Jn[s + ' shoulder']
        nu, ns = float(np.linalg.norm(ua)), float(np.linalg.norm(sl))
        if nu < 1e-6 or ns < 1e-6:
            out.append(0.0)
            continue
        out.append(math.degrees(math.acos(float(np.clip(np.dot(ua, sl) / (nu * ns), -1, 1)))))
    return out


def _chamfer(x, f, d, off):
    """p95 distance from the warped arm tubes to the sleeve pixels."""
    masks = _masks(f)
    sleeve = masks['upper'] | masks['fore']
    if int(np.count_nonzero(sleeve)) < 8:
        return 0.0
    parts, _, _ = tmpl.build(np.asarray(x, float), 1.6, None)
    arm = []
    for q in parts:
        if q.get('region') is not None:
            m = np.array(['upper arm' in str(r) or 'forearm' in str(r) for r in q['region']])
            if m.any():
                arm.append(dict(name='R upper arm', pts=q['pts'][m]))
        elif 'upper arm' in q['name'] or 'forearm' in q['name']:
            arm.append(q)
    if not arm:
        return 0.0
    ax, ay = FJ._OR[str(int(f))]
    apply(arm, d, ax, ay, off, sleeve.shape, f)
    pts = np.concatenate([q['pts'] for q in arm])
    sx, sy, _ = FJ.project(pts, d)
    px = np.floor(sx + ax + off[0]).astype(np.int32)
    py = np.floor(sy + ay + off[1]).astype(np.int32)
    h, w = sleeve.shape
    inside = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    if not inside.any():
        return 0.0
    key = ('sleeve', int(f))
    if key not in _MASKS:
        _MASKS[key] = ndi.distance_transform_edt(~sleeve)
    dist = _MASKS[key][py[inside], px[inside]]
    return float(np.percentile(dist, 95))


def arm_error(x, f, d, off):
    """Elbow, wrist and sleeve miss after the 2 px warp. Hidden arms add nothing."""
    J = _joints(f)
    err = []
    if J:
        Jn, _ = tmpl.joints(np.asarray(x, float))
        for side in 'RL':
            for kind in ('elbow', 'wrist'):
                rec = J.get(kind + '_' + side)
                if not rec or rec.get('est'):
                    continue
                px, py = FJ._proj(Jn[side + ' ' + kind], d, f, off)
                err.append(max(0.0, math.hypot(px - rec['x'], py - rec['y']) - CAP))
    sleeve = _chamfer(x, f, d, off)
    if sleeve:
        err.append(sleeve)
    if not err:
        return 0.0
    return float(np.mean(err))


def _joint_ds(x, f, d, off):
    Jn, _ = tmpl.joints(np.asarray(x, float))
    pm = FJ.part_masks(f, d)
    out = {}
    for name, key in (('R glove', 'gR'), ('L glove', 'gL'), ('head', 'helm'),
                      ('R ankle', 'sR'), ('L ankle', 'sL')):
        out[name] = FJ._dist(pm[key], *FJ._proj(Jn[name], d, f, off))
    return out


def _descend(start, loss, ok):
    angles = dict(start)
    cur = loss(angles)
    for step in (12.0, 6.0, 3.0):
        for _ in range(6):
            moved = False
            for n in ARM:
                best_a, best = angles, cur
                for delta in (-step, step):
                    trial = dict(angles)
                    trial[n] = angles[n] + delta
                    if not ok(trial):
                        continue
                    L = loss(trial)
                    if L < best - 0.15:
                        best, best_a = L, trial
                        moved = True
                angles, cur = best_a, best
            if not moved:
                break
    return angles, cur


def _fit_group(poses, views, offs, upright, old_scores):
    """poses: frame -> pose. views are (frame, dir) that have a pose."""
    frames = [f for f, _d in views if f in poses]
    views = [(f, d) for f, d in views if f in poses]
    if not views:
        return poses, 'no views'

    def off(f):
        return offs.get(int(f), (0.0, 0.0))

    base_loss = sum(arm_error(poses[f], f, d, off(f)) for f, d in views)
    sleeves = {f: sleeve_angle(poses[f]) for f in frames}
    joints = {(f, d): _joint_ds(poses[f], f, d, off(f)) for f, d in views}

    def pose_for(angles, f):
        return _with(poses[f], angles)

    def ok(angles):
        for f, d in views:
            z = pose_for(angles, f)
            if not FJ.anatomy_ok(z):
                return False
            for a, cap in zip(sleeve_angle(z), sleeves[f]):
                if a > max(tmpl.SHOULDER_CONE, cap) + 0.05:
                    return False
            ds = _joint_ds(z, f, d, off(f))
            base = joints[(f, d)]
            for name, dd in ds.items():
                b = base.get(name)
                if dd is not None and b is not None and dd > b + CAP + 0.05:
                    return False
        return True

    def loss(angles):
        return sum(arm_error(pose_for(angles, f), f, d, off(f)) for f, d in views)

    start = _angles(poses[frames[0]])
    if upright and len(frames) > 1:
        start = {n: float(np.median([poses[f][FJ.NI[n]] for f in frames])) for n in ARM}
    angles, new_loss = _descend(start, loss, ok)
    if not ok(angles) or new_loss > base_loss - 0.15:
        return poses, 'angles kept  %.1f' % base_loss
    trial = {f: pose_for(angles, f) for f in frames}

    def mean(ps):
        w = i = 0.0
        scored = [(f, d) for f, d in views if f in old_scores]
        for f, d in scored:
            st = FJ.solve_stick(ps[f], f, d)
            m = metrics(ps[f], st, f, d, off(f))
            w += m['wrong']
            i += m['iou']
        n = max(1, len(scored))
        return w / n, i / n

    ow = float(np.mean([old_scores[f]['wrong'] for f in frames if f in old_scores]))
    oi = float(np.mean([old_scores[f]['iou'] for f in frames if f in old_scores]))
    nw, ni = mean(trial)
    if nw > ow + 0.02 or ni < oi - 0.02:
        return poses, 'angles kept  colour %.3f/%.3f' % (nw, ni)
    return trial, 'arm %.1f -> %.1f' % (base_loss, new_loss)


def fit_all(fit, old_scores):
    """Write a shared arm base per step. Upright keeps its angles when the gate fails."""
    offs = {int(r['frame']): tuple(r['off']) for r in fit['frames']}
    groups = {}
    for i, r in enumerate(fit['frames']):
        groups.setdefault(r['step'], []).append(i)
    for step, idxs in groups.items():
        poses = {int(fit['frames'][i]['frame']): np.array(fit['xv'][i], float) for i in idxs}
        upright = all(fit['frames'][i]['tag'] == 'upright' for i in idxs)
        spec = _SPEC.get(step)
        if spec and spec[0] and not upright:
            views = FJ._anim_views(spec[0], spec[1])
            # One pose for the step. Facings that are not stored still use it.
            shared = next(iter(poses.values()))
            for f, _d in views:
                poses.setdefault(f, shared.copy())
        else:
            views = [(int(fit['frames'][i]['frame']), int(fit['frames'][i]['dir'])) for i in idxs]
        new_poses, note = _fit_group(poses, views, offs, upright, old_scores)
        for i in idxs:
            f = int(fit['frames'][i]['frame'])
            fit['xv'][i] = new_poses[f].tolist()
        print(' %s  %s' % (step, note), flush=True)
    return fit
