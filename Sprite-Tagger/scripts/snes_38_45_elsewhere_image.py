"""94S #236 SPAhipchkl SE: two stray 45 pixels in the socks (original-art slips).

samples/74_snes_38_45_socks.png, at most 1000 px wide, kept short.
SNES 38 and 45 are yoke-only. The chest 38/45 on this frame are the inner
and outer yoke (as on #21). Two 45 pixels sit in the socks; Abdul judged
them as artist errors, left untouched because frame pixels are never altered.
Those two are ringed in bright yellow. Zone-view colours (high contrast).
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G
import arm_zone_35_image as A

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '74_snes_38_45_socks.png')
F = G.F
YELLOW = (255, 230, 40)
# The two 45 pixels on the socks (x, y). Chest 38/45 are yoke and are not ringed.
SOCKS = {(12, 14), (12, 15)}


def numbered(w, h, px, pal, tr, box, cell, font, ring_xy):
    x0, y0, x1, y1 = box
    im = Image.new('RGB', ((x1 - x0) * cell, (y1 - y0) * cell), (24, 27, 36))
    d = ImageDraw.Draw(im)
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = px[y * w + x]
            r = [(x - x0) * cell, (y - y0) * cell, (x - x0 + 1) * cell - 1, (y - y0 + 1) * cell - 1]
            if v == tr:
                d.rectangle(r, fill=(28, 32, 40), outline=(48, 52, 62))
                continue
            c = tuple(pal[v])
            d.rectangle(r, fill=c, outline=(20, 20, 24))
            if (x, y) in ring_xy:
                d.rectangle([r[0] + 1, r[1] + 1, r[2] - 1, r[3] - 1], outline=YELLOW, width=2)
            lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            tc = (0, 0, 0) if lum > 120 else (255, 255, 255)
            d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), str(v), fill=tc, font=font, anchor='mm')
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def sprite_ring(w, h, px, pal, tr, scale, ring_xy):
    im = Image.new('RGB', (w * scale, h * scale), G.BG)
    p = im.load()
    d = ImageDraw.Draw(im)
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            c = (28, 32, 40) if v == tr else tuple(pal[v])
            x0, y0 = x * scale, y * scale
            for dy in range(scale):
                for dx in range(scale):
                    p[x0 + dx, y0 + dy] = c
            if (x, y) in ring_xy:
                d.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], outline=YELLOW, width=max(2, scale // 4))
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def main():
    pal = G.apply_locked('94S', G.zone_base('zones/snes94.json'))
    w, h, tr, px = G.load_px('frames/94s.anim.frames.json', 236)
    box = (0, 0, w, h)
    cell = 21
    grid = numbered(w, h, px, pal, tr, box, cell, F(13), SOCKS)
    clean = sprite_ring(w, h, px, pal, tr, 7, SOCKS)
    W = 1000
    header = 108
    gap = 16
    left = 12
    body = 28 + max(clean.size[1], grid.size[1])
    legend = 62
    H = header + body + legend
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'STRAY 45s  —  original-art slips; SNES 38 / 45 are yoke-only', fill=G.TITLE, font=F(22))
    d.text((12, 38), '94S #236  SPAhipchkl SE. Zone-view colours. Yellow rings = two stray 45s in the socks.', fill=G.SUB, font=F(16))
    d.text((12, 62), 'Chest 38 / 45 (not ringed) are the inner and outer yoke, as on #21.', fill=G.SUB, font=F(16))
    d.text((12, 84), 'Abdul judged these as artist errors. Left untouched: frame pixels are never altered.', fill=G.CYAN, font=F(15))
    y = header
    d.rectangle([0, y, W, y + body - 6], fill=(24, 27, 36))
    d.text((left, y + 4), 'Clean view', fill=G.MUTED, font=F(15))
    gx = left + clean.size[0] + gap
    d.text((gx, y + 4), 'Pixel grid  ·  numbers = SNES zone', fill=G.TITLE, font=F(15))
    im.paste(clean, (left, y + 24))
    im.paste(grid, (gx, y + 24))
    y = header + body
    d.rectangle([0, y, W, H], fill=(22, 26, 34))
    A.chip(d, 12, y + 8, pal[45], '45', 'outer yoke colour, here a stray on the socks')
    A.chip(d, 420, y + 8, pal[38], '38', 'inner yoke, on the chest only in this frame')
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    old = os.path.join(ROOT, 'samples', '74_snes_38_45_helmet.png')
    if os.path.exists(old):
        os.remove(old)
        print('removed', old)
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
