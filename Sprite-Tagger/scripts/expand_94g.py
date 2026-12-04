"""Expand every 94 Genesis player frame to 95 PC colour zones.

colour_zone_map.json is the map and is not edited. reverse_priority is the
default only where a Genesis index is one PC zone. Genesis 40, 41 and 42 are
many zones; the rules below pick which one.

Arm bands: the Genesis band pixels are the middle band. One pixel of stripe 1
and one pixel of stripe 3 hug it, and the band is not lengthened.
Socks: two stripes, the second hugging the first.
Waist: waist 2 on the Genesis band, waist 1 above, waist 3 below, per column.
A dark waist stripe against black pants moves down a row. Grey (36) touching
jersey blue stays pants.
Crest: one 5x4 piece, 1 px under the collar, on a front or three-quarter-front
view, masked by the stick and the gloves.
Shoulder patches are painted on the yoke.
Skater eyes use PC index 140. A goalie mask eye is at most 1 px wide.
Goalie mask, blocker, catcher and pads are recoloured on their own. Pads are
the locked index 164.
"""
import base64
import csv
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'docs', 'model_pipeline', 'iterations', 'v11-colour-expand')
EIGHT = np.ones((3, 3), np.uint8)

# shade of a Genesis stripe / cloth index: light, medium, dark
_SHADE = {41: 'l', 44: 'l', 37: 'l', 40: 'd', 45: 'd', 35: 'd', 42: 'm', 43: 'm', 36: 'm', 39: 'm', 38: 'l'}
ARM2 = {'l': 152, 'm': 151, 'd': 150}
ARM1 = {'l': 153, 'm': 154, 'd': 155}
ARM3 = {'l': 147, 'm': 148, 'd': 149}
SOCK1 = {'l': 184, 'm': 185, 'd': 186}
SOCK2 = {'l': 187, 'm': 188, 'd': 189}
W2 = {'l': 171, 'm': 172, 'd': 173}
W3 = {'l': 174, 'm': 175, 'd': 176}
GMASK = {'l': 184, 'm': 185, 'd': 189}
BLOCK = {'l': 146, 'm': 145, 'd': 144}
CATCH = {'l': 147, 'm': 148, 'd': 149}
CREST = [list(range(192, 197)), list(range(208, 213)), list(range(224, 229)), list(range(240, 245))]
FRONT = {'N', 'NE', 'NW'}


def shade(g):
    return _SHADE.get(int(g), 'm')


def load():
    doc = json.load(open(os.path.join(ROOT, 'frames', '94g.frames.json')))
    frames = {}
    for k, e in doc['frames'].items():
        frames[int(k)] = np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w']).copy()
    tags = json.load(open(os.path.join(ROOT, 'data', '94g.tags.json')))['frames']
    parts = json.load(open(os.path.join(ROOT, 'data', 'subzones_94g.auto.json')))['frames']
    zones = json.load(open(os.path.join(ROOT, 'zones', 'genesis94.json')))
    grgb = np.full((256, 3), 128, np.uint8)
    for e in zones['entries']:
        grgb[int(e['index'])] = e['rgb']
    act = np.frombuffer(open(os.path.join(
        REPO, 'NHL-exclusive-sprites-PC-colors', 'abdul', 'act', 'abdul_palette_complete.act'), 'rb').read()[:768],
        np.uint8).reshape(256, 3).copy()
    act[82] = act[99]
    act[88] = act[99]
    rink = np.frombuffer(open(os.path.join(REPO, 'PAL-To-ACT', 'rinkpal.act'), 'rb').read()[:768], np.uint8).reshape(256, 3)
    home = json.load(open(os.path.join(REPO, 'sprite-textures', 'out', 'data', 'HOME.json')))
    bos = next(t for t in home if t['code'] == 'bos')
    boston = np.zeros((256, 3), np.uint8)
    for i, v in enumerate(bos['map']):
        if v < 128:
            boston[i] = rink[v]
        else:
            boston[i] = [min(255, c * 4) for c in bos['colors'][v - 128]]
    pairs = {}
    with open(os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'docs', 'coverage', 'map_g94_frame_to_pc.csv')) as f:
        for row in csv.DictReader(f):
            if row['pc_class'] == 'match' and float(row['pc_best']) > 0:
                pairs[int(row['g94_frame'])] = int(float(row['pc_best']))
    pc = json.load(open(os.path.join(ROOT, 'frames', '95pc.frames.json')))['frames']
    return frames, tags, parts, grgb, act, boston, pairs, pc


def runs_mask(shape, runs):
    m = np.zeros(shape, bool)
    h, w = shape
    for pair in runs or []:
        for i in range(int(pair[0]), int(pair[0]) + int(pair[1])):
            y, x = divmod(i, w)
            if 0 <= y < h and 0 <= x < w:
                m[y, x] = True
    return m


def part_masks(px, entry):
    out = {}
    for name, runs in (entry or {}).get('px', {}).items():
        out[name] = runs_mask(px.shape, runs)
    return out


def any_of(parts, names, shape):
    m = np.zeros(shape, bool)
    for n in names:
        if n in parts:
            m |= parts[n]
    return m


def base_of(g, goalie):
    g = int(g)
    if g == 0:
        return 255
    if g == 33:
        return 164 if goalie else 8
    if g == 34:
        return 0
    if g == 35:
        return 177
    if g == 36:
        return 180
    if g == 37:
        return 174
    if g == 38:
        return 133
    if g == 39:
        return 135 if goalie else 134
    if g == 43:
        return 166
    if g == 44:
        return 165
    if g == 45:
        return 167
    if g == 46:
        return 136
    if g == 47:
        return 88
    if g in (40, 41, 42):
        return ARM2[shade(g)]
    if g < 33:
        return g
    return 166


def paint_band(out, g, band, horizontal, colours):
    """Band pixels stay the middle colour. One pixel hugs each side, inside the band's span."""
    if not band.any():
        return
    h, w = band.shape
    mid = {'l': colours[0], 'm': colours[1], 'd': colours[2]}
    ys, xs = np.nonzero(band)
    for y, x in zip(ys, xs):
        out[y, x] = mid[shade(g[y, x])]
    if horizontal:
        cols = {}
        for y, x in zip(ys, xs):
            cols.setdefault(int(x), []).append(int(y))
        span = set(cols)
        for x, rows in cols.items():
            top, bot = min(rows), max(rows)
            for y, idx in ((top - 1, colours[3:6]), (bot + 1, colours[6:9])):
                if 0 <= y < h and x in span and g[y, x] != 0 and int(out[y, x]) not in (136, 8, 0, 255):
                    # only hug onto cloth, and do not lengthen past this column
                    if not band[y, x]:
                        out[y, x] = {'l': idx[0], 'm': idx[1], 'd': idx[2]}[shade(g[top if y < top else bot, x])]
    else:
        rows = {}
        for y, x in zip(ys, xs):
            rows.setdefault(int(y), []).append(int(x))
        for y, xs_ in rows.items():
            left, right = min(xs_), max(xs_)
            for x, idx in ((left - 1, colours[3:6]), (right + 1, colours[6:9])):
                if 0 <= x < w and g[y, x] != 0 and not band[y, x] and int(out[y, x]) not in (136, 8, 0, 255):
                    out[y, x] = {'l': idx[0], 'm': idx[1], 'd': idx[2]}[shade(g[y, left if x < left else right])]


def expand_one(g, tag, parts, notes, frame):
    h, w = g.shape
    goalie = tag.get('class', {}).get('value') == 'goalie'
    direction = tag.get('direction', {}).get('value') or ''
    out = np.full(g.shape, 255, np.uint8)
    for y, x in zip(*np.nonzero(g != 0)):
        out[y, x] = base_of(g[y, x], goalie and False)
    # pads are decided after, so the base stays the skater reading and goalie parts override
    for y, x in zip(*np.nonzero(g != 0)):
        out[y, x] = base_of(g[y, x], False)

    yoke = any_of(parts, ('yoke_inner', 'yoke_outer'), g.shape)
    helmet = parts.get('helmet', np.zeros(g.shape, bool))
    mask = parts.get('mask', np.zeros(g.shape, bool))
    stick = any_of(parts, ('stick_shaft', 'stick_blade'), g.shape) | (g == 46)
    gloves = any_of(parts, ('glove_L', 'glove_R'), g.shape)

    # yoke and helmet keep their own zones, not the jersey default
    yi = parts.get('yoke_inner')
    if yi is not None:
        out[yi & np.isin(g, [43, 44, 45, 40, 41, 42])] = 162
    yo = parts.get('yoke_outer')
    if yo is not None:
        out[yo & np.isin(g, [43, 44, 45, 40, 41, 42])] = 163
    out[helmet & (g == 45)] = 191
    out[helmet & (g == 43)] = 190
    out[helmet & (g == 44)] = 190

    # shoulder patch: stripe-coloured pixels on the yoke that are not an arm band
    arm = any_of(parts, ('arm_stripe_L', 'arm_stripe_R'), g.shape)
    waist = parts.get('waist_stripe', np.zeros(g.shape, bool))
    patch = yoke & np.isin(g, [40, 41, 42]) & ~arm & ~waist
    out[patch] = 160
    if yoke.any():
        ys, xs = np.nonzero(yoke)
        top = ys.min()
        left, right = xs.min(), xs.max()
        for x0 in (left, max(left, right - 1)):
            for dy in (0, 1):
                for dx in (0, 1):
                    y, x = int(top + dy), int(x0 + dx)
                    if 0 <= y < h and 0 <= x < w and yoke[y, x]:
                        out[y, x] = 160

    # arms. Genesis band = middle. Outers hug it and do not run past its ends.
    # A stripe pixel that is not the waist, the sock or the yoke is an arm band
    # even when the tagger did not mark it.
    claimed = waist | yoke | any_of(parts, ('sock_stripe_L', 'sock_stripe_R', 'pant_stripe_L', 'pant_stripe_R'), g.shape)
    cols = [152, 151, 150, 153, 154, 155, 147, 148, 149]
    bands = []
    for name in ('arm_stripe_L', 'arm_stripe_R'):
        band = parts.get(name)
        if band is not None and band.any():
            bands.append(band)
    loose = np.isin(g, [40, 41, 42]) & ~claimed
    for band in bands:
        loose &= ~band
    if loose.any():
        lab, n = ndi.label(loose, structure=EIGHT)
        for i in range(1, n + 1):
            bands.append(lab == i)
    for band in bands:
        ys, xs = np.nonzero(band)
        wide = (xs.max() - xs.min()) >= (ys.max() - ys.min())
        paint_band(out, g, band, wide, cols)

    # socks. Two stripes. The second hugs the first, on the boot side.
    for name in ('sock_stripe_L', 'sock_stripe_R'):
        band = parts.get(name)
        if band is None or not band.any():
            continue
        ys, xs = np.nonzero(band)
        rows = {}
        for y, x in zip(ys, xs):
            rows.setdefault(int(x), []).append(int(y))
        for x, rs in rows.items():
            rs = sorted(set(rs))
            y1 = rs[0]
            out[y1, x] = SOCK1[shade(g[y1, x])]
            y2 = rs[1] if len(rs) > 1 else y1 + 1
            if len(rs) == 1 and y2 < h and g[y2, x] not in (0, 34, 33, 46) and not stick[y2, x]:
                out[y2, x] = SOCK2[shade(g[y1, x])]
            elif len(rs) > 1:
                out[rs[1], x] = SOCK2[shade(g[rs[1], x])]

    # waist. Per column, so a curved hem stays curved, and the row wraps.
    if waist.any():
        ys, xs = np.nonzero(waist)
        cols = {}
        for y, x in zip(ys, xs):
            cols.setdefault(int(x), []).append(int(y))
        for x, rs in cols.items():
            y = int(np.median(rs))
            # grey (36) against jersey blue is pants, not a waist stripe
            if g[y, x] == 36:
                near = g[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
                if np.isin(near, [43, 44, 45]).any():
                    out[y, x] = 180
                    continue
            out[y, x] = W2[shade(g[y, x])]
            if y - 1 >= 0 and g[y - 1, x] != 0 and not stick[y - 1, x] and not helmet[y - 1, x]:
                src = g[y - 1, x]
                out[y - 1, x] = 170 if shade(src) == 'd' else (168 if x % 2 else 169)
            if y + 1 < h and g[y + 1, x] != 0 and not stick[y + 1, x]:
                out[y + 1, x] = W3[shade(g[y, x])]
        # wrap the gaps between the waist columns with waist 2
        if cols:
            x0, x1 = min(cols), max(cols)
            for x in range(x0, x1 + 1):
                if x in cols:
                    continue
                y = int(np.median(cols[min(cols, key=lambda c: abs(c - x))]))
                if 0 <= y < h and g[y, x] in (35, 36, 43, 44, 45) and not stick[y, x]:
                    if g[y, x] == 36:
                        continue
                    out[y, x] = W2['m']
        # a dark waist stripe against black pants moves down one row
        dark = np.isin(out, [173, 176])
        pants_dark = out == 177
        hit = dark & ndi.binary_dilation(pants_dark, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        ys, xs = np.nonzero(hit)
        for y, x in zip(ys, xs):
            if y + 1 < h and out[y + 1, x] == 177:
                out[y + 1, x] = out[y, x]
                out[y, x] = 177

    # pant stripes
    for name, idx in (('pant_stripe_L', 178), ('pant_stripe_R', 179)):
        m = parts.get(name)
        if m is not None:
            out[m & (g != 0)] = idx

    # skater eyes: PC eye colour. A stray eye pixel that is not 34 or 45 is flagged.
    if not goalie:
        for name in ('eye_L', 'eye_R'):
            m = parts.get(name)
            if m is None or not m.any():
                continue
            odd = m & ~np.isin(g, [34, 45, 0])
            if odd.any():
                notes.append(dict(frame=frame, kind='eye', detail='eye pixels that are not 34 or 45: %d' % int(odd.sum())))
            out[m & (g != 0)] = 140

    # goalie pieces, isolated
    if goalie:
        if mask.any():
            cloth = mask & np.isin(g, [40, 41, 42, 43, 44, 45])
            for y, x in zip(*np.nonzero(cloth)):
                out[y, x] = GMASK[shade(g[y, x])] if g[y, x] in (40, 41, 42) else (191 if g[y, x] == 45 else 190)
            # the eye is the black run in the mask, and it is never more than 1 px wide
            eye = mask & (g == 34)
            if eye.any():
                lab, n = ndi.label(eye, structure=EIGHT)
                for i in range(1, n + 1):
                    comp = lab == i
                    xs = np.nonzero(comp)[1]
                    if xs.max() - xs.min() >= 1:
                        notes.append(dict(frame=frame, kind='goalie-eye',
                                          detail='mask eye was %d px wide; kept the centre column' % (int(xs.max() - xs.min()) + 1)))
                        mid = int(round(xs.mean()))
                        out[comp] = GMASK['d']
                        out[comp[:, :] & (np.arange(w)[None, :] == mid)] = 0
                    else:
                        out[comp] = 0
        for name in ('pad_L', 'pad_R'):
            m = parts.get(name)
            if m is not None:
                out[m & (g != 0)] = 164
        blk = parts.get('blocker')
        if blk is not None:
            for y, x in zip(*np.nonzero(blk & (g != 0))):
                out[y, x] = 0 if g[y, x] == 34 else BLOCK[shade(g[y, x])]
        cat = parts.get('catcher')
        if cat is not None:
            for y, x in zip(*np.nonzero(cat & (g != 0))):
                out[y, x] = 0 if g[y, x] == 34 else CATCH[shade(g[y, x])]
        # a goalie pixel that landed on an arm stripe but belongs to gear keeps the gear name
        # (the part overrides above already did this)

    # crest: one piece, 1 px under the collar, masked by stick and gloves
    if direction in FRONT and yoke.any() and not goalie:
        ys, xs = np.nonzero(yoke)
        top = int(ys.max()) + 1  # 1 px under the collar; the piece is 4 rows so it stays within 2 of the collar at its top
        cx = int(round(np.median(xs)))
        x0 = cx - 2
        for dy in range(4):
            for dx in range(5):
                y, x = top + dy, x0 + dx
                if not (0 <= y < h and 0 <= x < w):
                    continue
                if g[y, x] == 0 or stick[y, x] or gloves[y, x]:
                    continue
                out[y, x] = CREST[dy][dx]
    return out


def pal_png(idx, rgb):
    im = Image.fromarray(idx.astype(np.uint8), 'P')
    pal = []
    for row in rgb:
        pal.extend(int(v) for v in row)
    im.putpalette(pal)
    return im


def paint(idx, rgb):
    out = np.full(idx.shape + (3,), 176, np.uint8)
    m = idx != 255
    out[m] = rgb[idx[m]]
    return out


def main():
    frames, tags, parts, grgb, act, boston, pairs, pc = load()
    idx_dir = os.path.join(OUT, 'export', '94g', 'idx')
    bos_dir = os.path.join(OUT, 'export', '94g', 'preview_bos_h')
    os.makedirs(idx_dir, exist_ok=True)
    os.makedirs(bos_dir, exist_ok=True)
    os.makedirs(os.path.join(OUT, 'renders'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'metrics'), exist_ok=True)
    notes = []
    made = {}
    for n in sorted(frames):
        g = frames[n]
        tag = tags.get(str(n), {})
        pr = part_masks(g, parts.get(str(n)))
        out = expand_one(g, tag, pr, notes, n)
        made[n] = out
        pal_png(out, act).save(os.path.join(idx_dir, 'g94_%d_idx.png' % n))
        Image.fromarray(paint(out, boston)).save(os.path.join(bos_dir, 'g94_%d_bos_h.png' % n))
    json.dump(notes, open(os.path.join(OUT, 'metrics', 'exceptions.json'), 'w'), indent=1)
    print('frames', len(made), 'exceptions', len(notes))
    score_and_sheets(made, frames, pairs, pc, grgb, act, boston, tags)
    celebrate_gif(made, act)
    return made


def _pc_sprite(pc, n):
    e = pc.get(str(int(n)))
    if not e:
        return None
    return np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])


def _agree(a, b):
    """Index agreement on pixels that are opaque in both, shapes must match."""
    if a is None or b is None or a.shape != b.shape:
        return None
    m = (a != 255) & (b != 255)
    if int(m.sum()) < 8:
        return None
    return float((a[m] == b[m]).mean()), int(m.sum())


def _zone_agree(a, b, indices):
    if a is None or b is None or a.shape != b.shape:
        return None
    m = np.isin(b, list(indices))
    if int(m.sum()) < 4:
        return None
    return float((a[m] == b[m]).mean()), int(m.sum())


def score_and_sheets(made, frames, pairs, pc, grgb, act, boston, tags):
    prev_root = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'rendered_final3l_genesis_locs', '94g', 'idx')
    rows = []
    for n, out in made.items():
        prev = None
        path = os.path.join(prev_root, 'g94_%d_idx.png' % n)
        if os.path.exists(path):
            prev = np.array(Image.open(path))
        real = _pc_sprite(pc, pairs[n]) if n in pairs else None
        rec = dict(frame=n, prev=_agree(out, prev), real=_agree(out, real))
        rec['arm'] = _zone_agree(out, real, range(147, 156))
        rec['waist'] = _zone_agree(out, real, range(168, 177))
        rec['sock'] = _zone_agree(out, real, range(184, 190))
        rows.append(rec)

    def mean(key, sub=None):
        vals = []
        px = 0
        for r in rows:
            item = r[key] if sub is None else r[sub]
            if item:
                vals.append(item[0])
                px += item[1]
        if not vals:
            return None
        return dict(frames=len(vals), mean=float(np.mean(vals)), pixels=px)

    summary = dict(
        previous_final3l=mean('prev'),
        real_95pc=mean('real'),
        arm_stripe_vs_pc=mean('arm', 'arm'),
        waist_vs_pc=mean('waist', 'waist'),
        sock_stripe_vs_pc=mean('sock', 'sock'),
        note='Agreement is the fraction of opaque pixels whose index matches, on frames whose bitmaps are the same size. final3l published 0.797 vs_pc on 55 held-out skaters; that set is not recomputed here because those pairs are not all the same size.',
    )
    json.dump(summary, open(os.path.join(OUT, 'metrics', 'summary.json'), 'w'), indent=1)
    print('SCORES', json.dumps(summary))

    # one skater per direction, then the named goalie and player frames
    want = [438, 465, 452, 495, 682, 207, 191, 524, 156, 7]
    picked = []
    for d in ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'):
        for n, t in sorted(tags.items(), key=lambda kv: int(kv[0])):
            if t.get('class', {}).get('value') == 'player' and t.get('direction', {}).get('value') == d and int(n) not in want:
                picked.append(int(n))
                break
    show = picked + [n for n in want if n in made]
    _sheet(show, made, frames, pairs, pc, grgb, act, 'abdul', os.path.join(OUT, 'renders', 'compare_abdul.png'))
    _sheet(show, made, frames, pairs, pc, grgb, boston, 'boston', os.path.join(OUT, 'renders', 'compare_boston.png'))


def _cell(img, w, h):
    canvas = Image.new('RGB', (w, h), (230, 230, 234))
    canvas.paste(img, ((w - img.width) // 2, (h - img.height) // 2))
    return canvas


def _sheet(show, made, frames, pairs, pc, grgb, rgb, which, path):
    prev_root = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'rendered_final3l_genesis_locs', '94g', 'idx')
    scale = 3
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 12)
    labels = ['94G', 'new 95 PC', 'previous', '95 PC']
    # column width from the widest sprite
    widths = []
    for n in show:
        for im in (frames[n], made[n]):
            widths.append(im.shape[1])
    cell_w = (max(widths) + 2) * scale
    cell_h = (max(frames[n].shape[0] for n in show) + 2) * scale
    head = 36
    label_w = 64
    W = label_w + cell_w * 4
    H = head + (cell_h + 8) * len(show)
    canvas = Image.new('RGB', (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    dr.text((8, 4), '95 PC', font=font, fill=(0, 0, 80))
    dr.text((8, 18), which, font=font, fill=(40, 40, 40))
    for i, lab in enumerate(labels):
        dr.text((label_w + i * cell_w + 4, 18), lab, font=font, fill=(20, 20, 20))
    for r, n in enumerate(show):
        y = head + r * (cell_h + 8)
        dr.text((4, y + 4), str(n), font=font, fill=(20, 20, 20))
        cols = []
        g = paint(frames[n], grgb)
        cols.append(Image.fromarray(g).resize((g.shape[1] * scale, g.shape[0] * scale), Image.NEAREST))
        p = paint(made[n], rgb)
        cols.append(Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), Image.NEAREST))
        pp = os.path.join(prev_root, 'g94_%d_idx.png' % n)
        if os.path.exists(pp):
            q = paint(np.array(Image.open(pp)), rgb)
            cols.append(Image.fromarray(q).resize((q.shape[1] * scale, q.shape[0] * scale), Image.NEAREST))
        else:
            blank = Image.new('RGB', (cell_w, cell_h), (230, 230, 234))
            ImageDraw.Draw(blank).text((4, 4), 'none', font=font, fill=(80, 80, 80))
            cols.append(blank)
        real = _pc_sprite(pc, pairs[n]) if n in pairs else None
        if real is not None:
            q = paint(real, rgb)
            cols.append(Image.fromarray(q).resize((q.shape[1] * scale, q.shape[0] * scale), Image.NEAREST))
        else:
            blank = Image.new('RGB', (cell_w, cell_h), (230, 230, 234))
            ImageDraw.Draw(blank).text((4, 4), 'none', font=font, fill=(80, 80, 80))
            cols.append(blank)
        for i, im in enumerate(cols):
            cell = _cell(im, cell_w, cell_h)
            canvas.paste(cell, (label_w + i * cell_w, y))
    if canvas.width > 1000:
        raise SystemExit('sheet wider than 1000: %s' % (canvas.size,))
    canvas.save(path)
    print(path, canvas.size)


def celebrate_gif(made, act):
    anim = json.load(open(os.path.join(ROOT, 'data', 'anims_94g.json')))
    cele = next(a for a in anim['anims'] if a['name'] == 'SPAcelebrate')
    step = cele['dirs']['0']
    frames, ms = [], []
    for f, t in zip(step['f'], step['t']):
        rgb = paint(made[int(f)], act)
        im = Image.fromarray(rgb).resize((rgb.shape[1] * 4, rgb.shape[0] * 4), Image.NEAREST)
        canvas = Image.new('RGB', (im.width + 16, im.height + 24), (255, 255, 255))
        dr = ImageDraw.Draw(canvas)
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 12)
        dr.text((4, 2), '95 PC  celebrate', font=font, fill=(0, 0, 80))
        canvas.paste(im, (8, 20))
        frames.append(canvas)
        ms.append(int(round(t * 1000 / 60)))
    path = os.path.join(OUT, 'renders', 'celebrate.gif')
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, disposal=2)
    print(path, frames[0].size, ms)


if __name__ == '__main__':
    main()
