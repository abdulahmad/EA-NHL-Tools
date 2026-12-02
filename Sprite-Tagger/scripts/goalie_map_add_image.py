"""Before/after of the 2 Dec 2026 goalie map additions (GEO-42): PC 185 to SNES 40, PC 188 to SNES 42,
PC 181 to SNES 37 (tentative). samples/64_goalie_map_add_before_after.png, at most 1000 px wide.

Rows: 94S #534 SPAgready N (back) with the 95 PC guide on 94S, and 95 PC #406 SPAgready N (back) with the
94S guide on 95 PC. BEFORE is the map of samples 53-59 (164, 145, 0, 151, 152); AFTER adds the three.
Frame pixels are not modified.
"""
import os, json
from PIL import Image, ImageDraw
import goalie_port_image as G

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '64_goalie_map_add_before_after.png')
F = G.F

def swatch_strip(d, x, y, items, pal_before, pal_after, label_font):
    """items: (label, index). Draws before / after chips for each."""
    for i, (lab, idx) in enumerate(items):
        cx = x + i * 150
        d.text((cx, y), lab, fill=G.TITLE, font=label_font)
        for j, (pal, name) in enumerate(((pal_before, 'before'), (pal_after, 'after'))):
            c = tuple(pal[idx])
            bx = cx + j * 70
            d.rectangle([bx, y + 22, bx + 34, y + 52], fill=c, outline=(230, 230, 230))
            d.text((bx + 17, y + 62), name, fill=G.MUTED, font=F(11), anchor='mt')

def main():
    skip = G.J('palettes/goalie_pc_snes_map.json')['added_2026_12_02']
    sb, sa = G.palettes(skip=skip)[0:2]
    sb2, sa2, pb2, pa2 = G.palettes(skip=skip)
    _, sa_new, _, pa_new = G.palettes()
    s_before, s_after = sb2, sa_new
    p_before, p_after = pb2, pa_new
    rows = [
        ('94S #534  SPAgready N (back)  ·  95 PC guide on 94S', 'frames/94s.anim.frames.json', 534, s_before, s_after),
        ('95 PC #406  SPAgready N (back)  ·  94S guide on 95 PC', 'frames/95pc.frames.json', 406, p_before, p_after),
    ]
    W = 1000
    rendered = []
    for title, rel, fid, pb, pa in rows:
        w, h, tr, px = G.load_px(rel, fid)
        scale = max(4, min(14, 330 // max(h, 1), 300 // max(w, 1)))
        rendered.append((title, G.sprite(w, h, px, pb, tr, scale), G.sprite(w, h, px, pa, tr, scale), fid))
    pair_h = max(r[1].size[1] for r in rendered)
    header = 150
    row_h = pair_h + 150
    H = header + row_h * len(rows) + 10
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 8), 'Goalie map additions  —  before / after', fill=G.TITLE, font=F(22))
    d.text((12, 40), 'New: PC 185 → SNES 40,  PC 188 → SNES 42,  PC 181 → SNES 37 (TENTATIVE: Abdul said maybe).', fill=G.SUB, font=F(15))
    d.text((12, 62), 'Goalie frames and the two guide ports only. 145 → 42 stays; slot 42 takes PC 145\'s colour going to 94S.', fill=G.SUB, font=F(15))
    d.text((12, 84), 'Going to 95 PC every index takes its own slot\'s colour, so 145 and 188 both get SNES 42\'s.', fill=G.CYAN, font=F(15))
    d.text((12, 106), 'Frame pixels are untouched. Player frames are unchanged (this map is goalie frames only).', fill=G.MUTED, font=F(14))
    d.text((80, 130), 'BEFORE  (164, 145, 0, 151, 152)', fill=G.MUTED, font=F(15))
    d.text((520, 130), 'AFTER  (+ 181, 185, 188)', fill=G.TITLE, font=F(15))
    y = header
    for k, (title, a, b, fid) in enumerate(rendered):
        d.rectangle([0, y, W, y + row_h - 6], fill=(24, 27, 36))
        d.text((12, y + 6), title, fill=G.TITLE, font=F(16))
        im.paste(a, (80, y + 34))
        im.paste(b, (520, y + 34))
        sy = y + 34 + pair_h + 8
        if k == 0:
            d.text((12, sy), 'SNES slots:', fill=G.MUTED, font=F(14))
            swatch_strip(d, 120, sy - 4, [('37 (181?)', 37), ('40 (185)', 40), ('42 (145)', 42)], s_before, s_after, F(14))
        else:
            d.text((12, sy), 'PC indices:', fill=G.MUTED, font=F(14))
            swatch_strip(d, 120, sy - 4, [('181 → 37?', 181), ('185 → 40', 185), ('188 → 42', 188)], p_before, p_after, F(14))
        y += row_h
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)

if __name__ == '__main__':
    main()
