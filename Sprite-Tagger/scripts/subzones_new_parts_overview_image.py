"""Sample 91: overview of the new GEO-45 parts (eyes L/R, mouth, face, hands,
stick, helmet, yoke, stripes) on a few frames per game. Clean frame beside
tinted detections, plus a legend. At most 1000 px wide, big labels.
Read-only on frames and auto data."""
import json, base64, os
from PIL import Image, ImageDraw, ImageFont

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(R, p)))
SCH = J('data/subzones_schema.json')['subs']
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F = lambda s: ImageFont.truetype(FONT, s)
GAME = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95 PC'}
NEW = ['eye_R', 'eye_L', 'mouth', 'face', 'hand_R', 'hand_L', 'stick', 'helmet',
       'yoke_inner', 'yoke_outer', 'waist_stripe', 'arm_stripe_R', 'arm_stripe_L',
       'pant_stripe_R', 'pant_stripe_L', 'sock_stripe_R', 'sock_stripe_L']
# a few frames per game that actually show the new parts
ITEMS = [
    ('94g', '22'), ('94g', '194'),
    ('93g', '359'), ('93g', '367'),
    ('94s', '426'), ('94s', '828'),
    ('95pc', '1120'), ('95pc', '208'),
]

def main():
    cols, W = 2, 1000
    cw = W // cols
    head, cellh = 86, 310
    rows = (len(ITEMS) + 1) // 2
    # grow canvas for the legend after we know height
    im = Image.new('RGB', (W, head + rows * cellh + 220), (24, 28, 36))
    d = ImageDraw.Draw(im)
    d.text((14, 8), 'New parts: eyes, mouth, face, hands, stick, helmet, yoke, stripes', font=F(22), fill='white')
    d.text((14, 38), 'A few frames per game. Left: clean sprite. Right: new parts in their colours; other detected parts are dimmer.', font=F(13), fill=(200, 205, 215))
    d.text((14, 58), 'R/L is the player\'s own side. No red beside green. Schema colours are light/dark of one hue per pair.', font=F(13), fill=(200, 205, 215))

    for k, (g, f) in enumerate(ITEMS):
        gm = J('frames/%s.frames.json' % g)
        fr = gm['frames'][f]
        w, h = fr['w'], fr['h']
        px = base64.b64decode(fr['b64'])
        a = J('data/subzones_%s.auto.json' % g)['frames'][f]
        tg = J('data/%s.tags.json' % g)['frames'][f]
        cls = (tg.get('class') or {}).get('value') or '?'
        tr = gm['transparent']
        sc = min(10, (cellh - 78) // max(1, h), (cw // 2 - 24) // max(1, w))
        sc = max(3, sc)
        ox = (k % 2) * cw
        oy = head + (k // 2) * cellh
        d.rectangle([ox + 4, oy + 2, ox + cw - 4, oy + cellh - 4], outline=(60, 66, 80))
        d.text((ox + 12, oy + 6), '%s  #%s   %s   facing %s' % (GAME[g], f, cls, a.get('dir') or '?'), font=F(16), fill='white')
        present = [sid for sid in NEW if sid in a.get('px', {})]
        d.text((ox + 12, oy + 28), 'new: ' + (', '.join(SCH[s]['short'] for s in present) or '—'), font=F(13), fill=(230, 220, 80))
        lab = {}
        for sid, runs in a.get('px', {}).items():
            for s, n in runs:
                for i in range(s, s + n):
                    lab[i] = sid
        for pane in (0, 1):
            x0 = ox + 14 + pane * (cw // 2)
            y0 = oy + 52
            for i in range(w * h):
                v = px[i]
                if v == tr:
                    continue
                x, y = i % w, i // w
                rect = [x0 + x * sc, y0 + y * sc, x0 + (x + 1) * sc - 1, y0 + (y + 1) * sc - 1]
                sid = lab.get(i)
                if pane == 1 and sid in NEW:
                    c = tuple(SCH[sid]['colour'])
                elif pane == 1 and sid:
                    base = tuple(SCH[sid]['colour'])
                    # dimmer: 40% part colour + 60% grey
                    c = tuple(int(0.4 * base[j] + 0.6 * 80) for j in range(3))
                else:
                    gr = 70 + (v * 37) % 90
                    c = (gr, gr, gr + 8)
                d.rectangle(rect, fill=c)

    y = head + rows * cellh + 8
    d.text((14, y), 'Legend — new parts', font=F(16), fill='white')
    y += 26
    x = 14
    for sid in NEW:
        s = SCH[sid]
        d.rectangle([x, y, x + 18, y + 18], fill=tuple(s['colour']), outline='white')
        label = s['name']
        tw = int(d.textlength(label, font=F(14)))
        if x + 28 + tw > W - 12:
            x = 14
            y += 26
        d.rectangle([x, y, x + 18, y + 18], fill=tuple(s['colour']), outline='white')
        d.text((x + 24, y + 1), label, font=F(14), fill='white')
        x += 28 + tw + 16
    y += 32
    d.text((14, y), 'Dimmer tints on the right are earlier parts (skates, gloves, pads, tape, mask). Grey on the left is the clean sprite.', font=F(13), fill=(200, 205, 215))
    y += 24
    im = im.crop((0, 0, W, y + 10))
    out = os.path.join(R, 'samples/91_subzones_new_parts_overview.png')
    im.save(out)
    print('wrote', out, im.size)
    assert im.size[0] <= 1000

if __name__ == '__main__':
    main()
