"""94S #21 SPAglide S: SNES 38 and 45 on the helmet, not only the chest yoke.

samples/74_snes_38_45_helmet.png, at most 1000 px wide, kept short.
Every 38 and 45 pixel on this frame sits on the helmet, around the face.
Zone-view colours (high contrast). Non-yoke 38/45 are ringed in bright yellow.
Frame pixels are not modified.
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G
import arm_zone_35_image as A

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '74_snes_38_45_helmet.png')
F = G.F
YELLOW = (255, 230, 40)


def numbered(w, h, px, pal, tr, box, cell, font, ring):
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
            if v in ring:
                d.rectangle([r[0] + 1, r[1] + 1, r[2] - 1, r[3] - 1], outline=YELLOW, width=3)
            lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
            tc = (0, 0, 0) if lum > 120 else (255, 255, 255)
            d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), str(v), fill=tc, font=font, anchor='mm')
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def main():
    pal = G.apply_locked('94S', G.zone_base('zones/snes94.json'))
    w, h, tr, px = G.load_px('frames/94s.anim.frames.json', 21)
    # Head, neck and upper chest so the yoke contrast is visible: 38/45 are only on the helmet.
    box = (0, 0, 15, 13)
    cell = 36
    grid = numbered(w, h, px, pal, tr, box, cell, F(16), ring=(38, 45))
    clean = G.sprite(w, h, px, pal, tr, 8)
    W = 1000
    header = 108
    body = 28 + max(clean.size[1], grid.size[1])
    H = header + body + 58
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'HELMET  —  SNES 38 and 45 are used here, not only on the yoke', fill=G.TITLE, font=F(22))
    d.text((12, 38), '94S #21  SPAglide S (facing the camera). Zone-view colours. Yellow rings = 38 and 45.', fill=G.SUB, font=F(16))
    d.text((12, 62), 'On this frame every 38 pixel (20) and every 45 pixel (19) is on the helmet, around the face.', fill=G.SUB, font=F(16))
    d.text((12, 84), 'The chest below is jersey 43 / 44, not 38 / 45. Frame pixels are untouched.', fill=G.CYAN, font=F(15))
    y = header
    d.rectangle([0, y, W, y + body - 6], fill=(24, 27, 36))
    d.text((12, y + 4), 'Clean view', fill=G.MUTED, font=F(15))
    d.text((200, y + 4), 'Pixel grid  ·  rows 0-12  ·  numbers = SNES zone', fill=G.TITLE, font=F(15))
    im.paste(clean, (12, y + 24))
    im.paste(grid, (200, y + 24))
    y = header + body
    d.rectangle([0, y, W, y + 54], fill=(22, 26, 34))
    A.chip(d, 12, y + 10, pal[38], '38', 'inner yoke colour, here on the helmet')
    A.chip(d, 420, y + 10, pal[45], '45', 'outer yoke colour, here on the helmet')
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
