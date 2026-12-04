# Model iterations

One entry per round, from the first model round through the current one. Numbers are the `old` and `new` means in `fit_joints95.json` at that round's commit. `old` is run 1: 0.287 wrong-colour, 0.786 silhouette IoU, on 18 skater frames. The full floats are in each version's `metrics/summary.json`. A figure that was not in the commit is written `not recorded`.

Run 1 is still ahead on that 18-frame mean after every round below. Call no frame correct.

The plan these rounds were executing is `docs/tilt/NEXT_STEPS.md`, written after `d818bd6e`. That note records the review of the painted frozen pose: the tape on 306 was not black, the arms were still off, the waist was missing stripe colours the sprite has, there was no shading pass, and the stick was vertical in the 3D view. The model was not there yet.

Update this file at the end of every round.

## v01-step4-armfit

- PR #291, branch `cursor/model-arms-warp-11fa`. Work `9282e650`. Merge `4cc60a86`.
- Fit shared arm angles, then a 2 px warp, and propose a skinned rig.
- 18-frame mean: 0.358 wrong-colour, 0.713 IoU. Axis 7.7°. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- No `.glb` or `.obj` was committed. `not recorded`. `textures_used.png` was not produced yet. `not recorded`.

## v02-clavicle-rig

- PR #292, branch `cursor/model-rig-11fa`. Work `81b3ddc1`. Merge `f2880c1a`.
- Skin the body on a clavicle rig and refit the arms. The rig note in `NEXT_STEPS.md` places this after the arm fit and before the equipment shapes.
- 18-frame mean: 0.369 wrong-colour, 0.708 IoU. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- Mesh export `not recorded`. Texture sheet `not recorded`.

## v03-equipment

- PR #293, branch `cursor/model-equipment-11fa`. Work `960c17fc`. Merge `eb0653ba`.
- Shape the helmet, gloves and skates, and add goalie equipment. Goalie surfaces stay beside the skater build.
- 18-frame mean: 0.386 wrong-colour, 0.699 IoU. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- Mesh export `not recorded`. Texture sheet `not recorded`. The goalie texture file is in `textures/` when it was already in the tree.

## v04-solid-mesh

- PR #294, branch `cursor/model-mesh-11fa`. Work `2e421fa5`. Merge `354879a7`.
- Draw the player as a solid triangle mesh and keep limb lengths inside hockey-player ratios.
- 18-frame mean: 0.494 wrong-colour, 0.626 IoU. This is the best `new` mean of the series. Later rounds did not get back to it. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- Mesh export `not recorded`.

## v05-closed-skin

- PR #295, branch `cursor/model-body-11fa`. Work `88b681f1`. Merge `812cd884`.
- Join the skater into one closed skin and fit every facing of each step. Game-speed GIFs for celebrate, glide, skate, fallback, fall-forward and the goalie stance start here (`renders/`).
- 18-frame mean: 0.584 wrong-colour, 0.530 IoU. Worse than v04. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- Mesh export `not recorded`. Texture sheet `not recorded`.

## v06-raised-arms

- PR #296, branch `cursor/model-fix-11fa`. Work `29c0783b`. Merge `99acf715`.
- Raise Celebrate arms and seat a skeleton on every fitted sprite. `celebrate_skel.gif` in this round's renders is an animated sheet. The next round removed that kind of GIF. Do not bring it back.
- 18-frame mean: 0.570 wrong-colour, 0.563 IoU. Better than v05, short of v04. Run 1 stayed ahead.
- A separate verdict on this PR was not recorded.
- `models/skeletons_95pc.json` is the skeleton this round stored. A `.glb` was not committed. `not recorded`.

## v07-pixel-first-skel

- PR #297, branch `cursor/model-skel-11fa`. Work `f881ea18`. Merge `293219a4`.
- Read the skeleton off the sprite, then fit the pose to it. The animated skeleton sheet was deleted. Static skeleton PNGs, a turntable GIF, and `textures_used.png` were added.
- 18-frame mean: 0.570 wrong-colour, 0.563 IoU. Same stored mean as v06. Run 1 stayed ahead.
- Frame 290 in this commit's fit file: `new` 0.697 wrong-colour, 0.408 IoU. Run 1 on that frame is 0.246 and 0.772.
- The review of `celebrate_N.png` after the merge: the joints were anatomically wrong even though every one read `ok 0.0`. Sitting inside the colour zone is not the same as sitting on the joint. That check was dropped in v08.
- Turntable notes carried forward, not fixed here: forearms jammed into the gloves, a shoulder yoke out of the back, pants too big, socks too small, the stick tip floating off the blade. The goalie on frame 419 is too upright.
- Mesh export `not recorded`.

## v08-landmark-skel

- Branch `cursor/celebrate-skel-11fa`, from merge `293219a4`. Work `b5f55394`. No pull request.
- Celebrate joints only. The mesh, the textures and the GIFs were not changed.
- Each joint is the landmark measured from the pixels. The sheet reports the distance to that landmark. Pass is 1 px or less. Heel replaces ankle.
- Frames 184 and 185, facing north, were placed first. Wrists are the centre of the sleeve/glove edge. Heels are the centre of the skate just above the back of the blade. The other fourteen frames use the same rules.
- Frame 186, facing NE, has no left sleeve. The black pixels beside the head do not touch a sleeve, so they are not a glove. Shoulder, elbow and wrist on the left are `no pixels`.
- Frames 196 and 197, facing west, keep a far arm that is only a few sleeve pixels at the glove. Shoulder, elbow and wrist sit on that short span. There is no longer arm to move them onto.
- The 18-frame colour score was not rerun. It is still the v07 number. Run 1 is still ahead.
- Live sheets: `docs/tilt/skel_check/celebrate_<dir>.png`. The same files are in `renders/`.

## v09-centred-skel

- Branch `cursor/centred-skel-11fa`, from `b6f0d9e5` (PR #298, v08). No pull request. Work `8a9fc847`.
- The review of the v08 sheets: north looks pretty good. HEEL goes back to ANKLE, centred in the boot just above the heel. The heel was only the height. On NE and E the points touched the heel edge. SE 190 has the right knee out of line, and the hips come from the outer pant stripe instead of inside the pelvis at one width. On NE the neck is at the back of the neck, so the head looks jutted. The neck belongs under the head. On S 192 the left ankle catches stick pixels. Stick and blade stay out of the leg landmarks. Averaging should help.
- The same sheets had a missing left arm on 186, a far wrist on the face on 196, a far arm bunched at the neck on 198, a near arm stacked down the jersey and crossed legs on 188 and 190, and a 0.0 that was the joint scored against itself.
- Recommendation, carried out in this round: refine the skeleton before the mesh. The glove, the yoke, the pant and sock radii and the stick tip are mesh geometry in `tmpl.py`. They remain with a perfect skeleton. The arm mesh is built from the shoulder, elbow and wrist, so a wrist on the face or a missing arm would be fitted and then undone. North is usable. The side views are the average's job.
- Ankle is the middle of the boot width just above the blade. Neck is the head's screen x, just under the helmet. Hips use the north pelvis width, on interior pants 177 and 180, not stripes 178 and 179. Knees stay on the hip-to-ankle line. A hidden arm, or a wrist on the helmet, is the north pose of that step projected here. An arm that reaches a real glove keeps the measured centres.
- Measured `axis` mean 0.54 px, max 1.55, on 199 joints. 17 are between 1.0 and 1.55. North ankles are 1.12: the boot is two pixels wide with the blade on one side, and the ankle sits on the boot at the heel row, 0.5 px from the v08 point. `avg` mean 3.01 px, max 12.89, on 216 joints. The max is the extended east wrist on frame 188, which stays on the glove because that arm is drawn. 25 joints are inferred. Stick 0, face 0, crossed pairs 0, of 224 joints.
- Still off: 186's left arm is inferred on the yoke behind the head (shoulder `axis` 3.5). 196's far wrist is on the glove beside the cheek, not on skin, and still close to the face. 198's far shoulder `axis` is 3.2. 190's near arm still reaches the side glove, with the shoulder lifted off the jersey stack and the right knee back on the hip line.
- The mesh, the textures and the GIFs were not changed. The 18-frame score was not rerun. It is still v07: 0.570 wrong-colour, 0.563 IoU. Run 1 is 0.287 and 0.786 and is still ahead. Frame 290 is still 0.697 and 0.408 against run 1's 0.246 and 0.772.
- Live sheets: `docs/tilt/skel_check/celebrate_<dir>.png`. The same files are in `renders/`.

## v10-leg-fix

- Branch `cursor/leg-fix-11fa`, from `origin/main` at `1bdb80ee` (PR #299, v09). No pull request.
- Legs only. Arms, the neck, the spine, `tmpl.py`, the textures and the GIFs were not changed.
- Abdul's review of v09: 185's legs kinked again (v08 was straight). On 186/187 and 188/189 the ankle sits on the heel or the back of the leg. On 190 the left ankle is on the toe tip, on 191 it is on the heel. On 192 the left ankle is still on the stick. The v09 "stick 0" line was false: the joint sat on index 0, which is tape as well as the boot, and the check only treated index 136 as the stick.
- The stick shaft on these frames is only index 136. The blade is 8, 28 and 31 (the index set also includes 11, 17, 30). Tagged skates and gloves are index 0. Sock stripes are 184–189. Sock cloth is 181–183. Pants are 177–180, and the hip uses the interior 177 and 180.
- Each leg is the tagger's skate and sock-stripe label, plus the sock and boot pixels in that component. A skate label that sits above the socks is a hand and is dropped. Index 0 on the stick is not a boot. One visible boot (a side view) is shared by both joints, because there is no second component to split.
- The ankle is the centroid of that leg's boot and sock on the boot-top rows. A one-pixel cap above a wider boot is skipped. When the stick cuts the boot, the ankle is the centre of the larger solid piece, not the hole. The knee is the centroid at the pant/sock boundary of that column. The hip is the top of the interior pants in that column.
- Hard tests, 16 frames, 32 legs: the index under the ankle is boot or sock, under the knee is pants or sock, under the hip is interior pants; the ankle is within 0.5 px of that centroid; no leg joint is within 1 px of index 136; the legs do not cross; on 184, 185, 192 and 193 the hip-knee-ankle bend is under 1 px. All 32 passed. The table is `metrics/leg_tests.json`.
- 185 is straight again (bend 0.21 and 0.28 px) and the dots sit in the boot at the top, not on the blade. 190 and 191 are on the boot top, not the toe or the heel. 192's left ankle is on the sock beside the shaft, not on index 136.
- Still off: on 196 the far boot is two pixels wide, so the centre falls on the inner pixel and reads as the edge. On 192 the stick still splits the left boot, and the ankle is the centre of the piece that joins the sock.
- The 18-frame colour score was not rerun. It is still v07: 0.570 wrong-colour, 0.563 IoU. Run 1 is 0.287 and 0.786 and is still ahead. Frame 290 is still 0.697 and 0.408 against run 1's 0.246 and 0.772.
- Sheets: `docs/tilt/skel_check/celebrate_<dir>.png` and `ankle_check_1.png`, `ankle_check_2.png`. Both check sheets are under 1000 px wide. Work `884c809c`.

## v12-from-final3l

- Branch `cursor/v12-from-final3l-11fa`, from `origin/main` at `dc0b16f9` (PR #300). No pull request. v11's fresh expansion was rejected: black or olive torsos, pads missing, crest only on N/NE/NW, empty previous column, mesh constants never scored.
- Base is the committed final3l pixels: `rendered_final3l_genesis_locs` for the 129 exclusives, and `pc_sprite_gaps/npy` for 53 more. Not a new expansion from `colour_zone_map.json`.
- A rule edit (arm against torso, goalie right arm, arm bands, two sock stripes, waist 2/1/3, crest under the collar, pad index 164 on a labeled pad, mask eye at most 1 px) was scored and then rejected. On 38 frames with body IoU ≥ 0.70 and final3l family vs_pc ≥ 0.50, final3l is 0.645 and the candidate is 0.519 (12,199 pixels). Arm / waist / sock agreement is 0.564 / 0.393 / 0.519 for final3l and 0.297 / 0.381 / 0.476 for the candidate. The gate kept final3l on every frame. Delivered v12 equals final3l.
- The published 0.797 is not recomputed. The 55 held-out canvases and `percolor.aligned_arrays` are not in the tree. Zero of those 55 frames have a committed final3l image.
- Mesh, live `framed_metrics` on the 18 skater frames. Stored run 1 stays 0.287 / 0.786 and is still ahead. The live scorer reads the run-1 poses at 0.5162 / 0.6321, so it does not reproduce the stored pair. v11's five constant edits score 0.5177 / 0.6257 on those poses and 0.6240 / 0.5406 on the stored new poses, worse than the run-1 constants. Bigger socks (shin scale 1.18, 1.02) are the only change that raised both numbers, to 0.5028 / 0.6401 on the run-1 poses and 0.6092 / 0.5548 on the stored new poses. Glove, yoke, thigh and stick toe stayed at the run-1 numbers. A goalie crouch did not beat the stored lean on both numbers, and goalie frames stay out of the 18. Frame 290, remeasured on the run-1 pose, is 0.454 / 0.689, against stored run 1's 0.246 / 0.772. The stored new pose on 290 is still 0.697 / 0.408. The east turntable still shows the stick tip off the shaft.
- Sheets, both palettes, pages under 900 px and under 1000 px wide: `renders/compare_abdul_1.png` through `_3.png` and `compare_boston_1.png` through `_3.png`. Columns are 94G, v12, final3l, real 95 PC. The final3l column is filled. Real 95 PC is shown only where the alignment passed; otherwise the cell says "no aligned 95 PC". Celebrate skeleton sheets are `celebrate_skel_<dir>.png` for frames 184–199. `celebrate.gif` is the native 95 PC cycle (frames 184, 185, 184) at 60 Hz, 200 / 667 / 83 ms. `turntable.gif` is eight facings. `textures/textures_used.png`.
- Still wrong: the delivered pixels are final3l, so final3l's own misses remain. 79 goalie frames in this set have no pad label and 43 have no right-arm label; those were flagged and not invented. On 196 the far boot is still the inner pixel. On 192 the stick still splits the left boot. The east stick tip is still detached.

## v11-colour-expand

Abdul rejected this round. The entry stays as the record.



- Branch `cursor/leg-fix-11fa`, after v10. No pull request.
- The mesh constants in `tmpl.py` moved: the glove centre is 0.55 forearm-lengths past the wrist instead of 1.3, the thigh tube is narrower, the shin tube is wider, the yoke's back radius is smaller, and the stick toe is 0.82 of its old length. No joint refit was run. The 18-frame mean is still v07: 0.570 wrong-colour, 0.563 IoU. Run 1 is 0.287 and 0.786 and is still ahead. Frame 290 is still 0.697 and 0.408 against run 1's 0.246 and 0.772. The east turntable frame still shows the stick tip detached.
- Every 94 Genesis frame (845) was expanded to 95 PC indices by `scripts/expand_94g.py`. `colour_zone_map.json` was not edited. Genesis 40/41/42 on an arm are the middle band, with one pixel of stripe 1 and stripe 3 hugging that band and not running past its ends. Socks are two stripes. The waist is waist 2, with waist 1 above and waist 3 below, per column. A dark waist index against pants 177 moves down a row. Genesis 36 touching jersey 43/44/45 stays pants. The crest is a 5×4 block, 1 px under the collar, on N, NE and NW, and the stick and gloves mask it. Shoulder patches are index 160 on the yoke. Skater eyes are 140. A goalie mask eye wider than 1 px is reduced to its centre column. Pads are 164 where the tagger marked them.
- Same-size index agreement, not the aligned final3l score. Against `rendered_final3l_genesis_locs`: 0.375 on 129 frames (42,659 pixels). Against real 95 PC where `map_g94_frame_to_pc.csv` says `match` and the bitmaps are the same size: 0.274 on 75 frames (19,598 pixels). Where the real frame's pixel is an arm stripe: 0.054 (66 frames). Waist: 0.157. Sock stripes: 0.117. final3l's published held-out vs_pc is 0.797 on aligned pairs. That workspace is not in this tree, so that number was not recomputed. These figures are lower, and the stripe gap is what the Genesis-location rule costs against real 95 PC.
- 21 of 212 goalie frames have a pad label. The other pads stay in the pants and jersey indices. No stray eye pixels (not index 34 or 45) were found.
- Export: `export/94g/idx/g94_<n>_idx.png` and `export/94g/preview_bos_h/g94_<n>_bos_h.png`. Sheets: `renders/compare_abdul.png`, `renders/compare_boston.png` (664×2880). `renders/celebrate.gif` is SPAcelebrate direction 0 at 60 Hz, ticks 12, 40, 5. `renders/turntable.gif` is eight facings. `renders/textures_used.png` is the unchanged texture sheet.
