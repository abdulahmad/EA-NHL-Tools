"""Before/after sample 46: 95 PC shadow + helmet, and 94S pants/socks under the PC guide port.

95 PC SPAskate S frame 61 (PC numbering from 0) with the 94S guide ported to PC, plus
94S SPAskate S frame 61 (SNES numbering from 1) with the 95 PC guide ported to 94S,
and 95 PC frames 61-64 (PC numbering from 0) showing eyes (140 brown, 64 black).
At most 1000 px wide; big high-contrast labels; never red beside green.
"""
import os, json, base64
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '46_95pc_shadow_helmet.png')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def F(n):
    return ImageFont.truetype(FONT, n)

def load_frames(path):
    return json.load(open(path))['frames']

def decode(fr, fid):
    v = fr[str(fid)]
    return v['w'], v['h'], list(base64.b64decode(v['b64']))

def rgb_list(entries):
    return {e['index']: e['rgb'] for e in entries}

pc_zones = rgb_list(json.load(open(os.path.join(ROOT, 'zones/pc95.json')))['entries'])
s_zones = rgb_list(json.load(open(os.path.join(ROOT, 'zones/snes94.json')))['entries'])
s2p = json.load(open(os.path.join(ROOT, 'palettes/port_snesguide_to_95pc.json')))
p2s = json.load(open(os.path.join(ROOT, 'palettes/port_pcguide_to_94s.json')))
obj = json.load(open(os.path.join(ROOT, 'palettes/object_palettes.json')))['games']['95PC']['colours']
locked = json.load(open(os.path.join(ROOT, 'palettes/locked_stock.json')))['games']['95PC']['colours']

# --- 95 PC pals: after = current files; before = revert this PR's port / shadow fixes ---
def pal256(base, overrides, trans=255):
    pal = [[0, 0, 0, 255] for _ in range(256)]
    for i in range(256):
        if i == trans:
            pal[i] = [24, 26, 32, 0]
            continue
        c = overrides.get(i) or base.get(i)
        if c:
            pal[i] = list(c) + [255]
    return pal

pc_after = {}
pc_after.update(pc_zones)
for k, v in s2p['colours'].items():
    pc_after[int(k)] = v
for k, v in obj.items():
    pc_after[int(k)] = v
for k, v in locked.items():
    pc_after[int(k)] = v

pc_before = dict(pc_after)
pc_before[191] = pc_zones[191]          # zone-view yellow
pc_before[82] = [128, 0, 0]             # raw RINKPAL
pc_before[88] = [64, 0, 0]
pc_before[177] = pc_zones[177]          # unmapped magenta
pc_before[180] = pc_zones[180]
pc_before[181] = [144, 144, 252]        # was SNES 44 via census
pc_before[182] = [108, 108, 252]        # was SNES 43
pc_before[183] = pc_zones[183]          # unmapped cream
# eyes / skin: previous tagger used HOMEPALS->RINKPAL (140 = 74 = 160,64,64)
for i in range(128, 144):
    pc_before[i] = pc_zones[i]

s_after = dict(s_zones)
for k, v in p2s['colours'].items():
    s_after[int(k)] = v
s_before = dict(s_after)
s_before[36] = s_zones[36]              # unmapped grey
s_before[37] = [185, 185, 255]          # jersey medium PC 166
s_before[40] = s_zones[40]              # unmapped white
s_before[42] = s_zones[42]              # unmapped blue

pc_fr = load_frames(os.path.join(ROOT, 'frames/95pc.frames.json'))
s_fr = load_frames(os.path.join(ROOT, 'frames/94s.anim.frames.json'))
pc_w, pc_h, pc_px = decode(pc_fr, 61)
s_w, s_h, s_px = decode(s_fr, 61)

BG = (16, 18, 24)
TITLE = (255, 230, 80)
SUB = (240, 240, 240)
CYAN = (80, 220, 255)
ORANGE = (255, 170, 60)
GRID = (70, 78, 92)
AXIS = (230, 230, 230)
OUTLINE = (255, 255, 255)

def render(px, w, h, pal, scale, marks=None, axis=True):
    """Indexed sprite enlarged with an x/y grid. marks = set of (x,y) to outline."""
    ax = 22 if axis else 2
    img = Image.new('RGB', (ax + w * scale + 2, ax + h * scale + 2), BG)
    dr = ImageDraw.Draw(img)
    font = F(11)
    for y in range(h):
        for x in range(w):
            i = px[y * w + x]
            c = pal.get(i, [24, 26, 32])
            if i == 255 or (isinstance(c, list) and len(c) > 3 and c[3] == 0):
                col = (24, 26, 32)
            else:
                col = tuple(c[:3])
            x0, y0 = ax + x * scale, ax + y * scale
            dr.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=col)
            if marks and (x, y) in marks:
                dr.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], outline=OUTLINE, width=2)
    # grid
    for x in range(w + 1):
        X = ax + x * scale
        dr.line([(X, ax), (X, ax + h * scale)], fill=GRID, width=1)
    for y in range(h + 1):
        Y = ax + y * scale
        dr.line([(ax, Y), (ax + w * scale, Y)], fill=GRID, width=1)
    if not axis:
        return img
    # axis numbers every 2
    for x in range(0, w, 2):
        t = str(x)
        bbox = dr.textbbox((0, 0), t, font=font)
        tw = bbox[2] - bbox[0]
        dr.text((ax + x * scale + (scale - tw) // 2, 6), t, font=font, fill=AXIS)
    for y in range(0, h, 2):
        t = str(y)
        bbox = dr.textbbox((0, 0), t, font=font)
        th = bbox[3] - bbox[1]
        dr.text((4, ax + y * scale + (scale - th) // 2 - 1), t, font=font, fill=AXIS)
    return img

def swatch(dr, x, y, w, h, rgb, label):
    dr.rectangle([x, y, x + w, y + h], fill=tuple(rgb[:3]), outline=(255, 255, 255), width=2)
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    ink = (16, 18, 24) if lum > 140 else (255, 255, 255)
    f = F(13)
    bb = dr.textbbox((0, 0), label, font=f)
    tw = bb[2] - bb[0]
    dr.text((x + max(4, (w - tw) // 2), y + (h - 16) // 2), label, font=f, fill=ink)

def pair_swatches(dr, x, y, sw, sh, lab, b, a, bl, al):
    """One labelled pair; captions stack under the pair so they cannot overlap."""
    dr.text((x, y), lab, font=F(14), fill=SUB)
    y += 20
    swatch(dr, x, y, sw, sh, b, 'before')
    swatch(dr, x + sw + 10, y, sw, sh, a, 'after')
    y += sh + 4
    dr.text((x, y), 'before: ' + bl, font=F(13), fill=ORANGE)
    y += 17
    dr.text((x, y), 'after:  ' + al, font=F(13), fill=CYAN)
    return y + 14

W = 1000
# layout constants
SCALE_PC, SCALE_S = 12, 11
pc_marks = {(x, y) for y in range(pc_h) for x in range(pc_w) if pc_px[y * pc_w + x] == 191}
pc_before_img = render(pc_px, pc_w, pc_h, pc_before, SCALE_PC, pc_marks)
pc_after_img = render(pc_px, pc_w, pc_h, pc_after, SCALE_PC, pc_marks)
s_marks = {(x, y) for y in range(s_h) for x in range(s_w) if s_px[y * s_w + x] in (36, 37, 40, 42)}
s_before_img = render(s_px, s_w, s_h, s_before, SCALE_S)
s_after_img = render(s_px, s_w, s_h, s_after, SCALE_S)

# measure
top = 118
gap = 18
row1_h = pc_before_img.height
row2_y = top + row1_h + 86
row2_h = s_before_img.height
H = row2_y + row2_h + 500
img = Image.new('RGB', (W, H), BG)
dr = ImageDraw.Draw(img)

fT, fH, fS = F(22), F(18), F(14)
dr.text((16, 8), '95 PC ports  ·  before / after', font=fT, fill=TITLE)
dr.text((16, 38), 'SPAskate  ·  direction S   ·   left = before (wrong)   ·   right = after (fixed)', font=fS, fill=SUB)
dr.text((16, 58), 'White outline on the 95 PC frame marks the three helmet-dark dots (index 191).', font=fS, fill=SUB)
dr.text((16, 78), 'Labels are yellow / cyan / white (no red-next-to-green). Grid is x / y of the sprite.', font=fS, fill=SUB)

# row 1 title
dr.text((16, top - 28), '1.  95 PC frame 61  (numbering from 0)   ·   94S guide ported to PC', font=fH, fill=CYAN)
x1 = 12
img.paste(pc_before_img, (x1, top))
dr.text((x1 + 28, top + pc_before_img.height + 4), 'BEFORE', font=fH, fill=ORANGE)
x2 = x1 + pc_before_img.width + gap
img.paste(pc_after_img, (x2, top))
dr.text((x2 + 28, top + pc_after_img.height + 4), 'AFTER', font=fH, fill=CYAN)

# palette column row 1
px0 = x2 + pc_after_img.width + 16
py = top - 4
dr.text((px0, py), 'Palette  ·  95 PC', font=fH, fill=TITLE)
py += 26
sw, sh = 90, 32
for lab, b, a, bl, al in [
    ('82  shadow', pc_before[82], pc_after[82], 'raw RINKPAL maroon', 'slot 99  (64, 160, 224)'),
    ('190  helmet MEDIUM', pc_before[190], pc_after[190], 'already SNES 43', 'unchanged'),
    ('191  helmet DARK', pc_before[191], pc_after[191], 'zone-view yellow', 'SNES 45  (72, 72, 252)'),
]:
    py = pair_swatches(dr, px0, py, sw, sh, lab, b, a, bl, al)

# row 2
dr.text((16, row2_y - 28), '2.  94S frame 61  (numbering from 1)   ·   95 PC guide ported to SNES', font=fH, fill=CYAN)
img.paste(s_before_img, (x1, row2_y))
dr.text((x1 + 28, row2_y + s_before_img.height + 4), 'BEFORE', font=fH, fill=ORANGE)
img.paste(s_after_img, (x2, row2_y))
dr.text((x2 + 28, row2_y + s_after_img.height + 4), 'AFTER', font=fH, fill=CYAN)

px0 = x2 + s_after_img.width + 16
py = row2_y - 4
dr.text((px0, py), 'Palette  ·  94S', font=fH, fill=TITLE)
py += 26
sw, sh = 90, 28
for lab, b, a, bl, al in [
    ('36  pants', s_before[36], s_after[36], 'zone-view grey', 'PC 180  (255, 0, 255)'),
    ('37  socks base', s_before[37], s_after[37], 'jersey blue (PC 166)', 'PC 182  (240, 240, 195)'),
    ('40  top sock stripe', s_before[40], s_after[40], 'zone-view white', 'PC 185  (75, 75, 150)'),
    ('42  bottom sock stripe', s_before[42], s_after[42], 'zone-view blue', 'PC 188  (211, 105, 47)'),
]:
    py = pair_swatches(dr, px0, py, sw, sh, lab, b, a, bl, al)

# row 3: frames 61-64 eyes (PC numbering from 0, same as Studio)
row3_y = row2_y + row2_h + 56
dr.text((16, row3_y - 28), '3.  95 PC frames 61-64  (from 0, same as Studio)   ·   eyes', font=fH, fill=CYAN)
fid_list = [61, 62, 63, 64]
SCALE_E = 7
x = 16
row3_h = 0
for fid in fid_list:
    w,h,px = decode(pc_fr, fid)
    marks = {(xx, yy) for yy in range(min(8, h)) for xx in range(w)
             if px[yy * w + xx] == (140 if fid < 64 else 0)}
    imf = render(px, w, h, pc_after, SCALE_E, marks, axis=False)
    img.paste(imf, (x, row3_y))
    lab = '%d'%fid + ('  ·  index 140' if fid < 64 else '  ·  index 0 (black)')
    dr.text((x + 4, row3_y + imf.height + 4), lab, font=F(14), fill=CYAN if fid < 64 else SUB)
    row3_h = max(row3_h, imf.height)
    x += imf.width + 16
# 140 swatches under the frames, full width, no overlap
sy = row3_y + row3_h + 28
dr.text((16, sy), '140  eyes', font=F(16), fill=TITLE)
pair_swatches(dr, 140, sy, 90, 32, '', pc_before[140], pc_after[140],
              'HOMEPALS slot 74  (160, 64, 64)  —  not the brown in Studio',
              'Studio createjerseyShadowfixed  (96, 56, 28)')

# footer
# footer
# footer
foot = H - 72
dr.text((16, foot), 'Shadow source: HOMEPALS map 82,88 -> 99, RINKPAL 99 = (64,160,224), Studio rinkpalShadowfixed.act.', font=F(13), fill=SUB)
dr.text((16, foot + 18), 'Helmet 191 was dropped (Genesis 45 has no unique SNES map). 41 has no sock and stays on the census.', font=F(13), fill=SUB)
dr.text((16, foot + 34), 'Eyes: frames 61-63 use index 140 (Studio createjersey 96,56,28). Frame 64 uses index 0 (black).', font=F(13), fill=SUB)

# safety: width
assert img.size[0] <= 1000, img.size
img.save(OUT)
print('wrote', OUT, img.size)
