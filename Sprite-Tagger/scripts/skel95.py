"""Average bone lengths, and one skeleton per fitted frame and direction.

Each per-frame skeleton uses the average lengths and that frame's angles.
The sheet draws the Celebrate skeleton on the sprite. Direction tags set the yaw.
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

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'docs', 'tilt', 'anim')
LENGTHS = ('Lt', 'Lua', 'Lfa', 'Lth', 'Lsh', 'hy', 'hz', 'ws', 'wh', 'rh')
BONES = (
    ('pelvis', 'neck'), ('neck', 'head'), ('neck', 'sternum'),
    ('sternum', 'R shoulder'), ('R shoulder', 'R elbow'), ('R elbow', 'R wrist'), ('R wrist', 'R glove'),
    ('sternum', 'L shoulder'), ('L shoulder', 'L elbow'), ('L elbow', 'L wrist'), ('L wrist', 'L glove'),
    ('pelvis', 'R hip'), ('R hip', 'R knee'), ('R knee', 'R ankle'),
    ('pelvis', 'L hip'), ('L hip', 'L knee'), ('L knee', 'L ankle'),
)
# Colour-zone names (colour_zone_map.json) plus the tagger's part class.
# Index 0 is shared by skates, gloves and tape, so it is not a name match.
PARTS = {
    'glove': ('glove', 'catching', 'blocker'),
    'foot': ('skate', 'blade'),
    'sleeve': ('arm', 'forearm', 'sleeve'),
    'torso': ('jersey', 'waist', 'yoke', 'crest'),
    'pants': ('pant',),
    'head': ('helmet', 'gmask', 'mask'),
}
CLASS_OF = {'glove': 4, 'foot': 7, 'sleeve': 3, 'torso': 2, 'pants': 5, 'head': 0}
# Tagger class ids a joint may sit on. Colour zones break the ties the names share.
ACCEPT = {
    'head': (0,), 'neck': (0, 2), 'sternum': (2,),
    'R shoulder': (2, 3), 'L shoulder': (2, 3),
    'R elbow': (3,), 'L elbow': (3,),
    'R wrist': (3, 4), 'L wrist': (3, 4),
    'R glove': (4,), 'L glove': (4,),
    'pelvis': (5, 2), 'R hip': (5,), 'L hip': (5,),
    'R knee': (5,), 'L knee': (5,),
    'R ankle': (7, 6), 'L ankle': (7, 6),
}
ZONE_OF = {
    'head': 'head', 'neck': 'head', 'sternum': 'torso',
    'R shoulder': 'torso', 'L shoulder': 'torso',
    'R elbow': 'sleeve', 'L elbow': 'sleeve',
    'R wrist': 'sleeve', 'L wrist': 'sleeve',
    'R glove': 'glove', 'L glove': 'glove',
    'pelvis': 'pants', 'R hip': 'pants', 'L hip': 'pants',
    'R knee': 'pants', 'L knee': 'pants',
    'R ankle': 'foot', 'L ankle': 'foot',
}


def _names():
    zone = json.load(open(os.path.join(ROOT, 'data', 'colour_zone_map.json')))
    return zone['names']['95PC']


def _zone_indices(names):
    out = {}
    for part, words in PARTS.items():
        hit = set()
        for key, label in names.items():
            if int(key) == 0:
                continue
            low = label.lower()
            if any(w in low for w in words):
                hit.add(int(key))
        out[part] = hit
    return out


def average_of(poses):
    cols = []
    ni = {n: i for i, n in enumerate(tmpl.NAMES)}
    for x in poses:
        cols.append([float(x[ni[n]]) for n in LENGTHS])
    med = np.median(np.asarray(cols, float), 0)
    return {n: round(float(v), 3) for n, v in zip(LENGTHS, med)}


def with_lengths(x, lengths):
    z = np.array(x, float, copy=True)
    ni = {n: i for i, n in enumerate(tmpl.NAMES)}
    for n, v in lengths.items():
        z[ni[n]] = float(v)
    return z


def joints_of(x):
    J, _p = tmpl.joints(np.asarray(x, float))
    return {k: [round(float(v), 3) for v in J[k]] for k in (
        'pelvis', 'neck', 'head', 'sternum',
        'R shoulder', 'R elbow', 'R wrist', 'R glove',
        'L shoulder', 'L elbow', 'L wrist', 'L glove',
        'R hip', 'R knee', 'R ankle', 'L hip', 'L knee', 'L ankle')}


def project_joints(J, f, d, off):
    ax, ay = FJ._OR[str(int(f))]
    names = list(J)
    pts = np.asarray([J[n] for n in names], float)
    sx, sy, _ = FJ.project(pts, d)
    return {n: [round(float(sx[i] + ax + off[0]), 2), round(float(sy[i] + ay + off[1]), 2)]
            for i, n in enumerate(names)}


def _hit(px, lab, x, y, name, zones):
    """3 on the part, 2 on the colour zone, 1 on the sprite, 0 on transparent."""
    h, w = px.shape
    xi, yi = int(round(x)), int(round(y))
    if not (0 <= yi < h and 0 <= xi < w) or int(px[yi, xi]) == 255:
        return 0
    if lab is not None and int(lab[yi, xi]) in ACCEPT.get(name, ()):
        return 3
    part = ZONE_OF.get(name)
    if part and int(px[yi, xi]) in zones.get(part, ()):
        return 2
    return 1


def _segment_clear(px, ax, ay, bx, by):
    import math as _math
    n = max(2, int(_math.hypot(bx - ax, by - ay)) + 1)
    h, w = px.shape
    bad = 0
    for i in range(n + 1):
        t = i / n
        xi = int(round(ax + (bx - ax) * t))
        yi = int(round(ay + (by - ay) * t))
        if not (0 <= yi < h and 0 <= xi < w) or int(px[yi, xi]) == 255:
            bad += 1
    return bad


def seat(J, f, d, off, zones):
    """Shorten each bone, from the root out, until it sits on the sprite.

    The direction stays the posed one. The length stays a fraction of the
    average-length bone, so the frame still derives from the average skeleton.
    """
    import math as _math
    px = J95.sprite(f)
    lab = FJ.labels(f)
    parent = {b: a for a, b in BONES}
    out = {k: list(v) for k, v in J.items()}
    scales = {}
    # Roots have no bone to shorten. Slide them onto the sprite, depth unchanged.
    jinv = W._inv(d)
    for name in [n for n in out if n not in parent]:
        flat = project_joints(out, f, d, off)
        if _hit(px, lab, flat[name][0], flat[name][1], name, zones) >= 2:
            continue
        cx, cy = flat[name]
        best = None
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                score = _hit(px, lab, cx + dx, cy + dy, name, zones)
                if score < 1:
                    continue
                dist = dx * dx + dy * dy
                rank = (score, -dist)
                if best is None or rank > best[0]:
                    best = (rank, dx, dy)
        if best is None:
            continue
        delta = jinv @ np.array([float(best[1]), float(best[2]), 0.0])
        out[name] = [round(float(v), 3) for v in (np.asarray(out[name], float) + delta)]
    order = []
    seen = set()

    def walk(name):
        if name in seen:
            return
        seen.add(name)
        p = parent.get(name)
        if p is not None:
            walk(p)
        order.append(name)

    for name in J:
        walk(name)
    for name in order:
        p = parent.get(name)
        if p is None:
            scales[name] = 1.0
            continue
        a = np.asarray(out[p], float)
        b = np.asarray(J[name], float)
        delta = b - a
        best = None
        for step in range(21):
            s = 1.0 - step * 0.03
            if s < 0.40:
                break
            child = a + delta * s
            trial = dict(out)
            trial[name] = child.tolist()
            flat = project_joints(trial, f, d, off)
            score = _hit(px, lab, flat[name][0], flat[name][1], name, zones)
            pa = flat[p]
            cross = _segment_clear(px, pa[0], pa[1], flat[name][0], flat[name][1])
            # A bone on transparent loses to any shorter bone that stays on the sprite.
            # Among those, the one on its own part wins, and the longer one.
            rank = (cross == 0, score, -cross, s)
            if best is None or rank > best[0]:
                best = (rank, s, child)
            if cross == 0 and score >= 2:
                break
        scales[name] = round(float(best[1]), 3)
        out[name] = [round(float(v), 3) for v in best[2]]
    return out, scales


def skeleton_transparent(flat, px):
    """Bone pixels that land on palette 255. Target is 0."""
    import math as _math
    h, w = px.shape
    bad = 0
    seen = set()
    for a, b in BONES:
        ax, ay = flat[a]
        bx, by = flat[b]
        n = max(1, int(_math.hypot(bx - ax, by - ay)) + 1)
        for i in range(n + 1):
            t = i / n
            xi = int(round(ax + (bx - ax) * t))
            yi = int(round(ay + (by - ay) * t))
            key = (xi, yi)
            if key in seen:
                continue
            seen.add(key)
            if not (0 <= yi < h and 0 <= xi < w) or int(px[yi, xi]) == 255:
                bad += 1
    return bad


def coverage(x, stick, f, d, off, zones, goalie=False):
    """Model pixels on transparent, and how much of each part lands on its zone."""
    lab = FJ.labels(f)
    ax, ay = FJ._OR[str(int(f))]
    parts, Jn, p = tmpl.build(np.asarray(x, float), 0.7, None if goalie else stick)
    if goalie:
        Z.decorate(parts)
        tmpl.dress_goalie(parts)
        parts = [q for q in parts if 'stick' not in q['name']] + tmpl.goalie(Jn, p, 0.7)
    W.apply(parts, d, ax, ay, off, lab.shape, f)
    cls = np.concatenate([np.asarray(q['cls']).ravel() for q in parts])
    img = FJ.raster_parts(parts, cls, d, ax, ay, off, lab.shape)
    px = J95.sprite(f)
    model = img >= 0
    trans = int((model & (px == 255)).sum())
    overlap = {}
    for part, idxs in zones.items():
        zone = np.isin(px, list(idxs)) | (lab == CLASS_OF[part])
        got = model & (img == CLASS_OF[part])
        if int(got.sum()) == 0 and int(zone.sum()) == 0:
            continue
        on = int((got & zone).sum())
        overlap[part] = dict(on_zone=on, model=int(got.sum()), zone=int(zone.sum()))
    return trans, overlap


def collect(fit):
    """Every stored pose: the 18 frames, plus any per-direction poses the fit saved."""
    rows = []
    seen = set()
    for i, r in enumerate(fit['frames']):
        f = int(r['frame'])
        rows.append(dict(frame=f, dir=int(r['dir']), off=tuple(r['off']),
                         xv=np.array(fit['xv'][i], float),
                         stick=fit['stick'][i], goalie=False, anim='fitted'))
        seen.add(f)
    for name in ('celebrate', 'glide', 'fallfwd', 'fallback', 'skate', 'goalie'):
        for rec in fit.get(name + '_poses') or []:
            f = int(rec['frame'])
            if f in seen and name != 'celebrate':
                continue
            rows.append(dict(frame=f, dir=int(rec['dir']), off=tuple(rec['off']),
                             xv=np.array(rec['xv'], float), stick=None,
                             goalie=(name == 'goalie'), anim=name))
    gx = fit.get('goalie_x')
    if gx is not None:
        for f, d in FJ._anim_views('PCSPA@354', 0):
            rows.append(dict(frame=int(f), dir=int(d), off=None,
                             xv=np.array(gx, float), stick=None, goalie=True, anim='goalie'))
    return rows


def build():
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    poses = [np.array(x, float) for x in fit['xv']]
    for name in ('celebrate', 'glide'):
        for rec in fit.get(name + '_poses') or []:
            poses.append(np.array(rec['xv'], float))
    lengths = average_of(poses)
    zones = _zone_indices(_names())
    frames = []
    celebrate = []
    for rec in collect(fit):
        x = rec['xv']
        derived = with_lengths(x, lengths)
        J = joints_of(derived)
        f, d = rec['frame'], rec['dir']
        off = rec['off']
        if off is None:
            off, _ = FJ.seat_off(x, f, d, None)
        J, scales = seat(J, f, d, off, zones)
        flat = project_joints(J, f, d, off)
        stick = rec['stick']
        if stick is None and not rec['goalie']:
            stick = FJ.solve_stick(x, f, d)
        trans, overlap = coverage(x, stick, f, d, off, zones, rec['goalie'])
        px = J95.sprite(f)
        bone_trans = skeleton_transparent(flat, px)
        lab = FJ.labels(f)
        on_part = 0
        for name, (jx, jy) in flat.items():
            if _hit(px, lab, jx, jy, name, zones) >= 2:
                on_part += 1
        row = dict(frame=f, dir=d, facing=J95.DIRS[d], anim=rec['anim'],
                   transparent=trans, skeleton_transparent=bone_trans,
                   joints_on_part=on_part, joints=len(flat),
                   bone_scale=scales, overlap=overlap,
                   joints3d=J, joints2d=flat)
        frames.append(row)
        if rec['anim'] == 'celebrate':
            celebrate.append((rec, J, off))
    # One row per frame. A frame fitted twice keeps the later pose (Celebrate step 2).
    by = {}
    for row in frames:
        by[(row['frame'], row['dir'])] = row
    frames = list(by.values())
    out = dict(average=lengths, bones=[list(b) for b in BONES],
               note='Per-frame joints start from the average lengths and that frame\'s angles. '
                    'bone_scale shortens a bone along that direction until the bone sits on the sprite '
                    'and on its colour zone or tagger part. '
                    'transparent is rendered model pixels on palette 255 (target 0). '
                    'skeleton_transparent is bone pixels on palette 255 (target 0). '
                    'overlap counts model part pixels that land on the colour zone or the tagger part.',
               frames=frames)
    path = os.path.join(ROOT, 'data', 'skeletons_95pc.json')
    json.dump(out, open(path, 'w'))
    open(path, 'a').write('\n')
    sheet(celebrate, fit)
    n = len(frames)
    trans = [r['transparent'] for r in frames]
    bone = [r['skeleton_transparent'] for r in frames]
    on = sum(r['joints_on_part'] for r in frames)
    joints = sum(r['joints'] for r in frames)
    print('skeletons', n,
          'mesh transparent mean %.1f max %d zeros %d' % (
              float(np.mean(trans)) if trans else -1, max(trans) if trans else -1,
              sum(1 for t in trans if t == 0)),
          'skeleton transparent mean %.1f max %d zeros %d' % (
              float(np.mean(bone)) if bone else -1, max(bone) if bone else -1,
              sum(1 for t in bone if t == 0)),
          'joints on part %d/%d' % (on, joints))
    return out


def sheet(celebrate, fit):
    """Celebrate, all directions: the skeleton drawn on the sprite."""
    if not celebrate:
        # Fall back to the 18-frame pose of 184 repeated across the step's facings.
        return
    pal = J95.palette()
    pics = []
    font, small = _font(22), _font(16)
    groups = [celebrate[i:i + 8] for i in range(0, len(celebrate), 8)]
    for si, group in enumerate(groups):
        if not group:
            continue
        tiles = []
        for rec, J, off in group:
            f, d = int(rec['frame']), int(rec['dir'])
            px = J95.sprite(f)
            rgb = np.full(px.shape + (3,), 176, np.uint8)
            vis = px != 255
            rgb[vis] = pal[px[vis]]
            im = Image.fromarray(rgb).resize((px.shape[1] * 4, px.shape[0] * 4), Image.NEAREST)
            drw = ImageDraw.Draw(im)
            flat = project_joints(J, f, d, off)
            def pt(name):
                x, y = flat[name]
                return x * 4, y * 4
            for a, b in BONES:
                drw.line([pt(a), pt(b)], fill=(0, 90, 200), width=2)
            for name in flat:
                x, y = pt(name)
                drw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(230, 159, 0))
            tiles.append((d, im))
        lab_w, head, gap = 36, 28, 6
        row_h = max(t[1].height for t in tiles) + 4
        width = lab_w + tiles[0][1].width + 16
        canvas = Image.new('RGB', (min(1000, width), head + row_h * len(tiles)), (255, 255, 255))
        dr = ImageDraw.Draw(canvas)
        dr.text((8, 2), '95 PC   celebrate skeleton   step %d' % si, font=font, fill=(0, 0, 80))
        y = head
        for d, im in tiles:
            dr.text((4, y + 4), J95.DIRS[d], font=small, fill=(0, 0, 0))
            canvas.paste(im, (lab_w, y))
            y += row_h
        pics.append(canvas)
    if not pics:
        return
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, 'celebrate_skel')
    pics[0].save(stem + '.gif', save_all=True, append_images=pics[1:] or pics[:1], duration=420, loop=0, disposal=2)
    width = max(p.width for p in pics)
    height = sum(p.height for p in pics)
    sheet_im = Image.new('RGB', (width, height), (255, 255, 255))
    y = 0
    for p in pics:
        sheet_im.paste(p, (0, y))
        y += p.height
    sheet_im.save(stem + '.png')
    print(stem + '.png', sheet_im.size, 'steps', len(pics))


def _font(size):
    import model_compare95 as MC
    return MC.font(size)


if __name__ == '__main__':
    build()
