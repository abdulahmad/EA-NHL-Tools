"""Before/after of PC 148→SNES 41, 151→42, 154→40 on player and goalie.

samples/79_arm_stripe_mediums_before_after.png, at most 1000 px wide, kept short.
94S guide on 95 PC #193 (player arms up) and #418 (goalie), plus 94S #194 as reference.
The shared player port already sent these three mediums to 41/42/40; the goalie map
now does too (151 was locked 34, 154 was arm 35). The rest of the arm stays 35.
snes_primary for 40/42 is unchanged. Frame pixels are not modified.
"""
from PIL import Image, ImageDraw
import os
import goalie_port_image as G

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '79_arm_stripe_mediums_before_after.png')
F = G.F
YELLOW = (255, 230, 80)
RING = (255, 255, 255)
FOCUS_PC = {148, 151, 154}
FOCUS_SNES = {40, 41, 42}


def pal_player():
    return G.apply_locked(
        '95PC',
        G.apply(G.J('palettes/port_snesguide_to_95pc.json'), G.zone_base('zones/pc95.json')),
    )


def pal_goalie(after=True):
    m = G.J('palettes/goalie_pc_snes_map.json')
    sguide = G.apply(G.J('palettes/snes94_guide.json'), G.zone_base('zones/snes94.json'))
    gc = (m.get('goalie_snes_guide_colours') or {}).get('colours') or {}
    p = pal_player()
    mapping = dict(m['pc_to_snes'])
    if not after:
        mapping['151'] = 34
        mapping['154'] = 35
        mapping.pop('148', None)
    for pc, snes in mapping.items():
        c = gc.get(str(snes)) or sguide[int(snes)]
        p[int(pc)] = list(c)
    return G.apply_locked('95PC', p)


def pal_94s():
    return G.apply_locked(
        '94S',
        G.apply(G.J('palettes/snes94_guide.json'), G.zone_base('zones/snes94.json')),
    )


def sprite_ring(w, h, px, pal, tr, scale, ring):
    im = Image.new('RGB', (w * scale, h * scale), G.BG)
    pix = im.load()
    d = ImageDraw.Draw(im)
    width = max(2, scale // 4)
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            c = (28, 32, 40) if v == tr else tuple(pal[v])
            x0, y0 = x * scale, y * scale
            for dy in range(scale):
                for dx in range(scale):
                    pix[x0 + dx, y0 + dy] = c
            if v != tr and v in ring:
                d.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], outline=RING, width=width)
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def chip(d, x, y, rgb, label, sub):
    d.rectangle([x, y, x + 48, y + 32], fill=tuple(rgb), outline=(235, 235, 235), width=2)
    d.text((x + 56, y + 8), label, fill=G.TITLE, font=F(15), anchor='lm')
    d.text((x + 56, y + 26), sub, fill=G.MUTED, font=F(13), anchor='lm')


def main():
    sg = G.J('palettes/snes94_guide.json')['colours']
    p_pl = pal_player()
    p_g_b, p_g_a = pal_goalie(False), pal_goalie(True)
    p_s = pal_94s()

    w193, h193, tr193, px193 = G.load_px('frames/95pc.frames.json', 193)
    w418, h418, tr418, px418 = G.load_px('frames/95pc.frames.json', 418)
    w194, h194, tr194, px194 = G.load_px('frames/94s.anim.frames.json', 194)

    sc_p, sc_g = 6, 7
    pl_b = sprite_ring(w193, h193, px193, p_pl, tr193, sc_p, FOCUS_PC)
    pl_a = sprite_ring(w193, h193, px193, p_pl, tr193, sc_p, FOCUS_PC)
    go_b = sprite_ring(w418, h418, px418, p_g_b, tr418, sc_g, FOCUS_PC)
    go_a = sprite_ring(w418, h418, px418, p_g_a, tr418, sc_g, FOCUS_PC)
    ref = sprite_ring(w194, h194, px194, p_s, tr194, sc_p, FOCUS_SNES)

    W = 1000
    header = 108
    col_w = max(pl_b.size[0], go_b.size[0])
    gap = 18
    left = 12
    # BEFORE | AFTER | #194 reference
    x_b, x_a, x_r = left, left + col_w + gap, left + 2 * (col_w + gap)
    lab = 44  # section name + BEFORE/AFTER, so titles never collide
    row1_h = lab + max(pl_b.size[1], ref.size[1])
    row2_h = lab + go_b.size[1]
    H = header + row1_h + 10 + row2_h + 8
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)

    d.text((12, 6), 'Arm stripes:  PC 148 → SNES 41,  151 → 42,  154 → 40', fill=G.TITLE, font=F(22))
    d.text((12, 34), 'Player and goalie.  94S guide on 95 PC.  The rest of the arm stays 35.', fill=G.SUB, font=F(16))
    d.text((12, 56), 'White ring = 148 / 151 / 154  (on #194: SNES 41 / 42 / 40).  Frame pixels untouched.', fill=G.CYAN, font=F(14))
    d.text((12, 76), 'Player #193 already had this.  Goalie #418: 151 was black 34, now 42;  154 was 35, now 40.', fill=G.CYAN, font=F(14))

    y = header
    d.rectangle([0, y, W, y + row1_h + 4], fill=(24, 27, 36))
    d.text((x_b, y + 4), '95 PC #193  player  SPAcelebrate S', fill=G.SUB, font=F(15))
    d.text((x_r, y + 4), '94S #194  reference', fill=G.TITLE, font=F(15))
    d.text((x_b, y + 24), 'BEFORE', fill=G.MUTED, font=F(16))
    d.text((x_a, y + 24), 'AFTER', fill=G.TITLE, font=F(16))
    im.paste(pl_b, (x_b, y + lab))
    im.paste(pl_a, (x_a, y + lab))
    im.paste(ref, (x_r, y + lab))

    y = header + row1_h + 10
    d.rectangle([0, y, W, y + row2_h + 4], fill=(24, 27, 36))
    d.text((x_b, y + 4), '95 PC #418  goalie  SPAgready S', fill=G.SUB, font=F(15))
    d.text((x_r, y + 4), 'SNES guide colours', fill=G.TITLE, font=F(15))
    d.text((x_b, y + 24), 'BEFORE', fill=G.MUTED, font=F(16))
    d.text((x_a, y + 24), 'AFTER', fill=G.TITLE, font=F(16))
    im.paste(go_b, (x_b, y + lab))
    im.paste(go_a, (x_a, y + lab))
    # four chips stacked in the right column (fits in 380 px)
    cy = y + lab
    chip(d, x_r, cy, sg['35'], '35  arm base', 'rest of the arm')
    chip(d, x_r, cy + 48, sg['40'], '40  top stripe', 'PC 154')
    chip(d, x_r, cy + 96, sg['41'], '41  bottom stripe', 'PC 148')
    chip(d, x_r, cy + 144, sg['42'], '42  middle stripe', 'PC 151')

    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
