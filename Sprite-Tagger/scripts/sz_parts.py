"""Body-part colour detection for GEO-45 (eyes L/R, hands, face, stick, helmet, stripes, yoke).
Imported by detect_subzones.py. Frame pixels are only read."""
import math

# SNES 40/41/42 and 38/45 yoke (Abdul t1676u/t1677u/t1679u).
# PC from zones/pc95.json and the arm-stripe remap 148→41, 151→42, 154→40.
# Genesis has a unique yoke (42) and cap (43/44); it has no unique stripe indexes.
# SNES skin is 39 only (38 is inner yoke). Genesis skin is 38 and 39.
COLOUR = {
    '95pc': dict(
        stick={136},
        skin=set(range(128, 144)) - {136, 140},
        helmet={190, 191},
        helmet_unique=True,
        yoke_inner={163}, yoke_outer={162, 161, 159},
        arm=set(range(147, 156)),
        waist=set(range(168, 177)) - {170},
        sock=set(range(184, 190)),
        pant={179},
    ),
    '94s': dict(stick={46}, skin={39}, helmet={43, 44}, helmet_unique=False,
                yoke_inner={38}, yoke_outer={45},
                arm={40, 41, 42}, waist={40, 41, 42}, sock={40, 42}, pant={40, 42}),
    '94g': dict(stick={46}, skin={38, 39}, helmet={43, 44}, helmet_unique=False,
                yoke_inner={42}, yoke_outer={42},
                arm=set(), waist=set(), sock=set(), pant=set()),
    '93g': dict(stick={46}, skin={38, 39}, helmet={43, 44}, helmet_unique=False,
                yoke_inner={42}, yoke_outer={42},
                arm=set(), waist=set(), sock=set(), pant=set()),
}


def load_fight_frames(g, fm, J, GAMES):
    """Frames in a *fight* animation, plus census-matched frames in this game.
    95 PC anims are unnamed PCSPA@offset, so they only arrive via matches from 94G/93G."""
    fights = {}
    for gg in GAMES:
        s = set()
        try:
            anims = J('data/anims_%s.json' % gg)
        except Exception:
            fights[gg] = s
            continue
        # 94G/93G store SPFfight as a start/end range in `spf`; SPA-style
        # entries live in `anims` with per-direction frame lists.
        for A in (anims.get('anims') or []) + (anims.get('spf') or []):
            if 'fight' not in (A.get('name') or '').lower():
                continue
            if A.get('dirs'):
                for dd in A['dirs'].values():
                    for f in (dd.get('f') or []):
                        s.add(str(f))
            if A.get('start') is not None and A.get('end') is not None:
                for f in range(int(A['start']), int(A['end']) + 1):
                    s.add(str(f))
        fights[gg] = s
    out = set(fights.get(g, ()))
    name = GAMES[g]['name']
    for src, frames in fights.items():
        if src == g or not frames:
            continue
        src_name = GAMES[src]['name']
        tab = (fm.get(src_name) or {}).get(name) or {}
        for f in frames:
            m = tab.get(f)
            if m:
                out.add(str(m[0]))
        tab2 = (fm.get(name) or {}).get(src_name) or {}
        for dst, m in tab2.items():
            if str(m[0]) in frames:
                out.add(str(dst))
    return out


def used_cells(info):
    s = set()
    for c in info:
        if c.get('part'):
            s.update(c['cells'])
    return s


def add_comp(info, cells, part, w, y0, bh, src='colour', **kw):
    if not cells:
        return
    cx = sum(i % w for i in cells) / len(cells)
    cy = sum(i // w for i in cells) / len(cells)
    d = dict(cells=list(cells), n=len(cells), cx=cx, cy=cy, ry=(cy - y0) / bh,
             part=part, src=src, skin=0, stick=0, shadow=0, leg=0, blade=0, dist=0)
    d.update(kw)
    info.append(d)


def add_body_parts(D, g, w, h, px, info, y0, bh, tr, direction, cls, fight):
    """Label helmet, face, hands, stick, yoke, waist, and L/R stripes. Skips already-labelled pixels."""
    C = COLOUR.get(g) or COLOUR['94g']
    used = used_cells(info)

    def take(colours, pred=None, extra_mask=None):
        if not colours:
            return []
        mask = [0] * (w * h)
        for i, v in enumerate(px):
            if v in colours and i not in used and (extra_mask is None or extra_mask[i]):
                mask[i] = 1
        out = []
        for cells in D.comps(w, h, mask):
            cy = sum(i // w for i in cells) / len(cells)
            cx = sum(i % w for i in cells) / len(cells)
            ry = (cy - y0) / max(1, bh)
            rec = dict(cells=cells, n=len(cells), cx=cx, cy=cy, ry=ry)
            if pred is None or pred(rec):
                out.append(rec)
        return out

    def claim(rec, part):
        used.update(rec['cells'])
        add_comp(info, rec['cells'], part, w, y0, bh)

    # --- helmet: cap at the top of the head, above the face/collar.
    # PC 190/191 are unique. Genesis/SNES 43/44 also paint the jersey, so never take
    # pixels at or below the collar, or out on the arms.
    eyes = [c for c in info if c.get('part') == 'eye']
    mouths = [c for c in info if c.get('part') == 'mouth']
    # topmost skin cluster in the upper 40% — the face hole, used as the collar anchor
    head_mask = [0] * (w * h)
    for i, v in enumerate(px):
        if v in C['skin'] and (i // w - y0) / max(1, bh) < 0.40:
            head_mask[i] = 1
    face_cluster = None
    clusters = D.comps(w, h, head_mask)
    if clusters:
        clusters.sort(key=lambda cells: (sum(i // w for i in cells) / len(cells), -len(cells)))
        if len(clusters[0]) >= 2:
            face_cluster = clusters[0]

    collar_y = None  # last row that may be the cap; jersey starts below
    hx0 = hx1 = None
    xs, ys = [], []
    for c in eyes + mouths:
        for i in c['cells']:
            xs.append(i % w); ys.append(i // w)
    if face_cluster:
        xs += [i % w for i in face_cluster]
        ys += [i // w for i in face_cluster]
    if ys:
        # cut at the top of the face hole / eyes so the cap stays *above* the face/collar
        face_top = min(i // w for i in face_cluster) if face_cluster else None
        eye_top = int(min(c['cy'] for c in eyes)) if eyes else None
        tops = [v for v in (face_top, eye_top) if v is not None]
        collar_y = min(tops) if tops else int(min(ys))
        hx0, hx1 = min(xs) - 3, max(xs) + 3

    if C['helmet']:
        top = [0] * (w * h)
        if C.get('helmet_unique'):
            cut = collar_y if collar_y is not None else (y0 + 0.45 * bh)
        else:
            # strictly above the face/collar when we have one; tighter cap otherwise
            cut = (collar_y - 1) if collar_y is not None else (y0 + 0.16 * bh)
        for i, v in enumerate(px):
            if v not in C['helmet'] or i in used:
                continue
            y = i // w; x = i % w
            if y > cut:
                continue
            if hx0 is not None and not (hx0 <= x <= hx1):
                continue
            top[i] = 1
        hel = []
        for cells in D.comps(w, h, top):
            if len(cells) < 3:
                continue
            cy = sum(i // w for i in cells) / len(cells)
            cx = sum(i % w for i in cells) / len(cells)
            ry = (cy - y0) / max(1, bh)
            if C.get('helmet_unique') or ry < 0.28 or collar_y is not None:
                # no-anchor Genesis/SNES: only a cap that starts at the top of the body
                if collar_y is None and not C.get('helmet_unique'):
                    if min(i // w for i in cells) > y0 + 3:
                        continue
                hel.append(dict(cells=cells, n=len(cells), cx=cx, cy=cy, ry=ry))
        if hel:
            hel.sort(key=lambda c: (c['ry'], -c['n']))
            if cls == 'goalie':
                # goalies wear a mask, not a helmet: the mask is the whole head, one contiguous region
                mk = [c for c in info if c.get('part') == 'mask']
                if not mk:
                    claim(hel[0], 'mask')
                else:
                    near = set()
                    for i in mk[0]['cells']:
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                near.add(i + dy * w + dx)
                    if near & set(hel[0]['cells']):                 # touches the mask: part of the same head
                        used.update(hel[0]['cells']); mk[0]['cells'] = list(mk[0]['cells']) + list(hel[0]['cells']); mk[0]['n'] = len(mk[0]['cells'])
            else:
                claim(hel[0], 'helmet')

    # --- face: skin in the upper body, near the helmet or eyes
    eyes = [c for c in info if c.get('part') == 'eye']
    hel_cs = [c for c in info if c.get('part') in ('helmet', 'mask')]

    def is_face(c):
        if c['ry'] > 0.42 or c['n'] < 2:
            return False
        pts = eyes + hel_cs
        if pts:
            return min(math.hypot(c['cx'] - p['cx'], c['cy'] - p['cy']) for p in pts) < max(8, 0.28 * bh)
        return c['ry'] < 0.26

    face = take(C['skin'], is_face)
    if face:
        face.sort(key=lambda c: -c['n'])
        cells = list(face[0]['cells'])
        used.update(cells)
        for c in face[1:]:
            if math.hypot(c['cx'] - face[0]['cx'], c['cy'] - face[0]['cy']) < 6:
                cells += c['cells']
                used.update(c['cells'])
        add_comp(info, cells, 'face', w, y0, bh)

    # --- hands: bare skin on fight frames, mid-body, not the face
    if cls == 'player' and fight:
        def is_hand(c):
            return 0.20 <= c['ry'] <= 0.70 and c['n'] >= 3
        hands = take(C['skin'], is_hand)
        hands.sort(key=lambda c: -c['n'])
        for rec in hands[:2]:
            claim(rec, 'hand')

    # --- stick: every stick-colour component (may be split where hands cross it)
    for rec in take(C['stick'], lambda c: c['n'] >= 2):
        claim(rec, 'stick')

    # --- yoke inner / outer
    if C['yoke_inner'] == C['yoke_outer']:
        yk = take(C['yoke_inner'], lambda c: 0.05 <= c['ry'] <= 0.50 and c['n'] >= 4)
        if yk:
            yk.sort(key=lambda c: -c['n'])
            claim(yk[0], 'yoke_outer')  # Genesis 42 is a single yoke; stored as outer
    else:
        for part, cols in (('yoke_inner', C['yoke_inner']), ('yoke_outer', C['yoke_outer'])):
            # SNES 45 is outer yoke; pupils of 45 are already claimed as eyes (n typically 1-2)
            recs = take(cols, lambda c: 0.08 <= c['ry'] <= 0.48 and c['n'] >= 4)
            if recs:
                recs.sort(key=lambda c: -c['n'])
                claim(recs[0], part)

    # --- stripe colours, classified by height
    stripe_cols = set(C['arm']) | set(C['waist']) | set(C['sock']) | set(C['pant'])
    if stripe_cols:
        recs = take(stripe_cols, lambda c: c['n'] >= 2)

        def classify(c):
            cols_here = {px[i] for i in c['cells']}
            in_sock = bool(cols_here & C['sock'])
            in_pant = bool(cols_here & C['pant'])
            in_waist = bool(cols_here & C['waist'])
            in_arm = bool(cols_here & C['arm'])
            if c['ry'] >= 0.60 and in_sock:
                return 'sock_stripe'
            if 0.30 <= c['ry'] <= 0.55:
                xs = [i % w for i in c['cells']]
                ys = [i // w for i in c['cells']]
                wide = (max(xs) - min(xs) + 1) >= (max(ys) - min(ys) + 1)
                if in_waist and wide:
                    return 'waist'
            if 0.42 <= c['ry'] <= 0.72 and in_pant:
                return 'pant_stripe'
            if 0.12 <= c['ry'] <= 0.55 and in_arm:
                return 'arm_stripe'
            if c['ry'] >= 0.60:
                return 'sock_stripe'
            if 0.30 <= c['ry'] <= 0.55:
                return 'waist'
            return 'arm_stripe' if c['ry'] < 0.50 else 'pant_stripe'

        waist_bits = []
        for rec in recs:
            kind = classify(rec)
            if kind == 'waist':
                waist_bits.append(rec)
            else:
                claim(rec, kind)
        if waist_bits:
            cells = []
            for rec in waist_bits:
                cells += rec['cells']
            used.update(cells)
            add_comp(info, cells, 'waist', w, y0, bh)

    return info


def spatial_boost(pxm, w, conf_parts):
    """Raise or lower per-part confidence from spatial relations. Mutates conf_parts. Returns (n_up, n_down)."""
    def cen(cells):
        return (sum(i % w for i in cells) / len(cells), sum(i // w for i in cells) / len(cells))
    C = {k: cen(v) for k, v in pxm.items() if v}
    up = down = 0

    def near(a, b, thresh):
        if a not in C or b not in C:
            return None
        return math.hypot(C[a][0] - C[b][0], C[a][1] - C[b][1]) <= thresh

    def boost(key, ok, amt=0.12):
        nonlocal up, down
        if key not in conf_parts or ok is None:
            return
        conf_parts[key] = max(0.0, min(1.0, conf_parts[key] + (amt if ok else -0.5 * amt)))
        if ok:
            up += 1
        else:
            down += 1

    for side in 'RL':
        sk, bl = 'skate_' + side, 'skate_blade_' + side
        if sk in C and bl in C:
            ok = C[bl][1] >= C[sk][1] - 1 and abs(C[bl][0] - C[sk][0]) < 8
            boost(bl, ok)
        sock = 'sock_stripe_' + side
        if sk in C and sock in C:
            ok = C[sock][1] < C[sk][1] and abs(C[sock][0] - C[sk][0]) < 10
            boost(sock, ok)
        arm = 'arm_stripe_' + side
        gl = 'glove_' + side if 'glove_' + side in C else ('hand_' + side if 'hand_' + side in C else None)
        if arm in C and gl and gl in C:
            boost(arm, near(arm, gl, 12))
        pant = 'pant_stripe_' + side
        if pant in C:
            sock_cy = C[sock][1] if sock in C else None
            waist_cy = C['waist_stripe'][1] if 'waist_stripe' in C else None
            if sock_cy is not None or waist_cy is not None:
                ok = True
                if waist_cy is not None:
                    ok = ok and C[pant][1] >= waist_cy - 2
                if sock_cy is not None:
                    ok = ok and C[pant][1] <= sock_cy + 2
                boost(pant, ok)
        eye = 'eye_' + side
        if eye in C:
            ok = None
            for host in ('face', 'helmet'):
                if host in pxm and pxm[host]:
                    cells = pxm[host]
                    xs = [i % w for i in cells]
                    ys = [i // w for i in cells]
                    ex, ey = C[eye]
                    if min(xs) - 2 <= ex <= max(xs) + 2 and min(ys) - 2 <= ey <= max(ys) + 2:
                        ok = True
            if ok is None and ('face' in C or 'helmet' in C):
                ok = False
            boost(eye, ok, 0.10)
    return up, down
