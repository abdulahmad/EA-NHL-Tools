"""Stick shaft and stick blade (GEO-45). The whole stick used to be one sub-zone ('stick'); it is now two:
  stick_shaft  the stick from the hands to the blade
  stick_blade  the blade end. On 94S and 95 PC the blade carries the stick-tape colour (sub-zone stick_tape, kept as its own tape sub-zone
               next to the blade); the blade is the stick-coloured part of the stick from the first tape pixel to the tip.
               Genesis (93G, 94G) has no tape: the blade is the far end of the stick, as long as the 94S blade measured with tape.
Axis = from the centroid of the hands to the stick pixel farthest from them. Lengths are extents along the axis, the blade height the
extent across it, the shaft width the pixels per pixel of length. Never touches frame pixels.
  python3 scripts/stick_parts.py       measure the current auto files -> data/stick_measurements.json"""
import os, sys, json, math, statistics, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEAS = os.path.join(ROOT, 'data/stick_measurements.json')
HANDS = ('glove_R', 'glove_L', 'hand_R', 'hand_L', 'blocker', 'catcher')
DEFAULT_LB = 6.0

def blade_length_prior():
    try: return json.load(open(MEAS))['blade_length_for_genesis']
    except Exception: return DEFAULT_LB

def split(S, T, H, w, tape_platform, Lb=None):
    """S stick cells, T tape cells, H hand cells (all lists of cell indexes) -> (shaft, blade, info) or None when it cannot be split"""
    if not S or not H: return None
    xy = lambda i: (i % w + .5, i // w + .5)
    T = [t for t in T if min(math.hypot(xy(t)[0] - xy(s)[0], xy(t)[1] - xy(s)[1]) for s in S) <= 3.0]   # tape pixels that really sit on the stick
    P = list(S) + list(T)
    hc = (sum(xy(i)[0] for i in H) / len(H), sum(xy(i)[1] for i in H) / len(H))
    dist = lambda i: math.hypot(xy(i)[0] - hc[0], xy(i)[1] - hc[1])
    tip = max(P, key=dist); L = dist(tip)
    if L < 3: return None
    ux, uy = (xy(tip)[0] - hc[0]) / L, (xy(tip)[1] - hc[1]) / L
    proj = lambda i: (xy(i)[0] - hc[0]) * ux + (xy(i)[1] - hc[1]) * uy
    perp = lambda i: -(xy(i)[0] - hc[0]) * uy + (xy(i)[1] - hc[1]) * ux
    if tape_platform:
        if not T: return None
        cut = min(proj(i) for i in T) - 0.5
        blade = [i for i in S if proj(i) >= cut]
    else:
        blade = [i for i in S if math.hypot(xy(i)[0] - xy(tip)[0], xy(i)[1] - xy(tip)[1]) <= (Lb or blade_length_prior())]
    bs = set(blade); shaft = [i for i in S if i not in bs]
    ext = lambda cells, f: (max(f(i) for i in cells) - min(f(i) for i in cells) + 1) if cells else None
    bt = blade + list(T)
    info = dict(shaft_len=ext(shaft, proj), shaft_width=(len(shaft) / ext(shaft, proj) if shaft else None), blade_len=ext(bt, proj) if bt else None,
                blade_height=ext(bt, perp) if bt else None, tape_px=len(T), blade_px=len(blade), shaft_px=len(shaft))
    return shaft, blade, info

def _cells(runs): return [i for s, n in runs for i in range(s, s + n)]
def q(v):
    v = sorted(v); n = len(v)
    if not n: return None
    pc = lambda p: v[min(n - 1, int(p * (n - 1) + .5))]
    return dict(n=n, median=round(statistics.median(v), 2), mean=round(statistics.fmean(v), 2), sd=round(statistics.pstdev(v), 2), p10=round(pc(.1), 2), p90=round(pc(.9), 2))

def measure(lb_override=None):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    NM = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95PC'}; out = dict(games={}, method=__doc__.split('\n')[0:1])
    for g in ['93g', '94g', '94s', '95pc']:
        a = json.load(open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g)))['frames']; fr = json.load(open(os.path.join(ROOT, 'frames/%s.frames.json' % g)))['frames']
        tg = json.load(open(os.path.join(ROOT, 'data/%s.tags.json' % g)))['frames']; tape_pl = g in ('94s', '95pc'); res = collections.defaultdict(lambda: collections.defaultdict(list)); skipped = collections.Counter()
        for f, e in a.items():
            if f not in fr: continue
            px = e['px']; w = fr[f]['w']; cls = (tg.get(f, {}).get('class') or {}).get('value') or 'player'
            if cls not in ('player', 'goalie'): continue
            S = _cells(px.get('stick', [])) + _cells(px.get('stick_shaft', [])) + _cells(px.get('stick_blade', [])); T = _cells(px.get('stick_tape', []))
            H = [i for k in HANDS for i in _cells(px.get(k, []))]
            r = split(S, T, H, w, tape_pl, lb_override)
            if not r: skipped['no hands / no tape / too short' if S else 'no stick'] += 1; continue
            for k, v in r[2].items():
                if v is not None and k in ('shaft_len', 'shaft_width', 'blade_len', 'blade_height') and (k != 'blade_len' or r[1] or T): res[cls][k].append(v)
        out['games'][NM[g]] = {c: {k: q(v) for k, v in d.items()} for c, d in res.items()}; out['games'][NM[g]]['skipped'] = dict(skipped)
    ls = [x for x in [out['games']['94S'].get('player', {}).get('blade_len')] if x]
    out['blade_length_for_genesis'] = round(ls[0]['median'], 2) if ls else DEFAULT_LB
    out['note'] = 'blade length of 93G / 94G is NOT measured: it is taken from the 94S tape-defined blade (Genesis has no tape); the Genesis shaft length / width are measured on what is left.'
    return out

if __name__ == '__main__':
    m = measure(); json.dump(m, open(MEAS, 'w'), indent=1)
    for g, v in m['games'].items():
        for c in ('player', 'goalie'):
            if c in v: print(g, c, {k: (x['n'], x['median'], x['p10'], x['p90']) for k, x in v[c].items() if x})
        print(g, 'skipped', v.get('skipped'))
    print('blade_length_for_genesis', m['blade_length_for_genesis'])

# Palette indexes that can be a stick, from sz_parts.COLOUR and data/subzones_schema.json (not guessed).
# Shaft and blade share the stick index. Tape is its own index, and only on 94S / 95 PC (Genesis has no tape).
# 94S 34 and 95 PC 0 are also used for other black parts, so a tape-index pixel counts only when it is on the stick.
STICK_COLOUR = {
    '93g': dict(shaft_blade={46}, tape=set()),
    '94g': dict(shaft_blade={46}, tape=set()),
    '94s': dict(shaft_blade={46}, tape={34}),
    '95pc': dict(shaft_blade={136}, tape={0}),
}

def stick_indexes(g):
    d = STICK_COLOUR[g]
    return set(d['shaft_blade']) | set(d['tape'])

def is_stick_capable(g, index, tape_on_stick=False):
    d = STICK_COLOUR[g]
    if index in d['shaft_blade']: return True
    return bool(tape_on_stick and index in d['tape'])

def _xy(i, w):
    return (i % w + .5, i // w + .5)

def _near_tape(S, T, w, rad=3.0):
    if not S or not T: return []
    return [t for t in T if min(math.hypot(_xy(t, w)[0] - _xy(s, w)[0], _xy(t, w)[1] - _xy(s, w)[1]) for s in S) <= rad]

def _pick(cells, w, key):
    return max(cells, key=key)



def shaft_length_prior():
    try:
        sh = [v['player']['shaft_len']['median'] for v in json.load(open(MEAS))['games'].values() if v.get('player', {}).get('shaft_len')]
        return float(statistics.median(sh)) if sh else 16.0
    except Exception:
        return 16.0

def _cell(x, y, w, h):
    ix, iy = int(round(x - 0.5)), int(round(y - 0.5))
    if h is None or not (0 <= ix < w and 0 <= iy < h):
        return None
    return iy * w + ix

def _occluded_path(P, origin, ux, uy, t_end, t_dir, w, h, px, tr, max_dist):
    """Opaque body pixels along the stick axis past a visible end, starting where they touch the visible stick.
    Stops at transparent pixels, the sprite edge, or max_dist. Returns [(cell, (x,y), dist), ...] or []."""
    if px is None or tr is None or h is None or max_dist < 1:
        return []
    Pset = set(P); steps = []; touched = False
    for k in range(1, int(max_dist * 2) + 3):
        d = k * 0.5
        if d > max_dist + 0.25:
            break
        t = t_end + t_dir * d
        i = _cell(origin[0] + t * ux, origin[1] + t * uy, w, h)
        if i is None or px[i] == tr:
            break
        if i in Pset:
            if steps:
                break
            continue
        if not touched:
            x, y = _xy(i, w)
            if min(math.hypot(x - _xy(s, w)[0], y - _xy(s, w)[1]) for s in P) > 1.6:
                break
            touched = True
        steps.append((i, _xy(i, w), d))
    return steps

def _at_dist(path, target):
    return min(path, key=lambda s: abs(s[2] - target))

def _components(cells, w, gap=2):
    S = set(cells); seen = set(); out = []
    for s in cells:
        if s in seen: continue
        stack = [s]; seen.add(s); c = []
        while stack:
            i = stack.pop(); c.append(i); x, y = i % w, i // w
            for dy in range(-gap, gap + 1):
                for dx in range(-gap, gap + 1):
                    j = (y + dy) * w + (x + dx)
                    if j in S and j not in seen:
                        seen.add(j); stack.append(j)
        out.append(c)
    return out

def _primary(P, T, H, w):
    """The stick to measure: seed is the component with tape, else the one next to the hands, else the largest.
    Nearby pieces (up to 5 px, including a stick split by the hands) are merged in; distant fragments are ignored."""
    comps = _components(P, w, gap=2)
    if not comps: return P
    def score(c):
        s = len(c)
        if T and any(i in set(c) for i in T): s += 1000
        if H:
            s += 10 * sum(1 for i in c if min(math.hypot(_xy(i, w)[0] - _xy(h, w)[0], _xy(i, w)[1] - _xy(h, w)[1]) for h in H) <= 3)
        return s
    used = [False] * len(comps)
    seed = max(range(len(comps)), key=lambda i: score(comps[i]))
    used[seed] = True
    group = list(comps[seed])
    def md(a, b):
        return min(math.hypot(_xy(i, w)[0] - _xy(j, w)[0], _xy(i, w)[1] - _xy(j, w)[1]) for i in a for j in b)
    changed = True
    while changed:
        changed = False
        for i, c in enumerate(comps):
            if used[i]: continue
            if md(group, c) <= 6.5:
                group.extend(c); used[i] = True; changed = True
    return group

def landmarks(S, T, H, w, g, px=None, Lb=None, tr=None, h=None):
    """Knob (top of shaft), heel (shaft meets blade), tip (end of the blade), or None if no visible stick.
    Visible points sit on stick-capable pixels. A point hidden by the body may be inferred along the line of the
    visible stick, only on opaque body pixels, touching the visible stick, never on transparent pixels or far from it.
    Inferred points are listed in 'occluded'. Unplaced points are listed in 'missing'."""
    T = _near_tape(S, T, w)
    P = list(dict.fromkeys(list(S) + list(T)))
    Ts = set(T)
    if px is not None:
        P = [i for i in P if is_stick_capable(g, px[i], i in Ts)]
        Ts = set(i for i in T if i in P)
        T = list(Ts)
    if not P:
        return None
    P = list(_primary(P, T, H, w))
    Ts = set(i for i in Ts if i in set(P)); T = list(Ts)
    xy = lambda i: _xy(i, w)
    dist = lambda i, p: math.hypot(xy(i)[0] - p[0], xy(i)[1] - p[1])
    if T:
        tc = (sum(xy(i)[0] for i in T) / len(T), sum(xy(i)[1] for i in T) / len(T))
        others = [i for i in P if i not in Ts] or P
        if H:
            oc = (sum(xy(i)[0] for i in H) / len(H), sum(xy(i)[1] for i in H) / len(H))
        else:
            oc = (sum(xy(i)[0] for i in others) / len(others), sum(xy(i)[1] for i in others) / len(others))
        L = math.hypot(tc[0] - oc[0], tc[1] - oc[1]) or 1.0
        ux, uy = (tc[0] - oc[0]) / L, (tc[1] - oc[1]) / L
        origin = oc
    else:
        if H:
            origin = (sum(xy(i)[0] for i in H) / len(H), sum(xy(i)[1] for i in H) / len(H))
        else:
            origin = (sum(xy(i)[0] for i in P) / len(P), sum(xy(i)[1] for i in P) / len(P))
        tip0 = max(P, key=lambda i: dist(i, origin))
        L = dist(tip0, origin) or 1.0
        ux, uy = (xy(tip0)[0] - origin[0]) / L, (xy(tip0)[1] - origin[1]) / L
    proj = lambda i: (xy(i)[0] - origin[0]) * ux + (xy(i)[1] - origin[1]) * uy
    tip_i = max(P, key=proj)
    knob_i = min(P, key=proj)
    Lb = Lb or blade_length_prior()
    Ls = shaft_length_prior()
    if T:
        heel_cut = min(proj(i) for i in T)
        heel_i = min(P, key=lambda i: abs(proj(i) - heel_cut))
    else:
        cut = proj(tip_i) - Lb
        lo, hi = proj(knob_i), proj(tip_i)
        cut = min(max(cut, lo + 0.5), hi)
        heel_i = min(P, key=lambda i: abs(proj(i) - cut))
    if H:
        end = xy(knob_i)
        top = min(H, key=lambda i: dist(i, end))
        near = min(P, key=lambda i: dist(i, xy(top)))
        if proj(near) <= proj(heel_i) and (abs(proj(near) - proj(knob_i)) <= 4 or dist(near, end) <= 3):
            knob_i = near
    # hard constraint on the visible candidates
    for i in (knob_i, heel_i, tip_i):
        if px is not None and not is_stick_capable(g, px[i], i in Ts):
            return None
    placed = dict(knob=xy(knob_i), heel=xy(heel_i), tip=xy(tip_i),
                  knob_i=knob_i, heel_i=heel_i, tip_i=tip_i)
    occluded, missing = [], []
    # infer a hidden end only when opaque body continues along the visible stick's line
    kn_path = _occluded_path(P, origin, ux, uy, proj(knob_i), -1, w, h, px, tr, min(Ls, 10.0))
    tp_path = _occluded_path(P, origin, ux, uy, proj(tip_i), 1, w, h, px, tr, min(Ls + Lb, 14.0) - 0)  # cap: not far
    # knob: if a visible stick pixel already sits at or next to the top hand, keep it on that stick pixel.
    # Infer under the body only when the butt is not visible (the shaft runs into body, no stick at the hand).
    knob_near_hand = bool(H) and min(dist(knob_i, xy(h)) for h in H) <= 2.5
    if kn_path and not knob_near_hand:
        target = min(3.0, kn_path[-1][2])
        i, p, d = _at_dist(kn_path, target)
        placed['knob'], placed['knob_i'] = p, i
        occluded.append('knob')
    # tip / heel hidden by a leg or body: only when the visible tip end is not already a blade
    tape_at_tip = bool(T) and (proj(tip_i) - min(proj(i) for i in T) <= Lb + 1.5)
    visible_blade = proj(tip_i) - proj(heel_i)
    if tp_path and not tape_at_tip and visible_blade < Lb * 0.7:
        # heel stays at the visible shaft end if that is the junction; tip is further along the same line
        t_heel = min(1.0, tp_path[0][2])
        t_tip = min(Lb, tp_path[-1][2])
        if t_tip >= 1.0:
            hi, hp, hd = _at_dist(tp_path, t_heel) if (not T and t_heel < t_tip - 0.5) else (None, None, None)
            ti, tp, td = _at_dist(tp_path, t_tip)
            placed['tip'], placed['tip_i'] = tp, ti
            occluded.append('tip')
            if hi is not None and hi != ti:
                # heel inferred only if it is not still on a visible stick pixel
                if hi not in set(P):
                    placed['heel'], placed['heel_i'] = hp, hi
                    occluded.append('heel')
        else:
            missing.append('tip')
    placed['occluded'] = occluded
    placed['missing'] = missing
    return placed
