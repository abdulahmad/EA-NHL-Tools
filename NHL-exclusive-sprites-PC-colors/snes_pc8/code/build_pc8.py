"""GEO-52: the 94 SNES-only animations in 95 PC style, laid out over the game's 8 facings.

Scope (after Abdul t1813u): SPAcelebrate, SPApump2, SPAstanley, the four board checks and
the two bench checks. SPApump and SPAunused1-3 are out of scope (no routine starts them).
Board/bench NE/SE/SW/NW reuse the paired lists exactly as frames94s.asm does; no new art.

Inputs (committed in EA-NHL-Tools or the NHL94SNES disassembly; nothing here is written back):
  NHL94SNES src/data/frames94s.asm (origin/main)   animation tables (spa94s.py)
  snes_to_pc/out/snes_exclusive_list.csv, out/all/pc_idx
  Sprite-Tagger data/frame_matches.json, data/94s.tags.json, data/anim_map.json
  Sprite-Tagger frames/95pc.frames.json, frames/94s.anim.frames.json (preview only)

Writes ../out/frames_pc8.csv, ../out/playback_pc8.csv, ../out/direction_lock.json.
"""
import os, sys, csv, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import spa94s, tags_resolve as TR
ROOT = os.path.abspath(HERE + '/../../..')
EX = ROOT + '/NHL-exclusive-sprites-PC-colors'
TAG = ROOT + '/Sprite-Tagger'
OUT = os.path.abspath(HERE + '/../out'); os.makedirs(OUT, exist_ok=True)
DIRS = spa94s.DIRS
TARGET = ['SPAcelebrate', 'SPApump2', 'SPAstanley',
          'SPAboardfront', 'SPAboardback', 'SPAboardright', 'SPAboardleft',
          'SPAbenchcheckr', 'SPAbenchcheckl']
# SNES 813 is in SPApump2 W and is a census match to 95 PC 1104 (shot block), score 0.708, mirrored.
FLAGGED_MATCHES = {813: dict(pc=1104, score=0.708, mirrored=1,
                             why='census match to 95 PC #1104 (SPFshotblock / PCSPA@10474), score 0.708, mirrored; SNES frame is a pump2 pose. Please check.')}

def load():
    T, E = spa94s.parse(); R = spa94s.resolved(T)
    rows = {int(r['frame']): r for r in csv.DictReader(open(EX + '/snes_to_pc/out/snes_exclusive_list.csv'))}
    fm = json.load(open(TAG + '/data/frame_matches.json'))['games']['94S']
    tags = json.load(open(TAG + '/data/94s.tags.json'))['frames']
    links = [l for l in json.load(open(TAG + '/data/anim_map.json'))['links']
             if l['state'] == 'approved' and '94S|' in (l['a'] + l['b'])]
    return T, E, R, rows, fm, tags, links

def human(tags, f, layer):
    t = tags.get(str(f), {}).get(layer)
    return t['value'] if t and TR.is_human(t) else None

def source_of(f, rows, fm):
    if f in rows and rows[f]['category'] != 'non-player':
        return ('snes_excl_clear' if rows[f]['exclusive'] == 'True' else 'snes_excl_ambiguous'), None, 0
    if str(f) in fm['95PC']:
        p, s, m = fm['95PC'][str(f)]; return 'real_95pc', int(p), int(m)
    if str(f) in fm['94G']:
        return '94g_match_only', int(fm['94G'][str(f)][0]), 0
    return 'unknown', None, 0

def analyse():
    T, E, R, rows, fm, tags, links = load()
    linked95 = {l['a'].split('|')[2] for l in links if l['b'].startswith('95PC|') and l['a'].startswith('94S|spa')}
    lock = {}; frames = []; play = []
    for a in TARGET:
        r = R[a]; labs = [x[1] for x in r]
        share = collections.defaultdict(list)
        for d, x in enumerate(r): share[x[1]].append(DIRS[d])
        lock[a] = dict(line=T[a]['line'], attr_loops=bool(T[a]['attr'] & 1), slots=labs,
                       distinct_lists=len(set(l for l in labs if not l.startswith('SPA'))),
                       linked_95pc=a in linked95,
                       lists={lab: dict(line=T[a]['list_line'][lab], facings=share[lab],
                                        frames=[f for f, t in T[a]['lists'][lab]],
                                        ticks=[abs(t) for f, t in T[a]['lists'][lab]])
                              for lab in T[a]['lists']})
        for d, (kind, lab, lst) in enumerate(r):
            table_facing = DIRS[d]
            if kind != 'list':
                frames.append(dict(spa=a, facing=table_facing, dir=d, list=lab, shared_with='',
                                   step='', frame='', source='slot names another SPA', pc_frame='',
                                   mirrored='', human_class='', human_direction='', human_orientation='',
                                   resolved_dir='', dir_src='', away='', crest_rule='', flag=''))
                continue
            seen = []
            for k, (f, t) in enumerate(lst):
                play.append(dict(spa=a, facing=table_facing, dir=d, list=lab, pos=k, frame=f, ticks=abs(t), ends=int(t < 0)))
                if f not in seen: seen.append(f)
            fac = share[lab]
            for st, f in enumerate(seen):
                src, p, m = source_of(f, rows, fm)
                rd, dsrc = TR.resolve_direction(f, table_facing)
                ori, osrc = TR.resolve_orientation(f)
                allow = TR.crest_allowed(rd)
                if src == 'real_95pc':
                    rule = 'leave real 95 PC pixels unchanged'
                elif allow:
                    rule = 'add crest (front/side, converted)'
                else:
                    rule = 'no crest (away, converted)'
                flag = ''
                if f in FLAGGED_MATCHES:
                    flag = FLAGGED_MATCHES[f]['why']
                frames.append(dict(
                    spa=a, facing=table_facing, dir=d, list=lab,
                    shared_with=' '.join(x for x in fac if x != table_facing),
                    step=st, frame=f, source=src,
                    pc_frame='' if p is None else p,
                    mirrored=m if src == 'real_95pc' else '',
                    human_class=human(tags, f, 'class') or '',
                    human_direction=human(tags, f, 'direction') or '',
                    human_orientation=human(tags, f, 'orientation') or '',
                    resolved_dir=rd, dir_src=dsrc,
                    away='yes' if TR.faces_away(rd) else 'no',
                    crest_rule=rule, flag=flag))
    return T, E, R, rows, fm, tags, links, lock, frames, play

if __name__ == '__main__':
    T, E, R, rows, fm, tags, links, lock, frames, play = analyse()
    keys = ['spa', 'facing', 'dir', 'list', 'shared_with', 'step', 'frame', 'source', 'pc_frame',
            'mirrored', 'human_class', 'human_direction', 'human_orientation',
            'resolved_dir', 'dir_src', 'away', 'crest_rule', 'flag']
    os.makedirs(OUT, exist_ok=True)
    with open(OUT + '/frames_pc8.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, keys); w.writeheader()
        [w.writerow({k: f.get(k, '') for k in keys}) for f in frames]
    with open(OUT + '/playback_pc8.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(play[0])); w.writeheader(); [w.writerow(p) for p in play]
    meta = dict(source='NHL94SNES %s %s %s' % (spa94s.REF, spa94s.commit(), spa94s.PATH),
                tags_final=TR.TF_PATH, away_dirs=sorted(TR.AWAY_DIRS),
                flagged_matches=FLAGGED_MATCHES, anims=lock)
    json.dump(meta, open(OUT + '/direction_lock.json', 'w'), indent=1)
    u = {}
    for f in frames:
        if f['frame'] != '': u.setdefault(int(f['frame']), f)
    print('tags_final', TR.TF_PATH)
    print('unique frames', len(u), collections.Counter(f['source'] for f in u.values()))
    print('dir_src', collections.Counter(f['dir_src'] for f in frames if f['frame'] != ''))
    print('human direction tags used', sum(1 for f in frames if f.get('dir_src') == 'human'))
    for a in TARGET:
        uu = {f['frame']: f['source'] for f in frames if f['spa'] == a and f['frame'] != ''}
        print(a, len(uu), collections.Counter(uu.values()))
    # real 95 PC cells that face away and (we will leave) may hold a crest
    away_real = [f for f in frames if f['source'] == 'real_95pc' and f['away'] == 'yes']
    print('away-facing real 95 PC cells', len(away_real))
