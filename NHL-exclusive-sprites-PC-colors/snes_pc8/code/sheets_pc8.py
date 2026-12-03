"""Contact sheets for GEO-52: each block is one SPA, 8 rows = the game's facings
(direction slots 0-7, N clockwise), columns = the distinct frames of that facing's
list in play order. Three versions per sheet:
  snes   94 SNES original, SNES Boston home palette (reference)
  abdul  95 PC style, Abdul's 95 PC palette (abdul_palette_complete.act)
  bos    95 PC style, 95 PC Boston home palette
Crests are applied only to derived copies of converted frames (see crest.py / apply_crests.py).
Source frame pixels and Abdul's tags are never changed."""
import os, sys, csv, json, base64, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build_pc8 import EX, TAG, OUT, DIRS, FLAGGED_MATCHES
import tags_resolve as TR
sys.path.insert(0, EX + '/snes_to_pc/code')
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(n, b=True):
    return ImageFont.truetype(FB if b else FR, n)
BG = (168, 196, 214); PAGE = (250, 250, 246); INK = (20, 24, 48); MUTE = (90, 96, 120)
SHARE = (222, 226, 236); AMBER = (180, 110, 0); NAVY = (20, 50, 120)
def act(p):
    d = open(p, 'rb').read(); return np.array(list(d[:768]), np.uint8).reshape(256, 3)
ABDUL = act(EX + '/abdul/act/abdul_palette_complete.act')
BOS = np.array(json.load(open(TAG + '/palettes/teams_95pc.json'))['teams']['BOS']['home'], np.uint8)
def snes_pal():
    from pal import SPB; return np.array(SPB, np.uint8)
SNESP = snes_pal()
PC = json.load(open(TAG + '/frames/95pc.frames.json'))['frames']
SN = json.load(open(TAG + '/frames/94s.anim.frames.json'))['frames']

def dec(fr):
    return np.frombuffer(base64.b64decode(fr['b64']), np.uint8).reshape(fr['h'], fr['w'])
def crop(a, empty):
    m = a != empty
    if not m.any(): return a[:1, :1]
    ys, xs = np.nonzero(m); return a[ys.min():ys.max()+1, xs.min():xs.max()+1]
def pc_array(r):
    """(array of 95 PC indices, caption, code, flagged) for one frames_pc8 row."""
    f = int(r['frame']); s = r['source']; fac = r['facing']
    flag = bool(r.get('flag') or f in FLAGGED_MATCHES)
    crested = OUT + '/pc_idx_crest/s94_%s_%s_pc_idx.png' % (f, fac)
    if s.startswith('snes_excl'):
        path = crested if os.path.isfile(crested) else EX + '/snes_to_pc/out/all/pc_idx/s94_%s_pc_idx.png' % f
        code = 'C' if s == 'snes_excl_clear' else 'A'
        return np.array(Image.open(path)), 'S%s' % f, code, flag
    if s == 'real_95pc':
        a = dec(PC[str(r['pc_frame'])])
        if r['mirrored'] == '1': a = a[:, ::-1]
        return a, 'S%s' % f, 'P%s' % r['pc_frame'], flag
    if s == '94g_match_only':
        if os.path.isfile(crested):
            return np.array(Image.open(crested)), 'S%s' % f, 'G', flag
        p = OUT + '/extra_pc_idx/s94_%s_pc_idx.png' % f
        if os.path.isfile(p):
            return np.array(Image.open(p)), 'S%s' % f, 'G', flag
    return None, 'S%s' % f, '-', flag
def paint(a, P, empty):
    a = crop(a, empty); o = np.zeros(a.shape + (3,), np.uint8); o[:] = BG; m = a != empty; o[m] = P[a[m]]; return o
def blocks_for(spas, rows):
    B = []
    for a in spas:
        rr = [r for r in rows if r['spa'] == a]
        per = {d: [r for r in rr if r['dir'] == str(d)] for d in range(8)}
        B.append((a, per, max(len(v) for v in per.values())))
    return B

KEY_ZONES = [('jersey', 166), ('yoke', 162), ('crest', 210), ('pants', 180), ('helmet', 191), ('stick', 136)]

def render(name, spas, version, rows, title, note):
    B = blocks_for(spas, rows); imgs = {}
    pal = ABDUL if version == 'abdul' else BOS
    plat = '94 SNES' if version == 'snes' else '95 PC'
    for a, per, n in B:
        for d, L in per.items():
            for r in L:
                if r['frame'] == '': continue
                f = int(r['frame'])
                if version == 'snes':
                    imgs[(a, d, r['step'])] = (paint(dec(SN[str(f)]), SNESP, 0), 'S%s' % f, '', False)
                else:
                    arr, cap, code, flag = pc_array(r)
                    imgs[(a, d, r['step'])] = (None if arr is None else paint(arr, pal, 255), cap, code, flag)
    mw = max([v[0].shape[1] for v in imgs.values() if v[0] is not None] + [10])
    mh = max([v[0].shape[0] for v in imgs.values() if v[0] is not None] + [10])
    LAB = 110; GAP = 12; ncol = sum(n for _, _, n in B)
    sc = 3
    while sc > 1 and LAB * len(B) + GAP * len(B) + ncol * (mw * sc + 8) + 16 > 1000:
        sc -= 1
    cw = max(mw * sc + 8, 64); ch = mh * sc + 28
    inner = LAB * len(B) + GAP * (len(B) - 1) + ncol * cw + 16
    if inner > 1000:
        # last-resort shrink of the label column
        overflow = inner - 1000
        LAB = max(84, LAB - (overflow + len(B) - 1) // len(B))
        inner = LAB * len(B) + GAP * (len(B) - 1) + ncol * cw + 16
    W = min(1000, max(inner, 720))
    key_h = 36 if version != 'snes' else 0
    head = 108 + key_h; foot = 88; H = head + 36 + 8 * ch + foot
    im = Image.new('RGB', (W, H), PAGE); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 44], fill=NAVY)
    dr.text((12, 8), plat, font=font(26), fill=(250, 250, 246))
    tw = dr.textlength(title, font=font(16, False))
    if tw < W - 200:
        dr.text((W - tw - 12, 14), title, font=font(16, False), fill=(230, 230, 236))
    dr.text((12, 52), note, font=font(14, False), fill=MUTE)
    if version != 'snes':
        xk = 12
        palettename = "Abdul's 95 PC palette" if version == 'abdul' else '95 PC Boston home'
        dr.text((xk, 76), palettename, font=font(14, True), fill=INK); xk += 220
        P = pal
        for lab, idx in KEY_ZONES:
            c = tuple(int(v) for v in P[idx])
            dr.rectangle([xk, 76, xk + 18, 94], fill=c, outline=(30, 30, 40))
            dr.text((xk + 22, 76), lab, font=font(13, False), fill=INK)
            xk += 78
    x0 = 8
    for a, per, n in B:
        dr.text((x0, head - 28), a, font=font(18), fill=INK)
        for d in range(8):
            y = head + 36 + d * ch - 28; L = per[d]
            shared = L and L[0]['shared_with'] and any(DIRS.index(s) < d for s in L[0]['shared_with'].split() if s in DIRS)
            if shared:
                dr.rectangle([x0, y, x0 + LAB + n * cw - 4, y + ch - 4], fill=SHARE)
            dr.text((x0 + 4, y + 4), DIRS[d], font=font(24), fill=INK)
            bits = ['d%d' % d]
            if version != 'snes':
                bits.append('no crest' if DIRS[d] in TR.AWAY_DIRS else 'crest')
            else:
                bits.append('94 SNES')
            dr.text((x0 + 4, y + 32), ' '.join(bits), font=font(12), fill=MUTE)
            if shared:
                first = min((s for s in L[0]['shared_with'].split() if s in DIRS), key=DIRS.index)
                dr.text((x0 + 4, y + 50), 'same SNES', font=font(12), fill=AMBER)
                dr.text((x0 + 4, y + 64), 'list as ' + first, font=font(12), fill=AMBER)
            if L and L[0]['frame'] == '':
                dr.text((x0 + LAB, y + 20), 'slot points at ' + L[0]['list'], font=font(14), fill=AMBER)
                continue
            for r in L:
                c = int(r['step']); cx = x0 + LAB + c * cw
                img, cap, code, flag = imgs[(a, d, r['step'])]
                if img is None:
                    dr.rectangle([cx + 4, y + 4, cx + cw - 6, y + ch - 28], outline=AMBER, width=2)
                    dr.text((cx + 8, y + ch / 2 - 20), 'no 95 PC\nframe yet', font=font(12), fill=AMBER)
                else:
                    p = Image.fromarray(img).resize((img.shape[1] * sc, img.shape[0] * sc), Image.NEAREST)
                    im.paste(p, (cx + (cw - p.width) // 2, y + (ch - 28 - p.height) // 2))
                t = cap + ((' ' + code) if code else '')
                if flag: t += ' ?'
                tw = dr.textlength(t, font=font(13, True if flag else False))
                col = AMBER if flag else INK
                dr.text((cx + (cw - tw) / 2, y + ch - 24), t, font=font(13, True if flag else False), fill=col)
        x0 += LAB + n * cw + GAP
    yl = H - foot + 4
    if version == 'snes':
        dr.text((12, yl), '94 SNES original pixels, SNES Boston home palette.  S = 94 SNES frame number (from 1).', font=font(13, False), fill=INK)
    else:
        dr.text((12, yl), 'C = SNES-only, converted to 95 PC   A = SNES redraw, converted   P = real 95 PC (number from 0)', font=font(13, False), fill=INK)
        dr.text((12, yl + 18), 'G = 94G twin, converted   ? = flagged census match (see README)   S = 94 SNES frame (from 1)', font=font(13, False), fill=INK)
    dr.text((12, yl + 38), "Grey rows reuse an earlier facing's SNES list (no new art). 95 PC crests follow the row's facing:", font=font(13, False), fill=INK)
    dr.text((12, yl + 56), 'N/NE/NW stay crestless; E through W get a crest on converted frames. Real 95 PC pixels are unchanged.', font=font(13, False), fill=INK)
    path = OUT + '/sheets/%s_%s.png' % (name, version)
    im.save(path)
    if im.size[0] > 1000:
        raise SystemExit('sheet wider than 1000 px: %s %s' % (path, im.size))
    return path, im.size, sc

SHEETS = [
    ('pc8_1_celebrate_stanley', ['SPAcelebrate', 'SPAstanley']),
    ('pc8_2_pump2', ['SPApump2']),
    ('pc8_3_boardfront', ['SPAboardfront']),
    ('pc8_4_boardback', ['SPAboardback']),
    ('pc8_5_boardright', ['SPAboardright']),
    ('pc8_6_boardleft', ['SPAboardleft']),
    ('pc8_7_benchcheck', ['SPAbenchcheckr', 'SPAbenchcheckl']),
]
VER = {
    'snes': 'SNES Boston home',
    'abdul': "Abdul's 95 PC palette",
    'bos': '95 PC Boston home',
}

if __name__ == '__main__':
    rows = list(csv.DictReader(open(OUT + '/frames_pc8.csv')))
    only = sys.argv[1:]
    # drop leftover sheets from earlier scope
    for p in glob.glob(OUT + '/sheets/*.png'):
        base = os.path.basename(p)
        keep = any(base.startswith(n + '_') for n, _ in SHEETS)
        if not keep:
            os.remove(p); print('removed leftover', p)
    for name, spas in SHEETS:
        if only and name not in only and not any(x in name for x in only): continue
        for v in ('snes', 'abdul', 'bos'):
            note = 'rows = facing (game slot 0-7, N clockwise)    columns = distinct frames of that facing, in play order'
            print(render(name, spas, v, rows, VER[v], note))
