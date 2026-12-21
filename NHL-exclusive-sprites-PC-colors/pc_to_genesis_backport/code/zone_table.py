"""Backports' team colours by a fixed zone table (Abdul 2026-12-21: "this should be mapped down using colour zones").

The learned model (run_backport.py) and g94_shade.py pick each team pixel's cartridge colour from its neighbours, so one PC
colour number could land on two cartridge colours in one frame (PC:369's yoke corners: left stripe light, right stripe shade)
and the sleeve's light / medium / dark columns did not stay light / medium / dark. Here every PC team colour number goes to
ONE cartridge colour on palette line 2, the slot the cartridge's own sprites paint that zone with (measured on the 588 frames
NHL 94 Genesis and NHL 95 PC share; NHL9XStudio lib/roster-jerseys.js pcToGen fills those slots from a PC jersey):

  sleeve, cuff, body, socks  light / medium / dark -> 44 / 43 / 45 (Jersey, Jersey shade, Jersey dark)
  helmet                     light / dark -> 44 / 43
  yoke lines 1-2             -> 42 (the cartridge's shoulder band)
  yoke line 3, corner, patch -> 41 (stripe 1, the line under the band; the cartridge paints the corners with it)
  outer stripes (sleeve A/C, waist C, sock A)  light -> 41, medium / dark -> 40
  top waist stripe (waist A) -> 41, one solid shade (Abdul 2026-11-30: no alternating shades on it)
  middle stripes (sleeve B, waist B, sock B)   -> 42 (the cartridge draws them with the band's colour)
  pants / pants shade        -> 37 / 36
  pants side stripe 2 / 1    -> 42 / 40 (the cartridge's pants stripe is its band colour beside stripe 1's dark,
                                         e.g. celebrate arms up facing east: 5 4 a 8 4)
  crest                      -> 44 (the cartridge's sprites have no crest)

Only pixels the backport already has on line 2 (33-47) change, so every tile keeps its one palette line, and skin, eyes,
sticks, skates, the ice shadow and line 0/1 objects (the Cup) stay as they are. Each changed frame's pack/pc_<n>_tiles.bin
is made again by pack.py (the pieces stay the same) and its preview_bos_h/ picture is drawn again from the idx palette.

The PC frames come from your own NHL 95 PC disc (never in this repo): a JSON {"fr": {"<pc frame>": {"w", "h", "px"}}} with
px the frame's colour numbers (255 clear), e.g. from NHL9X Studio's jersey editor (JedShared.state.sprites.renderFrame(n + 1)).

  python3 -I code/zone_table.py PC_FRAMES.json [idx folder]
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack as PK  # noqa: E402

Z = {}


def _set(nums, slot):
    for v in nums: Z[v] = 32 + slot


_set([0x9C, 0x92, 0xA5, 0xB5, 0xBF], 12)                    # light
_set([0x9D, 0x91, 0xA6, 0xB6, 0xBE], 11)                    # medium
_set([0x9E, 0x90, 0xA7, 0xB7], 13)                          # dark
_set([0xA2, 0xA3], 10)                                      # yoke lines 1-2
_set([0xA1, 0x9F, 0xA0], 9)                                 # yoke line 3, corner, shoulder patch
_set([0x99, 0x93, 0xAE, 0xB8, 0xA8, 0xA9, 0xAA], 9)         # outer stripes light; waist A solid
_set([0x9A, 0x9B, 0x94, 0x95, 0xAF, 0xB0, 0xB9, 0xBA], 8)   # outer stripes medium / dark
_set([0x96, 0x97, 0x98, 0xAB, 0xAC, 0xAD, 0xBB, 0xBC, 0xBD], 10)   # middle stripes
_set([0xB4], 5); _set([0xB1], 4); _set([0xB2], 10); _set([0xB3], 8)   # pants; pants side stripe 2 / 1
_set(range(0xC0, 0xFF), 12)                                 # crest
BG = (168, 196, 214)


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    pcf = json.load(open(sys.argv[1]))['fr']
    idx = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'idx')
    lut = np.zeros(256, int)
    for v, g in Z.items(): lut[v] = g
    frames = px = skipped = 0
    for f in sorted(glob.glob(os.path.join(idx, 'pc_*_g94idx.png'))):
        n = os.path.basename(f).split('_')[1]
        if n not in pcf: skipped += 1; continue
        im = Image.open(f)
        a = np.array(im)
        p = pcf[n]
        pc = np.array(p['px'], int).reshape(p['h'], p['w'])
        if pc.shape != a.shape: skipped += 1; continue
        m = (lut[pc] > 0) & (a >= 33) & (a <= 47)
        new = np.where(m, lut[pc], a).astype(np.uint8)
        ch = new != a
        if not ch.any(): continue
        out = Image.fromarray(new, 'P')
        out.putpalette(im.getpalette())
        out.save(f, **({"transparency": im.info["transparency"]} if "transparency" in im.info else {}))
        frames += 1; px += int(ch.sum())
        tiles = os.path.join(root, 'pack', 'pc_%s_tiles.bin' % n)
        if os.path.exists(tiles):
            open(tiles, 'wb').write(PK.pack(new.astype(int))['tiles'])
        prev = os.path.join(root, 'preview_bos_h', 'pc_%s_g94_bos_h.png' % n)
        if os.path.exists(prev):
            pal = np.array(im.getpalette()).reshape(-1, 3)[:64].astype(np.uint8)
            q = np.where(new[..., None] > 0, pal[new], np.array(BG, np.uint8))
            Image.fromarray(q.astype(np.uint8)).save(prev)
    print('zone_table: %d pixels in %d frames changed, %d frames without a PC frame' % (px, frames, skipped))


if __name__ == '__main__':
    main()
