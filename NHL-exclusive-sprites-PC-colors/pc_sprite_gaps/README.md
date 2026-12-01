# PC sprite gaps (30 Nov 2026)

The frames the C port's PC sprite mode (NHL94Genesis-C-Port `native/pcspr.c`) still drew from the cartridge, or from a 95 PC frame in a different pose, converted to **95 PC sprite indices** (team zones 144-191, crest 192+, fixed 0-143, 255 = clear), in the same pose and pixel footprint as the Genesis frame.

| batch | what | frames | bank |
|---|---|---|---|
| 1 | penalty box men (Crowd.anim) | crowd 1Ah, 1Bh, 1Ch (16x32, side view) and 39h, 3Ah, 3Bh (16x24, front view) | `../ppv_banks/XBOX.PPV` |
| 2 | goalie ready, SPFgready | 94G 539-562 (24) | `../ppv_banks/XGAP.PPV` |
| 3 | goalie saves / moves | 94G 658, 660, 661, 662, 668, 672, 709, 674, 675, 676, 679, 685, 699, 702, 703, 704 (16) | `../ppv_banks/XGAP.PPV` |
| 4 | box side view, board / bench falls | 94G 381, 382, 383, 771, 772, 773, 777, 785, 746, 754, 755, 756, 802 (13) | `../ppv_banks/XGAP.PPV` |

59 pictures: 53 sprite frames + 6 box men. Not redrawn (the integration reuses a picture): 757 and 789 = 773; 745 = 777; 753 = 785; 786 / 787 = 754 / 755 mirrored; 788 = 756; 816 = 802 mirrored; NHLPA 93's 381-383 and 94 SNES's 365-367 = 94G 381-383. Frames 716-736 are unused and skipped.

## How they were made
- **Sprite frames (batches 2-4):** the final3l pipeline, PC arm/sock locations, the same code path as `../rendered_final3l_pc_locs/` and `X94G.PPV`: skaters by the final3l hybrid (`../training_final3l/`), goalies by the final3j goalie conversion. Fixed maps 33→8, 34→0, 38→133, 39→135, 46→136, 47→88. Taken from the all-94G render (`g94-to-pc-zones/v5/final3l/work/build_all94.py`, 28 Nov 2026; its 129 exclusives are pixel-identical to `rendered_final3l_pc_locs/94g`).
- **Box men (batch 1):** `boxmen_auto.py` runs the Genesis box-man drawing (line 2 values; the away frames are the same tiles on line 3) through the final3l per-colour model (`convert_93`, as `../snes_to_pc/` does for Genesis-style frames). One drawing per group: 1Ah-1Ch (away) and 1Dh-1Fh (home) are the same tiles, as are 39h-3Bh (away) and 3Ch-3Eh (home). The home/away colours come from the PC team palette, as for every PC sprite. `boxman_1d.npy` / `boxman_3c.npy` are the pictures used, `*_auto.npy` the raw model output.
- **Crest (30 Nov 2026, Abdul: "PC is missing crest on chest"):** the model gave the front-view box man (39h-3Eh) no crest. `build_gaps.py` `boxman_front()` adds the full 5x4 crest block (192-196 / 208-212 / 224-228 / 240-244) at rows 11-14, cols 5-9 of the 16x24 picture: centred under the nose column, one plain jersey row under the yoke, as 95 PC front-facing skaters carry it (PC 369 / 370: 5x4 block, one jersey row under the yoke, waist under it); row 10 and the jersey edge columns go back to jersey by the Genesis shade. The side-view man (1Ah-1Fh) stays without one, as 95 PC's seated box man (PC 382) has none.
- Crest check of XGAP: front-facing skaters 746, 754, 755, 802 have the full 5x4 block (20 px), 756 and 772 15 px (arm in front), side-view 381 / 382 a partial one (11 px), back views (771, 773) and lying frames (777, 785) none. Goalies have none, as 95 PC's goalies (538-553, 649-700: 0 crest pixels, 548 only 4). Two lone crest pixels were removed (`STRAY`): 543 (11,9) 212→166 and 383 (12,18) 211→165 (PC's seated man 382 has no crest). `npy/` holds the 53 frames as used.
- `build_gaps.py` checks every frame, writes `idx/`, `preview_bos_h/`, `sheets/`, `frames.csv`, `banks_index.csv` and the two banks.

## Checks (all pass)
Every listed frame present; each picture's size and silhouette equal the Genesis frame's (0 pixels differ); no index outside the valid 95 PC set, and only team zones, crest or the stock fixed indices (0, 8, 28, 31, 88, 133-136, 140, 76, 78, 89); index PNG round-trip; SPIT encode → decode → re-encode byte-identical for both banks.

## Banks
Retail 95 PC picture format (`../PPV95-FORMAT.md`, `../tools/ppv95.py`), like `X94G.PPV`:
- `XGAP.PPV`: tag = 94G frame number (4 digits). `xoff,yoff` = the Genesis frame's origin inside the picture (`-x0,-y0` of its sprite pieces), as in `X94G.PPV`. xpos/ypos copied from the census-matched 95 PC frame.
- `XBOX.PPV`: tag = the crowd frame number in decimal (0026-0028 = 1Ah-1Ch, 0057-0059 = 39h-3Bh); the home frames 1Dh-1Fh / 3Ch-3Eh use the same pictures. `xoff,yoff` = bottom centre (w/2, h), header copied from 95 PC frame 382 (its man in the box).

## Files
| path | what |
|---|---|
| `build_gaps.py`, `anim.py`, `pal.py` | build, Genesis .anim decoder, BOS colours |
| `boxmen_auto.py`, `boxman_*.npy` | box-man conversion and its output |
| `valid.json` | the valid 95 PC index set (`eval_and_build.init_valid`) |
| `npy/` | the 53 sprite frames as used (after the stray-crest fix) |
| `idx/` | index PNGs (`g94_N_idx.png`, `crowd_XX_idx.png`) |
| `preview_bos_h/` | BOS home previews |
| `sheets/` | `batch1_box_men.png`, `batch2_*.png` ... `batch4_*.png` (A Genesis, B 95 PC style in BOS home; batch 1 adds BOS away and D = crest pixels in orange), `palette_swatch.png` |
| `frames.csv`, `banks_index.csv` | per-picture checks; per-picture bank entries |

Inputs are local extracts (set by environment variables in `build_gaps.py`); no game files are stored here.
