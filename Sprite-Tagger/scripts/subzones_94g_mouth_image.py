"""Sample 90: 94G celebration frames #649, #652, #192, #194, #196.
Clean head beside a pixel-index grid. Eyes ringed in bright yellow, mouth
in cyan. At most 1000 px wide. Colour-blind-safe (no red beside green).
Frame pixels are only read."""
import json, base64, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import detect_subzones as D

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F = lambda s: ImageFont.truetype(FONT, s)
YELLOW = (240, 228, 66)
CYAN = (0, 220, 230)
BG = (18, 18, 20)
INK = (245, 245, 245)
DIM = (170, 170, 175)

FRAMES = ['649', '652', '192', '194', '196']
# face windows (inclusive) chosen from the head crops
WIN = {
    '649': (11, 18, 15, 23),
    '652': (11, 18, 15, 23),
    '192': (5, 12, 24, 33),
    '194': (13, 19, 23, 32),
    '196': (10, 18, 25, 34),
}

def col(c):
    return (int(c[0]), int(c[1]), int(c[2]))

def main():
    frs = json.load(open(os.path.join(ROOT, 'frames/94g.frames.json')))
    tags = json.load(open(os.path.join(ROOT, 'data/94g.tags.json')))['frames']
    line = json.load(open(os.path.join(ROOT, 'palettes/teams_94g.json')))['teams']['BOS']['home']
    guide = {e['index']: e['rgb'] for e in json.load(open(os.path.join(ROOT, 'zones/genesis94.json')))['entries']}
    tr = frs['transparent']

    def rgb(v):
        if v == tr:
            return None
        if 32 <= v <= 47:
            return col(line[v - 32])
        return col(guide.get(v, [90, 90, 90]))

    # detect live so the sample matches the new heuristic
    det = {}
    for fid in FRAMES:
        fr = frs['frames'][fid]
        w, h = fr['w'], fr['h']
        px = list(base64.b64decode(fr['b64']))
        d = (tags[fid].get('direction') or {}).get('value')
        cls = (tags[fid].get('class') or {}).get('value')
        a = D.analyse('94g', w, h, px, d, cls)
        D.sides(a, d); D.enforce(a, w, h)
        eyes, mouth = [], []
        for c in a['comps']:
            if c.get('part') == 'eye':
                eyes += c['cells']
            elif c.get('part') == 'mouth':
                mouth += c['cells']
        det[fid] = dict(w=w, h=h, px=px, eyes=set(eyes), mouth=set(mouth), d=d)

    # layout
    cell = 44
    zoom = 20
    pad = 16
    label_h = 32
    gutter = 22
    rows = []
    max_w = 0
    for fid in FRAMES:
        x0, x1, y0, y1 = WIN[fid]
        cw, ch = x1 - x0 + 1, y1 - y0 + 1
        head_w, head_h = cw * zoom, ch * zoom
        grid_w, grid_h = cw * cell, ch * cell
        # left label + head + gap + grid
        tw = 110 + head_w + gutter + grid_w + 24
        th = label_h + max(head_h, grid_h)
        rows.append((fid, tw, th, head_w, head_h, grid_w, grid_h, cw, ch, x0, y0))
        max_w = max(max_w, tw)
    title_h = 110
    footnote_h = 52
    W = min(1000, max_w + 2 * pad)
    H = title_h + sum(r[2] for r in rows) + gutter * (len(rows) - 1) + footnote_h + 2 * pad
    im = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(im)
    title = "94G celebration frames: mouth, not an eye"
    dr.text((pad, 10), title, font=F(26), fill=INK)
    import textwrap
    blurb = ("Facing S / near-S, arms up, small heads. Eyes (bright yellow) are a pair on one "
             "row in the upper face hole. A lone dark pixel below, centred under the eyes, "
             "is the mouth (cyan). Same indexes as the pupils (34 or 45).")
    yb = 42
    for line in textwrap.wrap(blurb, width=70):
        dr.text((pad, yb), line, font=F(13), fill=DIM)
        yb += 18

    y = title_h
    for fid, tw, th, head_w, head_h, grid_w, grid_h, cw, ch, x0, y0 in rows:
        e = det[fid]
        w, px = e['w'], e['px']
        # frame label
        dr.text((pad, y), f"#{fid}", font=F(22), fill=INK)
        dr.text((pad, y + 22), f"face {e['d']}", font=F(11), fill=DIM)
        # clean head
        hx = pad + 110
        hy = y
        head = Image.new('RGB', (cw, ch), (12, 12, 14))
        hd = ImageDraw.Draw(head)
        for yy in range(ch):
            for xx in range(cw):
                v = px[(y0 + yy) * w + (x0 + xx)]
                c = rgb(v)
                if c:
                    hd.point((xx, yy), c)
        head = head.resize((head_w, head_h), Image.NEAREST)
        im.paste(head, (hx, hy))
        # rings on the clean head
        def ring(cells, colour, width=2):
            d2 = ImageDraw.Draw(im)
            for i in cells:
                x, yy = i % w, i // w
                if not (x0 <= x <= x0 + cw - 1 and y0 <= yy <= y0 + ch - 1):
                    continue
                l = hx + (x - x0) * zoom
                t = hy + (yy - y0) * zoom
                d2.rectangle([l, t, l + zoom - 1, t + zoom - 1], outline=colour, width=width)
        ring(e['eyes'], YELLOW, 2)
        ring(e['mouth'], CYAN, 2)
        # index grid
        gx = hx + head_w + gutter
        gy = y
        d2 = ImageDraw.Draw(im)
        for yy in range(ch):
            for xx in range(cw):
                v = px[(y0 + yy) * w + (x0 + xx)]
                i = (y0 + yy) * w + (x0 + xx)
                l = gx + xx * cell
                t = gy + yy * cell
                c = rgb(v) or (28, 28, 30)
                d2.rectangle([l, t, l + cell - 1, t + cell - 1], fill=c, outline=(40, 40, 44))
                if v:
                    # pick ink by luminance
                    lum = c[0] * 0.3 + c[1] * 0.6 + c[2] * 0.1
                    ink = (10, 10, 10) if lum > 140 else (250, 250, 250)
                    txt = str(v)
                    bb = d2.textbbox((0, 0), txt, font=F(15))
                    tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
                    d2.text((l + (cell - tw_) / 2, t + (cell - th_) / 2 - 1), txt, font=F(15), fill=ink)
                if i in e['eyes'] or i in e['mouth']:
                    colr = YELLOW if i in e['eyes'] else CYAN
                    d2.rectangle([l, t, l + cell - 1, t + cell - 1], outline=colr, width=2)
        # small legend at row right if space
        lx = gx + grid_w + 8
        if lx + 80 < W - 4:
            d2.rectangle([lx, gy + 4, lx + 12, gy + 16], outline=YELLOW, width=2)
            d2.text((lx + 16, gy + 2), "eye", font=F(11), fill=YELLOW)
            d2.rectangle([lx, gy + 22, lx + 12, gy + 34], outline=CYAN, width=2)
            d2.text((lx + 16, gy + 20), "mouth", font=F(11), fill=CYAN)
        y += th + gutter

    foot = ("The previous detector tagged the lower dark pixel as an eye. Mouth and pupils share indexes;"
            " they are told apart by position in the face hole.")
    dr.text((pad, H - footnote_h + 6), foot, font=F(11), fill=DIM)
    out = os.path.join(ROOT, 'samples/90_subzones_94g_mouth.png')
    im.save(out)
    print('wrote', out, im.size)

if __name__ == '__main__':
    main()
