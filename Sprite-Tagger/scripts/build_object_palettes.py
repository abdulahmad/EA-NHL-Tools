"""Build palettes/object_palettes.json: the ice/rink colours used by non-player sprites.

94G: NHL94Genesis-C-Port src/setup.c setupIceRinkPal — ART(Rinktilelist)+rd32(Rinktilelist),
     32 colours into CRAM lines 0 and 1 (palfadenew[0..31]).
93G: NHLPA93Genesis src/hockey93.asm setupIceRinkPal — IceRinkMap + first long, 16 longs
     (palettes 0 and 1) into palfadenew. The words match 94G.
94S: NHL94SNES src/routines/setup/setupice.asm copies RinkPalette (128 colours, BG palettes 0-7)
     into palbuffer and palbuffer+$100 (sprite palettes 0-7). Object sprites use palette 0
     (and 1): frames94s.asm says setsortcords draws SPFcupover+n in palette 0.
95 PC: RINKPAL.QFS !pal (256 x 6-bit RGB, x4), as in PALETTE95.md / team_palettes.py.
     Sprite indices 0-127 and 251-254 are rink colours; 255 is transparent.
     Player-sprite shadow indices 82 and 88 are remapped to slot 99 (64, 160, 224).

Tagger: Genesis/SNES player uniforms stay at 32-47. Object/ice pixels are 1-31
(0 is transparent). 95 PC rink slots are 0-127 and 251-254.
"""
import os, sys, json, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ROM94 = os.environ.get('NHL94G_ROM', '/workspace/NHL94Genesis/output/nhl94.bin')
# SYM_Rinktilelist in NHL94Genesis-C-Port src/symbols_gen.h
RINK_SYM = 0x5605A
ROM93 = os.environ.get('NHL93G_ROM', '/workspace/NHLPA93Genesis/nhlpa93retail.bin')
JIM93 = os.environ.get('NHL93G_ICE', '/workspace/NHLPA93Genesis/Extracted/Graphics/IceRink.map.jim')
SNES_PAL = os.environ.get('NHL94S_RINK', '/workspace/NHL94SNES/Extracted/data/gfx/Pals/RinkPalette.pal')
D95 = os.environ.get('NHL95_DIR', '/workspace/nhl95iso/iso')
EX = os.path.join(os.path.dirname(ROOT), 'NHL-exclusive-sprites-PC-colors', 'tools')
LV = [0, 52, 87, 116, 144, 172, 206, 255]

def g2rgb(w):
    return [LV[(w >> 1) & 7], LV[(w >> 5) & 7], LV[(w >> 9) & 7]]

def s2rgb(w):
    def e(c):
        return (c << 3) | (c >> 2)
    return [e(w & 31), e((w >> 5) & 31), e((w >> 10) & 31)]

def be16(b, a):
    return struct.unpack_from('>H', b, a)[0]

def be32(b, a):
    return struct.unpack_from('>I', b, a)[0]

def genesis_from_ptr(data, base, ptr_off):
    pal_off = base + be32(data, ptr_off) if base else ptr_off + be32(data, ptr_off)
    # when data is the JIM itself, base=0, ptr_off=0, pal at first long
    if base == 0:
        pal_off = be32(data, ptr_off)
    cols = {}
    words = []
    for i in range(32):
        w = be16(data, pal_off + 2 * i)
        words.append('%04X' % w)
        if i:
            cols[str(i)] = g2rgb(w)
    return cols, words, pal_off

def g94():
    r = open(ROM94, 'rb').read()
    pal_off = RINK_SYM + be32(r, RINK_SYM)
    cols, words, off = {}, [], pal_off
    for i in range(32):
        w = be16(r, pal_off + 2 * i)
        words.append('%04X' % w)
        if i:
            cols[str(i)] = g2rgb(w)
    return {
        'source': (
            'NHL94Genesis-C-Port src/setup.c setupIceRinkPal: pal = ART(Rinktilelist) + rd32(Rinktilelist) '
            '(SYM_Rinktilelist = $%X in this ROM, palette at $%X). 32 colours into CRAM lines 0 and 1. '
            'video.c addframe2 uses the sprite piece attribute bits 14-13 as the palette line: puck, siren '
            'and net are line 0; glass, arrows, pads, replay and the cup pieces also use line 1.'
            % (RINK_SYM, pal_off)
        ),
        'applies_to': 'tagger indices 1-31 (index 0 is transparent). 32-47 stay the player / team line.',
        'words': words,
        'colours': cols,
    }

def g93():
    # Prefer the extracted IceRinkMap (same bytes the disassembly incbins); fall back to the retail ROM scan.
    if os.path.exists(JIM93):
        data = open(JIM93, 'rb').read()
        pal_off = be32(data, 0)
        cols, words = {}, []
        for i in range(32):
            w = be16(data, pal_off + 2 * i)
            words.append('%04X' % w)
            if i:
                cols[str(i)] = g2rgb(w)
        src = (
            'NHLPA93Genesis src/hockey93.asm setupIceRinkPal: a0 = IceRinkMap, a0 += (a0), then 16 longs '
            '(palettes 0 and 1) into palfadenew. Read from Extracted/Graphics/IceRink.map.jim (the IceRinkMap incbin), palette at +$%X.'
            % pal_off
        )
        return {'source': src, 'applies_to': 'tagger indices 1-31 (index 0 is transparent). 32-47 stay the player / team line.', 'words': words, 'colours': cols}
    raise SystemExit('93G IceRink.map.jim missing: ' + JIM93)

def snes():
    b = open(SNES_PAL, 'rb').read()
    if len(b) < 64:
        raise SystemExit('RinkPalette.pal too short: ' + SNES_PAL)
    cols, words = {}, []
    for i in range(32):
        w = int.from_bytes(b[i * 2:i * 2 + 2], 'little')
        words.append('%04X' % w)
        if i:
            cols[str(i)] = s2rgb(w)
    return {
        'source': (
            'NHL94SNES src/routines/setup/setupice.asm: copy RinkPalette (Extracted/data/gfx/Pals/RinkPalette.pal, '
            '128 colours = BG palettes 0-7) into palbuffer and palbuffer+$100 (sprite palettes 0-7). '
            'src/data/frames94s.asm: setsortcords draws SPFcupover+n in palette 0. Puck, siren, net, glass, '
            'arrows, pads, replay and the cup overlay use sprite palettes 0 and 1 (tagger 1-31). '
            'StanleyCupPalette.asm is the playoff-tree screen only, not the in-game cup sprite.'
        ),
        'applies_to': 'tagger indices 1-31 (index 0 is transparent). 32-47 stay the player / team line.',
        'words': words,
        'colours': cols,
    }

def pc95():
    sys.path.insert(0, EX)
    import refpack, ppv95
    path = os.path.join(D95, 'RINKPAL.QFS')
    b = open(path, 'rb').read()
    if b[:4] != b'SHPI':
        b = refpack.unpack(b)
    rink = np.frombuffer(ppv95.parse(b)['pics'][0]['raw'][16:16 + 768], np.uint8).reshape(256, 3).astype(int) * 4
    cols = {}
    for i in range(256):
        if i == 255:
            continue
        if i < 128 or i >= 251:
            cols[str(i)] = [int(x) for x in rink[i]]
    # Player sprites are drawn through the HOMEPALS / AWAYPALS low map (record bytes 192-319,
    # sprite indices 0-127): 8 -> 16 (blade side), 82 and 88 -> 99 (shadow). Confirmed on every
    # team in the NHL 95 PC ISO HOMEPALS.BIN (28 records) and on NHL 94 PC. NHL9X Studio
    # (lib/pc-jersey.js) and rinkpalShadowfixed.act apply the same remap, so 82 and 88 display
    # slot 99's colour (64, 160, 224). Raw RINKPAL.QFS keeps 82=(128,0,0) and 88=(64,0,0); the
    # in-game player draw uses 99. applyObjectPal writes these remapped colours in every
    # palette mode, the same way as the other locked rink colours. 8 -> 16 is the same map
    # (blade) and is documented, but not applied here: this fix is the shadow only.
    for src in (82, 88):
        cols[str(src)] = list(cols['99'])
    return {
        'source': (
            '95 PC game file RINKPAL.QFS (!pal picture, 256 x 6-bit RGB, scaled x4), the same read as '
            'Sprite-Tagger/scripts/team_palettes.py and NHL-exclusive-sprites-PC-colors/PALETTE95.md. '
            'Sprite indices 0-127 and 251-254 are rink colours; 255 is transparent (the blitter skips it). '
            'Player-sprite shadow indices 82 and 88 are remapped to slot 99 (64, 160, 224), matching '
            'the HOMEPALS/AWAYPALS map, rinkpalShadowfixed.act, and NHL9X Studio lib/pc-jersey.js.'
        ),
        'applies_to': 'tagger indices 0-127 and 251-254. 128-250 stay team / guide colours. 255 stays transparent.',
        'colours': cols,
    }

OBJECTS = [
    {'name': 'SPApflip / SPFpuck', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G/93G 395-404 (line 0); 94S 397-406 (palette 0); 95 PC 393-404 (rink slots)', 'palette': 'ice / rink line 0 (95 PC: RINKPAL)'},
    {'name': 'SPAstanley / SPFcup', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G/93G 217-224 (cup pieces line 0/1, player line 2); 94S player 217-224 (uniforms) plus SPFcupover 225-232 in palette 0; 95 PC 216-223 (rink + team)', 'palette': 'cup: ice / rink (94S: setsortcords draws the cup overlay in palette 0). Player: team line.'},
    {'name': 'SPAgetcup / SPFcupaccept / SPFcupskate', 'games': '95 PC (and 94S cup overlay)', 'frames': '95 PC SPFcupaccept 357-358, SPFcupskate 872-875', 'palette': 'RINKPAL for the cup slots, team colours for the player'},
    {'name': 'SPAbglass / SPFbglass / SPFglass', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 653-657 (lines 0 and 1); 93G 645-649; 94S 513-517 (palettes 0/1); 95 PC 644-648', 'palette': 'ice / rink lines 0 and 1 (95 PC: RINKPAL)'},
    {'name': 'SPAsiren / SPFSiren / SPFsiren', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 563-576 (line 0); 93G 555-568; 94S 409-422; 95 PC 554-567', 'palette': 'ice / rink line 0 (95 PC: RINKPAL)'},
    {'name': 'SPFgoal / SPFnet (the net)', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 405-406 (line 0); 94S 407-408; 95 PC 405-406', 'palette': 'ice / rink line 0 (95 PC: RINKPAL; some net pixels also use team slots)'},
    {'name': 'SPFarrow / SPFdosarrow', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 384-389 (lines 0 and 1); 94S 374-388; 95 PC 383-388 and 352-355', 'palette': 'ice / rink (95 PC: RINKPAL)'},
    {'name': 'SPFpad (star / pad)', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 390-392 (lines 0 and 1); 94S 389-394; 95 PC 389-391', 'palette': 'ice / rink (95 PC: RINKPAL)'},
    {'name': 'SPFreplay', 'games': '93G, 94G, 94S, 95 PC', 'frames': '94G 393 (line 1); 94S 395; 95 PC 392', 'palette': 'ice / rink line 1 (95 PC: RINKPAL)'},
    {'name': 'SPFref / SPFrefui / SPFref95 (refs and ref UI)', 'games': '95 PC (refs are rink-palette objects; 94G/94S refs use the same ice lines when present)', 'frames': '95 PC 649-698, 703-871, 1128-1133', 'palette': 'RINKPAL (all observed pixels are rink slots or transparent)'},
    {'name': 'SPFmouse', 'games': '95 PC', 'frames': '356', 'palette': 'RINKPAL'},
    {'name': 'Ice chips / blood / fight sparks on player frames', 'games': '93G, 94G, 94S (indices 1-3, 14, 17-25, 28-31 on otherwise line-2 sprites: SPAstop, SPApump, SPAinjury1, SPFfight, SPFfinjury, …)', 'frames': 'mixed into player SPAs', 'palette': 'the same ice / rink lines 0 and 1, not the team jersey'},
]

def main():
    games = {'94G': g94(), '93G': g93(), '94S': snes(), '95PC': pc95()}
    # 93G and 94G words should match (same ice)
    if games['94G']['words'] != games['93G']['words']:
        print('note: 93G and 94G ice words differ')
    else:
        games['93G']['note'] = 'The 32 ice colours are identical to 94G.'
    out = {
        'format': 'nhl-object-palettes',
        'version': 1,
        'produced_by': 'scripts/build_object_palettes.py',
        'about': (
            'Game ice / rink palettes for non-player sprites (puck, Stanley Cup, broken glass, goal siren, '
            'net, arrows, pads, replay, refs, ice chips). Applied in every Colours / Animation Map palette '
            'mode to these indices only; player uniform indices keep the chosen guide or team palette.'
        ),
        'games': games,
        'objects': OBJECTS,
    }
    dest = os.path.join(ROOT, 'palettes', 'object_palettes.json')
    save_json(dest, out)
    print('wrote', dest, '94G[4]', games['94G']['colours']['4'], '94S[4]', games['94S']['colours']['4'], 'PC[9]', games['95PC']['colours']['9'])

if __name__ == '__main__':
    main()
