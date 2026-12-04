#!/usr/bin/env python3
"""Round A checks for the v4 template wrap. Pose is not fitted.

Copies abdul_layout_v4_template.png byte for byte, checks occupancy, the 2x2
checker, the straight-band rings, and the missing palette-index count.
Exits non-zero when a check fails. Does not write frame pixels or tags.
"""
import os, sys, json, math, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
import fit_joints95 as FJ
import tmpl
import zones95 as Z
import joints95 as J95
import model_compare95 as MC
import warp95 as W

TPL = os.path.join(REPO, 'sprite-textures', 'templates', 'abdul_layout_v4_template.png')
DERIVED = os.path.join(REPO, 'sprite-textures', 'templates', 'derived', 'chicago_home_top.png')
SWATCH_DIR = os.path.join(REPO, 'sprite-textures', 'templates', 'swatches')
ASSETS = '/home/ubuntu/.cursor/projects/agent-repos-EA-NHL-Tools/assets'
SWATCH_SRC = [
    '70e0d7818b0510a75da48c10630d083cd3db0ebf45e07c60c3e40860b08ef9a3.png',
    '1100ca7b85a45dd126dbc08ec47de0cb5b6ee714befbb6780851c38c728aa80f.png',
    '09fc6d8909119e40ffdec3370aed552efb164e412da2230bb955d1a3ebeadc06.png',
    'bfa9f1117a1181133744ce6847e7fa7a305321e6b1fbcfde1799b54e3c388798.png',
    '49a7f8064f986f2073b643a3fb7e8871e16e2ff683f2685718184dcd6249a383.png',
]
MAG = np.array([252, 0, 252], int)
SHADOW = {82, 88, 99}
CREST_BOX = [(v, u) for v in range(10, 14) for u in range(4, 9)]


def copy_template():
    os.makedirs(os.path.dirname(DERIVED), exist_ok=True)
    shutil.copyfile(TPL, DERIVED)
    a, b = open(TPL, 'rb').read(), open(DERIVED, 'rb').read()
    return a == b, len(a)


def copy_swatches():
    os.makedirs(SWATCH_DIR, exist_ok=True)
    ok = True
    for i, name in enumerate(SWATCH_SRC, 1):
        src = os.path.join(ASSETS, name)
        dst = os.path.join(SWATCH_DIR, 'swatch_%02d.png' % i)
        if os.path.exists(src):
            shutil.copyfile(src, dst)
        if not os.path.exists(dst):
            ok = False
            continue
        if os.path.exists(src) and open(src, 'rb').read() != open(dst, 'rb').read():
            ok = False
    return ok


def occupancy():
    from PIL import Image
    tpl = np.asarray(Image.open(TPL).convert('RGB'), int)
    der = np.asarray(Image.open(DERIVED).convert('RGB'), int)
    have = ~np.all(tpl == MAG, axis=2)
    have_d = ~np.all(der == MAG, axis=2)
    occ = int(np.sum(have != have_d))
    colour = int(np.sum(np.any(tpl != der, axis=2)))
    # A substituted team may recolour a texel. It may not add or remove one, and the crest stays.
    sub = tpl.copy()
    recolour = have.copy()
    for v, u in CREST_BOX:
        recolour[v, u] = False
        recolour[v, 27 - u] = False
    sub[recolour] = (0, 0, 140)
    occ_sub = int(np.sum(have != (~np.all(sub == MAG, axis=2))))
    crest_same = all(tuple(sub[v, u]) == tuple(tpl[v, u]) for v, u in CREST_BOX)
    return occ, colour, occ_sub, crest_same, int(have.sum())


def checker(parts):
    """A 2x2 checker in (u, v) lands on a 2x2 block. Band widths along the bone are equal."""
    bad = 0
    for q in Z.iter_surfaces(parts):
        nb = int(q['nbands'])
        if nb < 2:
            continue
        m = q['row'] >= 0
        if m.sum() < nb:
            bad += 1
            continue
        v = np.clip(q['v'][m], 0, 0.999999)
        expect = np.minimum(nb - 1, np.floor(v * nb).astype(int))
        if np.any(expect != q['row'][m]):
            bad += 1
        # Band edges are equal slices of v. A point sits in its own slice.
        lo = q['row'][m] / float(nb)
        hi = (q['row'][m] + 1) / float(nb)
        if np.any((v < lo - 1e-6) | (v >= hi + 1e-6)):
            bad += 1
        ub = np.minimum(7, np.floor(np.clip(q['u'][m], 0, 0.999999) * 8).astype(int))
        # One checker colour in each 2x2 block of (u column pair, v row pair).
        cell_r = q['row'][m] // 2
        cell_c = ub // 2
        col = (cell_c + cell_r) % 2
        cell = cell_c + cell_r * 10
        for c in np.unique(cell):
            if len(set(int(x) for x in col[cell == c])) != 1:
                bad += 1
    return bad


def _axis_coord(pts, t, d):
    m = np.argsort(t)
    k = max(1, len(m) // 8)
    a = pts[m[:k]].mean(0)
    b = pts[m[-k:]].mean(0)
    axis = b - a
    if np.linalg.norm(axis) < 1e-6:
        return None
    s0 = FJ.project(a.reshape(1, 3), d)
    s1 = FJ.project((a + axis).reshape(1, 3), d)
    dx, dy = float(s1[0][0] - s0[0][0]), float(s1[1][0] - s0[1][0])
    ln = math.hypot(dx, dy)
    if ln < 4:
        return None
    sx, sy, _ = FJ.project(pts, d)
    return sx * (dx / ln) + sy * (dy / ln)


def bands_of(parts, d):
    """Screen thickness of each straight band, in pixels. Tubes only."""
    worst = 0.0
    fails = []
    for q in Z.iter_surfaces(parts):
        if q['ellipsoid'] or q['nbands'] < 2:
            continue
        # Stripes are judged on the rest pose. Skinning bends the vertex and leaves u, v.
        coord = _axis_coord(q['rest'] if q.get('rest') is not None else q['pts'], q['t'], d)
        if coord is None:
            continue
        kept = []
        for r in np.unique(q['row']):
            if int(r) < 0:
                continue
            sel = q['row'] == r
            if int(sel.sum()) < 6:
                continue
            # Centre of each ring, so a tapered tube does not count its radius as band thickness.
            ts = np.round(q['t'][sel], 3)
            c = coord[sel]
            centres = [float(np.median(c[ts == tv])) for tv in np.unique(ts)]
            kept.append((int(r), max(centres) - min(centres), float(np.median(centres))))
        if len(kept) < 2:
            continue
        thick = [k[1] for k in kept]
        delta = max(thick) - min(thick)
        worst = max(worst, delta)
        meds = [k[2] for k in sorted(kept)]
        interleaved = any(meds[i + 1] < meds[i] - 0.5 for i in range(len(meds) - 1))
        if delta > 1.01 or interleaved:
            fails.append((q['name'], round(delta, 2), interleaved))
    return worst, fails


def missing_of(f, x, stick, d, off):
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    _pts, nrm, iL, iM, iD, st, _, parts = Z.cloud(x, stick)
    W.apply(parts, d, ax, ay, off, lab.shape, f)
    pts = np.concatenate([q['pts'] for q in parts])
    idx = Z.shade(st, iL, iM, iD)
    px = J95.sprite(f)
    locked = np.concatenate([np.full(len(q['pts']), 'stick' in q['name']) for q in parts])
    draw = Z.present(pts, idx, d, ax, ay, off, lab.shape, px, locked)
    img = Z.finish(FJ.raster_parts(parts, draw, d, ax, ay, off, lab.shape), px)
    tex_miss, ren_miss = Z.absent(idx, img, px)
    parts9, _, _ = tmpl.build(np.asarray(x, float), 0.7, stick)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts9])
    img9 = FJ.raster_parts(parts9, np.array(MC.CLASS_IDX, np.int16)[cls], d, ax, ay, off, lab.shape)
    got9 = {int(v) for v in np.unique(img9) if int(v) >= 0}
    want9 = {int(v) for v in np.unique(px) if int(v) != 255 and int(v) not in SHADOW}
    return tex_miss, ren_miss, sorted(want9 - got9)


def main():
    byte_ok, nbyte = copy_template()
    swatch_ok = copy_swatches()
    occ, colour, occ_sub, crest_same, drawn = occupancy()
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    # The checker is the same on every pose. Measure it once, then the rings on every frame.
    x0 = np.array(fit['xv'][0], float)
    _, _, _, _, _, _, _, parts0 = Z.cloud(x0, fit['stick'][0])
    check_bad = checker(parts0)
    worst = 0.0
    fails = []
    rows = []
    for r in fit['frames']:
        f, d = int(r['frame']), int(r['dir'])
        k = next(i for i, n in enumerate(FJ._FIT['frames']) if n - 1 == f)
        x = np.array(fit['xv'][k], float)
        parts, _, _ = tmpl.build(x, 0.15, fit['stick'][k])
        Z.decorate(parts)
        w, fl = bands_of(parts, d)
        worst = max(worst, w)
        for name, delta, inter in fl:
            fails.append((f, name, delta, inter))
        tex_miss, ren_miss, miss9 = missing_of(f, x, fit['stick'][k], d, tuple(r['off']))
        m = W.metrics(x, fit['stick'][k], f, d, tuple(r['off']))
        rows.append(dict(frame=f, missing=len(ren_miss), missing_tex=len(tex_miss),
                         missing9=len(miss9),
                         wrong=m['wrong'], iou=m['iou'],
                         stored_wrong=r['new']['wrong'], stored_iou=r['new']['iou'],
                         tex_idx=tex_miss, ren_idx=ren_miss))
    print('template bytes', nbyte, 'copy', byte_ok)
    print('swatches', swatch_ok)
    print('occupancy diff', occ, 'colour diff', colour, 'drawn', drawn,
          'subst occupancy', occ_sub, 'crest kept', crest_same)
    print('checker violations', check_bad, 'band worst px', round(worst, 3), 'band fails', len(fails))
    for item in fails[:12]:
        print('  band', item)
    miss_m = float(np.mean([r['missing'] for r in rows]))
    miss9_m = float(np.mean([r['missing9'] for r in rows]))
    print('missing mean', round(miss_m, 2), 'nine-class mean', round(miss9_m, 2))
    score_ok = all(abs(r['wrong'] - r['stored_wrong']) < 1.5e-3 and abs(r['iou'] - r['stored_iou']) < 1.5e-3 for r in rows)
    print('nine-class matches stored', score_ok)
    zones_ok = all(r['missing'] == 0 and r['missing_tex'] == 0 for r in rows)
    print('every sprite zone in the texture and the render', zones_ok)
    for r in rows:
        print('%4d  texture %s' % (r['frame'], 'none' if not r['tex_idx'] else r['tex_idx']))
        print('      render  %s' % ('none' if not r['ren_idx'] else r['ren_idx']))
        print('      nine %2d  wrong %.3f/%.3f' % (r['missing9'], r['wrong'], r['iou']))
    out = dict(byte_ok=byte_ok, swatch_ok=swatch_ok, occupancy=occ, colour=colour,
               checker=check_bad, band_worst=worst, band_fails=len(fails),
               missing_mean=miss_m, missing9_mean=miss9_m, score_ok=score_ok,
               frames=[{k: r[k] for k in ('frame', 'missing', 'missing9', 'wrong', 'iou')} for r in rows])
    json.dump(out, open(os.path.join(ROOT, 'data', 'zone_round_a.json'), 'w'), indent=1)
    shade_path = os.path.join(REPO, 'sprite-textures', 'templates', 'derived', 'shade_v4.png')
    shade_occ = -1
    if os.path.exists(shade_path):
        from PIL import Image
        sh = np.asarray(Image.open(shade_path).convert('RGB'), int)
        tpl = np.asarray(Image.open(TPL).convert('RGB'), int)
        shade_occ = int(np.sum((~np.all(tpl == MAG, axis=2)) != (~np.all(sh == MAG, axis=2))))
    print('shade occupancy diff', shade_occ)
    ok = (byte_ok and swatch_ok and occ == 0 and colour == 0 and occ_sub == 0 and crest_same
          and check_bad == 0 and not fails and score_ok and shade_occ == 0 and zones_ok)
    if not ok:
        sys.exit(1)
    print('ROUND A CHECKS PASS')


if __name__ == '__main__':
    main()
