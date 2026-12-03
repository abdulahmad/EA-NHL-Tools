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
