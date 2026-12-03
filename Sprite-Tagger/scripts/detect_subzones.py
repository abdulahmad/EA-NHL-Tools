#!/usr/bin/env python3
"""Sub-zone auto-detection (GEO-45 step 1): split the black colour zone into
right/left skate, right/left glove, stick tape and eye pixels (black, or helmet-dark 45 on Genesis/SNES, or brown 140 on PC).

Writes data/subzones_<game>.auto.json for 94g, 93g, 94s and 95pc (detections only; the approved data lives in
data/subzones_<game>.json and is written by the tagger). Frame pixels and tag files are only read.

How a frame is read (all from existing tags and data):
  1. class, direction and orientation tags (direction falls back to the census-matched frame in another game,
     mirrored when the match is mirrored). Direction gives the player's own right vector on screen:
     facing f = (sin a, -cos a) with N = up, right r = (-fy, fx). N -> screen right, S -> screen left,
     E -> down the screen, W -> up the screen.
  2. geometry: black connected components; skates touch the skate blade / pants / socks / ice shadow at the
     bottom; gloves are the (up to) two components nearest the torso; stick tape is the other black that touches
     the stick; eyes are 1-3 px of the platform eye indexes (black 34 / helmet-dark 45 on Genesis and SNES; brown 140 / black 0 on 95 PC) next to skin high in the sprite.
  3. animation sequences: consecutive frames of the same SPA direction slot are matched component to component
     (origin-aligned) and left/right is made consistent along the sequence by a 2-state Viterbi pass; where the
     sequence overrules a weak frame the frame is flagged.
  Confidence is 0-1; frames under REVIEW_BELOW are flagged and listed first in the review mode.
"""
import json, os, base64, math, collections, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
import sz_parts, stick_parts
import tags_final as TF
def J(p): return json.load(open(os.path.join(ROOT, p)))

GAMES = {'94g': dict(name='94G', blk=34, tr=0, base=1), '93g': dict(name='93G', blk=34, tr=0, base=1),
         '94s': dict(name='94S', blk=34, tr=0, base=1), '95pc': dict(name='95PC', blk=0, tr=255, base=0)}
ROLES = {'95pc': dict(blade={8, 28, 31, 17, 11, 30}, stick={136}, shadow={82, 88, 89, 99}, leg=set(range(177, 190)),
                      skin=set(range(128, 144)) - {136}),
         'gen': dict(blade={33}, stick={46}, shadow={47}, leg={35, 36, 37}, skin={38, 39})}
DIRV = {'N': (0, -1), 'NE': (1, -1), 'E': (1, 0), 'SE': (1, 1), 'S': (0, 1), 'SW': (-1, 1), 'W': (-1, 0), 'NW': (-1, -1)}
MIRROR = {'N': 'N', 'NE': 'NW', 'E': 'W', 'SE': 'SW', 'S': 'S', 'SW': 'SE', 'W': 'E', 'NW': 'NE'}
REVIEW_BELOW = 0.5
SUBS = ['skate_R', 'skate_L', 'skate_blade_R', 'skate_blade_L', 'glove_R', 'glove_L', 'stick_tape', 'eye_R', 'eye_L', 'hand_R', 'hand_L', 'face', 'mouth', 'stick_shaft', 'stick_blade', 'helmet', 'yoke_inner', 'yoke_outer', 'waist_stripe', 'arm_stripe_R', 'arm_stripe_L', 'pant_stripe_R', 'pant_stripe_L', 'sock_stripe_R', 'sock_stripe_L', 'catcher', 'blocker', 'mask', 'pad_R', 'pad_L']

def roles(g): return ROLES['95pc' if g == '95pc' else 'gen']

def right_vec(d):
    fx, fy = DIRV[d]; n = math.hypot(fx, fy)
    return (-fy / n, fx / n)

def comps(w, h, mask):
    seen = [False] * (w * h); out = []
    for s in range(w * h):
        if not mask[s] or seen[s]: continue
        st = [s]; seen[s] = True; c = []
        while st:
            i = st.pop(); c.append(i); x, y = i % w, i // w
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h:
                        j = yy * w + xx
                        if mask[j] and not seen[j]: seen[j] = True; st.append(j)
        out.append(c)
    return out

def neighbours(w, h, px, cells, own):
    n = collections.Counter()
    for i in cells:
        x, y = i % w, i // w
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                xx, yy = x + dx, y + dy
                if (dx or dy) and 0 <= xx < w and 0 <= yy < h:
                    n[px[yy * w + xx]] += 1
    return n

def two_means(pts, axis):
    """split pixel list in two along projection onto axis (1-D 2-means)."""
    pr = [p[0] * axis[0] + p[1] * axis[1] for p in pts]
    a, b = min(pr), max(pr)
    for _ in range(12):
        A = [i for i, v in enumerate(pr) if abs(v - a) <= abs(v - b)]; B = [i for i, v in enumerate(pr) if abs(v - a) > abs(v - b)]
        if not A or not B: break
        a = sum(pr[i] for i in A) / len(A); b = sum(pr[i] for i in B) / len(B)
    return A, B, abs(b - a)

# Goalie parts are found from their actual colour zones (not only black). Sources: palettes/goalie_pc_snes_map.json (95 PC: pads = 164,
# mask = 184-189, glove = 144-152 with 147-152 the glove-only shades) and docs/CONSISTENCY.md (SNES / Genesis index 33 = mask and pads on goalies).
GOALIE = {'95pc': dict(pad={164}, mask={184, 185, 186, 187, 188, 189}, glove={147, 148, 149, 150, 151, 152}),
          'gen': dict(pad={33}, mask={33}, glove=None)}   # gen: gloves are black, taken from the black components

def cand_comps(w, h, px, colours, y0, bh):
    m = [1 if v in colours else 0 for v in px]; out = []
    for c in comps(w, h, m):
        cx = sum(i % w for i in c) / len(c); cy = sum(i // w for i in c) / len(c)
        out.append(dict(cells=c, n=len(c), cx=cx, cy=cy, ry=(cy - y0) / bh, part=None, src='colour', skin=0, stick=0, shadow=0, leg=0, blade=0, dist=0))
    return out

def goalie_colour_parts(g, w, h, px, info, y0, bh, tr, direction):
    G = GOALIE['95pc' if g == '95pc' else 'gen']
    if g == '95pc':                                    # black on PC goalies is outline: only skates, eyes and tape come from black
        for c in info:
            if c['part'] == 'glove': c['part'] = None
        gl = cand_comps(w, h, px, G['glove'], y0, bh)
        for c in gl:
            if c['n'] >= 3: c['part'] = 'glove'; info.append(c)
    mk = [c for c in cand_comps(w, h, px, G['mask'], y0, bh) if c['ry'] < 0.4 and c['n'] >= 3]
    if mk:
        best = max(mk, key=lambda c: (c['n'], -c['cy'])); best['part'] = 'mask'; info.append(best)
    for c in cand_comps(w, h, px, G['pad'], y0, bh):
        if 0.3 <= c['ry'] < 0.9 and c['n'] >= 4 and not (c.get('part')): c['part'] = 'pad'; info.append(c)
    # a pad blob that is one component wide enough to be both pads is split along the lateral axis
    if direction in DIRV:
        r = right_vec(direction); P = [c for c in info if c['part'] == 'pad' and c.get('src') == 'colour']
        if len(P) == 1 and P[0]['n'] >= 10:
            pts = [(i % w, i // w) for i in P[0]['cells']]; A, B, sep = two_means(pts, r)
            if sep >= 3.0 and len(A) >= 3 and len(B) >= 3:
                info.remove(P[0])
                for idx in (A, B):
                    cells = [P[0]['cells'][i] for i in idx]; d = dict(P[0]); d.update(cells=cells, n=len(cells), cx=sum(i % w for i in cells) / len(cells), cy=sum(i // w for i in cells) / len(cells), split=True); info.append(d)


def blade_colour_parts(g, w, h, px, info, y0, bh, direction):
    """Blade / runner pixels from their actual colour (Genesis/SNES 33; PC 8, 11, 17, 28, 30, 31), not black.
    One contiguous region per foot. On goalies, 33 is also the mask and pads, so only components at the bottom
    of the skate (or touching a skate) are taken, and pixels already labelled mask or pad are left alone."""
    R = roles(g); used = set()
    for c in info:
        if c['part']: used.update(c['cells'])
    skates = [c for c in info if c['part'] == 'skate']
    skate_idx = set(i for c in skates for i in c['cells'])
    found = []
    for c in cand_comps(w, h, px, R['blade'], y0, bh):
        cells = [i for i in c['cells'] if i not in used]
        if len(cells) < 2: continue
        cx = sum(i % w for i in cells) / len(cells); cy = sum(i // w for i in cells) / len(cells); ry = (cy - y0) / bh
        touch = False
        for i in cells:
            x, y = i % w, i // w
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    xx, yy = x + dx, y + dy
                    if (dx or dy) and 0 <= xx < w and 0 <= yy < h and (yy * w + xx) in skate_idx:
                        touch = True; break
                if touch: break
            if touch: break
        if ry < 0.7 and not touch: continue
        d = dict(c); d.update(cells=cells, n=len(cells), cx=cx, cy=cy, ry=ry, part='blade', src='colour'); found.append(d)
    # split a single wide blob into two feet along the player's right vector
    if direction in DIRV and len(found) == 1 and found[0]['n'] >= 6:
        r = right_vec(direction); P = found[0]; pts = [(i % w, i // w) for i in P['cells']]
        A, B, sep = two_means(pts, r)
        if sep >= 3.0 and len(A) >= 2 and len(B) >= 2:
            found = []
            for idx in (A, B):
                cells = [P['cells'][i] for i in idx]
                d = dict(P); d.update(cells=cells, n=len(cells), cx=sum(i % w for i in cells) / len(cells), cy=sum(i // w for i in cells) / len(cells), split=True); found.append(d)
    info.extend(found)


# Eye pupils only — not every helmet/jersey index. Evidence in docs/CONSISTENCY.md (face-hole histogram + Abdul's 94G labels + 95 PC frame 61-64 + 94G #22):
#   94G/93G/94S: 34 (black) and 45 (helmet / jersey dark, the only helmet index that sits in the sockets). 43 and 44 are the cap.
#   95 PC: 140 (brown) and 0 (black). 140 is in the flesh ramp, so it is excluded from "skin" when looking for eyes.
# A 45/140 (or 34/0) pupil often shares a *corner* with a large helmet or hair component of the
# same index (94G #22: two 45 pupils, each with 7 skin neighbours). The 1-3 px 8-component rule
# misses those, so we also take unused eye-index pixels in the upper 40% of the body that have
# at least 5 skin 8-neighbours (a strict majority of the 8-neighbourhood).
EYE_COL = {'95pc': {140}, '94g': {45}, '93g': {45}, '94s': {45}}
EYE_BLK = {'95pc': {0}, '94g': {34}, '93g': {34}, '94s': {34}}

def eye_colour_parts(g, w, h, px, info, y0, bh, tr):
    """Pupils of the platform eye indexes, then reclassify a lone lower face-hole pixel as the mouth.

    Eyes are a pair on the same row (or within 1 row) in the upper part of the face hole,
    roughly symmetric about the face centre. A lone dark pixel below the eye row, centred
    under the midpoint, near the bottom of the hole, is the mouth — not an eye. Side-facing
    frames with one visible eye use row position in the hole. Mouth indexes are the same
    dark set as the pupils (Genesis/SNES 34 and 45; 95 PC 0 and 140); 37 is accepted as
    mouth-only when it sits in the hole with many skin neighbours.
    """
    R = roles(g); cols = EYE_COL.get(g, set())
    if not cols and g not in EYE_BLK: return
    # Revisit small black (34 / 0) components already tagged as eyes by the black-zone pass —
    # that pass cannot tell a mouth from a pupil (same index).
    preexisting = [c for c in info if c.get('part') == 'eye']
    for c in preexisting:
        c['part'] = None
    used = set()
    for c in info:
        if c['part']: used.update(c['cells'])
    # SNES 38 is yoke, not skin; roles() still lists 38 for gen — prefer game skin from sz_parts
    skin = set((sz_parts.COLOUR.get(g) or {}).get('skin') or (set(R['skin']) - cols))
    want = set(cols) | set(EYE_BLK.get(g, set()))
    mouth_only_idx = {37} if g != '95pc' else set()

    # face hole: topmost 8-connected skin cluster in the upper 40% of the body
    head_mask = [0] * (w * h)
    for i, v in enumerate(px):
        if v in skin and (i // w - y0) / bh < 0.40:
            head_mask[i] = 1
    clusters = comps(w, h, head_mask)
    hole = None  # (x0,x1,y0h,y1h,fcx,fcy,cells)
    if clusters:
        clusters.sort(key=lambda cells: (sum(i // w for i in cells) / len(cells), -len(cells)))
        cells = clusters[0]
        if len(cells) >= 2:
            xs = [i % w for i in cells]; ys = [i // w for i in cells]
            dilated = set(cells)
            for i in cells:
                x, y = i % w, i // w
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < w and 0 <= yy < h:
                            dilated.add(yy * w + xx)
            hole = (min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 2,
                    sum(xs) / len(xs), sum(ys) / len(ys), dilated)

    def skin8(i):
        x, y = i % w, i // w; sk = oth = 0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0: continue
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h:
                    v = px[yy * w + xx]
                    if v in skin: sk += 1
                    elif v != tr and v not in want: oth += 1
        return sk, oth

    raw = []  # candidate components
    for c in preexisting:
        cells = [i for i in c['cells'] if i not in used]
        if not cells: continue
        raw.append(dict(cells=cells, n=len(cells),
                        cx=sum(i % w for i in cells) / len(cells),
                        cy=sum(i // w for i in cells) / len(cells),
                        sk=c.get('skin', 1), mouth_only=False))
    # 1-3 px components of the non-black eye index (45 / 140)
    for c in cand_comps(w, h, px, cols, y0, bh):
        cells = [i for i in c['cells'] if i not in used]
        if not (1 <= len(cells) <= 3): continue
        cy = sum(i // w for i in cells) / len(cells)
        if (cy - y0) / bh >= 0.45: continue
        sk, oth = 0, 0
        for i in cells:
            s, o = skin8(i); sk += s; oth += o
        if sk >= 2 and sk >= oth:
            raw.append(dict(cells=cells, n=len(cells), cx=sum(i % w for i in cells) / len(cells),
                            cy=cy, sk=sk, mouth_only=False))
    # unused eye-index (and rare 37) pixels in the face hole, including those
    # corner-touching a large same-index helmet component
    seen = set(i for rec in raw for i in rec['cells'])
    if hole:
        hits = []
        for i, v in enumerate(px):
            if i in used or i in seen: continue
            if v not in want and v not in mouth_only_idx: continue
            if i not in hole[6]: continue
            if (i // w - y0) / bh >= 0.45: continue
            sk, oth = skin8(i)
            need = 5 if v in mouth_only_idx else 3
            if sk >= need:
                hits.append((i, v in mouth_only_idx, sk))
        if hits:
            mask = [0] * (w * h)
            meta = {}
            for i, mo, sk in hits:
                mask[i] = 1; meta[i] = (mo, sk)
            for cells in comps(w, h, mask):
                mo = all(meta[i][0] for i in cells)
                sk = max(meta[i][1] for i in cells)
                cx = sum(i % w for i in cells) / len(cells)
                cy = sum(i // w for i in cells) / len(cells)
                raw.append(dict(cells=list(cells), n=len(cells), cx=cx, cy=cy, sk=sk, mouth_only=mo))

    def emit(rec, part):
        used.update(rec['cells'])
        info.append(dict(cells=list(rec['cells']), n=rec['n'], cx=rec['cx'], cy=rec['cy'],
                         ry=(rec['cy'] - y0) / bh, part=part, src='colour',
                         skin=1, stick=0, shadow=0, leg=0, blade=0, dist=0))

    if not raw:
        return
    if not hole:
        for rec in raw:
            if not rec['mouth_only']:
                emit(rec, 'eye')
        return

    x0, x1, y0h, y1h, fcx, fcy, _dil = hole
    hh = max(1, y1h - y0h)
    eyes, mouth = [], None
    pair, pair_score = None, -99
    upper = [c for c in raw if (not c['mouth_only']) and c['cy'] <= y0h + 0.70 * hh]
    for i, a in enumerate(upper):
        for b in upper[i + 1:]:
            dx, dy = abs(a['cx'] - b['cx']), abs(a['cy'] - b['cy'])
            if dy > 1 or dx < 1 or dx > 5: continue
            mid = (a['cx'] + b['cx']) / 2
            score = 10 - 3 * dy - 3.0 * abs(mid - fcx) - 0.4 * abs(dx - 2)
            if a['cy'] <= y0h + 0.60 * hh and b['cy'] <= y0h + 0.60 * hh:
                score += 2
            if score > pair_score:
                pair_score, pair = score, (a, b)
    if pair and pair_score >= 4:
        eyes = [pair[0], pair[1]]
        mid = (pair[0]['cx'] + pair[1]['cx']) / 2
        ey = max(pair[0]['cy'], pair[1]['cy'])
        ms = []
        for c in raw:
            if c is pair[0] or c is pair[1]: continue
            if c['cy'] < ey + 2: continue
            if abs(c['cx'] - mid) > 1.5: continue
            ms.append((abs(c['cx'] - mid) + 0.2 * (y1h - c['cy']), c))
        if ms:
            ms.sort(key=lambda t: t[0]); mouth = ms[0][1]
    else:
        up = [c for c in raw if (not c['mouth_only']) and c['cy'] <= y0h + 0.55 * hh]
        up.sort(key=lambda c: (c['cy'], -c['sk'], -c['n']))
        if len(up) >= 2 and abs(up[0]['cy'] - up[1]['cy']) <= 1 and 1 <= abs(up[0]['cx'] - up[1]['cx']) <= 5:
            mid = (up[0]['cx'] + up[1]['cx']) / 2
            eyes = up[:2] if abs(mid - fcx) <= 3 else up[:1]
        else:
            eyes = up[:1]
        ey = max((c['cy'] for c in eyes), default=y0h)
        mx = (sum(c['cx'] for c in eyes) / len(eyes)) if eyes else fcx
        ms = []
        ids = set(id(c) for c in eyes)
        for c in raw:
            if id(c) in ids: continue
            if c['cy'] >= ey + 2 and abs(c['cx'] - mx) <= 1.5:
                ms.append((abs(c['cx'] - mx) + 0.2 * (y1h - c['cy']), c))
        if ms:
            ms.sort(key=lambda t: t[0]); mouth = ms[0][1]

    for rec in eyes:
        emit(rec, 'eye')
    if mouth:
        emit(mouth, 'mouth')



def analyse(g, w, h, px, direction, cls, fight=False):
    """Return dict: comps with part labels and sides, before the sequence pass."""
    R = roles(g); blk = GAMES[g]['blk']; tr = GAMES[g]['tr']
    body = [(i % w, i // w) for i, v in enumerate(px) if v != tr and v != blk and v not in R['stick'] and v not in R['shadow']]
    allp = [(i % w, i // w) for i, v in enumerate(px) if v != tr and v not in R['shadow']]
    if not body: return None
    y0 = min(p[1] for p in body); y1 = max(p[1] for p in body); bh = max(1, y1 - y0 + 1)
    band = [p for p in body if y0 + 0.2 * bh <= p[1] <= y0 + 0.6 * bh] or body
    tcx = sum(p[0] for p in band) / len(band); tcy = sum(p[1] for p in band) / len(band)
    mask = [1 if v == blk else 0 for v in px]
    cc = comps(w, h, mask); info = []
    for c in cc:
        nb = neighbours(w, h, px, c, blk)
        tot = sum(v for k, v in nb.items() if k != tr) or 1
        sh = lambda S: sum(v for k, v in nb.items() if k in S) / tot
        cx = sum(i % w for i in c) / len(c); cy = sum(i // w for i in c) / len(c)
        info.append(dict(cells=c, n=len(c), cx=cx, cy=cy, ry=(cy - y0) / bh, blade=sum(v for k, v in nb.items() if k in R['blade']),
                         shadow=sh(R['shadow']), leg=sh(R['leg']), skin=sh(R['skin']), stick=sh(R['stick']),
                         part=None, dist=math.hypot(cx - tcx, cy - tcy) / bh))
    # --- parts
    for c in info:
        if c['blade'] >= 1 or (c['ry'] > 0.78 and (c['shadow'] > 0.1 or c['leg'] > 0.2)) or (c['ry'] > 0.85 and c['n'] >= 4):
            c['part'] = 'skate'
    for c in info:
        if c['part'] is None and c['n'] <= 3 and c['skin'] >= 0.25 and c['ry'] < 0.4 and c['stick'] < 0.5:
            c['part'] = 'eye'
    rest = sorted([c for c in info if c['part'] is None], key=lambda c: c['dist'])
    tape_ok = g in ('94s', '95pc')
    gl = 0
    for c in rest:
        if gl < 2 and c['n'] >= 2 and c['dist'] < 0.75:
            c['part'] = 'glove'; gl += 1
        elif tape_ok and c['stick'] >= 0.3:
            c['part'] = 'tape'
        elif c['n'] >= 2:
            c['part'] = 'glove' if gl < 3 else None; gl += 1 if c['part'] else 0
    # --- split merged skate / glove components that are wide along the lateral axis
    if direction in DIRV:
        r = right_vec(direction)
        for part, minsep in (('skate', 3.0), ('glove', 3.0), ('pad', 3.0)):
            P = [c for c in info if c['part'] == part]
            if len(P) == 1 and P[0]['n'] >= 8:
                pts = [(i % w, i // w) for i in P[0]['cells']]
                A, B, sep = two_means(pts, r)
                if sep >= minsep and len(A) >= 3 and len(B) >= 3:
                    info.remove(P[0])
                    for part_idx in (A, B):
                        cells = [P[0]['cells'][i] for i in part_idx]
                        cx = sum(i % w for i in cells) / len(cells); cy = sum(i // w for i in cells) / len(cells)
                        d = dict(P[0]); d.update(cells=cells, n=len(cells), cx=cx, cy=cy, split=True); info.append(d)
    if cls == 'goalie': goalie_colour_parts(g, w, h, px, info, y0, bh, tr, direction)
    blade_colour_parts(g, w, h, px, info, y0, bh, direction)
    eye_colour_parts(g, w, h, px, info, y0, bh, tr)
    sz_parts.add_body_parts(sys.modules[__name__], g, w, h, px, info, y0, bh, tr, direction, cls, fight)
    return dict(comps=info, tcx=tcx, tcy=tcy, y0=y0, y1=y1, bh=bh)

# Hard constraints (Abdul, GEO-45): one contiguous region per part (per side for sided parts).
# Stick may be several components where hands cross it; they are stored as one sub-zone.
# Connectivity is 8-neighbour: sprite outlines, boots and the stick are drawn with 1-px diagonal strokes that 4-connectivity would cut into
# separate pieces, and the sprites have no thin gaps between different parts that 8-connectivity would wrongly bridge (a pad touching a
# glove is told apart by colour or by the lateral split, not by connectivity).
LIMIT = {'skate': 1, 'glove': 1, 'pad': 1, 'mask': 1, 'tape': 1, 'eye': 1, 'blade': 1,
         'hand': 1, 'arm_stripe': 1, 'sock_stripe': 1, 'pant_stripe': 1,
         'helmet': 1, 'face': 1, 'mouth': 1, 'waist': 1, 'yoke_inner': 1, 'yoke_outer': 1,
         'stick': 8}
PER_SIDE = ('skate', 'glove', 'pad', 'blade', 'eye', 'hand', 'arm_stripe', 'sock_stripe', 'pant_stripe')

def sides(a, direction):
    """assign R / L inside each pair (skate, glove, eye) by the lateral projection onto the player's right vector."""
    conf = {}
    if direction not in DIRV:
        for part in PER_SIDE:
            for c in a['comps']:
                if c['part'] == part: c['side'] = 'R' if c['cx'] < a['tcx'] else 'L'
            conf[part] = 0.35
        return conf
    r = right_vec(direction)
    proj = lambda c: (c['cx'] - a['tcx']) * r[0] + (c['cy'] - a['tcy']) * r[1]
    for part in PER_SIDE:
        P = sorted([c for c in a['comps'] if c['part'] == part], key=proj)
        if not P: continue
        if len(P) == 1:
            c = P[0]; p = proj(c); c['side'] = 'R' if p >= 0 else 'L'
            conf[part] = min(0.7, 0.35 + 0.1 * abs(p)); continue
        lo, hi = P[0], P[-1]
        for c in P: c['side'] = 'R' if proj(c) >= (proj(lo) + proj(hi)) / 2 else 'L'
        # ensure both sides used
        if all(c['side'] == 'R' for c in P): lo['side'] = 'L'
        if all(c['side'] == 'L' for c in P): hi['side'] = 'R'
        sep = proj(hi) - proj(lo)
        conf[part] = min(0.95, 0.45 + 0.12 * sep) if len(P) == 2 else min(0.8, 0.3 + 0.12 * sep)
    return conf


def enforce(a, w, h):
    """whole components only: keep the best component per part (and side), leave the rest unassigned and report them."""
    dropped = []
    for c in a['comps']:                      # a component must itself be one 8-connected piece (splits can leave a stray pixel)
        if not c['part']: continue
        m = [0] * (w * h)
        for i in c['cells']: m[i] = 1
        pieces = comps(w, h, m)
        if len(pieces) > 1:
            pieces.sort(key=len, reverse=True)
            for extra in pieces[1:]:
                a['comps'].append(dict(c, cells=extra, n=len(extra), part=None, src='piece'))
            c['cells'] = pieces[0]; c['n'] = len(pieces[0])
            for extra in pieces[1:]: dropped.append((c['part'], len(extra), 'detached piece'))
    groups = collections.defaultdict(list)
    for c in a['comps']:
        if c['part']: groups[(c['part'], c.get('side') if c['part'] in PER_SIDE else None)].append(c)
    for (part, side), cs in groups.items():
        keep = LIMIT[part]
        if len(cs) > keep:
            cs.sort(key=lambda c: c['n'], reverse=True)
            for c in cs[keep:]:
                dropped.append((part, c['n'], 'second component')); c['part'] = None
    a['dropped'] = dropped
    return dropped

def runs_of(cells):
    cells = sorted(cells); out = []
    for i in cells:
        if out and out[-1][0] + out[-1][1] == i: out[-1][1] += 1
        else: out.append([i, 1])
    return out

def resolve_direction(g, f, tags, fm):
    """direction value, source factor, how. Abdul's direction tag is final (tags_final.py); a frame without one takes the value stored
    in the file (auto: table / model / ambiguous), else the best census partner, a partner Abdul tagged himself beating an auto one."""
    d = tags['frames'][f].get('direction') or {}
    if d.get('value') in DIRV:
        return d['value'], 1.0, 'tag' + ('+reviewed' if TF.is_human(d) else '')
    name = GAMES[g]['name']
    best = None
    for other, tab in fm.get(name, {}).items():
        m = tab.get(f)
        if not m: continue
        og = other.lower()
        ot = TAGS.get(og)
        if not ot: continue
        if TF.rejected(name, int(f), other, int(m[0])): continue
        dd = (ot['frames'].get(str(m[0])) or {}).get('direction') or {}
        if dd.get('value') in DIRV:
            key = (TF.is_human(dd), m[1])
            if best is None or key > best[3]:
                v = MIRROR[dd['value']] if m[2] else dd['value']
                best = (v, m[1], 'census match %s #%s%s%s' % (other, m[0], ' (mirrored)' if m[2] else '', ', Abdul tag' if key[0] else ''), key)
    if best: return best[0], 0.8 * min(1, best[1] + 0.05), best[2]
    return None, 0.5, 'no direction'

TAGS = {}
def detect_game(g):
    tags = J('data/%s.tags.json' % g); frames = J('frames/%s.frames.json' % g); TAGS[g] = tags
    fm = J('data/frame_matches.json')['games']
    for o in GAMES:
        if o not in TAGS: TAGS[o] = J('data/%s.tags.json' % o)
    fights = sz_parts.load_fight_frames(g, fm, J, GAMES)
    out = {}; an = {}
    for f, tg in tags['frames'].items():
        cls = (tg.get('class') or {}).get('value')
        if cls not in ('player', 'goalie') or f not in frames['frames']: continue
        fr = frames['frames'][f]; w, h = fr['w'], fr['h']; px = list(base64.b64decode(fr['b64']))
        d, dsrc, how = resolve_direction(g, f, tags, fm)
        orient = (tg.get('orientation') or {}).get('value')
        a = analyse(g, w, h, px, d, cls, fight=(cls == 'player' and f in fights))
        if not a or not any(c['part'] for c in a['comps']):
            out[f] = dict(status='auto', conf=0.0, flags=['no black pixels found'], px={}, dir=d, why='no black component'); continue
        pc = sides(a, d); enforce(a, w, h)
        an[f] = dict(g=g, a=a, d=d, w=w, h=h, pc=pc, dsrc=dsrc, how=how, orient=orient, cls=cls)
    return tags, frames, out, an

def sequence_pass(g, an):
    anims = J('data/anims_%s.json' % g)['anims']
    org = J('data/origins_%s.json' % g)['origin']
    def pos(f, c):
        ox, oy = org.get(f, [0, 0]); return (c['cx'] - ox, c['cy'] - oy)
    votes = collections.defaultdict(lambda: [0.0, 0.0])   # f, part -> [keep, flip]
    nbrs = collections.defaultdict(lambda: [0, 0])        # agree, disagree
    nchains = 0
    for A in anims:
        for dk, dd in A['dirs'].items():
            seq = []
            for f in dd['f']:
                f = str(f)
                if f in an and (not seq or seq[-1] != f): seq.append(f)
            if len(seq) < 2: continue
            for part in ('skate', 'glove', 'pad', 'blade', 'eye', 'hand', 'arm_stripe', 'sock_stripe', 'pant_stripe'):
                ch = []
                for f in seq:
                    P = {c['side']: c for c in an[f]['a']['comps'] if c['part'] == part and c.get('side')}
                    if 'R' in P and 'L' in P: ch.append((f, P))
                if len(ch) < 2: continue
                # link margins
                m = []
                for (f1, P1), (f2, P2) in zip(ch, ch[1:]):
                    d = lambda a, b: math.hypot(pos(f1, a)[0] - pos(f2, b)[0], pos(f1, a)[1] - pos(f2, b)[1])
                    same = d(P1['R'], P2['R']) + d(P1['L'], P2['L']); swap = d(P1['R'], P2['L']) + d(P1['L'], P2['R'])
                    m.append(swap - same)
                # Viterbi over flip states
                INF = 1e9; cost = [[0.0, an[ch[0][0]]['pc'][part]]]; back = []
                for k in range(1, len(ch)):
                    c_own = an[ch[k][0]]['pc'][part]; row = [INF, INF]; bk = [0, 0]
                    for s in (0, 1):
                        for sp in (0, 1):
                            consistent = ((s ^ sp) == (1 if m[k - 1] < 0 else 0))
                            pen = 0 if consistent else min(abs(m[k - 1]), 4) / 4 * 0.9 + 0.1
                            v = cost[-1][sp] + pen + (c_own if s else 0)
                            if v < row[s]: row[s] = v; bk[s] = sp
                    cost.append(row); back.append(bk)
                s = 0 if cost[-1][0] <= cost[-1][1] else 1; path = [s]
                for bk in reversed(back): s = bk[s]; path.append(s)
                path.reverse(); nchains += 1
                for (f, _), st in zip(ch, path):
                    votes[(f, part)][1 if st else 0] += 1
                for k in range(len(ch) - 1):
                    agree = ((path[k] ^ path[k + 1]) == (1 if m[k] < 0 else 0))
                    for f in (ch[k][0], ch[k + 1][0]): nbrs[(f, part)][0 if agree else 1] += 1
    flips = 0; overruled = 0
    for (f, part), (keep, flip) in votes.items():
        e = an[f]; c = e['pc'][part]
        e.setdefault('seq', {})[part] = dict(keep=keep, flip=flip)
        if flip > keep:
            if c < 0.85:
                for cc in e['a']['comps']:
                    if cc['part'] == part: cc['side'] = 'L' if cc['side'] == 'R' else 'R'
                e['pc'][part] = min(0.85, 0.45 + 0.05 * (flip - keep)); e['seq'][part]['applied'] = True; flips += 1
            else:
                e['pc'][part] = c * 0.75; e['seq'][part]['disagree'] = True; overruled += 1
        elif keep + flip:
            e['pc'][part] = min(0.97, e['pc'][part] + 0.1 * keep / (keep + flip))
    return dict(chains=nchains, flipped=flips, disagree=overruled)

def finalise(g, tags, an, out):
    for f, e in an.items():
        a = e['a']; flags = []; conf = 1.0; P = collections.defaultdict(list)
        for c in a['comps']:
            if c['part']: P[c['part']].append(c)
        for part, want in (('skate', 2), ('blade', 2), ('glove', 2)) + ((('pad', 2), ('mask', 1)) if e['cls'] == 'goalie' else ()):
            if part in e['pc']: conf = min(conf, e['pc'][part])
            if len(P[part]) != want:
                conf *= 0.9 if part == 'skate' else 0.93 if part in ('glove', 'pad') else 0.95
                flags.append('%d %s component(s), expected %d' % (len(P[part]), part, want))
        conf *= e['dsrc']
        if e['d'] is None: flags.append('no direction: left/right guessed from the screen')
        elif e['dsrc'] < 1: flags.append('direction from ' + e['how'])
        conf *= {'upright': 1.0, 'in_between': 0.92, None: 0.85}.get(e['orient'], 0.6)
        if e['orient'] in ('face_up', 'face_down'): flags.append('lying pose (%s): left/right of skates, gloves and pads is less certain' % e['orient'])
        if e['cls'] == 'goalie':
            conf *= 0.92
            if P['glove']: flags.append('catching glove assumed on the left hand (left-catching goalie)')
        for part, s in (e.get('seq') or {}).items():
            if s.get('applied'): flags.append('%s left/right set by the animation sequence (%d vs %d votes)' % (part, s['flip'], s['keep']))
            if s.get('disagree'): flags.append('%s left/right disagrees with the animation sequence' % part)
        if P['eye'] and e['d'] in ('N', 'NE', 'NW'): flags.append('eye pixels on a back-facing frame'); conf *= 0.85
        sep_note = []
        pxm = collections.defaultdict(list)
        SIDED = set(PER_SIDE)
        def sub_of(p, side, cls):
            side = side or 'R'
            if p == 'blade': return 'skate_blade_' + side
            if p == 'glove' and cls == 'goalie':
                return 'catcher' if side == 'L' else 'blocker'
            if p == 'tape': return 'stick_tape'
            if p == 'waist': return 'waist_stripe'
            if p in SIDED: return p + '_' + side
            return p
        for c in a['comps']:
            p = c['part']
            if not p: continue
            pxm[sub_of(p, c.get('side'), e['cls'])] += c['cells']
        for part, n, why in a.get('dropped', []): flags.append('%s: %s of %d px left unassigned (one contiguous region per part)' % (part, why, n)); conf *= 0.95
        unassigned = sum(c['n'] for c in a['comps'] if not c['part'] and c.get('src') != 'colour' and not (e['cls'] == 'goalie' and e['g'] == '95pc'))
        if unassigned: flags.append('%d black px left unassigned' % unassigned); conf *= 0.9
        family = {}
        for sub in pxm:
            base = sub
            for suf in ('_R', '_L'):
                if sub.endswith(suf):
                    base = sub[:-2]; break
            if base == 'skate_blade': base = 'blade'
            if base == 'stick_tape': base = 'tape'
            if base == 'waist_stripe': base = 'waist'
            family[sub] = base
        cp = {sub: float(e['pc'].get(family[sub], 0.70)) for sub in pxm}
        pre = list(cp.values())
        up, down = sz_parts.spatial_boost(pxm, e['w'], cp)
        e['boost'] = (up, down, pre, list(cp.values()))
        if cp:
            conf = min(conf, min(cp.values()) + 0.15)
        if pxm.get('stick'):                                    # whole stick -> shaft + blade (scripts/stick_parts.py); tape stays its own sub-zone
            r = stick_parts.split(pxm['stick'], pxm.get('stick_tape', []), [i for k in stick_parts.HANDS for i in pxm.get(k, [])], e['w'], g in ('94s', '95pc'))
            sc = cp.pop('stick', 0.7); whole = pxm.pop('stick')
            if r and r[0] and r[1]: pxm['stick_shaft'], pxm['stick_blade'] = r[0], r[1]; cp['stick_shaft'] = sc; cp['stick_blade'] = round(sc * 0.95, 3)
            else:
                pxm['stick_shaft'] = whole; cp['stick_shaft'] = sc                    # no hands / tape to anchor a blade: all shaft, flagged
                flags.append('stick: blade could not be separated from the shaft (no hand or tape to anchor it)')
        out[f] = dict(status='auto', conf=round(max(0.0, min(1.0, conf)), 3), flags=flags, dir=e['d'], dir_how=e['how'],
                      px={k: runs_of(v) for k, v in sorted(pxm.items())},
                      conf_parts={k: round(v, 3) for k, v in sorted(cp.items())},
                      left_over=runs_of([i for c in a['comps'] if not c['part'] and c.get('src') != 'colour' for i in c['cells']]))
    return out

def main():
    only = sys.argv[1:] or list(GAMES)
    stats = {}
    for g in only:
        tags, frames, out, an = detect_game(g)
        seqstat = sequence_pass(g, an)
        out = finalise(g, tags, an, out)
        cnt = collections.Counter(); px = collections.Counter(); low = 0
        boost_up = boost_down = 0; pre_sum = post_sum = ncp = 0
        for f, e in out.items():
            if e['conf'] < REVIEW_BELOW: low += 1
            for s, r in e['px'].items(): cnt[s] += 1; px[s] += sum(x[1] for x in r)
        for f, ev in an.items():
            b = ev.get('boost')
            if not b: continue
            up, down, pre, post = b
            boost_up += up; boost_down += down
            pre_sum += sum(pre); post_sum += sum(post); ncp += len(pre)
        order = sorted(out, key=lambda f: (out[f]['conf'], int(f)))
        doc = dict(format='nhl-sprite-subzones-auto', version=2, game=GAMES[g]['name'], frame_base=GAMES[g]['base'],
                   schema='subzones_schema.json', step=1, parent='black', goalie_parts=True, new_parts=True,
                   about='Auto-detected black-zone sub-zones. Detections only: approved data is in subzones_%s.json. Runs are [start,len] over the row-major frame bitmap. Left/right is the player\'s own. conf is 0-1; frames under review_below are flagged. Frame pixels and tags are never changed.' % g,
                   detector='scripts/detect_subzones.py', review_below=REVIEW_BELOW, review_order=order, frames=out)
        p = os.path.join(ROOT, 'data', 'subzones_%s.auto.json' % g)
        with open(p, 'w') as fh: json.dump(doc, fh, separators=(',', ':'))
        stats[g] = dict(frames=len(out), flagged=low, frames_with=dict(cnt), pixels=dict(px), sequence=seqstat,
                        spatial=dict(boosted=boost_up, lowered=boost_down,
                                     mean_conf_parts_before=round(pre_sum / ncp, 4) if ncp else None,
                                     mean_conf_parts_after=round(post_sum / ncp, 4) if ncp else None))
        print(g, json.dumps(stats[g]))
    return stats

if __name__ == '__main__': main()
