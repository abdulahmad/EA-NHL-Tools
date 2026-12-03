#!/usr/bin/env python3
"""Review sheets for the 95 PC joint centres (joints95.py).

Each frame is enlarged with an x/y grid: a clean sprite beside the same sprite with the
joints and bones drawn on. Both copies are centred in their columns. At most 1000 px wide.
Sprites use Abdul's 95 PC palette. Markers are not red or green (those already sit next to
each other on the sleeves and the yoke). Labels are large. Frame pixels are not modified.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import joints95 as J

OUT = os.path.join(J.ROOT, 'docs', 'joints95')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
CELL = 10
# shapes differ so a marker is readable without its colour. No red, no green.
MARK = {
    'head': dict(fill=(255, 255, 255), shape='circle', label='Hd'),
    'neck': dict(fill=(0, 0, 0), shape='square', label='Nk'),
    'shoulder': dict(fill=(0, 90, 200), shape='triangle', label='Sh'),
    'elbow': dict(fill=(230, 159, 0), shape='diamond', label='El'),
    'wrist': dict(fill=(120, 70, 170), shape='circle', label='Wr'),
    'hip': dict(fill=(90, 50, 20), shape='square', label='Hp'),
    'knee': dict(fill=(86, 180, 233), shape='triangle', label='Kn'),
    'ankle': dict(fill=(20, 30, 80), shape='diamond', label='An'),
}
SHEETS = [
    ('01_frames_0_10_20_35.png', [0, 10, 20, 35],
     '95 PC joints  A   skate back, side, front, and NW'),
    ('02_frames_184_369_288_304.png', [184, 369, 288, 304],
     '95 PC joints  B   back control, front control, falls 288 and 304'),
    ('03_frames_306_290_407_419.png', [306, 290, 407, 419],
     '95 PC joints  C   lying face down, lying face up, goalie, goalie with pads'),
]

def font(n):
    return ImageFont.truetype(FONT, n)

def _stroke(d, xy, text, f, fill=(255, 255, 255)):
    x, y = xy
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                d.text((x + dx, y + dy), text, font=f, fill=(0, 0, 0), anchor='mm')
    d.text((x, y), text, font=f, fill=fill, anchor='mm')

def grid(px, pal, joints, cell):
    """Full-frame grid. joints=None draws the clean copy."""
    h, w = px.shape
    m = 1  # one empty cell of margin so the sprite is not cropped by the border
    gw, gh = (w + 2 * m) * cell, (h + 2 * m) * cell
    axis = 22
    im = Image.new('RGB', (gw + axis, gh + axis), (236, 236, 236))
    d = ImageDraw.Draw(im)
    fa = font(11)
    for y in range(h):
        for x in range(w):
            v = int(px[y, x])
            if v == 255:
                col = (214, 214, 214)
            else:
                col = tuple(int(c) for c in pal[v])
            x0 = axis + (x + m) * cell
            y0 = (y + m) * cell
            d.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=col, outline=(80, 80, 80))
    # axis numbers every 4 pixels, in the margin, clear of the sprite
    for x in range(0, w, 4):
        _stroke(d, (axis + (x + m) * cell + cell / 2, gh + axis / 2), str(x), fa)
    for y in range(0, h, 4):
        _stroke(d, (axis / 2, (y + m) * cell + cell / 2), str(y), fa)
    d.text((axis + gw / 2, gh + axis - 1), 'x', font=fa, fill=(0, 0, 0), anchor='mb')
    d.text((2, 2), 'y', font=fa, fill=(0, 0, 0), anchor='lt')
    if joints:
        _draw_joints(d, joints, cell, m, axis, w, h)
    return im

def _xy(j, cell, m, axis):
    return axis + j['x'] * cell + m * cell, j['y'] * cell + m * cell

def _shape(d, shape, x, y, r, fill, outline, est):
    box = [x - r, y - r, x + r, y + r]
    if shape == 'circle':
        d.ellipse(box, fill=fill, outline=outline, width=2)
    elif shape == 'square':
        d.rectangle(box, fill=fill, outline=outline, width=2)
    elif shape == 'diamond':
        d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=fill, outline=outline)
    elif shape == 'triangle':
        d.polygon([(x, y - r), (x + r, y + r * 0.8), (x - r, y + r * 0.8)], fill=fill, outline=outline)
    if est:
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255), outline=(0, 0, 0))

def _draw_joints(d, joints, cell, m, axis, w, h):
    def P(name):
        if name not in joints:
            return None
        return _xy(joints[name], cell, m, axis)
    for a, b in J.BONES:
        pa, pb = P(a), P(b)
        if pa and pb:
            d.line([pa, pb], fill=(0, 0, 0), width=5)
            d.line([pa, pb], fill=(255, 255, 255), width=2)
    fl = font(12)
    # R labels sit to the player's right side of the marker, L labels to the left
    for name, pt in joints.items():
        kind = name.split('_')[0]
        side = name[-1] if name.endswith('_R') or name.endswith('_L') else ''
        spec = MARK[kind]
        x, y = _xy(pt, cell, m, axis)
        _shape(d, spec['shape'], x, y, 7 if not pt['est'] else 6, spec['fill'], (0, 0, 0), pt['est'])
        tag = spec['label'] + side
        if side == 'R':
            lx, ly = x + 18, y
        elif side == 'L':
            lx, ly = x - 18, y
        elif kind == 'head':
            lx, ly = x, y - 16
        else:
            lx, ly = x - 18, y + 14
        lx = min(max(lx, axis + 8), axis + (w + 2 * m) * cell - 8)
        ly = min(max(ly, 10), (h + 2 * m) * cell - 8)
        _stroke(d, (lx, ly), tag, fl)

def legend(width):
    return _legend_rows(width)

def _legend_rows(width):
    im = Image.new('RGB', (width, 120), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = font(18)
    d.text((8, 2), 'Filled marker = read off the sprite.   White dot = estimated, limb hidden.', font=f, fill=(0, 0, 0))
    d.text((8, 26), 'R = player\'s right,  L = player\'s left.   Bones are white with a black edge.', font=f, fill=(0, 0, 0))
    for i, row in enumerate((('head', 'neck', 'shoulder', 'elbow'), ('wrist', 'hip', 'knee', 'ankle'))):
        x = 16
        y = 64 + i * 28
        for kind in row:
            spec = MARK[kind]
            _shape(d, spec['shape'], x + 10, y, 8, spec['fill'], (0, 0, 0), False)
            label = spec['label'] + '  ' + kind
            d.text((x + 24, y), label, font=f, fill=(0, 0, 0), anchor='lm')
            x += 24 + int(d.textlength(label, font=f)) + 36
    return im

def sheet(frames, title):
    pal = J.palette()
    W = 1000
    blocks = []
    ft = font(22)
    fc = font(18)
    for f in frames:
        rec = J.joints_of(f)
        px = J.sprite(f)
        clean = grid(px, pal, None, CELL)
        marked = grid(px, pal, rec['joints'], CELL)
        cap_h = 78
        bh = cap_h + max(clean.height, marked.height) + 8
        block = Image.new('RGB', (W, bh), (255, 255, 255))
        d = ImageDraw.Draw(block)
        hum = rec['human']
        tag = 'Abdul' if any(hum.values()) else 'auto tag'
        line = '95 PC  #%d    %s    %s    %s    (%s)' % (
            f, rec['direction'] or '?', rec['orientation'] or '?', rec['klass'], tag)
        d.text((12, 6), line, font=ft, fill=(0, 0, 0))
        d.text((W // 4, 40), 'sprite', font=fc, fill=(0, 0, 0), anchor='mt')
        d.text((3 * W // 4, 40), 'joints', font=fc, fill=(0, 0, 0), anchor='mt')
        for col, im in ((0, clean), (1, marked)):
            x = col * (W // 2) + (W // 2 - im.width) // 2
            block.paste(im, (x, cap_h))
        blocks.append(block)
    leg = legend(W)
    title_im = Image.new('RGB', (W, 40), (255, 255, 255))
    ImageDraw.Draw(title_im).text((12, 6), title, font=ft, fill=(0, 0, 0))
    H = title_im.height + leg.height + sum(b.height for b in blocks) + 8
    out = Image.new('RGB', (W, H), (255, 255, 255))
    y = 0
    out.paste(title_im, (0, y)); y += title_im.height
    out.paste(leg, (0, y)); y += leg.height
    for b in blocks:
        out.paste(b, (0, y)); y += b.height
    assert out.width <= 1000
    return out

def main():
    os.makedirs(OUT, exist_ok=True)
    paths = []
    for name, frames, title in SHEETS:
        im = sheet(frames, title)
        path = os.path.join(OUT, name)
        im.save(path)
        paths.append((path, im.size))
        print(name, im.size)
    return paths

if __name__ == '__main__':
    main()
