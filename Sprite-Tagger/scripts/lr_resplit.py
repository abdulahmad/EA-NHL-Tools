"""Left/right overlap pass (GEO-45): where the L and R regions of gloves, skates, skate blades, arm stripes, sock stripes or pant stripes
touch, or are merged into one side, re-split their pixels between the two sides.
A pixel set is re-split ONLY when all three agree: (1) the leave-one-out 3D joints (skel.pred) fit the new split clearly better,
(2) the same facing one step before / after in the SPF sequence has both sides closer to the new split, (3) part adjacency does not get worse.
Otherwise the frame is flagged ('overlap: ...') and the two parts lose confidence. One contiguous region per side; only pixels of the
two parts move; approved frames, tags and pixels are never touched. Run after skeleton3d.py, before subzones_eval.py.
  python3 scripts/lr_resplit.py            apply to the auto files, write data/lr_resplit.json
  python3 scripts/lr_resplit.py --dry      only report"""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K
PAIRS = ['glove', 'skate', 'skate_blade', 'arm_stripe', 'sock_stripe', 'pant_stripe']
GAMES = K.GAMES; ROOT = K.ROOT; NM = K.NM

def runs_of(cells):
    cs = sorted(cells); out = []
    for c in cs:
        if out and out[-1][0] + out[-1][1] == c: out[-1][1] += 1
        else: out.append([c, 1])
    return out
def comps(cells, w):
    cells = set(cells); seen = set(); out = []
    for c in sorted(cells):
        if c in seen: continue
        st = [c]; seen.add(c); comp = [c]
        while st:
            i = st.pop(); x, y = i % w, i // w
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if (dx or dy) and 0 <= x + dx < w:
                        j = (y + dy) * w + x + dx
                        if j in cells and j not in seen: seen.add(j); st.append(j); comp.append(j)
        out.append(comp)
    return out
cen = lambda cells, w: (sum(i % w for i in cells) / len(cells) + .5, sum(i // w for i in cells) / len(cells) + .5)
dist = lambda a, b: ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
def touch(A, B, w):
    Bs = set(B)
    for i in A:
        x, y = i % w, i // w
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx or dy) and 0 <= x + dx < w and (y + dy) * w + x + dx in Bs: return True
    return False

def neighbours(g):
    """frame -> same-facing frames one step before / after in any SPA (temporal order from the SPA, unit = SPF frame)"""
    nb = collections.defaultdict(set)
    for A in K.anims(g)['anims']:
        for d in A['dirs'].values():
            f = [str(x) for x in d['f']]
            for a, b in zip(f, f[1:]):
                if a != b: nb[a].add(b); nb[b].add(a)
    return nb

def padj_score(px_lab, w, names):
    """(expected touching, impossible touching) summed over the given part names, from a {cell: part} map"""
    t = collections.defaultdict(set)
    for i, s in px_lab.items():
        if s not in names: continue
        x, y = i % w, i // w
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx or dy) and 0 <= x + dx < w:
                    o = px_lab.get((y + dy) * w + x + dx)
                    if o and o != s: t[s].add(o)
    return sum(len(t[s] & K.EXP_OF[s]) for s in names), sum(len(t[s] & K.IMP_OF[s]) for s in names)

def decide(px, w, pred, base, nbpx, ow=None):
    """px: {part: runs}. -> None (no overlap) or dict(kind, apply, why, new{part: cells}, moved)"""
    R, L = base + '_R', base + '_L'
    A = K.cells_of(px[R]) if R in px else []; B = K.cells_of(px[L]) if L in px else []
    if not (A or B) or R not in pred or L not in pred: return None
    if A and B: kind = 'touch' if touch(A, B, w) else None
    else:
        one = A or B; s_, o_ = (R, L) if A else (L, R)
        # merged = the single region sits between both joints: it is off its own joint and covers the other side's joint
        kind = 'merged' if len(one) >= 4 and dist(cen(one, w), pred[s_]) >= 3 and any(dist((i % w + .5, i // w + .5), pred[o_]) <= 2.0 for i in one) else None
    if not kind: return None
    U = A + B; pR, pL = pred[R], pred[L]
    side = {i: (R if dist((i % w + .5, i // w + .5), pR) <= dist((i % w + .5, i // w + .5), pL) else L) for i in U}
    new = {R: [], L: []}
    for i, s in side.items(): new[s].append(i)
    res = dict(kind=kind, apply=False, why=[])
    if not new[R] or not new[L]: res['why'].append('one side empty after split'); return res
    # contiguity: keep the biggest component per side; a stray piece may join the other side only if it touches it
    for s, o in ((R, L), (L, R)):
        cs = comps(new[s], w)
        if len(cs) > 1:
            cs.sort(key=len, reverse=True); new[s] = cs[0]
            for c in cs[1:]:
                if touch(c, new[o], w): new[o] = new[o] + c
                else: res['why'].append('stray piece would be left unassigned')
    if any(len(comps(new[s], w)) != 1 for s in (R, L)) or len(new[R]) + len(new[L]) != len(U): res['why'].append('no contiguous split'); return res
    old = {R: set(A), L: set(B)}; moved = sum(len(set(new[s]) - old[s]) for s in (R, L)); res['moved'] = moved
    if moved == 0: return None
    c_new = {s: cen(new[s], w) for s in (R, L)}
    e_new = {s: dist(c_new[s], pred[s]) for s in (R, L)}
    e_old = {s: (dist(cen(list(old[s]), w), pred[s]) if old[s] else 12.0) for s in (R, L)}
    res.update(err_old=round(sum(e_old.values()) / 2, 2), err_new=round(sum(e_new.values()) / 2, 2))
    # 1. 3D: clearly better, and both sides land near their joint
    v3 = sum(e_old.values()) - sum(e_new.values()) >= 4 and max(e_new.values()) <= 4.5 and len(new[R]) >= 2 and len(new[L]) >= 2
    if not v3: res['why'].append('3D pose does not clearly prefer the new split')
    # 2. time: same-facing neighbour frames have both sides; the new split must be closer to them than the old one
    vt = 0; vn = 0
    for nf in nbpx:
        if R in nf and L in nf:
            tr = {s: nf[s] for s in (R, L)}
            do = sum(dist(cen(list(old[s]), w), tr[s]) if old[s] else 12.0 for s in (R, L)); dn = sum(dist(c_new[s], tr[s]) for s in (R, L))
            if dn < do - 1: vt += 1
            elif dn > do + 1: vn += 1
    v_t = vt >= 1 and vn == 0
    if not v_t: res['why'].append('time: %d neighbours agree, %d disagree' % (vt, vn))
    # 3. part adjacency not worse
    lab = {}
    for sub, runs in px.items():
        for i in K.cells_of(runs): lab[i] = sub
    b0 = padj_score(lab, w, {R, L})
    for i in U: lab.pop(i, None)
    for s in (R, L):
        for i in new[s]: lab[i] = s
    b1 = padj_score(lab, w, {R, L})
    v_a = b1[1] <= b0[1] and b1[0] >= b0[0]
    if not v_a: res['why'].append('part adjacency gets worse')
    res.update(votes=dict(pose=v3, time=v_t, padj=v_a), new=new, apply=bool(v3 and v_t and v_a))
    return res

def run(apply_=True, games=GAMES):
    out = dict(about='L/R overlap pass: touching or merged left/right parts re-split only when the leave-one-out 3D joints, the SPF-sequence neighbours and part adjacency all agree; else flagged.', games={})
    prof = json.load(open(os.path.join(ROOT, 'data/skeleton3d_poses.json'))) if False else None
    docs = {}; changes = []
    for g in games:
        a = K.auto(g); fr = K.frames(g)['frames']; ap = K.approved(g); nb = neighbours(g)
        st = collections.defaultdict(lambda: collections.Counter())
        if apply_ and a.get('lr_resplit'): raise SystemExit('already applied to %s' % g)
        for f, e in a['frames'].items():
            if f not in fr or not e.get('skel'): continue
            w = fr[f]['w']; pred = {k: tuple(v) for k, v in (e['skel'].get('pred_fit') or e['skel'].get('pred') or {}).items()}
            isap = f in ap
            px = {k: v for k, v in (ap[f]['px'] if isap else e['px']).items()}
            nbpx = []
            for n in nb.get(f, ()):
                ne = a['frames'].get(n); nw = fr.get(n, {}).get('w')
                if ne and nw: nbpx.append({k: cen(K.cells_of(v), nw) for k, v in ne['px'].items() if v})
            for base in PAIRS:
                r = decide(px, w, pred, base, nbpx)
                if not r: continue
                c = st[base]; c['frames'] += 1; c['kind_' + r['kind']] += 1
                if isap:
                    c['approved_would_change' if r['apply'] else 'approved_untouched'] += 1; continue
                R, L = base + '_R', base + '_L'
                if r['apply']:
                    c['fixed'] += 1; c['pixels_reassigned'] += r['moved']
                    changes.append(dict(g=g, f=f, base=base, kind=r['kind'], moved=r['moved'], err_old=r['err_old'], err_new=r['err_new'],
                                        old={s: K.cells_of(e['px'][s]) if s in e['px'] else [] for s in (R, L)}, new=r['new']))
                    if apply_:
                        for s in (R, L): e['px'][s] = runs_of(r['new'][s]); e.setdefault('conf_parts', {})[s] = round(min(.98, max(e['conf_parts'].get(s, .3), .3) + .05), 3)
                        e.setdefault('flags', []).append('skeleton: %s left/right re-split (%s, %d px moved, 3D %.1f -> %.1f px)' % (base, r['kind'], r['moved'], r['err_old'], r['err_new']))
                else:
                    c['flagged'] += 1
                    if apply_:
                        for s in (R, L):
                            if s in e['px']: e['conf_parts'][s] = round(max(.05, e['conf_parts'].get(s, .5) - .08), 3)
                        e.setdefault('flags', []).append('skeleton: %s left/right regions %s, may be mis-split (%s)' % (base, 'touch' if r['kind'] == 'touch' else 'merged into one side', '; '.join(r['why'])[:90]))
                        e['conf'] = round(max(.05, e['conf'] - .02), 3)
        out['games'][NM[g]] = {k: dict(v) for k, v in st.items()}
        if apply_:
            a['lr_resplit'] = dict(script='scripts/lr_resplit.py', metrics='lr_resplit.json')
            json.dump(a, open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g), 'w'), separators=(',', ':'))
    return out, changes

def xcheck(changes):
    """cross-game: does the linked frame in another game (same pose) agree better with the new split than the old one?"""
    fm = K.fmatch(); res = collections.defaultdict(collections.Counter)
    for c in changes:
        g, f, base = c['g'], c['f'], c['base']; R, L = base + '_R', base + '_L'
        fw = K.frames(g)['frames'][f]['w']; o = K.origins(g).get(f)
        got = None
        if not o: res[base]['no_link'] += 1; continue
        for b in ['94g', '95pc', '94s', '93g']:
            if b == g: continue
            m = fm.get(NM[g], {}).get(NM[b], {}).get(f)
            if not m or m[1] < .8 or str(m[0]) not in K.auto(b)['frames'] or str(m[0]) not in K.origins(b): continue
            bf = str(m[0]); be = K.approved(b).get(bf) or K.auto(b)['frames'][bf]; bw = K.frames(b)['frames'][bf]['w']; bo = K.origins(b)[bf]
            ref = {}
            for s in (R, L):
                ss = s if not m[2] else (L if s == R else R)
                if ss in be['px'] and be['px'][ss]:
                    x, y = cen(K.cells_of(be['px'][ss]), bw); x -= bo[0]; y -= bo[1]
                    ref[s] = (-x if m[2] else x, y)
            if len(ref) == 2: got = ref; break
        if not got: res[base]['no_link'] += 1; continue
        rel = lambda cells: (lambda p: (p[0] - o[0], p[1] - o[1]))(cen(cells, fw))
        do = sum(dist(rel(c['old'][s]), got[s]) if c['old'][s] else 12.0 for s in (R, L)); dn = sum(dist(rel(c['new'][s]), got[s]) for s in (R, L))
        res[base]['fixed' if dn < do - 1 else 'broken' if dn > do + 1 else 'neutral'] += 1
    return {k: dict(v) for k, v in res.items()}

def meanparts():
    return {NM[g]: round(sum(v for e in K.auto(g)['frames'].values() for v in e.get('conf_parts', {}).values()) / max(1, sum(len(e.get('conf_parts', {})) for e in K.auto(g)['frames'].values())), 4) for g in GAMES}

if __name__ == '__main__':
    dry = '--dry' in sys.argv
    before = meanparts(); out, ch = run(apply_=not dry)
    out['cross_game'] = xcheck(ch)
    if not dry: K._C.clear()
    out['mean_conf_parts'] = dict(before=before, after=meanparts() if not dry else before)
    out['changes'] = [dict((k, v) for k, v in c.items() if k not in ('old', 'new')) for c in ch]
    if not dry: json.dump(out, open(os.path.join(ROOT, 'data/lr_resplit.json'), 'w'), indent=1)
    json.dump(ch, open('/workspace/gskel/lr_changes.json', 'w'))
    print(json.dumps({k: v for k, v in out.items() if k != 'changes'}, indent=1))
