"""Fit every facing of a step with one shared pose. Yaw comes from the direction tag.

Celebrate, glide, fall-forward, fallback, the goalie stance and the skate cycle.
A shot and the goalie save cycle are not in this run. Grids are rows of directions,
model beside sprite, 95 PC, at most 1000 px wide.
"""
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), '3D-Player-Model-EXPERIMENTAL', 'scripts'))
import tmpl
import fit_joints95 as FJ
import joints95 as J95
import tags_final as TF
import warp95 as W
import zones95 as Z
import boundary95 as B
import overlay95 as OV
import model_compare95 as MC

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'docs', 'tilt', 'anim')
SHADOW = {82, 88, 99}
ANGLES = ('lean', 'Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2', 'Rb1', 'Lb1', 'Rc1', 'Lc1', 'sa1', 'sa2')
ARM_NAMES = ('Ra1', 'Ra2', 'Rf1', 'Rf2', 'La1', 'La2', 'Lf1', 'Lf2', 'sa1', 'sa2')


def facing(f, slot):
    """Human direction tag sets the yaw. The slot is only a fallback."""
    d = TF.direction('95PC', f)
    if d in J95.DIRS:
        return J95.DIRS.index(d)
    return int(slot)


def steps_of(spa):
    anims = json.load(open(os.path.join(ROOT, 'data', 'anims_95pc.json')))['anims']
    a = next(x for x in anims if x['name'] == spa)
    n = len(a['dirs']['0']['f'])
    out = []
    for s in range(n):
        frames = []
        for slot in range(8):
            f = int(a['dirs'][str(slot)]['f'][s])
            frames.append((f, facing(f, slot)))
        out.append(frames)
    return out


def _render(x, stick, f, d, off, goalie=False):
    parts, Jn, p = tmpl.build(np.asarray(x, float), 0.7, None if goalie else stick)
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    if goalie:
        Z.decorate(parts)
        tmpl.dress_goalie(parts)
        parts = [q for q in parts if 'stick' not in q['name']] + tmpl.goalie(Jn, p, 0.7)
    W.apply(parts, d, ax, ay, off, lab.shape, f)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    img = FJ.raster_parts(parts, cls, d, ax, ay, off, lab.shape)
    return img, lab, J95.sprite(f)


def shape_of(x, stick, f, d, off, goalie=False):
    img, _lab, px = _render(x, stick, f, d, off, goalie)
    dev, _n = B.matched((px != 255) & ~np.isin(px, list(SHADOW)), img >= 0)
    return 40.0 if dev is None else float(dev[0])


def cost_of(x, stick, f, d, off, goalie=False):
    """Shape, nine-class, and pixels that fall on transparent. One raster."""
    img, lab, px = _render(x, stick, f, d, off, goalie)
    dev, _n = B.matched((px != 255) & ~np.isin(px, list(SHADOW)), img >= 0)
    shape = 40.0 if dev is None else float(dev[0])
    m = FJ.metrics_of(img, lab)
    trans = int(((img >= 0) & (px == 255)).sum())
    return shape + 28.0 * float(m['wrong']) + 0.35 * trans


def _ok(x, base, arm_span, overhead=False):
    if not FJ.anatomy_ok(x):
        return False
    if overhead and not arms_overhead(x):
        return False
    for n in ANGLES:
        span = arm_span if n in ARM_NAMES else 40.0
        if abs(float(x[FJ.NI[n]] - base[FJ.NI[n]])) > span:
            return False
    return True


def raise_arms(x):
    """Both arms overhead. f1 is an absolute direction, so it stays near a1.

    A small f1 folds the forearm back down and the hand never clears the head.
    """
    z = np.array(x, float, copy=True)
    for sd, side in (('R', 8.0), ('L', -8.0)):
        z[FJ.NI[sd + 'a1']] = 165.0
        z[FJ.NI[sd + 'a2']] = side
        z[FJ.NI[sd + 'f1']] = 150.0
        z[FJ.NI[sd + 'f2']] = side
    z[FJ.NI['sa1']] = 100.0
    z[FJ.NI['sa2']] = 0.0
    return z


def arms_overhead(x):
    """Hands stay at least as high as the head. Celebrate does not fold them down."""
    Jn, _p = tmpl.joints(np.asarray(x, float))
    return all(float(Jn[sd + ' wrist'][1]) >= float(Jn['head'][1]) - 1.5 for sd in 'RL')


def descend(x0, frames, goalie=False, arm_span=80.0, overhead=False):
    """frames are (f, d, off, stick, w). One pose for every facing of the step.

    Arm angles may travel `arm_span` degrees from the seed, up to the 170° raise.
    """
    x = np.array(x0, float)
    base = np.array(x0, float)

    def loss(z):
        return sum(w * cost_of(z, st, f, d, off, goalie) for f, d, off, st, w in frames)

    cur = loss(x)
    for step in (28.0, 14.0, 7.0):
        for n in ANGLES:
            best, bx = cur, x
            for delta in (-step, step):
                trial = np.array(x, float)
                trial[FJ.NI[n]] = float(x[FJ.NI[n]] + delta)
                if n == 'lean':
                    trial[FJ.NI[n]] = min(80.0, max(-80.0, float(trial[FJ.NI[n]])))
                if not _ok(trial, base, arm_span, overhead):
                    continue
                L = loss(trial)
                if L < best - 0.15:
                    best, bx = L, trial
            x, cur = bx, best
    return x, cur / max(1, sum(w for *_, w in frames))


def start_from(frames, fit, goalie=False):
    if goalie:
        return np.array(fit.get('goalie_x') or fit['xv'][0], float)
    have = {int(r['frame']): i for i, r in enumerate(fit['frames'])}
    for f, _d in frames:
        if f in have:
            return np.array(fit['xv'][have[f]], float)
    return np.array(fit['xv'][0], float)


def fit_step(fit, frames, goalie=False, raise_arms_first=False):
    x0 = start_from(frames, fit, goalie)
    if raise_arms_first and not goalie:
        x0 = raise_arms(x0)
    packed = []
    for f, d in frames:
        st = None if goalie else FJ.solve_stick(x0, f, d)
        off, _ = FJ.seat_off(x0, f, d, st)
        w = 2.0 if f == 304 else 1.0
        # The stick follows the hands during the search. It is solved onto the sprite at the end.
        packed.append((f, d, off, None, w))
    x, mean = descend(x0, packed, goalie, arm_span=40.0 if raise_arms_first else 70.0,
                      overhead=raise_arms_first)
    scored = []
    for f, d, _off, _st, _w in packed:
        st = None if goalie else (FJ.solve_stick(x, f, d) or _st)
        off, _ = FJ.seat_off(x, f, d, st)
        scored.append(dict(frame=f, dir=int(d), off=[round(off[0], 2), round(off[1], 2)],
                           xv=x.tolist(), stick=st))
    have = {int(r['frame']): i for i, r in enumerate(fit['frames'])}
    for rec in scored:
        i = have.get(rec['frame'])
        if i is None or goalie:
            continue
        fit['xv'][i] = rec['xv']
        if rec['stick'] is not None:
            fit['stick'][i] = rec['stick']
        fit['frames'][i]['off'] = rec['off']
    if goalie:
        fit['goalie_x'] = x.tolist()
        fit['goalie_fitted'] = True
    return x, mean, scored


def report(scored, goalie=False):
    """Per direction: worst-zone p95/max and warp. Returns the rows."""
    rows = []
    for rec in scored:
        f, d = rec['frame'], rec['dir']
        off = tuple(rec['off'])
        x = np.array(rec['xv'], float)
        extra = None
        if goalie:
            _p, Jn, pp = tmpl.build(x, 0.7, None)
            extra = tmpl.goalie(Jn, pp, 0.7)
        measured, _img, _idx, info = OV.measure(f, x, rec['stick'], d, off, extra=extra, drop_stick=goalie)
        worst = OV._worst(measured)
        p95 = None if worst is None else float(worst[1][0])
        mx = None if worst is None else float(worst[1][1])
        name = '-' if worst is None else worst[0]
        print('  F%-4d %-2s  worst %s p95 %s max %s  warp %.1f' % (
            f, J95.DIRS[d], name,
            '-' if p95 is None else '%.1f' % p95,
            '-' if mx is None else '%.1f' % mx, info['warp']), flush=True)
        rows.append(dict(frame=f, dir=J95.DIRS[d], worst=name, p95=p95, mx=mx, warp=float(info['warp'])))
    return rows


def _rgb(idx, pal):
    rgb = np.empty(idx.shape + (3,), np.uint8)
    rgb[:] = (176, 176, 176)
    vis = idx >= 0 if idx.dtype != np.uint8 else idx != 255
    rgb[vis] = pal[np.clip(idx, 0, 255)[vis]]
    return rgb


def cell(x, stick, f, d, off, pal, scale, goalie=False):
    parts, Jn, p = tmpl.build(np.asarray(x, float), 0.6, None if goalie else stick)
    Z.decorate(parts)
    if goalie:
        tmpl.dress_goalie(parts)
        parts = [q for q in parts if 'stick' not in q['name']] + tmpl.goalie(Jn, p, 0.6)
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    W.apply(parts, d, ax, ay, off, lab.shape, f)
    pts = np.concatenate([q['pts'] for q in parts])
    draw = Z.present(pts, Z.shade(np.concatenate([q['step'] for q in parts]),
                                  np.concatenate([q['iL'] for q in parts]),
                                  np.concatenate([q['iM'] for q in parts]),
                                  np.concatenate([q['iD'] for q in parts])),
                     d, ax, ay, off, lab.shape, J95.sprite(f),
                     np.concatenate([np.full(len(q['pts']), 'stick' in q['name']) for q in parts]))
    img = Z.finish(FJ.raster_parts(parts, draw, d, ax, ay, off, lab.shape), J95.sprite(f))
    px = J95.sprite(f)
    model, sprite = _rgb(img, pal), _rgb(px, pal)
    mh = max(model.shape[0], sprite.shape[0])

    def pad(im):
        c = np.full((mh, im.shape[1], 3), 176, np.uint8)
        c[:im.shape[0]] = im
        return Image.fromarray(c).resize((c.shape[1] * scale, c.shape[0] * scale), Image.NEAREST)
    return pad(model), pad(sprite)


def grids(name, step_frames, pal, goalie=False, scale=4):
    """One picture per step. Rows are directions, model beside the sprite."""
    pics = []
    font, small = MC.font(22), MC.font(16)
    for si, scored in enumerate(step_frames):
        tiles = []
        for rec in scored:
            a, b = cell(np.array(rec['xv'], float), rec['stick'], rec['frame'], rec['dir'],
                        tuple(rec['off']), pal, scale, goalie)
            tiles.append((rec, a, b))
        gap, lab_w, head = 8, 36, 52
        row_h = max(t[1].height for t in tiles)
        width = lab_w + tiles[0][1].width + gap + tiles[0][2].width + 16
        scale_used = scale
        if width > 1000:
            scale_used = max(2, int(scale * 1000 / width))
            tiles = []
            for rec in scored:
                a, b = cell(np.array(rec['xv'], float), rec['stick'], rec['frame'], rec['dir'],
                            tuple(rec['off']), pal, scale_used, goalie)
                tiles.append((rec, a, b))
            row_h = max(t[1].height for t in tiles)
            width = lab_w + tiles[0][1].width + gap + tiles[0][2].width + 16
        im = Image.new('RGB', (min(1000, width), head + row_h * len(tiles)), (255, 255, 255))
        dr = ImageDraw.Draw(im)
        dr.text((8, 2), '95 PC   %s   step %d' % (name, si), font=font, fill=(0, 0, 80))
        mw, sw = tiles[0][1].width, tiles[0][2].width
        dr.text((lab_w + mw // 2 - 28, 26), 'model', font=small, fill=(0, 0, 0))
        dr.text((lab_w + mw + gap + sw // 2 - 28, 26), 'sprite', font=small, fill=(0, 0, 0))
        y = head
        for rec, a, b in tiles:
            dr.text((4, y + 4), J95.DIRS[rec['dir']], font=small, fill=(0, 0, 0))
            im.paste(a, (lab_w, y))
            im.paste(b, (lab_w + a.width + gap, y))
            y += row_h
        pics.append(im)
    stem = os.path.join(OUT, name)
    pics[0].save(stem + '.gif', save_all=True, append_images=pics[1:] or pics[:1],
                 duration=420, loop=0, disposal=2)
    pics[0].save(stem + '_dirs.png')
    print(stem + '.gif', pics[0].size, 'steps', len(pics), flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    pal = J95.palette()
    # Celebrate first, then the cycles that share frames with the 18, then skate.
    # A shot and the goalie save are left for a later run.
    jobs = [
        ('celebrate', 'PCSPA@3682', False),
        ('glide', 'PCSPA@1298', False),
        ('fallfwd', 'PCSPA@3330', False),
        ('fallback', 'PCSPA@3506', False),
        ('goalie', 'PCSPA@354', True),
        ('skate', 'PCSPA@1490', False),
    ]
    want = [a for a in sys.argv[1:] if not a.startswith('-')]
    if want:
        jobs = [j for j in jobs if j[0] in want]
    summary = []
    for name, spa, goalie in jobs:
        print('=== %s ===' % name, flush=True)
        all_rows = []
        step_scored = []
        for si, frames in enumerate(steps_of(spa)):
            _x, mean, scored = fit_step(fit, frames, goalie, raise_arms_first=(name == 'celebrate'))
            print(' step %d  mean shape %.2f  frames %s' % (si, mean, [f for f, _d in frames]), flush=True)
            rows = report(scored, goalie)
            all_rows.extend(rows)
            step_scored.append(scored)
            for rec in scored:
                rec.pop('stick', None)
        p95s = [r['p95'] for r in all_rows if r['p95'] is not None]
        warps = [r['warp'] for r in all_rows]
        print('MEAN %s  n %d  worst-p95 %.2f  warp %.2f' % (
            name, len(all_rows), float(np.mean(p95s)) if p95s else -1, float(np.mean(warps))), flush=True)
        summary.append(dict(name=name, n=len(all_rows),
                            p95=None if not p95s else round(float(np.mean(p95s)), 2),
                            warp=round(float(np.mean(warps)), 2)))
        # Sticks were dropped for the json. Rebuild them for the grid from the pose.
        for scored in step_scored:
            for rec in scored:
                if goalie:
                    rec['stick'] = None
                else:
                    rec['stick'] = FJ.solve_stick(np.array(rec['xv'], float), rec['frame'], rec['dir'])
        grids(name, step_scored, pal, goalie)
        fit[name + '_rows'] = all_rows
        fit[name + '_poses'] = [{k: rec[k] for k in ('frame', 'dir', 'off', 'xv')} for scored in step_scored for rec in scored]
        json.dump(fit, open(os.path.join(ROOT, 'data', 'fit_joints95.json'), 'w'), separators=(', ', ': '))
        open(os.path.join(ROOT, 'data', 'fit_joints95.json'), 'a').write('\n')
    print('SUMMARY', summary, flush=True)


if __name__ == '__main__':
    main()
