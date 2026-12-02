"""Build palettes/locked_stock.json: in-game RGB for indices the game never changes per team.

94G/93G: TeamList colours that are identical in every home and away record
(C port rosters.c / setup.c SetTeamColors): skate blade 33, black 34, skin 38/39,
stick 46, ice-shadow 47. Line colour 0 (index 32) is also identical but is the
transparent hole of the sprite line, so it is not forced.
94S: SetTeamColors copies the 16-colour uniform row; locked_snes_indices in
snes94_guide.json (2, 7, 14, 15 -> tagger 34, 39, 46, 47) are the same in all
56 palettes. Index 32 (row colour 0) is skipped like 94G.
95 PC: player-sprite indexes 128-143 (skin / eyes / stick) come from
NHL9X Studio / PAL-To-ACT createjerseyShadowfixed.act, which is what Studio
uses for player and goalie frames (lib/pc95.js buildTeamPalette; PAL-To-ACT
createPal). The HOMEPALS record maps 128-143 to rink slots (140 -> 74, etc.);
Studio does not use that map for 0-143. Abdul trusts Studio's 95 PC rendering
as matching the game. Shadow 82/88 -> 99 is already in object_palettes.json.
Ice / rink object indices stay in object_palettes.json.
"""
import os, json
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAL = os.path.join(ROOT, 'palettes')
# Studio ships the ACT; a copy is also under palettes/ for the tagger to build offline.
ACT_CANDIDATES = [
    os.path.join(PAL, 'createjerseyShadowfixed.act'),
    '/workspace/NHL9XStudio/public/jed-pals/createjerseyShadowfixed.act',
    '/workspace/NHL9XStudio/test/fixtures/PAL-To-ACT/createjerseyShadowfixed.act',
]

def act_rgb(path):
    b = Path(path).read_bytes()
    if len(b) < 768:
        raise SystemExit('ACT too short: ' + path)
    return [list(b[i * 3:i * 3 + 3]) for i in range(256)]

def main():
    teams = json.load(open(os.path.join(PAL, 'teams_94g.json')))
    locked_g = {}
    for i in range(1, 16):  # skip line colour 0 (index 32)
        vs = {tuple(teams['teams'][t][s][i]) for t in teams['teams'] for s in ('home', 'away')}
        if len(vs) == 1:
            locked_g[32 + i] = list(vs.pop())
    names_g = {33: 'skate blade', 34: 'black (outline, gloves, boots)', 38: 'skin light',
               39: 'skin dark', 46: 'stick', 47: 'ice shadow / spray'}
    sg = json.load(open(os.path.join(PAL, 'snes94_guide.json')))
    locked_s = {}
    for i in sg['locked_snes_indices']:
        if i == 0:
            continue
        locked_s[32 + i] = sg['colours'][str(32 + i)]
    names_s = {34: 'black (outline, gloves, boots)', 39: 'skin dark', 46: 'stick', 47: 'ice shadow'}

    act_path = next((p for p in ACT_CANDIDATES if os.path.exists(p)), None)
    if not act_path:
        raise SystemExit('createjerseyShadowfixed.act not found')
    # Keep a copy next to the palettes so later builds do not depend on Studio's tree.
    dest_act = os.path.join(PAL, 'createjerseyShadowfixed.act')
    if os.path.abspath(act_path) != os.path.abspath(dest_act):
        Path(dest_act).write_bytes(Path(act_path).read_bytes())
        act_path = dest_act
    cj = act_rgb(act_path)
    locked_p = {i: cj[i] for i in range(128, 144)}
    names_p = {i: 'skin / eyes / stick (createjerseyShadowfixed)' for i in range(128, 144)}
    names_p[133] = 'skin light'
    names_p[134] = 'skin medium'
    names_p[135] = 'skin dark'
    names_p[136] = 'stick / skin darkest'
    names_p[140] = 'eyes (and skin shadow)'

    out = {
        'format': 'nhl-locked-stock',
        'version': 1,
        'produced_by': 'scripts/build_locked_stock.py',
        'about': (
            'In-game RGB for palette indices the game never changes per team. Applied in every '
            'Colours / Animation Map palette mode after the chosen guide or team port, so ports '
            'cannot overwrite stock colours. Ice / rink object indices are in object_palettes.json.'
        ),
        'games': {
            '94G': {
                'source': (
                    'NHL94Genesis-C-Port src/rosters.c TeamList records (same read as '
                    'scripts/team_palettes.py). An index is locked when every team home and away '
                    'record has the same RGB. setup.c SetTeamColors writes the 16-colour uniform '
                    'row to CRAM line 2/3; indices 33, 34, 38, 39, 46, 47 never change. Index 32 '
                    '(line colour 0) is also identical but is the sprite-line transparent hole.'
                ),
                'indices': sorted(locked_g),
                'names': {str(k): names_g.get(k, '') for k in locked_g},
                'colours': {str(k): v for k, v in locked_g.items()},
            },
            '93G': {
                'source': 'Same locked uniform indices and RGBs as 94G (the tagger uses the 94G TeamList / C port palettes for 93G team colours).',
                'indices': sorted(locked_g),
                'names': {str(k): names_g.get(k, '') for k in locked_g},
                'colours': {str(k): v for k, v in locked_g.items()},
                'note': 'Ice / rink object colours are in object_palettes.json and match 94G.',
            },
            '94S': {
                'source': (
                    'NHL94SNES src/routines/setup/setplayercolors.asm SetTeamColors copies the '
                    '16-colour HomeUniformPalettes / AwayUniformPalettes row into palbuffer rows '
                    '2 and 3. palettes/snes94_guide.json locked_snes_indices (2, 7, 14, 15) are '
                    'the entries identical in all 56 uniform palettes, at tagger indices 34, 39, 46, 47.'
                ),
                'indices': sorted(locked_s),
                'names': {str(k): names_s.get(k, '') for k in locked_s},
                'colours': {str(k): v for k, v in locked_s.items()},
            },
            '95PC': {
                'source': (
                    'NHL9X Studio public/jed-pals/createjerseyShadowfixed.act, the 0-143 half of '
                    'PAL-To-ACT createPal (binToAct mergePal at 144). lib/pc95.js buildTeamPalette '
                    'uses this ACT for player and goalie sprite indexes 0-143; the HOMEPALS low-half '
                    'map and the 128-143 skin map entries are not used for display, as in the tools '
                    'and Studio. 6-bit VGA values in the ACT are already scaled *4 (same as Studio '
                    'to8 and LoadTeamPalette / SetPalette768, which write 6-bit levels to the DAC). '
                    'This file stores sprite indexes 128-143 (the flesh / eye / stick ramp). Shadow '
                    '82/88->99 and ice 0-127 / 251-254 stay in object_palettes.json. '
                    'On SPAskate S, frames 61-63 (PC numbering from 0, same as Studio) use index 140 '
                    'for the two eye pixels (RGB 96,56,28); frame 64 uses index 0 (black) instead.'
                ),
                'indices': list(range(128, 144)),
                'names': {str(k): names_p[k] for k in range(128, 144)},
                'colours': {str(k): locked_p[k] for k in range(128, 144)},
                'act': 'palettes/createjerseyShadowfixed.act',
                'homepals_map_note': (
                    'HOMEPALS / AWAYPALS record bytes 192-319 map sprite 128-143 to rink slots '
                    '(132->71, 133->104, 134->72, 135->6, 136->73, 138->6, 140->74, the rest -> 0). '
                    'DrawSprite installs that remap (byte_DC9D8 / byte_DC8D8, sub_B4DD4). Studio '
                    'and PAL-To-ACT still display 128-143 from createjerseyShadowfixed, which is the '
                    'brown eye colour (96,56,28) Abdul sees in Studio and in-game, not rink slot 74 '
                    '(160,64,64). The tagger follows Studio for player-sprite display.'
                ),
            },
        },
    }
    dest = os.path.join(PAL, 'locked_stock.json')
    with open(dest, 'w') as f:
        json.dump(out, f, indent=2)
        f.write('\n')
    print('wrote', dest)
    print('94G', out['games']['94G']['colours'])
    print('94S', out['games']['94S']['colours'])
    print('95PC 140', out['games']['95PC']['colours']['140'], '133', out['games']['95PC']['colours']['133'])

if __name__ == '__main__':
    main()
