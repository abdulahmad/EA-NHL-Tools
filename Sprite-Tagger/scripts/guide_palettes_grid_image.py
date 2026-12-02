"""Guide palettes on every platform: player arms-up and goalie.

samples/75_guide_palettes_players.png and 76_guide_palettes_goalies.png.
Rows are platforms (94G, 93G, 94S, 95 PC), columns are the three cross-system
guide palettes from the tagger Colours control, named as in app.js / index.html:
  abdulgen  — Abdul's Genesis palette (fight PSD)
  gpcguide  — 95 PC guide palette backported to Genesis
  snesguide — 94S guide palette (ported to every system)

Palettes are built with the same path as app.js buildPal (including
applyGoaliePcSnesMap when forGoalie is set, then applyObjectPal so locked
colours still win). Frame pixels and tags are not modified.
"""
import json, os, base64
from PIL import Image, ImageDraw
import goalie_port_image as G

ROOT = G.ROOT
F = G.F
J = G.J
BG = G.BG
TITLE = G.TITLE
SUB = G.SUB
MUTED = G.MUTED
CYAN = G.CYAN
CELL_BG = (24, 27, 36)
YELLOW = (255, 230, 40)

# UI names from index.html #palmode (the Colours control), wrapped for headings.
# These are the three cross-system guide palettes in XP.xpal (app.js).
PALETTES = [
    ('abdulgen',  "Abdul's Genesis palette", ' (fight PSD)'),
    ('gpcguide',  '95 PC guide palette', 'backported to Genesis'),
    ('snesguide', '94S guide palette', '(ported to every system)'),
]
# Row order as Abdul listed the platforms. Labels match am.js (95 PC, not 95PC).
PLATFORMS = [('94G', '94G'), ('93G', '93G'), ('94S', '94S'), ('95PC', '95 PC')]

# Animation Map frame files (am.js). The tagger sheet for 93G is exclusives
# only (28 frames); AM loads 93g.anim.frames.json, which has the linked poses.
FRAME_FILES = {
    '94G': 'frames/94g.frames.json',
    '93G': 'frames/93g.anim.frames.json',
    '94S': 'frames/94s.anim.frames.json',
    '95PC': 'frames/95pc.frames.json',
}
ZONE_FILES = {
    '94G': 'zones/genesis94.json',
    '93G': 'zones/genesis94.json',
    '94S': 'zones/snes94.json',
    '95PC': 'zones/pc95.json',
}

# Celebrate S, arms-up: 95 PC #193 / 94S #194 and same-direction equivalents.
# Goalie: SPAgready2 S (linked): 95 PC #418 / 94S #546 / 94G #419 / 93G #419.
PLAYERS = {
    '94G':  (194, 'SPAcelebrate S'),
    '93G':  (194, 'SPAcelebrate S'),
    '94S':  (194, 'SPAcelebrate S'),
    '95PC': (193, 'PCSPA@3682 S'),
}
GOALIES = {
    '94G':  (419, 'SPAgready2 S'),
    '93G':  (419, 'SPAgready2 S'),
    '94S':  (546, 'SPAgready2 S'),
    '95PC': (418, 'PCSPA@306 S'),
}


def idx(doc):
    o = {}
    if doc and doc.get('colours'):
        for k, v in doc['colours'].items():
            o[int(k)] = list(v)
    return o


def load_xp():
    """Mirror app.js loadPalettes() into a dict used by build_pal."""
    abdul = J('palettes/abdul_genesis_fight_psd.json')
    gpc = J('palettes/unique_pc_to_genesis.json')
    gz = J('zones/genesis94.json')
    pmap = J('palettes/pc_to_genesis_map.json')
    sg = J('palettes/snes94_guide.json')
    a2s = J('palettes/port_abdulgen_to_94s.json')
    p2s = J('palettes/port_pcguide_to_94s.json')
    s2g = J('palettes/port_snesguide_to_94g.json')
    s2p = J('palettes/port_snesguide_to_95pc.json')
    pz = J('zones/pc95.json')
    zmap = J('palettes/zone_map.json')
    objpal = J('palettes/object_palettes.json')
    locked = J('palettes/locked_stock.json')
    gmap = J('palettes/goalie_pc_snes_map.json')
    abdulgen = idx(abdul)
    gpcguide = idx(gpc)
    pcg = {e['index']: list(e['rgb']) for e in pz['entries']}

    def via_pc(src):
        o = {}
        for i, v in enumerate(pmap['map']):
            if v >= 0 and v in src:
                o[i] = src[v]
        return o

    xpal = {
        'abdulgen': {'G': abdulgen, 'S': idx(a2s), 'P': via_pc(abdulgen)},
        'gpcguide': {'G': gpcguide, 'S': idx(p2s), 'P': pcg},
        'snesguide': {'G': idx(s2g), 'S': idx(sg), 'P': idx(s2p)},
    }
    return {
        'abdulgen': abdulgen, 'gpcguide': gpcguide, 'gz': gz, 'map': pmap,
        'zmap': zmap, 'objpal': objpal, 'locked': locked, 'goalieMap': gmap,
        'xpal': xpal,
    }


XP = None  # set in main


def sys_of(game):
    return 'S' if game == '94S' else 'P' if game == '95PC' else 'G'


def apply_object_pal(game, pal):
    """app.js applyObjectPal: object colours, then locked stock wins."""
    Gobj = (XP['objpal'].get('games') or {}).get(game) or {}
    C = Gobj.get('colours') or {}
    for k, v in C.items():
        i = int(k)
        if game != '95PC' and (i == 0 or 32 <= i <= 47):
            continue
        pal[i] = list(v)
    L = (XP['locked'].get('games') or {}).get(game) or {}
    LC = L.get('colours') or {}
    for k, v in LC.items():
        pal[int(k)] = list(v)
    return pal


def apply_goalie_pc_snes_map(game, mode, pal):
    """app.js applyGoaliePcSnesMap. Goalie frames only."""
    M = XP['goalieMap']
    mp = M.get('pc_to_snes') if M else None
    if not mp:
        return pal
    GC = ((M.get('goalie_snes_guide_colours') or {}).get('colours')) or {}
    if game == '94S' and mode == 'snesguide':
        for k, c in GC.items():
            pal[int(k)] = list(c)
    if game == '94S' and mode == 'gpcguide':
        src = (XP['xpal'].get('gpcguide') or {}).get('P') or {}
        prim = M.get('snes_primary') or {}
        done = set()
        for pc, snes in mp.items():
            if int(snes) == 34 or int(snes) in done:
                continue
            done.add(int(snes))
            # JS object keys are strings, so prim[35] === prim['35'].
            frm = prim[str(int(snes))] if prim.get(str(int(snes))) is not None else pc
            c = src.get(int(frm))
            if c:
                pal[int(snes)] = list(c)
    elif game == '95PC' and mode == 'snesguide':
        src = (XP['xpal'].get('snesguide') or {}).get('S') or {}
        for pc, snes in mp.items():
            c = GC.get(str(int(snes))) or src.get(int(snes))
            if c:
                pal[int(pc)] = list(c)
    return pal


def zone_base(rel):
    pal = [[90, 90, 90] for _ in range(256)]
    for e in J(rel)['entries']:
        pal[e['index']] = list(e['rgb'])
    return pal


def build_pal(game, mode, base, for_goalie=False):
    """app.js buildPal for the three xpal guide modes (no team / groups)."""
    pal = [list(c) for c in base] if base else [[90, 90, 90] for _ in range(256)]
    if mode in ('snesguide', 'abdulgen', 'gpcguide'):
        P = (XP['xpal'].get(mode) or {}).get(sys_of(game)) or {}
        for k, v in P.items():
            pal[int(k)] = list(v)
    if for_goalie:
        apply_goalie_pc_snes_map(game, mode, pal)
    return apply_object_pal(game, pal)


def load_frame(game, fid):
    doc = J(FRAME_FILES[game])
    fr = doc['frames'][str(fid)]
    tr = doc.get('transparent', 255 if game == '95PC' else 0)
    px = list(base64.b64decode(fr['b64']))
    return fr['w'], fr['h'], tr, px


def sprite(w, h, px, pal, tr, scale, bg=CELL_BG):
    im = Image.new('RGB', (w * scale, h * scale), bg)
    p = im.load()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            c = bg if v == tr else tuple(pal[v])
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = c
    return im


def is_red(c):
    r, g, b = c
    return r > g + 40 and r > b + 40 and r >= 140


def is_green(c):
    r, g, b = c
    return g > r + 40 and g > b + 40 and g >= 140


def swatch_strip(colours, width, box=16):
    """Horizontal strip of (index, rgb). Spacer if a red would sit beside a green."""
    items = list(colours)
    # layout: box + gap, with an extra gap between red and green
    gaps = []
    for i, (idx, c) in enumerate(items):
        extra = 6 if i and ((is_red(items[i - 1][1]) and is_green(c)) or (is_green(items[i - 1][1]) and is_red(c))) else 0
        gaps.append(extra)
    n = len(items)
    need = n * (box + 3) + sum(gaps) + 4
    # shrink box if needed
    if need > width and n:
        box = max(10, (width - 4 - sum(gaps) - 3 * n) // n)
        need = n * (box + 3) + sum(gaps) + 4
    h = box + 16
    im = Image.new('RGB', (width, h), CELL_BG)
    d = ImageDraw.Draw(im)
    x = 2
    font = F(9)
    for i, (idx, c) in enumerate(items):
        x += gaps[i]
        rgb = tuple(c)
        d.rectangle([x, 1, x + box - 1, box], fill=rgb, outline=(220, 220, 226))
        d.text((x + box / 2, box + 8), str(idx), fill=(200, 204, 214), font=font, anchor='mm')
        x += box + 3
    return im


def source_swatches(mode):
    """Native-system colours of this guide (Genesis 33-47 or SNES 32-47)."""
    if mode == 'snesguide':
        src = XP['xpal']['snesguide']['S']
        keys = range(32, 48)
    else:
        src = XP['xpal'][mode]['G']
        keys = range(33, 48)
    return [(k, src[k]) for k in keys if k in src]


def grid(kind, frames, scale, out_name, title, sub, footer_txt):
    W = 1000
    gutter = 86
    cols = len(PALETTES)
    rows = len(PLATFORMS)
    col_w = (W - gutter) // cols
    # measure tallest / widest sprite at this scale
    max_h = 0
    max_w = 0
    rendered = {}
    for game, _lab in PLATFORMS:
        fid, _anim = frames[game]
        w, h, tr, px = load_frame(game, fid)
        max_h = max(max_h, h * scale)
        max_w = max(max_w, w * scale)
        for mode, _a, _b in PALETTES:
            base = zone_base(ZONE_FILES[game])
            pal = build_pal(game, mode, base, for_goalie=(kind == 'goalie'))
            rendered[(game, mode)] = sprite(w, h, px, pal, tr, scale)
    title_h = 44
    head_h = 42
    sw_h = 32
    row_h = max_h + 14
    footer = 28
    H = title_h + head_h + sw_h + rows * row_h + footer
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((12, 6), title, fill=TITLE, font=F(20))
    d.text((12, 30), sub, fill=SUB, font=F(13))
    # column headings + swatches
    y = title_h
    d.rectangle([0, y, W, y + head_h + sw_h], fill=CELL_BG)
    for c, (mode, line1, line2) in enumerate(PALETTES):
        x = gutter + c * col_w
        d.text((x + col_w // 2, y + 6), line1, fill=TITLE, font=F(15), anchor='mt')
        d.text((x + col_w // 2, y + 26), line2, fill=CYAN, font=F(13), anchor='mt')
        strip = swatch_strip(source_swatches(mode), col_w - 8, box=14)
        im.paste(strip, (x + 4, y + head_h + (sw_h - strip.size[1]) // 2))
    y = title_h + head_h + sw_h
    for r, (game, lab) in enumerate(PLATFORMS):
        ry = y + r * row_h
        if r % 2 == 0:
            d.rectangle([0, ry, W, ry + row_h], fill=(18, 20, 26))
        else:
            d.rectangle([0, ry, W, ry + row_h], fill=(16, 18, 24))
        fid, anim = frames[game]
        d.text((10, ry + 10), lab, fill=TITLE, font=F(20))
        d.text((10, ry + 36), '#%s' % fid, fill=SUB, font=F(14))
        d.text((10, ry + 54), anim, fill=MUTED, font=F(11))
        for c, (mode, _a, _b) in enumerate(PALETTES):
            x = gutter + c * col_w
            spr = rendered[(game, mode)]
            px0 = x + (col_w - spr.size[0]) // 2
            py0 = ry + 6 + (max_h - spr.size[1]) // 2
            # faint cell so the sprite is clearly centred
            d.rectangle([x + 4, ry + 4, x + col_w - 6, ry + row_h - 8], outline=(48, 52, 62))
            im.paste(spr, (px0, py0))
    # footer
    d.rectangle([0, H - footer, W, H], fill=(22, 26, 34))
    d.text((12, H - 22), footer_txt, fill=MUTED, font=F(12))
    if im.size[0] > 1000:
        raise SystemExit('too wide %s' % (im.size,))
    path = os.path.join(ROOT, 'samples', out_name)
    im.save(path)
    print('wrote', path, im.size)
    return path, im.size


def sanity():
    """Print a few slots that am_check already pins, so this path matches the tagger."""
    rows = []
    for game, mode, goalie, slot in [
        ('94S', 'snesguide', False, 33),
        ('94S', 'snesguide', True, 33),
        ('94S', 'gpcguide', False, 33),
        ('94S', 'gpcguide', True, 33),
        ('94S', 'gpcguide', True, 42),
        ('94S', 'gpcguide', True, 34),
        ('94S', 'gpcguide', False, 35),
        ('94S', 'gpcguide', True, 35),
        ('95PC', 'snesguide', False, 146),
        ('95PC', 'snesguide', True, 146),
        ('95PC', 'snesguide', True, 164),
        ('95PC', 'snesguide', False, 164),
        ('95PC', 'snesguide', True, 145),
        ('94G', 'snesguide', False, 36),
        ('93G', 'snesguide', False, 36),
    ]:
        pal = build_pal(game, mode, zone_base(ZONE_FILES[game]), for_goalie=goalie)
        rows.append((game, mode, 'G' if goalie else 'P', slot, pal[slot]))
    for r in rows:
        print('SANITY', r)


def main():
    global XP
    XP = load_xp()
    sanity()
    # Players are taller (55 px); scale 4 keeps the sheet near 1000 tall.
    # Goalies are short and wide; scale 6 reads clearly without a tall page.
    grid('player', PLAYERS, 4, '75_guide_palettes_players.png',
         'Player, arms up  —  3 guide palettes on every platform',
         'Celebrate S.  95 PC #193  ·  94S #194  ·  94G / 93G #194.  Headings are the Colours-control names.',
         'Same buildPal path as the tagger. Locked colours still win. Swatches are the native guide indices.')
    grid('goalie', GOALIES, 6, '76_guide_palettes_goalies.png',
         'Goalie  —  3 guide palettes on every platform',
         'SPAgready2 S (linked).  95 PC #418  ·  94S #546  ·  94G / 93G #419.  forGoalie maps applied.',
         'Same buildPal path as the tagger, with forGoalie. Locked colours still win. Swatches are the native guide indices.')


if __name__ == '__main__':
    main()
