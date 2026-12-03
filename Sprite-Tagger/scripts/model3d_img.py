"""Pictures for the 95 PC 3D models (GEO-49): class colour map, sprite vs model sheets."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
# colour-blind safe, high contrast; red is never next to green (no green used)
COL = {-2: (255, 255, 255), -1: (200, 200, 200), 0: (0, 90, 200), 1: (255, 200, 150), 2: (240, 228, 66), 3: (230, 159, 0),
       4: (0, 0, 0), 5: (90, 50, 160), 6: (86, 180, 233), 7: (60, 60, 60), 8: (204, 121, 167), 9: (150, 150, 255), 10: (0, 150, 160)}
def font(n):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        try: return ImageFont.truetype(p, n)
        except Exception: pass
    return ImageFont.load_default()
def cimg(c, s=6):
    h, w = c.shape; a = np.zeros((h, w, 3), np.uint8)
    for k, v in COL.items(): a[c == k] = v
    return Image.fromarray(a).resize((w * s, h * s), Image.NEAREST)

# model colours for previews: Abdul's 95 PC guide palette (abdul_palette_complete.act, via zones/pc95.json), one
# medium shade per part: helmet 190, face 134, jersey 166, sleeve 157, glove/skate 0, pants 180, socks 182, stick 136,
# pads 164, mask 185 (the goalie mask uses the sock zone on 95 PC). Shading comes from the surface normal.
def palcol():
    import json, os
    z = {e['index']: e['rgb'] for e in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'zones', 'pc95.json')))['entries']}
    idx = [190, 134, 166, 157, 0, 180, 182, 0, 136, 164, 185]
    return {k: tuple(z[i]) for k, i in enumerate(idx)}
