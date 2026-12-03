"""Sample 88: 94G frame #22 eyes. Clean head beside a pixel grid with the
palette index in each cell. The two pupil pixels (index 45) are ringed in
bright yellow. At most 1000 px wide. Colour-blind-safe (dark ground, yellow
rings, no red-beside-green banners). Read-only on frame and tag data."""
import json, base64, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F = lambda s: ImageFont.truetype(FONT, s)

def col(c):
    return (int(c[0]), int(c[1]), int(c[2]))

def main():
    frs = json.load(open(os.path.join(ROOT, 'frames/94g.frames.json')))
    fr = frs['frames']['22']
    w, h = fr['w'], fr['h']
    px = list(base64.b64decode(fr['b64']))
    tr = frs['transparent']
    auto = json.load(open(os.path.join(ROOT, 'data/subzones_94g.auto.json')))['frames']['22']
    cur = set()
    for s, n in (auto.get('px') or {}).get('eye') or []:
        for i in range(s, s + n):
            cur.add(i)
    line = json.load(open(os.path.join(ROOT, 'palettes/teams_94g.json')))['teams']['BOS']['home']
    guide = {e['index']: e['rgb'] for e in json.load(open(os.path.join(ROOT, 'zones/genesis94.json')))['entries']}

    def rgb(v):
        if v == tr:
            return None
        if 32 <= v <= 47:
            return col(line[v - 32])
        return col(guide.get(v, [90, 90, 90]))

    # head crop
    X0, X1, Y0, Y1 = 1, 15, 0, 13
    cw, ch = X1 - X0, Y1 - Y0
    PUPIL = [6 + 6 * w, 8 + 6 * w]  # (6,6) and (8,6)

    CELL, GAP, PAD = 32, 18, 16
    TITLE_H, FIND_H, LAB_H, CAP_H = 56, 172, 22, 48
    pane_w, pane_h = cw * CELL, ch * CELL
    W = PAD + pane_w + GAP + pane_w + PAD
    assert W <= 1000, W
    H = TITLE_H + FIND_H + LAB_H + pane_h + CAP_H
    im = Image.new('RGB', (W, H), (16, 18, 22))
    d = ImageDraw.Draw(im)

    d.text((PAD, 8), '94G frame #22 — what is an eye pupil here?', font=F(22), fill=(255, 255, 255))
    d.text((PAD, 34), 'Genesis numbering from 1.  Player, facing S (towards us).  Boston home palette.', font=F(13), fill=(200, 204, 212))

    box = [PAD, TITLE_H, W - PAD, TITLE_H + FIND_H - 8]
    d.rectangle(box, fill=(28, 30, 36), outline=(255, 224, 0))
    d.rectangle([box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1], outline=(0, 0, 0))
    find = [
        'Finding: before the fix the detector marked 0 eye pixels here. That was wrong.',
        'The two cells ringed in bright yellow are the pupils: palette index 45, at (6, 6)',
        'and (8, 6). Each has 7 of 8 neighbours in skin (38 / 39). They were missed because',
        'each shares a corner with the helmet’s 45 region, so the 1–3 px 8-component rule',
        'swallowed them. After the fix both are detected (eye-index pixels with ≥5 skin',
        '8-neighbours, even when they touch a large helmet 45). 43 and 44 are the cap, not',
        'pupils. 34 on this frame is hair / jersey black, not a pupil — both correctly unmarked.',
    ]
    yy = box[1] + 6
    for line_t in find:
        d.text((box[0] + 10, yy), line_t, font=F(13), fill=(245, 245, 240))
        yy += 19

    ly = TITLE_H + FIND_H
    lx_clean = PAD
    lx_grid = PAD + pane_w + GAP
    d.text((lx_clean, ly), 'Clean head', font=F(15), fill=(255, 224, 0))
    d.text((lx_grid, ly), 'Pixel grid — index in each cell', font=F(15), fill=(255, 224, 0))
    oy = ly + LAB_H

    def ring(x0, y0, x1, y1):
        # black then bright yellow, high luminance contrast
        for i, c in ((0, (0, 0, 0)), (1, (255, 224, 0)), (2, (255, 224, 0)), (3, (0, 0, 0))):
            d.rectangle([x0 + i, y0 + i, x1 - i, y1 - i], outline=c)

    def draw_pane(x0, grid):
        d.rectangle([x0, oy, x0 + pane_w - 1, oy + pane_h - 1], fill=(10, 12, 16))
        for yy in range(Y0, Y1):
            for xx in range(X0, X1):
                i = yy * w + xx
                v = px[i]
                rx0 = x0 + (xx - X0) * CELL
                ry0 = oy + (yy - Y0) * CELL
                rx1 = rx0 + CELL - 1
                ry1 = ry0 + CELL - 1
                fill = rgb(v) or (10, 12, 16)
                if grid:
                    d.rectangle([rx0, ry0, rx1, ry1], fill=fill, outline=(40, 44, 52))
                else:
                    d.rectangle([rx0, ry0, rx1, ry1], fill=fill)
                if grid and rgb(v) is not None:
                    lab = str(v)
                    lum = 0.3 * fill[0] + 0.59 * fill[1] + 0.11 * fill[2]
                    ink = (0, 0, 0) if lum > 140 else (255, 255, 255)
                    tw = d.textlength(lab, font=F(11))
                    d.text((rx0 + (CELL - tw) / 2, ry0 + 9), lab, font=F(11), fill=ink)
                if i in PUPIL:
                    ring(rx0, ry0, rx1, ry1)

    draw_pane(lx_clean, False)
    draw_pane(lx_grid, True)

    cy = oy + pane_h + 6
    d.text((lx_clean, cy), 'Yellow rings: the two pupils (now detected).', font=F(12), fill=(210, 212, 218))
    d.text((lx_grid, cy), '43 / 44 = cap    45 = helmet dark + these pupils', font=F(12), fill=(210, 212, 218))
    d.text((PAD, cy + 20), '38 / 39 = skin    34 = black (not a pupil here).  Auto data after the fix: eye runs at (6, 6) and (8, 6), both index 45.', font=F(12), fill=(200, 204, 212))

    out = os.path.join(ROOT, 'samples', '88_subzones_94g_22_eyes.png')
    im.save(out)
    print('wrote', out, im.size, 'current detected', sorted((i % w, i // w) for i in cur), 'ringed', [(6, 6), (8, 6)])

if __name__ == '__main__':
    main()
