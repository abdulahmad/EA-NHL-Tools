"""Sample 101: body joints and stick knob/heel/tip on the same frames as sample 100.
Visible stick points sit on stick-capable pixels; occluded/inferred points (hidden by the body) are hollow squares."""
import os, sys, json, base64, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stick_parts
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
# Okabe-Ito: orange shaft, yellow blade, pink tape, sky-blue hands, white body rings, yellow stick squares. No red beside green.
SHAFT, BLADE, TAPE, HAND, BODY, YEL, BG = (230, 159, 0), (240, 228, 66), (204, 121, 167), (86, 180, 233), (255, 255, 255), (240, 228, 66), (24, 28, 36)
FRAMES = [('93g', '93G', '354'), ('93g', '93G', '355'), ('94g', '94G', '22'), ('94g', '94G', '794'),
          ('94s', '94S', '197'), ('94s', '94S', '525'), ('95pc', '95PC', '964'), ('95pc', '95PC', '21')]
ZOOM = [('94g', '94G', '794'), ('94s', '94S', '525'), ('95pc', '95PC', '21')]
SHORT = {'helmet': 'hel', 'mask': 'msk', 'face': 'face', 'eye_R': 'eR', 'eye_L': 'eL', 'mouth': 'mth',
         'yoke_outer': 'yoke', 'yoke_inner': 'yIn', 'arm_stripe_R': 'armR', 'arm_stripe_L': 'armL',
         'glove_R': 'glR', 'glove_L': 'glL', 'waist_stripe': 'wst', 'pant_stripe_R': 'ptR', 'pant_stripe_L': 'ptL',
         'pad_R': 'pdR', 'pad_L': 'pdL', 'sock_stripe_R': 'skR', 'sock_stripe_L': 'skL',
         'skate_R': 'sktR', 'skate_L': 'sktL', 'skate_blade_R': 'blR', 'skate_blade_L': 'blL'}

def cells(runs):
    return [i for s, n in runs for i in range(s, s + n)]

def load(g, f):
    a = json.load(open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g)))['frames'][f]
    frj = json.load(open(os.path.join(ROOT, 'frames/%s.frames.json' % g)))
    fr = frj['frames'][f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64']); tr = frj['transparent']
    return a, fr, w, h, px, tr

def stick_lm(g, f, a, w, h, px, tr):
    S = cells(a['px'].get('stick_shaft', [])) + cells(a['px'].get('stick_blade', [])) + cells(a['px'].get('stick', []))
    T = cells(a['px'].get('stick_tape', [])); H = [i for k in stick_parts.HANDS for i in cells(a['px'].get(k, []))]
    sk = (a.get('skel') or {}).get('stick')
    if isinstance(sk, dict) and any(k in sk for k in ('knob', 'heel', 'tip')):
        return sk
    lm = stick_parts.landmarks(S, T, H, w, g, px, tr=tr, h=h)
    if not lm: return 'missing'
    out = {k: list(lm[k]) for k in ('knob', 'heel', 'tip') if k in lm}
    if lm.get('occluded'): out['occluded'] = list(lm['occluded'])
    return out

def body_pred(a, w):
    pr = (a.get('skel') or {}).get('pred') or {}
    # snapped body joints already in pred; fall back to part pixel centres
    out = {j: tuple(v) for j, v in pr.items() if not str(j).startswith('stick_')}
    if out: return out
    ALIAS = {'hand_R': 'glove_R', 'hand_L': 'glove_L', 'blocker': 'glove_R', 'catcher': 'glove_L'}
    for sub, runs in (a.get('px') or {}).items():
        j = ALIAS.get(sub, sub)
        if j.startswith('stick'): continue
        cs = cells(runs)
        if not cs: continue
        out[j] = (sum(i % w for i in cs) / len(cs) + .5, sum(i // w for i in cs) / len(cs) + .5)
    return out

def paint(g, f, sc, pad=6, labels=True, zoom=False):
    a, fr, w, h, px, tr = load(g, f)
    Ss = set(cells(a['px'].get('stick_shaft', []))); Sb = set(cells(a['px'].get('stick_blade', [])))
    St = set(cells(a['px'].get('stick_tape', [])))
    hands = set(i for k in stick_parts.HANDS for i in cells(a['px'].get(k, [])))
    lm = stick_lm(g, f, a, w, h, px, tr)
    body = body_pred(a, w)
    # crop around sprite content and stick points; extra margin so K/H/T labels are not clipped
    opaque = [i for i, v in enumerate(px) if v != tr]
    xs, ys = [i % w for i in opaque], [i // w for i in opaque]
    if isinstance(lm, dict):
        for k in ('knob', 'heel', 'tip'):
            if k in lm:
                xs.append(lm[k][0]); ys.append(lm[k][1])
    x0, x1, y0, y1 = max(0, min(xs) - pad), min(w, max(xs) + pad + 1), max(0, min(ys) - pad), min(h, max(ys) + pad + 1)
    mx, my = 16, 12
    im = Image.new('RGB', ((x1 - x0) * sc + mx + 18, (y1 - y0) * sc + my + 8), BG); d = ImageDraw.Draw(im)
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * w + x
            if px[i] == tr: continue
            col = (96, 100, 110)
            if i in Ss: col = SHAFT
            if i in Sb: col = BLADE
            if i in St: col = TAPE
            if i in hands: col = HAND
            d.rectangle([mx + (x - x0) * sc, my + (y - y0) * sc, mx + (x - x0 + 1) * sc - 1, my + (y - y0 + 1) * sc - 1], fill=col)
    def xy(p):
        return (mx + (p[0] - 0.5 - x0) * sc + sc / 2, my + (p[1] - 0.5 - y0) * sc + sc / 2)
    # body rings
    font = F(11 if zoom else 9)
    for j, p in body.items():
        X, Y = xy(p); r = 6 if zoom else 5
        d.ellipse([X - r, Y - r, X + r, Y + r], outline=BODY, width=2)
        if labels and zoom:
            d.text((X + r + 1, Y - 6), SHORT.get(j, j), font=font, fill=BODY)
    # stick K/H/T
    if isinstance(lm, dict):
        occ = set(lm.get('occluded') or [])
        fontS = F(14 if zoom else 12)
        for k, lab in (('knob', 'K'), ('heel', 'H'), ('tip', 'T')):
            if k not in lm: continue
            X, Y = xy(lm[k]); half = 7 if zoom else 6
            box = [X - half, Y - half, X + half, Y + half]
            if k in occ:
                d.rectangle(box, outline=YEL, width=2)
                d.rectangle([X - half + 2, Y - half + 2, X + half - 2, Y + half - 2], outline=YEL, width=1)
            else:
                d.rectangle(box, fill=YEL, outline=(0, 0, 0), width=2)
            # white letters with a black halo, placed off the square so they stay readable on yellow blade pixels
            bb = d.textbbox((0, 0), lab, font=fontS)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            cands = [
                (X + half + 3, Y - th / 2),           # right
                (X - half - 3 - tw, Y - th / 2),      # left
                (X - tw / 2, Y - half - 3 - th),      # above
                (X - tw / 2, Y + half + 3),           # below
            ]
            def score(pos):
                lx, ly = pos
                # prefer fully inside the image and over the dark background
                if lx < 1 or ly < 1 or lx + tw > im.width - 2 or ly + th > im.height - 2:
                    return -1e9
                hits = 0; n = 0
                for yy in range(int(ly), int(ly + th) + 1):
                    for xx in range(int(lx), int(lx + tw) + 1):
                        if 0 <= xx < im.width and 0 <= yy < im.height:
                            n += 1
                            pix = im.getpixel((xx, yy))
                            if pix == BG:
                                hits += 1
                return hits / max(1, n)
            lx, ly = max(cands, key=score)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                d.text((lx + dx, ly + dy), lab, font=fontS, fill=(0, 0, 0))
            d.text((lx, ly), lab, font=fontS, fill=(255, 255, 255))
    return im, lm

W = 1000
out = Image.new('RGB', (W, 2000), BG); d = ImageDraw.Draw(out)
d.text((12, 8), 'Stick points: knob, heel, tip  —  body joints on their parts', font=F(22), fill='white')
# legend
y = 42
d.ellipse([12, y, 26, y + 14], outline=BODY, width=2); d.text((32, y - 2), 'white ring = body joint (on its part; names on the zooms)', font=F(15), fill='white')
y += 22
d.rectangle([12, y, 28, y + 16], fill=YEL, outline=(0, 0, 0), width=2); d.text((36, y - 1), 'filled K / H / T = visible knob, heel, tip (on a stick pixel)', font=F(15), fill='white')
y += 22
d.rectangle([12, y, 28, y + 16], outline=YEL, width=2); d.text((36, y - 1), 'hollow K / H / T = occluded / inferred (under the body, on the stick line)', font=F(15), fill='white')
y += 22
d.rectangle([12, y + 2, 24, y + 14], fill=SHAFT); d.text((28, y), 'shaft', font=F(14), fill='white')
d.rectangle([90, y + 2, 102, y + 14], fill=BLADE); d.text((106, y), 'blade', font=F(14), fill='white')
d.rectangle([170, y + 2, 182, y + 14], fill=TAPE); d.text((186, y), 'tape', font=F(14), fill='white')
d.rectangle([250, y + 2, 262, y + 14], fill=HAND); d.text((266, y), 'hands', font=F(14), fill='white')
y += 32
# tiles
x = 12; rowh = 0; tiles = []
for g, nm, f in FRAMES:
    im, lm = paint(g, f, sc=6, pad=4, labels=False)
    tiles.append((nm, f, im, lm))
    if x + im.width > W - 12:
        x = 12; y += rowh + 4; rowh = 0
    out.paste(im, (x, y + 36))
    d.text((x, y), nm, font=F(16), fill=YEL)
    d.text((x, y + 17), '#' + str(f), font=F(14), fill='white')
    x += max(im.width, 56) + 10; rowh = max(rowh, im.height + 36)
y += rowh + 14
d.text((12, y), 'Zoom: stick points sit on stick-coloured pixels', font=F(18), fill='white')
y += 26
x = 12; rowh = 0
for g, nm, f in ZOOM:
    im, lm = paint(g, f, sc=11, pad=3, labels=True, zoom=True)
    if x + im.width > W - 12:
        x = 12; y += rowh + 4; rowh = 0
    out.paste(im, (x, y + 20))
    d.text((x, y), '%s #%s' % (nm, f), font=F(16), fill=YEL)
    x += im.width + 12; rowh = max(rowh, im.height + 20)
y += rowh + 10
# verify line
ok = []
for g, nm, f in FRAMES + ZOOM:
    a, fr, w, h, px, tr = load(g, f)
    lm = stick_lm(g, f, a, w, h, px, tr)
    if not isinstance(lm, dict):
        ok.append('%s#%s missing' % (nm, f)); continue
    S = set(cells(a['px'].get('stick_shaft', [])) + cells(a['px'].get('stick_blade', [])) + cells(a['px'].get('stick_tape', [])))
    occ = set(lm.get('occluded') or [])
    for k in ('knob', 'heel', 'tip'):
        if k not in lm: continue
        x, y_ = lm[k]; i = int(y_ - .5) * w + int(x - .5)
        if k in occ:
            if not (0 <= i < w * h) or px[i] == tr: ok.append('%s#%s %s inferred on transparent' % (nm, f, k))
        else:
            if i not in S and not stick_parts.is_stick_capable(g, px[i], True):
                ok.append('%s#%s %s not on stick pixel idx=%s' % (nm, f, k, px[i] if 0 <= i < w * h else None))
path = os.path.join(ROOT, 'samples/101_stick_points.png')
out.crop((0, 0, W, y + 8)).save(path)
print(path, Image.open(path).size, 'issues', ok)
