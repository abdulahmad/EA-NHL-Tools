# Sprite coverage: every animation, Genesis sprite mode and PC sprite mode (exclusive sprites only)

Built 28 Nov 2026 by `docs/coverage/tools/`. Scope: the **exclusive** sprites, meaning frames that 95 PC does not have (94G exclusives, 93G fights and blood, SNES exclusives, and 95 PC frames 94G does not have). Frame numbers: Genesis counts from 1, 95 PC from 0 (Genesis N matches PC N-1 for most frames). A "frame" is a unique (engine, frame) pair; engines are 95 PC, 94G, 93G, 94S.

## What the two modes mean
- **Genesis sprite mode**: every sprite in 94G Genesis form: palette indices 1-15 (line 0), 17-31 (line 1), 33-47 (line 2, the team), 0 = clear. Native 94G and 93G frames come from the player's own game files at run time (the port already reads them: `port/rom94.c`, `port/fight/rom93.c`). Frames 94G does not have are ours: `pc_to_genesis_backport/` (95 PC frames) and `snes_to_pc/out/all/genesis_idx/` (SNES frames).
- **PC sprite mode**: every sprite in 95 PC zone indices (team zones 144-191, crest 192+, stock 0/8/28/31/82/88/99/100/133-140). Native 95 PC frames are used as they are. Frames 95 PC does not have are ours: `rendered_final3l_pc_locs/` (93G and 94G exclusives), `snes_to_pc/out/all/pc_idx/`, packed in `ppv_banks/`.

## Result
Unique frames (50 SNES fonts, rink pieces and bench strips are left out as n/a):

| | frames | covered | partial |
|---|---|---|---|
| Genesis sprite mode | 3,529 | **3,529** | 0 |
| PC sprite mode | 3,529 | **3,450** | **79** |

The 79 partial frames in PC mode are **not exclusives**: they are 73 94G frames (gready 23, unused 13, boards 16, goalie high/stick/slam 16, wall 3, bench 2) where 95 PC redrew the animation with a different pose, plus 3 93G and 3 94S frames that point to the same wall frames. They are out of scope: PC mode uses the nearest 95 PC redraw (its frame number and score are in `frame_coverage.csv` and `map_g94_frame_to_pc.csv`, column `pc_mode_source`). No art was made for them.

Per animation group (a frame used by two groups counts in both):

| animation group | frames | Genesis mode covered | native / auto / flagged | PC mode covered | native / auto / flagged |
|---|---|---|---|---|---|
| Skating and movement | 864 | 864/864 | 852 / 12 / 12 | 864/864 | 852 / 12 / 12 |
| Passing and shooting | 328 | 328/328 | 328 / 0 / 0 | 328/328 | 328 / 0 / 0 |
| Checks (hip, shoulder, cross) | 232 | 232/232 | 200 / 32 / 25 | 232/232 | 209 / 23 / 13 |
| Boards, wall, bench checks (94) | 327 | 327/327 | 161 / 166 / 50 | 300/327 | 140 / 160 / 46 |
| Falls and injuries | 324 | 324/324 | 320 / 4 / 4 | 324/324 | 322 / 2 / 1 |
| Faceoff | 26 | 26/26 | 17 / 9 / 2 | 26/26 | 25 / 1 / 1 |
| Goals, cup, anthem, crowd | 295 | 295/295 | 216 / 79 / 48 | 295/295 | 239 / 56 / 40 |
| Goalie (95 PC set) | 781 | 781/781 | 564 / 217 / 190 | 758/781 | 719 / 39 / 62 |
| Goalie 94G-only (high, slam, stick2) | 65 | 65/65 | 65 / 0 / 0 | 49/65 | 9 / 40 / 56 |
| Goalie 94S-only (butterfly, sprawl) | 120 | 120/120 | 1 / 119 / 119 | 120/120 | 8 / 112 / 112 |
| Referee | 223 | 223/223 | 8 / 215 / 74 | 223/223 | 223 / 0 / 0 |
| Fights and blood (93G) | 23 | 23/23 | 23 / 0 / 0 | 23/23 | 0 / 23 / 0 |
| 94S unused slots | 17 | 17/17 | 6 / 11 / 6 | 17/17 | 6 / 11 / 6 |
| Drawn by code (pads, fonts, arrows, logos...) | 106 | 106/106 | 90 / 16 / 10 | 106/106 | 89 / 17 / 10 |
| Unused (no SPA, no code write) | 44 | 44/44 | 36 / 8 / 2 | 31/44 | 24 / 7 / 13 |

"native" = the game's own art in that mode. "auto" = made by our models and tools. "flagged" = auto-converted and weaker (goalie, weak look-alike, unusual zones, may be a redraw) or only a different-pose redraw: see `frame_coverage.csv` column `quality`.


## Frame labels
Each frame is labelled by the SPA tables that actually list it (`docs/coverage/tools/parse_spa_labels.py`, read from `frames94.asm`, `frames93.asm`, `frames94s.asm` and 95 PC `frames.asm`). Frames no SPA table lists, but that a direct write in the game's source sets (arrows, pads, stars, gloves, fonts, hats, the cup overlay, nets), are `code:…`. Frames neither a table nor a write uses are `unused`. The old labels followed the nearest preceding SPF symbol, which is why the unused skater frames 714–737 (and the pad-3/pad-4 arrows and stars 838–845) were called `slambot`, and why 381–383 were called `wallleft+1` even though `SPAwallleft` / `SPAwallright` use them (`SPFPen` = 377). `SPAgslamtop` / `SPAgslambot` are the goalie post-goal stick slam, frames 706–713 only (`SPFslamtop` = 708, `SPFslambot` = 712). Boards start at 738.

## What was added this round
| gap | fix | where |
|---|---|---|
| backported 95 PC frames had tiles but no hotspots or frame table | origin rule measured on 397 matched pairs (385 exact in x, 388 in y): the 95 PC `xoff,yoff` is the origin inside the picture and 94G piece coordinates are relative to the same origin. Origin-relative piece tables for all 520 frames, decoded back and compared with the index PNGs | `pc_to_genesis_backport/frame_table.csv`, `frames/`, `docs/coverage/pc_origin_val.json` |
| SNES frames in Genesis style had no tiles or hotspots | 343 frames packed into 8x8 tiles and pieces (identical to the committed Genesis-style PNGs), hotspot carried over from the SNES frame (33 SNES/94G pairs: exact or 1 px) | `snes_to_pc/out/all/frame_table.csv`, `pack/`, `frames/`, `docs/coverage/snes_origin_val.json` |
| PC-zone exclusives could not be loaded as 95 PC pictures | three SHPI banks in the retail picture format with the right `xoff,yoff`, byte-exact round trip: `X94G.PPV` (the 129 94G exclusives), `X93G.PPV` (36), `XSNS.PPV` (343) | `ppv_banks/` |
| no table said which frame to use in which mode | frame maps for every 95 PC, 94G, 93G and 94S frame, SPA frame lists | `docs/coverage/map_*.csv`, `spa_frame_lists.json` |

## Leftovers
1. **Quality, not coverage.** About 890 frames in Genesis mode and 500 in PC mode are auto-converted. Weakest: goalies (backport 65% exact index on held-out goalies; SNES goalies about 50% agreement; pads lose the outline), stripes (28-44% exact on backports), 81 backports flagged `unusual PC zones`, 137 backports with only a weak 94G look-alike, 210 SNES frames that may be redraws of frames we already have. Nothing was proven broken; none has been seen in the game.
2. **79 non-exclusive frames in PC mode** use 95 PC's own redraw with a different pose (see Result). Not rendered, by decision.
3. **Animation sequences for the Genesis-only SPAs** (94G: ghighl/r, gstick2l/r, gslamtop, gslambot, injuryfall; 93G: the fight set; 94S: gofallback, gokneehold, goaliepoke, gofallglove/gofallstick, pump2, onetimeb/f): our files give frames, not sequence order or timing. The 94G and 93G sequences are in the player's own 94/93 data (the port already reads the 93 fight tables); the 94S ones need SNES data the port does not read. `spa_frame_lists.json` gives the frame sets.
4. **Not players**: SNES referee faceoff frames (S429-432), Stanley Cup frames (S225-229, S232) and the 50 SNES fonts, rink, bench strips and faceoff close-ups are code-drawn SNES graphics: listed, not needed (95 PC has its own referee and cup frames).
5. **Not tested in the game.** The retail picture header bytes 0-3 and xpos/ypos are not decoded (`PPV95-FORMAT.md`). The banks use `FB 00 00 00` and copy xpos/ypos from the nearest 95 PC frame; xoff/yoff place the frame.
6. **95 Genesis and 96 Genesis** art is redrawn and only has the 24-frame test (`g95_g96_expansion_test/`).
7. **Genesis-locations variant** (arm/sock stripes at Genesis positions) exists only for the 165 exclusives (`rendered_final3l_genesis_locs/`).

## How it was built
- 95 PC animations: every `SPA*` sequence in `src/data/engine/frames.asm` of NHL95PC (119 sequences, 1,113 distinct frames). 94G, 93G and 94S animations and their frames: the `spa` column of the platform census (`frames_matrix.csv`, D165). 28 SPAs exist only in a Genesis or SNES engine.
- Frame labels and SPA membership come from the animation tables and from direct `#SPF…` / frame writes in source (not from the nearest preceding SPF symbol).
- Per frame and mode, the source is resolved in this order. Genesis mode: 94G frame -> 94G native; 95 PC frame -> matched 94G frame, else backport, else same-slot redraw; 93G -> matched 94G, else 93G native; 94S -> matched 94G/93G/95 PC, else Genesis-style conversion. PC mode: 95 PC frame -> native; 94G/93G/94S frame -> matched 95 PC frame, else rendered PC-zone exclusive, else (the 79) the nearest 95 PC redraw, marked partial. "Matched" = census class `match` (silhouette score 0.80, or 0.70 with sequence support, 0.75 or 0.62 for SNES).
- Files: `animation_coverage.csv`, `frame_coverage.csv` (one row per frame, engine and mode: status, source, quality), `coverage_before.png` (before this round's hotspot and bank work; the frame counts are the same because the 73 non-exclusive frames are not rendered), `coverage_after.png`.
