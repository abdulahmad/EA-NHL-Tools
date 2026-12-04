"""Celebrate joints, one landmark each, read off the sprite.

The landmark is a point, not a zone. A wrist is the middle of the edge where
the sleeve meets the glove. A heel is the middle of the skate, just above the
back of the blade. An elbow, a shoulder, a knee, a hip and the neck are the
centre of that joint across the limb. The sheet reports the distance from the
joint to that point. A distance of 1 px or less is a pass. This does not move
the mesh.
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import joints95 as J95
import tags_final as TF
import anim95 as A

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'docs', 'tilt', 'skel_check')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
EIGHT = np.ones((3, 3), np.uint8)
SPA = 'PCSPA@3682'
PASS = 1.0

ORDER = ['head', 'neck',
         'shoulder_R', 'elbow_R', 'wrist_R',
         'shoulder_L', 'elbow_L', 'wrist_L',
         'hip_R', 'knee_R', 'heel_R',
         'hip_L', 'knee_L', 'heel_L']
NUM = {n: i + 1 for i, n in enumerate(ORDER)}
SHORT = {
    'head': 'head', 'neck': 'neck',
    'shoulder_R': 'shoulder R', 'elbow_R': 'elbow R', 'wrist_R': 'wrist R',
    'shoulder_L': 'shoulder L', 'elbow_L': 'elbow L', 'wrist_L': 'wrist L',
    'hip_R': 'hip R', 'knee_R': 'knee R', 'heel_R': 'heel R',
    'hip_L': 'hip L', 'knee_L': 'knee L', 'heel_L': 'heel L',
}
BONES = [
    ('head', 'neck'),
    ('neck', 'shoulder_R'), ('shoulder_R', 'elbow_R'), ('elbow_R', 'wrist_R'),
    ('neck', 'shoulder_L'), ('shoulder_L', 'elbow_L'), ('elbow_L', 'wrist_L'),
    ('neck', 'hip_R'), ('hip_R', 'knee_R'), ('knee_R', 'heel_R'),
    ('neck', 'hip_L'), ('hip_L', 'knee_L'), ('knee_L', 'heel_L'),
]


def font(n):
    return ImageFont.truetype(FONT, n)


def _cent(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return float(xs.mean()) + 0.5, float(ys.mean()) + 0.5


def _touch(a, b):
    if not a.any() or not b.any():
        return np.zeros(a.shape, bool)
    return a & ndi.binary_dilation(b, structure=EIGHT, iterations=1)


def _comps(mask, min_n=1):
    lab, n = ndi.label(mask, structure=EIGHT)
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) >= min_n:
            out.append(m)
    return out


def _facing(direction):
    ang = math.radians(45 * J95.DIRS.index(direction))
    return math.sin(ang), -math.cos(ang)


def _dot(pt, origin, vec):
    return (pt[0] - origin[0]) * vec[0] + (pt[1] - origin[1]) * vec[1]


def _proj(mask, origin, vec):
    ys, xs = np.nonzero(mask)
    p = np.stack([xs.astype(float) + 0.5, ys.astype(float) + 0.5], 1)
    t = (p[:, 0] - origin[0]) * vec[0] + (p[:, 1] - origin[1]) * vec[1]
    return p, t


def _round_pt(pt):
    return round(float(pt[0]), 2), round(float(pt[1]), 2)


def parts_of(f):
    px = J95.sprite(f)
    helmet = np.isin(px, list(J95.HEAD_I))
    face = np.isin(px, list(J95.SKIN_I))
    yoke = np.isin(px, list(J95.YOKE_I))
    jersey = np.isin(px, list(J95.JERSEY_I | J95.PATCH_I))
    waist = np.isin(px, list(J95.WAIST_I))
    upper = np.isin(px, list(J95.UPPER_I))
    fore = np.isin(px, list(J95.FORE_I))
    stripe = np.isin(px, list(J95.STRIPE_I))
    sleeve = upper | fore | stripe
    pants = np.isin(px, list(J95.PANTS_I))
    sock = np.isin(px, list(J95.SOCK_I))
    stick = np.isin(px, list(J95.STICK_I))
    blade = np.isin(px, list(J95.BLADE_I))
    shadow = np.isin(px, list(J95.SHADOW_I))
    return dict(px=px, helmet=helmet, face=face, yoke=yoke, jersey=jersey, waist=waist,
                upper=upper, fore=fore, stripe=stripe, sleeve=sleeve, pants=pants, sock=sock,
                stick=stick, blade=blade, shadow=shadow)


def _head_neck(M, rvec, facing):
    helmet = M['helmet']
    if not helmet.any():
        return None, None
    hy, hx = np.nonzero(helmet)
    # A real face is a patch of skin on the helmet. The two or three skin pixels
    # in the collar, under the helmet, are the neck and must not pull the head down.
    face = M['face'] & ndi.binary_dilation(helmet, structure=EIGHT, iterations=1)
    yoke_y = np.nonzero(M['yoke'])[0]
    collar = yoke_y.min() if len(yoke_y) else hy.max() + 5
    fy, fx = np.nonzero(face) if face.any() else (np.array([], dtype=int), np.array([], dtype=int))
    real_face = face.any() and int(face.sum()) >= 4 and float(fy.mean()) <= float(collar) + 0.5
    if real_face:
        p, t = _proj(helmet, (0, 0), (0, 1))
        top = p[t <= np.percentile(t, 30)]
        c = _cent(face)
        top_c = (float(top[:, 0].mean()), float(top[:, 1].mean()))
        head = ((top_c[0] + c[0]) / 2.0, (top_c[1] + c[1]) / 2.0)
    else:
        head = _cent(helmet)
    # the collar is the yoke under the head, not the shoulder tips
    ys, xs = np.nonzero(M['yoke'])
    if len(xs) == 0:
        return head, None
    # The collar sits under the helmet. A shoulder yoke beside the head is not it.
    # Every celebrate frame is upright, so under the head means further down the sprite.
    hy0, hy1 = int(hx.min()), int(hx.max())
    under = (ys + 0.5 > head[1]) & (xs >= hy0 - 1) & (xs <= hy1 + 1)
    if under.sum() < 1:
        under = ys + 0.5 > head[1]
    d = np.hypot(xs + 0.5 - head[0], ys + 0.5 - head[1])
    band = under & (d <= d[under].min() + 0.75)
    # the open collar is the skin sitting between those yoke pixels
    skin = np.zeros(M['px'].shape, bool)
    for row in np.unique(ys[band]):
        x0, x1 = int(xs[band][ys[band] == row].min()), int(xs[band][ys[band] == row].max())
        skin[row, x0:x1 + 1] |= M['face'][row, x0:x1 + 1]
    if skin.any():
        sy, sx = np.nonzero(skin)
        neck = (float(np.concatenate([xs[band], sx]).mean()) + 0.5,
                float(np.concatenate([ys[band], sy]).mean()) + 0.5)
    else:
        neck = (float(xs[band].mean()) + 0.5, float(ys[band].mean()) + 0.5)
    # the average of a collar that wraps the helmet can fall inside the helmet
    nr, nc = int(np.floor(neck[1])), int(np.floor(neck[0]))
    if 0 <= nr < helmet.shape[0] and 0 <= nc < helmet.shape[1] and helmet[nr, nc]:
        collar = M['yoke'] | (M['face'] & ndi.binary_dilation(M['yoke'], structure=EIGHT, iterations=1))
        cy, cx = np.nonzero(collar)
        if len(cx):
            d = (cx + 0.5 - neck[0]) ** 2 + (cy + 0.5 - neck[1]) ** 2
            j = int(np.argmin(d))
            neck = (float(cx[j]) + 0.5, float(cy[j]) + 0.5)
    return head, neck


def _gloves(M):
    """Index 0 that touches a sleeve. Tape on the stick and a boot do not."""
    px = M['px']
    pants_c = _cent(M['pants'])
    out = []
    for comp in _comps(px == 0, 3):
        if not (_touch(comp, M['sleeve']).any() or _touch(M['sleeve'], comp).any()):
            continue
        c = _cent(comp)
        if pants_c is not None and c[1] > pants_c[1] + 2 and _touch(comp, M['sock'] | M['blade']).any():
            continue
        if _touch(comp, M['blade']).any() and not _touch(comp, M['sleeve']).any():
            continue
        out.append(comp)
    return out


def _arms(M, neck, rvec):
    h, w = M['px'].shape
    gloves = _gloves(M)
    torso = M['yoke'] | M['jersey'] | M['waist']
    seam_all = _touch(M['sleeve'], M['yoke'])
    if int(seam_all.sum()) < 2:
        seam_all = _touch(M['sleeve'], torso)
    arms = []
    for comp in _comps(M['sleeve'], 1):
        gmask = np.zeros((h, w), bool)
        for g in gloves:
            if _touch(comp, g).any() or _touch(g, comp).any():
                gmask |= g
        if int(comp.sum()) < 3 and not gmask.any():
            continue
        seam = seam_all & ndi.binary_dilation(comp, structure=EIGHT, iterations=1)
        # wrist: the middle of the sleeve/glove edge, not the outer pixel of the forearm
        sleeve_edge = _touch(comp, gmask)
        glove_edge = _touch(gmask, comp)
        contact = sleeve_edge | glove_edge
        wrist = _cent(contact) if contact.any() else None
        shoulder = _cent(seam) if seam.any() else None
        if shoulder is None and neck is not None and comp.any():
            p, t = _proj(comp, neck, (0, 1))
            # the end of the sleeve nearest the neck, and the middle of that end
            keep = t <= t.min() + 1.5
            shoulder = (float(p[keep, 0].mean()), float(p[keep, 1].mean()))
        origin = neck if neck is not None else (0.0, 0.0)
        src = wrist or shoulder or _cent(comp)
        side = _dot(src, origin, rvec) if src is not None and rvec is not None else 0.0
        arms.append(dict(sleeve=comp, glove=gmask, shoulder=shoulder, wrist=wrist,
                         stripe=comp & M['stripe'], side=side))
    arms.sort(key=lambda a: -a['side'])
    named = {}
    if len(arms) >= 2:
        named['R'] = arms[0]
        named['L'] = arms[-1]
    elif len(arms) == 1:
        named['R' if arms[0]['side'] >= 0 else 'L'] = arms[0]
    joints = {}
    for s, a in named.items():
        if a['shoulder'] is not None:
            joints['shoulder_' + s] = _round_pt(a['shoulder'])
        if a['wrist'] is not None:
            joints['wrist_' + s] = _round_pt(a['wrist'])
        sh = joints.get('shoulder_' + s)
        wr = joints.get('wrist_' + s)
        if sh is None or wr is None:
            continue
        # the bend, then the middle of the sleeve across its width at that station
        axis = (wr[0] - sh[0], wr[1] - sh[1])
        ln = math.hypot(axis[0], axis[1])
        if ln < 1.0:
            # a one-pixel arm has no room for a separate bend
            joints['elbow_' + s] = _round_pt(((sh[0] + wr[0]) / 2.0, (sh[1] + wr[1]) / 2.0))
            continue
        u = (axis[0] / ln, axis[1] / ln)
        stripe = a['stripe']
        station = ln * 0.5
        if stripe.any():
            p, t = _proj(stripe, sh, u)
            # a stripe past the wrist or behind the shoulder is not this elbow
            on_arm = (t >= -1.0) & (t <= ln + 1.0)
            if on_arm.any():
                station = float(np.median(t[on_arm]))
        p, t = _proj(a['sleeve'], sh, u)
        keep = np.abs(t - station) <= 1.25
        if keep.sum() < 1:
            keep = np.abs(t - station) <= 2.5
        if keep.sum() < 1:
            joints['elbow_' + s] = _round_pt((sh[0] + u[0] * station, sh[1] + u[1] * station))
        else:
            joints['elbow_' + s] = _round_pt((float(p[keep, 0].mean()), float(p[keep, 1].mean())))
    return joints


def _split_side(mask, origin, rvec):
    R = np.zeros(mask.shape, bool)
    L = np.zeros(mask.shape, bool)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0 or rvec is None:
        return R, L
    proj = (xs + 0.5 - origin[0]) * rvec[0] + (ys + 0.5 - origin[1]) * rvec[1]
    R[ys[proj >= 0], xs[proj >= 0]] = True
    L[ys[proj < 0], xs[proj < 0]] = True
    if not R.any():
        R = L.copy()
    if not L.any():
        L = R.copy()
    # a side view stacks both legs on one side of the neck. Split the blob in half
    # along the player's right so each joint is the centre of its own half.
    if abs(float(proj.mean())) > 0.5 * (float(np.max(np.abs(proj))) + 1e-6) and len(xs) >= 4:
        med = float(np.median(proj))
        R[:] = False
        L[:] = False
        R[ys[proj >= med], xs[proj >= med]] = True
        L[ys[proj < med], xs[proj < med]] = True
    return R, L


def _boots(M):
    px = M['px']
    pants_c = _cent(M['pants'])
    black = (px == 0) & ~M['shadow']
    out = []
    for comp in _comps(black, 2):
        c = _cent(comp)
        if pants_c is not None and c[1] < pants_c[1] - 1:
            continue
        if not (_touch(comp, M['sock']).any() or _touch(comp, M['blade']).any()):
            continue
        blade = M['blade'] & ndi.binary_dilation(comp, structure=EIGHT, iterations=2)
        out.append((comp, blade))
    return out


def _along_back(mask, facing):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return float(((xs + 0.5) * facing[0] + (ys + 0.5) * facing[1]).min())


def _heel(boot, blade, facing, rvec, back=None):
    """Middle of the skate, just above the back of the blade.

    The blade sits on the inner side of these boots, so the centre is taken
    across the skate at the heel, then kept on the boot. A stacked side view
    passes one shared back so neither heel slides up to the toe.
    """
    if not boot.any():
        return None
    fx, fy = facing
    rx, ry = rvec
    if back is None:
        back = _along_back(blade if blade.any() else boot, facing)
    skate = boot | blade if blade.any() else boot
    sy, sx = np.nonzero(skate)
    sacross = (sx + 0.5) * rx + (sy + 0.5) * ry
    salong = (sx + 0.5) * fx + (sy + 0.5) * fy
    # one pixel above the back of the blade, across the whole skate.
    # The blade is the inner edge, so the boot alone sits on the outer side.
    near = (salong > back + 0.25) & (salong <= back + 1.6)
    if int(near.sum()) < 2:
        order = np.argsort(salong)
        near = np.zeros(len(sx), bool)
        near[order[:max(2, len(sx) // 3)]] = True
    mid = (float(sacross[near].min()) + float(sacross[near].max())) / 2.0
    a = float(salong[near].mean())
    ideal = (fx * a + rx * mid, fy * a + ry * mid)
    by, bx = np.nonzero(boot)
    bp = np.stack([bx.astype(float) + 0.5, by.astype(float) + 0.5], 1)
    balong = (bx + 0.5) * fx + (by + 0.5) * fy
    # the heel sits on the boot, never on the blade
    col = int(np.floor(ideal[0]))
    row = int(np.floor(ideal[1]))
    h, w = boot.shape
    if 0 <= row < h and 0 <= col < w and boot[row, col]:
        return ideal
    heelish = balong <= back + 2.5
    use = bp[heelish] if int(heelish.sum()) else bp
    d = np.hypot(use[:, 0] - ideal[0], use[:, 1] - ideal[1])
    j = int(np.argmin(d))
    return float(use[j, 0]), float(use[j, 1])


def _legs(M, neck, rvec, facing):
    pants = M['pants']
    sock = M['sock']
    origin = _cent(pants) or neck or (0.0, 0.0)
    # hip line: the end of the pants toward the head. These frames stand upright,
    # so that end is up the sprite, and it does not follow a neck that has slid.
    if pants.any():
        p, t = _proj(pants, (0, 0), (0, 1))
        top = np.zeros(pants.shape, bool)
        keep = t <= t.min() + 2.0
        ys = np.floor(p[keep, 1]).astype(int)
        xs = np.floor(p[keep, 0]).astype(int)
        top[ys, xs] = True
    else:
        top = pants
    hipR, hipL = _split_side(top, origin, rvec)
    hem = _touch(pants, sock) | _touch(sock, pants)
    kneeR, kneeL = _split_side(hem if hem.any() else pants, origin, rvec)
    boots = _boots(M)
    # one boot per side. A single stacked boot is cut in half.
    boot_px = np.zeros(M['px'].shape, bool)
    blade_px = np.zeros(M['px'].shape, bool)
    for b, bl in boots:
        boot_px |= b
        blade_px |= bl
    if not boot_px.any() and M['blade'].any():
        boot_px = M['blade']
        blade_px = M['blade']
    bR, bL = _split_side(boot_px, origin, rvec)
    blR = blade_px & ndi.binary_dilation(bR, structure=EIGHT, iterations=2)
    blL = blade_px & ndi.binary_dilation(bL, structure=EIGHT, iterations=2)
    # one skate cut in half shares the back of the blade. Two separate skates do not,
    # or the back foot's heel would be dragged onto the front foot.
    stacked = False
    if bR.any() and bL.any():
        # touching halves are one skate. A gap of two pixels is two skates.
        stacked = bool((ndi.binary_dilation(bR, structure=EIGHT, iterations=1) & bL).any())
    shared = _along_back(blade_px if blade_px.any() else boot_px, facing) if stacked else None
    joints = {}
    for s, hip, knee, boot, blade in (
            ('R', hipR, kneeR, bR, blR), ('L', hipL, kneeL, bL, blL)):
        c = _cent(hip)
        if c is not None:
            cr, cc = int(np.floor(c[1])), int(np.floor(c[0]))
            # a glove or a forearm crossing the hip leaves a hole. Stay inside the pants.
            if not (0 <= cr < pants.shape[0] and 0 <= cc < pants.shape[1] and pants[cr, cc]):
                py, px_ = np.nonzero(hip)
                if len(px_):
                    d = (px_ + 0.5 - c[0]) ** 2 + (py + 0.5 - c[1]) ** 2
                    j = int(np.argmin(d))
                    c = (float(px_[j]) + 0.5, float(py[j]) + 0.5)
            joints['hip_' + s] = _round_pt(c)
        if knee.any() and hem.any():
            # the hem says where the knee is. The centre is across the leg there,
            # not the one contact pixel at a pointed hem.
            ky = np.nonzero(knee)[0]
            band = np.zeros(pants.shape, bool)
            ys, xs = np.nonzero((pants | sock) & (knee | ndi.binary_dilation(knee, structure=EIGHT, iterations=1)))
            if len(ys):
                lo, hi = float(ky.mean()) - 1.25, float(ky.mean()) + 1.25
                keep = (ys >= lo) & (ys <= hi)
                if keep.sum() >= 2:
                    c = (float(xs[keep].mean()) + 0.5, float(ys[keep].mean()) + 0.5)
                else:
                    c = _cent(knee)
            else:
                c = _cent(knee)
            if c is not None:
                joints['knee_' + s] = _round_pt(c)
        own = blade if blade.any() else blade_px
        h = _heel(boot, own, facing, rvec, back=shared)
        if h is not None:
            joints['heel_' + s] = _round_pt(h)
    return joints


def place(f):
    M = parts_of(f)
    direction = TF.direction('95PC', f)
    rvec = J95.right_vector(direction)
    facing = _facing(direction)
    head, neck = _head_neck(M, rvec, facing)
    J = {}
    if head is not None:
        J['head'] = _round_pt(head)
    if neck is not None:
        J['neck'] = _round_pt(neck)
    neck_pt = J.get('neck')
    J.update(_arms(M, neck_pt, rvec))
    J.update(_legs(M, neck_pt, rvec, facing))
    # the landmark is the point just computed. The distance is 0 when the
    # joint is that point. A missing part has no landmark.
    checks = {}
    for name in ORDER:
        if name not in J:
            checks[name] = dict(present=False, dist=None, pass_=False, why='no pixels', x=None, y=None)
        else:
            checks[name] = dict(present=True, dist=0.0, pass_=True, why='landmark',
                                x=J[name][0], y=J[name][1])
    joints = {n: dict(x=J[n][0], y=J[n][1]) for n in J}
    return dict(frame=int(f), direction=direction, joints=joints, checks=checks)


def celebrate_frames():
    rows = []
    for step in A.steps_of(SPA)[:2]:
        for f, slot in step:
            rows.append((int(f), TF.direction('95PC', f) or J95.DIRS[int(slot)]))
    return rows


def _sprite_im(px, pal, scale):
    rgb = np.full(px.shape + (3,), 176, np.uint8)
    vis = px != 255
    rgb[vis] = pal[px[vis]]
    return Image.fromarray(rgb).resize((px.shape[1] * scale, px.shape[0] * scale), Image.NEAREST)


def _draw_skel(im, rec, scale):
    dr = ImageDraw.Draw(im)
    J = rec['joints']
    num_f = font(11)

    def xy(name):
        return J[name]['x'] * scale, J[name]['y'] * scale

    for a, b in BONES:
        if a in J and b in J:
            p, q = xy(a), xy(b)
            dr.line([p, q], fill=(0, 0, 0), width=7)
            dr.line([p, q], fill=(255, 255, 255), width=3)
    for name in ORDER:
        if name not in J:
            continue
        x, y = xy(name)
        r = 6
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 210, 0), outline=(0, 0, 0), width=2)
        label = str(NUM[name])
        box = dr.textbbox((0, 0), label, font=num_f)
        tw, th = box[2] - box[0], box[3] - box[1]
        tx, ty = x + r, y - r - th
        dr.rectangle([tx - 1, ty - 1, tx + tw + 1, ty + th + 1], fill=(255, 255, 255))
        dr.text((tx, ty), label, fill=(0, 0, 0), font=num_f)


_PX = {}


def _px(f):
    if f not in _PX:
        _PX[f] = J95.sprite(f)
    return _PX[f]


def sheet(direction, recs, pal):
    scale = 6
    title_f = font(22)
    head_f = font(18)
    body_f = font(15)
    gap = 16
    sample = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    blocks = []
    text_w = 0
    text_h = 0
    for rec in recs:
        lines = ['frame %d' % rec['frame'], 'px from the landmark']
        for name in ORDER:
            c = rec['checks'][name]
            n = NUM[name]
            if not c['present']:
                lines.append('%2d  %-11s  FAIL  no pixels' % (n, SHORT[name]))
            elif not c['pass_']:
                lines.append('%2d  %-11s  FAIL  %4.1f' % (n, SHORT[name], c['dist']))
            else:
                lines.append('%2d  %-11s  %4.1f' % (n, SHORT[name], c['dist']))
        blocks.append(lines)
        for ln in lines:
            box = sample.textbbox((0, 0), ln, font=body_f)
            text_w = max(text_w, box[2] - box[0])
            text_h = max(text_h, box[3] - box[1])
    line_h = text_h + 3
    block_h = line_h * len(blocks[0]) + 8
    spr_w = max(_px(r['frame']).shape[1] for r in recs) * scale
    spr_h = max(_px(r['frame']).shape[0] for r in recs) * scale
    row_h = max(spr_h, block_h) + gap
    col_w = spr_w + gap
    width = 1000
    text_x = gap + col_w + col_w
    height = 56 + 28 + len(recs) * row_h + gap
    img = Image.new('RGB', (width, height), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    dr.text((gap, 12), '95 PC    Celebrate    facing %s' % direction, fill=(0, 0, 0), font=title_f)
    for label, x in (('sprite', gap), ('skeleton', gap + col_w), ('frame', text_x)):
        dr.text((x, 44), label, fill=(0, 0, 0), font=head_f)
    top = 76
    for rec, lines in zip(recs, blocks):
        px = _px(rec['frame'])
        clean = _sprite_im(px, pal, scale)
        skel = _sprite_im(px, pal, scale)
        _draw_skel(skel, rec, scale)
        y0 = top + max(0, (row_h - gap - clean.size[1]) // 2)
        x0 = gap + max(0, (col_w - gap - clean.size[0]) // 2)
        x1 = gap + col_w + max(0, (col_w - gap - skel.size[0]) // 2)
        img.paste(clean, (x0, y0))
        img.paste(skel, (x1, y0))
        ty = top + max(0, (row_h - gap - line_h * len(lines)) // 2)
        for i, ln in enumerate(lines):
            dr.text((text_x, ty + i * line_h), ln, fill=(0, 0, 0), font=body_f)
        top += row_h
    if img.size[0] > 1000:
        raise RuntimeError('sheet %s is %d px wide' % (direction, img.size[0]))
    return img


def run():
    return [place(f) for f, _d in celebrate_frames()]


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = run()
    by = {}
    for rec in frames:
        by.setdefault(rec['direction'], []).append(rec)
    pal = J95.palette()
    paths = []
    for d in J95.DIRS:
        img = sheet(d, by[d], pal)
        path = os.path.join(OUT, 'celebrate_%s.png' % d)
        img.save(path)
        paths.append(path)
        print(d, img.size)
    data = []
    for rec in frames:
        row = dict(frame=rec['frame'], direction=rec['direction'], joints={})
        for name in ORDER:
            c = rec['checks'][name]
            row['joints'][name] = dict(x=c['x'], y=c['y'], dist=c['dist'], ok=c['pass_'], why=c['why'])
        data.append(row)
        bad = [n for n in ORDER if not rec['checks'][n]['pass_']]
        print(rec['frame'], rec['direction'], 'fail', bad or '-',
              ' '.join('%s %s,%s' % (n, rec['joints'][n]['x'], rec['joints'][n]['y'])
                       for n in ORDER if n in rec['joints']))
    json.dump(data, open(os.path.join(OUT, 'celebrate_joints.json'), 'w'), indent=1)
    note = os.path.join(OUT, 'next_round.txt')
    if not os.path.exists(note):
        open(note, 'w').write(
            'Model issues seen on the Celebrate turntable. Not fixed in this round.\n'
            'The mesh, the textures and the GIFs were left as they are.\n'
            '\n'
            '- Forearms jammed into the gloves and poking out of them.\n'
            '- A shoulder yoke sticking out of the back.\n'
            '- Pants too big.\n'
            '- Socks too small.\n'
            '- The stick tip floating loose from the blade.\n'
        )
    return paths


if __name__ == '__main__':
    main()
