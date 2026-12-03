"""Average vs per-direction skeleton (GEO-45, Abdul 3 Dec 2026).
Hand-drawn art does not always line up; sometimes the mismatch is a detection error. For every pose (one SPA step seen from several facings):
  AVERAGE skeleton  = joints fitted from the OTHER facings of the pose (the frame itself left out), trimmed: with 8 facings the 2 most
                      divergent observations of the part are dropped (7+ -> 2, 5-6 -> 1, fewer -> 0), then projected into this facing.
  PER-DIRECTION     = the average plus this facing's habitual offset for the part, i.e. the median of (observed - average) over the same
                      facing in the other poses of the animation (needs 2 other poses): how this facing's artwork sits vs the shared skeleton.
Each part observation (own, non-approved frames) is classed with both fits (match = within 5 px):
  ok               matches both
  detection_error  (recorded only; strict: within 2.5 px of the average and 8+ px off the direction; looser cases are detection_error_weak and only informative) off its own direction's skeleton, matches the average: likely a detection error -> small extra penalty + suggestion
  hand_drawn_dir   matches the direction's skeleton, off the average: this facing is drawn that way -> fine
  hand_drawn_both  off both: hand-drawn variation -> not penalised heavily
  unresolved       no per-direction skeleton (fewer than 2 other poses) and off the average
Cross-game check showed detection_error calls are wrong far more often than right (the linked frame in another game agrees with the observation), so they are recorded in skel.avgdir only: no penalty, no suggestion, no pixel change. Hand-drawn parts get 60% (matches its direction) or 30% (off both) of the skeleton penalties (far outlier, time outlier, may-be-swapped, overlap flag) back. Pixels are never moved here:
swaps / re-splits still need the strict gates of skeleton3d.py and lr_resplit.py. Approved data is never touched. Writes data/avgdir.json (numbers)
and data/skeleton_avgdir.json (per-frame joints for the tagger's Skeleton viewer).
  python3 scripts/avg_dir_skeleton.py [--dry]"""
import os, sys, json, math, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K
ROOT = K.ROOT; GAMES = K.GAMES; NM = K.NM; MATCH = 5.0; REF = dict(hand_drawn_dir=0.6, hand_drawn_both=0.3); REFUND = 0.6; DET_PEN = 0.05
S = json.load(open(os.path.join(ROOT, 'data/skeleton3d_poses.json')))['squash']
d2 = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])

def trimmed_avg(pts):
    """pts [(dir,u,v)] -> X or None. Drops the most divergent observations (2 of 8)."""
    n = len(pts); k = 2 if n >= 7 else 1 if n >= 5 else 0
    X = K.linear_fit(pts, S)
    if X is None: return None
    for _ in range(k):
        res = [d2(K.proj(X, d, S), (u, v)) for d, u, v in pts]; pts = [p for p, r in zip(pts, sorted_drop(res)) if r is not None] if False else pts
        i = int(np.argmax(res)); pts = pts[:i] + pts[i + 1:]
        X2 = K.linear_fit(pts, S)
        if X2 is None: break
        X = X2
    return X
def sorted_drop(r): return r

def analyse_game(g):
    comps = K.build_poses(g); out = {}   # frame -> {joint: dict(obs, avg, dir, cls, ...)}
    for _, obs, _e in comps:
        bypose = collections.defaultdict(list)
        for o in obs: bypose[o['step']].append(o)
        # pass 1: average (frame left out) and residual vectors
        res = {}
        for p, os_ in bypose.items():
            for o in os_:
                if not o['own']: continue
                for j, (u, v) in o['parts'].items():
                    oth = [(q['dir'], q['parts'][j][0], q['parts'][j][1]) for q in os_ if q is not o and j in q['parts']]
                    if len({x[0] for x in oth}) < 2 or len(oth) < 3: continue
                    X = trimmed_avg(oth)
                    if X is None: continue
                    a = K.proj(X, o['dir'], S); res[(o['frame'], o['dir'], p, j)] = (float(a[0]), float(a[1]), u, v, len(oth))
        # pass 2: per-direction offset = median residual of the same facing in the other poses
        bydir = collections.defaultdict(list)
        for (f, d, p, j), (ax, ay, u, v, n) in res.items(): bydir[(d, j)].append((p, u - ax, v - ay))
        for (f, d, p, j), (ax, ay, u, v, n) in res.items():
            rs = [(rx, ry) for q, rx, ry in bydir[(d, j)] if q != p]
            dr = None
            if len(rs) >= 2: dr = (ax + float(np.median([r[0] for r in rs])), ay + float(np.median([r[1] for r in rs])))
            ea = d2((u, v), (ax, ay)); ed = d2((u, v), dr) if dr else None
            if ed is None: cls = 'ok' if ea <= MATCH else 'unresolved'
            else:
                ma, md = ea <= MATCH, ed <= MATCH
                cls = 'ok' if ma and md else 'detection_error' if ma and not md else 'hand_drawn_dir' if md else 'hand_drawn_both'
            if cls == 'detection_error' and not (ea <= 2.5 and ed >= 8): cls = 'detection_error_weak'
            out.setdefault(f, {})[j] = dict(obs=(u, v), avg=(ax, ay), dir=dr, cls=cls, ea=ea, ed=ed, dirn=d)
    return out

def xcheck_g(g, A):
    """cross-game: where does the same part sit in the linked frame of another game?"""
    fm = K.fmatch(); res = collections.defaultdict(collections.Counter)
    for f, parts in A.items():
        for j, r in parts.items():
            if r['cls'] not in ('detection_error', 'detection_error_weak', 'hand_drawn_dir', 'hand_drawn_both'): continue
            ref = None
            for b in ['94g', '95pc', '94s', '93g']:
                if b == g: continue
                m = fm.get(NM[g], {}).get(NM[b], {}).get(f)
                if not m or m[1] < .8 or str(m[0]) not in K.auto(b)['frames']: continue
                bp = K.frame_parts(b, str(m[0]), bool(m[2]))
                if j in bp: ref = bp[j]; break
            if not ref: res[r['cls']]['no_link'] += 1; continue
            do, da = d2(ref, r['obs']), d2(ref, r['avg'])
            if r['cls'].startswith('detection_error'): k = 'link_agrees_with_average (fix right)' if da < do - 1 else 'link_agrees_with_observation (wrong call)' if do < da - 1 else 'neutral'
            else: k = 'link_agrees_with_observation (hand-drawn right)' if do < da - 1 else 'link_agrees_with_average (wrong call)' if da < do - 1 else 'neutral'
            res[r['cls']][k] += 1
    return {a: dict(b) for a, b in res.items()}

def meanparts(): return {NM[g]: round(sum(v for e in K.auto(g)['frames'].values() for v in e.get('conf_parts', {}).values()) / max(1, sum(len(e.get('conf_parts', {})) for e in K.auto(g)['frames'].values())), 4) for g in GAMES}

def apply_game(g, A, ap):
    a = K.auto(g); cnt = collections.defaultdict(collections.Counter); cl = lambda x, lo, hi: max(lo, min(hi, x))
    for f, parts in A.items():
        e = a['frames'].get(f)
        if not e or f in ap: continue
        sk = e.get('skel') or {}; cp = e.setdefault('conf_parts', {}); delta = {}; cls = {}
        flagged_bases = set()
        for fl in e.get('flags', []):
            for base in ('glove', 'skate_blade', 'skate', 'arm_stripe', 'sock_stripe', 'pant_stripe'):
                if fl.startswith('skeleton: %s left/right regions' % base) or ('may be swapped left/right' in fl and fl.startswith('skeleton: %s ' % base)): flagged_bases.add(base)
        for j, r in parts.items():
            c = r['cls']; cls[j] = c; cnt[j.rsplit('_', 1)[0] if j[-2:] in ('_R', '_L') else j][c] += 1
            if j not in cp: continue
            dl = 0.0
            if c in ('hand_drawn_dir', 'hand_drawn_both'):
                pen = 0.0
                if j in (sk.get('outliers') or []): pen += min(.25, .10 + .02 * (sk['err'].get(j, 8) - 8))
                if j in (sk.get('temporal_outliers') or []): pen += .08
                base = j[:-2] if j[-2:] in ('_R', '_L') else j
                if base in (sk.get('maybe_swapped') or []): pen += .10
                if base in flagged_bases: pen += .08
                dl += REF[c] * pen
            if dl: delta[j] = dl
        for j, dl in delta.items(): cp[j] = round(cl(cp[j] + dl, .05, .98), 3)
        if delta:
            e['conf'] = round(cl(e['conf'] + cl(sum(delta.values()) / len(cp), -.03, .03), .05, .98), 3)
            if any(d > 0 for d in delta.values()): e.setdefault('flags', []).append('skeleton: %s flagged but fits its own facing (hand-drawn variation), penalty reduced' % ', '.join(sorted(j for j, d in delta.items() if d > 0)))
        e.setdefault('skel', {})['avgdir'] = cls
    return {k: {c: n for c, n in v.items()} for k, v in cnt.items()}

if __name__ == '__main__':
    dry = '--dry' in sys.argv; rep = dict(about=__doc__.split('\n')[0], thresholds=dict(match_px=MATCH, refund=REFUND, detection_penalty=DET_PEN, squash=S), games={}, cross_game={}); view = {}
    before = meanparts()
    for g in GAMES:
        a = K.auto(g)
        if a.get('avgdir') and not dry: raise SystemExit('already applied')
        A = analyse_game(g); ap = K.approved(g); tot = collections.Counter(r['cls'] for p in A.values() for r in p.values())
        per_part = collections.defaultdict(collections.Counter)
        for f, parts in A.items():
            if f in ap or f not in a['frames']: continue
            for j, r in parts.items(): per_part[j][r['cls']] += 1
        rep['cross_game'][NM[g]] = xcheck_g(g, {f: p for f, p in A.items() if f not in ap})
        rep['games'][NM[g]] = dict(parts_observed=sum(tot.values()), by_class=dict(tot), by_part={j: dict(c) for j, c in sorted(per_part.items())})
        for f, parts in A.items():
            o = K.origins(g).get(f)
            if o: view.setdefault(NM[g], {})[f] = {j: dict(a=[round(r['avg'][0] + o[0], 1), round(r['avg'][1] + o[1], 1)], d=[round(r['dir'][0] + o[0], 1), round(r['dir'][1] + o[1], 1)] if r['dir'] else None, c=r['cls']) for j, r in parts.items()}
        if not dry:
            apply_game(g, A, ap); a['avgdir'] = dict(script='scripts/avg_dir_skeleton.py', metrics='avgdir.json')
            json.dump(a, open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g), 'w'), separators=(',', ':'))
    K._C.clear(); rep['mean_conf_parts'] = dict(before=before, after=meanparts() if not dry else before)
    if not dry:
        json.dump(rep, open(os.path.join(ROOT, 'data/avgdir.json'), 'w'), indent=1)
        json.dump(dict(format='nhl-sprite-avgdir', about='per frame, per part: a = average skeleton, d = per-direction skeleton (pixel coords of the frame), c = class', games=view), open(os.path.join(ROOT, 'data/skeleton_avgdir.json'), 'w'), separators=(',', ':'))
    print(json.dumps({k: v for k, v in rep.items() if k != 'games'}, indent=1)); print({g: v['by_class'] for g, v in rep['games'].items()})
