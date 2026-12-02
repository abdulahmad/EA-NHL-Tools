"""Before/after of the lighter goalie mask in the SNES guide palette (GEO-42 follow-up, 2 Dec 2026).
samples/71_goalie_mask_lighter_before_after.png, at most 1000 px wide. Frame pixels are not modified.

Top: 95 PC goalie #418 SPAgready S with the 94S guide on 95 PC (numbers = PC index; 164 is the mask / pads and maps to SNES 33).
Bottom: 94S goalie #546 SPAgready S in the 94S guide (numbers = SNES zone; 33 is the mask and the pads).
"""
import os
from PIL import Image, ImageDraw
import goalie_port_image as G
import arm_zone_35_image as A

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '71_goalie_mask_lighter_before_after.png')
F = G.F
OLD_33 = [36, 36, 36]  # the guide's skate-blade grey, used for the goalie mask before this change

def main():
    m = G.J('palettes/goalie_pc_snes_map.json')
    new33 = m['goalie_snes_guide_colours']['colours']['33']
    sguide = G.apply(G.J('palettes/snes94_guide.json'), G.zone_base('zones/snes94.json'))
    # 95 PC + 94S guide, goalie frame
    base = A.pal95(G.J('palettes/port_snesguide_to_95pc.json'))
    def pc_goalie(c33):
        p = [c[:] for c in base]
        for pc, snes in m['pc_to_snes'].items():
            p[int(pc)] = list(c33 if int(snes) == 33 else sguide[int(snes)])
        return G.apply_locked('95PC', p)
    pc_b, pc_a = pc_goalie(OLD_33), pc_goalie(new33)
    # 94S in the guide
    s_base = G.apply_locked('94S', sguide)
    s_b = [c[:] for c in s_base]; s_b[33] = list(OLD_33)
    s_a = [c[:] for c in s_base]; s_a[33] = list(new33)
    s_b, s_a = G.apply_locked('94S', s_b), G.apply_locked('94S', s_a)
    w, h, tr, px = G.load_px('frames/95pc.frames.json', 418)
    c1 = A.numbered(w, h, px, pc_b, tr, (10, 0, 31, 17), 22, F(9), ring={164})
    c2 = A.numbered(w, h, px, pc_a, tr, (10, 0, 31, 17), 22, F(9), ring={164})
    w2, h2, tr2, px2 = G.load_px('frames/94s.anim.frames.json', 546)
    d1 = A.numbered(w2, h2, px2, s_b, tr2, (2, 0, 27, 18), 18, F(10), ring={33})
    d2 = A.numbered(w2, h2, px2, s_a, tr2, (2, 0, 27, 18), 18, F(10), ring={33})
    W = 1000
    header = 108
    sec1 = 50 + c1.size[1] + 14
    sec2 = 50 + d1.size[1] + 70
    im = Image.new('RGB', (W, header + sec1 + sec2 + 6), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'Goalie mask: lighter in the SNES guide palette', fill=G.TITLE, font=F(22))
    d.text((12, 36), 'SNES 33 is the skate blade on players (dark grey, unchanged) but the mask and pads on goalies.', fill=G.SUB, font=F(14))
    d.text((12, 56), 'On goalie frames only, 33 now takes a light grey (252). It is the one guide grey no other zone uses, so zones stay unique.', fill=G.SUB, font=F(14))
    d.text((12, 76), 'White ring = zone 33 (PC 164 on #418). Player frames, 94G / 93G and the shared ports are unchanged.', fill=G.CYAN, font=F(14))
    d.text((12, 94), 'Frame pixels are untouched.', fill=G.MUTED, font=F(12))
    y = header
    for title, a, b, ysz in (('95 PC #418  SPAgready S  ·  94S guide on 95 PC  ·  numbers = PC index (rows 0-16)', c1, c2, c1.size[1]),
                             ('94S #546  SPAgready S  ·  94S guide  ·  numbers = SNES zone (rows 0-17)', d1, d2, d1.size[1])):
        d.rectangle([0, y, W, y + (sec1 if a is c1 else sec2) - 6], fill=(24, 27, 36))
        d.text((12, y + 4), title, fill=G.TITLE, font=F(16))
        d.text((12, y + 26), 'BEFORE  (33 = dark grey 36)', fill=G.MUTED, font=F(14))
        d.text((520, y + 26), 'AFTER  (33 = light grey 252)', fill=G.TITLE, font=F(14))
        im.paste(a, (12, y + 48)); im.paste(b, (520, y + 48))
        if a is d1:
            cy = y + 48 + a.size[1] + 10
            A.chip_ = None
            for i, (rgb, lab, sub) in enumerate(((OLD_33, '33 before', 'mask + pads'), (new33, '33 after', 'mask + pads'),
                                                  (s_a[34], '34', 'outline (locked)'), (s_a[40], '40', 'top stripe'))):
                A.chip(d, 12 + i * 240, cy, rgb, lab, sub)
        y += sec1 if a is c1 else sec2
    if im.size[0] > 1000:
        raise SystemExit('too wide')
    im.save(OUT)
    print('wrote', OUT, im.size)

if __name__ == '__main__':
    main()
