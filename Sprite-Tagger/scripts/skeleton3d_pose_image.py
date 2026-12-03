"""Sample 94: one animation step's 3D skeleton (stick figure from three angles) beside the sprite frames of every
facing, with the detected part centroids (filled squares) and the reprojected 3D joints (rings) overlaid.
At most 1000 px wide. Read-only on frames and auto data."""
import json, os, sys, math, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K

R0 = K.ROOT; SCH = K.J('data/subzones_schema.json')['subs']
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
ANIM, STEP0, GAME = 'SPAgskate', 0, '94g'
SHOW = ['helmet', 'face', 'eye_R', 'eye_L', 'yoke_outer', 'arm_stripe_R', 'arm_stripe_L', 'glove_R', 'glove_L', 'waist_stripe',
        'pant_stripe_R', 'pant_stripe_L', 'sock_stripe_R', 'sock_stripe_L', 'skate_R', 'skate_L', 'skate_blade_R', 'skate_blade_L']
col = lambda j: tuple(SCH[j]['colour'])

def main():
    met = K.J('data/skeleton3d.json'); s = met['full']['squash']
    flat = [obs for g in K.GAMES for (_, obs, _e) in K.build_poses(g)]
    tmpl, bl = K.priors(flat, s)
    cname, obs, edges, smap = K.component_for(GAME, ANIM)
    Fit = K.AnimFit(obs, s, bl, tmpl, edges=edges); X = Fit.solve()
    STEP = smap[STEP0]
    W = 1000; im = Image.new('RGB', (W, 900), (24, 28, 36)); d = ImageDraw.Draw(im)
    d.text((14, 8), '3D skeleton from all 8 facings: 94G %s, step %d' % (ANIM, STEP0 + 1), font=F(24), fill='white')
    d.text((14, 42), 'Squares = part centroids found in the frame.  Rings = where the fitted 3D joints project in that facing.', font=F(14), fill=(200, 205, 215))
    d.text((14, 62), 'Each facing is a known camera turn of 45 degrees; vertical squash %.2f fitted from the data.' % s, font=F(14), fill=(200, 205, 215))
    sc = 4; y0 = 96; cw = W // 8; errs = []
    for o in sorted([o for o in obs if o['step'] == STEP], key=lambda o: o['dir']):
        g, f = o['game'], o['frame']; fr = K.frames(g)['frames'][f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64'])
        tr = K.frames(g)['transparent']; org = K.origins(g)[f]; x0 = o['dir'] * cw + (cw - w * sc) // 2
        d.text((o['dir'] * cw + 8, y0), K.DIRS[o['dir']], font=F(20), fill='white')
        d.text((o['dir'] * cw + 50, y0 + 4), '#%s' % f, font=F(13), fill=(190, 195, 205))
        yy = y0 + 30
        for i in range(w * h):
            if px[i] == tr: continue
            gr = 70 + (px[i] * 37) % 90; x, y = i % w, i // w
            d.rectangle([x0 + x * sc, yy + y * sc, x0 + (x + 1) * sc - 1, yy + (y + 1) * sc - 1], fill=(gr, gr, gr + 8))
        pr = Fit.predict(X, STEP, o['dir'])
        for j in SHOW:
            if j in o['parts']:
                u, v = o['parts'][j]; cx, cy = x0 + (u + org[0]) * sc, yy + (v + org[1]) * sc
                d.rectangle([cx - 3, cy - 3, cx + 3, cy + 3], fill=col(j), outline='black')
            if j in pr:
                u, v = pr[j]; cx, cy = x0 + (u + org[0]) * sc, yy + (v + org[1]) * sc
                d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline='white', width=3); d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=col(j), width=2)
                if j in o['parts']: errs.append(math.hypot(pr[j][0] - o['parts'][j][0], pr[j][1] - o['parts'][j][1]))
    y1 = y0 + 30 + 36 * sc + 16
    d.text((14, y1), 'Fitted 3D joints (true proportions, no squash), seen from three sides', font=F(18), fill='white')
    P = {j: X[Fit.vi[(STEP, j)]] for j in SHOW if (STEP, j) in Fit.vi}
    views = [('front (player faces you)', lambda p: (-p[0], -p[2])), ('side (player faces right)', lambda p: (p[1], -p[2])),
             ('top (forward is up)', lambda p: (p[0], -p[1]))]
    vw = W // 3; S3 = 7
    for k, (title, fn) in enumerate(views):
        ox, oy = k * vw + vw // 2, y1 + 60 + 170
        d.rectangle([k * vw + 8, y1 + 32, (k + 1) * vw - 8, y1 + 32 + 330], outline=(60, 66, 80))
        d.text((k * vw + 18, y1 + 38), title, font=F(15), fill=(230, 220, 80))
        if k == 2: oy = y1 + 32 + 165
        for a, b in K.BONES:
            if a in P and b in P:
                pa, pb = fn(P[a]), fn(P[b])
                d.line([ox + pa[0] * S3, oy + pa[1] * S3, ox + pb[0] * S3, oy + pb[1] * S3], fill=(200, 205, 215), width=3)
        for j, p in P.items():
            q = fn(p); d.ellipse([ox + q[0] * S3 - 6, oy + q[1] * S3 - 6, ox + q[0] * S3 + 6, oy + q[1] * S3 + 6], fill=col(j), outline='black')
        if k == 0: d.text((k * vw + 18, y1 + 32 + 305), "player's right is on your left", font=F(13), fill=(190, 195, 205))
    y2 = y1 + 32 + 340
    d.text((14, y2), 'Legend', font=F(16), fill='white'); x, yy = 14, y2 + 26
    for j in SHOW:
        nm = SCH[j]['name']; tw = int(d.textlength(nm, font=F(13)))
        if x + 28 + tw > W - 10: x = 14; yy += 24
        d.rectangle([x, yy, x + 16, yy + 16], fill=col(j), outline='white'); d.text((x + 22, yy + 1), nm, font=F(13), fill='white'); x += 30 + tw + 12
    yy += 32
    lo = met['full']['loo_error_px']
    d.text((14, yy), 'This step: median reprojection error %.1f px over %d parts. All games, frame left out of its own fit: median %.1f px, 90%% under %.1f px.' % (
        float(np.median(errs)), len(errs), lo['median'], lo['p90']), font=F(13), fill=(230, 220, 80))
    im = im.crop((0, 0, W, yy + 28)); out = os.path.join(R0, 'samples/94_skeleton3d_pose.png'); im.save(out); print('wrote', out, im.size)

if __name__ == '__main__': main()
