"""Before/after sample 50: 94S guide on 94G (and 93G) frames 2 and 3.

Before: census-unmapped Genesis 35, 37, 40, 45 stayed on zone-view identity
colours, so pants went sky-blue / orange, waist stripes white, jersey dark
navy — the SNES guide looked corrupted. After: brightness steps of the
confirmed part hues. At most 1000 px wide; big high-contrast labels; never
red beside green in the labels.
"""
import os, json, base64
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '50_snesguide_on_genesis.png')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def F(n):
    return ImageFont.truetype(FONT, n)

def load_frames(path):
    return json.load(open(path))['frames']

def decode(fr, fid):
    v = fr[str(fid)]
    return v['w'], v['h'], list(base64.b64decode(v['b64']))

gz = {e['index']: e['rgb'] for e in json.load(open(os.path.join(ROOT, 'zones/genesis94.json')))['entries']}
locked = json.load(open(os.path.join(ROOT, 'palettes/locked_stock.json')))['games']['94G']['colours']
obj = json.load(open(os.path.join(ROOT, 'palettes/object_palettes.json')))['games']['94G']['colours']
port = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'palettes/port_snesguide_to_94g.json')))['colours'].items()}

# Pre-fix port: only the census + locked + pants 36 = SNES 36, as in PR #235.
old_port = {
    33: [52, 52, 52], 34: [0, 0, 0], 36: [72, 72, 72],
    38: [206, 144, 144], 39: [172, 116, 116],
    41: [216, 216, 216], 42: [36, 36, 252],
    43: [108, 108, 252], 44: [144, 144, 252],
    46: [206, 144, 87], 47: [87, 144, 172],
}

def pal_of(overrides):
    pal = [[90, 90, 90] for _ in range(256)]
    for i, c in gz.items():
        pal[i] = list(c)
    for i, c in overrides.items():
        pal[i] = list(c)
    for k, v in obj.items():
        i = int(k)
        if i == 0 or 32 <= i <= 47:
            continue
        pal[i] = list(v)
    for k, v in locked.items():
        pal[int(k)] = list(v)
    pal[32] = [24, 26, 32]  # transparent-ish hole if present
    return pal

def sprite(w, h, px, pal, scale, trans=32):
    im = Image.new('RGB', (w * scale, h * scale), (16, 18, 24))
    p = im.load()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            if v == trans or v == 0:
                c = (28, 32, 40)
            else:
                c = tuple(pal[v])
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = c
    return im

def outline(im, color=(255, 255, 255), t=2):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(t):
        d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=color)
    return im

BG = (16, 18, 24)
TITLE = (255, 230, 80)
SUB = (240, 240, 240)
CYAN = (80, 220, 255)
ORANGE = (255, 170, 60)
WHITE = (255, 255, 255)
INK = (16, 16, 16)

before_pal = pal_of(old_port)
after_pal = pal_of(port)

g94 = load_frames(os.path.join(ROOT, 'frames/94g.frames.json'))
g93 = load_frames(os.path.join(ROOT, 'frames/93g.anim.frames.json'))
frames = {
    ('94G', 2): decode(g94, 2),
    ('94G', 3): decode(g94, 3),
    ('93G', 2): decode(g93, 2),
    ('93G', 3): decode(g93, 3),
}

SCALE = 6
W = 1000
PAD = 16
im = Image.new('RGB', (W, 1180), BG)
d = ImageDraw.Draw(im)
y = PAD
d.text((PAD, y), '94S guide on Genesis: zone-view fallbacks made it look corrupted', font=F(22), fill=TITLE)
y += 30
d.text((PAD, y), 'Unmapped 35 / 37 / 40 / 45 were sky-blue, orange, white and navy. They now take the SNES-guide part hues.', font=F(14), fill=ORANGE)
y += 24
d.text((PAD, y), '94G and 93G frames 2 and 3 (from 1)  •  the only SNES mode on Genesis is the 94S guide  •  pixel data unchanged', font=F(13), fill=CYAN)
y += 28

# --- sprites: two columns (before / after), two games ---
def blit_pair(x, y, game, fid, pal, scale=SCALE):
    w, h, px = frames[(game, fid)]
    s = outline(sprite(w, h, px, pal, scale))
    im.paste(s, (x, y))
    return s.size

# Column headers
col_w = 230
x_before = PAD
x_after = PAD + 460
d.text((x_before, y), 'BEFORE  (zone-view leftovers)', font=F(16), fill=ORANGE)
d.text((x_after, y), 'AFTER  (part-hue steps)', font=F(16), fill=CYAN)
y += 24

# 94G row
row_y = y
d.text((PAD, row_y), '94G', font=F(16), fill=TITLE)
spr_y = row_y + 22
# before 2, 3
w2, _ = blit_pair(x_before, spr_y, '94G', 2, before_pal)
w3, h3 = blit_pair(x_before + w2 + 10, spr_y, '94G', 3, before_pal)
d.text((x_before, spr_y + h3 + 4), '#2', font=F(14), fill=WHITE)
d.text((x_before + w2 + 10, spr_y + h3 + 4), '#3', font=F(14), fill=WHITE)
w2a, _ = blit_pair(x_after, spr_y, '94G', 2, after_pal)
w3a, _ = blit_pair(x_after + w2a + 10, spr_y, '94G', 3, after_pal)
d.text((x_after, spr_y + h3 + 4), '#2', font=F(14), fill=WHITE)
d.text((x_after + w2a + 10, spr_y + h3 + 4), '#3', font=F(14), fill=WHITE)

# 93G row (same pixels; still shown)
y = spr_y + h3 + 28
d.text((PAD, y), '93G  (frames 2 and 3 are the same pixels as 94G; same zones and the same port)', font=F(14), fill=SUB)
spr_y = y + 22
blit_pair(x_before, spr_y, '93G', 2, before_pal)
_, h3b = blit_pair(x_before + w2 + 10, spr_y, '93G', 3, before_pal)
d.text((x_before, spr_y + h3b + 4), '#2', font=F(14), fill=WHITE)
d.text((x_before + w2 + 10, spr_y + h3b + 4), '#3', font=F(14), fill=WHITE)
blit_pair(x_after, spr_y, '93G', 2, after_pal)
blit_pair(x_after + w2a + 10, spr_y, '93G', 3, after_pal)
d.text((x_after, spr_y + h3b + 4), '#2', font=F(14), fill=WHITE)
d.text((x_after + w2a + 10, spr_y + h3b + 4), '#3', font=F(14), fill=WHITE)

# --- swatches ---
y = spr_y + h3b + 36
d.text((PAD, y), 'Genesis zones that were wrong, and the locked colours that already stayed correct', font=F(15), fill=TITLE)
y += 24

SWATCHES = [
    (35, 'pants dark'),
    (36, 'pants medium'),
    (37, 'pants light'),
    (40, 'stripe / waist dark'),
    (45, 'jersey dark'),
]
LOCKED_SW = [
    (33, 'skate blade'),
    (34, 'black'),
    (38, 'skin light'),
    (39, 'skin dark'),
    (46, 'stick'),
    (47, 'shadow'),
]

def swatch_row(items, y, show_before):
    x = PAD
    box = 28
    for idx, *rest in items:
        label = rest[0]
        d.rectangle([x, y, x + box, y + box], fill=tuple(before_pal[idx]) if show_before else tuple(after_pal[idx]), outline=WHITE)
        if show_before:
            d.rectangle([x + box + 4, y, x + box + 4 + box, y + box], fill=tuple(after_pal[idx]), outline=WHITE)
            cap_x = x + 2 * box + 10
        else:
            cap_x = x + box + 8
        d.text((cap_x, y), str(idx), font=F(14), fill=TITLE)
        d.text((cap_x, y + 16), label, font=F(11), fill=SUB)
        x += 190 if show_before else 155
        if x > W - 170:
            x = PAD
            y += 42
    return y + 42

d.text((PAD, y), 'BEFORE  then  AFTER   (left swatch is the old colour)', font=F(13), fill=ORANGE)
y += 20
y = swatch_row(SWATCHES, y, True)
d.text((PAD, y), 'Locked stock (identical in every mode, including the 94S guide)', font=F(13), fill=CYAN)
y += 20
y = swatch_row([(i, n) for i, n in LOCKED_SW], y, False)

# footer
d.text((PAD, y + 4), 'Root cause: port_snesguide_to_94g left 35, 37, 40, 45 unmapped. Not a frame-data bug. 93G uses the same Genesis zones and port.', font=F(12), fill=CYAN)

# crop trailing empty space
bbox_bottom = y + 28
if bbox_bottom < im.size[1]:
    im = im.crop((0, 0, W, bbox_bottom))
im.save(OUT)
print('wrote', OUT, im.size)
