"""Before/after of the goalie-arm SNES 35 fix (GEO-42 follow-up after PR #247).

samples/72_goalie_arm_35_before_after.png, at most 1000 px wide, kept short.
On 94S goalie frames slot 35 was still pink PC 146; it now takes the same upper-arm red
(PC 157) as players. On 95 PC goalie frames, arm indices 153-158 all take SNES guide 35.
146 -> 35 stays a mapping fact but does not supply the 94S colour.
Frame pixels are not modified.
"""
from PIL import Image, ImageDraw
import os
import goalie_port_image as G
import arm_zone_35_image as A

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '72_goalie_arm_35_before_after.png')
F = G.F
# Colours on main after #247/#248, before this follow-up.
OLD_35 = [255, 180, 180]  # PC 146, was snes_primary for goalie slot 35
NEW_35 = [230, 0, 0]      # PC 157
SG35 = G.J('palettes/snes94_guide.json')['colours']['35']  # [180, 180, 252]
SG40 = G.J('palettes/snes94_guide.json')['colours']['40']  # [180, 180, 180]


def pc_goalie(arm_to_35):
    """95 PC + 94S guide, with the current goalie map, optionally sending 153-155 to 35."""
    m = G.J('palettes/goalie_pc_snes_map.json')
    sguide = G.apply(G.J('palettes/snes94_guide.json'), G.zone_base('zones/snes94.json'))
    gc = (m.get('goalie_snes_guide_colours') or {}).get('colours') or {}
    p = A.pal95(G.J('palettes/port_snesguide_to_95pc.json'))
    mapping = dict(m['pc_to_snes'])
    if not arm_to_35:
        for i in (153, 154, 155, 156, 157, 158):
            mapping.pop(str(i), None)
    for pc, snes in mapping.items():
        c = gc.get(str(snes)) or sguide[int(snes)]
        p[int(pc)] = list(c)
    return G.apply_locked('95PC', p)


def snes_goalie(c35):
    """94S + 95 PC guide, goalie maps applied, slot 35 forced to c35."""
    m = G.J('palettes/goalie_pc_snes_map.json')
    p2s = G.J('palettes/port_pcguide_to_94s.json')
    pal = A.pal94s(p2s)
    pc_guide = G.zone_base('zones/pc95.json')
    prim = dict(m.get('snes_primary') or {})
    done = set()
    for pc, snes in m['pc_to_snes'].items():
        if int(snes) == 34 or int(snes) in done:
            continue
        done.add(int(snes))
        if int(snes) == 35:
            continue  # set below
        frm = prim.get(str(snes), pc)
        pal[int(snes)] = list(pc_guide[int(frm)])
    pal[35] = list(c35)
    return G.apply_locked('94S', pal)


def main():
    pc_b, pc_a = pc_goalie(False), pc_goalie(True)
    s_b, s_a = snes_goalie(OLD_35), snes_goalie(NEW_35)
    w, h, tr, px = G.load_px('frames/95pc.frames.json', 418)
    # both arms, rows 4-9, cols 12-29
    a = A.numbered(w, h, px, pc_b, tr, (12, 4, 29, 10), 26, F(10), ring={153, 154, 155, 156, 157, 158})
    b = A.numbered(w, h, px, pc_a, tr, (12, 4, 29, 10), 26, F(10), ring={153, 154, 155, 156, 157, 158})
    w2, h2, tr2, px2 = G.load_px('frames/94s.anim.frames.json', 546)
    c = A.numbered(w2, h2, px2, s_b, tr2, (7, 5, 26, 12), 24, F(11), ring={35})
    d = A.numbered(w2, h2, px2, s_a, tr2, (7, 5, 26, 12), 24, F(11), ring={35})
    W = 1000
    header = 100
    sec1 = 48 + a.size[1] + 8
    sec2 = 48 + c.size[1] + 72
    im = Image.new('RGB', (W, header + sec1 + sec2 + 4), G.BG)
    dr = ImageDraw.Draw(im)
    dr.text((12, 6), 'Goalie arms: SNES 35 uses the same red as players', fill=G.TITLE, font=F(22))
    dr.text((12, 34), '94S goalies were still pink (PC 146). Slot 35 now takes PC 157 (upper arm red). 146 → 35 stays a fact.', fill=G.SUB, font=F(14))
    dr.text((12, 54), '95 PC goalies: arm indices 153-158 all take SNES 35. Glove 144-152, blocker and mask are unchanged.', fill=G.SUB, font=F(14))
    dr.text((12, 74), 'White ring = arm (153-158 on #418, zone 35 on #546). Numbers are palette indices. Frame pixels untouched.', fill=G.CYAN, font=F(13))
    y = header
    for title, left, right, first in (
        ('95 PC #418  SPAgready S  ·  94S guide on 95 PC  ·  numbers = PC index (both arms, rows 4-9)', a, b, True),
        ('94S #546  SPAgready S  ·  95 PC guide on 94S  ·  numbers = SNES zone (arms, rows 5-11)', c, d, False),
    ):
        hsec = sec1 if first else sec2
        dr.rectangle([0, y, W, y + hsec - 6], fill=(24, 27, 36))
        dr.text((12, y + 4), title, fill=G.TITLE, font=F(15))
        dr.text((12, y + 24), 'BEFORE', fill=G.MUTED, font=F(14))
        dr.text((520, y + 24), 'AFTER', fill=G.TITLE, font=F(14))
        im.paste(left, (12, y + 44))
        im.paste(right, (520, y + 44))
        if not first:
            cy = y + 44 + left.size[1] + 8
            A.chip(dr, 12, cy, OLD_35, '35 before', 'PC 146 pink')
            A.chip(dr, 260, cy, NEW_35, '35 after', 'PC 157 red')
            A.chip(dr, 508, cy, SG40, '153-155 before', 'were SNES 40')
            A.chip(dr, 756, cy, SG35, '153-158 after', 'SNES 35')
        y += hsec
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)


if __name__ == '__main__':
    main()
