"""Build derived 95 PC index arrays with crests on converted front/side facings.

Reads the committed snes_to_pc conversions and (if present) extra_pc_idx/s94_209.
Writes only under snes_pc8/out/pc_idx_crest/ and crest_log.csv. Never writes to
snes_to_pc/, Sprite-Tagger frames, or Abdul's tags. Real 95 PC frames are not copied.
"""
import os, sys, csv, json, base64, collections
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build_pc8 import EX, TAG, OUT
import tags_resolve as TR, crest as CR

PC = json.load(open(TAG + '/frames/95pc.frames.json'))['frames']

def dec(fr):
    return np.frombuffer(base64.b64decode(fr['b64']), np.uint8).reshape(fr['h'], fr['w'])

def src_array(r):
    f = int(r['frame']); s = r['source']
    if s.startswith('snes_excl'):
        return np.array(Image.open(EX + '/snes_to_pc/out/all/pc_idx/s94_%s_pc_idx.png' % f))
    if s == '94g_match_only':
        p = OUT + '/extra_pc_idx/s94_%s_pc_idx.png' % f
        if os.path.isfile(p): return np.array(Image.open(p))
        return None
    return None  # real 95 PC or missing: not derived

def crest_count(a, empty=255):
    if a is None: return 0
    return int(((a >= 192) & (a <= 244) & (a != empty)).sum())

def main():
    rows = list(csv.DictReader(open(OUT + '/frames_pc8.csv')))
    dest = OUT + '/pc_idx_crest'; os.makedirs(dest, exist_ok=True)
    log = []; away_real = []
    for r in rows:
        if r['frame'] == '': continue
        f = int(r['frame']); fac = r['facing']
        if r['source'] == 'real_95pc':
            a = dec(PC[str(r['pc_frame'])])
            if r['mirrored'] == '1': a = a[:, ::-1]
            n = crest_count(a)
            if r['away'] == 'yes' and n:
                away_real.append(dict(spa=r['spa'], facing=fac, snes=f, pc=int(r['pc_frame']),
                                      mirrored=r['mirrored'], crest_px=n, resolved_dir=r['resolved_dir'],
                                      dir_src=r['dir_src']))
            continue
        if not r['crest_rule'].startswith('add crest'):
            # still record that we left the converted away frame crestless
            a = src_array(r)
            log.append(dict(spa=r['spa'], facing=fac, frame=f, source=r['source'],
                            dir=r['resolved_dir'], dir_src=r['dir_src'],
                            action='left unchanged (away or no source)',
                            crest_in=crest_count(a) if a is not None else '',
                            crest_out=crest_count(a) if a is not None else '',
                            why='' if a is not None else 'missing source array'))
            continue
        a = src_array(r)
        if a is None:
            log.append(dict(spa=r['spa'], facing=fac, frame=f, source=r['source'],
                            dir=r['resolved_dir'], dir_src=r['dir_src'],
                            action='skipped (no converted array yet)', crest_in='', crest_out='', why='missing'))
            continue
        before = crest_count(a)
        b, n, info = CR.add_crest(a)
        name = 's94_%s_%s_pc_idx.png' % (f, fac)
        im = Image.fromarray(b.astype(np.uint8), mode='P')
        ident=[]
        for i in range(256): ident.extend((i,i,i))
        im.putpalette(ident)
        im.save(os.path.join(dest, name))
        log.append(dict(spa=r['spa'], facing=fac, frame=f, source=r['source'],
                        dir=r['resolved_dir'], dir_src=r['dir_src'],
                        action='add crest' if n else 'add crest failed',
                        crest_in=before, crest_out=n, why=json.dumps(info, default=int)))
    with open(OUT + '/crest_log.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(log[0].keys())); w.writeheader(); [w.writerow(x) for x in log]
    json.dump(away_real, open(OUT + '/away_real_pc_crests.json', 'w'), indent=1)
    c = collections.Counter(x['action'] for x in log)
    print('crest actions', c)
    added = [x for x in log if x['action'] == 'add crest']
    failed = [x for x in log if x['action'] == 'add crest failed']
    print('added', len(added), 'mean px', round(np.mean([x['crest_out'] for x in added]), 1) if added else 0)
    print('failed', len(failed))
    for x in failed[:20]:
        print('  fail', x['spa'], x['facing'], x['frame'], x['why'])
    print('away-facing real 95 PC cells that already have a crest (left unchanged):', len(away_real))
    for x in away_real:
        print('  ', x)

if __name__ == '__main__':
    main()
