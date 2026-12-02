"""Draw samples/42_anim_map_object_palettes.png: non-player objects in their game ice/rink palettes.

Four game columns (94G, 93G, 94S, 95 PC) and one row per object. Labels are large and high-contrast
(yellow on dark; no red next to green). Width is 1000 px.
"""
import os, sys, json, base64
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

W = 1000
GAMES = ['94G', '93G', '94S', '95PC']
GLAB = {'94G': '94G', '93G': '93G', '94S': '94S', '95 PC': '95 PC', '95PC': '95 PC'}
FR = {
    '94G': os.path.join(ROOT, 'frames', '94g.frames.json'),
    '93G': os.path.join(ROOT, 'frames', '93g.anim.frames.json'),
    '94S': os.path.join(ROOT, 'frames', '94s.anim.frames.json'),
    '95PC': os.path.join(ROOT, 'frames', '95pc.frames.json'),
}
# (label, {game: frame or (frame, frame)} ) — a tuple means draw both (player + cup overlay)
ROWS = [
    ('Puck  SPApflip / SPFpuck', {'94G': 395, '93G': 395, '94S': 397, '95PC': 394}),
    ('Cup  SPAstanley / SPFcupover', {'94G': 221, '93G': 221, '94S': (221, 229), '95PC': 216}),
    ('Glass  SPAbglass / SPFglass', {'94G': 653, '93G': 645, '94S': 513, '95PC': 644}),
    ('Siren  SPAsiren', {'94G': 563, '93G': 555, '94S': 409, '95PC': 554}),
    ('Net  SPFgoal / SPFnet', {'94G': 405, '93G': 405, '94S': 407, '95PC': 405}),
    ('Arrow  SPFarrow', {'94G': 384, '93G': 384, '94S': 374, '95PC': 383}),
    ('Pad  SPFpad', {'94G': 390, '93G': 390, '94S': 389, '95PC': 389}),
    ('Replay  SPFreplay', {'94G': 393, '93G': 393, '94S': 395, '95PC': 392}),
]
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
BG = (16, 18, 24)
TITLE = (255, 230, 80)
INK = (230, 230, 230)
DIM = (160, 160, 170)
CELL_BG = (28, 32, 40)

def F(n):
    return ImageFont.truetype(FONT, n)

def load_frames(path):
    j = json.load(open(path))
    out = {}
    for k, v in j['frames'].items():
        out[int(k)] = (v['w'], v['h'], base64.b64decode(v['b64']))
    return out

def render(fr, pal, tr, scale):
    w, h, px = fr
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = im.load()
    for i, v in enumerate(px):
        if v == tr:
            continue
        c = pal[v] if v < len(pal) and pal[v] is not None else (90, 90, 90)
        d[i % w, i // w] = (c[0], c[1], c[2], 255)
    if scale != 1:
        im = im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    return im


def pal_of(game, obj):
    pal = [None] * 256
    C = obj['games'][game]['colours']
    for k, v in C.items():
        pal[int(k)] = tuple(v)
    return pal

def main():
    obj = json.load(open(os.path.join(ROOT, 'palettes', 'object_palettes.json')))
    # also load zone/base for player indices 32-47 / PC team-ish from zone files so cup+player looks right
    zones = {
        '94G': json.load(open(os.path.join(ROOT, 'zones', 'genesis94.json'))),
        '93G': json.load(open(os.path.join(ROOT, 'zones', 'genesis94.json'))),
        '94S': json.load(open(os.path.join(ROOT, 'zones', 'snes94.json'))),
        '95PC': json.load(open(os.path.join(ROOT, 'zones', 'pc95.json'))),
    }
    pals = {}
    for g in GAMES:
        pal = [(90, 90, 90)] * 256
        for e in zones[g]['entries']:
            pal[e['index']] = tuple(e['rgb'])
        for k, v in obj['games'][g]['colours'].items():
            pal[int(k)] = tuple(v)
        pals[g] = pal
    frames = {g: load_frames(FR[g]) for g in GAMES}
    origins = {}
    for g, fn in (('94G', 'origins_94g.json'), ('93G', 'origins_93g.json'), ('94S', 'origins_94s.json'), ('95PC', 'origins_95pc.json')):
        path = os.path.join(ROOT, 'data', fn)
        origins[g] = (json.load(open(path)).get('origin') or {}) if os.path.exists(path) else {}
    tr = {g: (255 if g == '95PC' else 0) for g in GAMES}

    # measure a common scale so the tallest sprite in a row fits a cell
    col_w = 200
    label_w = 200
    pad = 10
    row_h = 118
    header = 118
    footer = 56
    H = header + len(ROWS) * row_h + footer
    im = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((16, 8), 'Non-player objects  ·  ice / rink palettes', font=F(24), fill=TITLE)
    dr.text((16, 40), '94G / 93G: setupIceRinkPal (CRAM lines 0 and 1).    94S: RinkPalette, sprite palette 0.', font=F(14), fill=INK)
    dr.text((16, 60), '95 PC: RINKPAL.QFS.    Player uniforms (32-47 / team slots) keep the guide colours.', font=F(14), fill=INK)
    dr.text((16, 80), '94S cup is a separate overlay (SPFcupover) drawn in palette 0; shown composited on SPAstanley.', font=F(14), fill=INK)
    x0 = label_w
    for i, g in enumerate(GAMES):
        cx = x0 + i * col_w + 16
        dr.text((cx, 100), GLAB[g], font=F(16), fill=TITLE)

    for r, (label, ids) in enumerate(ROWS):
        y = header + r * row_h
        dr.text((12, y + 8), label.split('  ')[0], font=F(16), fill=TITLE)
        # wrap second line of the label if present
        rest = label.split('  ', 1)[1] if '  ' in label else ''
        if rest:
            dr.text((12, y + 28), rest, font=F(11), fill=DIM)
        for i, g in enumerate(GAMES):
            cell_x = x0 + i * col_w
            box = (cell_x + 4, y + 4, cell_x + col_w - 8, y + row_h - 8)
            dr.rectangle(box, fill=CELL_BG)
            spec = ids.get(g)
            if spec is None:
                continue
            def one(fid, sc):
                fr = frames[g].get(fid)
                if not fr:
                    return None
                return render(fr, pals[g], tr[g], sc)
            def origin(fid):
                o = origins.get(g, {}).get(str(fid)) or origins.get(g, {}).get(fid)
                fr = frames[g].get(fid)
                if o:
                    return o
                return [fr[0] // 2, fr[1]] if fr else [0, 0]
            bw, bh = box[2] - box[0] - 8, box[3] - box[1] - 8
            fids = spec if isinstance(spec, tuple) else (spec,)
            # one scale for every piece, fitted to the origin-aligned box
            ext_l = ext_r = ext_u = ext_d = 1
            okf = []
            for fid in fids:
                fr = frames[g].get(fid)
                if not fr:
                    continue
                ox, oy = origin(fid)
                ext_l = max(ext_l, ox); ext_r = max(ext_r, fr[0] - ox)
                ext_u = max(ext_u, oy); ext_d = max(ext_d, fr[1] - oy)
                okf.append(fid)
            sc = max(1, min(bw // max(1, ext_l + ext_r), bh // max(1, ext_u + ext_d), 8))
            cw, ch = (ext_l + ext_r) * sc, (ext_u + ext_d) * sc
            sprite = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
            for fid in okf:
                piece = one(fid, sc)
                if not piece:
                    continue
                ox, oy = origin(fid)
                sprite.paste(piece, ((ext_l - ox) * sc, (ext_u - oy) * sc), piece)
            if not sprite:
                continue
            px = box[0] + ((box[2] - box[0]) - sprite.width) // 2
            py = box[1] + ((box[3] - box[1]) - sprite.height) // 2
            if sprite.mode == 'RGBA':
                im.paste(sprite, (px, py), sprite)
            else:
                im.paste(sprite, (px, py))
            dr.text((box[0] + 6, box[3] - 16), 'f' + (str(spec[0]) + '+' + str(spec[1]) if isinstance(spec, tuple) else str(spec)), font=F(11), fill=DIM)

    foot = 'Also the same palettes: ice chips and blood on player frames, fight sparks, 95 PC refs / ref UI / mouse. See CONSISTENCY.md.'
    dr.text((16, H - 40), foot, font=F(13), fill=INK)
    dest = os.path.join(ROOT, 'samples', '42_anim_map_object_palettes.png')
    im.save(dest)
    print('42', im.size, dest)

if __name__ == '__main__':
    main()
