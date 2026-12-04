#!/usr/bin/env python3
"""Sprite vs old model vs joint-refit model, and the viewer export.

Renders with the stick, in Abdul's 95 PC palette (one medium shade per part).
Sheets are at most 1000 px wide. Replaces data/model_old_95pc.json when
fit_joints95.json wins on wrong-colour and silhouette IoU, or when the
side-view body-axis error improves (the root-pitch fit).
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))
import tmpl
import fit_joints95 as FJ
import joints95 as J95
import zones95 as ZN

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
# medium shade of each template class, indices in abdul_palette_complete.act
CLASS_IDX = [190, 134, 166, 157, 0, 180, 182, 0, 136]
SHOW = [0, 10, 25, 184, 306, 369]

def font(n):
    return ImageFont.truetype(FONT, n)

def _blit(img, shape, pal, scale, index_of):
    h, w = shape
    canvas = np.full((h * scale, w * scale, 3), 214, np.uint8)
    for y in range(h):
        for x in range(w):
            k = int(img[y, x])
            if k < 0:
                continue
            canvas[y * scale:(y + 1) * scale, x * scale:(x + 1) * scale] = pal[index_of(k)]
    return Image.fromarray(canvas)

def paint(pts, cls, d, ax, ay, off, shape, pal, scale):
    img = FJ.render(pts, cls, d, ax, ay, off, shape)
    return _blit(img, shape, pal, scale, lambda k: CLASS_IDX[k])

def paint_idx(pts, idx, d, ax, ay, off, shape, pal, scale):
    """Palette index per point. Index 0 is black, a real colour. Empty stays -9."""
    img = FJ.render(pts, np.asarray(idx, np.int16), d, ax, ay, off, shape)
    return _blit(img, shape, pal, scale, lambda k: k)

def sprite_im(f, pal, scale):
    px = J95.sprite(f)
    h, w = px.shape
    canvas = np.full((h * scale, w * scale, 3), 214, np.uint8)
    for y in range(h):
        for x in range(w):
            v = int(px[y, x])
            if v == 255:
                continue
            canvas[y * scale:(y + 1) * scale, x * scale:(x + 1) * scale] = pal[v]
    return Image.fromarray(canvas)

def panel(f, pal, scale, fit):
    """Three centred columns: sprite, old, new. fit row supplies the new pose."""
    lab = FJ.labels(f)
    k = next(i for i, n in enumerate(FJ._FIT['frames']) if n - 1 == f)
    d = FJ._FIT['dirs'][k]
    ax, ay = FJ._OR[str(f)]
    old_x = np.array(FJ._FIT['xv'][k], float)
    new_x = np.array(fit['xv'][k], float)
    old_s, new_s = FJ._FIT['stick'][k], fit['stick'][k]
    off_old = tuple(FJ._FIT['offs'][k])
    # the stored new offset is the one the score used
    row = next(r for r in fit['frames'] if r['frame'] == f)
    off_new = tuple(row['off'])
    sp = sprite_im(f, pal, scale)
    def model(x, stick, off):
        pts, cls, _ = FJ.build_pts(x, stick)
        return paint(pts, cls, d, ax, ay, off, lab.shape, pal, scale)
    old = model(old_x, old_s, off_old)
    new = model(new_x, new_s, off_new)
    return sp, old, new, row

def sheet(fit):
    pal = J95.palette()
    scale = 6
    W = 1000
    ft, fc = font(22), font(18)
    blocks = []
    for f in SHOW:
        sp, old, new, row = panel(f, pal, scale, fit)
        cap = 86
        bh = cap + max(sp.height, old.height, new.height) + 6
        im = Image.new('RGB', (W, bh), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.text((12, 4), '95 PC  #%d    old  %.3f / %.3f    new  %.3f / %.3f    (%s)' % (
            f, row['old']['wrong'], row['old']['iou'], row['new']['wrong'], row['new']['iou'], row['tag']), font=ft, fill=(0, 0, 0))
        d.text((12, 36), 'wrong-colour share  /  silhouette IoU,   stick included', font=fc, fill=(0, 0, 0))
        cols = (sp, old, new)
        names = ('sprite', 'old model', 'new model')
        for i, (p, name) in enumerate(zip(cols, names)):
            x = i * (W // 3) + (W // 3 - p.width) // 2
            d.text((i * (W // 3) + (W // 3) // 2, 60), name, font=fc, fill=(0, 0, 0), anchor='mt')
            im.paste(p, (x, cap))
        blocks.append(im)
    title = Image.new('RGB', (W, 70), (255, 255, 255))
    td = ImageDraw.Draw(title)
    td.text((12, 4), '95 PC model,  old vs joint refit', font=ft, fill=(0, 0, 0))
    td.text((12, 36), 'mean on 18 fitted frames   old %.3f / %.3f    new %.3f / %.3f' % (
        fit['old']['wrong'], fit['old']['iou'], fit['new']['wrong'], fit['new']['iou']), font=fc, fill=(0, 0, 0))
    H = title.height + sum(b.height for b in blocks)
    out = Image.new('RGB', (W, H), (255, 255, 255))
    y = 0
    out.paste(title, (0, y)); y += title.height
    for b in blocks:
        out.paste(b, (0, y)); y += b.height
    assert out.width <= 1000
    return out

def export(fit):
    """Rewrite the viewer point clouds from the refit. Same schema the Model viewer reads."""
    path = os.path.join(ROOT, 'data', 'model_old_95pc.json')
    doc = json.load(open(path))
    ph = math.cos(math.radians(25))
    models = doc['models']
    for k, n1 in enumerate(FJ._FIT['frames']):
        f0 = n1 - 1
        parts, _, _ = tmpl.build(np.array(fit['xv'][k], float), 0.7, fit['stick'][k])
        ZN.decorate(parts)
        pts = []
        for q in parts:
            P = q['pts']
            # Viewer axes: x = body x, y = body z, z = body y. The normal's z is up.
            N = np.stack([q['nrm'][:, 0], q['nrm'][:, 2], q['nrm'][:, 1]], 1)
            X = np.stack([P[:, 0], P[:, 2], P[:, 1] * ph], 1)
            for a, b, iL, iM, iD, st in zip(X, N, q['iL'], q['iM'], q['iD'], q['step']):
                pts.append([round(float(a[0]), 1), round(float(a[1]), 1), round(float(a[2]), 1),
                            round(float(b[0]), 2), round(float(b[1]), 2), round(float(b[2]), 2),
                            int(iL), int(iM), int(iD), int(st)])
        models[str(f0)] = pts
    pal = J95.palette()
    doc['palette'] = [[int(c) for c in row] for row in pal]
    doc['legend'] = [{'name': n, 'rgb': [int(c) for c in pal[i]]} for n, i in ZN.LEGEND]
    doc['about'] = (
        'Viewer mesh for Views > Model. The Nov 2026 shape, pose frozen at the bone-stretch fit. '
        'Each point carries a light, medium and dark index from abdul_palette_complete.act. '
        'A shade step around the body picks the index. Waist rows are 174-176, 171-173 and 168/169. '
        'Tape is index 0. The stick lies in the plane of the spine. Sheets are in docs/tilt/.'
    )
    json.dump(doc, open(path, 'w'), separators=(',', ':'))
    open(path, 'a').write('\n')
    print('exported', path, 'frames', len(models))

def main():
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    if fit.get('beats'):
        im = sheet(fit)
        path = os.path.join(ROOT, 'docs', 'joints95', '04_model_old_vs_new.png')
        im.save(path)
        print(path, im.size)
    if not (fit.get('beats') or fit.get('axis_beats')):
        print('refit does not beat the old model; viewer file left unchanged')
        return
    export(fit)

if __name__ == '__main__':
    main()
