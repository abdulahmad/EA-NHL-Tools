"""Sample 96: one animation's 3D skeleton over time (SPF poses in SPA order) with the flagged corrections.
Top row: the fitted 3D joints per step (front view, true proportions). Below: the sprite in two facings per step, rings where
the 3D pose (fitted without that frame) puts each part, squares for the detected centroids; an amber frame and a note mark
frames the skeleton corrected (left/right swap) or flagged (outlier / temporal outlier). At most 1000 px wide. Read-only."""
import json, os, sys, base64, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K

SCH = K.J('data/subzones_schema.json')['subs']
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
SHOW = ['helmet', 'face', 'yoke_outer', 'arm_stripe_R', 'arm_stripe_L', 'glove_R', 'glove_L', 'waist_stripe', 'pant_stripe_R', 'pant_stripe_L',
        'sock_stripe_R', 'sock_stripe_L', 'skate_R', 'skate_L']
AMBER = (255, 176, 0)
col = lambda j: tuple(SCH[j]['colour'])

def flags_of(e):
    sk = e.get('skel') or {}
    return (['swap ' + p for p in sk.get('swapped', [])] + ['off ' + j for j in sk.get('outliers', [])] +
            ['jump ' + j for j in sk.get('temporal_outliers', [])])

def pick(g):
    best = None
    for A in K.anims(g)['anims']:
        n = max(len(d['f']) for d in A['dirs'].values())
        if n < 4 or n > 6: continue
        for d1, d2 in ((4, 2), (3, 6), (5, 2), (4, 6)):
            fs = [str(A['dirs'][str(d)]['f'][s]) for d in (d1, d2) for s in range(min(n, len(A['dirs'][str(d)]['f'])))]
            if not all(f in K.auto(g)['frames'] for f in fs) or len(set(fs)) != len(fs): continue
            nf = sum(len(flags_of(K.auto(g)['frames'][f])) > 0 for f in fs)
            sw = sum(bool((K.auto(g)['frames'][f].get('skel') or {}).get('swapped')) for f in fs)
            sc = (min(sw, 1), -abs(nf / len(fs) - 0.3))
            if best is None or sc > best[0]: best = (sc, A['name'], d1, d2)
    return best

def main():
    g = '94g'; sc_, spa, d1, d2 = pick(g)
    met = K.J('data/skeleton3d.json'); s = met['full']['squash']
    flat = [obs for gg in K.GAMES for (_, obs, _e) in K.build_poses(gg)]
    tmpl, bl = K.priors(flat, s)
    cname, obs, edges, smap = K.component_for(g, spa)
    Fit = K.AnimFit(obs, s, bl, tmpl, edges=edges); X = Fit.solve()
    A = [a for a in K.anims(g)['anims'] if a['name'] == spa][0]; n = len(smap)
    W = 1000; cw = min(165, (W - 20) // n); im = Image.new('RGB', (W, 1100), (24, 28, 36)); d = ImageDraw.Draw(im)
    d.text((14, 8), '3D skeleton over time: 94G %s (%s)' % (spa, K.spf_name(g, A['dirs'][str(d1)]['f'][0])), font=F(22), fill='white')
    d.text((14, 40), 'Unit = SPF frame; the SPA only gives the order. Consecutive poses are fitted together (smooth joints, fixed bone lengths).', font=F(13), fill=(200, 205, 215))
    d.text((14, 58), 'Squares = detected centroids. Rings = 3D pose fitted without that frame. Amber frame = corrected or flagged by the skeleton.', font=F(13), fill=(200, 205, 215))
    y0 = 86; S3 = 4.2
    for st in range(n):
        x0 = 10 + st * cw; d.text((x0 + 6, y0), 'step %d' % (st + 1), font=F(16), fill='white')
        p = smap[st]
        if p is None: continue
        P = {j: X[Fit.vi[(p, j)]] for j in SHOW if (p, j) in Fit.vi}
        ox, oy = x0 + cw // 2, y0 + 140
        for a, b in K.BONES:
            if a in P and b in P:
                d.line([ox - P[a][0] * S3, oy - P[a][2] * S3, ox - P[b][0] * S3, oy - P[b][2] * S3], fill=(200, 205, 215), width=3)
        for j, q in P.items():
            d.ellipse([ox - q[0] * S3 - 5, oy - q[2] * S3 - 5, ox - q[0] * S3 + 5, oy - q[2] * S3 + 5], fill=col(j), outline='black')
    d.text((14, y0 + 178), '3D joints, front view (player faces you; the right side is on your left)', font=F(13), fill=(230, 220, 80))
    y = y0 + 206
    for dd in (d1, d2):
        d.text((14, y), 'facing %s' % K.DIRS[dd], font=F(17), fill='white'); y += 26; rowh = 0
        for st in range(n):
            f = str(A['dirs'][str(dd)]['f'][st]); e = K.auto(g)['frames'][f]; fr = K.frames(g)['frames'][f]
            w, h = fr['w'], fr['h']; sc = max(2, min(4, (cw - 16) // w)); px = base64.b64decode(fr['b64']); tr = K.frames(g)['transparent']
            x0 = 10 + st * cw + (cw - w * sc) // 2; yy = y + 18
            fl = flags_of(e)
            d.text((10 + st * cw + 6, y), '#%s' % f, font=F(13), fill=(190, 195, 205))
            for i in range(w * h):
                if px[i] == tr: continue
                gr = 70 + (px[i] * 37) % 90; xx, yv = i % w, i // w
                d.rectangle([x0 + xx * sc, yy + yv * sc, x0 + (xx + 1) * sc - 1, yy + (yv + 1) * sc - 1], fill=(gr, gr, gr + 8))
            parts = K.frame_parts(g, f); org = K.origins(g)[f]; pred = (e.get('skel') or {}).get('pred', {})
            for j in SHOW:
                if j in parts:
                    u, v = parts[j]; cx, cy = x0 + (u + org[0]) * sc, yy + (v + org[1]) * sc
                    d.rectangle([cx - 3, cy - 3, cx + 3, cy + 3], fill=col(j), outline='black')
                if j in pred:
                    cx, cy = x0 + pred[j][0] * sc, yy + pred[j][1] * sc
                    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline='white', width=2); d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], outline=col(j), width=2)
            if fl: d.rectangle([x0 - 4, yy - 4, x0 + w * sc + 3, yy + h * sc + 3], outline=AMBER, width=3)
            ty = yy + h * sc + 8
            for k, t in enumerate(fl[:3]): d.text((10 + st * cw + 4, ty + 16 * k), t, font=F(12), fill=AMBER)
            rowh = max(rowh, h * sc + 18 + 8 + 16 * min(3, len(fl)) + 6)
        y += rowh + 10
    d.text((14, y), 'Legend', font=F(15), fill='white'); x, yy = 14, y + 24
    for j in SHOW:
        nm = SCH[j]['name']; tw = int(d.textlength(nm, font=F(13)))
        if x + 28 + tw > W - 10: x = 14; yy += 24
        d.rectangle([x, yy, x + 16, yy + 16], fill=col(j), outline='white'); d.text((x + 22, yy + 1), nm, font=F(13), fill='white'); x += 30 + tw + 12
    yy += 30
    d.text((14, yy), 'swap = left/right swapped to fit the pose;  off = far from the 3D pose;  jump = moves too far against the previous / next pose.', font=F(13), fill=(230, 220, 80))
    im = im.crop((0, 0, W, yy + 26)); out = os.path.join(K.ROOT, 'samples/96_skeleton3d_over_time.png'); im.save(out); print('wrote', out, im.size, spa, K.DIRS[d1], K.DIRS[d2])

if __name__ == '__main__': main()
