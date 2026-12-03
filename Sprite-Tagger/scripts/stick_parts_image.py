"""Sample 100: stick shaft / blade / tape and the hand -> shaft -> blade skeleton on frames of every game, plus the measurement table."""
import os, sys, json, base64
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
SHAFT, BLADE, TAPE, HAND, BONE = (230, 159, 0), (240, 228, 66), (204, 121, 167), (86, 180, 233), (255, 255, 255)
GAMES = [('93g', '93G'), ('94g', '94G'), ('94s', '94S'), ('95pc', '95PC')]
M = json.load(open(os.path.join(ROOT, 'data/stick_measurements.json')))
def cells(runs): return [i for s, n in runs for i in range(s, s + n)]
def tile(g, f, S=9):
    a = json.load(open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g)))['frames'][f]; fr = json.load(open(os.path.join(ROOT, 'frames/%s.frames.json' % g)))
    o = fr['frames'][f]; w, h = o['w'], o['h']; px = base64.b64decode(o['b64']); tr = fr['transparent']
    sel = {k: cells(v) for k, v in a['px'].items() if k in ('stick_shaft', 'stick_blade', 'stick_tape', 'glove_R', 'glove_L', 'hand_R', 'hand_L', 'blocker', 'catcher')}
    allc = [i for v in sel.values() for i in v]; xs = [i % w for i in allc]; ys = [i // w for i in allc]
    x0, x1, y0, y1 = max(0, min(xs) - 8), min(w, max(xs) + 9), max(0, min(ys) - 8), min(h, max(ys) + 9)
    sc = max(3, min(S, 150 // max(x1 - x0, y1 - y0)))
    im = Image.new('RGB', ((x1 - x0) * sc, (y1 - y0) * sc), (24, 28, 36)); d = ImageDraw.Draw(im)
    col = {'stick_shaft': SHAFT, 'stick_blade': BLADE, 'stick_tape': TAPE}
    lab = {i: col[k] for k, v in sel.items() if k in col for i in v}
    for k, v in sel.items():
        if k not in col:
            for i in v: lab[i] = HAND
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * w + x
            if px[i] != tr: d.rectangle([(x - x0) * sc, (y - y0) * sc, (x - x0 + 1) * sc - 1, (y - y0 + 1) * sc - 1], fill=lab.get(i, (96, 100, 110)))
    pr = (a.get('skel') or {}).get('pred', {}); P = lambda j: ((pr[j][0] - x0) * sc, (pr[j][1] - y0) * sc) if j in pr else None
    for a_, b_ in (('glove_R', 'stick_shaft'), ('glove_L', 'stick_shaft'), ('stick_shaft', 'stick_blade')):
        p, q = P(a_), P(b_)
        if p and q: d.line([p, q], fill=BONE, width=3)
    for j in ('glove_R', 'glove_L', 'stick_shaft', 'stick_blade'):
        p = P(j)
        if p: d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=(0, 0, 0), outline=BONE, width=3)
    return im
def pick(g, n=2):
    a = json.load(open(os.path.join(ROOT, 'data/subzones_%s.auto.json' % g)))['frames']; best = []
    for f, e in a.items():
        px = e['px']
        if 'stick_shaft' in px and 'stick_blade' in px and ('glove_R' in px or 'glove_L' in px) and 'stick_tape' in px or (g in ('93g', '94g') and 'stick_shaft' in px and 'stick_blade' in px and ('glove_R' in px or 'glove_L' in px)):
            sk = (e.get('skel') or {}).get('pred', {})
            best.append((('stick_blade' in sk) + ('stick_shaft' in sk), len(px['stick_shaft']) + len(px['stick_blade']), f))
    best.sort(reverse=True); return [f for _, _, f in best[:n]]
W = 1000; tiles = []
for g, nm in GAMES: tiles += [(nm, g, f, tile(g, f)) for f in pick(g)]
out = Image.new('RGB', (W, 1000), (24, 28, 36)); d = ImageDraw.Draw(out)
d.text((12, 8), 'Stick shaft, blade and tape; skeleton hand - shaft - blade', font=F(24), fill='white')
x = 12; y = 70
d.rectangle([12, 46, 30, 62], fill=SHAFT); d.text((36, 44), 'shaft', font=F(18), fill='white'); d.rectangle([110, 46, 128, 62], fill=BLADE); d.text((134, 44), 'blade', font=F(18), fill='white')
d.rectangle([210, 46, 228, 62], fill=TAPE); d.text((234, 44), 'tape', font=F(18), fill='white'); d.rectangle([300, 46, 318, 62], fill=HAND); d.text((324, 44), 'hands', font=F(18), fill='white'); d.text((420, 44), 'white line + rings = skeleton', font=F(18), fill='white')
rowh = 0
for nm, g, f, im in tiles:
    if x + im.width > W - 12: x = 12; y += rowh + 4; rowh = 0
    out.paste(im, (x, y + 44)); d.text((x, y), nm, font=F(17), fill=(240, 228, 66)); d.text((x, y + 20), '#' + str(f), font=F(15), fill='white'); x += max(im.width, 56) + 14; rowh = max(rowh, im.height + 44)
y += rowh + 14
d.text((12, y), 'Measured on the detections (player frames): median [10%-90%], frames', font=F(20), fill='white'); y += 32
cols = [12, 150, 390, 560, 770]
for c, t in zip(cols, ('game', 'shaft length px', 'shaft width px', 'blade length px', 'blade height px')): d.text((c, y), t, font=F(17), fill=(240, 228, 66))
y += 28
fmt = lambda q: '%.1f [%.1f-%.1f] n=%d' % (q['median'], q['p10'], q['p90'], q['n']) if q else '-'
for nm in ('93G', '94G', '94S', '95PC'):
    p = M['games'][nm].get('player', {}); blade_l = fmt(p.get('blade_len')) + (' *' if nm in ('93G', '94G') else '')
    for c, t in zip(cols, (nm, fmt(p.get('shaft_len')), '%.2f n=%d' % (p['shaft_width']['median'], p['shaft_width']['n']) if p.get('shaft_width') else '-', blade_l, fmt(p.get('blade_height')))): d.text((c, y), t, font=F(15), fill='white')
    y += 26
d.text((12, y + 4), '* Genesis has no tape: its blade length is set from 94S, not measured.', font=F(15), fill=(200, 200, 210))
out.crop((0, 0, W, y + 32)).save(os.path.join(ROOT, 'samples/100_stick_parts.png')); print(out.size, [(n, f) for n, g, f, _ in tiles])
