#!/usr/bin/env python3
"""apply_lock_review.py: rebuild the GEO-78 PPV banks from a sprite-lock-review page and apply its export.

  python3 apply_lock_review.py REVIEW.html EXPORT.json BANKS_IN OUT_DIR

REVIEW.html  the sprite-lock-review page the export was made from (it embeds every picture of the banks it was built
             with: <script id="data">, items[].d = the picture's 95 PC indices, row-major, 255 = clear)
EXPORT.json  its Export (edits: [x, y, oldIdx, newIdx] per picture; applied where the pixel still equals oldIdx)
BANKS_IN     a folder with XGAP.PPV, X94G.PPV, X93G.PPV of the same pictures (any pixels): their directory, tags,
             16-byte picture headers and order are kept, only the pixels are replaced
OUT_DIR      gets <bank>.base.PPV (the page's banks, checked against the SHA-256 the page names) and <bank>.PPV (with the
             export's edits) for each bank

The RLE is the one tools/ppv95.py writes (runs of 3 or more, and every run of 255, as count + value; other pixels as
literals of up to 128; a 0 byte after each picture), so an unchanged bank comes back byte for byte.
"""
import sys, os, json, struct, base64, hashlib, re

def parse(b):
    assert b[:4] == b'SHPI', 'not a PPV'
    n = struct.unpack('<I', b[8:12])[0]
    return n, [(b[16 + 8 * i:20 + 8 * i], struct.unpack('<I', b[20 + 8 * i:24 + 8 * i])[0]) for i in range(n)]

def decode(b, off):
    w, h = struct.unpack('<hh', b[off + 4:off + 8]); px = []; j = off + 16
    while len(px) < w * h and j < len(b):
        c = b[j]; j += 1
        if c == 0: break
        if c >= 128: k = 256 - c; px += b[j:j + k]; j += k
        else: px += [b[j]] * c; j += 1
    return w, h, bytes(px[:w * h])

def encode(px):
    out = bytearray(); lit = []; i = 0
    def flush():
        nonlocal lit
        while lit:
            k = min(len(lit), 128); out.append(256 - k); out.extend(lit[:k]); lit = lit[k:]
    while i < len(px):
        r = 1
        while i + r < len(px) and px[i + r] == px[i] and r < 127: r += 1
        if r >= 3 or px[i] == 255: flush(); out += bytes((r, px[i])); i += r
        else: lit.append(px[i]); i += 1
    flush(); return bytes(out)

def build(b, pics):
    n, ents = parse(b); recs = []
    for tag, off in ents:
        w, h, px = decode(b, off); f = int(tag.decode('latin1').strip('\0 '))
        new = pics.get(f, px); assert len(new) == w * h, f'{tag}: size differs'
        recs.append(b[off:off + 16] + encode(new) + b'\0')
    out = bytearray(b[:16 + 8 * n]); pos = len(out)
    for k, r in enumerate(recs): struct.pack_into('<I', out, 20 + 8 * k, pos); pos += len(r)
    for r in recs: out += r
    struct.pack_into('<I', out, 4, len(out)); return bytes(out)

def main(html, export, bin_, out):
    h = open(html, encoding='utf-8').read()
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', h, re.S)
    data = json.loads(m.group(1)); ex = json.load(open(export))
    os.makedirs(out, exist_ok=True)
    for bk in data['banks']:
        bank = bk['bank']; src = open(os.path.join(bin_, bank + '.PPV'), 'rb').read()
        items = {i['frame']: i for i in data['items'] if i['bank'] == bank}
        pics = {f: bytearray(base64.b64decode(i['d'])) for f, i in items.items()}
        base = build(src, {f: bytes(p) for f, p in pics.items()})
        sha = hashlib.sha256(base).hexdigest()
        print(f"{bank}: page bank {bk['file']} {'rebuilt byte for byte' if sha == bk['sha256'] else 'SHA-256 DIFFERS ' + sha}")
        if sha != bk['sha256']: sys.exit(1)
        open(os.path.join(out, bank + '.base.PPV'), 'wb').write(base)
        ok = miss = 0
        for e in ex['edits']:
            if e['bank'] != bank: continue
            w = items[e['frame']]['w']; p = pics[e['frame']]
            for x, y, o, v in e['changes']:
                if p[y * w + x] == o: p[y * w + x] = v; ok += 1
                else: miss += 1
        new = build(src, {f: bytes(p) for f, p in pics.items()})
        open(os.path.join(out, bank + '.PPV'), 'wb').write(new)
        print(f'  edits applied {ok}, not matching {miss}; {bank}.PPV SHA-256 {hashlib.sha256(new).hexdigest()}')

if __name__ == '__main__':
    if len(sys.argv) != 5: sys.exit(__doc__)
    main(*sys.argv[1:])
