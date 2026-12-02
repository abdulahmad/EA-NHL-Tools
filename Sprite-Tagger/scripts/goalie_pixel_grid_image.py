"""Pixel-grid overlays of goalie frames: each pixel is a cell with the palette
index printed inside it, plus a clean enlarged view and a legend.

Produces one image per frame, at most 1000 px wide:
  samples/53_grid_94s_546_gready.png
  samples/54_grid_94s_534_goalie.png
  samples/55_grid_95pc_418_gready.png
  samples/60_grid_95pc_406_gready_N.png
  samples/61_grid_94s_534_gready_N.png
  samples/62_grid_95pc_369_anthem.png   (grid, rows 4-18, big cells)
  samples/63_legend_95pc_369_anthem.png (clean view and arm/glove legend)
  samples/65_grid_95pc_193_celebrate.png (95 PC SPAcelebrate S arms-up, PC 146 ringed)
  samples/66_legend_95pc_193_celebrate.png
  samples/67_grid_94s_194_celebrate.png  (comparable 94S #194)
  samples/68_legend_94s_194_celebrate.png

Zone-view / unique-per-index colours (94S: zones/snes94.json; 95 PC: the 95 PC
guide in zones/pc95.json). Labels never put red beside green. Locked colours
and frame pixels are not modified.
"""
import os, json, base64, collections
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OUT = os.path.join(ROOT, 'samples')

def F(n):
    return ImageFont.truetype(FONT, n)

def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))

BG = (16, 18, 24)
TITLE = (255, 230, 80)
SUB = (240, 240, 240)
MUTED = (180, 180, 190)
AXIS = (220, 220, 230)
GRID = (20, 22, 28)
TRANS_FILL = (28, 32, 40)
LINE = (8, 10, 14)
YELLOW = (255, 220, 40)
RING_DARK = (20, 18, 8)

# Confirmed 94S roles (zone_map.json snes_confirmed_roles). Zone-file names
# for 94S still follow the Genesis labels in places; show both when they differ.
CONFIRMED = {int(k): v for k, v in J('palettes/zone_map.json')['snes_confirmed_roles'].items() if k != 'note'}
GUIDE_ROLES = {e['index']: e.get('role') or '' for e in J('palettes/snes94_guide.json')['entries']}


def luminance(rgb):
    r, g, b = [c / 255.0 for c in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_on(rgb):
    return (255, 255, 255) if luminance(rgb) < 0.55 else (0, 0, 0)


def outline_col(fill):
    return (0, 0, 0) if fill == (255, 255, 255) else (255, 255, 255)


def draw_centered(d, xy, text, font, fill, outline=None, heavy=True):
    x, y = xy
    if heavy:
        if outline is None:
            outline = outline_col(fill)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            d.text((x + ox, y + oy), text, font=font, fill=outline, anchor='mm')
    d.text((x, y), text, font=font, fill=fill, anchor='mm')


def load_frame(frame_rel, fid):
    doc = J(frame_rel)
    fr = doc['frames'][str(fid)]
    w, h, tr = fr['w'], fr['h'], doc['transparent']
    px = list(base64.b64decode(fr['b64']))
    return w, h, tr, px


def zone_pal_names(zone_rel):
    pal = [[90, 90, 90] for _ in range(256)]
    names = [''] * 256
    groups = [''] * 256
    for e in J(zone_rel)['entries']:
        pal[e['index']] = list(e['rgb'])
        names[e['index']] = e.get('name') or ''
        groups[e['index']] = e.get('group') or ''
    return pal, names, groups


def load_goalie_parts():
    m = J('palettes/goalie_pc_snes_map.json')
    lab = {}
    for part, rec in (m.get('parts') or {}).items():
        uncertain = set(rec.get('uncertain') or [])
        for i in rec.get('indices') or []:
            tag = 'glove/arm?' if (part == 'glove' and i in uncertain) else (
                part + '?' if i in uncertain else part)
            lab.setdefault(int(i), []).append(tag)
    held = m.get('held') or {}
    for k, rec in held.items():
        lab.setdefault(int(k), []).append('unmapped (not SNES %s)' % rec.get('said'))
    mapped = m.get('pc_to_snes') or {}
    for k, snes in mapped.items():
        lab.setdefault(int(k), []).append('→%s' % snes)
    return lab

GOALIE_PARTS = load_goalie_parts()
GLOVE_UNCERTAIN = set(J('palettes/goalie_pc_snes_map.json')['parts']['glove'].get('uncertain') or [])


def role_text(game, idx, names, parts_mode=None):
    zname = names[idx] or '(unnamed)'
    extra = ''
    if game == '95PC' and (idx in GOALIE_PARTS or idx in GLOVE_UNCERTAIN) and parts_mode:
        bits = []
        for b in GOALIE_PARTS.get(idx, []):
            if b in bits:
                continue
            # On a player anthem frame, only flag glove / arm comparison indices.
            # Do not attach goalie-only maps or mask/pads labels.
            if parts_mode == 'anthem':
                if b in ('glove', 'glove/arm?', 'blocker'):
                    bits.append(b)
            elif parts_mode == 'goalie':
                bits.append(b)
        if parts_mode == 'anthem' and idx in GLOVE_UNCERTAIN and 'glove/arm?' not in bits:
            bits.append('glove/arm?')
        if bits:
            extra = '  ·  ' + '; '.join(bits)
    # Shared player-port maps only (146→35) on player / anthem legends.
    # Goalie-only maps (145→42, 151→34, …) stay off those frames; goalie grids already
    # get every arrow from load_goalie_parts when parts_mode is 'goalie'.
    if game == '95PC' and parts_mode != 'goalie':
        shared = {i: '→35' for i in (144, 145, 146, 156, 157, 158)}  # arm base: one SNES zone
        if idx in shared and shared[idx] not in (extra or ''):
            extra = (extra + '; ' if extra else '  ·  ') + shared[idx]
    if game != '94S':
        return zname + extra
    guide = GUIDE_ROLES.get(idx) or CONFIRMED.get(idx) or ''
    if not guide:
        return zname
    # Flag when the 94S zone file still carries a Genesis label that disagrees.
    zlow, glow = zname.lower(), guide.lower()
    guide_words = [w for w in glow.replace('/', ' ').split() if w not in ('/', 'and', 'the')]
    if zlow == glow or glow in zlow or zlow in glow or all(w in zlow for w in guide_words):
        # Prefer the longer zone-file name when it already includes the guide role
        # (e.g. "jersey / helmet / socks light" vs "jersey light").
        text = zname if len(zname) >= len(guide) else guide
    else:
        text = '%s  (zone file still says “%s”)' % (guide, zname)
    prim = J('palettes/goalie_pc_snes_map.json').get('snes_primary') or {}
    # Only annotate the new 35 ← 146 mapping here; older confirmed slots already have their own labels.
    if str(idx) == '35':
        text += '  ·  arm base: PC 144-146, 156-158'
    return text


def sprite_nn(w, h, px, pal, trans, scale, bg=BG):
    im = Image.new('RGB', (w * scale, h * scale), bg)
    p = im.load()
    for y in range(h):
        for x in range(w):
            v = px[y * w + x]
            c = TRANS_FILL if v == trans else tuple(pal[v])
            for dy in range(scale):
                for dx in range(scale):
                    p[x * scale + dx, y * scale + dy] = c
    return im


def build(game, fid, frame_rel, zone_rel, title, question, out_name, parts_mode=None,
          big=False, legend_skip=None, rows=None, cols=None, part='both', highlight=None, cell_size=None):
    w, h, trans, px = load_frame(frame_rel, fid)
    pal, names, groups = zone_pal_names(zone_rel)
    used = collections.Counter(v for v in px if v != trans)
    highlight = set(highlight or ())
    legend_used = collections.Counter({k: n for k, n in used.items() if not (legend_skip and legend_skip(k))})

    # Cell size: fill the 1000 px width with the grid + y-axis.
    # 3-digit indices (95 PC) need at least 22 px; 2-digit 94S can go larger.
    axis_y_w = 28
    axis_x_h = 18
    grid_cols = (cols[1] - cols[0]) if cols else w
    max_cell = (1000 - axis_y_w - 2) // grid_cols
    min_cell = 22 if game == '95PC' else 26
    cell = max(min_cell, min(max_cell, 36 if game != '95PC' else 24))
    if big:
        cell = max_cell
    if cell_size:
        cell = min(max_cell, cell_size)
    if axis_y_w + grid_cols * cell > 1000:
        cell = (1000 - axis_y_w - 2) // grid_cols
    grid_w = axis_y_w + grid_cols * cell
    ry0, ry1 = rows if rows else (0, h)
    rx0, rx1 = cols if cols else (0, w)
    grid_h = axis_x_h + (ry1 - ry0) * cell
    if rows or cols:
        used = collections.Counter(px[y * w + x] for y in range(ry0, ry1) for x in range(rx0, rx1) if px[y * w + x] != trans)
        legend_used = collections.Counter({k: n for k, n in used.items() if not (legend_skip and legend_skip(k))})

    # Fonts: index inside the cell, as large as will fit the digits.
    digits = 3 if game == '95PC' else 2
    idx_font_size = (24 if digits == 3 else 26) if big else (11 if digits == 3 else 13)
    # shrink if the cell is tight
    while idx_font_size > 8:
        font = F(idx_font_size)
        # "188" or "33" bbox
        probe = '188' if digits == 3 else '33'
        # PIL textbbox
        tmp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        bb = tmp.textbbox((0, 0), probe, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= cell - 4 and th <= cell - 4:
            break
        idx_font_size -= 1
    idx_font = F(idx_font_size)
    axis_font = F(16 if big else (10 if cell < 24 else 11))
    title_font = F(18)
    sub_font = F(13)
    q_font = F(12)
    leg_font = F(16 if big else 11)
    leg_small = F(13 if big else 10)

    # ---- header + clean view + legend, then the grid ----
    header_h = 100 if len(question) > 108 else 86
    # Clean scale: don't exceed ~360 px wide so the legend still has room.
    clean_h = (ry1 - ry0) if rows else h
    clean_w = (rx1 - rx0) if cols else w
    clean_scale = max(4, min(12, 360 // max(clean_w, 1), 280 // max(clean_h, 1)))
    clean = sprite_nn(w, h, px, pal, trans, clean_scale)
    if rows or cols:
        clean = clean.crop((rx0 * clean_scale, ry0 * clean_scale, rx1 * clean_scale, ry1 * clean_scale))
    # outline, and a yellow ring on highlighted pixels
    cd = ImageDraw.Draw(clean)
    if highlight:
        for y in range(ry0 if rows else 0, ry1 if rows else h):
            for x in range(w):
                if px[y * w + x] not in highlight:
                    continue
                x0 = (x - rx0) * clean_scale
                y1 = (y - ry0) * clean_scale
                cd.ellipse([x0, y1, x0 + clean_scale - 1, y1 + clean_scale - 1], outline=RING_DARK, width=2)
                cd.ellipse([x0 + 1, y1 + 1, x0 + clean_scale - 2, y1 + clean_scale - 2], outline=YELLOW, width=2)
    cd.rectangle([0, 0, clean.size[0] - 1, clean.size[1] - 1], outline=(200, 200, 210))

    # Legend: 2 columns if many entries.
    legend_items = [] if part == 'grid' else legend_used.most_common()
    if highlight and legend_items:
        legend_items = sorted(legend_items, key=lambda t: (0 if t[0] in highlight else 1, -t[1], t[0]))
    nleg = len(legend_items)
    leg_cols = 2 if nleg > 16 else 1
    row_h = 36 if big else 32
    rows_per_col = (nleg + leg_cols - 1) // leg_cols
    legend_w = 1000 - 16 - clean.size[0] - 16
    if legend_w < 280:
        # stack legend below clean
        stack_legend = True
        legend_w = 1000 - 16
        legend_h = 22 + rows_per_col * row_h
        top_h = header_h + 18 + clean.size[1] + 10 + legend_h + 12
    else:
        stack_legend = False
        legend_h = 22 + rows_per_col * row_h
        top_h = header_h + 18 + max(clean.size[1], legend_h) + 12

    W = 1000
    if part == 'grid':
        top_h = header_h + (10 if len(question) > 108 else 0)
    H = top_h + 16 + (grid_h if part != 'legend' else 0) + 10
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)

    d.text((12, 6), title, fill=TITLE, font=title_font)
    d.text((12, 28), '%s  frame #%s  %d×%d px  (0,0) is the top-left of the stored bitmap.  Zone-view colours.'
           % (game, fid, w, h), fill=SUB, font=sub_font)
    # Question may wrap — draw in two lines if long.
    q = question
    if len(q) > 108:
        # break at a space near the middle of the overflow
        cut = q.rfind(' ', 0, 108)
        if cut < 40:
            cut = 108
        d.text((12, 48), q[:cut], fill=TITLE, font=q_font)
        d.text((12, 64), q[cut:].lstrip(), fill=TITLE, font=q_font)
    else:
        d.text((12, 50), q, fill=TITLE, font=q_font)

    y0 = header_h
    if part != 'grid':
        d.text((12, y0), 'Clean view', fill=MUTED, font=F(12))
        im.paste(clean, (12, y0 + 16))

    # Legend
    if stack_legend:
        lx, ly = 12, y0 + 16 + clean.size[1] + 10
    else:
        lx, ly = 12 + clean.size[0] + 16, y0
    if part != 'grid':
      _leg = 'Index   px    role'
      if parts_mode == 'anthem' and legend_skip:
          _leg += '   (arm and glove indices only)'
      elif highlight:
          _leg += '   (yellow ring = highlighted index)'
      d.text((lx, ly), _leg, fill=MUTED, font=F(12))
    ly += 18
    col_w = legend_w // leg_cols
    for i, (idx, n) in enumerate(legend_items):
        col = i // rows_per_col
        row = i % rows_per_col
        x = lx + col * col_w
        y = ly + row * row_h
        colr = tuple(pal[idx])
        sw_ol = YELLOW if idx in highlight else (255, 255, 255)
        if idx in highlight:
            d.rectangle([x - 2, y - 2, x + 16, y + 16], outline=RING_DARK)
        d.rectangle([x, y, x + 14, y + 14], fill=colr, outline=sw_ol, width=2 if idx in highlight else 1)
        role = role_text(game, idx, names, parts_mode=parts_mode)
        prefix = '%3d   %3d   ' % (idx, n)
        # Wrap at a space if the role is longer than the column.
        max_chars = max(16, (col_w - 78) // (9 if big else 7))
        line1, line2 = role, ''
        if len(role) > max_chars:
            cut = role.rfind(' ', 0, max_chars)
            if cut < 8:
                cut = max_chars
            line1, line2 = role[:cut], role[cut:].lstrip()
        d.text((x + 18, y), prefix + line1, fill=SUB, font=leg_font)
        if line2:
            d.text((x + 18, y + 14), (' ' * 12) + line2, fill=MUTED, font=leg_small)

    if part != 'legend':
        # ---- grid ----
        gx0 = (W - grid_w) // 2
        gy0 = top_h + 4
        d.text((12, gy0 - 16), 'Pixel grid  —  each cell is one pixel; the number is the palette index.'
               + (('  Rows %d-%d' % (ry0, ry1 - 1) + (', cols %d-%d' % (rx0, rx1 - 1) if cols else '') + ' only (head, arms and torso).') if rows or cols else ''),
               fill=MUTED, font=F(12))

        # x-axis (above)
        for x in range(rx0, rx1):
            cx = gx0 + axis_y_w + (x - rx0) * cell + cell // 2
            d.text((cx, gy0 + axis_x_h // 2), str(x), fill=AXIS, font=axis_font, anchor='mm')
        # y-axis (left) and cells
        pix = im.load()
        for y in range(ry0, ry1):
            cy_axis = gy0 + axis_x_h + (y - ry0) * cell + cell // 2
            d.text((gx0 + axis_y_w - 4, cy_axis), str(y), fill=AXIS, font=axis_font, anchor='rm')
            for x in range(rx0, rx1):
                v = px[y * w + x]
                x0 = gx0 + axis_y_w + (x - rx0) * cell
                y1 = gy0 + axis_x_h + (y - ry0) * cell
                if v == trans:
                    fill = TRANS_FILL
                else:
                    fill = tuple(pal[v])
                d.rectangle([x0, y1, x0 + cell, y1 + cell], fill=fill, outline=LINE)
                if v != trans:
                    draw_centered(d, (x0 + cell // 2, y1 + cell // 2 + 1), str(v),
                                  idx_font, text_on(fill), heavy=(digits == 2))
                if v in highlight:
                    mrg = max(2, cell // 12)
                    d.rectangle([x0 + mrg - 1, y1 + mrg - 1, x0 + cell - mrg, y1 + cell - mrg], outline=RING_DARK)
                    d.rectangle([x0 + mrg, y1 + mrg, x0 + cell - mrg - 1, y1 + cell - mrg - 1], outline=YELLOW)
                    d.rectangle([x0 + mrg + 1, y1 + mrg + 1, x0 + cell - mrg - 2, y1 + cell - mrg - 2], outline=YELLOW)

        # light outer frame around the cell area
        d.rectangle([gx0 + axis_y_w, gy0 + axis_x_h,
                     gx0 + axis_y_w + (rx1 - rx0) * cell, gy0 + axis_x_h + (ry1 - ry0) * cell],
                    outline=(200, 200, 210))

    path = os.path.join(OUT, out_name)
    if im.size[0] > 1000:
        raise SystemExit('%s is %d px wide' % (out_name, im.size[0]))
    im.save(path)
    print('wrote', path, im.size, 'cell', cell, 'idx_font', idx_font_size,
          'used', len(used), 'clean_scale', clean_scale)
    return path


def main():
    build(
        '94S', 546, 'frames/94s.anim.frames.json', 'zones/snes94.json',
        '94S goalie  #546  SPAgready S  —  pixel grid',
        'Q: Index 33 is the large cream region (pads, and here also torso / mask). Is 33 the pads, sharing the skate-blade slot?',
        '53_grid_94s_546_gready.png',
    )
    build(
        '94S', 534, 'frames/94s.anim.frames.json', 'zones/snes94.json',
        '94S goalie  #534  SPFGoalie  —  pixel grid',
        'Q: Index 33 sits on the lower legs (the pads). 34 is outline / gloves / skates. Does this match how you read the pads vs skates?',
        '54_grid_94s_534_goalie.png',
    )
    build(
        '95PC', 418, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC goalie  #418  SPAgready S  —  pixel grid (PC indices)',
        'Q: 164 is the largest mid-body region, named only “jersey zones (team)”. Is 164 the pads? Which indices are the mask, blocker and glove?',
        '55_grid_95pc_418_gready.png',
        parts_mode='goalie',
    )
    build(
        '95PC', 406, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC goalie  #406  SPAgready N (back)  —  pixel grid (PC indices)',
        'Q: This is the back of the matching 95 PC ready pose (see 94S #534 next). 181→37 and 185→40 are confirmed; 146 maps to 35 (shared port).',
        '60_grid_95pc_406_gready_N.png',
        parts_mode='goalie',
    )
    build(
        '94S', 534, 'frames/94s.anim.frames.json', 'zones/snes94.json',
        '94S goalie  #534  SPAgready N (back)  —  pixel grid',
        'Q: Back view, matched to 95 PC #406. Where are 37 and 40, and do they have a 95 PC counterpart on the back?',
        '61_grid_94s_534_gready_N.png',
    )
    build(
        '95PC', 369, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC player  #369  SPAanthem1  —  arms and glove (grid)',
        'Q: Settled from #418 (sample 55): 144-152 are glove on goalie frames; 153-158 are arm. Legend: sample 63.',
        '62_grid_95pc_369_anthem.png',
        parts_mode='anthem', big=True, rows=(4, 19), part='grid',
    )
    build(
        '95PC', 369, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC player  #369  SPAanthem1  —  arms and glove (legend)',
        'Q: Settled from #418 (sample 55): 144-152 are glove on goalie frames; 153-158 are arm. Crest rows left out.',
        '63_legend_95pc_369_anthem.png',
        parts_mode='anthem', big=True, part='legend',
        legend_skip=lambda k: not (144 <= k <= 158),
    )
    # GEO-42: PC 146 vs a 94S celebration frame (SPAcelebrate dir 4, S, 40-tick arms-up hold).
    # 95 PC #193 is linked to 94G #194 (census 0.82); 94G SPAcelebrate is approved-linked to
    # 95 PC SPAcelebrate and suggested to 94S SPAcelebrate; #194 is the same direction's hold.
    build(
        '95PC', 193, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC player  #193  SPAcelebrate S  —  arms up, PC 146 ringed (grid)',
        'Q: Settled: PC 146 (yellow rings) maps to 94S 35. Shared player port. Compare the inner forearm with 94S #194 (sample 67).',
        '65_grid_95pc_193_celebrate.png',
        big=True, rows=(19, 42), cols=(3, 29), part='grid', highlight=(146,), cell_size=36,
    )
    build(
        '95PC', 193, 'frames/95pc.frames.json', 'zones/pc95.json',
        '95 PC player  #193  SPAcelebrate S  —  arms up, PC 146 ringed (legend)',
        'Q: Settled: 146 (forearm light, yellow-ringed on sample 65) maps to 94S 35. Crop is head, arms and torso (rows 19-41, cols 3-28).',
        '66_legend_95pc_193_celebrate.png',
        big=True, rows=(19, 42), cols=(3, 29), part='legend', highlight=(146,),
        legend_skip=lambda k: k not in {0, 133, 134, 135, 136, 140, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 160},
    )
    build(
        '94S', 194, 'frames/94s.anim.frames.json', 'zones/snes94.json',
        '94S player  #194  SPAcelebrate S  —  arms up (grid)',
        'Q: Settled: the inner forearm (just inside the glove) is 35, and maps to 95 PC 146. Same pose as #193 (sample 65).',
        '67_grid_94s_194_celebrate.png',
        big=True, rows=(16, 39), part='grid', cell_size=36,
    )
    build(
        '94S', 194, 'frames/94s.anim.frames.json', 'zones/snes94.json',
        '94S player  #194  SPAcelebrate S  —  arms up (legend)',
        'Q: Comparable frame to 95 PC #193 (samples 65-66). Settled: SNES 35 (inner forearm) maps to PC 146.',
        '68_legend_94s_194_celebrate.png',
        big=True, rows=(16, 39), part='legend', cell_size=36,
    )


if __name__ == '__main__':
    main()
