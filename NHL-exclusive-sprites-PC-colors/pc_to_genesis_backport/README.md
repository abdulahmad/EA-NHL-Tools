# 95 PC sprites with no 94G counterpart, backported to 94G Genesis colours

Built 28 Nov 2026. Committed to `exclusive-sprites-pc-colors` as `pc_to_genesis_backport/` (this folder is the build's `out/`; the working `.pkl` intermediates and logs are not included). Frame numbers: 95 PC counts from 0 (as in the game and NHL9X Studio); Genesis counts from 1. Census key = PC number + 1.

## Which PC frames
Source: the D165 census (`frames_matrix.csv`, column `G94_class`) plus the earlier visual review of slot redraws (`exclusive_frames.csv`, "not exclusive (resolved)").
- **A: no 94G match** (`G94_class` = none): 383 frames. 169 of them (all tiers) also have no match in 92G, 93G or 94S ("exclusive_all_sets" in `manifest.csv`).
- **B: unsure** (`G94_class` = ambiguous, a weak 94G look-alike exists): 137 frames. Converted too, listed separately, not claimed as exclusive.
- Dropped: 46 PC frames that the visual review already resolved as a redraw of a 94G frame in the same slot (skate/stop/Stanley/arrows/stars/siren/puck/goal/glass etc.).
- The census labels `player?` / `goalie?` are wrong for many of these frames (about 70 flip). Kind is decided from the pixels: any PC 164 (goalie mask) = goalie; else any helmet 190/191 = skater; else a random forest on the zone histogram (32 frames, listed in `manifest.csv` as `kind_basis=rf`). On the matched frames with a visible head this rule agrees with the census label on 505 of 519.
- Frames with no team-zone pixels at all (144-244) are **fixed-colour** frames: 223 frames, mostly referee poses, plus arrows, the cup presenter and a few small items. They are not team-coloured in 95 PC, so they cannot use team colours on Genesis either.

| group | frames | kind |
|---|---|---|
| A skaters | 142 | team model |
| A goalies | 91 | team model |
| A referees/items | 150 | nearest colour on palette lines 0/1 |
| B skaters | 37 | team model |
| B goalies | 27 | team model |
| B referees/items | 73 | nearest colour on palette lines 0/1 |

## How the mapping was learned
275 skater and 115 goalie matched PC/94G pairs (silhouette IoU 0.97 or better, aligned with mirror and a few px of offset). For every PC pixel the model predicts the 94G index 33-47.
- Fixed parts keep Genesis stock colours: black 0 -> 34, blades 8/28/31 -> 33, skin 133-135/140 -> 38/39, stick 136 -> 46, shadow 88 -> 47. Each PC index may only map to Genesis indices it was seen on (2% share or more).
- Team zones 144-191 (and crest 192-244) become Genesis ramps A (35-37), B (40/41), C (42), D (43-45). Per-zone majority alone is weak, so context is added: the 5x5 neighbourhood of PC zone families, the shade, position in the frame and run lengths. Model: gradient-boosted trees, one for skaters and one for goalies (`models/`).
- A PC index with fewer than 30 training pixels gets the nearest stock Genesis colour. Non-team object colours (Stanley Cup, puck, ref) go to palette line 0/1, as the real 94G Stanley frames do. A hardware-sprite tile has one palette line, so minority pixels in a mixed tile are recoloured to the nearest colour of the tile's majority line (697 px in total).
- Everything is limited to one 15-colour palette line per tile (max colours used per line: 15).
- The PC team zones do not predict the Genesis shade well because the Genesis art bakes in per-pose lighting. Stripe zones are weakest because PC stripes are per-team and the Genesis art only has two trim colours.

## Agreement with real 94G (held-out pairs, model never saw them)
`validation/agreement.json`, `validation/eval_by_family.json`.

| | pairs | pixels | exact index | same ramp/role | team-zone px exact | team-zone px same ramp |
|---|---|---|---|---|---|---|
| skaters | 55 | 17,752 | 69.2% | 85.5% | 51.6% | 78.6% |
| goalies | 23 | 8,607 | 65.1% | 79.0% | 56.1% | 74.8% |

Majority-per-index baseline on the same pixels: skaters 62.0% exact, 82.2% ramp, 44.7% / 78.1% on team pixels; goalies 56.8% / 73.8%, 47.7% / 70.7%.
Weak spots (exact index): arm stripes 28-33% (skaters), pants stripes 42-44%, sock stripes 35-38%, waist 2 36%, waist 3 43%, upper arm 38%, pants 43%. Strong: black 95%, shadow 99.5%, stick 96%, yoke 1 97%, yoke 2 85%, skin 87%.

## Flawed-zone flag (Abdul's caveat)
`ZONES?` on a sheet / `zone_flag` in `manifest.csv` means the PC zone pattern is unusual compared with the 95 PC frames that do have a 94G match. Two tests: a pair of touching team zones that occurs 2 times or fewer across all matched frames (for example arm stripe against socks, or crest against shoulder patch), or many isolated stripe pixels. Reasons are in `zone_flag_reasons`.
- Skaters: 44 of 142 in A and 4 of 37 in B are flagged. The same test flags 6.7% of matched skater frames.
- Goalies: 30 of 91 in A and 3 of 27 in B. The same test flags 11% of matched goalie frames.
- This is a heuristic for unusual patterns. Pose can also cause a rare contact (an arm across the legs). Nothing was proven broken by pixel-level review.
- Referees/items are not tested (no team zones).

## Round trip into 94G sprite encoding
There is no 94G sprite encoder in the repo (the tools only decode). `code/pack.py` packs each index array into 8x8 4bpp tiles plus hardware-sprite pieces in the layout the repo decoder (`gdec.py`) reads, and decodes it again. All 520 frames round-trip byte for byte (`roundtrip_ok`). `pack/pc_<n>_tiles.bin` and `pc_<n>_sprites.bin` hold the tile data (32 bytes per tile) and the piece list (8 bytes each: x, y, tile, attribute, size). These were not inserted into a ROM or checked in the game; sprite offsets/hotspots and the frame table are not produced. The packer also round-trips 811 of the 845 real 94G frames (the other 34 have pieces not on the 8-pixel grid).

## Files
- `idx/pc_<n>_g94idx.png`: mode P, pixel value = Genesis palette index (33-47 on line 2; 1-31 for lines 0/1), 0 = transparent, palette = BOS home.
- `preview_bos_h/` Genesis BOS home previews, `pc_bos_h/` the PC originals in BOS home, `preview_zones/` Genesis index colours (colour-blind safe zone view).
- `sheets/` contact sheets (A = 95 PC BOS home, B = Genesis backport BOS home). `validation/val_bos_*.png` and `val_zone_*.png` show held-out pairs A PC, B backport, C real 94G.
- `manifest.csv`: per frame tier, kind, flags, colours, tiles. `pc_to_g94_index_stats.csv`: per-PC-index Genesis shares.
- `code/` and `models/`: scripts and trained models (train-split models for the validation, final models trained on all pairs for the frames).
- BOS home on Genesis has near-identical colours for some indices (34 and 35 are both black, 42 and 44 both white-grey), so use `preview_zones/` to check the index choice.

## Hotspots and piece tables (added 28 Nov 2026)
`frame_table.csv` and `frames/pc_<n>_sprites_org.bin`: the 520 frames' pieces with coordinates relative to the frame's origin, the way 94G's own frames store them (8 bytes each: `>hhHBB` x, y, first tile, attribute, size). The tiles are the existing `pack/pc_<n>_tiles.bin`. Rule: piece x = tile column * 8 - xoff and y = tile row * 8 - yoff, with xoff,yoff the frame's 95 PC picture offsets (the origin position inside the picture). Measured on the 397 non-mirrored 95 PC / 94G pairs with silhouette IoU 0.97 or more: mapping the 95 PC origin through the alignment lands on the real 94G origin exactly in x for 385 and in y for 388 (`docs/coverage/pc_origin_val.json`). `frame_table.csv` columns: `x0,y0,w,h` (bounding box of the pieces, from the origin), `origin_x_in_image,origin_y_in_image`, pieces, tiles, palette line. Decoded back from the origin-relative pieces, all 520 frames equal their index PNG (`decode_ok`). The frame table offsets inside a ROM are not produced.

## Direct zone map + shadow dots (30 Nov 2026)

`code/direct_map.py` replaced the team-colour part of the earlier conversion. Root cause of the bad anthem sprite (PC 369):
team pixels came from the gradient-boosted model with 5x5 context in `conv.py`, not from the zone table, so one PC zone could
land on several Genesis indices (e.g. jersey pixels split between ramp D and ramp B). Now every PC team zone, crest and stock
fixed-part pixel maps straight to one Genesis index (table in the docstring of `direct_map.py`; zone -> ramp is the approved
v4 table with the fix1 overrides). Rink colours with no team zone (goalie-pad greys, cup, puck) keep the earlier choice; tiles
that were on palette line 0/1 keep their pixels so every tile still has one palette line.

Shadow dots: 95 PC puts ice glints (rink colour 1, white) and a few greys in the skate shadows. They have no team zone, so the
old converter sent them to palette line 0/1 and the one-line-per-tile rule then pushed them to line 2's nearest colour, 38
(skin light): pink dots. Small (<= 3 px) non-stock components touching the shadow are now transparent in skater/goalie frames
(colour 1/89 always, greys when half their neighbours are shadow): PC 369 (3 px), 370 (2), 371 (2), 380 (3), 381 (3),
547 (2), 549 (2). Referee frames (736-838) also have grey dots in their shadows, but there they already come out as the same
greys on palette line 0, and several are snow spray from a stop, so they are left alone.

Result: 297 frames changed (179 skater, 118 goalie), 47,897 px recoloured by the zone map, 17 shadow-dot px made transparent;
all repack (`pack.roundtrip`) with unchanged geometry. Per frame: `validation/direct_map/changes.csv`; earlier idx PNGs:
`validation/direct_map/before_idx/`; contact sheets: `validation/direct_map/sheets/` (`code/fix_sheets.py`); anthem check
renders A/B/C/D + before/after: `validation/direct_map/anthem369/` (`code/anthem_renders.py`; A vs B differ only on the 3
removed dots, 0 px otherwise).

## 94G-style shading, eyes, stick, neck (30 Nov 2026, later)

`code/g94_shade.py` re-shades the 297 skater/goalie frames on top of the direct zone map, following how NHL 94 Genesis
shades Chicago home on frames 193/194 (front) and 185/186 (back) (Genesis frame numbers from 1). Rules taken from those
frames are in the docstring: helmet 44 top / 43 middle / 45 rim, eyes 45 either side of a 38 nose pixel, neck skin, jersey
mostly 44 with 43 edges and very little 45, yoke 42 band with a 41 row under it, belt 41/40, pants 36 with 37 highlight
strips and 35 only in the crotch fold, stick 46 with no tape.
- Shading (option A, applied): inside each ramp group (helmet, rest of ramp D with the crest, ramp A, ramp B) pixels are
  ranked by PC shade, then depth inside the sprite, then top first, and cut at the 94G light/medium/dark shares
  (front-view reference shares for the standing anthem frames 369, 370, 371, 380, 381, 1104, 1105; all-frame 94G shares
  for the rest). Option B (fixed rules) is drawn in the option pages only.
- Eyes: PC 140 within 3 px of the helmet -> 45 (113 frames, 201 px).
- Neck: stick-colour PC 136 blobs touching skin -> 39 (114 frames, 272 px).
- Stick tape: small black blobs at the stick ends (touching the stick, not touching the body, 3+ px from arms/skin) -> 46
  (242 frames, 1,493 px). Gloves are nearer the arm and stay black.
15,891 re-shaded + 201 eye + 272 neck + 1,493 tape = 17,857 px changed; all repack, geometry unchanged. Per frame: `validation/g94_shade/changes.csv`;
earlier idx PNGs: `validation/g94_shade/before_idx/`; contact sheets (Chicago home): `validation/g94_shade/sheets/`
(`code/g94_sheets.py`); anthem vs 94G reference and the A/B shading options: `validation/g94_shade/anthem/`
(`code/g94_anthem_compare.py`, needs the decoded 94G frames, env `G94_FRAMES`).

## Solid top waist line, first try (30 Nov 2026) - WRONG (wrong row and colour), undone below

The top waist line (PC waist 2, 171-173, ramp B) is now solid 40 (dark) across the whole line instead of alternating
41/40 dots. Done in `code/g94_shade.py` (WAIST2), run with `--tag=g94_waist`: 246 frames (145 skater, 101 goalie), 899 px,
nothing else changed. Per frame: `validation/g94_waist/changes.csv`; earlier idx PNGs: `validation/g94_waist/before_idx/`;
close-up of the anthem frames: `validation/g94_waist/waist_closeup.png` (`code/g94_waist_closeup.py`); contact sheets:
`validation/g94_waist/sheets/` (`code/g94_sheets.py --waist`). Render backgrounds are now blue-grey (120,140,170) =
transparent instead of green, since red stripes sit next to it; the g94_shade renders were redrawn with it.

## Solid TOP waist stripe, second try (30 Nov 2026) - WRONG (changed the colour), undone below

The first try changed the MIDDLE waist row (PC waist 2, 171-173), not the top stripe; that row is back to option A.
The TOP waist stripe is PC waist 1 (168-170): red on Chicago home and gold on Boston home in NHL 95 PC. The direct
map had put it on the jersey ramp (44/43 light dots). It is now solid 40 (ramp B dark: black on Chicago home, dark gold on
Boston home), the ramp the same-coloured arm stripes use. Where the hanging sleeves' stripe pixels (arm stripe 1 / 3)
continue that row in an unbroken run they are 40 too, so the line is solid end to end (`g94_shade.top_stripe`).
Against option A: 284 frames (170 skater, 114 goalie), 1807 stripe px + 123 sleeve px; nothing else differs from option A.
Against the first try: 290 frames, 2829 px (incl. 899 middle-row px restored).
- `validation/g94_top_stripe/waist_rows_diagnostic.png` (`code/g94_waist_rows.py`): TOP STRIPE / MIDDLE / LOWER labelled
  on the anthem frames, NHL 95 PC colours beside the Genesis backport (PC home palettes: `code/pc_home_pal.json`)
- `validation/g94_top_stripe/top_stripe_closeup.png` (`code/g94_top_stripe_closeup.py`): before (option A) / after
- `validation/g94_top_stripe/sheets/` (`code/g94_sheets.py --top-stripe`), `changes.csv`, `before_idx/` (first-try state)

## TOP waist stripe in one shade (30 Nov 2026, replaces both tries above)

What Abdul meant: the top waist stripe's shading should be one solid shade, not alternating. The stripe (PC waist 1,
168-170) keeps its colour ramp (jersey ramp D here); its alternating shades collapse to the ramp's medium shade, 43
(light grey on a white jersey), across the whole stripe. No stripe changes colour; the sleeves and the middle row are
option A. The two earlier tries (middle row solid 40; top stripe + sleeve ends solid 40) are fully undone.
Against option A: 279 frames (167 skater, 112 goalie), 953 px (780 were 44, 173 were 45); nothing else differs.
- `validation/g94_top_shade/top_stripe_closeup.png` (`code/g94_top_stripe_closeup.py`): before (option A) / after,
  the top stripe outlined in yellow, Chicago and Boston home
- `validation/g94_top_shade/sheets/` (`code/g94_sheets.py --top-stripe`), `changes.csv`, `before_idx/` (second-try state)
- the row diagnostic from the second try, `validation/g94_top_stripe/waist_rows_diagnostic.png`, still names the rows

## Palette renders (30 Nov 2026, renders only, no sprite data changed)

`code/palette_backport.py` -> `validation/palette_backport/`:
- `genesis_palette_roundtrip.png` + `genesis_roundtrip.csv`: each Genesis line-2 index (unique zone-view colours), the PC
  indices it became in the 94G -> PC banks (X94G + XGAP against the decoded 94G frames), and where the current zone map
  sends those back; PC 369 drawn with the round trip.
- `boston_pc_palette_on_genesis.png` + `boston_pc_to_genesis_palette.csv`: NHL 95 PC's Boston home palette backported to a
  Genesis palette (per index: the PC colours its backport pixels came from, the biggest colour family, pixel-weighted mean,
  rounded to 3 bits a channel). Fixed parts use Genesis stock colours, not a PC derivation: blade 33, black 34, skin 38/39,
  stick 46, shadow 47 (the same colours on every 94G team line; taken from the cartridge palette). Drawn on PC 369's
  backport and 94G 194 / 186, beside the cartridge's Boston home palette.
- `unique_pc_palette_on_genesis.png` + `unique_pc_to_genesis_palette.csv`: Abdul's unique 95 PC guide palette (ACT,
  zones 144-191 all unique) backported the same way, on PC 369's backport and 94G 194 / 186. Fixed parts use Genesis
  stock. B is the unique guide palette on the PC frame (PC 369); grey placeholders (crest etc.) in cyan. The swatch
  table lists the PC zones that fed each Genesis index and what was lost. Red swatches are not placed beside green.

## All-frame contact sheets (1 Dec 2026, renders only, no sprite data changed)

`validation/contact_sheet_all/contact_sheet_all.py` -> `validation/contact_sheet_all/`:
- `page_01.png` ... `page_11.png`: every backported frame in `idx/` (520 frames, labelled `PC n`, PC numbers count from 0),
  current state (option A shading, solid 43 top waist stripe, eyes, stock stick/skin, shadow dots transparent).
  Sprites are centred in equal columns (bottom-aligned so figures line up). Blue-grey (120,140,170) = transparent.
- `palette.png`: the palette used. Line 2 is the Genesis unique-colour guide (`tools/zones.py`; one colour per index,
  no greens), not the Chicago home cartridge palette used on earlier before/after shading sheets. Line 0/1 (referee/item
  frames) uses the stock Genesis colours stored in the idx PNGs; a blank cell keeps red off green.

## Black eyes (added 21 Dec 2026)
Abdul: the eyes should be black on console. The re-shade (`code/g94_shade.py`) had copied the cartridge's eyes, painted in 45
(the helmet ramp's dark shade: grey on a white team). The cartridge now has the NHL 94 Genesis ROM's `eyefix` mod (and the
native port's Black eyes row) for its own frames, and the backports follow: `code/eyes_black.py` changed every 45 pixel with skin
(38/39) on its left and right, or on 3 of its 4 sides, to 34 (black): 181 pixels (eyes, and a mouth pixel on some front views)
on 103 frames, in `idx/`, `pack/pc_<n>_tiles.bin` (made again by `pack.py`; the pieces are unchanged) and `preview_bos_h/`.
`g94_shade.py` now paints the eyes 34, so a rebuild gives the same. The contact sheets in `sheets/` and `samples_round2/` are older
pictures and still show the old eyes.

## Team colours by a fixed zone table (21 Dec 2026)
`code/zone_table.py` (Abdul: "mapped down using colour zones, not a quantization"): every PC team colour number now goes to one
cartridge colour on line 2, the slot the cartridge's own sprites paint that zone with (sleeve/body/socks light, medium, dark ->
44/43/45; yoke band 42, the line under it and the corners 41; outer stripes 41/40, top waist stripe solid 41; middle stripes 42;
pants 37/36; crest 44). Only pixels already on line 2 change (one palette line per tile kept); skin, eyes, sticks, skates,
shadow and line 0/1 objects stay. 297 frames, 21,152 pixels changed; `pack/` tiles and `preview_bos_h/` redone; every frame
still round-trips. The PC frames come from your own disc (a JSON; see the script).

Same day, Abdul: the pants side stripe was wrong (both PC pants stripe colours went to 41, a wide stripe in one colour). The
cartridge draws it as its band colour beside stripe 1's dark (celebrate arms up facing east: `5 4 a 8 4`), so PC pants stripe 2
(B2) -> 42 and stripe 1 (B3) -> 40. 201 frames, 1,833 pixels changed.
