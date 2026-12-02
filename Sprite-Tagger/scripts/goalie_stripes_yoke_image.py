"""94S #543 vs 95 PC #415 (SPAgready2 SE, 1 step): stripe and yoke zones.

samples/73_goalie_stripes_yoke.png, at most 1000 px wide, kept short.
Stripe slots 40/41/42 cannot take the PC waist colours (they are also mask trim and the glove).
Outer yoke is SNES 45; on goalie frames it now takes PC 161. Frame pixels are not modified.
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G
import arm_zone_35_image as A

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '73_goalie_stripes_yoke.png')
F = G.F
# High-contrast ring colours; not red-next-to-green.
RING_STRIPE = (255, 255, 255)
RING_YOKE = (255, 220, 40)


def palettes():
    m = G.J('palettes/goalie_pc_snes_map.json')
    pc_guide = G.zone_base('zones/pc95.json')
    s = A.pal94s(G.J('palettes/port_pcguide_to_94s.json'))
    prim = m.get('snes_primary') or {}
    done = set()
    for pc, snes in m['pc_to_snes'].items():
        if int(snes) == 34 or int(snes) in done:
            continue
        done.add(int(snes))
        s[int(snes)] = list(pc_guide[int(prim.get(str(snes), pc))])
    s = G.apply_locked('94S', s)
    p = G.apply_locked('95PC', pc_guide)
    return s, p


def numbered_rings(w, h, px, pal, tr, box, cell, font, rings):
    """rings: {index: outline_rgb}."""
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
            if v in rings:
                d.rectangle([r[0] + 1, r[1] + 1, r[2] - 1, r[3] - 1], outline=rings[v], width=2)
            tc = (0, 0, 0) if (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) > 120 else (255, 255, 255)
            d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), str(v), fill=tc, font=font, anchor='mm')
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def main():
    s_pal, p_pal = palettes()
    w, h, tr, px = G.load_px('frames/94s.anim.frames.json', 543)
    w2, h2, tr2, px2 = G.load_px('frames/95pc.frames.json', 415)
    # Full body, both 24x28. Crop empty bottom a little? Keep rows 0-22 for torso+pads, skip ice.
    box = (0, 0, 24, 23)
    cell = 16
    snes_rings = {40: RING_STRIPE, 41: RING_STRIPE, 42: RING_STRIPE, 38: RING_YOKE, 45: RING_YOKE}
    pc_rings = {i: RING_STRIPE for i in range(168, 177)}
    for i in (159, 160, 161, 162, 163):
        pc_rings[i] = RING_YOKE
    g1 = numbered_rings(w, h, px, s_pal, tr, box, cell, F(9), snes_rings)
    g2 = numbered_rings(w2, h2, px2, p_pal, tr2, box, cell, F(9), pc_rings)
    c1 = G.sprite(w, h, px, s_pal, tr, 6)
    c2 = G.sprite(w2, h2, px2, p_pal, tr2, 6)
    W = 1000
    header = 128
    top = 28 + max(c1.size[1], c2.size[1])
    mid = 28 + g1.size[1]
    foot = 86
    H = header + top + mid + foot
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 4), 'Goalie stripes and the outer yoke  —  94S #543 vs 95 PC #415', fill=G.TITLE, font=F(20))
    d.text((12, 30), 'SPAgready2, direction SE, 1 step. Linked through approved 94G SPAgready2 links. 95 PC guide on both.', fill=G.SUB, font=F(14))
    d.text((12, 50), 'Stripes: SNES 40 / 41 / 42 are the bands on the 94S torso. On the PC goalie those bands are waist 168-176.', fill=G.SUB, font=F(14))
    d.text((12, 70), 'Not recolourable to match: 40 is also the mask trim, 42 is also the glove (16 colours, shared with players).', fill=G.CYAN, font=F(14))
    d.text((12, 90), 'Outer yoke: SNES 45 (yellow ring). It was PC 162 blue, like the jersey; on goalies it now takes PC 161 (yoke 3).', fill=G.SUB, font=F(14))
    d.text((12, 110), 'White ring = stripes. Yellow ring = yoke. Numbers are zone / palette indices. Frame pixels untouched.', fill=G.MUTED, font=F(13))
    y = header
    d.rectangle([0, y, W, y + top - 6], fill=(24, 27, 36))
    d.text((12, y + 4), '94S #543  ·  95 PC guide on 94S (goalie maps)', fill=G.TITLE, font=F(15))
    d.text((520, y + 4), '95 PC #415  ·  95 PC guide', fill=G.TITLE, font=F(15))
    im.paste(c1, (12, y + 24)); im.paste(c2, (520, y + 24))
    y += top
    d.rectangle([0, y, W, y + mid - 6], fill=(24, 27, 36))
    d.text((12, y + 4), 'Pixel grid  ·  numbers = SNES zone (rows 0-22)', fill=G.TITLE, font=F(14))
    d.text((520, y + 4), 'Pixel grid  ·  numbers = PC index (rows 0-22)', fill=G.TITLE, font=F(14))
    im.paste(g1, (12, y + 24)); im.paste(g2, (520, y + 24))
    y += mid
    d.rectangle([0, y, W, y + foot - 4], fill=(22, 26, 34))
    A.chip(d, 12, y + 8, s_pal[40], '40 top stripe', 'also mask trim')
    A.chip(d, 210, y + 8, s_pal[41], '41 bottom stripe', '')
    A.chip(d, 408, y + 8, s_pal[42], '42 middle stripe', 'also the glove')
    A.chip(d, 620, y + 8, s_pal[38], '38 inner yoke', 'PC 163')
    A.chip(d, 820, y + 8, s_pal[45], '45 outer yoke', 'PC 161 (fixed)')
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
