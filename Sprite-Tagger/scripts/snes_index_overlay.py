"""Draw samples/39_snes94_guide_index_overlay.png: one 94S celebration-south frame in the
SNES guide palette, with palette-index numbers on every jersey/yoke/socks pixel (panel A)
and every armband/stripes pixel (panel B). Also a clean unannotated copy and a swatch legend.
Run from Sprite-Tagger/ after build_snes_guide.py. Kept under ~2000 px tall, at most 1000 wide.
"""
import json, base64
from PIL import Image, ImageDraw, ImageFont

FRAME = 194  # SPAcelebrate dir 4 (south): arms up, waist / arm / sock stripes all visible
A_IDX = (45, 35, 43, 37, 44, 38)
B_IDX = (42, 40, 41)
A_LAB = 'jersey / yoke / socks'
B_LAB = 'armband / stripes'
ROLE = {
    45: 'outer yoke', 35: 'sleeves', 43: 'jersey mid',
    37: 'socks', 44: 'jersey light', 38: 'inner yoke',
    42: 'mid stripe', 40: 'top stripe', 41: 'bottom stripe',
}
BG = (20, 22, 28)
GRID = (70, 74, 84)
AXIS = (200, 200, 200)
TITLE = (255, 255, 255)
GOLD = (255, 230, 0)
MUTED = (200, 200, 200)

def F(s):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)

def lum(c):
    def lin(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])

def dim(c, t=0.32):
    return tuple(int(BG[i] * (1 - t) + c[i] * t) for i in range(3))

def ink_for(c):
    L = lum(c)
    cw = 1.05 / (L + 0.05)
    cb = (L + 0.05) / 0.05
    return (0, 0, 0) if cb >= cw else (255, 255, 255)

def load():
    d = json.load(open('palettes/snes94_guide.json'))
    pal = {int(k): tuple(v) for k, v in d['colours'].items()}
    f = json.load(open('frames/94s.anim.frames.json'))['frames'][str(FRAME)]
    w, h, px = f['w'], f['h'], base64.b64decode(f['b64'])
    grid = [[px[y * w + x] for x in range(w)] for y in range(h)]
    return pal, w, h, grid

def sprite(pal, w, h, grid, focus, cell, number, font):
    L, T, R, Btm = 32, 18, 8, 20
    im = Image.new('RGB', (L + w * cell + R, T + h * cell + Btm), BG)
    dr = ImageDraw.Draw(im)
    for y in range(h):
        for x in range(w):
            v = grid[y][x]
            if v == 0 or v == 32:
                col = BG
            else:
                c = pal.get(v, (90, 90, 90))
                col = c if (focus is None or v in focus) else dim(c)
            x0, y0 = L + x * cell, T + y * cell
            dr.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=col)
            if number and focus and v in focus:
                ink = ink_for(col)
                s = str(v)
                bb = dr.textbbox((0, 0), s, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                dr.text((x0 + (cell - tw) // 2 - bb[0],
                         y0 + (cell - th) // 2 - bb[1]), s, font=font, fill=ink)
    for x in range(w + 1):
        xx = L + x * cell
        dr.line([(xx, T), (xx, T + h * cell)], fill=GRID, width=1)
    for y in range(h + 1):
        yy = T + y * cell
        dr.line([(L, yy), (L + w * cell, yy)], fill=GRID, width=1)
    af = F(max(10, min(13, cell // 2)))
    def ticks(n):
        t = list(range(0, n, 5))
        if t[-1] != n - 1:
            if (n - 1) - t[-1] < 3:
                t[-1] = n - 1
            else:
                t.append(n - 1)
        return t
    for x in ticks(w):
        s = str(x)
        bb = dr.textbbox((0, 0), s, font=af)
        tw = bb[2] - bb[0]
        cx = L + x * cell + cell // 2
        dr.text((cx - tw // 2, T + h * cell + 3), s, font=af, fill=AXIS)
        dr.text((cx - tw // 2, 1), s, font=af, fill=AXIS)
    for y in ticks(h):
        s = str(y)
        bb = dr.textbbox((0, 0), s, font=af)
        th = bb[3] - bb[1]
        cy = T + y * cell + cell // 2
        dr.text((2, cy - th // 2), s, font=af, fill=AXIS)
    return im

def swatch_row(dr, pal, x, y, idxs, sw=54, col_w=100):
    rf, nf = F(12), F(20)
    for i in idxs:
        col = pal[i]
        ink = ink_for(col)
        sx = x + (col_w - sw) // 2
        dr.rectangle([sx, y, sx + sw, y + sw], fill=col, outline=(255, 255, 255), width=2)
        s = str(i)
        bb = dr.textbbox((0, 0), s, font=nf)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((sx + (sw - tw) // 2 - bb[0], y + (sw - th) // 2 - bb[1] - 1),
                s, font=nf, fill=ink)
        role = ROLE[i]
        bb = dr.textbbox((0, 0), role, font=rf)
        rw = bb[2] - bb[0]
        dr.text((x + (col_w - rw) // 2, y + sw + 3), role, font=rf, fill=MUTED)
        x += col_w
    return y + sw + 20

def main():
    pal, w, h, grid = load()
    W = 1000
    # Side-by-side A and B so a tall south celebration frame stays under ~2000 px.
    gap = 8
    side_pad = 8
    cell = min(20, (W - 2 * side_pad - gap - 2 * (32 + 8)) // (2 * w))
    nf = F(max(9, min(14, cell - 8)))
    clean = sprite(pal, w, h, grid, None, 8, False, nf)
    a = sprite(pal, w, h, grid, set(A_IDX), cell, True, nf)
    b = sprite(pal, w, h, grid, set(B_IDX), cell, True, nf)

    title_h = 78
    # legend is two compact rows, placed to the right of the clean copy
    leg_h = 24 + 54 + 20 + 24 + 54 + 20
    row1_h = max(clean.size[1] + 28, leg_h)
    cap_h = 44
    H = title_h + row1_h + 8 + cap_h + a.size[1] + 16 + 22
    print('layout', 'W', W, 'H', H, 'cell', cell, 'clean', clean.size, 'panel', a.size)
    im = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((12, 6), '94S  frame %d  (SPAcelebrate S)' % FRAME, font=F(28), fill=TITLE)
    dr.text((12, 40),
            'SNES guide palette.  Numbers are tagger indices (32 + SNES index).  Grid is frame x / y.',
            font=F(15), fill=MUTED)
    dr.text((12, 58),
            'Other pixels in A and B are dimmed.  Unannotated copy has no numbers.',
            font=F(15), fill=MUTED)

    y = title_h
    dr.text((12, y), 'Unannotated', font=F(20), fill=GOLD)
    im.paste(clean, (12, y + 26))
    lx = 12 + clean.size[0] + 16
    dr.text((lx, y), 'A   ' + A_LAB, font=F(18), fill=GOLD)
    swatch_row(dr, pal, lx, y + 24, A_IDX, sw=50, col_w=90)
    yb = y + 24 + 50 + 20
    dr.text((lx, yb), 'B   ' + B_LAB, font=F(18), fill=GOLD)
    swatch_row(dr, pal, lx, yb + 24, B_IDX, sw=50, col_w=90)

    y = title_h + row1_h + 8
    # A left, B right
    pair_w = a.size[0] + gap + b.size[0]
    x0 = max(side_pad, (W - pair_w) // 2)
    dr.text((x0, y), 'A', font=F(34), fill=GOLD)
    dr.text((x0 + 40, y + 8), A_LAB + '   (45, 35, 43, 37, 44, 38)', font=F(18), fill=TITLE)
    dr.text((x0 + a.size[0] + gap, y), 'B', font=F(34), fill=GOLD)
    dr.text((x0 + a.size[0] + gap + 40, y + 8), B_LAB + '   (42, 40, 41)', font=F(18), fill=TITLE)
    y += cap_h
    im.paste(a, (x0, y))
    im.paste(b, (x0 + a.size[0] + gap, y))
    y += a.size[1] + 6
    dr.text((12, H - 20),
            'Locked colours (black, skin, stick, shadow) and other zones are dimmed in A and B.',
            font=F(13), fill=(180, 180, 180))
    out = 'samples/39_snes94_guide_index_overlay.png'
    im.save(out)
    print(out, im.size, 'cell', cell, 'frame', w, h)

if __name__ == '__main__':
    main()
