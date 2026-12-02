"""Before/after of the 2 Dec 2026 arm-zone follow-up (GEO-42): SNES 35 is the arm base (forearm + upper arm),
and the three SNES stripe zones 40 / 41 / 42 get distinct colours in the 95 PC guide on 94S.
samples/70_arm_zone_35_stripes_before_after.png, at most 1000 px wide. Frame pixels are not modified.

Top: 94S #194 SPAcelebrate S, 95 PC guide on 94S, zone numbers drawn in each pixel (rows 16-39).
Bottom: 95 PC #193 SPAcelebrate S, 94S guide on 95 PC, PC indices (left arm, rows 19-30).
"""
import os, json, subprocess, collections
from PIL import Image, ImageDraw
import goalie_port_image as G

ROOT = G.ROOT
OUT = os.path.join(ROOT, 'samples', '70_arm_zone_35_stripes_before_after.png')
F = G.F

# Colours on main at 63a4a2cf (after PR #246), before this follow-up. Fixed here so the picture
# can be regenerated after the change has merged.
OLD_P2S = {'35': [255, 180, 180], '41': [110, 0, 0]}
OLD_S2P = {'144': [72, 72, 252], '145': [108, 108, 252], '156': [144, 144, 252], '157': [108, 108, 252], '158': [72, 72, 252]}

def old_json(rel):
    port = G.J(rel)
    port['colours'] = dict(port['colours'])
    port['colours'].update(OLD_P2S if 'pcguide_to_94s' in rel else OLD_S2P)
    return port

def pal94s(port):
    return G.apply_locked('94S', G.apply(port, G.zone_base('zones/snes94.json')))

def pal95(port):
    return G.apply_locked('95PC', G.apply(port, G.zone_base('zones/pc95.json')))

def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def numbered(w, h, px, pal, tr, box, cell, font, keep=None, ring=None):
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
            if ring and v in ring:
                d.rectangle([r[0] + 1, r[1] + 1, r[2] - 1, r[3] - 1], outline=(255, 255, 255), width=2)
            tc = (0, 0, 0) if lum(c) > 120 else (255, 255, 255)
            d.text(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), str(v), fill=tc, font=font, anchor='mm')
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im

def chip(d, x, y, rgb, label, sub=None):
    d.rectangle([x, y, x + 44, y + 30], fill=tuple(rgb), outline=(235, 235, 235), width=2)
    d.text((x + 52, y + 15), label, fill=G.TITLE, font=F(15), anchor='lm')
    if sub:
        d.text((x + 52, y + 33), sub, fill=G.MUTED, font=F(12), anchor='lm')

def main():
    snes_old = pal94s(old_json('palettes/port_pcguide_to_94s.json'))
    snes_new = pal94s(G.J('palettes/port_pcguide_to_94s.json'))
    pc_old = pal95(old_json('palettes/port_snesguide_to_95pc.json'))
    pc_new = pal95(G.J('palettes/port_snesguide_to_95pc.json'))
    w, h, tr, px = G.load_px('frames/94s.anim.frames.json', 194)
    # breakdown of the 194 pixels by SNES zone and band
    cnt = collections.defaultdict(collections.Counter)
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            if v == tr:
                continue
            band = 'arm' if y <= 25 else ('torso' if y <= 33 else 'legs')
            cnt[band][v] += 1
    arm35_fore = sum(1 for y in range(0, 22) for x in range(w) if px[y * w + x] == 35)
    arm35_up = sum(1 for y in range(22, 26) for x in range(w) if px[y * w + x] == 35)
    W = 1000
    cell = 17
    box = (0, 16, 22, 40)
    a = numbered(w, h, px, snes_old, tr, box, cell, F(10), ring={35, 40, 41, 42})
    b = numbered(w, h, px, snes_new, tr, box, cell, F(10), ring={35, 40, 41, 42})
    w2, h2, tr2, px2 = G.load_px('frames/95pc.frames.json', 193)
    box2 = (3, 19, 17, 31)
    cell2 = 22
    c = numbered(w2, h2, px2, pc_old, tr2, box2, cell2, F(9), ring={144, 145, 146, 156, 157, 158})
    d_ = numbered(w2, h2, px2, pc_new, tr2, box2, cell2, F(9), ring={144, 145, 146, 156, 157, 158})
    header = 128
    sec1 = 28 + a.size[1] + 150
    sec2 = 28 + c.size[1] + 52
    brk = 118
    H = header + sec1 + sec2 + brk
    im = Image.new('RGB', (W, H), G.BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), 'SNES 35 is the whole arm; stripes 40 / 41 / 42 now differ', fill=G.TITLE, font=F(22))
    d.text((12, 36), 'Frame census (457 linked 94S / 95 PC pairs): SNES 35 = PC forearm 144-146 + upper arm 156-158 (37-64% of each).', fill=G.SUB, font=F(14))
    d.text((12, 56), 'Jersey 165-167 are only 3-9% on 35, so 35 is not the torso sides. Many PC zones, one SNES zone.', fill=G.SUB, font=F(14))
    d.text((12, 76), 'PC guide on 94S: 35 is now a red from the upper arm (PC 157), not pink 146. Bottom stripe 41 is now light yellow (PC 160).', fill=G.CYAN, font=F(14))
    d.text((12, 96), 'Goalie map unchanged (146 → 35 still holds on goalie frames). Numbers are zone / palette indices. White ring = zones changed.', fill=G.MUTED, font=F(13))
    y = header
    d.rectangle([0, y, W, y + sec1 - 6], fill=(24, 27, 36))
    d.text((12, y + 4), '94S #194  SPAcelebrate S  ·  95 PC guide on 94S  ·  numbers = SNES zone', fill=G.TITLE, font=F(16))
    d.text((12 + 0, y + 26 + 0), 'BEFORE', fill=G.MUTED, font=F(14))
    d.text((520, y + 26), 'AFTER', fill=G.TITLE, font=F(14))
    im.paste(a, (12, y + 46)); im.paste(b, (520, y + 46))
    cy = y + 46 + a.size[1] + 10
    chip(d, 12, cy, snes_old[35], '35 before', 'forearm light 146 (pink)')
    chip(d, 262, cy, snes_new[35], '35 after', 'upper arm 157 (red)')
    chip(d, 520, cy, snes_old[41], '41 before', 'dark red 147')
    chip(d, 770, cy, snes_new[41], '41 after', 'light yellow 160')
    chip(d, 12, cy + 50, snes_new[40], '40 top (navy)', 'unchanged')
    chip(d, 262, cy + 50, snes_new[42], '42 middle (orange)', 'unchanged')
    y += sec1
    d.rectangle([0, y, W, y + sec2 - 6], fill=(24, 27, 36))
    d.text((12, y + 4), '95 PC #193  SPAcelebrate S  ·  94S guide on 95 PC  ·  numbers = PC index (left arm, rows 19-30)', fill=G.TITLE, font=F(16))
    d.text((12, y + 26), 'BEFORE', fill=G.MUTED, font=F(14)); d.text((520, y + 26), 'AFTER', fill=G.TITLE, font=F(14))
    im.paste(c, (12, y + 46)); im.paste(d_, (520, y + 46))
    d.text((340, y + 80), 'Ringed: 144-146', fill=G.SUB, font=F(13)); d.text((340, y + 98), 'and 156-158', fill=G.SUB, font=F(13))
    d.text((340, y + 124), 'now one SNES 35', fill=G.CYAN, font=F(13)); d.text((340, y + 142), 'colour (light blue).', fill=G.CYAN, font=F(13))
    y += sec2
    d.rectangle([0, y, W, y + brk - 4], fill=(22, 30, 28))
    d.text((12, y + 4), '94S #194: which SNES zone each pixel group is', fill=G.TITLE, font=F(16))
    f = lambda band, ks: '  '.join('%d ×%d' % (k, cnt[band][k]) for k in ks)
    d.text((12, y + 28), 'Arms (rows 16-25): ' + f('arm', (35, 40, 41, 42)) + '   (35: forearm rows <22 ×%d, upper arm ×%d)' % (arm35_fore, arm35_up), fill=G.SUB, font=F(13))
    d.text((12, y + 48), 'Shoulder yoke (rows <=25): ' + f('arm', (38, 45)) + '    Torso sides / body (rows 26-33): ' + f('torso', (43, 44, 40, 41, 42)), fill=G.SUB, font=F(13))
    d.text((12, y + 68), 'Legs (rows 34+): ' + f('legs', (36, 37, 40, 41, 42)), fill=G.SUB, font=F(13))
    d.text((12, y + 88), 'Stripes: 40 top, 42 middle, 41 bottom (arm, waist; 40 / 42 also socks). Torso side is jersey 43 / 44, not 35.', fill=G.CYAN, font=F(13))
    if im.size[0] > 1000:
        raise SystemExit('too wide')
    im.save(OUT)
    print('wrote', OUT, im.size)

if __name__ == '__main__':
    main()
