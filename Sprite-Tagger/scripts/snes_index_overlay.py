"""Draw samples/39_snes94_guide_index_overlay.png: one 94S frame in the SNES guide palette,
with palette-index numbers on every jersey/helmet/socks pixel (panel A) and every
armband/stripes pixel (panel B). Also a clean unannotated copy and a swatch legend.
Run from Sprite-Tagger/ after build_snes_guide.py."""
import json, base64
from PIL import Image, ImageDraw, ImageFont

FRAME = 52  # SPAskate east: all of 45,35,43,37,44,38 and 42,40,41 appear
A_IDX = (45, 35, 43, 37, 44, 38)
B_IDX = (42, 40, 41)
A_LAB = 'jersey / helmet / socks'
B_LAB = 'armband / stripes'
ROLE = {
    45: 'helmet dark', 35: 'sleeves', 43: 'jersey mid',
    37: 'socks', 44: 'jersey light', 38: 'helm stripe',
    42: 'stripe mid', 40: 'stripe dark', 41: 'stripe light',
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
    """Black or white, whichever contrasts more with c (WCAG-style)."""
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
    L, T, R, Btm = 36, 22, 10, 24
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
    af = F(max(11, cell // 3))
    for x in sorted(set(list(range(0, w, 5)) + [w - 1])):
        s = str(x)
        bb = dr.textbbox((0, 0), s, font=af)
        tw = bb[2] - bb[0]
        cx = L + x * cell + cell // 2
        dr.text((cx - tw // 2, T + h * cell + 4), s, font=af, fill=AXIS)
        dr.text((cx - tw // 2, 2), s, font=af, fill=AXIS)
    for y in sorted(set(list(range(0, h, 5)) + [h - 1])):
        s = str(y)
        bb = dr.textbbox((0, 0), s, font=af)
        th = bb[3] - bb[1]
        cy = T + y * cell + cell // 2
        dr.text((4, cy - th // 2), s, font=af, fill=AXIS)
    return im

def swatch_row(dr, pal, x, y, idxs, sw=62, col_w=112):
    rf, nf = F(13), F(22)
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
        dr.text((x + (col_w - rw) // 2, y + sw + 4), role, font=rf, fill=MUTED)
        x += col_w
    return y + sw + 24

def main():
    pal, w, h, grid = load()
    W = 1000
    cell = min(32, (W - 56) // w)
    nf = F(max(10, min(15, cell - 14)))
    clean = sprite(pal, w, h, grid, None, 16, False, nf)
    a = sprite(pal, w, h, grid, set(A_IDX), cell, True, nf)
    b = sprite(pal, w, h, grid, set(B_IDX), cell, True, nf)

    pad = 14
    title_h = 96
    # legend band: title + one row of 6 A swatches, title + 3 B swatches
    leg_h = 26 + 62 + 24 + 26 + 62 + 24
    cap_h = 48
    H = (title_h + leg_h + pad
         + 28 + clean.size[1] + pad
         + 2 * (cap_h + a.size[1]) + pad + 28)
    im = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((16, 8), '94S  frame %d  (SPAskate E)' % FRAME, font=F(30), fill=TITLE)
    dr.text((16, 44),
            'SNES guide palette.  Numbers are tagger indices (32 + SNES index).  Grid is frame x / y.',
            font=F(16), fill=MUTED)
    dr.text((16, 66),
            'Other pixels in A and B are dimmed.  Unannotated copy has no numbers.',
            font=F(16), fill=MUTED)

    y = title_h
    dr.text((16, y), 'A   ' + A_LAB, font=F(20), fill=GOLD)
    swatch_row(dr, pal, 16, y + 26, A_IDX)
    y += 26 + 62 + 24
    dr.text((16, y), 'B   ' + B_LAB, font=F(20), fill=GOLD)
    swatch_row(dr, pal, 16, y + 26, B_IDX)
    y += 26 + 62 + 24 + pad

    dr.text((16, y), 'Unannotated', font=F(22), fill=GOLD)
    y += 28
    im.paste(clean, (16, y))
    y += clean.size[1] + pad

    for letter, lab, panel in (
        ('A', A_LAB + '   (45, 35, 43, 37, 44, 38)', a),
        ('B', B_LAB + '   (42, 40, 41)', b),
    ):
        dr.text((16, y), letter, font=F(36), fill=GOLD)
        dr.text((56, y + 8), lab, font=F(22), fill=TITLE)
        y += cap_h
        x0 = max(16, (W - panel.size[0]) // 2)
        im.paste(panel, (x0, y))
        y += panel.size[1] + pad

    dr.text((16, H - 24),
            'Locked colours (black, skin, stick, shadow) and other zones are dimmed in A and B.',
            font=F(14), fill=(180, 180, 180))
    out = 'samples/39_snes94_guide_index_overlay.png'
    im.save(out)
    print(out, im.size, 'cell', cell, 'frame', w, h, 'clean', clean.size)

if __name__ == '__main__':
    main()
