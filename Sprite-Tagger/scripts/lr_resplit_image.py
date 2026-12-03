"""Sample 98: before / after of the L/R overlap pass. Player's right = sky blue, left = orange (colour-blind safe, no red/green)."""
import os, sys, json, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K
from PIL import Image, ImageDraw, ImageFont
ROOT = K.ROOT; F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
BLUE, ORG = (86, 180, 233), (230, 159, 0)
ch = json.load(open('/workspace/gskel/lr_changes.json'))
pick = []
for base in ['glove', 'skate', 'arm_stripe', 'sock_stripe', 'pant_stripe']:
    c = sorted([c for c in ch if c['base'] == base], key=lambda c: -(c['err_old'] - c['err_new']))
    if c: pick.append(c[0])
def crop(c, which):
    g, f = c['g'], c['f']; fr = K.frames(g)['frames'][f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64']); tr = K.frames(g)['transparent']
    reg = {}
    for s, cells in c[which].items():
        for i in cells: reg[i] = BLUE if s.endswith('_R') else ORG
    ys = [i // w for i in reg]; xs = [i % w for i in reg]
    x0, x1, y0, y1 = max(0, min(xs) - 12), min(w, max(xs) + 13), max(0, min(ys) - 10), min(h, max(ys) + 11)
    S = 12; im = Image.new('RGB', ((x1 - x0) * S, (y1 - y0) * S), (24, 28, 36)); d = ImageDraw.Draw(im)
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = y * w + x
            if px[i] != tr: d.rectangle([(x - x0) * S, (y - y0) * S, (x - x0 + 1) * S - 1, (y - y0 + 1) * S - 1], fill=(110, 114, 124))
            if i in reg: d.rectangle([(x - x0) * S + 1, (y - y0) * S + 1, (x - x0 + 1) * S - 2, (y - y0 + 1) * S - 2], fill=reg[i])
    return im
W = 1000; rows = []
for c in pick:
    a, b = crop(c, 'old'), crop(c, 'new'); sc = min(1, 440 / max(a.width, b.width, 1)); a, b = [i.resize((max(1, int(i.width * sc)), max(1, int(i.height * sc))), Image.NEAREST) for i in (a, b)]
    rows.append((c, a, b))
H = 120 + sum(max(a.height, b.height) + 62 for _, a, b in rows)
out = Image.new('RGB', (W, H), (24, 28, 36)); d = ImageDraw.Draw(out)
d.text((12, 8), 'Left/right overlap pass: before | after', font=F(26), fill='white')
d.text((12, 46), 'Only the pixels of the two parts move. Sky blue = player\'s right, orange = player\'s left.', font=F(17), fill=(240, 228, 66))
d.text((12, 72), 'Moved only when the 3D joints, the neighbouring SPF steps and part adjacency all agree.', font=F(17), fill=(240, 228, 66))
y = 106
for c, a, b in rows:
    d.text((12, y), '%s #%s  %s: %s, %d px moved, error %.1f -> %.1f px' % (c['g'].upper(), c['f'], c['base'].replace('_', ' '), c['kind'], c['moved'], c['err_old'], c['err_new']), font=F(19), fill='white')
    y += 30; h = max(a.height, b.height)
    out.paste(a, (12, y)); out.paste(b, (510, y)); d.text((14, y + h + 2), 'before', font=F(18), fill=(200, 200, 210)); d.text((512, y + h + 2), 'after', font=F(18), fill=(200, 200, 210)); y += h + 32
out.crop((0, 0, W, y + 6)).save(os.path.join(ROOT, 'samples/98_lr_overlap_resplit.png')); print([ (c['g'], c['f'], c['base']) for c, _, _ in rows], out.size)
