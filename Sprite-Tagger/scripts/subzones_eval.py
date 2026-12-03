#!/usr/bin/env python3
"""Accuracy checks for the sub-zone auto-detection (GEO-45 step 1) -> data/subzones_stats.json.

1. Abdul's own labels: the Colour Zones labels in data/94g.zones.json for zone 34 (left/right glove, left/right skate,
   left/right eye; frames 37 and 349, state approved) are compared pixel by pixel with the detections.
2. Cross-platform agreement: for census-matched frame pairs (score >= 0.8, not mirrored) in different games, the
   vector from the left to the right skate (and glove) should point the same way. Disagreement means one side is wrong.
3. Counts per sub-zone, confidence bands and flagged frames.
Read-only for frames, tags and zones."""
import json, os, base64, collections, math, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def J(p): return json.load(open(os.path.join(ROOT, p)))
GAMES = ['94g', '93g', '94s', '95pc']
NAME = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95PC'}

def centroids(g, frames, det):
    fr = frames[g]['frames']
    out = {}
    for f, e in det[g]['frames'].items():
        w = fr[f]['w']; c = {}
        for sub, runs in e['px'].items():
            cells = [i for s, n in runs for i in range(s, s + n)]
            c[sub] = (sum(i % w for i in cells) / len(cells), sum(i // w for i in cells) / len(cells))
        out[f] = c
    return out

def main():
    det = {g: J('data/subzones_%s.auto.json' % g) for g in GAMES}
    frames = {g: J('frames/%s.frames.json' % g) for g in GAMES}
    stats = {'bands': {}, 'per_sub': {}, 'ground_truth': {}, 'cross_platform': {}}
    # ---- counts and bands
    for g in GAMES:
        d = det[g]; rb = d['review_below']
        confs = [e['conf'] for e in d['frames'].values()]
        cnt = collections.Counter(); px = collections.Counter()
        for e in d['frames'].values():
            for s, r in e['px'].items(): cnt[s] += 1; px[s] += sum(x[1] for x in r)
        stats['bands'][NAME[g]] = dict(frames=len(confs), review_first=sum(c < 0.5 for c in confs),
                                       check=sum(0.5 <= c < 0.7 for c in confs), likely=sum(c >= 0.7 for c in confs),
                                       flagged_below=rb, no_black=sum(1 for e in d['frames'].values() if not e['px']))
        stats['per_sub'][NAME[g]] = {s: dict(frames=cnt[s], pixels=px[s]) for s in sorted(cnt)}
    # ---- hard constraints: independent re-check of the stored regions (8-connected pieces per sub-zone and frame)
    sch = J('data/subzones_schema.json')['subs']; viol = {}; cviol = 0
    for g in GAMES:
        w_of = {f: v['w'] for f, v in frames[g]['frames'].items()}; tg = J('data/%s.tags.json' % g)['frames']
        per = collections.Counter(); regions = collections.Counter()
        for f, e in det[g]['frames'].items():
            w = w_of[f]; cls = (tg.get(f, {}).get('class') or {}).get('value')
            for sub, runs in e['px'].items():
                cells = set(i for s, n in runs for i in range(s, s + n)); seen = set(); k = 0
                for s0 in cells:
                    if s0 in seen: continue
                    k += 1; st = [s0]; seen.add(s0)
                    while st:
                        i = st.pop(); x, y = i % w, i // w
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                xx = x + dx
                                if 0 <= xx < w:
                                    j = (y + dy) * w + xx
                                    if j in cells and j not in seen: seen.add(j); st.append(j)
                regions[sub] += 1
                if k > (8 if sub in ('stick', 'stick_shaft', 'stick_blade') else 1): per[sub] += 1
                if cls not in (sch[sub].get('for') or [cls]): cviol += 1
        viol[NAME[g]] = dict(frames_checked=len(det[g]['frames']), regions_checked=sum(regions.values()), violations_per_part={s: per.get(s, 0) for s in sch}, total=sum(per.values()))
    stats['constraints'] = dict(rule='one 8-connected region per sub-zone and frame (stick may be split by hands); player/goalie parts on the right class', per_game=viol, wrong_class_parts=cviol,
                                total_violations=sum(v['total'] for v in viol.values()) + cviol)
    # ---- goalie frames only
    stats['goalies'] = {}
    for g in GAMES:
        tg = J('data/%s.tags.json' % g)['frames']; cnt = collections.Counter(); px = collections.Counter(); n = 0; confs = []; flagged = unas = nopart = 0
        for f, e in det[g]['frames'].items():
            if (tg.get(f, {}).get('class') or {}).get('value') != 'goalie': continue
            n += 1; confs.append(e['conf']); flagged += bool(e.get('flags')); unas += any('unassigned' in x or 'left over' in x or 'left_over' in x for x in e.get('flags', [])); nopart += not any(s in e['px'] for s in ('mask','pad_R','pad_L','catcher','blocker'))
            for s, r in e['px'].items(): cnt[s] += 1; px[s] += sum(x[1] for x in r)
        stats['goalies'][NAME[g]] = dict(frames=n, review_first=sum(c < 0.5 for c in confs), check=sum(0.5 <= c < 0.7 for c in confs),
                                         likely=sum(c >= 0.7 for c in confs), flagged_frames=flagged, frames_with_unassigned_pixels=unas, frames_without_any_goalie_part=nopart, per_sub={s: dict(frames=cnt[s], pixels=px[s]) for s in sorted(cnt)})
    # ---- Abdul's labels
    z = J('data/94g.zones.json')['labels']; M = {'s1': 'glove_L', 's2': 'glove_R', 's3': 'skate_L', 's4': 'skate_R', 's5': 'eye', 's6': 'eye'}
    tot = hit = 0; per = {}
    for f in ('37', '349'):
        gt = {}
        for k, v in z.get(f, {}).items():
            if k.startswith('34/') and v.get('state') == 'approved':
                for s, n in v['runs']:
                    for i in range(s, s + n): gt[i] = M[k[3:]]
        dd = {}
        for sub, runs in det['94g']['frames'][f]['px'].items():
            for s, n in runs:
                for i in range(s, s + n): dd[i] = sub
        h = sum(1 for i, v in gt.items() if dd.get(i) == v or (v == 'eye' and dd.get(i) in ('eye_R', 'eye_L', 'eye')))
        per[f] = dict(labelled_px=len(gt), correct=h, conf=det['94g']['frames'][f]['conf']); tot += len(gt); hit += h
    stats['ground_truth'] = dict(source='Abdul\'s approved Colour Zones labels on 94G zone 34', frames=per, labelled_px=tot, correct=hit,
                                 pixel_accuracy=round(hit / tot, 3) if tot else None)
    # ---- cross-platform agreement
    cen = {g: centroids(g, frames, det) for g in GAMES}
    fm = J('data/frame_matches.json')['games']
    res = {}
    for part, RID, LID in (('skate', 'skate_R', 'skate_L'), ('glove', 'glove_R', 'glove_L'), ('pad', 'pad_R', 'pad_L'), ('blade', 'skate_blade_R', 'skate_blade_L'), ('goalie_hands', 'blocker', 'catcher')):
        agree = dis = 0; by_conf = collections.defaultdict(lambda: [0, 0])
        seen = set()
        for a in GAMES:
            for b in GAMES:
                if a >= b: continue
                for f, m in fm[NAME[a]].get(NAME[b], {}).items():
                    fb, sc, mir = str(m[0]), m[1], m[2]
                    if mir or sc < 0.8 or f not in cen[a] or fb not in cen[b]: continue
                    ca, cb = cen[a][f], cen[b][fb]
                    if not all(k in ca and k in cb for k in (RID, LID)): continue
                    va = (ca[RID][0] - ca[LID][0], ca[RID][1] - ca[LID][1])
                    vb = (cb[RID][0] - cb[LID][0], cb[RID][1] - cb[LID][1])
                    dot = va[0] * vb[0] + va[1] * vb[1]
                    if abs(dot) < 1e-6: continue
                    ok = dot > 0
                    c = min(det[a]['frames'][f]['conf'], det[b]['frames'][fb]['conf'])
                    band = 'conf>=0.7' if c >= 0.7 else ('0.5-0.7' if c >= 0.5 else '<0.5')
                    by_conf[band][0 if ok else 1] += 1
                    agree += ok; dis += (not ok)
        res[part] = dict(pairs=agree + dis, agree=agree, disagree=dis, agreement=round(agree / max(1, agree + dis), 3),
                         by_confidence={k: dict(pairs=v[0] + v[1], agreement=round(v[0] / max(1, v[0] + v[1]), 3)) for k, v in sorted(by_conf.items())})
    stats['cross_platform'] = res
    p = os.path.join(ROOT, 'data', 'subzones_stats.json')
    json.dump(stats, open(p, 'w'), indent=1)
    print(json.dumps(stats, indent=1))

if __name__ == '__main__': main()
