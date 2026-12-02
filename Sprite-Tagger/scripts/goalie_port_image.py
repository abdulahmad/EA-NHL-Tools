"""Before/after of the confirmed 95 PC <-> 94S goalie palette maps (GEO-42).

samples/59_goalie_port_before_after.png — at most 1000 px wide.
Player control frames stay the same (slot meanings unchanged). Locked 34 stays black.
Frame pixels are not modified.
"""
import os, json, base64
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OUT = os.path.join(ROOT, 'samples', '59_goalie_port_before_after.png')
BG = (16, 18, 24)
TITLE = (255, 230, 80)
SUB = (230, 230, 230)
MUTED = (170, 176, 188)
CYAN = (130, 200, 255)
OK = (200, 220, 120)

def F(n):
    return ImageFont.truetype(FONT, n)

def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))

def load_px(rel, fid):
    doc = J(rel)
    fr = doc['frames'][str(fid)]
    return fr['w'], fr['h'], doc.get('transparent', 255 if '95pc' in rel else 0), list(base64.b64decode(fr['b64']))

def zone_base(rel):
    pal = [[90, 90, 90] for _ in range(256)]
    for e in J(rel)['entries']:
        pal[e['index']] = list(e['rgb'])
    return pal

def apply(port, pal):
    for k, v in (port.get('colours') or {}).items():
        if v is not None:
            pal[int(k)] = list(v)
    return pal

def apply_locked(game, pal):
    L = J('palettes/locked_stock.json')['games'][game]['colours']
    for k, v in L.items():
        pal[int(k)] = list(v)
    # object palettes too (shadow etc.) — skip team 32-47 / 0 on consoles
    obj = (J('palettes/object_palettes.json')['games'].get(game) or {}).get('colours') or {}
    for k, v in obj.items():
        i = int(k)
        if game != '95PC' and (i == 0 or 32 <= i <= 47):
            continue
        pal[i] = list(v)
    # locked again so stock wins
    for k, v in L.items():
        pal[int(k)] = list(v)
    return pal

def palettes(skip=()):
    """skip: PC indices left out of the map (sample 59 shows the first confirmed map only)."""
    m = J('palettes/goalie_pc_snes_map.json')
    m['pc_to_snes'] = {k: v for k, v in m['pc_to_snes'].items() if k not in skip}
    pc_guide = zone_base('zones/pc95.json')
    snes_guide = apply(J('palettes/snes94_guide.json'), zone_base('zones/snes94.json'))
    # 94S + 95 PC guide
    s_before = apply_locked('94S', apply(J('palettes/port_pcguide_to_94s.json'), zone_base('zones/snes94.json')))
    s_after = [c[:] for c in s_before]
    prim = m.get('snes_primary') or {}
    done = set()
    for pc, snes in m['pc_to_snes'].items():
        if int(snes) == 34 or int(snes) in done:
            continue
        done.add(int(snes))
        s_after[int(snes)] = list(pc_guide[int(prim.get(str(snes), pc))])
    s_after = apply_locked('94S', s_after)
    # 95 PC + 94S guide
    p_before = apply_locked('95PC', apply(J('palettes/port_snesguide_to_95pc.json'), zone_base('zones/pc95.json')))
    p_after = [c[:] for c in p_before]
    for pc, snes in m['pc_to_snes'].items():
        p_after[int(pc)] = list(snes_guide[int(snes)])
    p_after = apply_locked('95PC', p_after)
    return s_before, s_after, p_before, p_after

def sprite(w, h, px, pal, tr, scale, bg=BG):
    im = Image.new('RGB', (w * scale, h * scale), bg)
    p = im.load()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            c = (28, 32, 40) if v == tr else tuple(pal[v])
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = c
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], outline=(200, 200, 210))
    return im

def main():
    s_before, s_after, p_before, p_after = palettes(skip=J('palettes/goalie_pc_snes_map.json').get('added_2026_12_02', []))
    rows = [
        ('94S #546  SPAgready S  ·  95 PC guide on 94S',
         'frames/94s.anim.frames.json', 546, s_before, s_after, False),
        ('94S #534  SPAgready N (back)  ·  95 PC guide on 94S',
         'frames/94s.anim.frames.json', 534, s_before, s_after, False),
        ('94S #6  player (control)  ·  33 stays skate-blade grey, 42 stays sock stripe',
         'frames/94s.anim.frames.json', 6, s_before, s_after, True),
        ('95 PC #418  SPAgready S  ·  94S guide on 95 PC',
         'frames/95pc.frames.json', 418, p_before, p_after, False),
        ('95 PC #406  SPAgready N (back)  ·  94S guide on 95 PC',
         'frames/95pc.frames.json', 406, p_before, p_after, False),
        ('95 PC #373  player (control)  ·  164 / 145 / 151 stay on the shared port',
         'frames/95pc.frames.json', 373, p_before, p_after, True),
    ]
    # scale each pair to fit half the width
    header = 168
    rendered = []
    for title, rel, fid, pb, pa, ctrl in rows:
        w, h, tr, px = load_px(rel, fid)
        scale = max(3, min(8, 200 // max(h, 1), 220 // max(w, 1)))
        a = sprite(w, h, px, pb, tr, scale)
        b = sprite(w, h, px, pa, tr, scale)
        rendered.append((title, a, b, ctrl, fid))
    pair_h = max(t[1].size[1] for t in rendered)
    row_h = pair_h + 52
    W = 1000
    H = header + row_h * len(rows) + 16
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    f1, f2, fh = F(20), F(14), F(13)
    d.text((12, 8), 'Goalie palette maps, 95 PC ↔ 94S  —  before / after', fill=TITLE, font=f1)
    d.text((12, 36), 'Goalie frames only, and only the guide ports (gpcguide / snesguide). Team jerseys are unchanged.', fill=SUB, font=f2)
    # Caption as drawn on sample 59 (2 Dec 2026, before 146→35). Do not regenerate 59; see sample 69.
    d.text((12, 56), 'Confirmed: 164→33 (pads), 145→42, 0/151/152→34 (locked black). 146 is unmapped (SNES 31 is not a team slot).', fill=SUB, font=f2)
    d.text((12, 76), 'Player controls on the right look the same in both columns — player slot meanings are not changed.', fill=CYAN, font=fh)
    d.text((12, 96), 'Locked 34 stays black. Nothing in the frame pixels or Abdul’s data was edited.', fill=MUTED, font=fh)
    # column heads
    d.text((80, 128), 'BEFORE  (shared port, every frame)', fill=MUTED, font=f2)
    d.text((520, 128), 'AFTER  (goalie-frame maps)', fill=TITLE, font=f2)
    y = header
    for title, a, b, ctrl, fid in rendered:
        d.rectangle([0, y, W, y + row_h - 6], fill=(24, 27, 36) if not ctrl else (22, 30, 28))
        d.text((12, y + 6), title, fill=OK if ctrl else TITLE, font=fh)
        d.text((80, y + 26), 'before', fill=MUTED, font=F(11))
        d.text((520, y + 26), 'after' + ('  (same)' if ctrl else ''), fill=TITLE, font=F(11))
        im.paste(a, (80, y + 42))
        im.paste(b, (520, y + 42))
        y += row_h
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    im.save(OUT)
    print('wrote', OUT, im.size)

if __name__ == '__main__':
    main()
