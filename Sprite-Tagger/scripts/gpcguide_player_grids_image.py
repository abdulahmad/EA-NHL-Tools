"""Pixel grids of the two stacked sample-75 cells Abdul asked about.

samples/77_94s_194_gpcguide_grid.png  — 94S #194, 95 PC guide backported to Genesis
samples/78_95pc_193_gpcguide_grid.png — 95 PC #193, same Colours-control mode (native 95 PC guide colours)

Each image: clean 'as is' render at the same scale as a numbered grid (palette
index in every non-transparent cell), plus a used-index swatch strip.
buildPal path matches the tagger / sample 75. Frame pixels are not modified.
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G
import guide_palettes_grid_image as P

ROOT = G.ROOT
F = G.F
BG = G.BG
TITLE = G.TITLE
SUB = G.SUB
MUTED = G.MUTED
CYAN = G.CYAN
CELL_BG = (24, 27, 36)
GRID_BG = (24, 27, 36)

# Identified from sample 75: middle column, bottom two stacked rows.
FRAMES = [
    {
        'out': '77_94s_194_gpcguide_grid.png',
        'game': '94S', 'fid': 194, 'anim': 'SPAcelebrate S',
        'platform': '94S',
        'pal_name': '95 PC guide palette backported to Genesis',
        'cell': 20, 'font': 12,
    },
    {
        'out': '78_95pc_193_gpcguide_grid.png',
        'game': '95PC', 'fid': 193, 'anim': 'PCSPA@3682 S  (celebrate)',
        'platform': '95 PC',
        'pal_name': '95 PC guide palette backported to Genesis',
        'note': 'On 95 PC this mode uses the native 95 PC guide colours.',
        'cell': 18, 'font': 10,
    },
]


def is_red(c):
    r, g, b = c
    return r > g + 40 and r > b + 40 and r >= 140


def is_green(c):
    r, g, b = c
    return g > r + 40 and g > b + 40 and g >= 140


def numbered(w, h, px, pal, tr, box, cell, font):
    x0, y0, x1, y1 = box
    im = Image.new('RGB', ((x1 - x0) * cell, (y1 - y0) * cell), GRID_BG)
    d = ImageDraw.Draw(im)
    fn = F(font)
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = px[y * w + x]
            r = [(x - x0) * cell, (y - y0) * cell, (x - x0 + 1) * cell - 1, (y - y0 + 1) * cell - 1]
            if v == tr:
                d.rectangle(r, fill=(28, 32, 40), outline=(48, 52, 62))
                continue
            c = tuple(pal[v])
            d.rectangle(r, fill=c, outline=(20, 20, 24))
            lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            tc = (0, 0, 0) if lum > 120 else (255, 255, 255)
            d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), str(v), fill=tc, font=fn, anchor='mm')
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def sprite_same_scale(w, h, px, pal, tr, box, cell):
    """Clean as-is view at the same pixel scale as the grid, cropped to box."""
    x0, y0, x1, y1 = box
    im = Image.new('RGB', ((x1 - x0) * cell, (y1 - y0) * cell), CELL_BG)
    p = im.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = px[y * w + x]
            c = (28, 32, 40) if v == tr else tuple(pal[v])
            X, Y = (x - x0) * cell, (y - y0) * cell
            for dy in range(cell):
                for dx in range(cell):
                    p[X + dx, Y + dy] = c
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def swatch_strip(items, width, box=18):
    """Used (index, rgb) swatches, wrapped. Extra gap if a red would sit beside a green."""
    if not items:
        return Image.new('RGB', (width, 8), CELL_BG)
    # first pass: how many per row
    def row_width(n, box, gaps_for_n):
        return n * (box + 4) + sum(gaps_for_n) + 8

    # wrap greedily
    rows, cur, curgaps = [], [], []
    x = 8
    for i, (idx, c) in enumerate(items):
        extra = 8 if cur and ((is_red(cur[-1][1]) and is_green(c)) or (is_green(cur[-1][1]) and is_red(c))) else 0
        need = box + 4 + extra
        if cur and x + need > width - 4:
            rows.append((cur, curgaps))
            cur, curgaps = [], []
            x = 8
            extra = 0
            need = box + 4
        cur.append((idx, c))
        curgaps.append(extra)
        x += need
    if cur:
        rows.append((cur, curgaps))
    h = 8 + len(rows) * (box + 16) + 4
    im = Image.new('RGB', (width, h), CELL_BG)
    d = ImageDraw.Draw(im)
    font = F(10)
    y = 6
    for row, gaps in rows:
        x = 6
        for i, (idx, c) in enumerate(row):
            x += gaps[i]
            rgb = tuple(c)
            d.rectangle([x, y, x + box - 1, y + box], fill=rgb, outline=(220, 220, 226))
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            # number under the box, not on it — avoids red-next-to-green text issues
            d.text((x + box / 2, y + box + 7), str(idx), fill=(210, 214, 224), font=font, anchor='mt')
            x += box + 4
        y += box + 16
    return im


def opaque_box(w, h, px, tr, pad=0):
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            if px[y * w + x] != tr:
                xs.append(x)
                ys.append(y)
    if not xs:
        return (0, 0, w, h)
    return (max(0, min(xs) - pad), max(0, min(ys) - pad), min(w, max(xs) + 1 + pad), min(h, max(ys) + 1 + pad))


def used_indices(w, h, px, tr):
    seen, out = set(), []
    for v in px:
        if v != tr and v not in seen:
            seen.add(v)
            out.append(v)
    return sorted(out)


def make(spec):
    game, fid = spec['game'], spec['fid']
    w, h, tr, px = P.load_frame(game, fid)
    pal = P.build_pal(game, 'gpcguide', P.zone_base(P.ZONE_FILES[game]), for_goalie=False)
    box = opaque_box(w, h, px, tr, pad=0)
    bw, bh = box[2] - box[0], box[3] - box[1]
    # shrink cell if the pair would exceed 1000
    cell = spec['cell']
    font = spec['font']
    gap = 14
    left = 12
    while left + bw * cell + gap + bw * cell + 12 > 1000 and cell > 12:
        cell -= 1
        if cell < 16:
            font = min(font, 10)
        if cell < 14:
            font = min(font, 9)
    clean = sprite_same_scale(w, h, px, pal, tr, box, cell)
    grid = numbered(w, h, px, pal, tr, box, cell, font)
    used = used_indices(w, h, px, tr)
    W = 1000
    header = 86
    sw = swatch_strip([(i, pal[i]) for i in used], W - 24, box=16)
    swatch_label = 22
    body = 24 + max(clean.size[1], grid.size[1])
    H = header + body + swatch_label + sw.size[1] + 10
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), '%s  #%s   —   %s' % (spec['platform'], fid, spec['anim']), fill=TITLE, font=F(22))
    d.text((12, 36), spec['pal_name'], fill=CYAN, font=F(16))
    extra = spec.get('note') or 'Yellow title = platform and frame. Grid numbers are this palette\'s index at that pixel.'
    d.text((12, 60), extra, fill=SUB, font=F(14))
    y = header
    d.rectangle([0, y, W, y + body - 4], fill=CELL_BG)
    gx = left + clean.size[0] + gap
    d.text((left, y + 4), 'As is', fill=MUTED, font=F(15))
    d.text((gx, y + 4), 'Pixel grid  ·  numbers = palette index', fill=TITLE, font=F(15))
    im.paste(clean, (left, y + 24))
    im.paste(grid, (gx, y + 24))
    y = header + body
    d.text((12, y), 'Used indices  (numbered swatches; a gap is left where a red would sit next to a green)', fill=MUTED, font=F(13))
    im.paste(sw, (12, y + swatch_label))
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    path = os.path.join(ROOT, 'samples', spec['out'])
    im.save(path)
    print('wrote', path, im.size, 'cell', cell, 'box', box, 'used', len(used))
    return path


def main():
    P.XP = P.load_xp()
    for spec in FRAMES:
        make(spec)


if __name__ == '__main__':
    main()
