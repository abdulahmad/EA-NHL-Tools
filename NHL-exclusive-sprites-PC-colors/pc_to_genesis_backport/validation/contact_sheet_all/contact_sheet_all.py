"""Contact sheets of every PC-to-Genesis backported frame (current idx/).

Palette: the Genesis unique-colour guide (tools/zones.py, one distinct colour per
line-2 index 33-47; designed with no greens). Indices 1-31 (referee/item frames)
use the stock Genesis line 0/1 colours stored in the idx PNGs. Transparent 0 is
drawn as blue-grey (120, 140, 170).

Current sprite state in idx/: option A shading, solid 43 top waist stripe, eyes,
stock stick/skin, shadow dots transparent.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BK = os.path.dirname(os.path.dirname(HERE)) + '/'
sys.path.insert(0, os.path.join(BK, '..', 'tools'))
import zones

OUT = HERE + '/'
IDX = BK + 'idx/'
BG = (120, 140, 170)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
W = 1000
ZOOM = 3
COLS = 5
ROWS = 10
MARGIN = 10
HEAD = 96
LABEL_H = 28
FB = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
SHORT = {
    33: 'skate blade', 34: 'black', 35: 'pants dark', 36: 'pants medium', 37: 'pants light',
    38: 'skin light', 39: 'skin dark', 40: 'ramp B dark', 41: 'ramp B light', 42: 'colour C',
    43: 'jersey medium', 44: 'jersey light', 45: 'jersey dark', 46: 'stick', 47: 'ice shadow',
}

def load_frames():
    files = sorted(os.listdir(IDX), key=lambda f: int(f.split('_')[1]))
    frames = []
    stock = None
    used_line01 = set()
    for f in files:
        n = int(f.split('_')[1])
        im = Image.open(IDX + f)
        if stock is None:
            pal = im.getpalette()
            stock = {i: tuple(pal[i * 3:i * 3 + 3]) for i in range(256)}
        a = np.array(im).astype(int)
        used_line01.update(int(x) for x in np.unique(a) if 1 <= x <= 31)
        frames.append((n, a))
    return frames, stock, sorted(used_line01)

def make_palette(stock):
    pal = {0: BG}
    for i, c in stock.items():
        if 1 <= i <= 31:
            pal[i] = c
    for k, (_name, c) in zones.Z.items():
        if k:
            pal[32 + k] = tuple(int(v) for v in c)
    return pal

def render(g, pal):
    out = np.zeros(g.shape + (3,), np.uint8)
    out[:] = BG
    for k, c in pal.items():
        if k == 0:
            continue
        out[g == k] = c
    return out

def big(arr, z):
    im = Image.fromarray(arr)
    return im.resize((im.width * z, im.height * z), Image.NEAREST)

def palette_swatch(pal, stock, used_line01):
    """Separate small swatch image: unique guide 33-47, then used line 0/1 stock colours."""
    title_h = 36
    cap_h = 40
    # line 2: 5 columns x 3 rows
    l2 = list(range(33, 48))
    l2_cols = 5
    l2_rows = 3
    # line 0/1: index order, but do not sit a red/orange swatch beside a green one
    greens = {26, 27}
    reds = {9, 10, 28, 29, 30}
    l01 = [i for i in used_line01]
    # 8-wide rows in index order, with a blank cell before the first red that would
    # otherwise follow a green (27 then 28).
    l01_cols = 8
    l01_cells = []
    prev = None
    for i in l01:
        if prev in greens and i in reds:
            l01_cells.append(None)
        l01_cells.append(i)
        prev = i
    l01_rows = (len(l01_cells) + l01_cols - 1) // l01_cols
    row_h = 58
    gap = 16
    H = title_h + cap_h + l2_rows * row_h + gap + 28 + l01_rows * row_h + 12
    im = Image.new('RGB', (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'Palette used on the contact sheets', font=FB(22), fill=BLACK)
    d.text((12, 36), 'Line 2: Genesis unique-colour guide (one colour per index; no greens).  Blue-grey = transparent.', font=FB(14), fill=BLACK)
    d.text((12, 54), 'Line 0/1: stock Genesis colours from the idx PNGs (referee / item frames).  A blank cell keeps red off green.', font=FB(14), fill=BLACK)
    y = title_h + cap_h
    cell_w = (W - 24) // l2_cols
    for j, k in enumerate(l2):
        x = 12 + (j % l2_cols) * cell_w
        yy = y + (j // l2_cols) * row_h
        d.rectangle([x, yy, x + 36, yy + 28], fill=pal[k], outline=BLACK, width=2)
        d.text((x + 42, yy), str(k), font=FB(20), fill=BLACK)
        d.text((x + 42, yy + 22), SHORT[k], font=FB(13), fill=BLACK)
    y = title_h + cap_h + l2_rows * row_h + gap
    d.text((12, y), 'Stock Genesis line 0/1 (indices that appear)', font=FB(16), fill=BLACK)
    y += 28
    cell_w = (W - 24) // l01_cols
    for j, k in enumerate(l01_cells):
        x = 12 + (j % l01_cols) * cell_w
        yy = y + (j // l01_cols) * row_h
        if k is None:
            continue
        d.rectangle([x, yy, x + 36, yy + 28], fill=pal[k], outline=BLACK, width=2)
        d.text((x + 42, yy + 6), str(k), font=FB(18), fill=BLACK)
    path = OUT + 'palette.png'
    im.save(path)
    return path, im.size

def contact_pages(frames, pal):
    max_w = max(a.shape[1] for _n, a in frames) * ZOOM
    max_h = max(a.shape[0] for _n, a in frames) * ZOOM
    col_w = (W - 2 * MARGIN) // COLS
    if max_w > col_w:
        raise SystemExit(f'sprite width {max_w} does not fit column {col_w}')
    cell_h = LABEL_H + max_h + 8
    per_page = COLS * ROWS
    n_pages = (len(frames) + per_page - 1) // per_page
    title = 'PC-to-Genesis backport: all frames'
    cap = [
        'Genesis unique-colour guide palette (line 2).  Line 0/1 = stock Genesis colours.  Blue-grey = transparent.',
        'Current state: option A shading, solid 43 top waist stripe, eyes, stock stick/skin, shadow dots transparent.',
        'PC frame numbers count from 0.  Each sprite is centred in its column.',
    ]
    paths = []
    for pg in range(n_pages):
        chunk = frames[pg * per_page:(pg + 1) * per_page]
        n_rows = (len(chunk) + COLS - 1) // COLS
        H = HEAD + n_rows * cell_h + MARGIN
        im = Image.new('RGB', (W, H), WHITE)
        d = ImageDraw.Draw(im)
        d.text((12, 6), f'{title}   page {pg + 1}/{n_pages}', font=FB(24), fill=BLACK)
        for i, t in enumerate(cap):
            d.text((12, 38 + 16 * i), t, font=FB(13), fill=BLACK)
        for i, (n, g) in enumerate(chunk):
            r, c = divmod(i, COLS)
            x = MARGIN + c * col_w
            y = HEAD + r * cell_h
            spr = big(render(g, pal), ZOOM)
            # label at the top, sprite centred horizontally and sitting on the cell baseline
            lab = f'PC {n}'
            tw = d.textlength(lab, font=FB(20))
            d.text((x + (col_w - tw) // 2, y), lab, font=FB(20), fill=BLACK)
            # cell fill so transparent area is visible as a consistent column
            box_x = x + (col_w - max_w) // 2
            box_y = y + LABEL_H
            d.rectangle([box_x, box_y, box_x + max_w - 1, box_y + max_h - 1], fill=BG)
            px = box_x + (max_w - spr.width) // 2
            py = box_y + max_h - spr.height  # bottom-align so figures line up
            im.paste(spr, (px, py))
        path = OUT + f'page_{pg + 1:02d}.png'
        im.save(path)
        paths.append(path)
        print(path, im.size)
    return paths

def main():
    frames, stock, used_line01 = load_frames()
    pal = make_palette(stock)
    pal_path, pal_size = palette_swatch(pal, stock, used_line01)
    print(pal_path, pal_size, 'frames', len(frames), 'line01', used_line01)
    pages = contact_pages(frames, pal)
    print('pages', len(pages), 'frames', len(frames))

if __name__ == '__main__':
    main()
