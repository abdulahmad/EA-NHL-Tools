#!/usr/bin/env python3
"""Review sheets for the root-pitch fit. Sprite, previous model, new model, stick included.

Each sheet is at most 1000 px wide. The sprite sits in the centre of its column.
Labels are large, black on white, with the platform name in dark blue. Annotation
colours are never red beside green. Frame pixels are not modified.

Frame 314 is the east drawing of the same step as 306. It has no pose of its own:
both models are frame 306's pose turned to face east.
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import fit_joints95 as FJ
import joints95 as J95
import tags_final as TF
import model_compare95 as MC
import zones95 as ZN
import wrap_v4

OUT = os.path.join(ROOT, 'docs', 'tilt')
NAVY = (10, 32, 84)
# frames that have their own fitted pose, then the side view of 306
OWN = [306, 304, 25, 184, 290]
SIDE = 314  # east facing of SPAfallfwd step 2; the pose is frame 306's

def _k(f):
    return next(i for i, n in enumerate(FJ._FIT['frames']) if n - 1 == f)

def _row(fit, f):
    return next(r for r in fit['frames'] if r['frame'] == f)

def _scale(shape):
    h, w = shape
    # three columns inside 1000 px, with a margin so the panel stays inside its column
    room = 1000 // 3 - 36
    s = min(room // max(1, w), 440 // max(1, h), 10)
    return max(3, int(s))

def _metrics_line(name, m, axis):
    return '%s   wrong-colour %.3f    IoU %.3f    axis %s' % (
        name, m['wrong'], m['iou'], '-' if axis is None else '%.1f°' % axis)

def _panel(sprite_f, pose_x, stick, d, pal, scale, off=None, zoned=False):
    lab = FJ.labels(sprite_f)
    ax, ay = FJ._OR[str(int(sprite_f))]
    if off is None:
        m, off, joints = FJ.score(pose_x, stick, sprite_f, d, (0.0, 0.0), search=3)
    else:
        m, off, joints = FJ.score(pose_x, stick, sprite_f, d, off, search=0)
    axis = FJ.ang_err(FJ.sprite_vec(sprite_f, 'body'), FJ.model_vec(joints, d, 'body'))
    if zoned:
        pts, nrm, iL, iM, iD, _, _ = ZN.cloud(pose_x, stick)
        idx = ZN.shade(nrm[:, 1], iL, iM, iD)
        im = MC.paint_idx(pts, idx, d, ax, ay, off, lab.shape, pal, scale)
    else:
        pts, cls, _ = FJ.build_pts(pose_x, stick)
        im = MC.paint(pts, cls, d, ax, ay, off, lab.shape, pal, scale)
    return im, m, axis, joints

# Same marker language as the joint sheets. No red, no green.
_MARK = {
    'head': ((255, 255, 255), 'circle'),
    'neck': ((0, 0, 0), 'square'),
    'shoulder': ((0, 90, 200), 'triangle'),
    'elbow': ((230, 159, 0), 'diamond'),
    'wrist': ((120, 70, 170), 'circle'),
    'glove': ((0, 0, 0), 'circle'),
    'hip': ((90, 50, 20), 'square'),
    'knee': ((86, 180, 233), 'triangle'),
    'ankle': ((20, 30, 80), 'diamond'),
}
_BONES = (
    ('head', 'neck'), ('neck', 'pelvis'),
    ('neck', 'R shoulder'), ('R shoulder', 'R elbow'), ('R elbow', 'R wrist'), ('R wrist', 'R glove'),
    ('neck', 'L shoulder'), ('L shoulder', 'L elbow'), ('L elbow', 'L wrist'), ('L wrist', 'L glove'),
    ('pelvis', 'R hip'), ('R hip', 'R knee'), ('R knee', 'R ankle'),
    ('pelvis', 'L hip'), ('L hip', 'L knee'), ('L knee', 'L ankle'),
)

def _shape(d, kind, x, y, r):
    fill, shape = _MARK[kind]
    box = [x - r, y - r, x + r, y + r]
    if shape == 'circle':
        d.ellipse(box, fill=fill, outline=(0, 0, 0), width=2)
    elif shape == 'square':
        d.rectangle(box, fill=fill, outline=(255, 255, 255) if fill == (0, 0, 0) else (0, 0, 0), width=2)
    elif shape == 'diamond':
        d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=fill, outline=(0, 0, 0))
    else:
        d.polygon([(x, y - r), (x + r, y + r * 0.8), (x - r, y + r * 0.8)], fill=fill, outline=(0, 0, 0))

def _joints_on_sprite(base, pose, f, d, off, scale):
    """The new pose, projected through the game camera, drawn on a copy of the sprite."""
    im = base.copy()
    dr = ImageDraw.Draw(im)
    Jn, _ = FJ.tmpl.joints(np.asarray(pose, float))
    ax, ay = FJ._OR[str(int(f))]

    def xy(name):
        sx, sy, _ = FJ.project(np.asarray(Jn[name], float).reshape(1, 3), d)
        return ((float(sx[0]) + ax + off[0]) * scale, (float(sy[0]) + ay + off[1]) * scale)

    pts = {n: xy(n) for n in Jn if n.split(' ')[0] in ('head', 'neck', 'pelvis', 'R', 'L')}
    for a, b in _BONES:
        if a in pts and b in pts:
            dr.line([pts[a], pts[b]], fill=(0, 0, 0), width=max(3, scale // 2))
            dr.line([pts[a], pts[b]], fill=(255, 255, 255), width=max(1, scale // 4))
    fl = MC.font(max(18, scale * 2))
    order = [n for n in pts if 'glove' not in n] + [n for n in pts if 'glove' in n]
    for name in order:
        kind = 'glove' if 'glove' in name else name.split(' ')[-1]
        if kind not in _MARK:
            continue
        x, y = pts[name]
        _shape(dr, kind, x, y, 8 if 'glove' in name else 6)
        if 'glove' not in name:
            continue
        tag = 'R' if name.startswith('R') else 'L'
        lx = x + (16 if tag == 'R' else -16)
        ly = y - 14
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                if dx or dy:
                    dr.text((lx + dx, ly + dy), tag, font=fl, fill=(255, 255, 255), anchor='mm')
        dr.text((lx, ly), tag, font=fl, fill=(0, 0, 0), anchor='mm')
    return im

def _sheet(title, subtitle, sprite_f, columns, pal, note=None):
    """columns: list of (name, image or None, metric line). First image is the sprite."""
    scale_src = FJ.labels(sprite_f).shape
    W = 1000
    ft, fc, fs = MC.font(28), MC.font(22), MC.font(20)
    cap = 140
    height = max(im.height for _, im, _ in columns if im is not None)
    bh = cap + height + 16
    im = Image.new('RGB', (W, bh), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((16, 8), '95 PC', font=ft, fill=NAVY)
    d.text((16 + int(d.textlength('95 PC  ', font=ft)), 8), title, font=ft, fill=(0, 0, 0))
    d.text((16, 46), subtitle, font=fs, fill=(0, 0, 0))
    note = note or 'stick from its pixels.   Joints on the sprite are the new pose.   L and R are the gloves.'
    d.text((16, 76), note, font=fs, fill=(0, 0, 0))
    n = len(columns)
    col_w = W // n
    for i, (name, pic, line) in enumerate(columns):
        cx = i * col_w + col_w // 2
        d.text((cx, 108), name, font=fc, fill=(0, 0, 0), anchor='mt')
        if pic is None:
            continue
        x = i * col_w + (col_w - pic.width) // 2
        y = cap + (height - pic.height) // 2
        # black edge so the grey panel is visible on the white sheet
        d.rectangle([x - 2, y - 2, x + pic.width + 1, y + pic.height + 1], outline=(0, 0, 0), width=2)
        im.paste(pic, (x, y))
    assert im.width <= 1000
    return im

def own_sheet(fit, f, pal):
    k = _k(f)
    row = _row(fit, f)
    d = int(row['dir'])
    scale = _scale(FJ.labels(f).shape)
    off = tuple(row['off'])
    sp = MC.sprite_im(f, pal, scale)
    old_x = np.array(fit['baseline_xv'][k], float)
    new_x = np.array(fit['xv'][k], float)
    old_im, _, _, _ = _panel(f, old_x, fit['baseline_stick'][k], d, pal, scale)
    new_im, _, _, _ = _panel(f, new_x, fit['stick'][k], d, pal, scale, off, zoned=True)
    marked = _joints_on_sprite(sp, new_x, f, d, off, scale)
    miss, miss9 = wrap_v4.missing_of(f, new_x, fit['stick'][k], d, off)
    orient = TF.orientation('95PC', f) or 'upright'
    facing = TF.direction('95PC', f) or J95.DIRS[d]
    title = 'frame %d    %s    %s' % (f, facing, orient.replace('_', ' '))
    sub = 'old  wrong %.3f   IoU %.3f   axis %.1f°      new  wrong %.3f   IoU %.3f   axis %.1f°' % (
        row['old']['wrong'], row['old']['iou'], row['old']['axis'],
        row['new']['wrong'], row['new']['iou'], row['new']['axis'])
    g = sum(1 for m in (row.get('viol') or []) if m['kind'] == 'glove')
    s = sum(1 for m in (row.get('viol') or []) if m['kind'] == 'skate')
    h = sum(1 for m in (row.get('viol') or []) if m['kind'] == 'helmet')
    note = 'Zone colours, same pose.  Missing %d, was %d.  Gloves %d, skates %d, helmet %d.' % (
        len(miss), len(miss9), g, s, h)
    return _sheet(title, sub, f, [
        ('sprite', marked, None),
        ('old model', old_im, None),
        ('new model', new_im, None),
    ], pal, note)

def side_sheet(fit, pal):
    """East sprite 314 beside frame 306's old pose and new pose, both turned east."""
    k = _k(306)
    d = 2
    scale = _scale(FJ.labels(SIDE).shape)
    sp = MC.sprite_im(SIDE, pal, scale)
    old_x = np.array(fit['baseline_xv'][k], float)
    new_x = np.array(fit['xv'][k], float)
    new_stick = FJ.solve_stick(new_x, SIDE, d) or fit['stick'][k]
    off, rep = FJ.seat_off(new_x, SIDE, d)
    old_im, m_old, a_old, _ = _panel(SIDE, old_x, fit['baseline_stick'][k], d, pal, scale)
    new_im, m_new, a_new, _ = _panel(SIDE, new_x, new_stick, d, pal, scale, off, zoned=True)
    marked = _joints_on_sprite(sp, new_x, SIDE, d, off, scale)
    miss, miss9 = wrap_v4.missing_of(SIDE, new_x, new_stick, d, off)
    title = 'frame 314 east, side view of frame 306'
    sub = 'old  wrong %.3f   IoU %.3f   axis %.1f°      new  wrong %.3f   IoU %.3f   axis %.1f°' % (
        m_old['wrong'], m_old['iou'], a_old if a_old is not None else float('nan'),
        m_new['wrong'], m_new['iou'], a_new if a_new is not None else float('nan'))
    g = sum(1 for m in rep if m['kind'] == 'glove')
    s = sum(1 for m in rep if m['kind'] == 'skate')
    h = sum(1 for m in rep if m['kind'] == 'helmet')
    note = 'Frame 306 turned east.  Missing %d, was %d.  Gloves %d, skates %d, helmet %d.' % (
        len(miss), len(miss9), g, s, h)
    return _sheet(title, sub, SIDE, [
        ('sprite', marked, None),
        ('old model', old_im, None),
        ('new model', new_im, None),
    ], pal, note), m_old, a_old, m_new, a_new

def main():
    os.makedirs(OUT, exist_ok=True)
    fit = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    pal = J95.palette()
    for f in OWN:
        im = own_sheet(fit, f, pal)
        path = os.path.join(OUT, 'frame_%d.png' % f)
        im.save(path)
        print(path, im.size)
    im, m_old, a_old, m_new, a_new = side_sheet(fit, pal)
    path = os.path.join(OUT, 'frame_314_side_of_306.png')
    im.save(path)
    print(path, im.size, 'old %.3f/%.3f axis %.1f  new %.3f/%.3f axis %.1f' % (
        m_old['wrong'], m_old['iou'], a_old, m_new['wrong'], m_new['iou'], a_new))
    if fit.get('beats') or fit.get('axis_beats'):
        MC.export(fit)

if __name__ == '__main__':
    main()
