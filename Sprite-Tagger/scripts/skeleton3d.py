#!/usr/bin/env python3
"""3D skeleton check of the sub-zone detections (GEO-45).

The unit is the SPF frame (SPF is how frames are imported into the game). One pose is the set of SPF frames that show
the same body position in up to 8 facings (the frames an SPA step uses across its 8 directions). Each facing is a known
camera yaw, so the part centroids of all facings of a pose fit one set of 3D joints (orthographic view, the game's
vertical squash `s` fitted from the data). SPA sequences are used only for temporal order: which pose follows which.
Poses linked in time (or sharing frames) are fitted together over time, with smoothness between consecutive poses
(frame adjacency), global bone-length priors and a weak template prior; a robust (Huber) loss plays the role of RANSAC.

Each frame is then checked against a leave-one-frame-out fit (the frame's own pixels are not used to predict it):
  - parts close to the reprojection get a higher conf_parts, far ones are lowered and flagged (outliers);
  - a left/right pair that fits clearly better swapped is swapped (auto data only, never approved/Abdul data);
  - missing parts that the skeleton places on the sprite are written as low-confidence suggestions.
Part adjacency (which parts should or must not touch) weights the fit and also feeds the confidence and the swap test.

Order: detect_subzones.py, genesis_stripes_ml.py, skeleton3d.py, subzones_eval.py.
Writes data/subzones_<game>.auto.json (conf_parts, flags, 'skel', 'suggest') and data/skeleton3d.json (metrics).
Frame pixels and tag files are never changed."""
import json, os, sys, math, base64, collections, time
import stick_parts
import tags_final as TF
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
J = lambda p: json.load(open(os.path.join(ROOT, p)))
GAMES = ['94g', '93g', '94s', '95pc']
NM = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95PC'}
DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
JOINTS = ['helmet', 'mask', 'face', 'eye_R', 'eye_L', 'mouth', 'yoke_outer', 'yoke_inner', 'arm_stripe_R', 'arm_stripe_L',
          'glove_R', 'glove_L', 'waist_stripe', 'pant_stripe_R', 'pant_stripe_L', 'pad_R', 'pad_L', 'sock_stripe_R',
          'sock_stripe_L', 'skate_R', 'skate_L', 'skate_blade_R', 'skate_blade_L', 'stick_knob', 'stick_heel', 'stick_tip']
# the stick shaft is left out: it swings freely and its centroid is not a joint
JI = {j: i for i, j in enumerate(JOINTS)}
STICK_J = ('stick_knob', 'stick_heel', 'stick_tip')
ALIAS = {'hand_R': 'glove_R', 'hand_L': 'glove_L', 'blocker': 'glove_R', 'catcher': 'glove_L'}
SIDED = ['glove', 'skate', 'skate_blade', 'eye', 'arm_stripe', 'pant_stripe', 'sock_stripe', 'pad']
BONES = [('helmet', 'face'), ('mask', 'yoke_outer'), ('face', 'eye_R'), ('face', 'eye_L'), ('face', 'mouth'), ('eye_R', 'eye_L'),
         ('face', 'yoke_outer'), ('helmet', 'yoke_outer'), ('yoke_outer', 'yoke_inner'), ('yoke_outer', 'arm_stripe_R'),
         ('yoke_outer', 'arm_stripe_L'), ('arm_stripe_R', 'glove_R'), ('arm_stripe_L', 'glove_L'), ('yoke_outer', 'waist_stripe'),
         ('waist_stripe', 'pant_stripe_R'), ('waist_stripe', 'pant_stripe_L'), ('pant_stripe_R', 'sock_stripe_R'),
         ('pant_stripe_L', 'sock_stripe_L'), ('sock_stripe_R', 'skate_R'), ('sock_stripe_L', 'skate_L'), ('skate_R', 'skate_blade_R'),
         ('skate_L', 'skate_blade_L'), ('skate_R', 'skate_L'), ('pad_R', 'skate_R'), ('pad_L', 'skate_L'), ('waist_stripe', 'pad_R'),
         ('waist_stripe', 'pad_L'), ('glove_R', 'stick_knob'), ('glove_L', 'stick_knob'), ('stick_knob', 'stick_heel'), ('stick_heel', 'stick_tip')]   # hand -> knob -> heel -> tip
# part adjacency: pairs that should touch (expected) and pairs that cannot (impossible). Names are stored sub-zone names.
EXPECT = [('glove_R', 'arm_stripe_R'), ('glove_L', 'arm_stripe_L'), ('skate_R', 'skate_blade_R'), ('skate_L', 'skate_blade_L'),
          ('sock_stripe_R', 'skate_R'), ('sock_stripe_L', 'skate_L'), ('sock_stripe_R', 'pant_stripe_R'), ('sock_stripe_L', 'pant_stripe_L'),
          ('eye_R', 'face'), ('eye_L', 'face'), ('mouth', 'face'), ('helmet', 'face'), ('yoke_outer', 'face'), ('yoke_outer', 'helmet'),
          ('yoke_inner', 'yoke_outer'), ('stick_knob', 'glove_R'), ('stick_knob', 'glove_L'), ('stick_knob', 'hand_R'), ('stick_knob', 'hand_L'),
          ('stick_knob', 'blocker'), ('stick_knob', 'catcher'), ('stick_knob', 'stick_heel'), ('stick_heel', 'stick_tip'), ('stick_tape', 'stick_heel'), ('stick_tape', 'stick_tip'), ('pad_R', 'skate_R'), ('pad_L', 'skate_L')]
IMPOSSIBLE = [('glove_R', 'arm_stripe_L'), ('glove_L', 'arm_stripe_R'), ('skate_R', 'skate_blade_L'), ('skate_L', 'skate_blade_R'),
              ('sock_stripe_R', 'skate_L'), ('sock_stripe_L', 'skate_R'), ('pad_R', 'skate_L'), ('pad_L', 'skate_R'),
              ('eye_R', 'skate_R'), ('eye_L', 'skate_L'), ('eye_R', 'skate_L'), ('eye_L', 'skate_R'), ('helmet', 'skate_R'),
              ('helmet', 'skate_L'), ('mouth', 'skate_R'), ('mouth', 'skate_L'), ('yoke_outer', 'skate_R'), ('yoke_outer', 'skate_L'),
              ('helmet', 'sock_stripe_R'), ('helmet', 'sock_stripe_L'), ('eye_R', 'sock_stripe_R'), ('eye_L', 'sock_stripe_L')]
EXP_OF = collections.defaultdict(set); IMP_OF = collections.defaultdict(set)
for a, b in EXPECT: EXP_OF[a].add(b); EXP_OF[b].add(a)
for a, b in IMPOSSIBLE: IMP_OF[a].add(b); IMP_OF[b].add(a)

_C = {}
def C(key, fn):
    if key not in _C: _C[key] = fn()
    return _C[key]
frames = lambda g: C(('fr', g), lambda: J('frames/%s.frames.json' % g))
auto = lambda g: C(('au', g), lambda: J('data/subzones_%s.auto.json' % g))
tags = lambda g: C(('tg', g), lambda: J('data/%s.tags.json' % g)['frames'])
anims = lambda g: C(('an', g), lambda: J('data/anims_%s.json' % g))
origins = lambda g: C(('or', g), lambda: J('data/origins_%s.json' % g)['origin'])
fmatch = lambda: C('fm', lambda: J('data/frame_matches.json')['games'])
def approved(g):
    p = os.path.join(ROOT, 'data', 'subzones_%s.json' % g)
    return C(('ap', g), lambda: (json.load(open(p)).get('frames', {}) if os.path.exists(p) else {}))

def cells_of(runs):
    return [i for s, n in runs for i in range(s, s + n)]

def stick_cells(e):
    px = e.get('px') or {}
    S, T, H = [], [], []
    for k, runs in px.items():
        cs = cells_of(runs)
        if k in ('stick', 'stick_shaft', 'stick_blade'): S += cs
        elif k == 'stick_tape': T += cs
        elif k in stick_parts.HANDS: H += cs
    return S, T, H

def frame_stick(g, f, mirror=False):
    """origin-relative knob/heel/tip (visible points only, for the 3D fit), or {} if this frame has no visible stick"""
    e = auto(g)['frames'].get(f); fr = frames(g)['frames'].get(f); o = origins(g).get(f)
    if not e or not fr or not o: return {}
    S, T, H = stick_cells(e)
    px = base64.b64decode(fr['b64']); tr = frames(g)['transparent']
    lm = stick_parts.landmarks(S, T, H, fr['w'], g, px, tr=tr, h=fr['h'])
    if not lm: return {}
    occ = set(lm.get('occluded') or [])
    out = {}
    for j, key in (('stick_knob', 'knob'), ('stick_heel', 'heel'), ('stick_tip', 'tip')):
        if key in occ or key not in lm: continue   # inferred / missing points are not 3D observations
        u, v = lm[key][0] - o[0], lm[key][1] - o[1]
        if mirror: u = -u
        out[j] = (u, v)
    return out

def export_joints(g, f, P_rel):
    """sprite-pixel pred: body joints snapped onto their part pixels (omitted if the part is not in the frame); stick from landmarks or missing.
    pred_fit is the unsapped 3D projection, kept for lr_resplit."""
    e = auto(g)['frames'][f]; fr = frames(g)['frames'][f]; o = origins(g)[f]
    w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64'])
    part_cells = {}
    for sub, runs in e.get('px', {}).items():
        j = ALIAS.get(sub, sub)
        if j in STICK_J or j not in JI: continue
        part_cells.setdefault(j, []).extend(cells_of(runs))
    pred_fit = {j: [round(q[0] + o[0], 1), round(q[1] + o[1], 1)] for j, q in (P_rel or {}).items() if j not in STICK_J}
    pred = {}
    for j, cells in part_cells.items():
        if j not in (P_rel or {}) or not cells: continue
        x, y = P_rel[j][0] + o[0], P_rel[j][1] + o[1]
        best = min(cells, key=lambda i: (x - (i % w + .5)) ** 2 + (y - (i // w + .5)) ** 2)
        pred[j] = [best % w + .5, best // w + .5]
    S, T, H = stick_cells(e)
    lm = stick_parts.landmarks(S, T, H, w, g, px, tr=frames(g)['transparent'], h=h)
    stick = None
    if lm:
        stick = {k: [lm[k][0], lm[k][1]] for k in ('knob', 'heel', 'tip') if k in lm and k not in (lm.get('missing') or [])}
        if lm.get('occluded'): stick['occluded'] = list(lm['occluded'])
        if lm.get('missing'): stick['missing'] = list(lm['missing'])
        for k in ('knob', 'heel', 'tip'):
            if k in stick: pred['stick_' + k] = stick[k]
    return pred, pred_fit, stick


def frame_parts(g, f, mirror=False):
    """{joint: (u, v)} relative to the sprite origin (player position); mirrored frames flip u and swap R/L"""
    e = auto(g)['frames'].get(f); fr = frames(g)['frames'].get(f); o = origins(g).get(f)
    if not e or not fr or not o: return {}
    w = fr['w']; out = {}
    for sub, runs in e['px'].items():
        j = ALIAS.get(sub, sub)
        if j not in JI or j in STICK_J: continue
        cs = cells_of(runs)
        u = sum(i % w for i in cs) / len(cs) + 0.5 - o[0]; v = sum(i // w for i in cs) / len(cs) + 0.5 - o[1]
        if mirror:
            u = -u
            if j.endswith('_R'): j = j[:-2] + '_L'
            elif j.endswith('_L'): j = j[:-2] + '_R'
        out[j] = (u, v)
    out.update(frame_stick(g, f, mirror))
    return out

def part_adjacency(g, f):
    """per sub-zone: (#expected neighbours touching, #impossible neighbours touching, impossible names)"""
    e = auto(g)['frames'].get(f); fr = frames(g)['frames'].get(f)
    if not e or not fr: return {}
    w = fr['w']; lab = {}
    for sub, runs in e['px'].items():
        for i in cells_of(runs): lab[i] = sub
    touch = collections.defaultdict(set)
    for i, s in lab.items():
        x, y = i % w, i // w
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx or dy) and 0 <= x + dx < w:
                    t = lab.get((y + dy) * w + x + dx)
                    if t and t != s: touch[s].add(t)
    return {s: (len(touch[s] & EXP_OF[s]), len(touch[s] & IMP_OF[s]), sorted(touch[s] & IMP_OF[s])) for s in e['px']}

# ---------------------------------------------------------------- poses
HUMAN_DIR_OVERRIDES = {}   # (game, frame) -> (animation-table slot, Abdul's tag): counted for the report
def slot_dir(g, f, di, seen=1):
    """Facing index of frame f seen in animation slot di. Abdul's direction tag is final: when he tagged the frame, his facing is used,
    not the slot of the animation table (the table only fills untagged frames). Returns None to skip the observation."""
    t = TF.final(g, f, 'direction')
    if t['human'] and t['value'] in DIRS:
        h = DIRS.index(t['value'])
        if h != di: HUMAN_DIR_OVERRIDES[(g, f)] = (di, h)
        if seen > 1 and h != di: return None          # one bitmap used for several facings: only the slot that is his tag
        return h
    if seen > 1 and t['value'] != DIRS[di]: return None
    return di

def link_frame(g, f):
    """a frame of another game showing the same pose (for facings missing in this game's frames file)"""
    fm = fmatch(); best = None
    for (gb, fb, kind) in TF.linked(NM[g], f):          # a link Abdul approved beats a census guess
        b = gb.lower()
        if b in GAMES and b != g and str(fb) in auto(b)['frames'] and str(fb) in origins(b): return (b, str(fb), 1.0, False)
    for b in ('94g', '95pc', '94s'):
        if b == g: continue
        m = fm.get(NM[g], {}).get(NM[b], {}).get(f)
        if m and m[1] >= 0.8 and str(m[0]) in auto(b)['frames'] and str(m[0]) in origins(b):
            if best is None or m[1] > best[2]: best = (b, str(m[0]), m[1], bool(m[2]))
    return best

def anim_obs(g, A, use_links=True):
    """observations of one animation: list of dict(step, dir, game, frame, own, mirror, parts)"""
    obs = []; nst = max(len(d['f']) for d in A['dirs'].values())
    for s in range(nst):
        seen = collections.Counter(str(A['dirs'][k]['f'][s]) for k in A['dirs'] if s < len(A['dirs'][k]['f']))
        for dk, d in A['dirs'].items():
            if s >= len(d['f']): continue
            f = str(d['f'][s]); di = int(dk)
            di = slot_dir(g, int(f), di, seen[f])         # Abdul's tag decides the facing; a bitmap shared by several slots keeps only its tagged one
            if di is None: continue
            orient = TF.orientation(g, int(f))
            if f in auto(g)['frames']:
                obs.append(dict(step=s, dir=di, game=g, frame=f, own=True, mirror=False, orient=orient, parts=frame_parts(g, f)))
            elif use_links:
                lk = link_frame(g, f)
                if lk:
                    obs.append(dict(step=s, dir=di, game=lk[0], frame=lk[1], own=False, mirror=lk[3], orient=orient,
                                    parts=frame_parts(lk[0], lk[1], lk[3])))
    return obs

def proj(X, d, s):
    th = math.radians(45 * d); c, sn = math.cos(th), math.sin(th)
    X = np.asarray(X)
    return np.stack([X[..., 0] * c + X[..., 1] * sn, -X[..., 2] - s * (-X[..., 0] * sn + X[..., 1] * c)], -1)

def proj_rows(d, s):
    th = math.radians(45 * d); c, sn = math.cos(th), math.sin(th)
    return np.array([[c, sn, 0.0], [s * sn, -s * c, -1.0]])

def linear_fit(pts, s):
    """pts: [(dir, u, v)] -> X (3,) or None if fewer than 2 facings"""
    if len({p[0] for p in pts}) < 2: return None
    A = np.vstack([proj_rows(p[0], s) for p in pts]); b = np.concatenate([[p[1], p[2]] for p in pts])
    return np.linalg.lstsq(A, b, rcond=None)[0]

def fit_squash(poses):
    best = None; curve = {}
    for s in np.arange(0.30, 1.21, 0.05):
        res = []
        for obs in poses:
            byj = collections.defaultdict(list)
            for o in obs:
                if o['orient'] in ('face_up', 'face_down'): continue
                for j, (u, v) in o['parts'].items(): byj[(o['step'], j)].append((o['dir'], u, v))
            for j, pts in byj.items():
                if len({p[0] for p in pts}) < 3: continue
                X = linear_fit(pts, s)
                for p in pts:
                    q = proj(X, p[0], s); res.append(math.hypot(q[0] - p[1], q[1] - p[2]))
        m = float(np.median(res)) if res else 1e9; curve[round(float(s), 2)] = round(m, 3)
        if best is None or m < best[1]: best = (round(float(s), 2), m, len(res))
    return best, curve

class AnimFit:
    """joint 3D positions for every step of one animation"""
    def __init__(self, obs, s, bone_len, template, w_time=0.6, w_bone=0.5, w_tmpl=0.08, adj_w=None, edges=None):
        self.s = s; self.obs = obs; self.adj_w = adj_w or {}
        self.vars = sorted({(o['step'], j) for o in obs for j in o['parts']})
        self.vi = {k: i for i, k in enumerate(self.vars)}; n = len(self.vars)
        self.w_time, self.w_bone, self.w_tmpl = w_time, w_bone, w_tmpl
        bi, bj, bl = [], [], []
        for (a, b), L in bone_len.items():
            for st in {k[0] for k in self.vars}:
                if (st, a) in self.vi and (st, b) in self.vi: bi.append(self.vi[(st, a)]); bj.append(self.vi[(st, b)]); bl.append(L)
        self.bi, self.bj, self.bl = np.array(bi, int), np.array(bj, int), np.array(bl)
        ti, tj = [], []
        for a, b in (edges or []):
            for j in JOINTS:
                if (a, j) in self.vi and (b, j) in self.vi: ti.append(self.vi[(a, j)]); tj.append(self.vi[(b, j)])
        self.ti, self.tj = np.array(ti, int), np.array(tj, int)
        self.tmpl = np.array([template.get(j, np.zeros(3)) for (_, j) in self.vars]).reshape(-1, 3)
        self.X = self.tmpl.copy()

    def _obs_arrays(self, skip_frame=None):
        idx, rows, uv, w = [], [], [], []
        for o in self.obs:
            if skip_frame is not None and (o['game'], o['frame']) == skip_frame: continue
            if o['orient'] in ('face_up', 'face_down'): continue      # lying poses do not share the upright skeleton
            P = proj_rows(o['dir'], self.s)
            for j, (u, v) in o['parts'].items():
                idx.append(self.vi[(o['step'], j)]); rows.append(P); uv.append((u, v))
                w.append(self.adj_w.get((o['game'], o['frame'], j), 1.0) * (1.0 if o['own'] else 0.7))
        return np.array(idx, int), np.array(rows).reshape(-1, 2, 3), np.array(uv).reshape(-1, 2), np.array(w)

    def solve(self, skip_frame=None, x0=None):
        n = len(self.vars)
        if n == 0: return self.X
        idx, rows, uv, w = self._obs_arrays(skip_frame)
        nb, nt = len(self.bi), (len(self.ti) if self.w_time else 0)
        def fun(x):
            X = x.reshape(-1, 3)
            r1 = ((np.einsum('kij,kj->ki', rows, X[idx]) - uv) * w[:, None]).ravel() if len(idx) else np.zeros(0)
            r2 = self.w_bone * (np.linalg.norm(X[self.bi] - X[self.bj], axis=1) - self.bl) if nb else np.zeros(0)
            r3 = (self.w_time * (X[self.ti] - X[self.tj])).ravel() if nt else np.zeros(0)
            r4 = (self.w_tmpl * (X - self.tmpl)).ravel()
            return np.concatenate([r1, r2, r3, r4])
        m = 2 * len(idx) + nb + 3 * nt + 3 * n
        S = lil_matrix((m, 3 * n), dtype=int); r = 0
        for k in idx:
            S[r:r + 2, 3 * k:3 * k + 3] = 1; r += 2
        for a, b in zip(self.bi, self.bj):
            S[r, 3 * a:3 * a + 3] = 1; S[r, 3 * b:3 * b + 3] = 1; r += 1
        if nt:
            for a, b in zip(self.ti, self.tj):
                for c in range(3): S[r, 3 * a + c] = 1; S[r, 3 * b + c] = 1; r += 1
        for k in range(n):
            for c in range(3): S[r, 3 * k + c] = 1; r += 1
        x0 = (self.X if x0 is None else x0).ravel()
        sol = least_squares(fun, x0, jac_sparsity=S, loss='huber', f_scale=1.5, max_nfev=40 if skip_frame else 200)
        X = sol.x.reshape(-1, 3)
        if skip_frame is None: self.X = X
        return X

    def predict(self, X, step, d):
        out = {}
        for j in JOINTS:
            k = self.vi.get((step, j))
            if k is not None: out[j] = tuple(float(v) for v in proj(X[k], d, self.s))
        return out

# ---------------------------------------------------------------- analysis
def spf_name(g, f):
    f = int(f)
    for s in anims(g)['spf']:
        if s['start'] <= f <= s['end']: return s['name']
    return 'loose'

def build_poses(g, use_links=True):
    """SPF-frame poses, grouped into time-linked components. Returns [(name, obs, edges)]: obs 'step' is the pose index
    inside the component, edges are (pose, next pose) pairs taken from the SPA sequences."""
    pose_of = {}; pose_frames = []; edges = set(); fr_pose = collections.defaultdict(set)
    for A in anims(g)['anims']:
        nst = max(len(d['f']) for d in A['dirs'].values()); prev = None
        for s in range(nst):
            seen = collections.Counter(str(A['dirs'][k]['f'][s]) for k in A['dirs'] if s < len(A['dirs'][k]['f']))
            members = []
            for dk, d in A['dirs'].items():
                if s >= len(d['f']): continue
                f = str(d['f'][s]); di = slot_dir(g, int(f), int(dk), seen[f])
                if di is None: continue
                members.append((di, f))
            key = frozenset(members)
            if not key: prev = None; continue
            if key not in pose_of: pose_of[key] = len(pose_frames); pose_frames.append(sorted(key))
            p = pose_of[key]
            for _, f in key: fr_pose[f].add(p)
            if prev is not None and prev != p: edges.add((prev, p))
            prev = p
    # components: poses joined by time edges or by a shared SPF frame
    par = list(range(len(pose_frames)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in edges: par[find(a)] = find(b)
    for ps in fr_pose.values():
        ps = sorted(ps)
        for q in ps[1:]: par[find(q)] = find(ps[0])
    comps = collections.defaultdict(list)
    for p in range(len(pose_frames)): comps[find(p)].append(p)
    out = []
    for root, ps in sorted(comps.items()):
        loc = {p: i for i, p in enumerate(ps)}; obs = []
        for p in ps:
            for di, f in pose_frames[p]:
                orient = TF.orientation(g, int(f))
                if f in auto(g)['frames']:
                    obs.append(dict(step=loc[p], dir=di, game=g, frame=f, own=True, mirror=False, orient=orient, parts=frame_parts(g, f)))
                elif use_links:
                    lk = link_frame(g, f)
                    if lk:
                        obs.append(dict(step=loc[p], dir=di, game=lk[0], frame=lk[1], own=False, mirror=lk[3], orient=orient,
                                        parts=frame_parts(lk[0], lk[1], lk[3])))
        names = sorted({spf_name(g, f) for p in ps for _, f in pose_frames[p]})
        out.append(('+'.join(names[:3]) + ('+...' if len(names) > 3 else ''), obs, [(loc[a], loc[b]) for a, b in edges if a in loc and b in loc]))
    return out

def priors(all_obs, s):
    """per-joint template (median 3D position) and median bone lengths, from joints seen in >= 3 facings"""
    P = collections.defaultdict(list); poseX = []
    for obs in all_obs:
        bystep = collections.defaultdict(lambda: collections.defaultdict(list))
        for o in obs:
            if o['orient'] in ('face_up', 'face_down'): continue
            for j, (u, v) in o['parts'].items(): bystep[o['step']][j].append((o['dir'], u, v))
        for st, byj in bystep.items():
            Xs = {}
            for j, pts in byj.items():
                if len({p[0] for p in pts}) >= 3:
                    X = linear_fit(pts, s); Xs[j] = X; P[j].append(X)
            poseX.append(Xs)
    tmpl = {j: np.median(np.array(v), 0) for j, v in P.items() if v}
    bl = {}
    for a, b in BONES:
        L = [np.linalg.norm(X[a] - X[b]) for X in poseX if a in X and b in X]
        if len(L) >= 5: bl[(a, b)] = float(np.median(L))
    # measured stick prior (data/stick_measurements.json, scripts/stick_parts.py): shaft-centre to blade-centre = (shaft + blade length) / 2
    try:
        M = json.load(open(os.path.join(ROOT, 'data/stick_measurements.json')))['games']
        sh = [M[g]['player']['shaft_len']['median'] for g in M if M[g].get('player', {}).get('shaft_len')]
        bd = [M[g]['player']['blade_len']['median'] for g in M if M[g].get('player', {}).get('blade_len')]
        if sh: bl.setdefault(('stick_knob', 'stick_heel'), float(np.median(sh)))
        if bd: bl.setdefault(('stick_heel', 'stick_tip'), float(np.median(bd)))
        bl.setdefault(('glove_R', 'stick_knob'), 2.0); bl.setdefault(('glove_L', 'stick_knob'), 2.0)
    except Exception: pass
    return tmpl, bl

def analyse(variant='full', games=GAMES, verbose=True, keep_fits=False, loo=True):
    """variant: 'skel' (3D per pose only), 'frame' (+temporal smoothness between consecutive SPF poses), 'full' (+part adjacency)"""
    w_time = 0.0 if variant == 'skel' else 0.6
    use_padj = variant == 'full'
    allpose = {g: build_poses(g) for g in games}
    flat = [obs for g in games for (_, obs, _e) in allpose[g]]
    sq, curve = fit_squash(flat); s = sq[0]
    tmpl, bl = priors(flat, s)
    padj = {}
    for g in games:
        for f in auto(g)['frames']: padj[(g, f)] = part_adjacency(g, f)
    res = collections.defaultdict(lambda: collections.defaultdict(list))
    nposes = collections.Counter(); fitted_err = []; fits = {}; tnb = collections.defaultdict(list)
    t0 = time.time()
    for g in games:
        for ci, (name, obs, edges) in enumerate(allpose[g]):
            if not obs: continue
            adj_w = {}
            if use_padj:
                for o in obs:
                    for sub, (ne, ni, _) in padj.get((o['game'], o['frame']), {}).items():
                        j = ALIAS.get(sub, sub)
                        if o['mirror'] and j[-2:] in ('_R', '_L'): j = j[:-1] + ('L' if j[-1] == 'R' else 'R')
                        adj_w[(o['game'], o['frame'], j)] = float(np.clip(1 + 0.25 * ne - 0.5 * ni, 0.3, 1.5))
            steps = collections.defaultdict(set)
            for o in obs: steps[o['step']].add(o['dir'])
            nbr = collections.defaultdict(set)
            for a, b in edges: nbr[a].add(b); nbr[b].add(a)
            bydir = collections.defaultdict(list)
            for o in obs: bydir[(o['step'], o['dir'])].append(o)
            for o in obs:                                              # temporal neighbours: same facing, next / previous pose
                if o['own']:
                    tnb[(o['game'], o['frame'])] += [q['parts'] for n in nbr[o['step']] for q in bydir[(n, o['dir'])]]
            good = [st for st, ds in steps.items() if len(ds) >= 3]
            if not good: continue
            nposes[g] += len(good)
            F = AnimFit(obs, s, bl, tmpl, w_time=w_time, adj_w=adj_w, edges=edges); X = F.solve()
            if keep_fits: fits[(g, ci)] = (F, edges, name)
            for o in obs:
                if len(steps[o['step']]) < 3: continue
                pr = F.predict(X, o['step'], o['dir'])
                for j, (u, v) in o['parts'].items():
                    if j in pr: fitted_err.append(math.hypot(pr[j][0] - u, pr[j][1] - v))
            for key in (sorted({(o['game'], o['frame']) for o in obs if o['own']}) if loo else []):
                os_ = [o for o in obs if (o['game'], o['frame']) == key and len(steps[o['step']] - {o['dir']}) >= 2]
                if not os_: continue
                # local leave-one-out: the frame's poses and their temporal neighbours, refitted without the frame
                sub = {o['step'] for o in os_}; sub |= {q for p in list(sub) for q in nbr[p]}
                sob = [o for o in obs if o['step'] in sub]
                Fl = AnimFit(sob, s, bl, tmpl, w_time=w_time, adj_w=adj_w, edges=[(a, b) for a, b in edges if a in sub and b in sub])
                x0 = np.array([X[F.vi[k]] for k in Fl.vars])
                Xl = Fl.solve(skip_frame=key, x0=x0)
                for o in os_:
                    pr = Fl.predict(Xl, o['step'], o['dir'])
                    for j, q in pr.items(): res[key][j].append(q)
                    res[key]['_meta'].append((name, o['step'], o['dir']))
    if verbose: print(variant, 'squash', sq, 'poses', dict(nposes), 'fit %.1fs' % (time.time() - t0), flush=True)
    return dict(s=s, squash=sq, curve=curve, tmpl=tmpl, bl=bl, nposes=dict(nposes), fitted_err=fitted_err, pred=res, padj=padj, fits=fits, tnb=dict(tnb))

def med_pred(lst):
    a = np.array(lst); return (float(np.median(a[:, 0])), float(np.median(a[:, 1])))

CLOSE, FAR = 2.5, 8.0
REGATED = collections.Counter()
def prior_avgdir():
    return C('avgdir', lambda: (J('data/skeleton_avgdir.json')['games'] if os.path.exists(os.path.join(ROOT, 'data/skeleton_avgdir.json')) else {}))

def judge(R, use_padj=True, use_time=True, use_regate=True):
    """per frame: per-part leave-one-out error, outliers, swaps, suggestions"""
    out = {}
    for (g, f), pr in R['pred'].items():
        parts = frame_parts(g, f); pa = R['padj'].get((g, f), {}) if use_padj else {}
        cls = (tags(g).get(f, {}).get('class') or {}).get('value'); pxs = auto(g)['frames'][f]['px']
        P = {j: med_pred(v) for j, v in pr.items() if j != '_meta' and v}
        # re-gate (avg_dir_skeleton.py, previous run): a part classed hand_drawn_dir fits its own facing's skeleton, so its distance to the
        # shared skeleton is hand-drawn variation, not evidence of a wrong part or a swap: compare it with the per-direction position
        if use_regate:
            ad = prior_avgdir().get(NM[g], {}).get(f); o_ = origins(g).get(f)
            if ad and o_:
                for j, r in ad.items():
                    if j in P and r.get('c') == 'hand_drawn_dir' and r.get('d'):
                        P[j] = (r['d'][0] - o_[0], r['d'][1] - o_[1]); REGATED[g] += 1
        err = {j: math.hypot(P[j][0] - parts[j][0], P[j][1] - parts[j][1]) for j in parts if j in P}
        T = {}; maybe = []
        if use_time:
            nb = R.get('tnb', {}).get((g, f), [])
            for j in JOINTS:
                pts = [q[j] for q in nb if j in q]
                if pts: T[j] = med_pred(pts)
        terr = {j: math.hypot(T[j][0] - parts[j][0], T[j][1] - parts[j][1]) for j in parts if j in T}
        swaps = []
        for b in SIDED:
            jR, jL = b + '_R', b + '_L'
            if b == 'glove' and cls == 'goalie': continue          # catcher / blocker are fixed by convention
            if jR not in P or jL not in P: continue
            subR = jR if jR in pxs else next((k for k, v in ALIAS.items() if v == jR and k in pxs), None)
            subL = jL if jL in pxs else next((k for k, v in ALIAS.items() if v == jL and k in pxs), None)
            have = [x for x in (jR, jL) if x in parts]
            if not have: continue
            d = lambda a, q: math.hypot(parts[a][0] - P[q][0], parts[a][1] - P[q][1])
            keep = sum(d(a, a) for a in have); swp = sum(d(a, jL if a == jR else jR) for a in have)
            if math.hypot(P[jR][0] - P[jL][0], P[jR][1] - P[jL][1]) < 2.0: continue   # sides project onto each other
            adj_vote = 0
            if use_padj:
                for sub, side in ((subR, 'R'), (subL, 'L')):
                    if sub and sub in pa:
                        adj_vote += sum(1 for t in pa[sub][2] if t.endswith('_' + ('L' if side == 'R' else 'R')))
                        adj_vote -= 1 if pa[sub][0] > 0 else 0
            tvote = 0
            if jR in T and jL in T and math.hypot(T[jR][0] - T[jL][0], T[jR][1] - T[jL][1]) >= 2.0:
                dt = lambda a, q: math.hypot(parts[a][0] - T[q][0], parts[a][1] - T[q][1])
                tk = sum(dt(a, a) for a in have); ts = sum(dt(a, jL if a == jR else jR) for a in have)
                tvote = 1 if ts + 2.0 * len(have) <= tk else (-1 if tk + 2.0 * len(have) <= ts else 0)
            rec = dict(part=b, keep=round(keep, 2), swapped=round(swp, 2), adj=adj_vote, time=tvote, subs=[subR, subL])
            # Strict rule (the cross-game check showed that 3D evidence alone mostly breaks correct labels): swap only when the
            # 3D pose, the neighbouring SPF poses in time and part adjacency all agree. Weaker evidence only lowers confidence.
            strict = swp < 0.5 * keep and keep - swp >= 3.0 * len(have) and tvote == 1 and adj_vote >= 1
            weak = (swp < 0.55 * keep and keep - swp >= 2.0 * len(have)) or (swp < 0.8 * keep and tvote == 1)
            if strict and use_padj and use_time: swaps.append(rec)
            elif weak: maybe.append(rec)
        swp_j = lambda j: any(j.startswith(sw['part'] + '_') for sw in swaps)
        FREE = ('stick_knob', 'stick_heel', 'stick_tip')  # the stick swings freely: error is recorded, never an outlier or a penalty
        outl = [j for j, e in err.items() if e > FAR and not swp_j(j) and j not in FREE]
        toutl = [j for j, e in terr.items() if e > 1.5 * FAR and err.get(j, 99) > CLOSE and not swp_j(j) and j not in outl and j not in FREE]
        sugg = {}
        fr = frames(g)['frames'][f]; o = origins(g)[f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64']); tr = frames(g)['transparent']
        for j in ('eye_R', 'eye_L', 'glove_R', 'glove_L', 'skate_R', 'skate_L', 'arm_stripe_R', 'arm_stripe_L', 'sock_stripe_R', 'sock_stripe_L', 'waist_stripe'):
            if j in parts or j not in P: continue
            if cls == 'goalie' and j.startswith('glove'): continue
            x, y = int(math.floor(P[j][0] + o[0])), int(math.floor(P[j][1] + o[1]))
            if 0 <= x < w and 0 <= y < h and px[y * w + x] != tr:
                sugg[j] = dict(x=x, y=y, conf=0.3)
        for j in outl:                                                    # an outlier sitting where a missing part should be
            for k, q in P.items():
                if k in parts or k == j: continue
                if math.hypot(q[0] - parts[j][0], q[1] - parts[j][1]) <= 3.0:
                    sub = next((s for s in pxs if ALIAS.get(s, s) == j), j)
                    x, y = int(math.floor(q[0] + o[0])), int(math.floor(q[1] + o[1]))
                    sugg[k] = dict(x=x, y=y, conf=0.3, relabel_from=sub); break
        out[(g, f)] = dict(err=err, terr=terr, swaps=swaps, maybe_swaps=maybe, outliers=outl, toutliers=toutl, suggest=sugg, pred=P, n_anim=len(set(m[0] for m in pr['_meta'])))
    return out

# ---------------------------------------------------------------- checks against held-out evidence
def xplat_check(jd):
    """swaps of skates / gloves / blades checked against census-matched frames of another game (not mirrored, score >= 0.8).
    fixes = the swap makes this frame agree with the other game; breaks = it was agreeing before."""
    fm = fmatch(); out = collections.defaultdict(lambda: dict(fixes=0, breaks=0, unknown=0))
    for (g, f), r in jd.items():
        for sw in r['swaps']:
            b = sw['part']
            if b not in ('skate', 'glove', 'skate_blade'): continue
            pa = frame_parts(g, f); verdict = None
            for g2 in GAMES:
                if g2 == g: continue
                m = fm.get(NM[g], {}).get(NM[g2], {}).get(f)
                if not m or m[1] < 0.8 or m[2] or str(m[0]) not in auto(g2)['frames']: continue
                pb = frame_parts(g2, str(m[0])); jR, jL = b + '_R', b + '_L'
                if not all(k in pa and k in pb for k in (jR, jL)): continue
                va = (pa[jR][0] - pa[jL][0], pa[jR][1] - pa[jL][1]); vb = (pb[jR][0] - pb[jL][0], pb[jR][1] - pb[jL][1])
                dot = va[0] * vb[0] + va[1] * vb[1]
                if abs(dot) > 1e-6: verdict = 'breaks' if dot > 0 else 'fixes'; break
            out[b][verdict or 'unknown'] += 1
    return {k: dict(v) for k, v in out.items()}

def abdul_check(jd):
    """Abdul's approved Colour Zones labels (94G zone 34, frames 37 and 349): which of his labelled parts would change"""
    z = J('data/94g.zones.json'); out = {}
    for f in ('37', '349'):
        r = jd.get(('94g', f))
        out[f] = dict(in_fit=r is not None, swaps=[s['part'] for s in r['swaps']] if r else [], outliers=r['outliers'] if r else [],
                      err={j: round(e, 2) for j, e in r['err'].items()} if r else {})
    return out

def metrics(R, jd):
    e = [x for v in jd.values() for x in v['err'].values()]
    perg = collections.defaultdict(list)
    for (g, f), v in jd.items(): perg[g] += list(v['err'].values())
    q = lambda a: dict(n=len(a), median=round(float(np.median(a)), 2), p75=round(float(np.percentile(a, 75)), 2), p90=round(float(np.percentile(a, 90)), 2)) if a else {}
    return dict(squash=R['squash'][0], poses=R['nposes'], frames_checked={g: sum(1 for k in jd if k[0] == g) for g in GAMES},
                fitted_error_px=q(R['fitted_err']), loo_error_px=q(e), loo_error_px_by_game={NM[g]: q(v) for g, v in perg.items()},
                close_share=round(float(np.mean(np.array(e) <= CLOSE)), 3) if e else 0, far_share=round(float(np.mean(np.array(e) > FAR)), 3) if e else 0,
                swaps={NM[g]: dict(collections.Counter(s['part'] for k, v in jd.items() if k[0] == g for s in v['swaps'])) for g in GAMES},
                outliers={NM[g]: dict(collections.Counter(j for k, v in jd.items() if k[0] == g for j in v['outliers'])) for g in GAMES},
                temporal_outliers={NM[g]: dict(collections.Counter(j for k, v in jd.items() if k[0] == g for j in v.get('toutliers', []))) for g in GAMES},
                temporal_error_px=q([x for v in jd.values() for x in v.get('terr', {}).values()]),
                swaps_with_temporal_vote=dict(collections.Counter({1: 'agrees', 0: 'none', -1: 'against'}[s.get('time', 0)] for v in jd.values() for s in v['swaps'])),
                suggestions={NM[g]: dict(collections.Counter(j for k, v in jd.items() if k[0] == g for j in v['suggest'])) for g in GAMES},
                maybe_swaps={NM[g]: dict(collections.Counter(s['part'] for k, v in jd.items() if k[0] == g for s in v.get('maybe_swaps', []))) for g in GAMES},
                swaps_vs_other_game=xplat_check(jd), maybe_swaps_vs_other_game=xplat_check({k: dict(v, swaps=v.get('maybe_swaps', [])) for k, v in jd.items()}),
                abdul_frames=abdul_check(jd))

# ---------------------------------------------------------------- write back
FLAG = 'skeleton:'
def apply(R, jd, write=True):
    """swaps, confidence, flags and suggestions into the auto files; returns per-game confidence change"""
    change = {}
    for g in GAMES:
        doc = auto(g); ap = approved(g); before = []; after = []; d_skel = []; d_adj = []
        if doc.get('skeleton3d'): raise SystemExit('skeleton3d already applied to %s: re-run detect_subzones.py and genesis_stripes_ml.py first' % g)
        for f, e in doc['frames'].items():
            before.append(e['conf'])
            if f in ap: after.append(e['conf']); continue                # approved / edited frames are never touched
            r = jd.get((g, f)); pa = R['padj'].get((g, f), {})
            e.setdefault('conf_parts', {}); e.setdefault('flags', []); e.setdefault('px', {})
            e['flags'] = [x for x in e['flags'] if not x.startswith(FLAG)]
            swapped = []
            if r:
                for sw in r['swaps']:
                    a, b = sw['subs']; b_name = sw['part']
                    na = (b_name + '_L') if a else None; nb = (b_name + '_R') if b else None
                    tmp = {}
                    if a: tmp[na] = (e['px'].pop(a), e['conf_parts'].pop(a, 0.5))
                    if b: tmp[nb] = (e['px'].pop(b), e['conf_parts'].pop(b, 0.5))
                    for k, (px, c) in tmp.items(): e['px'][k] = px; e['conf_parts'][k] = c
                    swapped.append(b_name)
                    e['flags'].append('%s %s left/right swapped to fit the 3D pose (%.1f -> %.1f px)' % (FLAG, b_name, sw['keep'], sw['swapped']))
            new = {}; ds = []
            for sub, c in e['conf_parts'].items():
                j = ALIAS.get(sub, sub); dsk = 0.0; dad = 0.0
                if r:
                    base = sub.rsplit('_', 1)[0] if sub[-2:] in ('_R', '_L') else sub
                    if base in swapped: dsk = 0.05                          # the swapped labels now agree with the pose
                    elif j in r['err'] and j not in ('stick_knob', 'stick_heel', 'stick_tip'):
                        er = r['err'][j]
                        dsk = 0.08 if er <= CLOSE else (-min(0.25, 0.10 + 0.02 * (er - FAR)) if er > FAR else 0.0)
                    if j in r.get('toutliers', []): dsk -= 0.08
                    if any(base == m['part'] for m in r.get('maybe_swaps', [])): dsk -= 0.10
                if sub in pa:
                    ne, ni, _ = pa[sub]; dad = min(0.06, 0.03 * ne) - 0.10 * min(2, ni)
                new[sub] = round(float(np.clip(c + dsk + dad, 0.05, 0.98)), 3); ds.append(dsk + dad); d_skel.append(dsk); d_adj.append(dad)
            e['conf_parts'] = dict(sorted(new.items())); e['px'] = dict(sorted(e['px'].items()))
            if r:
                for j in r['outliers']:
                    e['flags'].append('%s %s is %.1f px from where the 3D pose puts it' % (FLAG, j, r['err'][j]))
                for m in r.get('maybe_swaps', []):
                    e['flags'].append('%s %s may be swapped left/right (3D pose %.1f vs %.1f px; not changed)' % (FLAG, m['part'], m['keep'], m['swapped']))
                for j in r.get('toutliers', []):
                    e['flags'].append('%s %s jumps %.1f px against the previous / next SPF pose (temporal outlier)' % (FLAG, j, r['terr'][j]))
                pred, pred_fit, stick = export_joints(g, f, r['pred'])
                e['skel'] = dict(err={j: round(v, 2) for j, v in sorted(r['err'].items())}, swapped=swapped, maybe_swapped=[m['part'] for m in r.get('maybe_swaps', [])], outliers=r['outliers'], temporal_outliers=r.get('toutliers', []), anims=r['n_anim'],
                                 terr={j: round(v, 2) for j, v in sorted(r.get('terr', {}).items())},
                                 pred=pred, pred_fit=pred_fit, stick=stick if stick is not None else 'missing')
                if r['suggest']: e['suggest'] = {j: dict(v, why=('3D pose: %s may really be this part' % v['relabel_from']) if 'relabel_from' in v else '3D pose: part missing here (may be hidden)') for j, v in sorted(r['suggest'].items())}
            else:
                pred, pred_fit, stick = export_joints(g, f, {})
                e['skel'] = dict(pred=pred, pred_fit=pred_fit, stick=stick if stick is not None else 'missing', anims=0)
            imp = sorted({t for sub, v in pa.items() for t in v[2]})
            if imp: e['flags'].append('%s parts touching that cannot touch: %s' % (FLAG, ', '.join(imp)))
            if ds:
                c0 = e['conf'] + float(np.clip(np.mean(ds), -0.15, 0.10))
                e['conf'] = round(float(np.clip(min(c0, min(e['conf_parts'].values()) + 0.15), 0.0, 1.0)), 3)
            after.append(e['conf'])
        doc['skeleton3d'] = dict(script='scripts/skeleton3d.py', metrics='skeleton3d.json', squash=R['squash'][0],
                                 about='3D skeleton check: per-part leave-one-frame-out reprojection error (skel.err, px), left/right swaps, outliers, and low-confidence suggestions for missing parts (suggest). Never written to approved data.')
        doc['review_order'] = sorted(doc['frames'], key=lambda f: (doc['frames'][f]['conf'], int(f)))
        if write:
            with open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g), 'w') as fh: json.dump(doc, fh, separators=(',', ':'))
        change[NM[g]] = dict(mean_conf_before=round(float(np.mean(before)), 4), mean_conf_after=round(float(np.mean(after)), 4),
                             mean_part_delta_skeleton=round(float(np.mean(d_skel)), 4) if d_skel else 0,
                             mean_part_delta_part_adjacency=round(float(np.mean(d_adj)), 4) if d_adj else 0,
                             frames_swapped=sum(1 for (gg, f), r in jd.items() if gg == g and r['swaps'] and f not in ap))
    return change

def main():
    compare = '--compare' in sys.argv; M = {}
    if compare:
        for v in ('skel', 'frame'):
            Rv = analyse(v); M[v] = metrics(Rv, judge(Rv, use_padj=False, use_time=(v != 'skel')))
    R = analyse('full', keep_fits=True); jd = judge(R, use_padj=True)
    M['full'] = metrics(R, jd); M['regated_parts'] = dict(REGATED); M['viewer'] = export_poses(R); M['confidence'] = apply(R, jd)
    M['about'] = dict(variants='skel = 3D fit only; frame = + frame adjacency (neighbouring steps of an animation move smoothly); full = + part adjacency (fit weights, swap votes, confidence)',
                      close_px=CLOSE, far_px=FAR, bones=[list(k) + [round(v, 2)] for k, v in R['bl'].items()], squash_curve=R['curve'])
    M['human_tags'] = dict(about="Abdul's direction tags are final: observations whose animation slot differs from his tag use his facing (tags_final.py)", direction_overrides=len(HUMAN_DIR_OVERRIDES),
                           by_game=dict(collections.Counter(g for g, f in HUMAN_DIR_OVERRIDES)))
    json.dump(M, open(os.path.join(ROOT, 'data/skeleton3d.json'), 'w'), indent=1)
    print(json.dumps({k: M[k] for k in M if k != 'about'}, indent=1))

def export_poses(R, games=GAMES):
    """data/skeleton3d_poses.json for the tagger's Skeleton viewer: fitted 3D joints per SPF pose and the SPA order"""
    out = dict(format='nhl-sprite-skeleton3d', squash=R['s'], joints=JOINTS, bones=[[a, b] for a, b in BONES], dirs=DIRS,
               about='3D joints (right, forward, up; sprite pixels, origin at the player position) per SPF pose, fitted over all facings and over time. '
                     'Screen: x = r*cos(t) + f*sin(t); y = -up - squash*(-r*sin(t) + f*cos(t)) with t = 45 deg x facing index (N=0, clockwise). '
                     'seqs give each SPA as steps of {facing: frame} and the pose id; written by scripts/skeleton3d.py.', games={})
    for g in games:
        P = build_poses(g); poses = {}; where = {}
        for ci, (name, obs, edges) in enumerate(P):
            fit = R['fits'].get((g, ci))
            if not fit: continue
            F = fit[0]
            for (st, j), k in F.vi.items():
                poses.setdefault('%d:%d' % (ci, st), {})[j] = [round(float(v), 2) for v in F.X[k]]
            for o in obs:
                if o['own']: where[(o['dir'], o['frame'])] = '%d:%d' % (ci, o['step'])
        seqs = []
        for A in anims(g)['anims']:
            nst = max(len(d['f']) for d in A['dirs'].values()); steps = []
            for s in range(nst):
                fr = {k: str(d['f'][s]) for k, d in A['dirs'].items() if s < len(d['f'])}
                pid = collections.Counter(where[(int(k), f)] for k, f in fr.items() if (int(k), f) in where).most_common(1)
                steps.append(dict(pose=pid[0][0] if pid else None, frames=fr))
            if any(x['pose'] for x in steps):
                f0 = next(iter(A['dirs'].values()))['f'][0]
                seqs.append(dict(spa=A.get('alias') or A['name'], spa_id=A['name'], spf=spf_name(g, f0), steps=steps))   # 95 PC: real SPAtab name (alias), raw id PCSPA@offset kept
        out['games'][NM[g]] = dict(poses=poses, seqs=seqs)
    json.dump(out, open(os.path.join(ROOT, 'data/skeleton3d_poses.json'), 'w'), separators=(',', ':'))
    return {k: dict(poses=len(v['poses']), seqs=len(v['seqs'])) for k, v in out['games'].items()}

def component_for(g, spa):
    """(component name, obs, edges, [pose index of each SPA step]) for the SPF component an SPA lives in"""
    A = [a for a in anims(g)['anims'] if a['name'] == spa][0]
    for name, obs, edges in build_poses(g):
        fp = {(o['dir'], o['frame']): o['step'] for o in obs if o['own']}
        steps = []
        for s in range(max(len(d['f']) for d in A['dirs'].values())):
            hit = [fp.get((int(k), str(d['f'][s]))) for k, d in A['dirs'].items() if s < len(d['f'])]
            hit = [h for h in hit if h is not None]
            steps.append(collections.Counter(hit).most_common(1)[0][0] if hit else None)
        if any(x is not None for x in steps): return name, obs, edges, steps
    return None

if __name__ == '__main__':
    main()
