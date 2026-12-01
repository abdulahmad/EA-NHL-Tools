# All-frame contact sheets

`contact_sheet_all.py` draws every PC-to-Genesis backported frame in `../../idx/` (520 frames).

Palette: the Genesis unique-colour guide (`tools/zones.py`) for line 2 (indices 33-47), so each index is a distinct colour. This is not the Chicago home cartridge palette used on earlier before/after shading sheets. Referee and item frames (indices 1-31) use the stock Genesis line 0/1 colours stored in the idx PNGs. Transparent pixels are blue-grey (120, 140, 170).

Current sprite state in `idx/`: option A shading, solid 43 top waist stripe, eyes, stock stick/skin, shadow dots transparent.

PC frame numbers count from 0. Labels are `PC n`. Each sprite is centred in a fixed-size column and bottom-aligned so figures line up. Pages are at most 1000 px wide and numbered `page k/11`.

Outputs: `page_01.png` ... `page_11.png`, `palette.png`.
