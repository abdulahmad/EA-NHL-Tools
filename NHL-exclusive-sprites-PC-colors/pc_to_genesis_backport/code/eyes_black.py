"""Backports' eyes and mouths in black (Abdul 2026-12-21: "it really should be black on console").

g94_shade.py first painted the eyes (PC 140 near the helmet) in 45, the helmet ramp's dark shade, because the cartridge's own
frames do that (index 13 on line 2). The NHL 94 Genesis ROM's eyefix mod now puts the cartridge's eyes and mouths in black,
and g94_shade.py paints them 34 (black). This applies the same change to the idx/ PNGs already made, without a rebuild
(and to each changed frame's pack/pc_<n>_tiles.bin, made again by pack.py: the pieces stay the same, only line 2 colours change,
and its preview_bos_h/ picture, the pixel in that preview's own black):
a 45 pixel with skin (38/39) on its left and right, or on 3 of its 4 sides, becomes 34. That is the ROM mod's face-pixel test
(NHL94Genesis mods/eyefix/tools/make_pixels.py), kept to 45 so stripes, sticks and the Cup frames are not touched.

  python3 -I code/eyes_black.py [idx folder]     (default: idx/ beside code/)
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pack as PK  # noqa: E402

EYE_OLD, EYE_NEW, SKIN = 45, 34, (38, 39)


def face_mask(a):
    p = np.pad(a, 1)
    sk = np.isin(p, SKIN)
    l, r, u, d = sk[1:-1, :-2], sk[1:-1, 2:], sk[:-2, 1:-1], sk[2:, 1:-1]
    return (a == EYE_OLD) & ((l & r) | ((l.astype(int) + r + u + d) >= 3))


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    idx = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, 'idx')
    frames = px = 0
    for f in sorted(glob.glob(os.path.join(idx, 'pc_*_g94idx.png'))):
        im = Image.open(f)
        a = np.array(im)
        m = face_mask(a.astype(int))
        if not m.any(): continue
        a[m] = EYE_NEW
        out = Image.fromarray(a, 'P')
        out.putpalette(im.getpalette())
        out.save(f, **({"transparency": im.info["transparency"]} if "transparency" in im.info else {}))
        frames += 1; px += int(m.sum())
        n = os.path.basename(f).split('_')[1]
        tiles = os.path.join(root, 'pack', 'pc_%s_tiles.bin' % n)
        if os.path.exists(tiles):
            open(tiles, 'wb').write(PK.pack(a.astype(int))['tiles'])
        prev = os.path.join(root, 'preview_bos_h', 'pc_%s_g94_bos_h.png' % n)
        if os.path.exists(prev):
            q = np.array(Image.open(prev).convert('RGB'))
            if q.shape[:2] == a.shape:
                q[m] = 0
                Image.fromarray(q).save(prev)
    print('eyes_black: %d pixels in %d frames -> %d' % (px, frames, EYE_NEW))


if __name__ == '__main__':
    main()
