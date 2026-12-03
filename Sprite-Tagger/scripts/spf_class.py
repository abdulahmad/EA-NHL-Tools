#!/usr/bin/env python3
"""Auto class (player / goalie / exclude) from the game's SPF group.

Human or reviewed class tags are never overwritten. Used by build_tags.py and
build_exclusives.py, and can be applied to the existing tag files (tags only).
"""
import json, os, collections, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, DATA, is_human, save_json, load_tags, GAMES, load_frames

# Exact names, compared case-insensitively. SPFgoal is the net/cage, not a goalie.
GOALIE_SPF = {
    'SPFGoalie', 'SPFgoalie', 'SPFgoalie95', 'SPFgready', 'SPFgdive', 'SPFglovel2',
    'SPFghighr', 'SPFslamtop', 'SPFslambot', 'SPFgwall',
    'SPFgpoke', 'SPFgcover', 'SPFgbutterfly', 'SPFgsprawll', 'SPFgsprawlr',
    'SPFgoaliepoke', 'SPFgokneehold', 'SPFgofallback', 'SPFgofallglove', 'SPFgofallstick',
    'SPFgofall', 'SPFgcover2', 'SPFgoalieknee',
}
EXCLUDE_SPF = {
    'SPFref', 'SPFrefui', 'SPFref95', 'SPFmouse', 'SPFarrow', 'SPFdosarrow', 'SPFpad',
    'SPFreplay', 'SPFpuck', 'SPFnet', 'SPFgoal', 'SPFsiren', 'SPFSiren',
    'SPFglass', 'SPFbglass', 'SPFgloves', 'SPFsmallfont', 'SPFbigfont',
    'SPFzamboni', 'SPFhat', 'SPFhatshadow',
}
_GOALIE = {n.lower() for n in GOALIE_SPF}
_EXCL = {n.lower() for n in EXCLUDE_SPF}

def load_anims(game):
    # file stem is 93g / 94g / 94s / 95pc
    stem = {'94G': '94g', '93G': '93g', '94S': '94s', '95PC': '95pc'}[game]
    return json.load(open(os.path.join(DATA, 'anims_%s.json' % stem)))

def spf_names(anims, f):
    return [s['name'] for s in (anims.get('spf') or []) if s['start'] <= f <= s['end']]

def class_from_spf_name(name):
    """(value, conf, why) for one SPF group name."""
    if not name:
        return None
    n = name.lower()
    if n in _GOALIE or 'goalie' in n:
        return 'goalie', 0.95, 'SPF group %s' % name
    if n in _EXCL:
        return 'exclude', 0.95, 'SPF group %s' % name
    # leftover SPFg* names (not glass / the net) are goalie
    if n.startswith('spfg') and n not in ('spfglass', 'spfgoal', 'spfgate'):
        return 'goalie', 0.95, 'SPF group %s' % name
    return 'player', 0.95, 'SPF group %s' % name

def class_from_spf(anims, f, opaque=None):
    """Auto class for frame f. Empty sprites (no opaque pixels) are exclude."""
    if opaque is False:
        return 'exclude', 0.99, 'empty frame'
    names = spf_names(anims, f)
    if not names:
        return None
    # ranges should not overlap; if they do, goalie wins over player, exclude over both
    ranked = [class_from_spf_name(n) for n in names]
    ranked = [r for r in ranked if r]
    if not ranked:
        return None
    order = {'exclude': 0, 'goalie': 1, 'player': 2}
    return min(ranked, key=lambda r: order[r[0]])

def apply_auto_class(games=None):
    """Rewrite auto (non-human) class tags from the SPF group. Returns before/after counts."""
    out = {}
    for game in games or ('95PC', '94G', '94S', '93G'):
        anims = load_anims(game)
        tags = load_tags(game)
        frames = None
        try:
            frames = load_frames(game)
        except Exception:
            frames = {}
        tr = None
        # transparent from first loaded array is not stored; use GAMES + frames file
        fr_path = os.path.join(ROOT, 'frames', GAMES[game]['frames'])
        tr = json.load(open(fr_path))['transparent'] if os.path.exists(fr_path) else GAMES[game]['transparent']
        before = collections.Counter()
        after = collections.Counter()
        changed = []
        human_kept = 0
        for fs, e in tags['frames'].items():
            f = int(fs)
            cl = e.get('class') or {}
            prev = (cl.get('value'), 'human' if is_human(cl) else 'auto')
            before[prev] += 1
            if is_human(cl):
                human_kept += 1
                after[prev] += 1
                continue
            opaque = None
            if f in (frames or {}):
                a = frames[f]
                opaque = bool((a != tr).any())
            got = class_from_spf(anims, f, opaque=opaque)
            if not got:
                after[prev] += 1
                continue
            val, conf, why = got
            new = {'value': val, 'src': 'auto', 'conf': conf, 'why': why}
            if (cl.get('value'), cl.get('src'), cl.get('why')) != (new['value'], new['src'], new['why']) or cl.get('conf') != new['conf']:
                e['class'] = new
                changed.append((f, cl.get('value'), val, why, ','.join(spf_names(anims, f))))
            after[(e['class']['value'], 'auto')] += 1
        save_json(os.path.join(DATA, GAMES[game]['tags']), tags)
        out[game] = dict(before=dict(before), after=dict(after), human_kept=human_kept,
                         changed=len(changed), changes=changed)
        print(game, 'human_kept', human_kept, 'changed', len(changed), 'before', dict(before), 'after', dict(after))
    return out

if __name__ == '__main__':
    apply_auto_class()
