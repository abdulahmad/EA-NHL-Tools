#!/usr/bin/env python3
"""Build / migrate Sprite-Tagger/data/colour_zone_map.json (version 2).

Direction is 95 PC -> 94 Genesis and 95 PC -> 94 SNES: each PC zone maps to
exactly one console zone (many PC zones may share one console zone).
reverse_priority[console] is the PC zone that supplies the colour when a
console palette is built from 95 PC.

Version 2 is migrated from the v1 console->PC file plus, on the Genesis side,
the existing palettes/pc_to_genesis_map.json (already a PC->Genesis table).
SNES mappings come only from the converted v1 data and the role-map PC lists
already stored there. Nothing new is guessed. Genesis 37 <-> PC 174 is marked
uncertain (v1 most-pixels put pants light on waist 3 light).

Re-running keeps any entry whose console no longer equals its prefill, and
keeps edited names, reverse_priority and uncertain flags. Frame pixels and
tag files are never written.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, DATA, save_json

J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
OUT = os.path.join(DATA, 'colour_zone_map.json')
ABOUT = (
    'Maps each 95 PC colour zone to one 94 Genesis (93G/94G) zone and one 94 SNES zone. '
    'Many PC zones may share one console zone. reverse_priority is which PC zone is used '
    'when recoloured the other way (console -> 95 PC). Prefills are converted from the '
    'v1 map and from palettes/pc_to_genesis_map.json; they are not new guesses. '
    'names override zones/*.json so a rename shows wherever zones are listed. '
    'Frame pixels and tags are never changed.'
)
# Known doubtful conversion (v1 Genesis #37 pants light -> PC 174 waist 3 light).
UNCERTAIN = {('G', 174, 37), ('S', None, None)}


def _int_keys(d):
    return {int(k): v for k, v in (d or {}).items() if str(k).isdigit()}


def names_from_zones(path):
    return {int(e['index']): e['name'] for e in J(path)['entries']}


def pack_entry(console, src, uncertain, previous=None):
    e = {
        'console': console,
        'prefill': console,
        'prefill_from': src,
    }
    if uncertain:
        e['uncertain'] = True
    if previous:
        # Keep a correction; refresh the prefill fields only.
        if previous.get('console') != previous.get('prefill'):
            e['console'] = previous['console']
        if 'uncertain' in previous:
            e['uncertain'] = bool(previous['uncertain'])
    return e


def migrate_v1(old, p2g, pc_names, gen_names, snes_names):
    """Convert v1 genesis_to_pc / snes_to_pc into pc_to_* + reverse_priority."""
    pc_to_g, pc_to_s = {}, {}
    pri_g, pri_s = {}, {}

    def take(block, dest, pri, sys):
        for ck, row in _int_keys(block).items():
            pc = row.get('pc')
            src = row.get('prefill_from') or 'converted from v1 colour_zone_map.json'
            if pc is not None:
                pri[ck] = int(pc)
                if str(int(pc)) not in dest:
                    unc = (sys, int(pc), ck) in UNCERTAIN or (sys == 'G' and ck == 37 and int(pc) == 174)
                    dest[str(int(pc))] = pack_entry(ck, 'v1 primary: ' + src, unc)
            # also_pc / role lists already in the v1 file: same console zone, not new guesses
            for a in (row.get('also_pc') or []):
                a = int(a)
                if str(a) in dest:
                    continue
                unc = (sys, a, ck) in UNCERTAIN or (sys == 'G' and ck == 37 and a == 174)
                dest[str(a)] = pack_entry(ck, 'v1 also_pc of console %d: %s' % (ck, src), unc)

    take(old.get('genesis_to_pc') or {}, pc_to_g, pri_g, 'G')
    take(old.get('snes_to_pc') or {}, pc_to_s, pri_s, 'S')

    # Existing official PC -> Genesis table fills PC zones the v1 file only listed as the destination.
    if p2g:
        for i, g in enumerate(p2g):
            if g is None or int(g) < 0:
                continue
            g = int(g)
            key = str(i)
            if key in pc_to_g:
                continue
            unc = (g == 37 and i == 174)
            pc_to_g[key] = pack_entry(g, 'palettes/pc_to_genesis_map.json', unc)
            pri_g.setdefault(g, i)

    return pc_to_g, pc_to_s, pri_g, pri_s


def merge_previous_v2(prev, dest_key, built):
    old = prev.get(dest_key) or {}
    out = dict(built)
    for k, row in _int_keys(old).items():
        key = str(k)
        if key in out:
            out[key] = pack_entry(out[key]['prefill'], out[key]['prefill_from'],
                                  out[key].get('uncertain'), row)
        elif row.get('console') != row.get('prefill'):
            # User added or edited a zone the tables do not prefill; keep it.
            out[key] = row
    return out


def main():
    old = {}
    if os.path.isfile(OUT):
        try:
            old = json.load(open(OUT, encoding='utf-8'))
        except Exception:
            old = {}

    p2g = J('palettes', 'pc_to_genesis_map.json')['map']
    pc_names = names_from_zones(os.path.join('zones', 'pc95.json'))
    gen_names = names_from_zones(os.path.join('zones', 'genesis94.json'))
    snes_file = names_from_zones(os.path.join('zones', 'snes94.json'))
    # Prefer confirmed SNES role names stored in the v1 file, then zone file.
    snes_names = dict(snes_file)
    if (old.get('version') or 0) <= 1:
        for k, row in _int_keys(old.get('snes_to_pc') or {}).items():
            if row.get('name'):
                snes_names[k] = row['name']

    if (old.get('version') or 0) >= 2 and old.get('pc_to_genesis') is not None:
        pc_to_g = merge_previous_v2(old, 'pc_to_genesis', old.get('pc_to_genesis') or {})
        pc_to_s = merge_previous_v2(old, 'pc_to_snes', old.get('pc_to_snes') or {})
        # Re-run should not wipe the file; only fill gaps from tables if someone deleted the maps.
        pri_g = {int(k): int(v) for k, v in (old.get('reverse_priority', {}).get('genesis') or {}).items()}
        pri_s = {int(k): int(v) for k, v in (old.get('reverse_priority', {}).get('snes') or {}).items()}
    else:
        pc_to_g, pc_to_s, pri_g, pri_s = migrate_v1(old, p2g, pc_names, gen_names, snes_names)

    def name_block(base, prev_key):
        out = {str(k): v for k, v in base.items()}
        for k, v in ((old.get('names') or {}).get(prev_key) or {}).items():
            if v:
                out[str(k)] = v
        # stable numeric order
        return {str(k): out[str(k)] for k in sorted(int(x) for x in out)}

    # Default names from the zone files (and SNES role names). User edits in the
    # previous file win. 93G shares the Genesis names (same palette).
    names = {
        '95PC': name_block(pc_names, '95PC'),
        '94G': name_block(gen_names, '94G'),
        '94S': name_block(snes_names, '94S'),
    }

    def sort_map(m):
        return {str(k): m[str(k)] for k in sorted(int(x) for x in m)}

    data = {
        'format': 'nhl-colour-zone-map',
        'version': 2,
        'about': ABOUT,
        'produced_by': 'scripts/build_colour_zone_map.py',
        'palettes': {
            'pc': 'zones/pc95.json (colours from abdul_palette_complete.act)',
            'genesis': 'palettes/abdul_genesis_fight_psd.json',
            'snes': 'palettes/snes94_guide.json',
        },
        'pc_to_genesis': sort_map(pc_to_g),
        'pc_to_snes': sort_map(pc_to_s),
        'reverse_priority': {
            'genesis': {str(k): pri_g[k] for k in sorted(pri_g)},
            'snes': {str(k): pri_s[k] for k in sorted(pri_s)},
        },
        'names': names,
    }
    save_json(OUT, data)

    def count(block):
        n = sum(1 for e in block.values() if e.get('console') is not None)
        unc = sum(1 for e in block.values() if e.get('uncertain'))
        return n, len(block), unc
    g, gn, ge = count(data['pc_to_genesis'])
    s, sn, se = count(data['pc_to_snes'])
    print('wrote', os.path.relpath(OUT, ROOT),
          'pc->genesis %d/%d mapped (%d uncertain), pc->snes %d/%d mapped (%d uncertain)' % (g, gn, ge, s, sn, se))
    print('reverse_priority genesis', len(data['reverse_priority']['genesis']),
          'snes', len(data['reverse_priority']['snes']))


if __name__ == '__main__':
    main()
