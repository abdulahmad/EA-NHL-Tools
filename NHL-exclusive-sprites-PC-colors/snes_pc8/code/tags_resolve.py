"""Resolve 94S direction and orientation for GEO-52.

Abdul's human tags in Sprite-Tagger/data/94s.tags.json are FINAL and override everything.
Until he tags 94S directions, the game's animation-table facing is a provisional fallback.

Reuses GEO-54's tags_final.is_human and AWAY_DIRS when that file can be imported (it is not
on origin/main 94aec457). Tag *values* are always read from this worktree's
Sprite-Tagger/data, never from another worktree, so a parallel branch cannot leak tags.
If tags_final.py is missing, a short equivalent of is_human() is used; unify on
tags_final.py once it lands on main. Tags and frames are only read.
"""
import os, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TAG = os.path.join(ROOT, 'Sprite-Tagger')
AWAY_DIRS = frozenset(['N', 'NE', 'NW'])
FRONT_DIRS = frozenset(['E', 'SE', 'S', 'SW', 'W'])
TF = None
TF_PATH = None

def _find_tags_final():
    cands = []
    env = os.environ.get('TAGS_FINAL_SCRIPTS')
    if env: cands.append(env)
    cands += [
        os.path.join(TAG, 'scripts'),
        os.path.abspath(os.path.join(ROOT, '..', 'geo54', 'Sprite-Tagger', 'scripts')),
        '/workspace/geo54/Sprite-Tagger/scripts',
    ]
    for p in cands:
        f = os.path.join(p, 'tags_final.py')
        if os.path.isfile(f): return f
    return None

def _load_tf():
    global TF, TF_PATH, AWAY_DIRS
    path = _find_tags_final()
    if not path: return
    spec = importlib.util.spec_from_file_location('tags_final_geo52', path)
    mod = importlib.util.module_from_spec(spec)
    # tags_final loads its own DATA at import; we only take helpers from it, then ignore its cache
    spec.loader.exec_module(mod)
    TF, TF_PATH = mod, path
    if getattr(mod, 'AWAY_DIRS', None):
        AWAY_DIRS = frozenset(mod.AWAY_DIRS)

_load_tf()
_TAGS = {}

def _tags(game='94S'):
    k = game.lower()
    if k not in _TAGS:
        p = os.path.join(TAG, 'data', '%s.tags.json' % k)
        _TAGS[k] = json.load(open(p))['frames'] if os.path.isfile(p) else {}
    return _TAGS[k]

def is_human(t):
    if TF is not None: return TF.is_human(t)
    return isinstance(t, dict) and (t.get('src') == 'human' or bool(t.get('reviewed')))

def final_field(game, frame, field):
    """Same idea as tags_final.final, but the JSON is this worktree's copy."""
    t = (_tags(game).get(str(int(frame))) or {}).get(field)
    if not isinstance(t, dict) or t.get('value') in (None, ''):
        return dict(value=None, human=False, src=None, conf=0.0, auto=None, firm=False)
    h = is_human(t)
    return dict(value=t['value'], human=h, src='human' if h else t.get('src'),
                conf=1.0 if h else float(t.get('conf') or 0),
                auto=(t.get('auto') or {}).get('value') if h else t.get('value'),
                firm=h)

def resolve_direction(frame, table_facing, game='94S'):
    """(direction, src). src is 'human' or 'table-fallback'."""
    t = final_field(game, frame, 'direction')
    if t['human'] and t['value']:
        return t['value'], 'human'
    return table_facing, 'table-fallback'

def resolve_orientation(frame, game='94S'):
    t = final_field(game, frame, 'orientation')
    if t['human'] and t['value']:
        return t['value'], 'human'
    return t['value'], (t['src'] or 'none')

def faces_away(direction):
    return direction in AWAY_DIRS

def crest_allowed(direction):
    """True for E/SE/S/SW/W (chest can show a crest). False for N/NE/NW."""
    return direction in FRONT_DIRS
