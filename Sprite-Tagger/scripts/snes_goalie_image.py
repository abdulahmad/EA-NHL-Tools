"""Before/after sample 51 and numbered overlay 52: 94S goalie colours.

Before: census-unmapped SNES 33, 36, 40 and 45 kept 94S zone-view identity
colours (pale gold, grey, white, navy), so 94S goalies looked like a different
team. Index 33 is the large pad / torso / mask region, not just skate blades.
After: confirmed-role fills from snes_from_genesis_role_map / pc_to_snes_role_map.
At most 1000 px wide; big high-contrast labels; never red beside green in the labels.
"""
import os, json, base64, collections
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OUT51 = os.path.join(ROOT, 'samples', '51_snes_goalie_before_after.png')
OUT52 = os.path.join(ROOT, 'samples', '52_snes_goalie_index_overlay.png')

def F(n):
    return ImageFont.truetype(FONT, n)

def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))

def load_frames(rel):
    d = J(rel)
    return d['frames'], d['transparent']

def decode(fr, fid):
    v = fr[str(fid)]
    return v['w'], v['h'], list(base64.b64decode(v['b64']))

def entries(path):
    pal = [[90, 90, 90] for _ in range(256)]
    names = [''] * 256
    for e in J(path)['entries']:
        pal[e['index']] = list(e['rgb'])
        names[e['index']] = e.get('name', '')
    return pal, names

base_g, names_g = entries('zones/genesis94.json')
base_s, names_s = entries('zones/snes94.json')
base_p, names_p = entries('zones/pc95.json')
p2s = {int(k): v for k, v in J('palettes/port_pcguide_to_94s.json')['colours'].items()}
a2s = {int(k): v for k, v in J('palettes/port_abdulgen_to_94s.json')['colours'].items()}
s2g = {int(k): v for k, v in J('palettes/port_snesguide_to_94g.json')['colours'].items()}
s2p = {int(k): v for k, v in J('palettes/port_snesguide_to_95pc.json')['colours'].items()}
sg = {int(k): v for k, v in J('palettes/snes94_guide.json')['colours'].items()}
gpc = {int(k): v for k, v in J('palettes/unique_pc_to_genesis.json')['colours'].items()}
abdul = {int(k): v for k, v in J('palettes/abdul_genesis_fight_psd.json')['colours'].items()}
zmap = J('palettes/zone_map.json')
s2gen = {int(k): v.get('genesis') for k, v in zmap['snes_to_genesis'].items()}
role = {int(k): v['genesis'] for k, v in zmap['snes_from_genesis_role_map'].items() if k != 'note'}
locked = J('palettes/locked_stock.json')['games']
objpal = J('palettes/object_palettes.json')['games']
TOR = J('palettes/teams_94g.json')['teams']['TOR']['home']
pcmap = J('palettes/pc_to_genesis_map.json')['map']

# Pre-fix ports (33/45 unmapped on pcguide; 33/40/45 unmapped on abdul; 144/158/167 unmapped on s2p)
old_p2s = {k: v for k, v in p2s.items() if k not in (33, 45)}
old_a2s = {k: v for k, v in a2s.items() if k not in (33, 40, 45)}
old_s2p = {k: v for k, v in s2p.items() if k not in (144, 158, 167)}

def apply_obj_locked(game, pal):
    pal = [list(c) for c in pal]
    for k, v in (objpal.get(game) or {}).get('colours', {}).items():
        i = int(k)
        if game != '95PC' and (i == 0 or 32 <= i <= 47):
            continue
        pal[i] = list(v)
    for k, v in (locked.get(game) or {}).get('colours', {}).items():
        pal[int(k)] = list(v)
    return pal

def pal_94s_gteam(use_role):
    gp = {i: list(c) for i, c in enumerate(base_g)}
    for k in range(1, 16):
        gp[32 + k] = list(TOR[k])
    pal = [list(c) for c in base_s]
    for k, gen in s2gen.items():
        if gen is not None and gp.get(gen):
            pal[k] = list(gp[gen])
    if use_role:
        for k, gen in role.items():
            if gen is not None and gp.get(gen):
                pal[k] = list(gp[gen])
    return apply_obj_locked('94S', pal)

def pal_94s_port(port):
    pal = [list(c) for c in base_s]
    for k, v in port.items():
        pal[k] = list(v)
    return apply_obj_locked('94S', pal)

def pal_gteam(game):
    gp = {i: list(c) for i, c in enumerate(base_g)}
    for k in range(1, 16):
        gp[32 + k] = list(TOR[k])
    if game == '95PC':
        pal = [list(c) for c in base_p]
        for i, g in enumerate(pcmap):
            if g is not None and g >= 0 and gp.get(g):
                pal[i] = list(gp[g])
    else:
        pal = [list(gp.get(i, [90,90,90])) for i in range(256)]
    return apply_obj_locked(game, pal)

def pal_gpc(game):
    if game == '95PC':
        pal = [list(c) for c in base_p]
    elif game == '94S':
        return pal_94s_port(p2s)
    else:
        pal = [list(c) for c in base_g]
        for k, v in gpc.items():
            pal[k] = list(v)
    return apply_obj_locked(game, pal)

def pal_snes(game, s2p_override=None):
    P = {'94G': s2g, '93G': s2g, '94S': sg, '95PC': s2p_override if s2p_override is not None else s2p}
    pal = [list(c) for c in {'94G': base_g, '93G': base_g, '94S': base_s, '95PC': base_p}[game]]
    for k, v in P[game].items():
        pal[k] = list(v)
    return apply_obj_locked(game, pal)

FR = {
    '95PC': load_frames('frames/95pc.frames.json'),
    '94S': load_frames('frames/94s.anim.frames.json'),
    '94G': load_frames('frames/94g.frames.json'),
    '93G': load_frames('frames/93g.anim.frames.json'),
}

def sprite(game, fid, pal, scale, bg=(16, 18, 24)):
    fr, trans = FR[game]
    w, h, px = decode(fr, fid)
    im = Image.new('RGB', (w * scale, h * scale), bg)
    p = im.load()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            if v == trans:
                c = (28, 32, 40)
            else:
                c = tuple(pal[v])
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = c
    return im

def outline(im, color=(255, 255, 255), t=2):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(t):
        d.rectangle([i, i, w - 1 - i, h - 1 - i], outline=color)
    return im

BG = (16, 18, 24)
TITLE = (255, 230, 80)
SUB = (240, 240, 240)
MUTED = (180, 180, 190)
PHANTOM = (255, 210, 80)

# ---------- sample 51 ----------
W = 1000
H = 900
img = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(img)
d.text((12, 6), '94S goalie colours: zone-view leftovers vs filled roles', fill=TITLE, font=F(20))
d.text((12, 30), 'Index 33 (pale gold) is the pads — not a new team. Locked colours unchanged.', fill=SUB, font=F(14))

def swatch_row(d, x, y, pal_old, pal_new, items, col_w=196):
    """items: list of (index, short name). Two lines per item (before/after)."""
    for i, (idx, name) in enumerate(items):
        cx = x + (i % 5) * col_w
        cy = y + (i // 5) * 44
        for pal, tag, dy in ((pal_old, 'b', 0), (pal_new, 'a', 18)):
            d.rectangle([cx, cy + dy, cx + 14, cy + dy + 14], fill=tuple(pal[idx]), outline=(255, 255, 255))
            r, g, b = pal[idx]
            d.text((cx + 18, cy + dy), f'{name} {tag}  {r} {g} {b}', fill=SUB, font=F(10))

y = 54
# --- Row: gteam TOR ---
d.rectangle([8, y, W - 8, y + 24], fill=(32, 36, 48))
d.text((12, y + 3), 'Team jersey, 94G C port  —  TOR home   (95 PC / 94G / 93G already navy-white-blue)', fill=TITLE, font=F(14))
y += 28
d.text((12, y), 'Already correct', fill=MUTED, font=F(12))
d.text((520, y), '94S #546 and #534', fill=SUB, font=F(12))
y += 16
x = 12
for lab, g, fid, pal in (
    ('95 PC #418', '95PC', 418, pal_gteam('95PC')),
    ('94G #419', '94G', 419, pal_gteam('94G')),
    ('93G #419', '93G', 419, pal_gteam('93G')),
):
    sp = outline(sprite(g, fid, pal, 3))
    d.text((x, y), lab, fill=SUB, font=F(12))
    img.paste(sp, (x, y + 14))
    x += max(sp.size[0], 90) + 14

x = 500
for fid in (546, 534):
    for lab, pal, col in (('BEFORE', pal_94s_gteam(False), PHANTOM), ('AFTER', pal_94s_gteam(True), (160, 220, 255))):
        sp = outline(sprite('94S', fid, pal, 3), col)
        d.text((x, y), f'#{fid} {lab}', fill=col, font=F(11))
        img.paste(sp, (x, y + 14))
        x += sp.size[0] + 12

y += 130
d.text((12, y), '94S leftovers (42 stays unmapped: Genesis colour C is already the yoke)', fill=MUTED, font=F(12))
y += 16
swatch_row(d, 12, y, pal_94s_gteam(False), pal_94s_gteam(True),
           [(33, '33 pad'), (36, '36 pant'), (40, '40 stripe'), (45, '45 yoke'), (42, '42 mid')])
y += 44

# --- Row: gpcguide ---
d.rectangle([8, y, W - 8, y + 24], fill=(32, 36, 48))
d.text((12, y + 3), '95 PC guide ported onto 94S  —  unmapped 33 and 45 were pale gold and navy', fill=TITLE, font=F(14))
y += 28
x = 12
sp = outline(sprite('95PC', 418, pal_gpc('95PC'), 3))
d.text((x, y), '95 PC #418', fill=SUB, font=F(12))
img.paste(sp, (x, y + 14))
x += sp.size[0] + 24
for fid in (546, 534):
    for lab, pal, col in (('BEFORE', pal_94s_port(old_p2s), PHANTOM), ('AFTER', pal_94s_port(p2s), (160, 220, 255))):
        sp = outline(sprite('94S', fid, pal, 3), col)
        d.text((x, y), f'#{fid} {lab}', fill=col, font=F(11))
        img.paste(sp, (x, y + 14))
        x += sp.size[0] + 12

y += 130
d.text((12, y), '33 pad/blade after (36,36,36)    45 yoke after (0,0,255)    locked 34 / 39 / 46 / 47 unchanged', fill=SUB, font=F(12))
y += 16
swatch_row(d, 12, y, pal_94s_port(old_p2s), pal_94s_port(p2s),
           [(33, '33'), (45, '45'), (34, '34 lock'), (39, '39 lock'), (46, '46 lock'), (47, '47 lock')], col_w=196)
y += 88  # two rows of locked swatches

# --- Row: snesguide on 95 PC ---
d.rectangle([8, y, W - 8, y + 24], fill=(32, 36, 48))
d.text((12, y + 3), '94S guide on 95 PC  —  144 / 158 / 167 (arm and jersey dark) were zone-view red', fill=TITLE, font=F(14))
y += 28
x = 12
for lab, pal, col, g, fid, sc in (
    ('BEFORE  #418', pal_snes('95PC', old_s2p), PHANTOM, '95PC', 418, 4),
    ('AFTER  #418', pal_snes('95PC', s2p), (160, 220, 255), '95PC', 418, 4),
    ('94S #546  (guide already complete)', pal_snes('94S'), (160, 220, 255), '94S', 546, 3),
):
    sp = outline(sprite(g, fid, pal, sc), col)
    d.text((x, y), lab, fill=col, font=F(11))
    img.paste(sp, (x, y + 14))
    x += sp.size[0] + 20
y += 150
d.text((12, y), '144 / 158 / 167 now SNES guide 45 (72,72,252), same dark step as helmet 191.', fill=SUB, font=F(13))
y += 28
img = img.crop((0, 0, W, y + 8))
img.save(OUT51)
print('wrote', OUT51, img.size)

# ---------- sample 52 numbered overlay ----------
# Three pairs: player 41, goalie 546, goalie 534. Clean zone-view + numbered. Questions.
def numbered(game, fid, scale=7):
    pal = apply_obj_locked(game, [list(c) for c in base_s])
    fr, trans = FR[game]
    w, h, px = decode(fr, fid)
    clean = sprite(game, fid, pal, scale)
    labeled = clean.copy()
    dr = ImageDraw.Draw(labeled)
    acc = collections.defaultdict(lambda: [0, 0, 0])
    used = collections.Counter()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            if v == trans:
                continue
            acc[v][0] += x
            acc[v][1] += y
            acc[v][2] += 1
            used[v] += 1
    font = F(16 if scale >= 7 else 14)
    for v, (sx, sy, n) in acc.items():
        cx = int(sx / n) * scale + scale // 2
        cy = int(sy / n) * scale + scale // 2
        txt = str(v)
        for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
            dr.text((cx + ox, cy + oy), txt, fill=(0, 0, 0), font=font, anchor='mm')
        dr.text((cx, cy), txt, fill=(255, 255, 255), font=font, anchor='mm')
    return clean, labeled, used, pal

# Layout: title, question, then 3 rows (player, 546, 534) clean | numbered | legend
# Must stay <= 1000 wide. scale 6 might fit: 31*6=186, times 2 + legend 280 + pads ~ 680
W = 1000
canvas = Image.new('RGB', (W, 980), BG)
d = ImageDraw.Draw(canvas)
d.text((12, 6), '94S index 33: skate blade on players, large pads on goalies', fill=TITLE, font=F(18))
d.text((12, 28), 'Same palette slot. Numbers are indices. Zone-view colours (identity, not a team).', fill=SUB, font=F(13))
d.text((12, 46), 'Q: On goalies, is 33 the pads (sharing the skate-blade team colour)? We did not invent a new index.', fill=PHANTOM, font=F(13))

y = 70
rows = [
    ('Player  #41  SPFskate  —  33 is only the blade (2 px)', 41),
    ('Goalie  #546  SPAgready S  —  33 is pads / torso / mask (86 px)', 546),
    ('Goalie  #534  SPFGoalie  —  33 is the leg pads (28 px)', 534),
]
for title, fid in rows:
    d.text((12, y), title, fill=TITLE, font=F(14))
    y += 18
    clean, labeled, used, pal = numbered('94S', fid, scale=6)
    canvas.paste(outline(clean, (200, 200, 210)), (12, y))
    canvas.paste(outline(labeled, (200, 200, 210)), (20 + clean.size[0], y))
    lx = 28 + clean.size[0] * 2
    d.text((lx, y), 'idx  px', fill=MUTED, font=F(11))
    yy = y + 16
    # highlight 33
    for v, n in used.most_common():
        col = tuple(pal[v])
        d.rectangle([lx, yy, lx + 14, yy + 14], fill=col, outline=(255, 255, 255) if v == 33 else (80, 80, 80))
        fill = PHANTOM if v == 33 else SUB
        d.text((lx + 18, yy), f'{v}  {n}', fill=fill, font=F(11))
        yy += 15
    y += max(clean.size[1], yy - y) + 10

H = min(y + 8, 1200)
canvas = canvas.crop((0, 0, W, H))
# if somehow over 1000 wide it isn't
canvas.save(OUT52)
print('wrote', OUT52, canvas.size)
