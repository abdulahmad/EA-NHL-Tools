"""v12: correct the committed final3l expansion, then keep a frame only when
the aligned family score is at least final3l's.

The base is the approved final3l pixels. Genesis-locs for the 129 exclusives,
and the gap npy (the same pipeline) for the 53 frames that are not in that
set. Nothing here is a fresh expansion from colour_zone_map.json.

The 55 held-out canvases behind the published 0.797 are not in this tree.
A frame is treated as aligned only when a coverage partner overlaps the body
at IoU 0.70 or better. Otherwise the frame stays final3l and the reason is logged.
"""
import base64
import csv
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'docs', 'model_pipeline', 'iterations', 'v12-from-final3l')
G_IDX = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'rendered_final3l_genesis_locs', '94g', 'idx')
GAP = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'pc_sprite_gaps', 'npy')

_SHADE = {41: 'l', 44: 'l', 37: 'l', 40: 'd', 45: 'd', 35: 'd', 42: 'm', 43: 'm', 36: 'm', 39: 'm', 38: 'l'}
ARM2 = {'l': 152, 'm': 151, 'd': 150}
ARM1 = {'l': 153, 'm': 154, 'd': 155}
ARM3 = {'l': 147, 'm': 148, 'd': 149}
SOCK1 = {'l': 184, 'm': 185, 'd': 186}
SOCK2 = {'l': 187, 'm': 188, 'd': 189}
W1 = {'l': 168, 'm': 169, 'd': 170}
W2 = {'l': 171, 'm': 172, 'd': 173}
W3 = {'l': 174, 'm': 175, 'd': 176}
JER = {43: 166, 44: 165, 45: 167}
CREST = [list(range(192, 197)), list(range(208, 213)), list(range(224, 229)), list(range(240, 245))]
CHEST = {'N', 'NE', 'NW', 'E', 'W'}
YOKE = {159, 161, 162, 163}
JERSEY = {165, 166, 167}
ARM = set(range(147, 156))
WAIST = set(range(168, 177)) - {170}
PANTS = {177, 180}
MASK_OK = {189, 185, 186, 184, 187, 164, 0, 188, 255}
BLOCK_OK = {147, 144, 146, 0, 255}
CATCH_OK = set(range(144, 153)) | {0, 255}
HOLD = {0, 8, 136, 255}
ZN = [
    'forearm dark', 'forearm medium', 'forearm light',
    'arm stripe 3 light', 'arm stripe 3 medium', 'arm stripe 3 dark',
    'arm stripe 2 dark', 'arm stripe 2 medium', 'arm stripe 2 light',
    'arm stripe 1 light', 'arm stripe 1 medium', 'arm stripe 1 dark',
    'upper arm light', 'upper arm medium', 'upper arm dark',
    'yoke corner', 'shoulder patch', 'yoke 3', 'yoke 1', 'yoke 2',
    'goalie mask', 'jersey light', 'jersey medium', 'jersey dark',
    'waist 1 odd', 'waist 1 even', 'waist 1 hidden',
    'waist 2 light', 'waist 2 medium', 'waist 2 dark',
    'waist 3 light', 'waist 3 medium', 'waist 3 dark',
    'pants dark', 'pants stripe 2', 'pants stripe 1', 'pants medium',
    'socks light', 'socks medium', 'socks dark',
    'socks stripe 1 light', 'socks stripe 1 medium', 'socks stripe 1 dark',
    'socks stripe 2 light', 'socks stripe 2 medium', 'socks stripe 2 dark',
    'helmet medium', 'helmet dark',
]
STRIPE_FAM = {
    'arm stripe 1', 'arm stripe 2', 'arm stripe 3',
    'waist 1', 'waist 2', 'waist 3',
    'socks stripe 1', 'socks stripe 2',
}
ARM_FAM = {'arm stripe 1', 'arm stripe 2', 'arm stripe 3'}
WAIST_FAM = {'waist 1', 'waist 2', 'waist 3'}
SOCK_FAM = {'socks stripe 1', 'socks stripe 2'}
ALIGN_IOU = 0.70
# A silhouette overlap whose colours do not agree is not the published alignment.
# final3l's own family score on a real pair sits near the published 0.797.
ALIGN_SCORE = 0.50


def shade(g):
    return _SHADE.get(int(g), 'm')


def family(v):
    v = int(v)
    if v == 255:
        return None
    if 144 <= v <= 191:
        name = ZN[v - 144]
        for tail in (' light', ' medium', ' dark', ' odd', ' even', ' hidden'):
            if name.endswith(tail):
                return name[:-len(tail)]
        return name
    if 192 <= v <= 254:
        return 'crest'
    return 'i%d' % v


def runs_mask(shape, runs):
    m = np.zeros(shape, bool)
    h, w = shape
    for pair in runs or []:
        for i in range(int(pair[0]), int(pair[0]) + int(pair[1])):
            y, x = divmod(i, w)
            if 0 <= y < h and 0 <= x < w:
                m[y, x] = True
    return m


def part_masks(shape, entry):
    out = {}
    for name, runs in (entry or {}).get('px', {}).items():
        out[name] = runs_mask(shape, runs)
    return out


def union_parts(parts, names, shape):
    m = np.zeros(shape, bool)
    for n in names:
        if n in parts:
            m |= parts[n]
    return m


def load_sources():
    doc = json.load(open(os.path.join(ROOT, 'frames', '94g.frames.json')))
    frames = {}
    for k, e in doc['frames'].items():
        frames[int(k)] = np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])
    tags = json.load(open(os.path.join(ROOT, 'data', '94g.tags.json')))['frames']
    parts = json.load(open(os.path.join(ROOT, 'data', 'subzones_94g.auto.json')))['frames']
    base = {}
    for name in os.listdir(G_IDX):
        if not name.endswith('_idx.png'):
            continue
        n = int(name.split('_')[1])
        base[n] = ('genesis_locs', np.array(Image.open(os.path.join(G_IDX, name))))
    for name in os.listdir(GAP):
        if not name.endswith('_pcidx.npy'):
            continue
        n = int(name.split('_')[1])
        if n not in base:
            base[n] = ('gap_npy', np.load(os.path.join(GAP, name)).astype(np.int16))
    partners = {}
    path = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'docs', 'coverage', 'map_g94_frame_to_pc.csv')
    with open(path) as f:
        for row in csv.DictReader(f):
            best = float(row['pc_best'] or 0)
            if best > 0:
                partners[int(row['g94_frame'])] = (int(best), row['pc_class'])
    pc = json.load(open(os.path.join(ROOT, 'frames', '95pc.frames.json')))['frames']
    held = json.load(open(os.path.join(
        REPO, 'NHL-exclusive-sprites-PC-colors', 'training_final3l', 'heldout_lists.json')))
    return frames, tags, parts, base, partners, pc, held


def pc_sprite(pc, n):
    e = pc.get(str(int(n)))
    if not e:
        return None
    return np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])


def _paint_span(out, g, band, colours, horizontal):
    """Middle colour on the band. One pixel hugs each side, and the band is not lengthened."""
    if not band.any():
        return
    h, w = out.shape
    mid = {'l': colours[0], 'm': colours[1], 'd': colours[2]}
    ys, xs = np.nonzero(band)
    for y, x in zip(ys, xs):
        if int(out[y, x]) in (136, 8, 255):
            continue
        out[y, x] = mid[shade(g[y, x])]
    if horizontal:
        cols = {}
        for y, x in zip(ys, xs):
            cols.setdefault(int(x), []).append(int(y))
        for x, rows in cols.items():
            top, bot = min(rows), max(rows)
            for y, idx in ((top - 1, colours[3:6]), (bot + 1, colours[6:9])):
                if 0 <= y < h and g[y, x] != 0 and not band[y, x] and int(out[y, x]) not in HOLD:
                    out[y, x] = {'l': idx[0], 'm': idx[1], 'd': idx[2]}[shade(g[top if y < top else bot, x])]
    else:
        rows = {}
        for y, x in zip(ys, xs):
            rows.setdefault(int(y), []).append(int(x))
        for y, xs_ in rows.items():
            left, right = min(xs_), max(xs_)
            for x, idx in ((left - 1, colours[3:6]), (right + 1, colours[6:9])):
                if 0 <= x < w and g[y, x] != 0 and not band[y, x] and int(out[y, x]) not in HOLD:
                    out[y, x] = {'l': idx[0], 'm': idx[1], 'd': idx[2]}[shade(g[y, left if x < left else right])]


def _mode(vals, fallback):
    if not vals:
        return fallback
    return max(set(vals), key=vals.count)


def correct(g, base, tag, parts, notes, n):
    """Surgical edits on a copy of final3l. Returns the candidate and note strings."""
    out = np.array(base, copy=True)
    if out.shape != g.shape:
        notes.append(dict(frame=n, why='final3l shape %s != genesis %s; frame left unchanged' % (out.shape, g.shape)))
        return np.array(base, copy=True)
    cls = (tag.get('class') or {}).get('value')
    direction = (tag.get('direction') or {}).get('value') or ''
    goalie = cls == 'goalie'
    h, w = g.shape
    arm_l = parts.get('arm_stripe_L')
    arm_r = parts.get('arm_stripe_R')
    arm = union_parts(parts, ('arm_stripe_L', 'arm_stripe_R'), g.shape)
    waist_p = parts.get('waist_stripe')
    sock_p = union_parts(parts, ('sock_stripe_L', 'sock_stripe_R'), g.shape)
    yoke_p = union_parts(parts, ('yoke_inner', 'yoke_outer'), g.shape)
    pants_g = np.isin(g, (35, 36))

    # Arm pixels painted as jersey, and jersey pixels painted as an arm stripe.
    if arm.any():
        jer_on_arm = arm & np.isin(out, list(JERSEY))
        for y, x in zip(*np.nonzero(jer_on_arm)):
            out[y, x] = ARM2[shade(g[y, x])]
        arm_on_jer = np.isin(g, (43, 44, 45)) & np.isin(out, list(ARM)) & ~arm
        for y, x in zip(*np.nonzero(arm_on_jer)):
            out[y, x] = JER[int(g[y, x])]

    if goalie and (arm_r is None or not arm_r.any()):
        notes.append(dict(frame=n, why='goalie right arm has no arm_stripe_R part; not invented'))
    elif goalie and arm_r.any():
        wrong = arm_r & np.isin(out, list(JERSEY | {164, 177, 180}))
        for y, x in zip(*np.nonzero(wrong)):
            out[y, x] = ARM2[shade(g[y, x])]

    # Gear stays on its own part. Pads are index 164, the shape copied from the part.
    pad = union_parts(parts, ('pad_L', 'pad_R'), g.shape)
    if goalie and not pad.any():
        notes.append(dict(frame=n, why='goalie has no pad_L/pad_R label; pads not invented'))
    for y, x in zip(*np.nonzero(pad)):
        if int(out[y, x]) != 255:
            out[y, x] = 164
    mask = parts.get('mask')
    if mask is not None and mask.any():
        for y, x in zip(*np.nonzero(mask)):
            v = int(out[y, x])
            if v in MASK_OK or v in (88, 82):
                continue
            if v in JERSEY or v in PANTS:
                out[y, x] = 186
    blocker = parts.get('blocker')
    if blocker is not None:
        for y, x in zip(*np.nonzero(blocker & np.isin(out, list(JERSEY | PANTS)))):
            out[y, x] = {'l': 146, 'm': 144, 'd': 147}[shade(g[y, x])]
    catcher = parts.get('catcher')
    if catcher is not None:
        for y, x in zip(*np.nonzero(catcher & np.isin(out, list(JERSEY | PANTS)))):
            out[y, x] = {'l': 146, 'm': 145, 'd': 144}[shade(g[y, x])]

    stripe = np.isin(g, (40, 41, 42))
    arm_band = arm & stripe
    if arm_band.any():
        ys, xs = np.nonzero(arm_band)
        horizontal = (ys.max() - ys.min()) <= (xs.max() - xs.min())
        cols = (ARM2['l'], ARM2['m'], ARM2['d'], ARM1['l'], ARM1['m'], ARM1['d'], ARM3['l'], ARM3['m'], ARM3['d'])
        _paint_span(out, g, arm_band, cols, horizontal)

    if waist_p is not None and waist_p.any():
        cols = (W2['l'], W2['m'], W2['d'], W1['l'], W1['m'], W1['d'], W3['l'], W3['m'], W3['d'])
        _paint_span(out, g, waist_p, cols, True)
        # A dark waist stripe sitting on black pants moves down one row.
        dark = waist_p & np.isin(out, (173, 176))
        for y, x in zip(*np.nonzero(dark)):
            if y + 1 < h and int(out[y + 1, x]) == 177:
                out[y + 1, x] = int(out[y, x])
                out[y, x] = W2[shade(g[y, x])]

    if sock_p.any():
        # First stripe on the genesis band. The second hugs the side away from the pants.
        pants_above = False
        if pants_g.any() and sock_p.any():
            pants_above = float(np.nonzero(pants_g)[0].mean()) < float(np.nonzero(sock_p)[0].mean())
        cols = (SOCK1['l'], SOCK1['m'], SOCK1['d'], SOCK2['l'], SOCK2['m'], SOCK2['d'], SOCK2['l'], SOCK2['m'], SOCK2['d'])
        # Hug only one side: pass the second stripe as both hugs, then clear the pants side.
        _paint_span(out, g, sock_p, cols, True)
        ys, xs = np.nonzero(sock_p)
        by_col = {}
        for y, x in zip(ys, xs):
            by_col.setdefault(int(x), []).append(int(y))
        for x, rows in by_col.items():
            y = (min(rows) - 1) if pants_above else (max(rows) + 1)
            if 0 <= y < h and not sock_p[y, x] and int(out[y, x]) in (187, 188, 189):
                # restore whatever final3l had there if we hugged the pants side
                out[y, x] = int(base[y, x])

    # Grey cloth touching jersey blue is pants, not a waist band.
    grey = g == 36
    if grey.any():
        blue = ndi.binary_dilation(np.isin(g, (43, 44, 45)), structure=np.ones((3, 3)))
        hit = grey & blue & np.isin(out, list(WAIST))
        if waist_p is not None:
            hit &= ~waist_p
        out[hit] = 180

    _one_crest(out, g, parts, direction, notes, n)
    _mask_eye(out, parts, notes, n, goalie)
    _flag_eyes(out, parts, notes, n, goalie)
    return out


def _one_crest(out, g, parts, direction, notes, n):
    crest = (out >= 192) & (out <= 254)
    stick = union_parts(parts, ('stick_shaft', 'stick_blade'), g.shape)
    gloves = union_parts(parts, ('glove_L', 'glove_R', 'blocker', 'catcher'), g.shape)
    cover = stick | gloves
    if crest.any():
        lab, k = ndi.label(crest, structure=np.ones((3, 3)))
        if k > 1:
            sizes = [(int((lab == i).sum()), i) for i in range(1, k + 1)]
            keep = max(sizes)[1]
            drop = crest & (lab != keep)
            for y, x in zip(*np.nonzero(drop)):
                out[y, x] = JER.get(int(g[y, x]), 166)
            notes.append(dict(frame=n, why='crest had %d pieces; kept the largest' % k))
        return
    if direction not in CHEST:
        return
    yoke = np.isin(out, list(YOKE)) | union_parts(parts, ('yoke_inner', 'yoke_outer'), g.shape)
    if not yoke.any():
        notes.append(dict(frame=n, why='chest facing %s but no yoke; crest not invented' % direction))
        return
    h, w = out.shape
    bottom = int(np.nonzero(yoke)[0].max())
    top = bottom + 1
    if top >= h or not np.isin(out[top], list(JERSEY)).any():
        top = bottom + 2
    if top + 3 >= h:
        return
    band = np.isin(out[top:top + 4], list(JERSEY)) & ~cover[top:top + 4]
    if int(band.sum()) < 6:
        notes.append(dict(frame=n, why='facing %s chest under the collar is covered; crest not invented' % direction))
        return
    xs = np.nonzero(band.any(0))[0]
    cx = int(round(xs.mean()))
    x0 = max(0, min(w - 5, cx - 2))
    trial = out.copy()
    wrote = 0
    for dy in range(4):
        for dx in range(5):
            y, x = top + dy, x0 + dx
            if cover[y, x] or int(g[y, x]) == 0:
                continue
            if int(trial[y, x]) not in JERSEY:
                continue
            trial[y, x] = CREST[dy][dx]
            wrote += 1
    if wrote < 6:
        notes.append(dict(frame=n, why='facing %s crest would be %d px; left the jersey' % (direction, wrote)))
        return
    out[:] = trial


def _mask_eye(out, parts, notes, n, goalie):
    mask = parts.get('mask')
    if not goalie or mask is None or not mask.any():
        return
    eye = mask & np.isin(out, (0, 140))
    if not eye.any():
        return
    lab, k = ndi.label(eye, structure=np.ones((3, 3)))
    for i in range(1, k + 1):
        ys, xs = np.nonzero(lab == i)
        width = int(xs.max() - xs.min() + 1)
        if width <= 1:
            continue
        cx = int(round(xs.mean()))
        for y, x in zip(ys, xs):
            if int(x) == cx:
                continue
            nbr = []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = int(y) + dy, int(x) + dx
                    if 0 <= yy < out.shape[0] and 0 <= xx < out.shape[1] and mask[yy, xx] and int(out[yy, xx]) not in (0, 140):
                        nbr.append(int(out[yy, xx]))
            out[y, x] = _mode(nbr, 186)
        notes.append(dict(frame=n, why='goalie mask eye was %d px wide; kept the centre column' % width))


def _flag_eyes(out, parts, notes, n, goalie):
    face = union_parts(parts, ('face', 'mask', 'helmet'), out.shape)
    eye = np.isin(out, (0, 140)) & ~face
    # index 0 is also skates, gloves and tape. An "eye" off the face is only
    # flagged when it sits on the jersey, not on a glove or a skate.
    body = np.isin(out, list(JERSEY | PANTS | WAIST))
    bad = eye & body
    if bad.any():
        notes.append(dict(frame=n, why='erroneous eye: %d index 0/140 pixels on jersey or pants; left in place' % int(bad.sum())))


def _overlap(a, b, dy, dx):
    ha, wa = a.shape
    hb, wb = b.shape
    y0 = max(0, dy)
    x0 = max(0, dx)
    y1 = min(ha, hb + dy)
    x1 = min(wa, wb + dx)
    if y1 <= y0 or x1 <= x0:
        return None
    return a[y0:y1, x0:x1], b[y0 - dy:y1 - dy, x0 - dx:x1 - dx]


def score_at(pred, pc):
    """Best translation by body IoU, then the family score at that alignment."""
    body_p = (pred != 255) & ~np.isin(pred, (82, 88, 99))
    best = None
    for mirror in (False, True):
        src = pc[:, ::-1] if mirror else pc
        body_s = (src != 255) & ~np.isin(src, (82, 88, 99))
        nb = int(body_s.sum())
        na = int(body_p.sum())
        for dy in range(-8, 9):
            for dx in range(-10, 11):
                got = _overlap(body_p, body_s, dy, dx)
                if got is None:
                    continue
                aa, bb = got
                inter = int(np.logical_and(aa, bb).sum())
                union = na + nb - inter
                iou = inter / max(1, union)
                if best is None or iou > best[0]:
                    best = (iou, dy, dx, mirror, inter)
    if best is None:
        return None
    iou, dy, dx, mirror, inter = best
    src = pc[:, ::-1] if mirror else pc
    got = _overlap(pred, src, dy, dx)
    if got is None:
        return None
    aa, bb = got
    m = (aa != 255) & (bb != 255)
    n = int(m.sum())
    if n == 0:
        return dict(iou=iou, dy=dy, dx=dx, mirror=mirror, vs_pc=None, n=0)
    fa = np.array([family(v) for v in aa[m]])
    fb = np.array([family(v) for v in bb[m]])
    hit = fa == fb

    def sub(names):
        sel = np.array([v in names for v in fb])
        if int(sel.sum()) < 4:
            return None
        return float(hit[sel].mean()), int(sel.sum())

    return dict(iou=float(iou), dy=int(dy), dx=int(dx), mirror=bool(mirror),
                vs_pc=float(hit.mean()), n=n, match=int(hit.sum()),
                arm=sub(ARM_FAM), waist=sub(WAIST_FAM), sock=sub(SOCK_FAM))


def _weighted(rows, key):
    match = n = frames = 0
    for r in rows:
        s = r.get(key)
        if not s or s.get('vs_pc') is None:
            continue
        match += s['match']
        n += s['n']
        frames += 1
    if n == 0:
        return None
    return dict(frames=frames, vs_pc=match / n, pixels=n)


def _stripe(rows, key, which):
    num = den = frames = 0
    for r in rows:
        s = r.get(key) or {}
        item = s.get(which)
        if not item:
            continue
        num += item[0] * item[1]
        den += item[1]
        frames += 1
    if den == 0:
        return None
    return dict(frames=frames, agree=num / den, pixels=den)


def main():
    frames, tags, parts, base, partners, pc, held = load_sources()
    held_ids = set(held['held_out_skaters'])
    idx_dir = os.path.join(OUT, 'export', '94g', 'idx')
    os.makedirs(idx_dir, exist_ok=True)
    os.makedirs(os.path.join(OUT, 'metrics'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'renders'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'models'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'config'), exist_ok=True)
    notes = []
    rows = []
    kept = accepted = 0
    for n in sorted(base):
        src_name, img = base[n]
        g = frames.get(n)
        if g is None:
            notes.append(dict(frame=n, why='no genesis frame'))
            continue
        pr = part_masks(g.shape, parts.get(str(n)))
        tag = tags.get(str(n), {})
        cand = correct(g, img, tag, pr, notes, n)
        partner = partners.get(n)
        real = pc_sprite(pc, partner[0]) if partner else None
        # Also try frame N-1, the pose correspondence in snes_style_compare.
        alt = pc_sprite(pc, n - 1)
        scored = {}
        choice = None
        if real is not None:
            scored['map'] = score_at(img, real)
            scored['map_v12'] = score_at(cand, real)
        if alt is not None:
            scored['n-1'] = score_at(img, alt)
        # The alignment used for the gate is the partner with the higher body IoU.
        cands_align = []
        if scored.get('map'):
            cands_align.append(('map', scored['map'], real))
        if scored.get('n-1'):
            cands_align.append(('n-1', scored['n-1'], alt))
        reason = None
        use = img
        if not cands_align:
            reason = 'no 95 PC partner'
            kept += 1
        else:
            name, fin, real_img = max(cands_align, key=lambda t: t[1]['iou'])
            v12s = score_at(cand, real_img)
            fin_s = fin['vs_pc']
            v12_s = None if v12s is None else v12s['vs_pc']
            if fin['iou'] < ALIGN_IOU or fin_s is None or v12_s is None or fin_s < ALIGN_SCORE:
                reason = 'not an aligned pair (%s body IoU %.3f, final3l vs_pc %s; need IoU >= %.2f and vs_pc >= %.2f)' % (
                    name, fin['iou'], 'none' if fin_s is None else '%.3f' % fin_s, ALIGN_IOU, ALIGN_SCORE)
                kept += 1
            elif v12_s + 1e-12 >= fin_s:
                use = cand
                accepted += 1
                reason = 'accepted: %s vs_pc %.4f >= final3l %.4f (IoU %.3f)' % (name, v12_s, fin_s, fin['iou'])
            else:
                reason = 'kept final3l: %s vs_pc %.4f < final3l %.4f' % (name, v12_s, fin_s)
                kept += 1
            choice = dict(partner=name, final3l=fin, v12=v12s)
        changed = int((use != img).sum())
        Image.fromarray(use.astype(np.uint8), 'L').save(os.path.join(idx_dir, 'g94_%d_idx.png' % n))
        rows.append(dict(frame=n, source=src_name, reason=reason, changed=changed,
                         in_heldout=n in held_ids, align=choice))
        if n % 40 == 0:
            print('frame', n, reason, flush=True)
    # The published 55 are not in the committed renders.
    missing_held = sorted(held_ids - set(base))
    summary = dict(
        base_frames=len(rows),
        accepted=accepted,
        kept_final3l=kept,
        heldout_skaters=len(held_ids),
        heldout_with_final3l_pixels=len(held_ids & set(base)),
        heldout_missing=len(missing_held),
        align_iou_min=ALIGN_IOU,
        align_vs_pc_min=ALIGN_SCORE,
        method='Family is the zone name with light/medium/dark stripped (palimg ZN), crest as one family, other indices as themselves. Alignment is the translation and mirror that maximises body IoU, shadow 82/88/99 excluded from the body. vs_pc is family equality on overlapping opaque pixels. This is a reconstruction: stripes3d.FL and percolor.aligned_arrays are not in the tree, so this is not a byte-for-byte rerun of the published 0.797.',
        published_final3l_vs_pc=0.797,
        published_pixels=17780,
        published_frames=55,
    )
    aligned_rows = []
    for r in rows:
        al = r.get('align')
        if not al:
            continue
        fin = al['final3l']
        if fin and fin.get('iou', 0) >= ALIGN_IOU and fin.get('vs_pc') is not None and fin['vs_pc'] >= ALIGN_SCORE:
            aligned_rows.append(r)
    summary['aligned_frames'] = len(aligned_rows)
    summary['final3l_vs_pc'] = _weighted([{**r, 'final3l': r['align']['final3l']} for r in aligned_rows], 'final3l') if False else None
    # weighted on the stored score dicts
    def pack(which):
        fake = []
        for r in aligned_rows:
            s = r['align'][which]
            if s and s.get('vs_pc') is not None:
                fake.append({which: s})
        return _weighted(fake, which)
    summary['final3l_vs_pc'] = pack('final3l')
    summary['candidate_vs_pc'] = pack('v12')
    summary['candidate_note'] = 'candidate is the rule edit before the gate. It is not the delivered frame. Delivered v12 is final3l wherever the candidate scored lower.'
    # v12 score on the same frames, using the accepted pixels' partner. Re-score is already in align['v12']
    # only when a partner existed. For kept frames, v12 pixels ARE final3l, so the score to report
    # for the delivered frame is final3l's score when kept and v12's when accepted.
    delivered = []
    for r in aligned_rows:
        if r['reason'].startswith('accepted'):
            delivered.append({'delivered': r['align']['v12']})
        else:
            delivered.append({'delivered': r['align']['final3l']})
    summary['v12_vs_pc'] = _weighted(delivered, 'delivered')
    cand_rows = [{'candidate': r['align']['v12']} for r in aligned_rows]
    summary['arm'] = dict(final3l=_stripe([{**{'final3l': r['align']['final3l']}} for r in aligned_rows], 'final3l', 'arm'),
                          candidate=_stripe(cand_rows, 'candidate', 'arm'),
                          v12=_stripe(delivered, 'delivered', 'arm'))
    summary['waist'] = dict(final3l=_stripe([{**{'final3l': r['align']['final3l']}} for r in aligned_rows], 'final3l', 'waist'),
                            candidate=_stripe(cand_rows, 'candidate', 'waist'),
                            v12=_stripe(delivered, 'delivered', 'waist'))
    summary['sock'] = dict(final3l=_stripe([{**{'final3l': r['align']['final3l']}} for r in aligned_rows], 'final3l', 'sock'),
                           candidate=_stripe(cand_rows, 'candidate', 'sock'),
                           v12=_stripe(delivered, 'delivered', 'sock'))
    json.dump(summary, open(os.path.join(OUT, 'metrics', 'summary.json'), 'w'), indent=1)
    json.dump(notes, open(os.path.join(OUT, 'metrics', 'exceptions.json'), 'w'), indent=1)
    slim = []
    for r in rows:
        item = dict(frame=r['frame'], source=r['source'], reason=r['reason'], changed=r['changed'])
        if r.get('align'):
            fin = r['align']['final3l']
            item['iou'] = None if not fin else round(fin['iou'], 4)
            item['final3l_vs_pc'] = None if not fin or fin.get('vs_pc') is None else round(fin['vs_pc'], 4)
            v = r['align']['v12']
            item['candidate_vs_pc'] = None if not v or v.get('vs_pc') is None else round(v['vs_pc'], 4)
        slim.append(item)
    json.dump(slim, open(os.path.join(OUT, 'metrics', 'per_frame.json'), 'w'), indent=1)
    print('SUMMARY', json.dumps(summary, indent=1))
    print('notes', len(notes), 'kept', kept, 'accepted', accepted)


if __name__ == '__main__':
    main()
