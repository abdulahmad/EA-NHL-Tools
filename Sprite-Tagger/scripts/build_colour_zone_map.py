#!/usr/bin/env python3
"""Prefill Sprite-Tagger/data/colour_zone_map.json.

Each 94S and Genesis (93G / 94G) colour index maps to one 95 PC zone. Values come
from tables already in the repo (zone_map.json role and most-pixels maps, the
backport guide map, the inverse of pc_to_genesis_map.json). Nothing is guessed:
an index without a table entry is left unmapped (pc is null) for Abdul to fill
in the Colour map view.

Re-running keeps any entry whose pc no longer equals its prefill (a correction
in the tagger). Frame pixels and tag files are never written.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, DATA, save_json

J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
OUT = os.path.join(DATA, 'colour_zone_map.json')
ABOUT = (
    'Maps each 94S and Genesis (93G/94G) colour index to one 95 PC zone. '
    'Prefills come from palettes/zone_map.json, palettes/pc_to_genesis_map.json '
    'and the 94G to 95 PC guide map. Abdul corrects them in the Colour map view. '
    'Frame pixels and tags are never changed.'
)


def _int_keys(d):
    return {int(k): v for k, v in d.items() if str(k).isdigit()}


def names_from_zones(path):
    return {e['index']: e['name'] for e in J(path)['entries']}


def collect_sources():
    zmap = J('palettes', 'zone_map.json')
    p2g = J('palettes', 'pc_to_genesis_map.json')['map']
    inv = {}
    for i, g in enumerate(p2g):
        if g is not None and int(g) >= 0:
            inv.setdefault(int(g), []).append(i)
    guide = {}
    gp = os.path.join(ROOT, '..', 'NHL-exclusive-sprites-PC-colors',
                      'samples_round2', 'genesis_to_pc_guide_map.json')
    if os.path.isfile(gp):
        guide = {int(k): v for k, v in json.load(open(gp, encoding='utf-8')).items()}
    return zmap, inv, guide


def snes_name(idx, zmap, snes_zones):
    for key in ('snes_confirmed_roles', 'pc_to_snes_role_map',
                'stripe_role_map', 'helmet_role_map', 'pants_role_map',
                'socks_base_role_map'):
        block = zmap.get(key) or {}
        e = block.get(str(idx)) or block.get(idx)
        if isinstance(e, dict) and e.get('role'):
            return e['role']
        if isinstance(e, str) and key == 'snes_confirmed_roles' and idx != 'note':
            return e
    return snes_zones.get(idx, 'index %d' % idx)


def also_from(obj):
    if not isinstance(obj, dict):
        return []
    out = []
    if obj.get('reverse_pc'):
        out.extend(int(x) for x in obj['reverse_pc'])
    pc = obj.get('pc')
    if isinstance(pc, dict):
        for v in pc.values():
            if isinstance(v, list):
                out.extend(int(x) for x in v)
            elif isinstance(v, int):
                out.append(v)
    elif isinstance(pc, list):
        out.extend(int(x) for x in pc)
    if obj.get('pc_representative') is not None:
        out.append(int(obj['pc_representative']))
    # unique, stable order
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x); uniq.append(x)
    return uniq


def pick_snes(idx, zmap, most, guide):
    """Return (pc, prefill_from, also_pc) for a SNES index. pc may be None."""
    def role(key, field='pc'):
        block = zmap.get(key) or {}
        e = block.get(str(idx)) or block.get(idx)
        if not isinstance(e, dict):
            return None, [], None
        also = also_from(e)
        if e.get('pc_representative') is not None:
            return int(e['pc_representative']), also, 'zone_map.%s' % key
        v = e.get(field)
        if isinstance(v, int):
            return v, also, 'zone_map.%s' % key
        if isinstance(v, list) and v:
            return int(v[0]), also, 'zone_map.%s' % key
        return None, also, None

    for key in ('pc_to_snes_role_map', 'helmet_role_map', 'pants_role_map',
                'socks_base_role_map'):
        pc, also, src = role(key)
        if pc is not None:
            return pc, src, also

    # Locked black: SNES 34 is outline / gloves / boots, same as PC 0.
    if idx == 34:
        return 0, 'locked black (zone_map / SNES 34)', [0]

    # Confirmed SNES -> Genesis role, then Genesis -> PC.
    r = (zmap.get('snes_from_genesis_role_map') or {}).get(str(idx))
    if isinstance(r, dict) and r.get('genesis') is not None:
        g = int(r['genesis'])
        if g in most:
            return int(most[g]), 'zone_map.snes_from_genesis_role_map + genesis_to_pc_most_pixels', []

    # Census SNES -> Genesis, then Genesis -> PC.
    s2g = (zmap.get('snes_to_genesis') or {}).get(str(idx))
    if isinstance(s2g, dict) and s2g.get('genesis') is not None:
        g = int(s2g['genesis'])
        if g in most:
            return int(most[g]), 'zone_map.snes_to_genesis + genesis_to_pc_most_pixels', []

    if idx in most:
        return int(most[idx]), 'zone_map.genesis_to_pc_most_pixels (same index)', []
    if idx in guide and guide[idx].get('dominant') is not None:
        return int(guide[idx]['dominant']), 'genesis_to_pc_guide_map', []
    return None, None, []


def pick_genesis(idx, most, guide, inv):
    if idx in most:
        also = []
        if idx in guide:
            also = [int(guide[idx]['dominant'])] + [int(p) for p, _s in (guide[idx].get('others') or [])]
        if idx in inv:
            also = also + inv[idx]
        seen, uniq = set(), []
        for x in also:
            if x not in seen:
                seen.add(x); uniq.append(x)
        return int(most[idx]), 'zone_map.genesis_to_pc_most_pixels', uniq
    if idx in guide and guide[idx].get('dominant') is not None:
        return int(guide[idx]['dominant']), 'genesis_to_pc_guide_map', []
    if idx in inv:
        # Prefer a named player zone (128-191, or stock 0/8/28/82/88/133-140) over crest/identity.
        cands = inv[idx]
        prefer = [i for i in cands if (128 <= i <= 191) or i in (0, 1, 8, 28, 82, 88)]
        pc = prefer[0] if prefer else cands[0]
        return int(pc), 'palettes/pc_to_genesis_map.json inverse', cands
    return None, None, []


def entry(name, pc, src, also, previous=None):
    e = {
        'name': name,
        'pc': pc,
        'prefill': pc,
        'prefill_from': src,
    }
    if also:
        # Keep only named player / stock zones in also_pc (drop crest and identity ramps).
        keep = lambda x: x != pc and ((128 <= x <= 191) or x in (0, 1, 8, 28, 31, 82, 88, 99, 100))
        extra = [x for x in also if keep(x)]
        if extra:
            e['also_pc'] = extra
    if previous and previous.get('pc') != previous.get('prefill'):
        # Keep Abdul's correction; refresh the prefill fields only.
        e['pc'] = previous['pc']
        if 'also_pc' in previous and 'also_pc' not in e:
            e['also_pc'] = previous['also_pc']
    return e


def main():
    zmap, inv, guide = collect_sources()
    most = {int(k): int(v) for k, v in (zmap.get('genesis_to_pc_most_pixels') or {}).items()}
    gen_zones = names_from_zones(os.path.join('zones', 'genesis94.json'))
    snes_zones = names_from_zones(os.path.join('zones', 'snes94.json'))

    old = {}
    if os.path.isfile(OUT):
        try:
            old = json.load(open(OUT, encoding='utf-8'))
        except Exception:
            old = {}

    def build(kind, indices, picker, namer, old_key):
        prev = _int_keys((old.get(old_key) or {}))
        out = {}
        for idx in indices:
            if idx == 0:
                continue  # transparent; not a mappable zone
            pc, src, also = picker(idx)
            out[str(idx)] = entry(namer(idx), pc, src, also, prev.get(idx))
        return out

    gen_idx = sorted({e['index'] for e in J('zones', 'genesis94.json')['entries']})
    snes_idx = sorted({e['index'] for e in J('zones', 'snes94.json')['entries']})

    data = {
        'format': 'nhl-colour-zone-map',
        'version': 1,
        'about': ABOUT,
        'produced_by': 'scripts/build_colour_zone_map.py',
        'palettes': {
            'pc': 'zones/pc95.json (colours from abdul_palette_complete.act)',
            'genesis': 'palettes/abdul_genesis_fight_psd.json',
            'snes': 'palettes/snes94_guide.json',
        },
        'genesis_to_pc': build(
            'G', gen_idx,
            lambda i: pick_genesis(i, most, guide, inv),
            lambda i: gen_zones.get(i, 'index %d' % i),
            'genesis_to_pc'),
        'snes_to_pc': build(
            'S', snes_idx,
            lambda i: pick_snes(i, zmap, most, guide),
            lambda i: snes_name(i, zmap, snes_zones),
            'snes_to_pc'),
    }
    save_json(OUT, data)
    def count(block):
        n = sum(1 for e in block.values() if e.get('pc') is not None)
        edited = sum(1 for e in block.values() if e.get('pc') != e.get('prefill'))
        return n, len(block), edited
    g, gn, ge = count(data['genesis_to_pc'])
    s, sn, se = count(data['snes_to_pc'])
    print('wrote', os.path.relpath(OUT, ROOT),
          'genesis %d/%d mapped (%d edited), snes %d/%d mapped (%d edited)' % (g, gn, ge, s, sn, se))


if __name__ == '__main__':
    main()
