"""Before/after of PC 146 ↔ SNES 35 (shared player port and goalie map).

samples/69_146_to_35_before_after.png, at most 1000 px wide.

Rows: 95 PC #193 SPAcelebrate S with the 94S guide on 95 PC, 94S #194 SPAcelebrate S
with the 95 PC guide on 94S, and 95 PC #418 SPAgready S (goalie) with the 94S guide
on 95 PC. BEFORE uses the old census colours (slot 35 ← PC 166, index 146 ← SNES 44).
AFTER uses the confirmed 146 ↔ 35 mapping. On #418 every other goalie map stays in
both columns; only 146 changes. Frame pixels are not modified.
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '69_146_to_35_before_after.png')
F = G.F

# Census colours before the confirmed 146 ↔ 35 mapping.
OLD_P2S_35 = [185, 185, 255]  # PC 166 jersey medium
OLD_S2P_146 = [144, 144, 252]  # SNES guide 44


def palettes():
    s_after = G.apply_locked('94S', G.apply(G.J('palettes/port_pcguide_to_94s.json'), G.zone_base('zones/snes94.json')))
    s_before = [c[:] for c in s_after]
    s_before[35] = list(OLD_P2S_35)
    s_before = G.apply_locked('94S', s_before)

    p_after = G.apply_locked('95PC', G.apply(G.J('palettes/port_snesguide_to_95pc.json'), G.zone_base('zones/pc95.json')))
    p_before = [c[:] for c in p_after]
    p_before[146] = list(OLD_S2P_146)
    p_before = G.apply_locked('95PC', p_before)

    m = G.J('palettes/goalie_pc_snes_map.json')
    snes_guide = G.apply(G.J('palettes/snes94_guide.json'), G.zone_base('zones/snes94.json'))
    p_before_g = [c[:] for c in p_before]
    p_after_g = [c[:] for c in p_after]
    for pc, snes in m['pc_to_snes'].items():
        if int(pc) == 146:
            continue
        p_before_g[int(pc)] = list(snes_guide[int(snes)])
        p_after_g[int(pc)] = list(snes_guide[int(snes)])
    # AFTER also applies 146 → 35 (same colour as the shared port).
    p_after_g[146] = list(snes_guide[35])
    p_before_g = G.apply_locked('95PC', p_before_g)
    p_after_g = G.apply_locked('95PC', p_after_g)
    return s_before, s_after, p_before, p_after, p_before_g, p_after_g


def keep_bbox(w, h, px, tr, keep, pad=3):
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            if v != tr and v in keep:
                xs.append(x)
                ys.append(y)
    if not xs:
        return 0, 0, w, h
    return max(0, min(xs) - pad), max(0, min(ys) - pad), min(w, max(xs) + pad + 1), min(h, max(ys) + pad + 1)


def sprite_keep(w, h, px, pal, tr, scale, keep):
    """Crop around `keep` indices, those in colour, others mid-grey."""
    x0, y0, x1, y1 = keep_bbox(w, h, px, tr, keep)
    cw, ch = x1 - x0, y1 - y0
    bg = G.BG
    im = Image.new('RGB', (cw * scale, ch * scale), bg)
    p = im.load()
    grey = (70, 74, 84)
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = px[y * w + x]
            if v == tr:
                c = (28, 32, 40)
            elif v in keep:
                c = tuple(pal[v])
            else:
                c = grey
            for dy in range(scale):
                for dx in range(scale):
                    p[(x - x0) * scale + dx, (y - y0) * scale + dy] = c
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im


def swatch(d, x, y, label, before, after):
    d.text((x, y), label, fill=G.TITLE, font=F(14))
    for j, (rgb, name) in enumerate(((before, 'before'), (after, 'after'))):
        bx = x + j * 72
        d.rectangle([bx, y + 20, bx + 40, y + 54], fill=tuple(rgb), outline=(230, 230, 230))
        d.text((bx + 20, y + 64), name, fill=G.MUTED, font=F(12), anchor='mt')


def main():
    s_before, s_after, p_before, p_after, p_before_g, p_after_g = palettes()
    rows = [
        ('95 PC #193  SPAcelebrate S  ·  94S guide on 95 PC  (player; shared port)',
         'frames/95pc.frames.json', 193, p_before, p_after, {146}, 'PC 146'),
        ('94S #194  SPAcelebrate S  ·  95 PC guide on 94S  (player; shared port)',
         'frames/94s.anim.frames.json', 194, s_before, s_after, {35}, 'SNES 35'),
        ('95 PC #418  SPAgready S  ·  94S guide on 95 PC  (goalie; other maps stay in both columns)',
         'frames/95pc.frames.json', 418, p_before_g, p_after_g, {146}, 'PC 146'),
    ]
    W = 1000
    rendered = []
    for title, rel, fid, pb, pa, keep, keep_lab in rows:
        w, h, tr, px = G.load_px(rel, fid)
        scale = max(4, min(8, 240 // max(h, 1), 200 // max(w, 1)))
        x0, y0, x1, y1 = keep_bbox(w, h, px, tr, keep)
        cw, ch = max(1, x1 - x0), max(1, y1 - y0)
        iso = max(8, min(16, 200 // max(ch, 1), 220 // max(cw, 1)))
        rendered.append((
            title,
            G.sprite(w, h, px, pb, tr, scale),
            G.sprite(w, h, px, pa, tr, scale),
            sprite_keep(w, h, px, pb, tr, iso, keep),
            sprite_keep(w, h, px, pa, tr, iso, keep),
            keep_lab,
        ))
    pair_h = max(r[1].size[1] for r in rendered)
    iso_h = max(r[3].size[1] for r in rendered)
    header = 156
    # full pair + isolated pair + swatches + title
    row_h = 26 + pair_h + 14 + iso_h + 80
    H = header + row_h * len(rows) + 8
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'PC 146  ↔  SNES 35  —  before / after', fill=G.TITLE, font=F(22))
    d.text((12, 36), 'Confirmed 2 Dec 2026 on the player celebrate pair. Shared player port and the goalie map.', fill=G.SUB, font=F(15))
    d.text((12, 58), 'No confirmed collision: slot 35 had only the census colour of PC 166 (jersey medium). SNES 43 still has 166.', fill=G.SUB, font=F(15))
    d.text((12, 80), 'Reverse: 146 is the only PC index that supplies SNES 35. The earlier “SNES 31” hold is cleared.', fill=G.CYAN, font=F(15))
    d.text((12, 102), 'On #418 every other goalie map is in both columns; only 146 changes. Frame pixels are untouched.', fill=G.MUTED, font=F(14))
    d.text((80, 130), 'BEFORE  (census: 35 ← 166,  146 ← SNES 44)', fill=G.MUTED, font=F(15))
    d.text((520, 130), 'AFTER  (146 ↔ 35)', fill=G.TITLE, font=F(15))
    y = header
    for title, a, b, ia, ib, keep_lab in rendered:
        d.rectangle([0, y, W, y + row_h - 6], fill=(24, 27, 36))
        d.text((12, y + 4), title, fill=G.TITLE, font=F(15))
        im.paste(a, (80, y + 28))
        im.paste(b, (520, y + 28))
        iy = y + 28 + pair_h + 10
        d.text((12, iy + max(0, iso_h // 2 - 16)), keep_lab, fill=G.MUTED, font=F(13))
        d.text((12, iy + max(0, iso_h // 2 - 16) + 16), 'only', fill=G.MUTED, font=F(13))
        im.paste(ia, (80, iy))
        im.paste(ib, (520, iy))
        sy = iy + iso_h + 8
        if '193' in title or '418' in title:
            swatch(d, 80, sy, 'PC 146  (SNES 44  →  SNES 35)', OLD_S2P_146, G.J('palettes/snes94_guide.json')['colours']['35'])
        else:
            swatch(d, 80, sy, 'SNES 35  (PC 166  →  PC 146)', OLD_P2S_35, [255, 180, 180])
        y += row_h
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
