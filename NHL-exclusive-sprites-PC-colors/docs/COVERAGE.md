# Sprite coverage: every animation, Genesis sprite mode and PC sprite mode

Built 28 Nov 2026 by `docs/coverage/tools/` (see "How it was built"). Frame numbers: Genesis counts from 1, 95 PC from 0 (Genesis N matches PC N-1 for most frames). A "frame" below is a unique (engine, frame) pair; engines are 95 PC, 94G, 93G, 94S.

## What the two modes mean
- **Genesis sprite mode**: every sprite the game draws is in 94G Genesis form: palette indices 1-15 (line 0), 17-31 (line 1), 33-47 (line 2, the team), 0 = clear. Native 94G and 93G frames come from the player's own game files at run time (the port already reads them: `port/rom94.c`, `port/fight/rom93.c`). Frames 94G does not have are ours: `pc_to_genesis_backport/` (95 PC frames) and `snes_to_pc/out/all/genesis_idx/` (SNES frames).
- **PC sprite mode**: every sprite is in 95 PC zone indices (team zones 144-191, crest 192+, stock 0/8/28/31/82/88/99/100/133-140). Native 95 PC frames are used as they are. Frames 95 PC does not have are ours: `rendered_final3l_pc_locs/`, `rendered_uncertain94_pc_zones/`, `snes_to_pc/out/all/pc_idx/`, packed in `ppv_banks/`.

## Result
Before the fixes of this round: Genesis mode 3,775 of 3,775 frames had art, PC mode 3,696 of 3,775 (79 frames: 73 94G frames, 3 93G and 3 94S frames in the same slots, had only a different-pose 95 PC look-alike or nothing). After: **3,775 of 3,775 in both modes**, with hotspots/piece tables for every non-native frame. 50 SNES-only fonts, rink pieces and bench strips are "n/a" (see leftovers).

| animation group | frames | Genesis mode before→after | native / auto-converted / flagged | PC mode before→after | native / auto-converted / flagged |
|---|---|---|---|---|---|
| Skating and movement | 864 | 864→864 | 852 / 12 / 12 | 864→864 | 852 / 12 / 12 |
| Passing and shooting | 328 | 328→328 | 328 / 0 / 0 | 328→328 | 328 / 0 / 0 |
| Checks (hip, shoulder, cross) | 232 | 232→232 | 200 / 32 / 25 | 232→232 | 209 / 23 / 13 |
| Boards, wall, bench checks (94) | 327 | 327→327 | 161 / 166 / 50 | 300→327 | 140 / 187 / 19 |
| Falls and injuries | 324 | 324→324 | 320 / 4 / 4 | 324→324 | 322 / 2 / 1 |
| Faceoff | 26 | 26→26 | 17 / 9 / 2 | 26→26 | 25 / 1 / 1 |
| Goals, cup, anthem, crowd | 295 | 295→295 | 216 / 79 / 48 | 295→295 | 239 / 56 / 40 |
| Goalie (95 PC set) | 781 | 781→781 | 564 / 217 / 190 | 758→781 | 719 / 62 / 62 |
| Goalie 94G-only (high, slam, stick2) | 65 | 65→65 | 65 / 0 / 0 | 49→65 | 9 / 56 / 56 |
| Goalie 94S-only (butterfly, sprawl) | 120 | 120→120 | 1 / 119 / 119 | 120→120 | 8 / 112 / 112 |
| Referee | 223 | 223→223 | 8 / 215 / 74 | 223→223 | 223 / 0 / 0 |
| Fights and blood (93G) | 23 | 23→23 | 23 / 0 / 0 | 23→23 | 0 / 23 / 0 |
| 94S unused slots | 17 | 17→17 | 6 / 11 / 6 | 17→17 | 6 / 11 / 6 |
| Drawn by code (pads, fonts, logos...) | 150 | 150→150 | 126 / 24 / 12 | 137→150 | 113 / 37 / 10 |

"native" = the game's own art in that mode. "auto-converted" = made by our models/tools. "flagged" = auto-converted and weaker (goalie, weak look-alike, unusual zones, may be a redraw): see `frame_coverage.csv` column `quality`.

## What was fixed this round
| gap | fix | where |
|---|---|---|
| 73 94G frames (gready 23, slambot 13, goalie high/stick/slam 16, boards 16, wall 3, bench 2 ...) where 95 PC has only a redrawn different pose: PC mode had no art for the 94G pose | all 813 non-empty 94G frames rendered in PC zones with the final3l hybrid (skaters) and the J model (goalies), PC arm/sock locations; the 129 exclusives are identical to the existing final3l set; 813/813 SPIT + PNG round trips, no invalid indices. Only the 73 new frames are committed (the other 740 are matched by native 95 PC frames and stay on the box) | `rendered_uncertain94_pc_zones/` (73 index PNGs, BOS previews, 2 sheets) |
| backported 95 PC frames had tiles but no hotspots or frame table | origin rule measured on 397 matched pairs (385 exact in x, 388 in y): 95 PC `xoff,yoff` is the origin inside the picture and 94G piece coordinates are relative to the same origin. Piece tables with origin-relative coordinates for all 520 frames, decoded back and compared with the index PNGs | `pc_to_genesis_backport/frame_table.csv`, `frames/`, `docs/coverage/pc_origin_val.json` |
| SNES frames in Genesis style had no tiles or hotspots | 343 frames packed into 8x8 tiles and pieces (identical to the committed Genesis-style PNGs), hotspot carried over from the SNES frame (checked on 33 SNES/94G pairs: exact or 1 px) | `snes_to_pc/out/all/frame_table.csv`, `pack/`, `frames/`, `docs/coverage/snes_origin_val.json` |
| PC-zone frames could not be loaded as 95 PC pictures | three SHPI banks in the retail picture format with the right `xoff,yoff`, byte-exact encode/decode round trip | `ppv_banks/` |
| no table said which frame to use in which mode | frame maps for every 95 PC, 94G, 93G and 94S frame, SPA frame lists | `docs/coverage/map_*.csv`, `spa_frame_lists.json` |

## Leftovers that cannot be fixed here (and why)
1. **Quality, not coverage.** About 890 of 3,775 frames in Genesis mode and 580 in PC mode are auto-converted. Weakest: goalies (backport 65% exact index on held-out goalies; SNES goalies about 50% agreement; pads lose the outline), stripes (28-44% exact on backports), 81 backports flagged `unusual PC zones`, 137 backports with only a weak 94G look-alike, 210 SNES frames that may be redraws of frames we already have. Nothing was proven broken; none has been seen in the game.
2. **Animation sequences for the Genesis-only SPAs** (94G: ghighl/r, gstick2l/r, gslamtop, gslambot, injuryfall; 93G: the fight set; 94S: gbutterfly, gcover, gpoke, gsprawl, pump2, onetimerb/f): our files give frames, not sequence order or timing. The 94G and 93G sequences are in the player's own 94/93 data (the port already reads the 93 fight tables); the 94S ones need the SNES data, which the port does not read. The `spa_frame_lists.json` gives the frame sets per engine.
3. **Not players**: SNES referee faceoff frames (S429-432), Stanley Cup frames (S225-229, S232) and the 50 SNES fonts, rink, bench strips and faceoff close-ups are code-drawn SNES graphics. They are listed (n/a) and not needed: 95 PC has its own referee and cup frames.
4. **Not tested in the game.** The retail picture header bytes 0-3 and xpos/ypos are not decoded (PPV95-FORMAT.md). The banks use `FB 00 00 00` and copy xpos/ypos from the nearest 95 PC frame; xoff/yoff are the ones that place the frame.
5. **95 Genesis and 96 Genesis** art is redrawn and only has the 24-frame test (`g95_g96_expansion_test/`); no full set.
6. **Genesis-locations variant** (arm/sock stripes at Genesis positions) exists only for the 165 exclusives (`rendered_final3l_genesis_locs/`); the all-frames set uses 95 PC locations.

## How it was built
- 95 PC animations: every `SPA*` sequence in `src/data/engine/frames.asm` of NHL95PC (119 sequences, 1,113 distinct frames used). 94G, 93G and 94S animations and their frames: the `spa` column of the platform census (`frames_matrix.csv`, D165). 28 SPAs exist only in a Genesis/SNES engine.
- Per frame and mode, the source is resolved in this order. Genesis mode: 94G frame -> 94G native; 95 PC frame -> matched 94G frame, else backport, else same-slot redraw; 93G -> matched 94G, else 93G native; 94S -> matched 94G/93G/95 PC, else Genesis-style conversion. PC mode: 95 PC frame -> native; 94G/93G/94S frame -> matched 95 PC frame, else rendered PC-zone frame. "Matched" = census class `match` (silhouette score 0.80, or 0.70 with sequence support, 0.75 or 0.62 for SNES).
- Files: `animation_coverage.csv` (one row per animation, counts per engine and mode), `frame_coverage.csv` (one row per frame, engine, mode: status, source, quality), `coverage_before.png`, `coverage_after.png`.

7. **All-frames 94G set not committed.** The render of all 813 94G frames in PC zones exists on the box (`/workspace/g94-to-pc-zones/v5/final3l/all94_pc_zones/`, 813/813 round trips). Only the 202 frames 95 PC cannot cover are in the repo (`X94G.PPV`). Commit the rest if Abdul wants 94G pixel art in PC colours for every pose, not only the missing ones.
