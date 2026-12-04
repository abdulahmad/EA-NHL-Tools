# Handoff

Read `PIPELINE.md` and `ITERATIONS.md` before changing the model. `CURRENT` names the latest version. Update this file and `ITERATIONS.md` at the end of every round.

## Where things stand

Branch `cursor/v12-from-final3l-11fa`, from `origin/main` at `dc0b16f9` (PR #300). No pull request. v11's expansion was rejected. v12 starts from the committed final3l pixels and keeps them: the rule edit scored worse on the frames that actually align, so the gate did not ship it.

Stored run 1 is still 0.287 wrong-colour and 0.786 IoU, and it is still ahead. The live scorer does not reproduce that pair. On the run-1 poses it reads 0.5162 and 0.6321. Bigger socks (shin scale 1.18 and 1.02) are the only constant that improved both numbers on that scorer, to 0.5028 and 0.6401. That does not beat stored run 1. Frame 290's stored new pose is still 0.697 and 0.408 against stored run 1's 0.246 and 0.772. The east turntable still shows the stick tip off the shaft.

## v12

Delivered frames are the 129 genesis-locs exclusives plus the 53 gap frames, unchanged from final3l. `export/94g/idx/`. The other Genesis frames have no committed final3l render, and they were not rebuilt from `colour_zone_map.json`.

The 55 held-out canvases behind the published 0.797 are not in the tree. On 38 committed frames whose body overlaps a coverage partner at IoU ≥ 0.70 and whose final3l family score is at least 0.50, final3l's reconstructed vs_pc is 0.645 (12,199 pixels). The rule candidate on those same frames is 0.519. Arm / waist / sock-stripe agreement is 0.564 / 0.393 / 0.519 for final3l and 0.297 / 0.381 / 0.476 for the candidate. The gate kept final3l on all 182 frames, so delivered v12 matches those final3l numbers. This reconstruction is not a rerun of the published 0.797.

## v11 results

Abdul rejected this expansion. The numbers below are the record of that round, not the current frames.



845 Genesis frames are expanded. The files are `iterations/v11-colour-expand/export/94g/idx/g94_<n>_idx.png` (paletted, his palette) and `preview_bos_h/g94_<n>_bos_h.png`.

Same-size index agreement:

| comparison | frames | mean | pixels |
|---|---|---|---|
| previous final3l genesis-locs | 129 | 0.375 | 42659 |
| real 95 PC, `match` rows, same bitmap size | 75 | 0.274 | 19598 |
| arm-stripe pixels of those real frames | 66 | 0.054 | 1863 |
| waist pixels | 66 | 0.157 | 1273 |
| sock-stripe pixels | 65 | 0.117 | 912 |

final3l published 0.797 vs_pc on 55 aligned held-out skaters. That pair dump is not in this tree, so it was not recomputed. The numbers above are lower. The stripe gap is the cost of leaving the bands on the Genesis pixels.

Sheets, both 664 px wide: `renders/compare_abdul.png`, `renders/compare_boston.png`. Columns are 94G, the new expansion, the previous expansion where that exclusive exists, and real 95 PC where the coverage map has a match. `celebrate.gif` is one north Celebrate cycle at game speed. `turntable.gif` is the model, eight facings. `textures_used.png` is unchanged.

Still wrong: 196's far ankle is the inner pixel of a two-pixel boot. On 192 the stick still splits the left boot. The east turntable still shows the stick tip off the shaft. 191 of 212 goalie frames have no pad label, so those pads are pants and jersey indices instead of 164. The crest is pasted only on N, NE and NW.

## v10 legs

Abdul's review of v09: 185 kinked at the ankle (v08 was straight). 186, 187, 188 and 189 put the ankle on the heel or the back of the leg. 190's left ankle was on the toe tip. 191's was on the heel. 192's left ankle was still on the stick. The v09 report's "stick 0" was wrong, because the joint sat on index 0 and the check only looked for index 136.

Indices on the 16 Celebrate frames, also in `iterations/v10-leg-fix/config/indices.json`:

| role | indices |
|---|---|
| stick shaft | 136 |
| skate blade | 8, 11, 17, 28, 30, 31 |
| boot (only a tagged skate, or index 0 in that skate's component) | 0 |
| sock | 181–189 |
| pants | 177–180 |
| hip (interior, not the side stripes) | 177, 180 |

The ankle is the centroid of that leg's boot and sock on the boot-top rows. A one-pixel cap above a wider boot is not the cross-section. When the stick splits the boot, the ankle is the centre of the larger piece that joins the sock. The knee is the centroid of that column at the pant/sock boundary. The hip is the top of the interior pants in the same column. A skate label above the socks is a hand and is ignored. One visible boot is shared, because there is nothing to split.

All 32 legs passed: legal index, within 0.5 px of the centroid, more than 1 px from index 136, not crossed, and on 184, 185, 192, 193 a bend under 1 px. 185's bend is 0.21 and 0.28 px. The dots were checked on the 10× lower body of every frame.

Still wrong: 196's far boot is two pixels, so the centre is the inner pixel. On 192 the stick still runs through the left boot, and the ankle is the centre of the sock side of that split.

Sheets: `docs/tilt/skel_check/celebrate_<dir>.png`, `ankle_check_1.png`, `ankle_check_2.png`.

## Plan for the 94 Genesis to 95 PC frames

The generated frames are the point of the next step. A skeleton that is a pixel off can still colour a sprite if the zone rules are kept. The mesh fit is allowed to move the skeleton with it. The warp cap stays at 2 px.

Do it in this order.

1. Mesh, in `tmpl.py`, without a new texture. The glove is `wrist + 1.3 * forearm`, which puts the forearm inside the glove. Shorten that so the glove starts at the wrist. Pull the yoke rings in so they do not stick out of the back. Reduce the pant radius and raise the sock radius so the pants stop covering the socks and the socks reach the boot. Seat the stick toe on the blade instead of leaving it floating. Keep the existing UV layout and the same template, shade and goalie textures. Do not edit `abdul_layout_v4_template.png` or `colour_zone_map.json`.

2. If a joint fit is run, it may nudge the skeleton. It must not raise the warp cap, and goalie frames stay out of the 18-frame skater mean. Capture the printed `was` column, because the overlay overwrites `new`. Say when run 1 is still ahead, and quote frame 290.

3. Expand every 94 Genesis player frame to 95 PC indices. `colour_zone_map.json` is the map and is not edited. `reverse_priority` is only the default when a Genesis index has one PC zone. Genesis 40, 41 and 42 are several PC zones, and the rules below pick which one. Human tags in the tagger are final. Auto part labels are a guide. Where a pixel is a known exception in both games (a stray eye pixel), record it and do not force it.

   - Arm bands. The Genesis band pixels are the middle band (arm stripe 2, indices 150–152), exactly where they are drawn, not extended. One pixel of stripe 1 hugs the outside of that band and one pixel of stripe 3 hugs the other side, with no gap.
   - Socks. Always two stripes. The second stripe hugs the first. Genesis 40 is stripe 1, Genesis 42 is stripe 2.
   - Waist. Waist 2 (171–173) sits on the Genesis waist band. Waist 1 (168–170) is the row above it and waist 3 (174–176) is the row below. The rows follow the curve and wrap the whole waist. If the dark waist stripe sits against black pants, move it down one row. Grey with an adjacent blue stripe is pants, not waist.
   - Crest. One contiguous piece, pasted on, 1 px under the collar and at most 2. Parts in front of it are the only mask. It is not sprayed onto jersey pixels that are not the crest.
   - Shoulder patches are placed, not left as jersey.
   - Skater eyes use the 95 PC eye colours and copy the real 95 PC eye pattern where that frame has a partner. A goalie mask eye is never more than 1 px wide.
   - Goalie gear (mask, blocker, glove, pads) is isolated per piece and recoloured into the PC zones. The copy-only pad variant is the locked base. A pixel whose PC index is also an arm stripe (144–152) takes the goalie name on a goalie frame and the arm name otherwise. The class tag is the switch.

4. Compare the new frames with the previous expansion (`rendered_final3l_genesis_locs`) on the scores that folder already publishes, and with real 95 PC where a frame corresponds. Report the numbers as they are.

5. Record the round as `iterations/v11-colour-expand` with models, textures, renders, metrics and config. Sheets, at most 1000 px wide, in Abdul's palette and in a Boston home palette, sprites centred, colour-blind safe: 94G original, the new expansion, the previous expansion, and real 95 PC where it exists. Cover skaters in each direction and the goalie frames 438, 465, 452, 495, 682, 207, 191, 524, 156 and 7. Also `textures_used.png`, one game-speed GIF of the new expanded Celebrate (a single animation), and a model turntable. Export the full frame set as paletted index PNGs in the same layout as the previous expansion. View every sheet before reporting.
