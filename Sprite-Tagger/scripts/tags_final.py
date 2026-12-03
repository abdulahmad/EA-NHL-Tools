#!/usr/bin/env python3
"""tags_final: Abdul's tags are FINAL (3 Dec 2026). One resolver for every consumer of direction / orientation / class / links.

Rule: a field whose tag has src == 'human' (or reviewed == true; in the data every human tag has both) is final and is returned as is,
nothing may override it. Auto / table / model / shape / ambiguous values only fill frames that Abdul has not tagged. Links: an
animation-map link whose state is 'approved' or 'rejected' is Abdul's decision (he approved the 'suggestion' ones with a click);
state 'suggested' is an auto guess. Tags and frames are only READ here.

    from tags_final import final, direction, orientation, klass, faces_away, human_frame_pairs, rejected
    final('94G', 770, 'direction')  -> dict(value='N', human=True, src='human', conf=1.0, auto='N' ...)
    direction('94G', 770)           -> 'N' (human first, then the existing auto value; None when the frame has no tag)
    faces_away('94G', 770)          -> True   (final direction in AWAY_DIRS: no crest is visible)
Game keys: '93G' '94G' '94S' '95PC' (any case); frame numbers in the game's own numbering (95 PC from 0, consoles from 1).
"""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); DATA = os.path.join(ROOT, 'data')
DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
FIELDS = ('direction', 'orientation', 'class')
# directions in which the chest crest is never visible. Measured on Abdul's 95 PC tags (validate_crest_rule.py): N, NE and NW
# human-tagged player frames hold 0 crest pixels (index 192-244) in 40 frames, E/SE/S/SW/W hold 1 to 3 % crest pixels.
AWAY_DIRS = frozenset(['N', 'NE', 'NW'])
# tagger compass -> the old final3m orientation table numbering (0 = down the screen ... 4 = up, clockwise)
OLD_DIR = {'S': 0, 'SE': 1, 'E': 2, 'NE': 3, 'N': 4, 'NW': 5, 'W': 6, 'SW': 7}
_C = {}
def _g(game): return str(game).lower()
def _tags(game):
    k = ('tags', _g(game))
    if k not in _C: _C[k] = json.load(open(os.path.join(DATA, '%s.tags.json' % _g(game))))['frames']
    return _C[k]
def is_human(t):
    return isinstance(t, dict) and (t.get('src') == 'human' or bool(t.get('reviewed')))
def final(game, frame, field):
    """Resolved tag. human=True means final. value is None when the frame has no usable tag."""
    t = (_tags(game).get(str(int(frame))) or {}).get(field)
    if not isinstance(t, dict) or t.get('value') in (None, ''):
        return dict(value=None, human=False, src=None, conf=0.0, auto=None, firm=False)
    h = is_human(t); au = (t.get('auto') or {}).get('value') if h else t.get('value')
    src = t.get('src')
    return dict(value=t['value'], human=h, src='human' if h else src, conf=1.0 if h else float(t.get('conf') or 0),
                auto=au, firm=h or src in ('table', 'model', 'shape', 'table-name') and float(t.get('conf') or 0) >= 0.9)
def value(game, frame, field): return final(game, frame, field)['value']
def direction(game, frame): return value(game, frame, 'direction')
def orientation(game, frame): return value(game, frame, 'orientation')
def klass(game, frame): return value(game, frame, 'class')
def is_final(game, frame, field): return final(game, frame, field)['human']
def faces_away(game, frame):
    """True / False from the final direction; None when the frame has no direction."""
    d = direction(game, frame)
    return None if d is None else d in AWAY_DIRS
def disagreements(game, field):
    """frames where Abdul's value differs from the auto value stored next to it: {frame: (human, auto)}"""
    out = {}
    for f, e in _tags(game).items():
        t = e.get(field)
        if is_human(t) and (t.get('auto') or {}).get('value') not in (None, t['value']): out[int(f)] = (t['value'], t['auto']['value'])
    return out

# ---- links ---------------------------------------------------------------------------------------------------------
def _anim_map():
    if 'am' not in _C: _C['am'] = json.load(open(os.path.join(DATA, 'anim_map.json')))
    return _C['am']
def human_links(kind=None):
    """links Abdul decided: state approved or rejected (not 'suggested')."""
    return [l for l in _anim_map()['links'] if l['state'] in ('approved', 'rejected') and (kind is None or l['kind'] == kind)]
def _node(n):
    g, k, i = n.split('|', 2); return g, k, i
def _anims(game):
    k = ('an', _g(game))
    if k not in _C: _C[k] = {a['name']: a for a in json.load(open(os.path.join(DATA, 'anims_%s.json' % _g(game))))['anims']}
    return _C[k]
def human_frame_pairs():
    """{(gameA, frameA): [(gameB, frameB, 'approved SPA link')]} both directions. Frame links are paired slot by slot (same facing,
    same step) in two Abdul-approved linked animations; only when both animations have the same facings and step counts."""
    if 'hp' in _C: return _C['hp']
    out = {}
    for l in human_links():
        pairs = []
        if l['kind'] == 'frame':
            ga, _, fa = _node(l['a']); gb, _, fb = _node(l['b']); pairs.append((ga, int(fa), gb, int(fb)))
        elif l['kind'] == 'spa':
            ga, _, na = _node(l['a']); gb, _, nb = _node(l['b'])
            A = _anims(ga).get(na); B = _anims(gb).get(nb)
            if not A or not B or set(A['dirs']) != set(B['dirs']): continue
            if any(len(A['dirs'][d]['f']) != len(B['dirs'][d]['f']) for d in A['dirs']): continue
            for d in A['dirs']:
                for fa, fb in zip(A['dirs'][d]['f'], B['dirs'][d]['f']): pairs.append((ga, int(fa), gb, int(fb)))
        if l['state'] != 'approved': continue
        for ga, fa, gb, fb in pairs:
            for a, b in (((ga, fa), (gb, fb)), ((gb, fb), (ga, fa))):
                lst = out.setdefault((a[0].upper(), a[1]), [])
                if (b[0].upper(), b[1], l['kind']) not in lst: lst.append((b[0].upper(), b[1], l['kind']))
    _C['hp'] = out; return out
def rejected(game_a, frame_a, game_b, frame_b):
    """True when Abdul rejected a link that covers this frame pair (frame link or the SPA pair the frames sit in)."""
    for l in human_links():
        if l['state'] != 'rejected': continue
        ga, ka, ia = _node(l['a']); gb, kb, ib = _node(l['b'])
        if {ga.upper(), gb.upper()} != {game_a.upper(), game_b.upper()}: continue
        if l['kind'] == 'frame':
            fa, fb = (int(ia), int(ib)) if ga.upper() == game_a.upper() else (int(ib), int(ia))
            if (fa, fb) == (frame_a, frame_b): return True
    return False
def linked(game, frame):
    """Abdul-approved partner frames of (game, frame): [(game2, frame2, kind)]"""
    return human_frame_pairs().get((game.upper(), int(frame)), [])
