#!/usr/bin/env python3
"""GEO-45: learned detection of the separate stripes (waist, arm, pant, sock) and the yoke (inner / outer) on Genesis (94G, 93G).

Genesis has no independent stripe colour zones (PC and SNES do), so the labels are *transferred* from linked frames
(data/frame_matches.json): 95 PC and 94S sprites whose stripes are known (their own colour zones, data/subzones_<game>.auto.json)
are aligned to the Genesis sprite by silhouette (best integer offset, mirrored when the link says so), and every labelled source pixel is
copied onto the Genesis pixel under it when that pixel is a plausible stripe colour on Genesis. A gradient-boosted classifier is trained on those
transferred labels (features: palette index, position in the body box, row/column band structure, 3x3 and 5x5 neighbourhoods, facing and
animation tags, distance to the known parts: skates, gloves, helmet, face, eyes) and applied to every Genesis frame. Then each part is made
one contiguous 8-connected region and left/right is decided by the facing direction, exactly like the other parts.

Run after scripts/detect_subzones.py (it reads and rewrites data/subzones_94g.auto.json and subzones_93g.auto.json) and then scripts/subzones_eval.py.
Writes data/genesis_stripes_ml.json (metrics). Frame pixels and tags are only read."""
import json, os, sys, base64, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import detect_subzones as D
import sz_parts
from sklearn.ensemble import HistGradientBoostingClassifier

import tags_final as TF
J = lambda p: json.load(open(os.path.join(ROOT, p)))
NM = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95PC'}
GEN = ('94g', '93g')
SRC = ('95pc', '94s')
CLASSES = ['none', 'waist', 'arm', 'pant', 'sock', 'yoke_inner', 'yoke_outer']
SUBOF = {'waist': 'waist_stripe', 'arm': 'arm_stripe', 'pant': 'pant_stripe', 'sock': 'sock_stripe', 'yoke_inner': 'yoke_inner', 'yoke_outer': 'yoke_outer'}
SIDED = ('arm', 'pant', 'sock')
LAB_OF = {'waist_stripe': 'waist', 'arm_stripe_R': 'arm', 'arm_stripe_L': 'arm', 'pant_stripe_R': 'pant', 'pant_stripe_L': 'pant',
          'sock_stripe_R': 'sock', 'sock_stripe_L': 'sock', 'yoke_inner': 'yoke_inner', 'yoke_outer': 'yoke_outer'}
# never a stripe: transparent, black (skates / tape / pupils), skin, stick, ice shadow, skate blade
NOT_STRIPE = {34, 33, 38, 39, 46, 47}
IDX = list(range(32, 48))
DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
EARLIER = ('skate', 'blade', 'glove', 'hand', 'pad', 'mask', 'catcher', 'blocker', 'face', 'helmet', 'eye', 'mouth')
SEED = 7

_FR, _AU, _TG, _AN = {}, {}, {}, {}
def frames(g):
    if g not in _FR: _FR[g] = J('frames/%s.frames.json' % g)
    return _FR[g]
def auto(g):
    if g not in _AU: _AU[g] = J('data/subzones_%s.auto.json' % g)
    return _AU[g]
def tags(g):
    if g not in _TG: _TG[g] = J('data/%s.tags.json' % g)['frames']
    return _TG[g]
def arr(g, f):
    fr = frames(g)['frames'][str(f)]
    return np.frombuffer(base64.b64decode(fr['b64']), dtype=np.uint8).reshape(fr['h'], fr['w']), frames(g)['transparent']

def anim_cat(g):
    """first animation (family) each frame belongs to, as a small integer"""
    if g in _AN: return _AN[g]
    a = J('data/anims_%s.json' % g); fam = {}; out = {}
    for A in (a.get('anims') or []):
        nm = (A.get('name') or '').lower().replace('spa', '').replace('pcspa@', 'pc')
        key = ''.join(ch for ch in nm if ch.isalpha())[:5] or 'x'
        c = fam.setdefault(key, len(fam))
        for dd in (A.get('dirs') or {}).values():
            for f in (dd.get('f') or []):
                out.setdefault(str(f), c)
    _AN[g] = out
    return out

# ---------------------------------------------------------------- pairs and transfer
def align(A, ta, B, tb, mir):
    ma = A != ta; mb = B != tb
    if mir: mb = mb[:, ::-1]
    best = (-1.0, 0, 0); ha, wa = ma.shape; hb, wb = mb.shape
    for dy in range(-12, 13):
        for dx in range(-8, 9):
            y0, y1 = max(0, dy), min(ha, hb + dy); x0, x1 = max(0, dx), min(wa, wb + dx)
            if y1 <= y0 or x1 <= x0: continue
            inter = (ma[y0:y1, x0:x1] & mb[y0 - dy:y1 - dy, x0 - dx:x1 - dx]).sum()
            iou = inter / (ma.sum() + mb.sum() - inter)
            if iou > best[0]: best = (iou, dx, dy)
    return best

HUMAN_LINK_STATS = {}
def all_pairs(minscore=0.7):
    fm = J('data/frame_matches.json')['games']; P = {}
    for dst in GEN:
        for src in SRC:
            for a, b, rev in ((NM[dst], NM[src], False), (NM[src], NM[dst], True)):
                for k, m in fm[a][b].items():
                    if m[1] < minscore: continue
                    f, s = (str(m[0]), k) if rev else (k, str(m[0]))   # f = Genesis frame, s = source frame
                    if f not in frames(dst)['frames'] or s not in frames(src)['frames'] or s not in auto(src)['frames']: continue
                    key = (dst, f, src)
                    if key not in P or m[1] > P[key][1]: P[key] = (s, m[1], m[2])
    # Abdul's links are final (tags_final.py): a pair from an animation link he approved wins over the census pick, a pair he rejected is dropped
    NMI = {v: k for k, v in NM.items()}; nlink = 0; nrej = 0
    for (ga, fa), lst in TF.human_frame_pairs().items():
        dst = NMI.get(ga)
        if dst not in GEN: continue
        for gb, fb, kind in lst:
            src = NMI.get(gb)
            if src not in SRC or str(fa) not in frames(dst)['frames'] or str(fb) not in frames(src)['frames'] or str(fb) not in auto(src)['frames']: continue
            key = (dst, str(fa), src)
            if key not in P or P[key][0] != str(fb): P[key] = (str(fb), 1.0, False); nlink += 1
    for key in [k for k, v in P.items() if TF.rejected(NM[k[0]], int(k[1]), NM[k[2]], int(v[0]))]: del P[key]; nrej += 1
    HUMAN_LINK_STATS.update(approved_link_pairs_used=nlink, rejected_dropped=nrej)
    return [(d, f, sr, v[0], v[1], v[2]) for (d, f, sr), v in P.items()]

def src_labels(src, s):
    e = auto(src)['frames'][s]; w = frames(src)['frames'][s]['w']; lab = {}
    for sub, runs in e['px'].items():
        c = LAB_OF.get(sub)
        if not c: continue
        for st, n in runs:
            for i in range(st, st + n): lab[(i % w, i // w)] = (c, sub)
    return lab, w

def transfer(dst, f, src, s, mir, minIoU=0.8):
    A, ta = arr(dst, f); B, tb = arr(src, s)
    iou, dx, dy = align(A, ta, B, tb, mir)
    if iou < minIoU: return None
    lab, wb = src_labels(src, s); h, w = A.shape; out = {}; sub = {}
    for (x, y), (c, sb) in lab.items():
        xx = (wb - 1 - x if mir else x) + dx; yy = y + dy
        if 0 <= xx < w and 0 <= yy < h and A[yy, xx] != ta and int(A[yy, xx]) not in NOT_STRIPE: out[(xx, yy)] = c; sub[(xx, yy)] = sb
    return dict(lab=out, sub=sub, iou=iou, dx=dx, dy=dy)

# ---------------------------------------------------------------- features
def body_info(g, f, A, ta):
    h, w = A.shape
    m = (A != ta) & (A != 46) & (A != 47)
    ys, xs = np.where(m)
    if len(ys) == 0: ys, xs = np.array([0]), np.array([0])
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    return dict(bx0=bx0, bx1=bx1, by0=by0, by1=by1, bw=bx1 - bx0 + 1, bh=by1 - by0 + 1, cx=(bx0 + bx1) / 2, cy=(by0 + by1) / 2, mask=m)

def known_parts(g, f, w):
    e = auto(g)['frames'].get(f); out = collections.defaultdict(list)
    if not e: return out
    for sub, runs in e['px'].items():
        base = sub.rsplit('_', 1)[0] if sub.endswith(('_R', '_L')) else sub
        base = {'skate_blade': 'blade', 'stick_tape': 'tape'}.get(base, base)
        if base in LAB_OF.values() or sub in LAB_OF: continue
        for st, n in runs:
            for i in range(st, st + n): out[base].append((i % w, i // w))
    return out

def claimed(g, f, w):
    e = auto(g)['frames'].get(f); c = set()
    if not e: return c
    for sub, runs in e['px'].items():
        if sub in LAB_OF or sub in ('stick', 'stick_shaft', 'stick_blade'): continue
        for st, n in runs:
            for i in range(st, st + n): c.add(i)
    return c

def frame_feats(g, f):
    """feature rows for every candidate pixel (transparent / never-stripe / already-claimed pixels are skipped)"""
    A, ta = arr(g, f); h, w = A.shape; bi = body_info(g, f, A, ta)
    tg = tags(g).get(f, {})
    dv = (tg.get('direction') or {}).get('value')
    if dv not in DIRS:
        dv = FALLBACK_DIR.get((g, f))
    orient = (tg.get('orientation') or {}).get('value'); cls = (tg.get('class') or {}).get('value')
    kp = known_parts(g, f, w); cl = claimed(g, f, w)
    if dv in D.DIRV: r = D.right_vec(dv); fw = D.DIRV[dv]; fw = (fw[0] / math.hypot(*fw), fw[1] / math.hypot(*fw))
    else: r = (0.0, 0.0); fw = (0.0, 0.0)
    ac = anim_cat(g).get(f, -1)
    # row / column band structure over the body
    body = bi['mask']
    P = np.pad(A.astype(np.int16), 2, constant_values=-1)
    kd = {}
    for part in EARLIER:
        pts = kp.get(part)
        kd[part] = np.array(pts, dtype=np.float32) if pts else None
    rows, X = [], []
    def ext(*names, fn=max, axis=1):
        v = [q[axis] for n in names for q in kp.get(n, [])]
        return fn(v) if v else None
    head_bot = ext('helmet', 'face', 'eye', 'mouth')                    # bottom of the head
    foot_top = ext('skate', 'blade', 'pad', fn=min)                    # top of the skates
    glove_y = ext('glove', 'hand', 'catcher', 'blocker', fn=lambda v: sum(v) / len(v))
    rl = np.full(h, -1.0); rr_ = np.full(h, -1.0); ct = np.full(w, -1.0); cb = np.full(w, -1.0)
    for y in range(h):
        xs_ = np.where(body[y])[0]
        if len(xs_): rl[y], rr_[y] = xs_[0], xs_[-1]
    for x in range(w):
        ys_ = np.where(body[:, x])[0]
        if len(ys_): ct[x], cb[x] = ys_[0], ys_[-1]
    for y in range(h):
        rowv = A[y][body[y]]
        for x in range(w):
            v = int(A[y, x])
            if v == ta or v in NOT_STRIPE or (y * w + x) in cl: continue
            # run lengths of the same index
            l = 0
            while x - l - 1 >= 0 and A[y, x - l - 1] == v: l += 1
            rr = 0
            while x + rr + 1 < w and A[y, x + rr + 1] == v: rr += 1
            u = 0
            while y - u - 1 >= 0 and A[y - u - 1, x] == v: u += 1
            dn = 0
            while y + dn + 1 < h and A[y + dn + 1, x] == v: dn += 1
            same_row = (rowv == v).sum() / max(1, len(rowv)); nrow = len(rowv) / bi['bw']
            col = A[:, x][body[:, x]]; same_col = (col == v).sum() / max(1, len(col))
            n3 = P[y + 1:y + 4, x + 1:x + 4].ravel(); n5 = P[y:y + 5, x:x + 5].ravel()
            c3 = [(n3 == k).sum() for k in IDX] + [(n3 == int(ta)).sum()]
            c5 = [(n5 == k).sum() for k in IDX] + [(n5 == int(ta)).sum()]
            px_, py_ = (x - bi['cx']) / bi['bw'], (y - bi['cy']) / bi['bh']
            lat = (x - bi['cx']) * r[0] + (y - bi['cy']) * r[1]; fwd = (x - bi['cx']) * fw[0] + (y - bi['cy']) * fw[1]
            row = [v, (x - bi['bx0']) / bi['bw'], (y - bi['by0']) / bi['bh'], px_, py_, bi['bw'], bi['bh'], lat / bi['bw'], fwd / bi['bh'], abs(lat) / bi['bw'],
                   l + rr + 1, u + dn + 1, l, rr, u, dn, same_row, nrow, same_col] + c3 + c5
            for part in EARLIER:
                k = kd[part]
                if k is None: row += [9.0, 0.0, 0.0]
                else:
                    dxs, dys = k[:, 0] - x, k[:, 1] - y; dist = np.hypot(dxs, dys); j = int(dist.argmin())
                    row += [dist[j] / bi['bh'], dys[j] / bi['bh'], (dxs[j] * r[0] + dys[j] * r[1]) / bi['bw']]
            nb = lambda v, y: 9.0 if v is None else (y - v) / bi['bh']
            row += [nb(head_bot, y), nb(foot_top, y), nb(glove_y, y), (x - rl[y]) / bi['bw'], (rr_[y] - x) / bi['bw'], (rr_[y] - rl[y] + 1) / bi['bw'],
                    (y - ct[x]) / bi['bh'], (cb[x] - y) / bi['bh']]
            row += [DIRS.index(dv) if dv in DIRS else -1, {'upright': 0, 'in_between': 1, 'face_down': 2, 'face_up': 3}.get(orient, 4), 1 if cls == 'goalie' else 0, ac]
            X.append(row); rows.append((x, y))
    return rows, np.array(X, dtype=np.float32) if X else np.zeros((0, 1), np.float32)

FALLBACK_DIR = {}
def fill_fallback_dirs():
    fm = J('data/frame_matches.json')['games']
    for g in GEN:
        for f in frames(g)['frames']:
            if (tags(g).get(f, {}).get('direction') or {}).get('value') in DIRS: continue
            d, k, how = D.resolve_direction(g, f, {'frames': tags(g)}, fm)
            if d: FALLBACK_DIR[(g, f)] = d

# ---------------------------------------------------------------- post-processing
def comps8(cells):
    S = set(cells); seen = set(); out = []
    for c in S:
        if c in seen: continue
        st = [c]; seen.add(c); comp = []
        while st:
            x, y = st.pop(); comp.append((x, y))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if n in S and n not in seen: seen.add(n); st.append(n)
        out.append(comp)
    return out

def decode(g, f, rows, prob, direction, minp=0.35):
    """probabilities -> {sub: cells}; one contiguous region per part, left/right by facing"""
    A, ta = arr(g, f); h, w = A.shape; bi = body_info(g, f, A, ta)
    pred = 1 + prob[:, 1:].argmax(1); pred = np.where(prob[:, 0] > 0.6, 0, pred); res = {}; conf = {}
    r = D.right_vec(direction) if direction in D.DIRV else None
    for ci, c in enumerate(CLASSES):
        if c == 'none': continue
        sel = [(rows[i], prob[i, ci]) for i in range(len(rows)) if pred[i] == ci and prob[i, ci] >= minp]
        if not sel: continue
        pm = {p: q for p, q in sel}
        comps = comps8([p for p, _ in sel])
        score = lambda comp: sum(pm[p] for p in comp)
        comps.sort(key=score, reverse=True)
        if c in SIDED:
            proj = lambda comp: (sum(p[0] for p in comp) / len(comp) - bi['cx']) * (r[0] if r else -1) + (sum(p[1] for p in comp) / len(comp) - bi['cy']) * (r[1] if r else 0)
            top = comps[:2]
            if len(top) == 2:
                lo, hi = sorted(top, key=proj)
                if proj(hi) - proj(lo) >= 2.0: top = [lo, hi]            # two separate sides
                else: top = top[:1]
            for comp in top:
                side = 'R' if proj(comp) >= 0 else 'L'
                if len(top) == 2: side = 'R' if comp is top[1] else 'L'
                key = '%s_%s' % (SUBOF[c], side)
                if key in res: continue
                res[key] = comp; conf[key] = float(np.mean([pm[p] for p in comp]))
        else:
            comp = comps[0]; key = SUBOF[c]; res[key] = comp; conf[key] = float(np.mean([pm[p] for p in comp]))
    return res, conf

# ---------------------------------------------------------------- main
from scipy.ndimage import uniform_filter
from sklearn.model_selection import GroupKFold
NC = len(CLASSES)

def direction_of(g, f):
    dv = (tags(g).get(f, {}).get('direction') or {}).get('value')
    return dv if dv in DIRS else FALLBACK_DIR.get((g, f))

def build_dataset():
    pairs = all_pairs(); out = dict(X=[], y=[], rows=[], G=[]); meta = []
    for (g, f, src, s, sc, mir) in pairs:
        t = transfer(g, f, src, s, mir)
        if not t: continue
        rows, X = frame_feats(g, f)
        if len(rows) == 0: continue
        out['X'].append(X); out['y'].append(np.array([CLASSES.index(t['lab'].get(p, 'none')) for p in rows], dtype=np.int8))
        out['rows'] += rows; out['G'] += [(g, f)] * len(rows)
        meta.append(dict(g=g, f=f, src=src, s=s, score=sc, mir=mir, iou=t['iou'], sub=t['sub']))
    return np.vstack(out['X']), np.concatenate(out['y']), out['rows'], out['G'], meta

def stage2(X, prob, rows, G):
    """neighbourhood and whole-frame summaries of the stage-1 probabilities"""
    F = np.zeros((len(X), NC * 4 + NC * 2), np.float32); i = 0; n = len(G)
    while i < n:
        j = i
        while j < n and G[j] == G[i]: j += 1
        g, f = G[i]; A, ta = arr(g, f); h, w = A.shape
        grid = np.zeros((h, w, NC), np.float32); xs = np.array([r[0] for r in rows[i:j]]); ys = np.array([r[1] for r in rows[i:j]])
        grid[ys, xs] = prob[i:j]
        s3 = np.stack([uniform_filter(grid[:, :, c], 3, mode='constant') for c in range(NC)], -1)[ys, xs]
        s5 = np.stack([uniform_filter(grid[:, :, c], 7, mode='constant') for c in range(NC)], -1)[ys, xs]
        tot = prob[i:j].sum(0) + 1e-6; cy = (prob[i:j] * ys[:, None]).sum(0) / tot; cx = (prob[i:j] * xs[:, None]).sum(0) / tot
        bi = body_info(g, f, A, ta)
        F[i:j] = np.hstack([prob[i:j], s3, s5, np.repeat(prob[i:j].mean(0, keepdims=True), j - i, 0),
                            (ys[:, None] - cy[None]) / bi['bh'], (xs[:, None] - cx[None]) / bi['bw']])[:, :F.shape[1]]
        i = j
    return F

def clf_new():
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, random_state=SEED)

def fit_two_stage(X, y, rows, G):
    """stage 1 on pixel features; stage 2 on out-of-fold stage-1 probabilities (grouped by frame)"""
    grp = np.array([hash(g) for g in G]); oof = np.zeros((len(X), NC), np.float32)
    for a, b in GroupKFold(4).split(X, y, grp):
        m = clf_new().fit(X[a], y[a]); pr = np.zeros((len(b), NC), np.float32); pr[:, m.classes_] = m.predict_proba(X[b]); oof[b] = pr
    c1 = clf_new().fit(X, y)
    c2 = clf_new().fit(np.hstack([X, stage2(X, oof, rows, G)]), y)
    return c1, c2

def predict_two_stage(c1, c2, X, rows, G):
    p1 = np.zeros((len(X), NC), np.float32); p1[:, c1.classes_] = c1.predict_proba(X)
    p2 = np.zeros((len(X), NC), np.float32); p2[:, c2.classes_] = c2.predict_proba(np.hstack([X, stage2(X, p1, rows, G)]))
    return p2

def split_frames(G):
    """frame-wise 80/20 split: every frame lands wholly in train or test"""
    fr = sorted(set(G)); rng = np.random.RandomState(SEED); rng.shuffle(fr)
    return set(fr[:max(1, int(0.2 * len(fr)))])

def pix_metrics(yt, yp):
    out = {}
    for ci, c in enumerate(CLASSES):
        tp = int(((yp == ci) & (yt == ci)).sum()); fp = int(((yp == ci) & (yt != ci)).sum()); fn = int(((yp != ci) & (yt == ci)).sum())
        out[c] = dict(support=int((yt == ci).sum()), precision=round(tp / max(1, tp + fp), 3), recall=round(tp / max(1, tp + fn), 3))
    return out

def evaluate():
    X, y, rows, G, meta = build_dataset()
    test = split_frames(G); te = np.array([g in test for g in G]); tr = ~te
    idx_tr = np.where(tr)[0]; Gtr = [G[i] for i in idx_tr]; rtr = [rows[i] for i in idx_tr]
    idx_te = np.where(te)[0]; Gte = [G[i] for i in idx_te]; rte = [rows[i] for i in idx_te]
    c1, c2 = fit_two_stage(X[tr], y[tr], rtr, Gtr)
    p1 = np.zeros((te.sum(), NC), np.float32); p1[:, c1.classes_] = c1.predict_proba(X[te])
    p2 = predict_two_stage(c1, c2, X[te], rte, Gte); yt = y[te]
    M = dict(pairs=len(meta), train_frames=len(set(Gtr)), test_frames=len(test), train_px=int(tr.sum()), test_px=int(te.sum()),
             stage1_pixel=pix_metrics(yt, p1.argmax(1)), stage2_pixel=pix_metrics(yt, p2.argmax(1)), human_links=dict(HUMAN_LINK_STATS))
    # decoded (contiguous, one region per part) precision/recall + L/R agreement on non-mirrored pairs
    mi = {(m['g'], m['f']): m for m in meta}
    dec = {c: [0, 0, 0] for c in CLASSES[1:]}; pres = {c: [0, 0, 0] for c in CLASSES[1:]}; lr = {c: [0, 0] for c in SIDED}
    i = 0; n = len(Gte)
    while i < n:
        j = i
        while j < n and Gte[j] == Gte[i]: j += 1
        g, f = Gte[i]; m = mi[(g, f)]; pr = p2[i:j]; rr = rte[i:j]
        res, _ = decode(g, f, rr, pr, direction_of(g, f))
        gt = {}
        for ci in range(1, NC):
            gt[CLASSES[ci]] = {rr[k] for k in range(j - i) if yt[i + k] == ci}
        pred = collections.defaultdict(set)
        for key, cells in res.items():
            c = [k for k, v in SUBOF.items() if key.startswith(v)][0]; pred[c] |= set(cells)
        for c in CLASSES[1:]:
            tp = len(pred[c] & gt[c]); dec[c][0] += tp; dec[c][1] += len(pred[c] - gt[c]); dec[c][2] += len(gt[c] - pred[c])
            a, b = bool(pred[c]), bool(gt[c]); pres[c][0] += a and b; pres[c][1] += a and not b; pres[c][2] += b and not a
        if not m['mir']:
            for key, cells in res.items():
                c = [k for k, v in SUBOF.items() if key.startswith(v)][0]
                if c not in SIDED: continue
                side = key[-1]; votes = collections.Counter(m['sub'][p][-1] for p in cells if p in m['sub'] and m['sub'][p].startswith(SUBOF[c]))
                if votes: lr[c][0] += votes.most_common(1)[0][0] == side; lr[c][1] += 1
        i = j
    M['decoded_pixel'] = {c: dict(precision=round(v[0] / max(1, v[0] + v[1]), 3), recall=round(v[0] / max(1, v[0] + v[2]), 3), px_pred=v[0] + v[1], px_true=v[0] + v[2]) for c, v in dec.items()}
    M['frame_presence'] = {c: dict(precision=round(v[0] / max(1, v[0] + v[1]), 3), recall=round(v[0] / max(1, v[0] + v[2]), 3)) for c, v in pres.items()}
    M['lr_agreement'] = {c: dict(agree=v[0], of=v[1], rate=round(v[0] / max(1, v[1]), 3)) for c, v in lr.items()}
    return M, (X, y, rows, G, meta)

FLAG = 'stripes/yoke learned from linked PC frames'

def apply(data):
    """train on every transferable pair, then label every Genesis frame; rewrites data/subzones_{94g,93g}.auto.json"""
    X, y, rows, G, meta = data
    c1, c2 = fit_two_stage(X, y, rows, G); counts = {}
    for g in GEN:
        doc = auto(g); fr = frames(g)['frames']; cnt = collections.Counter(); conf0 = []; conf1 = []; paired = {m['f'] for m in meta if m['g'] == g}
        for f in sorted(fr, key=int):
            e = doc['frames'].get(f)
            if e is None: continue
            w = fr[f]['w']; conf0.append(e['conf'])
            for sub in list(e['px']):
                if sub in LAB_OF: del e['px'][sub]; e['conf_parts'].pop(sub, None)
            e['flags'] = [x for x in e['flags'] if not x.startswith(FLAG)]
            r, Xf = frame_feats(g, f)
            if len(r):
                pr = predict_two_stage(c1, c2, Xf, r, [(g, f)] * len(r))
                res, conf = decode(g, f, r, pr, direction_of(g, f))
                for sub, cells in res.items():
                    e['px'][sub] = D.runs_of([y_ * w + x_ for x_, y_ in cells]); e['conf_parts'][sub] = round(min(conf[sub], 0.9), 3); cnt[sub] += 1
            e['px'] = dict(sorted(e['px'].items())); e['conf_parts'] = dict(sorted(e['conf_parts'].items()))
            e['flags'].append(FLAG + ' (model; Genesis has no stripe colour zones)')
            if e['conf_parts']: e['conf'] = round(min(e['conf'], min(e['conf_parts'].values()) + 0.15), 3)
            conf1.append(e['conf'])
        doc['stripes_ml'] = dict(script='scripts/genesis_stripes_ml.py', metrics='genesis_stripes_ml.json',
                                 about='Genesis waist/arm/pant/sock stripes and yoke are learned from frames linked to 95 PC, not read from colour zones.')
        with open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g), 'w') as fh: json.dump(doc, fh, separators=(',', ':'))
        counts[NM[g]] = dict(frames=len(conf0), paired_frames_in_training=len(paired), parts=dict(sorted(cnt.items())),
                             mean_conf_before=round(float(np.mean(conf0)), 4), mean_conf_after=round(float(np.mean(conf1)), 4))
        print(NM[g], json.dumps(counts[NM[g]]))
    return counts

if __name__ == '__main__':
    fill_fallback_dirs()
    M, data = evaluate()
    M['frames_with_part'] = apply(data)
    M['model'] = dict(kind='HistGradientBoostingClassifier x2 (pixel features, then neighbourhood-smoothed probabilities)', seed=SEED, heldout='20% of paired frames, split by frame',
                      sources='95PC auto labels via frame_matches (94G frame N <-> PC N-1); IoU>=0.8 silhouette alignment', pairs_94s=0,
                      note='94S frames in the frames file are PC/Genesis-exclusive, so no 94S<->Genesis link has pixels on both sides')
    M['pairs_by_game'] = dict(collections.Counter(NM[m['g']] for m in data[4]))
    json.dump(M, open(os.path.join(ROOT, 'data/genesis_stripes_ml.json'), 'w'), indent=1)
    print(json.dumps({k: M[k] for k in ('decoded_pixel', 'frame_presence', 'lr_agreement', 'pairs_by_game')}, indent=1))
