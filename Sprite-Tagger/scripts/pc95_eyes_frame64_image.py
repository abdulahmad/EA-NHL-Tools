"""Evidence sample 47: 95 PC frame 64 eye pixels are stored and drawn as index 0 (black).

Decoded from ISO 050_099.PPV tag 0064 with the same signed-count RLE as the
VGA blitter. Neighbours 61-63 and 65 use literal 140 (brown). Index 0 is not
transparent (the blitter skips only 0xFF). DrawSprite remaps via byte_D42E4
with HOMEPALS map[0]=0, and LoadTeamPalette / SetPalette768 put RINKPAL[0]
(0,0,0) in the DAC, so the game plots those two pixels black.

At most 1000 px wide; big high-contrast labels; never red beside green.
"""
import os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '47_95pc_eyes_frame64.png')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
ISO = Path('/workspace/nhl95iso/iso')
EX = '/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/tools'

sys.path.insert(0, EX)
import ppv95  # noqa: E402

def F(n):
    return ImageFont.truetype(FONT, n)

def load_iso_frames(*fids):
    banks = {}
    out = {}
    for fid in fids:
        bank = ISO / ('000_049.PPV' if fid < 50 else '050_099.PPV')
        if bank not in banks:
            banks[bank] = ppv95.parse(bank.read_bytes())
        pic = next(p for p in banks[bank]['pics'] if p['tag'] == f'{fid:04d}')
        out[fid] = pic
    return out

pics = load_iso_frames(61, 62, 63, 64, 65)

import json
locked = json.load(open(os.path.join(ROOT, 'palettes/locked_stock.json')))['games']['95PC']['colours']
obj = json.load(open(os.path.join(ROOT, 'palettes/object_palettes.json')))['games']['95PC']['colours']
zones = {e['index']: e['rgb'] for e in json.load(open(os.path.join(ROOT, 'zones/pc95.json')))['entries']}

# Display palette: locked stock (createjersey 128-143, 140 brown) + rink objects + zones.
# Transparent 255 is a light ice tone so equipment black (0) is obvious.
ICE = (200, 220, 232)
pal = {}
pal.update(zones)
pal.update({int(k): v for k, v in obj.items()})
pal.update({int(k): v for k, v in locked.items()})
pal[0] = [0, 0, 0]  # RINKPAL[0] * 4; HOMEPALS map[0] = 0

def rgba_of(i):
    if i == 255:
        return ICE + (255,)
    c = pal.get(i, [0, 0, 0])
    return (c[0], c[1], c[2], 255)

def sprite_img(pic, scale):
    w, h, px = pic['w'], pic['h'], pic['pixels']
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    p = im.load()
    for y in range(h):
        for x in range(w):
            p[x, y] = rgba_of(px[y * w + x])
    return im.resize((w * scale, h * scale), Image.NEAREST)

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
MAGENTA = (230, 140, 255)
WHITE = (255, 255, 255)
GRID = (50, 58, 70)
AXIS = (230, 230, 230)
INK = (20, 16, 10)
BROWN_LAB = (255, 200, 140)
BLACK_LAB = (255, 230, 80)

W = 1000
# Layout constants
PAD = 18
SCALE = 6
CELL = 26
CAPTION_H = 72
PATH_H = 280
# Face crop windows (full-sprite coords)
CROPS = {
    63: (3, 0, 15, 9),   # x0,y0,x1,y1 exclusive
    64: (3, 0, 15, 9),
}
EYES = {
    61: [(7, 4), (9, 4)],
    62: [(18, 4), (20, 4)],
    63: [(9, 4), (11, 4)],
    64: [(7, 4), (9, 4)],
    65: [(3, 4), (5, 4)],
}

# Measure
title_h = 86
max_spr_h = max(pics[f]['h'] * SCALE for f in (61, 62, 63, 64, 65))
sprite_row_h = 22 + max_spr_h + CAPTION_H
grid_h = 9 * CELL + 44 + 70
path_h = PATH_H
H = PAD + title_h + 8 + sprite_row_h + 10 + grid_h + 12 + path_h + PAD

im = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(im)

y = PAD
d.text((PAD, y), '95 PC eyes, frame 64: the game draws BLACK', font=F(26), fill=TITLE)
y += 34
d.text((PAD, y), 'ISO 050_099.PPV  •  PC frames numbered from 0 (same as Studio)  •  pixel data unchanged', font=F(14), fill=SUB)
y += 22
d.text((PAD, y), 'Verdict: stored index 0, remap[0] = 0, DAC[0] = (0,0,0). Not transparent. Not a tagger or Studio bug.', font=F(15), fill=ORANGE)
y += 30

# --- sprite row 61-65 ---
xs = [PAD]
# precompute widths
sprs = []
for fid in (61, 62, 63, 64, 65):
    s = outline(sprite_img(pics[fid], SCALE))
    sprs.append((fid, s))
gap = 14
total_sw = sum(s.size[0] for _, s in sprs) + gap * 4
x = PAD + max(0, (W - 2 * PAD - total_sw) // 2)
row_top = y
d.text((PAD, y - 2), 'SPAskate direction S  (PCSPA@1490 slot 4): frames 61-64, 10 ticks each at 60 Hz', font=F(13), fill=CYAN)
y += 20
base_y = y
cap_y = base_y + max_spr_h + 6
for fid, s in sprs:
    # align every sprite to the common bottom so captions share one band
    sy = base_y + (max_spr_h - s.size[1])
    im.paste(s, (x, sy), s)
    eyes = EYES[fid]
    pic = pics[fid]
    idx = pic['pixels'][eyes[0][1] * pic['w'] + eyes[0][0]]
    # yellow boxes on eye pixels
    for ex, ey in eyes:
        bx = x + ex * SCALE
        by = sy + ey * SCALE
        d.rectangle([bx, by, bx + SCALE, by + SCALE], outline=TITLE, width=2)
    tw = s.size[0]
    def clipped(text, font, fill, yy):
        # keep captions inside this column
        bbox = d.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] > tw - 2:
            # shrink font once
            font = F(11)
        d.text((x, yy), text, font=font, fill=fill)
    clipped(f'frame {fid}', F(16), TITLE if fid == 64 else WHITE, cap_y)
    if idx == 140:
        clipped('140 brown  (96, 56, 28)', F(12), BROWN_LAB, cap_y + 20)
        clipped(f'{eyes[0]}  {eyes[1]}', F(11), CYAN, cap_y + 38)
    elif idx == 0:
        clipped('0 BLACK  (0, 0, 0)', F(12), TITLE, cap_y + 20)
        clipped('no 140 on this frame', F(11), ORANGE, cap_y + 38)
    x += s.size[0] + gap

y = base_y + sprite_row_h

# --- face grids ---
d.text((PAD, y), 'Face crop with x/y grid and the raw stored index in every cell   (ISO decode = tagger cache)', font=F(14), fill=CYAN)
y += 44

def draw_grid(fid, left, top, title, title_col):
    x0, y0, x1, y1 = CROPS[fid]
    pic = pics[fid]
    w, px = pic['w'], pic['pixels']
    cols, rows = x1 - x0, y1 - y0
    # axis gutter
    gx, gy = 28, 18
    gw, gh = gx + cols * CELL, gy + rows * CELL
    # background panel
    d.rectangle([left - 6, top - 22, left + gw + 6, top + gh + 36], fill=(10, 12, 16), outline=(80, 88, 104))
    d.text((left, top - 20), title, font=F(14), fill=title_col)
    # axis numbers
    for i, xx in enumerate(range(x0, x1)):
        d.text((left + gx + i * CELL + 4, top + gy - 16), str(xx), font=F(10), fill=AXIS)
    for i, yy in enumerate(range(y0, y1)):
        d.text((left + 2, top + gy + i * CELL + 5), str(yy), font=F(10), fill=AXIS)
    eye_set = set(EYES[fid])
    for r, yy in enumerate(range(y0, y1)):
        for c, xx in enumerate(range(x0, x1)):
            v = px[yy * w + xx]
            cx = left + gx + c * CELL
            cy = top + gy + r * CELL
            fill = rgba_of(v)[:3]
            d.rectangle([cx, cy, cx + CELL - 1, cy + CELL - 1], fill=fill, outline=GRID)
            if (xx, yy) in eye_set:
                d.rectangle([cx, cy, cx + CELL - 1, cy + CELL - 1], outline=TITLE, width=3)
            # label colour: light text on dark cells, dark text on light cells
            lum = fill[0] * 0.3 + fill[1] * 0.59 + fill[2] * 0.11
            ink = WHITE if lum < 110 else INK
            if v == 255:
                lab = '.'
                ink = (90, 110, 130)
            else:
                lab = str(v)
            # center
            bbox = d.textbbox((0, 0), lab, font=F(11))
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            d.text((cx + (CELL - tw) / 2 - 1, cy + (CELL - th) / 2 - 2), lab, font=F(11), fill=ink)
    # footer under this grid
    if fid == 64:
        foot = 'RLE literal 0x00 at (7,4) and (9,4)  •  on-screen (0,0,0)'
    else:
        foot = 'RLE literal 140 at (9,4) and (11,4)  •  on-screen (96,56,28)'
    d.text((left, top + gh + 8), foot, font=F(12), fill=title_col)
    return gh + 36

g1x = PAD
g2x = PAD + 490
gh = draw_grid(63, g1x, y, 'Frame 63  (neighbour)  eyes = 140 brown', BROWN_LAB)
draw_grid(64, g2x, y, 'Frame 64  eyes = 0 BLACK  (what the game draws)', TITLE)
y += gh + 10

# --- draw path panel ---
d.rectangle([PAD - 4, y, W - PAD + 4, y + path_h - 8], fill=(10, 12, 16), outline=(80, 88, 104))
def wrap_line(text, font, max_w):
    words = text.split(' ')
    rows, cur = [], ''
    for w in words:
        trial = w if not cur else cur + ' ' + w
        if d.textbbox((0, 0), trial, font=font)[2] <= max_w:
            cur = trial
        else:
            if cur:
                rows.append(cur)
            cur = w
    if cur:
        rows.append(cur)
    return rows or ['']

tx = PAD + 10
ty = y + 8
max_tw = W - PAD - tx - 6
d.text((tx, ty), 'Draw path in HOCKEY.EXE / the 95 PC C port  (frame 64 eye pixels)', font=F(15), fill=TITLE)
ty += 22
lines = [
    (WHITE, '1. ISO 050_099.PPV tag 0064 is a type-251 SPIT picture. Same signed-count RLE as the VGA blitter: count 0 ends the sprite; count > 0 repeats the next colour (skip only if colour is 0xFF); count < 0 is literals.'),
    (ORANGE,'2. Row 4 of frame 64 is a 10-byte literal run (description 0xF6 = signed -10) at picture offset 54:  [156, 157, 165, 133, 0, 133, 0, 135, 162, 162]. The two 0 bytes are the eye holes, not 0xFF.'),
    (WHITE, '3. DrawSprite (pal >= 0) calls sub_B4DD4 to copy the 256-byte team remap (byte_DC9D8 home / byte_DC8D8 away) into byte_D42E4 (rep movsd ecx=0x40). HOMEPALS map[0] = 0 in all 28 team records. The away low half is the same.'),
    (CYAN,  '4. Remapped blitter sub_B4E50, literal path loc_B4F1F / loc_B4F2A: lodsb; al = byte_D42E4[al]; stosb. No skip for colour 0. Only a positive run whose colour is 0xFF jumps to loc_B4EFB (add edi, ecx).'),
    (WHITE, '5. LoadTeamPalette (matched at 673C5) + SetPalette768 / sub_B4B88 write RINKPAL Pal30 to DAC[0..127]. RINKPAL[0] = (0,0,0) after the 6-bit v*4 scale. Final on-screen colour of those two pixels: black.'),
    (ORANGE,'Census: 385 of 1134 player frames contain 140; a typical visible face has two 140 literals. Frame 64 has none. 0-coded eyes in a helmeted face slot are rare. Tagger 95pc.frames.json matches the ISO byte-for-byte.'),
    (CYAN,  'Studio lib/pc95.js: the blitter skips 255; index 0 is equipment black. Tagger and Studio already match the game. No frame or pixel data was changed.'),
]
font = F(12)
for col, line in lines:
    for row in wrap_line(line, font, max_tw):
        d.text((tx, ty), row, font=font, fill=col)
        ty += 15
    ty += 2
print('path text ended at', ty, 'panel bottom', y + path_h - 8)

im.save(OUT)
print('wrote', OUT, im.size)
