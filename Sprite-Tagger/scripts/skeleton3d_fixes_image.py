"""Sample 95: left/right swaps and outliers found by the 3D skeleton, before / after. Before is rebuilt from the auto data by
undoing the recorded swaps. Rings show where the 3D pose (fitted without this frame) puts each part.
At most 1000 px wide. Read-only on frames and auto data."""
import json, os, sys, base64
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton3d as K

SCH = K.J('data/subzones_schema.json')['subs']
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
GN = {'94g': '94G', '93g': '93G', '94s': '94S', '95pc': '95 PC'}

def unswap(px, parts):
    out = dict(px)
    for b in parts:
        r, l = out.pop(b + '_R', None), out.pop(b + '_L', None)
        if r is not None: out[b + '_L'] = r
        if l is not None: out[b + '_R'] = l
    return out

def draw(d, g, f, px_lab, x0, y0, sc, focus, pred):
    fr = K.frames(g)['frames'][f]; w, h = fr['w'], fr['h']; px = base64.b64decode(fr['b64']); tr = K.frames(g)['transparent']
    lab = {i: s for s, runs in px_lab.items() for i in K.cells_of(runs)}
    for i in range(w * h):
        if px[i] == tr: continue
        x, y = i % w, i // w; s = lab.get(i)
        base = s.rsplit('_', 1)[0] if s and s[-2:] in ('_R', '_L') else s
        if s and base in focus: c = tuple(SCH[s]['colour'])
        else: gr = 70 + (px[i] * 37) % 90; c = (gr, gr, gr + 8)
        d.rectangle([x0 + x * sc, y0 + y * sc, x0 + (x + 1) * sc - 1, y0 + (y + 1) * sc - 1], fill=c)
    for j, (x, y) in pred.items():
        base = j.rsplit('_', 1)[0] if j[-2:] in ('_R', '_L') else j
        if base not in focus or j not in SCH: continue
        cx, cy = x0 + x * sc, y0 + y * sc
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], outline='white', width=3); d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=tuple(SCH[j]['colour']), width=2)

def main():
    met = K.J('data/skeleton3d.json'); rows = []
    for g in K.GAMES:
        for f, e in K.auto(g)['frames'].items():
            sk = e.get('skel')
            if sk and sk['swapped'] and len(rows) < 99: rows.append(('swap', g, f, e))
    # biggest, clearest swaps first; one or two outliers at the end
    rows.sort(key=lambda r: -max((float(x.split('(')[1].split(' ')[0]) - float(x.split('-> ')[1].split(' ')[0])) for x in r[3]['flags'] if 'swapped to fit' in x))
    picked, seen = [], set()
    for r in rows:
        if (r[1], r[3]['skel']['swapped'][0]) in seen: continue
        seen.add((r[1], r[3]['skel']['swapped'][0])); picked.append(r)
        if len(picked) == 3: break
    # Abdul-checked example first among the outliers: 94G #37, where his labels say the detected right glove is the right skate
    e37 = K.auto('94g')['frames']['37']
    if e37.get('skel') and e37['skel']['outliers']: picked.append(('outlier', '94g', '37', e37))
    mb = [(g, f, e) for g in ('94g', '95pc') for f, e in K.auto(g)['frames'].items() if (e.get('skel') or {}).get('maybe_swapped')]
    mb = [m for m in mb if len(m[2]['skel']['maybe_swapped']) == 1 and m[2]['skel']['maybe_swapped'][0] in ('skate', 'glove')]
    if mb: picked.append(('maybe', ) + max(mb, key=lambda t: max(t[2]['skel']['err'].values()) * -1))
    outl = sorted([(g, f, e) for g in ('94g', '95pc') for f, e in K.auto(g)['frames'].items() if e.get('skel') and e['skel']['outliers']
                   and any(j.startswith(('glove', 'skate_')) for j in e['skel']['outliers'])], key=lambda t: -max(t[2]['skel']['err'].values()))[:0]
    for g, f, e in outl: picked.append(('outlier', g, f, e))
    W, rowh = 1000, 210; im = Image.new('RGB', (W, 90 + rowh * len(picked) + 140), (24, 28, 36)); d = ImageDraw.Draw(im)
    d.text((14, 8), '3D skeleton fixes: left/right swaps and outliers', font=F(24), fill='white')
    d.text((14, 42), 'Before | after. Rings = where the 3D pose (fitted without this frame) puts the part, in the right / left colour.', font=F(14), fill=(200, 205, 215))
    d.text((14, 62), "R/L = the player's own side. Only auto detections change; approved and Abdul data are never touched.", font=F(14), fill=(200, 205, 215))
    for k, (kind, g, f, e) in enumerate(picked):
        oy = 90 + k * rowh; d.rectangle([4, oy, W - 4, oy + rowh - 6], outline=(60, 66, 80))
        fr = K.frames(g)['frames'][f]; sc = max(3, min(5, (rowh - 40) // fr['h']))
        pred = e['skel']['pred']
        if kind == 'swap':
            focus = set(e['skel']['swapped']); before = unswap(e['px'], focus)
            note = 'swapped: ' + ', '.join(x.split(': ')[1] for x in e['flags'] if 'swapped' in x)
        elif kind == 'maybe':
            focus = set(e['skel']['maybe_swapped']); before = e['px']
            note = 'may be swapped (not changed, confidence lowered): ' + ', '.join(focus)
        else:
            focus = {j.rsplit('_', 1)[0] for j in e['skel']['outliers'] if j[-2:] in ('_R', '_L')} or set(e['skel']['outliers'])
            before = e['px']; note = 'outlier, confidence lowered: ' + ', '.join('%s %.1f px off' % (j, e['skel']['err'][j]) for j in e['skel']['outliers'][:3])
            rl = [(k, v['relabel_from']) for k, v in (e.get('suggest') or {}).items() if 'relabel_from' in v]
            if rl: note += ';  suggestion: ' + ', '.join('%s may be %s' % (b, a) for a, b in rl); focus |= {a.rsplit('_', 1)[0] for a, b in rl}
            if g == '94g' and f == '37': note += '  (Abdul: those pixels are the right skate)'
        d.text((14, oy + 6), '%s #%s  facing %s' % (GN[g], f, e.get('dir') or '?'), font=F(17), fill='white')
        d.text((14, oy + 30), note[:130], font=F(13), fill=(230, 220, 80))
        draw(d, g, f, before, 30, oy + 52, sc, focus, pred); d.text((30, oy + rowh - 30), 'before', font=F(14), fill=(200, 205, 215))
        draw(d, g, f, e['px'], 330, oy + 52, sc, focus, pred); d.text((330, oy + rowh - 30), 'after' if kind == 'swap' else 'after (pixels unchanged)', font=F(14), fill=(200, 205, 215))
        x, yy = 640, oy + 56; k2 = 0
        for b in sorted(focus):
            for side in ('R', 'L'):
                j = b + '_' + side if b + '_' + side in SCH else b
                if j not in SCH: continue
                xx = x + (k2 % 2) * 175; y2 = yy + (k2 // 2) * 26; k2 += 1
                if y2 > oy + rowh - 30: continue
                d.rectangle([xx, y2, xx + 18, y2 + 18], fill=tuple(SCH[j]['colour']), outline='white'); d.text((xx + 24, y2 + 1), SCH[j]['name'], font=F(13), fill='white')
    yy = 90 + rowh * len(picked) + 10; sw = met['full']['swaps_vs_other_game']
    d.text((14, yy), 'Swaps checked against the same frame in another game (not used by the fit):', font=F(14), fill='white')
    yy += 24
    d.text((14, yy), '   ' + ';  '.join('%s: %d fixed, %d broken, %d no evidence' % (k, v.get('fixes', 0), v.get('breaks', 0), v.get('unknown', 0)) for k, v in sorted(sw.items())), font=F(13), fill=(230, 220, 80))
    im = im.crop((0, 0, W, yy + 34)); out = os.path.join(K.ROOT, 'samples/95_skeleton3d_fixes.png'); im.save(out); print('wrote', out, im.size)

if __name__ == '__main__': main()
