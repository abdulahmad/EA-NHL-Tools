#!/usr/bin/env python3
"""Overlay sheets and the boundary-distance table. Pose stays frozen.

Rewrites each fitted stick so its depth lies in the plane of the spine, then
draws the model at 50% over the sprite. Does not write frame pixels or tags.
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))
import fit_joints95 as FJ
import joints95 as J95
import tmpl
import zones95 as Z
import model_compare95 as MC
import boundary95 as B
import warp95 as W
from scipy import ndimage as ndi

OUT = os.path.join(ROOT, 'docs', 'tilt')
SHOW = [306, 25, 184, 290]
NAVY = (10, 32, 84)
SHADOW = {82, 88, 99}
BLADE = {8, 11, 17, 28, 30, 31}
# Named zones, then any other index the frame actually draws.
NAMED = [0, 136, 168, 169, 170, 171, 172, 173, 174, 175, 176,
         144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158,
         165, 166, 167, 178, 179]
SHADE = [
    ('jersey', (165, 166, 167)),
    ('waist 171', (171, 172, 173)),
    ('waist 174', (174, 175, 176)),
    ('upper', (156, 157, 158)),
    ('arm 153', (153, 154, 155)),
    ('arm 150', (150, 151, 152)),
    ('arm 147', (147, 148, 149)),
    ('forearm', (144, 145, 146)),
]


def _k(f):
    return next(i for i, n in enumerate(FJ._FIT['frames']) if n - 1 == f)


def _fmt(dev):
    if dev is None:
        return 'listed'
    p95, mx, _n = dev
    return 'p95 %.1f  max %.1f' % (p95, mx)


# Tape and the skate blade are scored, at a low weight, so they do not set the worst zone.
_LOW = {'tape', '8', '11', '17', '28', '30', '31'}


def _worst(rows):
    scored = [(n, d) for n, d in rows if d is not None]
    if not scored:
        return None

    def rank(nd):
        w = 0.2 if nd[0] in _LOW else 1.0
        return (w * nd[1][1], w * nd[1][0])

    return max(scored, key=rank)


def _pose(fit, f):
    src = 306 if f == 314 else f
    k = _k(src)
    x = np.array(fit['xv'][k], float)
    d = 2 if f == 314 else int(next(r for r in fit['frames'] if r['frame'] == f)['dir'])
    return x, d, k


def _rgb(px, pal, shape):
    h, w = shape
    canvas = np.full((h, w, 3), 214, np.uint8)
    for y in range(h):
        for x in range(w):
            v = int(px[y, x])
            if v == 255 or v in SHADOW:
                continue
            canvas[y, x] = pal[v]
    return canvas


def _blow(arr, scale):
    h, w = arr.shape[:2]
    out = np.empty((h * scale, w * scale, 3), np.uint8)
    for y in range(h):
        for x in range(w):
            out[y * scale:(y + 1) * scale, x * scale:(x + 1) * scale] = arr[y, x]
    return out


def _gloves(im, pose, f, d, off, scale):
    dr = ImageDraw.Draw(im)
    Jn, _ = tmpl.joints(np.asarray(pose, float))
    ax, ay = FJ._OR[str(int(f))]
    fl = MC.font(max(16, scale * 2))
    for name, tag, dx in (('R glove', 'R', 14), ('L glove', 'L', -14)):
        sx, sy, _ = FJ.project(np.asarray(Jn[name], float).reshape(1, 3), d)
        x = (float(sx[0]) + ax + off[0]) * scale
        y = (float(sy[0]) + ay + off[1]) * scale
        r = 7
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0), outline=(255, 255, 255), width=2)
        lx, ly = x + dx, y - 12
        for ox in (-2, 0, 2):
            for oy in (-2, 0, 2):
                if ox or oy:
                    dr.text((lx + ox, ly + oy), tag, font=fl, fill=(255, 255, 255), anchor='mm')
        dr.text((lx, ly), tag, font=fl, fill=(0, 0, 0), anchor='mm')
    return im


def _locked(parts):
    return np.concatenate([np.full(len(q['pts']), 'stick' in q['name']) for q in parts])


def _roles(px, img, parts, draw, f, d):
    """Index 0 split by job: outline, glove, skate, tape."""
    pm = FJ.part_masks(f, d)
    M = J95.body_masks(f)
    hands = pm['gR'] | pm['gL']
    sk = M['skates']['R'] | M['skates']['L']
    tape_s = (px == 0) & ndi.binary_dilation(px == 136, iterations=3) & ~hands
    glove_s = (px == 0) & ndi.binary_dilation(hands, iterations=1) & ~tape_s
    skate_s = (px == 0) & ndi.binary_dilation(sk, iterations=1) & ~tape_s & ~glove_s
    out_s = (px == 0) & ~tape_s & ~glove_s & ~skate_s
    role = np.full(len(draw), -1, np.int16)
    o = 0
    for q in parts:
        n = len(q['pts'])
        sl = slice(o, o + n)
        black = draw[sl] == 0
        nm = q['name']
        if 'glove' in nm or 'trapper' in nm or 'blocker' in nm:
            code = 1
        elif 'paddle' in nm or 'stick blade' in nm:
            code = 3
        elif 'skate' in nm or nm.endswith('blade'):
            code = 2
        else:
            code = 4
        role[sl] = np.where(black, code, -1)
        o += n
    ax, ay = FJ._OR[str(int(f))]
    # img is already the colour render. Rebuild roles on the same points by a second render
    # is done by the caller, which passes pts through img's companion. Here img is unused
    # for the model; the caller renders `role`.
    return (out_s, glove_s, skate_s, tape_s), role


def measure(f, x, stick, d, off, extra=None, drop_stick=False):
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    _pts, _nrm, _iL, _iM, _iD, _st, _j, parts = Z.cloud(x, stick)
    if drop_stick:
        parts = [q for q in parts if 'stick' not in q['name']]
    if extra:
        tmpl.dress_goalie(parts)
        parts = list(parts) + list(extra)
    shifts = W.apply(parts, d, ax, ay, off, lab.shape, f)
    pts = np.concatenate([q['pts'] for q in parts])
    idx = Z.shade(np.concatenate([q['step'] for q in parts]),
                  np.concatenate([q['iL'] for q in parts]),
                  np.concatenate([q['iM'] for q in parts]),
                  np.concatenate([q['iD'] for q in parts]))
    px = J95.sprite(f)
    draw = Z.present(pts, idx, d, ax, ay, off, lab.shape, px, _locked(parts))
    img = Z.finish(FJ.raster_parts(parts, draw, d, ax, ay, off, lab.shape), px)
    tex_miss, ren_miss = Z.absent(idx, img, px)
    body_s = (px != 255) & ~np.isin(px, list(SHADOW))
    body_m = img >= 0
    rows, tiny = [], []

    def add_row(name, sm, mm):
        dev, note = B.matched(sm, mm)
        rows.append((name, dev))
        if note:
            tiny.append('%s: %s' % (name, note))

    add_row('shape', body_s, body_m)
    (out_s, glove_s, skate_s, tape_s), role = _roles(px, img, parts, draw, f, d)
    img_r = FJ.raster_parts(parts, role, d, ax, ay, off, lab.shape)
    for name, sm, code in (('outline', out_s, 4), ('glove', glove_s, 1),
                           ('skate', skate_s, 2), ('tape', tape_s, 3)):
        add_row(name, sm, img_r == code)
    want = set(int(v) for v in np.unique(px) if int(v) != 255 and int(v) not in SHADOW)
    want |= set(int(v) for v in np.unique(img) if int(v) >= 0)
    order = [i for i in NAMED if i in want and i != 0] + sorted(i for i in want if i not in NAMED and i != 0)
    for i in order:
        add_row(str(i), px == i, img == i)
    for name, group in SHADE:
        if not any(int(g) in want for g in group):
            continue
        add_row(name + ' shade', B.shade_edges(px, group), B.shade_edges(img, group))
    stick_idx = []
    for q in parts:
        if 'stick' not in q['name']:
            continue
        stick_idx.append(Z.shade(q['step'], q['iL'], q['iM'], q['iD']))
    stick_idx = np.concatenate(stick_idx) if stick_idx else np.zeros(0, int)
    return rows, img, idx, dict(
        index1=int(np.sum(stick_idx == 1)),
        blade=int(np.sum(np.isin(stick_idx, list(BLADE)))),
        texture=tex_miss,
        render=ren_miss,
        warp=W.warp_px(shifts),
        tiny=tiny,
    )


def _miss_txt(xs):
    return 'none' if not xs else ' '.join(str(i) for i in xs)


def _sheet(f, rows, sprite, overlay, model, old, new, zones):
    W = 1000
    ft, fs = MC.font(26), MC.font(18)
    worst = _worst(rows)
    wtxt = 'no counted zone' if worst is None else '%s  %s' % (worst[0], _fmt(worst[1]))
    note = zones.get('tiny') or []
    head_h = 188 if note else 164
    panels = [sprite, overlay, model]
    ph = max(p.height for p in panels)
    lines = ['%-14s %s' % (n, _fmt(d)) for n, d in rows]
    # two columns
    mid = (len(lines) + 1) // 2
    cols = [lines[:mid], lines[mid:]]
    line_h = 22
    table_h = max(len(c) for c in cols) * line_h + 16
    im = Image.new('RGB', (W, head_h + ph + 16 + table_h), (255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.text((16, 8), '95 PC', font=ft, fill=NAVY)
    dr.text((130, 8), 'frame %d    overlay' % f, font=ft, fill=(0, 0, 0))
    if old is None:
        sub = 'new  wrong %.3f   IoU %.3f' % (new['wrong'], new['iou'])
    else:
        sub = 'was  wrong %.3f   IoU %.3f     now  wrong %.3f   IoU %.3f' % (
            old['wrong'], old['iou'], new['wrong'], new['iou'])
    dr.text((16, 44), sub, font=fs, fill=(0, 0, 0))
    dr.text((16, 72), 'worst  ' + wtxt + '    warp %.1f px' % zones.get('warp', 0.0), font=fs, fill=(0, 0, 0))
    dr.text((16, 96), 'absent from texture: %s' % _miss_txt(zones['texture']), font=fs, fill=(0, 0, 0))
    dr.text((16, 118), 'absent from render: %s' % _miss_txt(zones['render']), font=fs, fill=(0, 0, 0))
    dr.text((16, 140), 'Warp at most 2 px.  Tape and the blade weigh 0.2.  L and R are the gloves.', font=fs, fill=(0, 0, 0))
    if note:
        dr.text((16, 162), 'Tiny parts, not scored against another part: ' + '; '.join(note[:3]), font=fs, fill=(0, 0, 0))
    col_w = W // 3
    y0 = head_h
    for i, p in enumerate(panels):
        x = i * col_w + (col_w - p.width) // 2
        y = y0 + (ph - p.height) // 2
        dr.rectangle([x - 2, y - 2, x + p.width + 1, y + p.height + 1], outline=(0, 0, 0), width=2)
        im.paste(p, (x, y))
    y = y0 + ph + 10
    for c, chunk in enumerate(cols):
        for i, line in enumerate(chunk):
            dr.text((16 + c * 490, y + i * line_h), line, font=fs, fill=(0, 0, 0))
    assert im.width <= 1000
    return im


def _panels(f, x, stick, d, off, pal, rows_img):
    lab = FJ.labels(f)
    scale = max(3, min(8, (1000 // 3 - 24) // max(1, lab.shape[1])))
    px = J95.sprite(f)
    base = _rgb(px, pal, lab.shape)
    model = np.full_like(base, 214)
    img = rows_img
    sel = img >= 0
    model[sel] = pal[img[sel]]
    over = base.copy()
    over[sel] = (0.5 * base[sel].astype(np.float32) + 0.5 * model[sel].astype(np.float32)).astype(np.uint8)
    pics = []
    for arr, gloves in ((base, False), (over, True), (model, False)):
        im = Image.fromarray(_blow(arr, scale))
        if gloves:
            im = _gloves(im, x, f, d, off, scale)
        pics.append(im)
    return pics


def spine_gap(f, x, stick, d, off):
    """Median distance, in px, from shaft pixels to the projected spine through the hand."""
    if stick is None:
        return None, None
    Jn, _ = tmpl.joints(np.asarray(x, float), stick)
    ax, ay = FJ._OR[str(int(f))]
    G = np.asarray(Jn[stick['hand']], float)
    spine = np.asarray(Jn['spine'], float)

    def pr(P):
        sx, sy, _ = FJ.project(np.asarray(P, float).reshape(1, 3), d)
        return np.array([float(sx[0] + ax + off[0]), float(sy[0] + ay + off[1])])

    p0, p1 = pr(G), pr(G + spine * 30)
    v = p1 - p0
    L = float(np.linalg.norm(v))
    px = J95.sprite(f)
    ys, xs = np.nonzero(px == 136)
    gap = None
    if L >= 1 and len(xs):
        u = v / L
        pix = np.stack([xs + 0.5, ys + 0.5], 1)
        dist = np.abs((pix - p0) @ np.array([-u[1], u[0]]))
        gap = float(np.median(dist))
    shaft = np.asarray(Jn['stick butt'], float) - np.asarray(Jn['stick heel'], float)
    a = shaft / max(np.linalg.norm(shaft), 1e-9)
    b = spine / max(np.linalg.norm(spine), 1e-9)
    ang = math.degrees(math.acos(float(np.clip(abs(np.dot(a, b)), -1, 1))))
    return gap, ang


def _paint(parts, pal, proj, size, origin, scale):
    """Filled triangles, shaded by the face normal. Far faces are drawn first."""
    Wd, H = size
    ox, oy = origin
    im = Image.new('RGB', (Wd, H), (214, 214, 214))
    dr = ImageDraw.Draw(im)
    light = np.array([0.28, 0.84, 0.42])
    light = light / np.linalg.norm(light)
    items = []
    for q in parts:
        F = q.get('faces')
        if F is None or len(F) == 0 or 'iL' not in q:
            continue
        pts = np.asarray(q['pts'], float)
        iL, iM, iD = q['iL'], q['iM'], q['iD']
        for a, b, c in F:
            p0, p1, p2 = pts[int(a)], pts[int(b)], pts[int(c)]
            nrm = np.cross(p1 - p0, p2 - p0)
            ln = float(np.linalg.norm(nrm))
            if ln < 1e-6:
                continue
            shade = float(np.dot(nrm / ln, light))
            ramp = iL if shade > 0.28 else (iM if shade > -0.18 else iD)
            rgb = pal[int(ramp[int(a)])]
            q0, q1, q2 = proj(p0), proj(p1), proj(p2)
            z = (q0[2] + q1[2] + q2[2]) / 3.0
            poly = [(ox + q0[0] * scale, oy + q0[1] * scale),
                    (ox + q1[0] * scale, oy + q1[1] * scale),
                    (ox + q2[0] * scale, oy + q2[1] * scale)]
            items.append((z, poly, (int(rgb[0]), int(rgb[1]), int(rgb[2]))))
    items.sort(key=lambda t: -t[0])
    for _z, poly, rgb in items:
        dr.polygon(poly, fill=rgb)
    return im


def _view_proj(yaw_deg, pitch_deg):
    ph = math.cos(math.radians(pitch_deg))
    yaw = math.radians(yaw_deg)
    c, n = math.cos(yaw), math.sin(yaw)
    sq = math.sin(math.radians(pitch_deg))

    def proj(P):
        P = np.asarray(P, float)
        qq = np.array([P[0], P[2], P[1] * ph])
        ww = -qq[0] * n + qq[1] * c
        return np.array([qq[0] * c + qq[1] * n, -qq[2] - sq * ww, ww])

    return proj


def fit_goalie(fit):
    """One ready stance for the goalie step. Lengths stay inside the proportion bands."""
    views = [(f, d) for f, d in FJ._anim_views('PCSPA@354', 0) if d in (0, 2, 4, 6)]
    x = np.array(fit['xv'][0], float, copy=True)
    ni = FJ.NI
    x[ni['lean']] = 8.0
    x[ni['Ra1']], x[ni['La1']] = 22.0, 46.0
    x[ni['Ra2']], x[ni['La2']] = 48.0, 52.0
    x[ni['Rf1']], x[ni['Lf1']] = 18.0, 24.0
    x[ni['Rf2']], x[ni['Lf2']] = 36.0, 40.0

    def loss_of(z):
        acc, n = 0.0, 0
        for f, d in views:
            off, _ = FJ.seat_off(z, f, d, None)
            _p, Jn, pp = tmpl.build(z, 0.7, None)
            rows, _img, _idx, _st = measure(f, z, None, d, off, extra=tmpl.goalie(Jn, pp, 0.7), drop_stick=True)
            got = dict(rows)
            for name in ('shape', 'glove', 'skate'):
                dev = got.get(name)
                if dev is not None:
                    acc += dev[0]
                    n += 1
        return acc / max(n, 1)

    best = loss_of(x)
    for step in (12.0, 6.0):
        for name in ('lean', 'Ra1', 'Ra2', 'La1', 'La2', 'Rf1', 'Lf1'):
            for delta in (-step, step):
                trial = np.array(x, copy=True)
                trial[ni[name]] = float(trial[ni[name]] + delta)
                if name == 'lean':
                    trial[ni[name]] = min(35.0, max(-15.0, trial[ni[name]]))
                L = loss_of(trial)
                if L + 0.2 < best:
                    best, x = L, trial
    print('goalie fit %.2f' % best, flush=True)
    return x


def viewer(fit, pal):
    """Yaw 90 of frame 306, the view that showed a vertical stick."""
    x, d, k = _pose(fit, 306)
    stick = fit['stick'][k]
    _pts, _n, _iL, _iM, _iD, _st, Jn, parts = Z.cloud(x, stick)
    proj = _view_proj(90, 25)
    samp = np.stack([proj(p) for p in np.concatenate([q['pts'] for q in parts])[::6]], 0)
    span = max(float(samp[:, 0].max() - samp[:, 0].min()), float(samp[:, 1].max() - samp[:, 1].min()), 1)
    scale = 280 / span
    Wd, H = 640, 460
    cx = Wd / 2 - (float(samp[:, 0].min()) + float(samp[:, 0].max())) / 2 * scale
    cy = H / 2 - (float(samp[:, 1].min()) + float(samp[:, 1].max())) / 2 * scale
    im = _paint(parts, pal, proj, (Wd, H), (cx, cy), scale)
    dr = ImageDraw.Draw(im)
    # Spine in blue, shaft in orange. Both are labelled.
    def seg(a, b, fill):
        pa, pb = proj(a), proj(b)
        dr.line([(cx + pa[0] * scale, cy + pa[1] * scale), (cx + pb[0] * scale, cy + pb[1] * scale)], fill=fill, width=4)
    spine = np.asarray(Jn['spine'], float)
    pelvis = np.asarray(Jn['pelvis'], float)
    seg(pelvis, pelvis + spine * 12, (0, 90, 200))
    seg(Jn['stick heel'], Jn['stick butt'], (230, 159, 0))
    gap, ang = spine_gap(306, x, stick, d, tuple(next(r for r in fit['frames'] if r['frame'] == 306)['off']))
    sheet = Image.new('RGB', (1000, 560), (255, 255, 255))
    sd = ImageDraw.Draw(sheet)
    ft, fs = MC.font(26), MC.font(20)
    sd.text((16, 10), '95 PC', font=ft, fill=NAVY)
    sd.text((130, 10), 'frame 306, view 90°', font=ft, fill=(0, 0, 0))
    sd.text((16, 48), 'shaft to spine  %.1f°     sprite shaft off the spine  %s' % (
        ang, '-' if gap is None else '%.1f px' % gap), font=fs, fill=(0, 0, 0))
    sd.text((16, 78), 'Blue line: spine.  Orange line: shaft.  Tape is black.', font=fs, fill=(0, 0, 0))
    sheet.paste(im, (16, 110))
    sp = MC.sprite_im(306, pal, 8)
    sheet.paste(sp, (700, 180))
    sd.text((700, 150), 'sprite, facing N', font=fs, fill=(0, 0, 0))
    assert sheet.width <= 1000
    return sheet


def arms_viewer(fit, pal):
    """Arms out, so the shoulder blend is visible. Not a sprite frame."""
    x, _d, k = _pose(fit, 184)
    x = np.array(x, float, copy=True)
    x[FJ.NI['lean']] = 8.0
    for sd in 'RL':
        x[FJ.NI[sd + 'a1']] = 50.0
        x[FJ.NI[sd + 'a2']] = 64.0
        x[FJ.NI[sd + 'f1']] = 35.0
        x[FJ.NI[sd + 'f2']] = 64.0
    _pts, _n, _iL, _iM, _iD, _st, Jn, parts = Z.cloud(x, None, 0.4)
    body = [q for q in parts if 'stick' not in q['name']]
    proj = _view_proj(48, 12)
    samp = np.stack([proj(p) for p in np.concatenate([q['pts'] for q in body])[::4]], 0)
    span = max(float(samp[:, 0].max() - samp[:, 0].min()), float(samp[:, 1].max() - samp[:, 1].min()), 1)
    scale = 520 / span
    Wd, H = 960, 500
    cx = Wd / 2 - (float(samp[:, 0].min()) + float(samp[:, 0].max())) / 2 * scale
    cy = H / 2 - (float(samp[:, 1].min()) + float(samp[:, 1].max())) / 2 * scale
    im = _paint(body, pal, proj, (Wd, H), (cx, cy), scale)
    dr = ImageDraw.Draw(im)

    def seg(a, b, fill):
        pa, pb = proj(a), proj(b)
        dr.line([(cx + pa[0] * scale, cy + pa[1] * scale), (cx + pb[0] * scale, cy + pb[1] * scale)], fill=fill, width=4)

    for sd in 'RL':
        seg(Jn['sternum'], Jn[sd + ' shoulder'], (0, 90, 200))
        seg(Jn[sd + ' shoulder'], Jn[sd + ' elbow'], (230, 159, 0))
    sheet = Image.new('RGB', (1000, 660), (255, 255, 255))
    sd = ImageDraw.Draw(sheet)
    ft, fs = MC.font(26), MC.font(20)
    sd.text((16, 10), '95 PC', font=ft, fill=NAVY)
    sd.text((130, 10), 'arms out, shoulders', font=ft, fill=(0, 0, 0))
    sd.text((16, 48), 'Blue line: clavicle.  Orange line: upper arm.  This pose is the rig, not a sprite frame.', font=fs, fill=(0, 0, 0))
    sd.text((16, 78), 'The chest follows the clavicle.  The sleeve blends into the shoulder.', font=fs, fill=(0, 0, 0))
    sheet.paste(im, (16, 116))
    assert sheet.width <= 1000
    return sheet


def goalie_viewer(fit, pal):
    """Mask, trapper, blocker, pads and a wide paddle. Not a sprite frame."""
    x, _d, k = _pose(fit, 369)
    x = np.array(x, float, copy=True)
    x[FJ.NI['lean']] = 6.0
    for sd, a1 in (('R', 28.0), ('L', 42.0)):
        x[FJ.NI[sd + 'a1']] = a1
        x[FJ.NI[sd + 'a2']] = 58.0
        x[FJ.NI[sd + 'f1']] = 20.0
        x[FJ.NI[sd + 'f2']] = 48.0
    x = np.array(fit.get('goalie_x', x), float)
    parts, Jn, _p = tmpl.build(x, 0.55, None)
    body = [q for q in parts if 'stick' not in q['name']]
    Z.decorate(body)
    tmpl.dress_goalie(body)
    parts = body + tmpl.goalie(Jn, _p, 0.55)
    proj = _view_proj(55, 16)
    samp = np.stack([proj(p) for p in np.concatenate([q['pts'] for q in parts])[::5]], 0)
    span = max(float(samp[:, 0].max() - samp[:, 0].min()), float(samp[:, 1].max() - samp[:, 1].min()), 1)
    scale = 480 / span
    Wd, H = 640, 500
    cx = Wd / 2 - (float(samp[:, 0].min()) + float(samp[:, 0].max())) / 2 * scale
    cy = H / 2 - (float(samp[:, 1].min()) + float(samp[:, 1].max())) / 2 * scale
    im = _paint(parts, pal, proj, (Wd, H), (cx, cy), scale)
    sheet = Image.new('RGB', (1000, 660), (255, 255, 255))
    sd = ImageDraw.Draw(sheet)
    ft, fs = MC.font(26), MC.font(18)
    sd.text((16, 10), '95 PC', font=ft, fill=NAVY)
    sd.text((130, 10), 'goalie equipment', font=ft, fill=(0, 0, 0))
    sd.text((16, 46), 'Mask, L trapper, R blocker, pads, wide paddle. Rigid on the joint.', font=fs, fill=(0, 0, 0))
    neck = float(np.linalg.norm(Jn['head'] - Jn['neck']))
    sd.text((16, 72), 'Fitted goalie stance. Neck %.1f px. Sprite 419 is beside it.' % neck, font=fs, fill=(0, 0, 0))
    sheet.paste(im, (16, 108))
    sp = MC.sprite_im(419, pal, 6)
    sheet.paste(sp, (700, 180))
    sd.text((700, 150), 'sprite 419', font=fs, fill=(0, 0, 0))
    assert sheet.width <= 1000
    return sheet


def _goalie_report(fit, pal):
    """The goalie step, outside the skater mean. Same 2 px warp. Sheets for 407 and 419."""
    x = np.array(fit['goalie_x'], float)
    _parts, Jn, p = tmpl.build(x, 0.7, None)
    neck = float(np.linalg.norm(Jn['head'] - Jn['neck']))
    print('--- goalie, not in the mean --- neck %.2f' % neck)
    for f, d in FJ._anim_views('PCSPA@354', 0):
        off, _rep = FJ.seat_off(x, f, d, None)
        extra = tmpl.goalie(Jn, p, 0.7)
        rows, img, _idx, info = measure(f, x, None, d, off, extra=extra, drop_stick=True)
        worst = _worst(rows)
        wtxt = '-' if worst is None else '%s p95 %.1f max %.1f' % (worst[0], worst[1][0], worst[1][1])
        lab = FJ.labels(f)
        ax, ay = FJ._OR[str(f)]
        parts = [q for q in _parts if 'stick' not in q['name']] + extra
        W.apply(parts, d, ax, ay, off, lab.shape, f)
        cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
        m = FJ.metrics_of(FJ.raster_parts(parts, cls, d, ax, ay, off, lab.shape), lab)
        print('F%-4d goalie   wrong %.3f / %.3f   worst %s   warp %.1f' % (f, m['wrong'], m['iou'], wtxt, info['warp']))
        if f in (407, 419):
            pics = _panels(f, x, None, d, off, pal, img)
            im = _sheet(f, rows, pics[0], pics[1], pics[2], None, m, info)
            path = os.path.join(OUT, 'overlay_%d.png' % f)
            im.save(path)
            print(path, im.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    pal = J95.palette()
    shade_path = os.path.join(REPO, 'sprite-textures', 'templates', 'derived', 'shade_v4.png')
    print('shade occupancy', Z.write_shade(shade_path))
    old_scores = {int(r['frame']): dict(r['new']) for r in fit['frames']}
    if fit.get('goalie_fitted'):
        print('goalie stance kept', flush=True)
    else:
        print('goalie stance', flush=True)
        fit['goalie_x'] = fit_goalie(fit).tolist()
    wrongs, ious = [], []
    for i, r in enumerate(fit['frames']):
        f, d = int(r['frame']), int(r['dir'])
        x = np.array(fit['xv'][i], float)
        st = FJ.solve_stick(x, f, d)
        if st is not None:
            fit['stick'][i] = st
        off = tuple(r['off'])
        m = W.metrics(x, fit['stick'][i], f, d, off)
        r['new']['wrong'] = m['wrong']
        r['new']['iou'] = m['iou']
        parts, _, _ = tmpl.build(x, 0.7, fit['stick'][i])
        ax, ay = FJ._OR[str(f)]
        shifts = W.apply(parts, d, ax, ay, off, FJ.labels(f).shape, f)
        r['warp'] = {n: [round(dx, 2), round(dy, 2)] for n, (dx, dy) in shifts.items()}
        r['warp_px'] = round(W.warp_px(shifts), 2)
        wrongs.append(m['wrong'])
        ious.append(m['iou'])
    fit['new']['wrong'] = float(np.mean(wrongs))
    fit['new']['iou'] = float(np.mean(ious))
    json.dump(fit, open(os.path.join(ROOT, 'data', 'fit_joints95.json'), 'w'), separators=(', ', ': '))
    open(os.path.join(ROOT, 'data', 'fit_joints95.json'), 'a').write('\n')
    report = []
    for f in list(old_scores):
        x, d, k = _pose(fit, f)
        off = tuple(next(r for r in fit['frames'] if r['frame'] == f)['off'])
        m = next(r['new'] for r in fit['frames'] if r['frame'] == f)
        old = old_scores[f]
        rows, img, _idx, stick = measure(f, x, fit['stick'][k], d, off)
        worst = _worst(rows)
        gap, ang = spine_gap(f, x, fit['stick'][k], d, off)
        report.append(dict(frame=f, old=old, new=dict(wrong=m['wrong'], iou=m['iou']),
                           worst=None if worst is None else (worst[0], worst[1][0], worst[1][1]),
                           gap=gap, ang=ang, stick=stick, rows=rows))
        if f in SHOW:
            pics = _panels(f, x, fit['stick'][k], d, off, pal, img)
            im = _sheet(f, rows, pics[0], pics[1], pics[2], old, m, stick)
            path = os.path.join(OUT, 'overlay_%d.png' % f)
            im.save(path)
            print(path, im.size)
    viewer(fit, pal).save(os.path.join(OUT, 'frame_306_viewer.png'))
    print('viewer', os.path.join(OUT, 'frame_306_viewer.png'))
    arms_viewer(fit, pal).save(os.path.join(OUT, 'frame_arms_viewer.png'))
    print('viewer', os.path.join(OUT, 'frame_arms_viewer.png'), 'pinch', list(tmpl.PINCHED))
    goalie_viewer(fit, pal).save(os.path.join(OUT, 'frame_goalie_viewer.png'))
    print('viewer', os.path.join(OUT, 'frame_goalie_viewer.png'))
    _goalie_report(fit, pal)
    MC.export(fit)
    print('--- per frame ---')
    for r in report:
        o = r['old']
        was = 'no stored row' if o is None else 'was %.3f / %.3f' % (o['wrong'], o['iou'])
        w = r['worst']
        wtxt = '-' if w is None else '%s p95 %.1f max %.1f' % w
        print('F%-4d %s   now %.3f / %.3f   worst %s   warp %.1f   spine-gap %s   angle %s   stick-idx1 %d blade %d' % (
            r['frame'], was, r['new']['wrong'], r['new']['iou'], wtxt,
            r['stick']['warp'],
            '-' if r['gap'] is None else '%.1f' % r['gap'],
            '-' if r['ang'] is None else '%.1f' % r['ang'],
            r['stick']['index1'], r['stick']['blade']))
        print('       texture %s' % _miss_txt(r['stick']['texture']))
        print('       render  %s' % _miss_txt(r['stick']['render']))
    print('mean now %.3f / %.3f   was %.3f / %.3f' % (
        fit['new']['wrong'], fit['new']['iou'],
        float(np.mean([r['old']['wrong'] for r in report if r['old']])),
        float(np.mean([r['old']['iou'] for r in report if r['old']]))))


if __name__ == '__main__':
    main()
