"""Build palettes/snes94_guide.json in the style of Abdul's Genesis guide palette.

Locked SNES indices 0, 2, 7, 14 and 15 keep the game colour (identical in all 56 team palettes;
source: setplayercolors.asm SetTeamColors copies Home/AwayUniformPalettes into CGRAM rows 12/13).

Every other index is coloured from Abdul's Genesis guide (palettes/abdul_genesis_fight_psd.json),
or a brightness step of that hue, not a new hue: zone_map.json where the SNES -> Genesis mapping
is strong or corroborated, and Abdul's confirmed roles plus team-palette / spatial role analysis
to group light, medium and dark of the same part. One hue per part; shade steps are brightness
of that hue, so the sprite still looks normally shaded and each zone stays distinct enough to
tell apart.

Census-ambiguous indices 33 and 36 are no longer marked guess: Abdul confirmed 33 = skate
blade and 36 = pants (after the sample 40 overlay on frames 194 and 54). 34 is still the
locked black; its role label is skate / stick tape (also outline, gloves, boots and eyes
on some frames). Env: NHL94SNES_DIR (default
/workspace/NHL94SNES)."""
import os, sys, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
SN = os.environ.get('NHL94SNES_DIR', '/workspace/NHL94SNES')
PALS = os.path.join(SN, 'Extracted/data/gfx/Pals')
LOCKED_SRC = ('same colour in all 56 Home/AwayUniformPalettes entries '
              '(Extracted/data/gfx/Pals/<team>h.pal, <team>v.pal), copied to CGRAM rows 12/13 by '
              'SetTeamColors in src/routines/setup/setplayercolors.asm')
# Abdul Genesis jersey / colour-C blues are (n, n, 252) at 36-unit steps: 36, 72, 108, 144.
# 35 and 37 must be distinct from 43 and from each other, so the ramp continues to 180 and
# inserts 126 (between Genesis 43 and 44) for socks.
BLUE = {36: [36, 36, 252], 72: [72, 72, 252], 108: [108, 108, 252],
        126: [126, 126, 252], 144: [144, 144, 252], 180: [180, 180, 252]}

def rgb(w):
    return [(w & 31) * 255 // 31, ((w >> 5) & 31) * 255 // 31, ((w >> 10) & 31) * 255 // 31]

def main():
    files = sorted(f for f in os.listdir(PALS) if f.endswith(('h.pal', 'v.pal')) and len(f) <= 8)
    P = {f[:-4]: [rgb(w) for w in struct.unpack('<16H', open(os.path.join(PALS, f), 'rb').read())] for f in files}
    assert len(P) == 56, len(P)
    vals = [{tuple(p[i]) for p in P.values()} for i in range(16)]
    locked = {i for i in range(16) if len(vals[i]) == 1}
    assert locked == {0, 2, 7, 14, 15}, locked
    stock = {i: list(next(iter(vals[i]))) for i in locked}
    abdul = {int(k): list(v) for k, v in json.load(open(os.path.join(ROOT, 'palettes/abdul_genesis_fight_psd.json')))['colours'].items()}
    zm = json.load(open(os.path.join(ROOT, 'palettes/zone_map.json')))
    s2g = zm['snes_to_genesis']
    # Role + shade assignments. No remaining colour guesses.
    #   Abdul Genesis: 33 skate (36,36,36); 34 black; 35/36/37 pants dark/med/light greys 72/108/144;
    #   38/39 skin; 40/41 ramp B dark/light greys 180/216; 42 colour C (36,36,252) — the Genesis
    #   yoke colour (95 PC yoke 1 and yoke 2 map to Genesis 42; yoke 3 / yoke corner map to 41);
    #   43/44/45 jersey med/light/dark blues 108/144/72; 46 stick; 47 shadow.
    asg = {
        1: dict(rgb=abdul[33], role='skate blade', shade='dark', part='skate',
                guess=False, genesis_colour=33,
                source='Abdul confirmed 33 = skate blade (after sample 40 overlay, frames 194 and 54). zone_map lists 33 as census-ambiguous (overlap 0.20 with Genesis 33). The index sits on the blades, neighbouring the locked black (34). Colour is Abdul Genesis 33 (36,36,36), not the in-game light grey.'),
        3: dict(rgb=BLUE[180], role='sleeves / torso light', shade='light', part='jersey / sleeves / socks',
                guess=False, genesis_colour=None, derived_from='Abdul Genesis jersey blue ramp, step 180',
                source='zone_map 35 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Spatially the sleeves and sides of the torso. In team palettes 35 equals jersey light (44) in 55/56 cases, so the guide uses a light step of the same jersey blue. RGB (180,180,252) continues Abdul\'s (n,n,252) 36-unit ramp past Genesis 44 (144,144,252), so 35 is clearly brighter than jersey medium 43 (108,108,252) and jersey light 44, and stays off the grey stripe colours.'),
        4: dict(rgb=abdul[35], role='pants', shade='dark', part='pants',
                guess=False, genesis_colour=35,
                source='Abdul confirmed 36 = pants (after sample 40 overlay, frames 194 and 54). zone_map lists 36 as census-ambiguous (overlap 0.32/0.23/0.21 with Genesis pants 36/37/35; team colours closest to 35 and 34). Pixels sit on the hips and legs. Colour is Abdul Genesis 35, pants dark (72,72,72). SNES has only this one pants index.'),
        5: dict(rgb=BLUE[126], role='socks', shade='mid-light', part='jersey / sleeves / socks',
                guess=False, genesis_colour=None, derived_from='Abdul Genesis jersey blue ramp, step 126',
                source='Abdul confirmed 37 = socks (t1676u). zone_map 37 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Spatially the socks (median relative y 0.70). Genesis paints socks with the jersey indices; the guide keeps that hue but uses (126,126,252), a brightness step between Genesis 43 (108) and 44 (144), so socks are distinguishable from jersey medium 43, jersey light 44, sleeves 35 and the yoke blues.'),
        6: dict(rgb=abdul[42], role='inner yoke', shade='dark', part='yoke',
                guess=False, genesis_colour=42,
                source='Abdul confirmed 38 = inner yoke (t1676u). zone_map 38 -> Genesis 42 (colour C, strong overlap 0.62). Genesis colour C is the yoke colour: the approved PC-to-Genesis table maps yoke 1 and yoke 2 (PC 162, 163) to Genesis 42. Colour is Abdul Genesis 42 (36,36,252).'),
        8: dict(rgb=abdul[40], role='top arm stripe / top waist stripe / top sock stripe / side pant front stripe', shade='medium', part='armband / stripes',
                guess=False, genesis_colour=40,
                source='Abdul confirmed 40 = top arm stripe / top waist stripe / top sock stripe / side pant front stripe (t1676u, waist confirmed t1677u). zone_map lists 40 as census-ambiguous (overlap 0.22/0.21/0.16 with Genesis 43/40/44; team colours closest to 40 and 41, ramp B). Colour is Abdul Genesis 40, ramp B dark (180,180,180). On 95 PC this is arm stripe 1, waist 1, socks stripe 1 and pants stripe 2 (front). Genesis has no unique top-waist index (PC waist 1 maps to jersey ramp D).'),
        9: dict(rgb=abdul[41], role='bottom arm stripe / bottom waist stripe', shade='light', part='armband / stripes',
                guess=False, genesis_colour=41,
                source='Abdul confirmed 41 = bottom arm stripe / bottom waist stripe (t1676u arm, t1677u waist; t1679u: no sock — bottom sock is 42). zone_map 41 -> Genesis 41 (ramp B light, overlap corroborated by team colours). Colour is Abdul Genesis 41 (216,216,216). On 95 PC this is arm stripe 3 and waist 3. Genesis has no unique bottom-waist index (PC waist 3 maps to pants ramp A).'),
        10: dict(rgb=abdul[37], role='middle arm stripe / middle waist stripe / side pant rear stripe / bottom sock stripe', shade='medium-dark', part='armband / stripes',
                 guess=False, genesis_colour=37,
                 source='Abdul confirmed 42 = middle arm stripe / middle waist stripe / side pant rear stripe / bottom sock stripe (t1676u arm and pant rear; t1677u middle waist; t1679u restored bottom sock to 42, matching frame 194). zone_map lists 42 as census-ambiguous (overlap 0.23/0.17/0.15 with Genesis 42/41/40). Abdul\'s ramp B only has two greys (180 and 216); the next darker grey in his palette is Genesis 37, pants light (144,144,144), used here as the darker step of the stripe hue so 40, 41 and 42 stay one hue, differentiated by brightness. On 95 PC this is arm stripe 2, waist 2, pants stripe 1 (rear) and socks stripe 2. Genesis has no unique middle-stripe index: arm stripe 2 and socks stripe 2 map to colour C (already SNES 38 inner yoke); the Genesis waist band is waist 2, which uses shared ramp B.'),
        11: dict(rgb=abdul[43], role='jersey medium', shade='medium', part='jersey / sleeves / socks',
                 guess=False, genesis_colour=43,
                 source='zone_map 43 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Always the same hue as 44 and darker than 44 in all 56 team palettes (the darker jersey shade). Colour is Abdul Genesis 43 (108,108,252). Distinct from sleeves 35 and socks 37 by brightness.'),
        12: dict(rgb=abdul[44], role='jersey light', shade='light', part='jersey / sleeves / socks',
                 guess=False, genesis_colour=44,
                 source='zone_map 44 -> Genesis 44 (jersey light, strong overlap 0.57). Highlights on the jersey (and helmet on some frames). Colour is Abdul Genesis 44 (144,144,252).'),
        13: dict(rgb=abdul[45], role='outer yoke', shade='medium-dark', part='yoke',
                 guess=False, genesis_colour=45,
                 source='Abdul confirmed 45 = outer yoke (t1676u). zone_map lists 45 as census-ambiguous (overlap 0.35/0.22/0.12 with Genesis 41/42/43; team colours closest to 44 and 43). Genesis has no separate outer-yoke index: yoke 1 and 2 use colour C (Genesis 42, already used for SNES 38 inner yoke); yoke 3 and yoke corner use ramp B light (Genesis 41, already used for SNES 41). Outer yoke therefore takes the next brightness step of the same blue family, Abdul Genesis 45 (72,72,252), so 38 and 45 are the same hue, visibly distinct, and read as yoke shading.'),
    }
    roles = {0: 'transparent (sprite colour 0, never drawn)', 2: 'skate / stick tape',
             7: 'skin', 14: 'stick', 15: 'ice shadow / spray'}
    entries = []
    for i in range(16):
        e = {'index': 32 + i, 'snes_index': i, 'locked': i in locked}
        if i == 0:
            e.update(rgb=stock[0], role=roles[0], part='transparent', guess=False, source='colour 0 of an SNES sprite palette is transparent')
        elif i in locked:
            e.update(rgb=stock[i], role=roles[i], part=roles[i].split(' ')[0], guess=False, source=LOCKED_SRC)
            if i == 2:
                e['part'] = 'skate'
                e['source'] = ('Abdul confirmed 34 = skate / stick tape. Still the locked black '
                               '(same colour in all 56 Home/AwayUniformPalettes, copied to CGRAM rows 12/13 by '
                               'SetTeamColors in src/routines/setup/setplayercolors.asm). Also used for outline, '
                               'gloves, boots and eyes on some frames. RGB unchanged (label only).')
        else:
            a = asg[i]
            e.update(rgb=list(a['rgb']), role=a['role'], shade=a['shade'], part=a['part'],
                     guess=a['guess'], source=a['source'])
            if a.get('genesis_colour') is not None:
                e['genesis_colour'] = a['genesis_colour']
            if a.get('derived_from'):
                e['derived_from'] = a['derived_from']
            e['team_colours'] = len(vals[i])
            e['zone_map'] = s2g[str(32 + i)]
        entries.append(e)
    groups = [
        {'part': 'yoke', 'hue': 'blue (Abdul Genesis 42 inner, 45 outer)', 'indices': [38, 45],
         'shades': {'38': 'dark (inner yoke, Genesis colour C)', '45': 'medium-dark (outer yoke)'}},
        {'part': 'jersey / sleeves / socks', 'hue': 'blue (Genesis 43 / 44 + brightness steps)',
         'indices': [43, 37, 44, 35],
         'shades': {'43': 'medium (jersey)', '37': 'mid-light (socks)', '44': 'light (jersey)', '35': 'lighter (sleeves)'}},
        {'part': 'armband / stripes', 'hue': 'grey (Abdul Genesis 37 / 40 / 41)', 'indices': [40, 42, 41],
         'shades': {'40': 'medium (top arm / top waist / top sock / pant front)',
                    '42': 'medium-dark (mid arm / mid waist / pant rear / bottom sock)',
                    '41': 'light (bottom arm / bottom waist)'}},
        {'part': 'pants', 'hue': 'grey (Abdul Genesis 35)', 'indices': [36],
         'shades': {'36': 'dark; only pants index on SNES'}},
        {'part': 'skate', 'hue': 'grey (Abdul Genesis 33)', 'indices': [33],
         'shades': {'33': 'dark (skate blade)'}},
        {'part': 'locked (game colours kept)', 'hue': 'SNES stock', 'indices': [32, 34, 39, 46, 47],
         'shades': {'32': 'transparent', '34': 'skate / stick tape (locked black)', '39': 'skin', '46': 'stick', '47': 'ice shadow'}},
    ]
    guesses = [e['index'] for e in entries if e.get('guess')]
    out = {
        'format': 'nhl-guide-palette', 'version': 3, 'game': '94S',
        'name': 'NHL 94 SNES guide palette (shaded parts, Abdul Genesis hues)',
        'about': ('Guide colours for 94S sprite palette indices (tagger values 32+index), in the style of '
                  "Abdul's Genesis guide: each part (yoke, jersey, sleeves, socks, pants, armband/stripes) uses one "
                  'hue, with light / medium / dark indices as brightness steps of that hue, so a sprite still '
                  'looks normally shaded and each zone stays distinct enough to tell apart. Locked indices keep '
                  "the SNES game colour. Mapped indices use Abdul's Genesis guide colour via zone_map.json, or a "
                  'brightness step of that hue when several SNES indices share one Genesis colour. '
                  'No remaining colour guesses. Abdul confirmed (t1676u, waist and sock '
                  'bands t1677u, bottom sock t1679u): 38 inner yoke, 45 outer yoke, 37 socks, 40 top arm / '
                  'top waist / top sock / side pant front stripe, 42 middle arm / middle waist / side pant '
                  'rear / bottom sock stripe, 41 bottom arm / bottom waist stripe; and after the sample 40 '
                  'overlay, 33 skate blade, 36 pants, 34 skate / stick tape (still the locked black). 35 and 43 are distinct brightnesses '
                  'of the jersey blue. The previous unique-per-index "corrupted" palette is not kept in the picker.'),
        'source': ('Abdul Genesis colours: palettes/abdul_genesis_fight_psd.json (from NHL-exclusive-sprites-PC-colors/'
                   'abdul/abdul_expanded.psd). Mapping: palettes/zone_map.json. Locked colours: NHL94SNES '
                   'src/routines/setup/setplayercolors.asm (SetTeamColors), Extracted/data/gfx/Pals/*.pal. '
                   'Roles: Abdul t1676u / t1677u / t1679u for yoke and stripes; team-palette ramps across the 56 uniforms, plus where '
                   'each index sits on 94S frames (frames/94s.anim.frames.json).'),
        'produced_by': 'scripts/build_snes_guide.py',
        'locked_snes_indices': sorted(locked),
        'guesses': guesses,
        'shade_groups': groups,
        'colours': {str(e['index']): e['rgb'] for e in entries},
        'entries': entries,
    }
    json.dump(out, open(os.path.join(ROOT, 'palettes/snes94_guide.json'), 'w'), indent=1)
    print('locked', sorted(locked))
    print('guesses', guesses)
    for e in entries:
        print(e['index'], e['rgb'], e.get('role'), 'GUESS' if e.get('guess') else '')

if __name__ == '__main__':
    main()
