# PC-zone exclusives as 95 PC picture banks

Five banks in the retail 95 PC picture format (SHPI directory + SPIT RLE pictures, see `PPV95-FORMAT.md`), written with `tools/ppv95.py`. Pictures hold 95 PC indices (255 = clear). Tag = the source frame number as 4 digits.

| bank | pictures | tags |
|---|---|---|
| `X94G.PPV` | 158: the 94G exclusives (129), plus 94G 641-652 and 15 loose frames (716-736), and 715/718 as 95 PC art with the 94G anchor | 94G frame numbers (1-based) |
| `X93G.PPV` | 36: 93G fights (353-376) and bloody injuries (633-644), PC locations | 93G frame numbers (1-based) |
| `XSNS.PPV` | 343: 94 SNES frames 94G and 95 PC do not have, converted via Genesis style | 94S frame numbers (1-based) |
| `XGAP.PPV` | 53: 94G frames the C port's PC mode still lacked (goalie ready 539-562, goalie saves, box side view 381-383, board / bench falls); see `../pc_sprite_gaps/` | 94G frame numbers (1-based) |
| `XBOX.PPV` | 6: penalty box men from Crowd.anim (one picture for each away / home pair); see `../pc_sprite_gaps/` | crowd frame number in decimal (0026-0028, 0057-0059) |

`banks_index.csv`: per picture, width, height, `xoff,yoff` (origin inside the picture: this is what places the frame), xpos/ypos and the 95 PC frame whose header was copied. Header bytes 0-3 are `FB 00 00 00`; xpos/ypos are copied from the nearest 95 PC frame (the census best match, else frame 0). These are not decoded fields (`PPV95-FORMAT.md`) and nothing here has been loaded by the game yet. Every picture was parsed back and compared with its index PNG (pixels, size, offsets, tag) and re-encoded byte for byte: 129/129, 36/36, 343/343.

**Pixels, Dec 17, 2026 (GEO-78 v8):** `X94G.PPV` and `XGAP.PPV` now hold the v8 colour expansion (v7b: one-pixel waist stripes and the arm-stripe rules, with the unapproved automatic yoke, sleeve-order and back-crest steps undone). Same pictures, sizes, `xoff,yoff` and headers as before, so `banks_index.csv` is unchanged; the opaque pixels are the same, only zone colours changed. The PNGs in `rendered_final3l_pc_locs/` are the older render and were not refreshed. `XGAP.PPV` is byte-identical to the C port's `mods/pc-sprite-gaps/XGAP.PPV`.

**Dec 17, 2026:** `X94G.PPV` grew from 129 to 158 pictures (Abdul's change-review decisions): 94G 641-652 and the loose frames 716, 717, 719-727, 729, 733, 734 and 736 in the v8 expansion, and 715/718, which are not exclusives but 95 PC frames 141 and 99 drawn with the 94G anchors (26,26 and 9,25). `banks_index.csv` has a row for each.

**Helmet shading, Dec 17, 2026 (GEO-78, Option A):** on the 16 flat-helmet `X94G.PPV` frames (748, 759, 761, 764, 767, 769, 779, 781, 793, 796, 798, 801, 826, 827, 828, 829), helmet pixels (190/191) that sit over stock 94 Genesis index 13 (the darkest helmet shade) became 190, the darker PC helmet shade; Genesis 11/12 helmet pixels stay 191. Abdul then chose Option B for 748, 764, 781 and 796: on those four, helmet pixels over Genesis 11 (medium) also became 190, so only Genesis 12 (lightest) stays 191 (35 more pixels: 748 10, 764 10, 781 5, 796 10). In all, 140 pixels changed, all existing helmet pixels; no other pixels, black pixels or ice shadows changed.

**GEO-78 v17, Dec 18, 2026:** `X94G.PPV`, `X93G.PPV` and `XGAP.PPV` hold GEO-78 v16 (the banks of the sprite-lock-review page, rebuilt from it byte for byte: SHA-256 2a2be1bc… XGAP, 5b842e4f… X94G, ab9c07e6… X93G) plus Abdul's review export of 2026-12-18 17:14 (Toronto): 40 frames approved, 928 pixels hand-edited on 83 frames (XGAP 103, X94G 812, X93G 13), every edit applied where the pixel still held its old index. Made with `../tools/apply_lock_review.py`. Same pictures, tags, sizes, `xoff,yoff` and headers, so `banks_index.csv` is unchanged. `XGAP.PPV` is again byte-identical to the C port's `mods/pc-sprite-gaps/XGAP.PPV`.
