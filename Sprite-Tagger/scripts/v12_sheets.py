"""Compare sheets, Celebrate skeleton sheets, one Celebrate GIF, the turntable.

Sheets stay at most 1000 px wide and about 900 px tall. Sprites are centred.
Labels are text, not a red/green pair.
"""
import base64
import csv
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))

OUT = os.path.join(ROOT, 'docs', 'model_pipeline', 'iterations', 'v12-from-final3l')
IDX = os.path.join(OUT, 'export', '94g', 'idx')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
PAGE_H = 900


def font(n):
    return ImageFont.truetype(FONT, n)


def paint(idx, rgb):
    out = np.full(idx.shape + (3,), 176, np.uint8)
    m = idx != 255
    out[m] = rgb[idx[m]]
    return out


def load_palettes():
    zones = json.load(open(os.path.join(ROOT, 'zones', 'genesis94.json')))
    grgb = np.full((256, 3), 128, np.uint8)
    for e in zones['entries']:
        grgb[int(e['index'])] = e['rgb']
    act = np.frombuffer(open(os.path.join(
        REPO, 'NHL-exclusive-sprites-PC-colors', 'abdul', 'act', 'abdul_palette_complete.act'), 'rb').read()[:768],
        np.uint8).reshape(256, 3).copy()
    act[82] = act[99]
    act[88] = act[99]
    rink = np.frombuffer(open(os.path.join(REPO, 'PAL-To-ACT', 'rinkpal.act'), 'rb').read()[:768], np.uint8).reshape(256, 3)
    home = json.load(open(os.path.join(REPO, 'sprite-textures', 'out', 'data', 'HOME.json')))
    bos = next(t for t in home if t['code'] == 'bos')
    boston = np.zeros((256, 3), np.uint8)
    for i, v in enumerate(bos['map']):
        boston[i] = rink[v] if v < 128 else [min(255, c * 4) for c in bos['colors'][v - 128]]
    return grgb, act, boston


def pc_sprite(pc, n):
    e = pc.get(str(int(n)))
    if not e:
        return None
    return np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])


def choose_frames(tags, per, partners):
    have = {}
    for name in os.listdir(IDX):
        if name.endswith('_idx.png'):
            have[int(name.split('_')[1])] = True
    aligned = {}
    for r in per:
        if (r.get('iou') or 0) >= 0.70 and (r.get('final3l_vs_pc') or 0) >= 0.50:
            aligned[r['frame']] = 'n-1' in (r.get('reason') or '')
    picked = []
    for d in ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'):
        for n in sorted(have):
            t = tags.get(str(n), {})
            if (t.get('class') or {}).get('value') == 'player' and (t.get('direction') or {}).get('value') == d:
                picked.append(n)
                break
    for n in sorted(aligned):
        t = tags.get(str(n), {})
        if (t.get('class') or {}).get('value') == 'goalie' and n not in picked:
            picked.append(n)
            if sum(1 for k in picked if (tags.get(str(k), {}).get('class') or {}).get('value') == 'goalie') >= 4:
                break
    if 682 in have and 682 not in picked:
        picked.append(682)
    return picked, aligned, partners


def _cell(im, w, h):
    canvas = Image.new('RGB', (w, h), (236, 236, 240))
    canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


def _blank(w, h, text):
    im = Image.new('RGB', (w, h), (236, 236, 240))
    dr = ImageDraw.Draw(im)
    dr.text((8, h // 2 - 10), text, font=font(14), fill=(20, 20, 20))
    return im


def sheets(tags, per, partners, pc, grgb, act, boston):
    show, aligned, _partners = choose_frames(tags, per, partners)
    print('sheet frames', show)
    scale = 3
    head_f, lab_f = font(18), font(16)
    labels = ['94G', 'v12', 'final3l', '95 PC']
    prev_root = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'rendered_final3l_genesis_locs', '94g', 'idx')
    gap_root = os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'pc_sprite_gaps', 'npy')
    frames = json.load(open(os.path.join(ROOT, 'frames', '94g.frames.json')))['frames']

    def genesis(n):
        e = frames[str(n)]
        return np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])

    def final3l(n):
        path = os.path.join(prev_root, 'g94_%d_idx.png' % n)
        if os.path.exists(path):
            return np.array(Image.open(path))
        npy = os.path.join(gap_root, 'g94_%d_pcidx.npy' % n)
        return np.load(npy)

    def v12(n):
        return np.array(Image.open(os.path.join(IDX, 'g94_%d_idx.png' % n)))

    def real_of(n):
        if n not in aligned:
            return None, 'no aligned 95 PC'
        if aligned[n]:
            img = pc_sprite(pc, n - 1)
            return img, 'PC %d' % (n - 1)
        partner = partners.get(n)
        if not partner:
            return None, 'no aligned 95 PC'
        img = pc_sprite(pc, partner[0])
        return img, 'PC %d' % partner[0]

    # column width from the sprites, then shrink the scale until the page is <= 1000
    pics = []
    for n in show:
        g = genesis(n)
        pics.append(g.shape)
    cell_w = (max(s[1] for s in pics) + 4) * scale
    cell_h = (max(s[0] for s in pics) + 4) * scale
    label_w = 78
    while label_w + cell_w * 4 > 1000 and scale > 2:
        scale -= 1
        cell_w = (max(s[1] for s in pics) + 4) * scale
        cell_h = (max(s[0] for s in pics) + 4) * scale
    row_h = cell_h + 8
    head = 64
    per_page = max(1, (PAGE_H - head) // row_h)
    pages = [show[i:i + per_page] for i in range(0, len(show), per_page)]
    paths = []
    for which, rgb in (('abdul', act), ('boston', boston)):
        for pi, group in enumerate(pages, 1):
            H = head + row_h * len(group)
            W = label_w + cell_w * 4
            canvas = Image.new('RGB', (W, H), (255, 255, 255))
            dr = ImageDraw.Draw(canvas)
            dr.text((8, 6), '95 PC    %s    page %d' % (which, pi), font=head_f, fill=(0, 0, 80))
            for i, lab in enumerate(labels):
                dr.text((label_w + i * cell_w + 6, 34), lab, font=lab_f, fill=(0, 0, 0))
            for r, n in enumerate(group):
                y = head + r * row_h
                dr.text((6, y + 8), str(n), font=lab_f, fill=(0, 0, 0))
                cols = []
                g = paint(genesis(n), grgb)
                cols.append(Image.fromarray(g).resize((g.shape[1] * scale, g.shape[0] * scale), Image.NEAREST))
                for src in (v12(n), final3l(n)):
                    q = paint(src, rgb)
                    cols.append(Image.fromarray(q).resize((q.shape[1] * scale, q.shape[0] * scale), Image.NEAREST))
                real, cap = real_of(n)
                if real is None:
                    cols.append(_blank(cell_w, cell_h, cap))
                else:
                    q = paint(real, rgb)
                    im = Image.fromarray(q).resize((q.shape[1] * scale, q.shape[0] * scale), Image.NEAREST)
                    cell = _cell(im, cell_w, cell_h - 16)
                    block = Image.new('RGB', (cell_w, cell_h), (236, 236, 240))
                    block.paste(cell, (0, 0))
                    ImageDraw.Draw(block).text((4, cell_h - 16), cap, font=font(12), fill=(0, 0, 0))
                    cols.append(block)
                for i, im in enumerate(cols):
                    cell = im if im.size == (cell_w, cell_h) else _cell(im, cell_w, cell_h)
                    canvas.paste(cell, (label_w + i * cell_w, y))
            path = os.path.join(OUT, 'renders', 'compare_%s_%d.png' % (which, pi))
            canvas.save(path)
            paths.append(path)
            print(path, canvas.size)
    return paths


def celebrate_gif(act):
    anim = json.load(open(os.path.join(ROOT, 'data', 'anims_95pc.json')))
    cele = next(a for a in anim['anims'] if a['name'] == 'PCSPA@3682')
    step = cele['dirs']['0']
    pc = json.load(open(os.path.join(ROOT, 'frames', '95pc.frames.json')))['frames']
    frames, ms = [], []
    for f, t in zip(step['f'], step['t']):
        e = pc[str(int(f))]
        idx = np.frombuffer(base64.b64decode(e['b64']), np.uint8).reshape(e['h'], e['w'])
        rgb = paint(idx, act)
        im = Image.fromarray(rgb).resize((rgb.shape[1] * 4, rgb.shape[0] * 4), Image.NEAREST)
        canvas = Image.new('RGB', (im.width + 16, im.height + 28), (255, 255, 255))
        dr = ImageDraw.Draw(canvas)
        dr.text((4, 2), '95 PC  celebrate', font=font(16), fill=(0, 0, 80))
        canvas.paste(im, (8, 24))
        frames.append(canvas)
        ms.append(max(40, int(round(t * 1000 / 60.0))))
    path = os.path.join(OUT, 'renders', 'celebrate.gif')
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, disposal=2)
    print(path, frames[0].size, ms)
    return path


def skeleton_sheets():
    import celebrate_skel as C
    import joints95 as J95
    frames = C.run()
    want = set(range(184, 200))
    frames = [r for r in frames if r['frame'] in want]
    by = {}
    for rec in frames:
        by.setdefault(rec['direction'], []).append(rec)
    pal = J95.palette()
    paths = []
    for d in J95.DIRS:
        recs = by.get(d) or []
        if not recs:
            continue
        img = C.sheet(d, recs, pal)
        # Split a tall sheet into pages of about 900 px, keeping the title on each.
        if img.height <= PAGE_H:
            path = os.path.join(OUT, 'renders', 'celebrate_skel_%s.png' % d)
            img.save(path)
            paths.append(path)
            print(path, img.size)
            continue
        # One frame per page if the combined sheet is taller than the limit.
        for i, rec in enumerate(recs, 1):
            page = C.sheet(d, [rec], pal)
            path = os.path.join(OUT, 'renders', 'celebrate_skel_%s_%d.png' % (d, i))
            page.save(path)
            paths.append(path)
            print(path, page.size)
    return paths


def turntable_and_textures():
    import skel95
    import tmpl
    doc = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    x = np.array(doc['xv'][0], float)
    path = os.path.join(OUT, 'renders', 'turntable.gif')
    skel95.turntable(x, path)
    # texture sheet into this iteration, not the live tilt folder
    act_name = 'NHL-exclusive-sprites-PC-colors/abdul/act/abdul_palette_complete.act'
    act = np.frombuffer(open(os.path.join(REPO, act_name), 'rb').read()[:768], np.uint8).reshape(256, 3)
    items = [
        ('sprite-textures/templates/abdul_layout_v4_template.png',
         'skater body / jersey / helmet / gloves / stick UV'),
        ('sprite-textures/templates/derived/shade_v4.png', 'skater shade'),
        ('sprite-textures/v2_38x32/goalie10/goalie_texture_v2_indexed.png',
         'goalie mask, catcher, blocker, pads'),
    ]
    blocks = []
    for rel, what in items:
        im = Image.open(os.path.join(REPO, rel))
        if im.mode == 'P':
            idx = np.array(im)
            pic = Image.fromarray(act[idx])
        else:
            pic = im.convert('RGB')
        scale = 8 if pic.width < 40 else (4 if pic.width < 80 else 2)
        pic = pic.resize((pic.width * scale, pic.height * scale), Image.NEAREST)
        blocks.append((what, rel, pic))
    width = 1000
    head = 58
    heights = [head + pic.height + 16 for _w, _r, pic in blocks]
    canvas = Image.new('RGB', (width, 8 + sum(heights)), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    y = 8
    for (what, rel, pic), h in zip(blocks, heights):
        dr.text((8, y), what, font=font(18), fill=(0, 0, 80))
        dr.text((8, y + 24), rel, font=font(14), fill=(0, 0, 0))
        dr.text((8, y + 42), 'palette  ' + act_name, font=font(14), fill=(40, 40, 40))
        canvas.paste(pic, (8, y + head))
        y += h
    tex = os.path.join(OUT, 'textures', 'textures_used.png')
    canvas.save(tex)
    print(tex, canvas.size)
    print('shin scale', tmpl.SHIN_SCALE)
    return path, tex


def main():
    os.makedirs(os.path.join(OUT, 'renders'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
    grgb, act, boston = load_palettes()
    tags = json.load(open(os.path.join(ROOT, 'data', '94g.tags.json')))['frames']
    per = json.load(open(os.path.join(OUT, 'metrics', 'per_frame.json')))
    partners = {}
    with open(os.path.join(REPO, 'NHL-exclusive-sprites-PC-colors', 'docs', 'coverage', 'map_g94_frame_to_pc.csv')) as f:
        for row in csv.DictReader(f):
            if float(row['pc_best'] or 0) > 0:
                partners[int(row['g94_frame'])] = (int(float(row['pc_best'])), row['pc_class'])
    pc = json.load(open(os.path.join(ROOT, 'frames', '95pc.frames.json')))['frames']
    sheets(tags, per, partners, pc, grgb, act, boston)
    celebrate_gif(act)
    skeleton_sheets()
    turntable_and_textures()


if __name__ == '__main__':
    main()
