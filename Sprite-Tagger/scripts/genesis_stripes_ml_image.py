"""Sample 92: Genesis stripes/yoke learned from linked 95 PC frames. Each row is a HELD-OUT pair
(the model below never saw it in training): clean Genesis sprite, Genesis with the learned stripes tinted,
and the paired 95 PC frame with its own stripe zones tinted. At most 1000 px wide. Read-only on frames."""
import json, os, sys, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genesis_stripes_ml as M

R = M.ROOT; SCH = M.J('data/subzones_schema.json')['subs']
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
PARTS = ['yoke_inner', 'yoke_outer', 'waist_stripe', 'arm_stripe_R', 'arm_stripe_L', 'pant_stripe_R', 'pant_stripe_L', 'sock_stripe_R', 'sock_stripe_L']

def draw(d, g, f, lab, x0, y0, sc, tintonly=True):
    fr = M.frames(g)['frames'][f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64']); tr = M.frames(g)['transparent']
    for i in range(w * h):
        if px[i] == tr: continue
        x, y = i % w, i // w; sid = lab.get(i) if lab else None
        if sid in PARTS: c = tuple(SCH[sid]['colour'])
        else: gr = 70 + (px[i] * 37) % 90; c = (gr, gr, gr + 8)
        d.rectangle([x0 + x * sc, y0 + y * sc, x0 + (x + 1) * sc - 1, y0 + (y + 1) * sc - 1], fill=c)
    return w, h

def labs(g, f):
    e = M.auto(g)['frames'][f]; out = {}
    for sid, runs in e['px'].items():
        for s, n in runs:
            for i in range(s, s + n): out[i] = sid
    return out

def main():
    M.fill_fallback_dirs()
    X, y, rows, G, meta = M.build_dataset()
    test = M.split_frames(G); te = np.array([g in test for g in G]); tr = ~te
    itr = np.where(tr)[0]
    c1, c2 = M.fit_two_stage(X[tr], y[tr], [rows[i] for i in itr], [G[i] for i in itr])
    mi = {(m['g'], m['f']): m for m in meta}
    cand = []
    for (g, f) in sorted(test, key=lambda k: int(k[1])):
        m = mi[(g, f)]
        if g != '94g' or m['mir'] or m['src'] != '95pc' or m['iou'] < 0.9: continue
        if (M.tags(g).get(f, {}).get('class') or {}).get('value') == 'goalie': continue
        r, Xf = M.frame_feats(g, f)
        pr = M.predict_two_stage(c1, c2, Xf, r, [(g, f)] * len(r))
        res, conf = M.decode(g, f, r, pr, M.direction_of(g, f))
        dr = M.direction_of(g, f)
        cand.append((len(res), dr, g, f, m, res))
    chosen, seen = [], set()
    for n, dr, g, f, m, res in sorted(cand, key=lambda c: -c[0]):
        if dr in seen or n < 6: continue
        seen.add(dr); chosen.append((g, f, m, res, dr))
        if len(chosen) == 6: break
    W, rowh, head = 1000, 232, 78
    im = Image.new('RGB', (W, head + len(chosen) * rowh + 150), (24, 28, 36)); d = ImageDraw.Draw(im)
    d.text((14, 8), 'Genesis stripes learned from PC frames (held-out pairs)', font=F(24), fill='white')
    d.text((14, 42), 'Left: clean Genesis. Middle: learned stripes (model never saw this frame). Right: paired 95 PC frame, its stripe zones.', font=F(13), fill=(200, 205, 215))
    d.text((14, 60), "R/L = the player's own side.  Genesis has no stripe colour zones: the model uses position, shape and neighbours.", font=F(13), fill=(200, 205, 215))
    cw = W // 3
    for k, (g, f, m, res, dr) in enumerate(chosen):
        oy = head + k * rowh
        d.rectangle([4, oy, W - 4, oy + rowh - 4], outline=(60, 66, 80))
        gl = {}; w = M.frames(g)['frames'][f]['w']
        for sub, cells in res.items():
            for (x, yy) in cells: gl[yy * w + x] = sub
        pcf = m['s']; pl = labs('95pc', pcf)
        hh = max(M.frames(g)['frames'][f]['h'], M.frames('95pc')['frames'][pcf]['h'])
        sc = max(2, min(5, (rowh - 52) // hh, (cw - 28) // max(M.frames(g)['frames'][f]['w'], M.frames('95pc')['frames'][pcf]['w'])))
        for pane, (gg, ff, lab, title) in enumerate(((g, f, None, '94G #%s clean  facing %s' % (f, dr)), (g, f, gl, 'Genesis learned'), ('95pc', pcf, pl, '95 PC #%s (paired)' % pcf))):
            x0 = pane * cw + 14
            d.text((x0, oy + 6), title, font=F(15), fill='white')
            draw(d, gg, ff, lab, x0, oy + 32, sc)
    y0 = head + len(chosen) * rowh + 6
    d.text((14, y0), 'Legend', font=F(16), fill='white'); x, yy = 14, y0 + 26
    for sid in PARTS:
        s = SCH[sid]; tw = int(d.textlength(s['name'], font=F(14)))
        if x + 30 + tw > W - 12: x = 14; yy += 26
        d.rectangle([x, yy, x + 18, yy + 18], fill=tuple(s['colour']), outline='white'); d.text((x + 24, yy + 1), s['name'], font=F(14), fill='white'); x += 28 + tw + 16
    yy += 34
    mt = M.J('data/genesis_stripes_ml.json'); dp = mt['decoded_pixel']
    d.text((14, yy), 'Held-out pixel precision: ' + ', '.join('%s %d%%' % (c, round(100 * dp[c]['precision'])) for c in ('waist', 'arm', 'pant', 'sock', 'yoke_inner', 'yoke_outer')), font=F(13), fill=(230, 220, 80))
    yy += 22
    d.text((14, yy), 'Labels come from auto-detected PC stripes, so some noise is in the targets. Grey = other pixels.', font=F(13), fill=(200, 205, 215))
    im = im.crop((0, 0, W, yy + 28)); out = os.path.join(R, 'samples/92_genesis_stripes_learned.png'); im.save(out)
    print('wrote', out, im.size, [(c[0], c[1], c[4]) for c in chosen]); assert im.size[0] <= 1000

if __name__ == '__main__': main()
