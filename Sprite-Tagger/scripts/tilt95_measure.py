#!/usr/bin/env python3
"""Measure 95 PC body pitch from colour-zone centroids. Reads pixels and tags. Writes nothing.

Screen tilt matches skater_skeleton.tilt: the angle of the lower end minus the upper end from
straight down the screen. 0 means the axis is vertical on the sprite. That is not the angle
to the ice. A player lying flat and pointing away from the camera is vertical on the sprite,
because the camera looks down the ice.

The ice angle comes from one pose seen in several facings (the SPA step). The camera is the
orthographic one in fit_joints95.project / tmpl (yaw 45 degrees per facing, pitch 25 degrees).
The same fit is repeated at 55 degrees, the pitch FINDINGS.md measured for the fall art when
it assumed the body was already flat. Side views decide flatness either way: a body in the
sagittal plane projects to a horizontal line from the side only when it is parallel to the ice.

Landmarks, all from joints95.body_masks (no upright cut):
  head    helmet, plus face pixels touching it; a goalie uses the mask
  neck    yoke pixels at the head end of the head-to-pants axis
  pelvis  pants pixels at that same head end (the waist), not the middle of the thighs
  feet    midpoint of the two skate centroids (blades included, as body_masks defines them)
Trunk axis is pelvis to neck. Body axis is feet to head. Shadow is palette indices 82, 88, 99.
"""
import os, sys, math
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, 'sprite-textures', 'skater_editor'))
import joints95 as J95
import tags_final as TF
import skater_skeleton as SK

DIRS = J95.DIRS
ASK = [0, 10, 25, 184, 289, 290, 304, 306, 369, 407, 419]
# one SPA step, eight facings. Frame lists are anims_95pc.json (0-based).
SETS = {
    'SPAglide step 0 (0, 10, 25)': [0, 5, 10, 15, 20, 25, 30, 35],
    'SPAcelebrate step 0 (184)': [184, 186, 188, 190, 192, 194, 196, 198],
    'SPAfallback step 1 (289)': [273, 277, 281, 285, 289, 293, 297, 301],
    'SPAfallback step 2 hold (290)': [274, 278, 282, 286, 290, 294, 298, 302],
    'SPAfallfwd step 0 (304)': [304, 308, 312, 316, 320, 324, 328, 332],
    'SPAfallfwd step 2 hold (306)': [306, 310, 314, 318, 322, 326, 330, 334],
    'SPAgglover step 0 (407, 419)': [407, 410, 413, 416, 419, 422, 425, 428],
}


def _cent(mask):
    if mask is None or not getattr(mask, 'any', lambda: False)() or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return (float(xs.mean()) + 0.5, float(ys.mean()) + 0.5), int(mask.sum())


def _end_toward(mask, origin, axis, frac):
    """Centroid of the `frac` of the mask nearest `origin` along `axis`."""
    if mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    p = np.stack([xs + 0.5, ys + 0.5], 1)
    t = (p - np.asarray(origin)) @ np.asarray(axis)
    cut = np.percentile(t, frac * 100.0)
    keep = p[t <= cut + 1e-6]
    if len(keep) < 2:
        keep = p
    return (float(keep[:, 0].mean()), float(keep[:, 1].mean())), int(len(keep))


def _screen_tilt(upper, lower):
    """Degrees from screen-vertical, same quantity as skater_skeleton.tilt.

    upper/lower are (x, y) with y down. 0 = lower end straight below the upper end.
    90 = horizontal. Above 90 = lower end is above the upper end.
    """
    dx = lower[0] - upper[0]
    dy = lower[1] - upper[1]
    ang = float(np.degrees(np.arctan2(abs(dx), dy)))
    length = float(math.hypot(dx, dy))
    check = SK.tilt({'neck': [upper[0], upper[1]], 'pelvis': [lower[0], lower[1]]})
    return ang, length, check


def _head_mask(M, klass):
    if klass == 'goalie' and M['mask'].any():
        return M['mask'], 'mask'
    helmet = M['helmet']
    face = M['face']
    if helmet.any():
        if face.any():
            near = face & ndi.binary_dilation(helmet, iterations=3)
            if near.any():
                return helmet | near, 'helmet+face'
        return helmet, 'helmet'
    if face.any():
        return face, 'face-only'
    return None, 'none'


def measure(f):
    f = int(f)
    klass = TF.klass('95PC', f) or ''
    M = J95.body_masks(f)
    px = M['px']
    hm, how = _head_mask(M, klass)
    head = _cent(hm)
    yoke = _cent(M['yoke'])
    pants = _cent(M['pants'])
    pad = _cent(M['pad'])
    sk = {}
    for s in 'RL':
        c = _cent(M['skates'][s])
        if c:
            sk[s] = c
    if len(sk) == 2:
        feet = (((sk['R'][0][0] + sk['L'][0][0]) / 2, (sk['R'][0][1] + sk['L'][0][1]) / 2),
                sk['R'][1] + sk['L'][1])
        feet_how = 'both-skates'
    elif len(sk) == 1:
        feet = next(iter(sk.values()))
        feet_how = 'one-skate-' + next(iter(sk))
    else:
        feet = None
        feet_how = 'none'
    shadow = (px == 82) | (px == 88) | (px == 99)
    sh = _cent(shadow)
    # rough axis head -> pants (or pads, or feet) so the waist is the pants end nearer the head
    far = pants or pad or feet
    neck = pelvis = None
    if head and far:
        axis = np.array([far[0][0] - head[0][0], far[0][1] - head[0][1]], float)
        n = np.hypot(*axis)
        if n > 1:
            axis /= n
            neck = _end_toward(M['yoke'], head[0], axis, 0.40) if M['yoke'].any() else None
            pelvis = _end_toward(M['pants'], head[0], axis, 0.25) if M['pants'].any() else None
            if pelvis is None and M['pad'].any():
                pelvis = _end_toward(M['pad'], head[0], axis, 0.25)
                pelvis = (pelvis[0], pelvis[1]) if pelvis else None
                pelv_how = 'pad-waist'
            else:
                pelv_how = 'pants-waist' if pelvis else 'none'
        else:
            pelv_how = 'degenerate'
    else:
        pelv_how = 'none'
    if neck is None and yoke:
        neck = yoke
    trunk = body = None
    if neck and pelvis:
        trunk = _screen_tilt(neck[0], pelvis[0])
    if head and feet:
        body = _screen_tilt(head[0], feet[0])
    body_px = M['helmet'] | M['face'] | M['mask'] | M['yoke'] | M['jersey'] | M['waist'] | M['pants'] | M['sock'] | M['pad']
    for s in 'RL':
        body_px |= M['skates'][s] | M['gloves'][s]
    near_sh = int((body_px & ndi.binary_dilation(shadow, iterations=1)).sum()) if shadow.any() else 0
    n_body = int(body_px.sum())
    # solver output, for the comparison only. It applies the upright cuts.
    rec = J95.joints_of(f)
    solver = None
    if rec and rec['joints']:
        J = rec['joints']
        if 'neck' in J and ('hip_R' in J or 'hip_L' in J):
            hips = [J[k] for k in ('hip_R', 'hip_L') if k in J]
            hip = (sum(h['x'] for h in hips) / len(hips), sum(h['y'] for h in hips) / len(hips))
            solver = _screen_tilt((J['neck']['x'], J['neck']['y']), hip)
    return dict(frame=f, direction=TF.direction('95PC', f), orientation=TF.orientation('95PC', f),
                klass=klass,
                human={k: TF.is_final('95PC', f, k) for k in ('direction', 'orientation', 'class')},
                head=head, head_how=how, yoke=yoke, pants=pants, pad=pad, neck=neck, pelvis=pelvis,
                pelv_how=pelv_how, feet=feet, feet_how=feet_how, skates=sk, shadow=sh,
                trunk=trunk, body=body, solver=solver,
                shadow_touch=near_sh / max(1, n_body), n_body=n_body, n_shadow=int(shadow.sum()),
                shape=tuple(px.shape))


def _vec_toward_head(upper, lower):
    """Screen vector from the lower landmark to the upper one (toward the head)."""
    return (upper[0] - lower[0], upper[1] - lower[1])


def _project(x, y, z, d, phi):
    th = math.radians(45 * d)
    c, s = math.cos(th), math.sin(th)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    sx = x * c + z * s
    w = -x * s + z * c
    sy = -(y * cp + w * sp)
    return sx, sy


def fit_ice(obs, phi):
    """obs: (facing index, sx, sy) of the toward-head vector. Returns pitch from upright.

    Body frame of tmpl: x right, y up, z forward. Facing 0 (N) points +z up the screen.
    Pitch 0 is upright. Pitch 90 lies along +z (face down). Azimuth 180 lies along -z (face up).
    """
    if len(obs) < 2:
        return None
    best = None
    O = np.array([(sx, sy) for _, sx, sy in obs], float).ravel()
    for a in range(0, 181):
        ar = math.radians(a)
        for b in range(-180, 181, 2):
            br = math.radians(b)
            ux, uy, uz = math.sin(ar) * math.sin(br), math.cos(ar), math.sin(ar) * math.cos(br)
            P = np.array([_project(ux, uy, uz, d, phi) for d, _, _ in obs], float).ravel()
            den = float(P @ P)
            if den < 1e-9:
                continue
            L = float(P @ O) / den
            if L <= 0:
                continue
            err = O - L * P
            sse = float(err @ err)
            if best is None or sse < best['sse']:
                best = dict(sse=sse, pitch=a, azimuth=b, length=L,
                            rmse=math.sqrt(sse / len(obs)))
    return best


def _fmt_pt(p):
    if not p:
        return '-'
    return '(%5.1f,%5.1f) n=%d' % (p[0][0], p[0][1], p[1])


def _fmt_ang(a):
    if not a:
        return '   -  '
    return '%5.1f' % a[0]


def report_frames(rows):
    print('frame dir orient class human(d/o/c)  trunk  body  solver  |body|  pelv        feet         shadow_touch  head')
    for r in rows:
        h = r['human']
        print('%5d %-3s %-11s %-6s %s%s%s   %s  %s  %s   %5s  %-11s %-12s %5.2f  %s' % (
            r['frame'], r['direction'] or '?', (r['orientation'] or '?'), r['klass'] or '?',
            'H' if h['direction'] else 'a', 'H' if h['orientation'] else 'a', 'H' if h['class'] else 'a',
            _fmt_ang(r['trunk']), _fmt_ang(r['body']), _fmt_ang(r['solver']),
            ('%5.1f' % r['body'][1]) if r['body'] else '    -',
            r['pelv_how'], r['feet_how'], r['shadow_touch'], r['head_how']))


def report_set(name, frames, rows):
    by = {r['frame']: r for r in rows}
    print('\n== %s' % name)
    obs_b, obs_t = [], []
    print('  dir frame orient        trunk body |body| |trunk|  body vec (toward head)   trunk vec')
    for i, f in enumerate(frames):
        r = by[f]
        bvec = tvec = None
        if r['head'] and r['feet']:
            bvec = _vec_toward_head(r['head'][0], r['feet'][0])
            obs_b.append((i, bvec[0], bvec[1]))
        if r['neck'] and r['pelvis']:
            tvec = _vec_toward_head(r['neck'][0], r['pelvis'][0])
            obs_t.append((i, tvec[0], tvec[1]))
        print('  %-2s %5d %-11s %s %s %6s %6s   %-22s %s' % (
            DIRS[i], f, r['orientation'] or '?',
            _fmt_ang(r['trunk']), _fmt_ang(r['body']),
            ('%6.1f' % r['body'][1]) if r['body'] else '     -',
            ('%6.1f' % r['trunk'][1]) if r['trunk'] else '     -',
            ('(%6.1f,%6.1f)' % bvec) if bvec else '-',
            ('(%6.1f,%6.1f)' % tvec) if tvec else '-'))
        slot = TF.direction('95PC', f)
        if slot != DIRS[i]:
            print('    tag direction %s differs from the SPA slot %s' % (slot, DIRS[i]))
    for label, obs in (('body feet->head', obs_b), ('trunk pelvis->neck', obs_t)):
        for phi in (25, 55):
            fit = fit_ice(obs, phi)
            if not fit:
                print('  %s  phi %d  not enough views' % (label, phi))
                continue
            elev = 90 - fit['pitch']
            print('  %s  phi %2d  pitch %3d deg from upright (%d deg from the ice plane)  azimuth %d  L %.1f px  rmse %.2f' % (
                label, phi, fit['pitch'], elev, fit['azimuth'], fit['length'], fit['rmse']))


def side_views(rows):
    """Screen angle on the pure side facings. Flat in the sagittal plane is 90 here at any camera pitch."""
    print('\nside views (E and W). screen angle 0 = vertical on the sprite, 90 = horizontal')
    by = {r['frame']: r for r in rows}
    pairs = [('glide', 10, 30), ('celebrate', 188, 196), ('fallback step1', 281, 297),
             ('fallback hold', 282, 298), ('fallfwd step0', 312, 328), ('fallfwd hold', 314, 330),
             ('goalie', 413, 425)]
    for name, e, w in pairs:
        re, rw = by[e], by[w]
        print('  %-16s E %3d trunk %s body %s (%s)   W %3d trunk %s body %s (%s)' % (
            name, e, _fmt_ang(re['trunk']), _fmt_ang(re['body']), re['orientation'] or '?',
            w, _fmt_ang(rw['trunk']), _fmt_ang(rw['body']), rw['orientation'] or '?'))


def _skate_ok(box, shape):
    """A skate box taller than half the sprite and much taller than it is wide is a bad mask
    (frame 322's left skate is a 1 px strip from the top of the sprite to the hands)."""
    if box is None:
        return False
    x0, y0, x1, y1, n = box
    h, w = shape
    bh, bw = y1 - y0 + 1, x1 - x0 + 1
    if bh > 0.45 * h and bh > 2.5 * bw:
        return False
    return n >= 4


def _box(mask):
    if mask is None or not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), int(mask.sum()))


def side_pitch(gamma, phi):
    """Ice pitch (degrees from upright) from a side-view screen angle.

    gamma is skater_skeleton.tilt of a sagittal axis seen from E or W.
    alpha = atan(tan(gamma) * cos(phi)). gamma of 0 or 90 does not depend on phi.
    """
    g = math.radians(min(89.9, max(0.1, gamma)))
    return math.degrees(math.atan(math.tan(g) * math.cos(math.radians(phi))))


def stored_lean():
    """lean in the template is degrees of the spine from upright, in the sagittal plane."""
    import json
    fit = json.load(open(os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'nhl95pc', 'v5_mesh', 'fit6r.json')))
    new = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    # tmpl.NAMES: lean is the third pose number
    sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))
    import tmpl
    li = tmpl.NAMES.index('lean')
    print('\nstored template lean (0 = upright, +90 = face-down on the ice). STEP allows old lean + [-25, +35]')
    print('frame dir  old_lean  new_lean  tag')
    for k, n1 in enumerate(fit['frames']):
        f0 = n1 - 1
        if f0 not in ASK and f0 not in (5, 15, 20, 30, 35, 288, 305, 312, 328):
            continue
        old = fit['xv'][k][li]
        nw = new['xv'][k][li]
        tag = next(r['tag'] for r in new['frames'] if r['frame'] == f0)
        print('%5d %d   %7.1f  %8.1f  %s' % (f0, fit['dirs'][k], old, nw, tag))


def _reliable_body(r):
    """Feet-to-head vector, or None when a skate mask is the tall strip seen on end-on lies."""
    if not (r['head'] and r['feet'] and r['body']):
        return None
    M = J95.body_masks(r['frame'])
    ok = [s for s in 'RL' if _skate_ok(_box(M['skates'][s]), r['shape'])]
    if len(ok) == 0:
        return None
    if len(ok) == 2 and r['feet_how'] == 'both-skates':
        return _vec_toward_head(r['head'][0], r['feet'][0]), r['body']
    # one usable skate: rebuild the vector from that skate only
    c = _cent(M['skates'][ok[0]])
    if not c:
        return None
    ang = _screen_tilt(r['head'][0], c[0])
    return _vec_toward_head(r['head'][0], c[0]), ang


def answer(rows):
    """The numbers the plan cites. Side views carry the ice angle; end-on views do not."""
    by = {r['frame']: r for r in rows}
    print('\n==== answer: side-view ice pitch ====')
    print('screen gamma is degrees from upright ON THE SPRITE (0 vertical, 90 horizontal).')
    print('ice alpha is degrees from upright IN THE WORLD at a camera pitch. 90-alpha is degrees above the ice.')
    pairs = [
        ('glide (0/10/25)', 10, 30),
        ('celebrate (184)', 188, 196),
        ('fallback step1 (289)', 281, 297),
        ('fallback hold (290)', 282, 298),
        ('fallfwd step0 (304)', 312, 328),
        ('fallfwd hold (306)', 314, 330),
        ('goalie (407/419)', 413, 425),
    ]
    for name, e, w in pairs:
        print('-- %s' % name)
        for f in (e, w):
            r = by[f]
            rel = _reliable_body(r)
            M = J95.body_masks(f)
            flags = []
            for s in 'RL':
                b = _box(M['skates'][s])
                if b and not _skate_ok(b, r['shape']):
                    flags.append('bad skate_' + s)
            gbody = rel[1][0] if rel else None
            gtrunk = r['trunk'][0] if r['trunk'] and r['trunk'][1] >= 4 else None
            short = '' if r['trunk'] and r['trunk'][1] >= 4 else '  trunk < 4 px, ignored'
            print('  %3d %-2s gamma trunk %s body %s  %s%s' % (
                f, r['direction'], _fmt_ang(r['trunk']) if gtrunk is not None else '   -  ',
                ('%5.1f' % gbody) if gbody is not None else '    -',
                ','.join(flags) or 'skates ok', short))
            for phi in (25, 55):
                bt = ('trunk %4.0f' % side_pitch(gtrunk, phi)) if gtrunk is not None else 'trunk   -'
                bb = ('body %4.0f' % side_pitch(gbody, phi)) if gbody is not None else 'body   -'
                print('    phi %2d  ice-from-upright  %s   %s' % (phi, bt, bb))
    # 306 length ratio: flat body foreshortens by sin(phi) on the N view
    n, e = by[306], by[314]
    if n['body'] and e['body']:
        ratio = n['body'][1] / e['body'][1]
        phi = math.degrees(math.asin(min(1.0, ratio)))
        print('306 N body length %.1f / E body length %.1f = %.2f. A flat body (alpha 90) foreshortens by sin(phi), so phi = %.0f deg.' % (
            n['body'][1], e['body'][1], ratio, phi))
        # head-center bias: bottom row of the helmet against the skate midpoint, E view only
        M = J95.body_masks(314)
        ys, xs = np.nonzero(M['helmet'])
        bot = ys.max()
        band = ys == bot
        chin = (float(xs[band].mean()) + 0.5, float(bot) + 0.5)
        feet = e['feet'][0]
        dx, dy = chin[0] - feet[0], chin[1] - feet[1]
        # tilt of feet -> chin, y down: lower is feet, upper is chin
        gamma = float(np.degrees(np.arctan2(abs(feet[0] - chin[0]), feet[1] - chin[1])))
        print('314 helmet-bottom (%.1f,%.1f) to skate midpoint (%.1f,%.1f): screen gamma %.1f (head center was %.1f).' % (
            chin[0], chin[1], feet[0], feet[1], gamma, e['body'][0]))


def main():
    need = set(ASK)
    for fs in SETS.values():
        need.update(fs)
    rows = [measure(f) for f in sorted(need)]
    by = {r['frame']: r for r in rows}
    print('asked frames')
    report_frames([by[f] for f in ASK])
    for name, fs in SETS.items():
        report_set(name, fs, rows)
    side_views(rows)
    stored_lean()
    print('\ntilt() check (centroid trunk vs skater_skeleton.tilt, degrees)')
    for f in ASK:
        r = by[f]
        if not r['trunk']:
            print(f, 'no trunk')
            continue
        print('%5d  measure %5.2f  tilt() %5.2f' % (f, r['trunk'][0], r['trunk'][2]))
    answer(rows)


if __name__ == '__main__':
    main()
