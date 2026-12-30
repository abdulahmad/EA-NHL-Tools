#!/usr/bin/env python3
"""helmet_fix.py: repaint jersey-coloured pixels inside skater helmets with the helmet's own colours (Abdul, 2026-12-29).

  python3 helmet_fix.py [BANK_DIR] [--check]

The NHL 94 Genesis-only frames (X94G), the NHLPA 93 frames (X93G) and the PC sprite gaps (XGAP) were colour-expanded from
the Genesis art, where the helmet shares the jersey's colours (Genesis 11-13). So some helmet pixels were left on jersey
zones (0x9C-0xA7) instead of the helmet zones (0xBF lit, 0xBE shade): a team whose helmet differs from its jersey (Boston
2025-26 Stadium Series: yellow jersey, black helmet) shows yellow specks or a half-yellow helmet.

Rule, per picture that already has a helmet (3 or more 0xBE/0xBF pixels) above its face (0x85/0x86/0x87/0x8C):
a jersey-zone pixel above the face's top row, within one column of the helmet's span, becomes helmet when at least 2 of its
8 neighbours are helmet and no more of them are jersey; repeated until nothing changes. Light jersey numbers
(0xA5, 0xA2, 0x9C, 0xA4) become 0xBF, the others 0xBE. Goalies (no 0xBE/0xBF: their mask is 0xA4) and pictures whose
helmet is not above the face (players lying on the ice) are left for hand work.

Writes each bank in place (same RLE as apply_lock_review.py) and helmet_fix_changes.csv beside the banks;
Abdul refined its output in the sprite editor (2026-12-29 21:43, 778 px over the same 59 pictures): that export, in
decisions/sprite-editor-20261229-2143-helmets.json, is what the banks hold, applied with NHL94Genesis apply_edits.py.
--check only reports.
"""
import sys, os, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_lock_review as A

JER = set(range(0x9C, 0xA8))
LIGHT = {0xA5, 0xA2, 0x9C, 0xA4}
SKIN = [0x85, 0x86, 0x87, 0x8C]
HEL = (0xBE, 0xBF)

def fix(a):
    """a: h x w array of 95 PC indices -> [(y, x, old, new)]; repeated until the helmet stops growing"""
    b = a.copy(); out = []
    while True:
        ch = fix1(b)
        if not ch: return out
        for y, x, o, v in ch: b[y, x] = v; out.append((y, x, int(a[y, x]), v))

def fix1(a):
    h, w = a.shape
    hel = np.argwhere(np.isin(a, HEL)); sk = np.argwhere(np.isin(a, SKIN))
    if len(hel) < 3 or len(sk) == 0: return []
    t = sk[:, 0].min(); face = sk[sk[:, 0] <= t + 5]; ft = face[:, 0].min()
    if hel[:, 0].mean() >= face[:, 0].mean(): return []
    hx0, hx1 = hel[:, 1].min() - 1, hel[:, 1].max() + 1
    b = a.copy(); out = []; changed = True
    while changed:
        changed = False
        for y in range(ft):
            for x in range(max(0, hx0), min(w, hx1 + 1)):
                v = b[y, x]
                if v not in JER: continue
                nh = nj = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dy == dx == 0: continue
                        Y, X = y + dy, x + dx
                        if 0 <= Y < h and 0 <= X < w:
                            if b[Y, X] in HEL: nh += 1
                            elif b[Y, X] in JER: nj += 1
                if nh >= 2 and nh >= nj:
                    n = 0xBF if v in LIGHT else 0xBE
                    b[y, x] = n; out.append((y, x, int(a[y, x]), n)); changed = True
    return out

def main(d, check):
    rows = []
    for bank in ('X94G', 'X93G', 'XGAP'):
        p = os.path.join(d, bank + '.PPV')
        if not os.path.exists(p): continue
        b = open(p, 'rb').read(); n, ents = A.parse(b); pics = {}
        for tag, off in ents:
            w, h, px = A.decode(b, off); f = int(tag.decode('latin1').strip('\0 '))
            a = np.frombuffer(px, np.uint8).reshape(h, w).copy()
            ch = fix(a)
            for y, x, o, v in ch: a[y, x] = v; rows.append((bank, f, x, y, '%02X' % o, '%02X' % v))
            if ch: pics[f] = a.tobytes()
        print(bank, len(pics), 'pictures', sum(1 for r in rows if r[0] == bank), 'pixels')
        if not check and pics: open(p, 'wb').write(A.build(b, pics))
    if not check:
        with open(os.path.join(d, 'helmet_fix_changes.csv'), 'w', newline='') as f:
            wr = csv.writer(f); wr.writerow(['bank', 'picture', 'x', 'y', 'old', 'new']); wr.writerows(rows)

if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if x != '--check']
    main(args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ppv_banks'), '--check' in sys.argv)
