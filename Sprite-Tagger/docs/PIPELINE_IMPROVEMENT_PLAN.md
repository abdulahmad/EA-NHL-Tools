# Pipeline improvement plan

Measured 3 Dec 2026 from the sprites and the tags, with `scripts/tilt95_measure.py`. That script only reads. It does not write tags, pixels, joints or poses.

Frame numbers here are 95 PC, counting from 0. `3D-Player-Model-EXPERIMENTAL/nhl95pc/v5_mesh/fit6r.json` stores the same frames plus one (its 307 is this 306). Direction, orientation and class come from `tags_final`. A human tag is final. Nothing below proposes changing one. Of the eleven frames, only 369 has a human direction, orientation and class. The others are the auto values the code already returns.

## How 306 is lying

**82° from upright, 8° above the ice plane.** That is the helmet-centre to skate-midpoint axis of the same pose, seen from the side, converted at the 25° camera the solver uses. The two side views agree: frame 314 (E) is 82.4° from vertical on the sprite, frame 330 (W) is 82.7°. Both directions are table tags at conf 0.95 (`PCSPA@3330` slots 2 and 6). Both skate masks are compact boxes. `skater_skeleton.tilt` returns the same screen angle to a hundredth of a degree.

Frame 306 itself does not show this. It is the north view of `SPAfallfwd` step 2 (the 100-tick hold; siblings E 314, S 322, W 330). On that sprite the same axis is 6.7° from vertical and the trunk is 2.6°. A body pointing away from the camera is vertical on the screen at any pitch. That is why an upright render can match frame 306 and still be the wrong pose.

### How the number was derived

Landmarks come from `joints95.body_masks`, with none of the upright cuts in `joints_of`:

- head: helmet, plus face pixels touching it (a goalie uses the mask)
- neck: the yoke pixels at the head end of the head-to-pants axis
- pelvis: the pants pixels at that same end (the waist, not the middle of the thighs)
- feet: the midpoint of the two skate centroids, blades included
- shadow: palette indices 82, 88 and 99, used only as a check

The trunk is pelvis to neck. The body axis is feet to head. Screen tilt is `skater_skeleton.tilt`: 0 means the lower end is straight down the sprite, 90 means the axis is horizontal.

The ice angle uses the camera in `fit_joints95.project` and `tmpl.joints`. Body frame x is the player's right, y is up, z is forward. Facing 0 is north. Pitch 0 is upright; pitch 90 lies along +z (face down). For a sagittal axis seen from due east or west, a screen angle γ becomes an ice pitch α = atan(tan(γ) · cos φ). γ of 0° or 90° does not depend on φ. At φ = 25° and γ = 82.5°, α = 82°.

Three checks, all on these pixels:

- The bottom row of the helmet on frame 314 to the skate midpoint is 86.8° from vertical on the sprite, against 82.4° to the helmet centre. The extra is the head's own height. The contact line of the body is about 3° off horizontal.
- The north-view body is 21.3 px and the east-view body is 30.2 px, ratio 0.71. A flat body foreshortens by sin φ, which gives φ ≈ 45°. `3D-Player-Model-EXPERIMENTAL/scripts/FINDINGS.md` already reports that the fall art is drawn as if from about 55° (a 46–61 band), while upright frames fit 25°. At φ = 55° the same 82.5° screen angle converts to 77° from upright, 13° above the ice. The camera moves the world angle by about 5°. It does not make the pose upright.
- Frame 322 (south) cannot check the body axis. Its left skate mask is a one-pixel strip from the top of the sprite to the hands (`tilt95_measure._skate_ok` rejects it). The waist-to-yoke axis on that frame does point the right way: the neck is below the waist, which is the head toward the camera.

Confidence is high that 306 is lying within about 10° of the ice. The last few degrees are the helmet centre versus its lower edge, and 25° versus the steeper fall camera. It is not 0°, and it is not a claimed 90.0°.

The trunk on the same side views is 76.7° (E) and 74.0° (W) from vertical, 75° and 72° from upright at φ = 25°. The shoulders sit a few pixels off the skate-to-helmet line. That is chest thickness and a slightly raised hip, not a second pose.

Shadow pixels touch 23% of the body on 306, 5% on 184 and 3% on 369. The shadow agrees that 306 is on the ice. It is not how the angle was measured.

## Tilt table

Screen angles are this frame alone. The ice pitch is the pose, from the other facings of the same SPA step, at φ = 25°. "Above the ice" is 90° minus the pitch. An end-on facing (N or S) hides a sagittal pitch, so its screen angle is not the ice angle.

| frame | facing | orientation (source) | screen trunk | screen body | body length | ice pitch of the pose |
|---|---|---|---|---|---|---|
| 0 | N | upright, shape, bbox | 2.6° | 0.0° | 24.1 | Glide pose, shared with 10 and 25. Eight views, φ = 25°: body 13° from upright (rmse 2.0 px), trunk 12° (rmse 1.6 px). 77° and 78° above the ice. |
| 10 | E | upright, shape | 14.7° | 15.3° | 22.7 | Same glide pose. This is the side view. Head-to-waist on this sprite is 28°, and 27° on the west view (frame 30). The yoke-to-waist axis is the 15°. The head sticks forward of the collar. |
| 25 | SW | upright, shape | 5.7° | 7.0° | 18.9 | Same glide pose, so 13° body / 12° trunk, not the 6° this facing shows. The sprite is 19 px head-to-skate against 24 px on frame 0 and 27 px on the standing front (369). Knees are bent. The trunk is a mild lean. |
| 184 | N | upright, shape | 4.0° | 1.0° | 25.5 | Celebrate step 0, eight facings. Trunk fit 1° from upright, rmse 1.1 px. Body fit 2°, rmse 3.5 px. Shoulders-up is the arms. The trunk is straight. |
| 289 | S | in_between, table-name via 94G SPAflip | 11.1° | 2.6° | 22.6 | Fallback step 1. The wide views (281, 297) are 51° and 62° from vertical on the body, 70° and 71° on the trunk. Their direction tags are ambiguous (the frames also sit in other SPAs), so this is not converted to a single ice pitch. Partway down. Not upright, not flat. |
| 290 | S | face_up, table-name via 94G SPAfallback | 1.7° | 1.3° | 22.1 | Face-up hold. Trunk on the two widest sprites is 86.3° (frame 282) and 89.1° (frame 298) from vertical. Those direction tags are ambiguous (SE, NW). Lying, a few degrees off the ice. Less firm than 306 because the facing is not a clean side view. |
| 304 | N | in_between, table-name via SPAfallfwd | 3.4° | 0.9° | 24.9 | Fall-forward step 0. Side views: body 42.3° and 43.7°, trunk 37.9° and 33.7°. Eight-view fit at φ = 25°: body 37° (rmse 2.6 px), trunk 33° (rmse 0.8 px). About 35° from upright, about 55° above the ice. |
| 306 | N | face_down, table-name via SPAfallfwd | 2.6° | 6.7° | 21.3 | **82° from upright, 8° above the ice.** Side views above. Helmet-bottom line 87° from vertical on the sprite. |
| 369 | S | upright, human | 3.0° | 0.3° | 26.6 | One drawing, reused for every slot of several SPAs. No second facing. Length matches 184 (25.5 px). Upright. |
| 407 | N | in_between, shape, goalie | 7.6° | 10.7° | 21.0 | `SPAgglover`, eight facings. Body on the side views 15.8° and 19.6°. Eight-view body fit 16° (rmse 3.0 px). The trunk landmark is not usable: on the east view it is under 4 px, because pad colour and pants colour occupy the same region. Roughly upright, on the order of 15°. |
| 419 | S | in_between, shape, goalie | 15.9° | 8.5° | 20.0 | Same goalie pose as 407. |

Stored template lean for comparison (`tmpl.joints`: 0 upright, +90 face-down along +z). The refit may move `lean` by −25° to +35° from the Nov 2026 value (`fit_joints95.STEP`) and no further.

| frame | facing in the fit | old lean | new lean | screen trunk of the new pose, this facing |
|---|---|---|---|---|
| 0 | N | 36.9 | 31.9 | 0.0° |
| 10 | E | 30.7 | 30.7 | 33.3° |
| 25 | SW | 46.4 | 36.4 | 37.3° |
| 184 | N | −15.1 | −15.1 | 0.0° |
| 289 | S | 30.4 | 30.4 | 0.0° |
| 290 | S | 25.7 | 25.7 | 0.0° |
| 304 | N | −6.6 | −1.6 | 0.0° |
| 306 | N | −37.3 | −37.3 | 0.0° |
| 312 | E | 45.9 | 45.9 | 48.7° |
| 328 | W | 53.7 | 53.7 | 56.4° |
| 369 | S | −28.9 | −18.9 | 0.0° |

A pure forward or back lean projects to 0° of screen trunk on a north or south view. The fitter can improve silhouette IoU without ever seeing the pitch. Frame 306 did: wrong-colour 0.297 → 0.233, IoU 0.761 → 0.793, lean unchanged at −37°. From −37° the clamp can reach −2° at most. The side-view axis needs about +80°. It is unreachable, and the sign is backward (face-up lean on a face-down pose).

Frame 304 and frames 312 and 328 are one animation step and three poses. The leans are −2°, +46° and +54°, and the screen trunks of those poses are 0.0°, 48.7° and 56.4°. The sprite's own side views are 38° and 34° on the trunk (42° and 44° on the body). The side-view fits are in the right range. The north-view fit is upright. The fit does not have a root orientation for the pose. It has a separate pose per sprite, and the end-on sprite does not determine it.

## What the solver does with root orientation

`tmpl.joints` builds the spine as `(0, cos lean, sin lean)` in the player frame. Pitch exists. Nothing else in the 95 PC path lets it go past a small band, and several steps assume the body hangs down the screen.

1. `joints95._head_neck` puts the neck at `chin_y + 1`, one pixel under the chin in screen y. The comment says the neck is under the head, not at the middle of a leaning torso.
2. `joints95.joints_of` cuts pants and socks to pixels at or below `neck.y + 2` (`_cut_above`). A hip above the neck drops that whole leg.
3. `joints95._legs` takes the hip as the top of the thigh (`ys.min()`) and the ankle as the top of the skate. A knee above the hip, or an ankle above the knee, is deleted.
4. `joints95._shoulders_from_torso` looks for the shoulder line a couple of pixels under the neck.
5. `joints95.main` checks that hip, knee and ankle have increasing screen y on frames 0, 369, 184 and 306.
6. `fit_joints95` starts from the Nov 2026 pose and clamps `lean` to old ± the `STEP` band (−25, +35). Limb angles have wide bands. The root does not. `descend` also rejects a step that is 0.02 worse than the old metrics, and `fit_frame` keeps the old pose unless the new one is better on one metric and within 0.003 on both.
7. The score is silhouette IoU and wrong-colour on that one sprite (`metrics_of`), plus a small joint term. Shadow is excluded. Shades of one part count as one class. An upright body and a flat body have almost the same silhouette from the north, so the score accepts the upright one.
8. `skeleton3d.AnimFit._obs_arrays` skips `face_up` and `face_down` ("lying poses do not share the upright skeleton"). `fit_squash` and `priors` skip them too. The fitted squash is 0.4, which is sin 24°, the upright camera. The lying frames never enter the average.
9. `skater_skeleton.posefit` already walks landmarks along the head-to-pants axis and does not assume the body is vertical. `tilt` is the screen angle of that axis. Neither is called by `joints95` or `fit_joints95`. `posefit`'s facing index is the old editor's (its front set is `d in (3, 4, 5)`), not the tagger's 0 = N. Calling it with a tagger direction will swap left and right. `tilt` does not use facing and is safe. The measurement script uses `tilt` only.

`right_vector` does use the facing, for left versus right. The missing degree of freedom is pitch.

## Priorities

Each step names the change, the files, what should move in the numbers we already have, the risk, and the size of the change. Size is which code moves, not a schedule. No new metric value is claimed; the "moves" lines say which existing number the change is aimed at.

### 1. One pose per animation step, with the root pitch free

Fit the eight facings of one SPA step as one pose. Seed `lean` from the side-view axis in the table above, and let it travel the whole range `tmpl` already understands (about −90 face-up to +90 face-down), not old ± 35°. Score every facing of the step. Keep a frame's own limb angles only where a facing is genuinely a different drawing.

Files: `fit_joints95.fit_frame`, `fit_joints95.STEP`, `fit_joints95.loss`, `tmpl.joints` (no change to the formula, only to the range the fitter may use). The step lists are `data/anims_95pc.json` (`SPAfallfwd` is `PCSPA@3330`, `SPAfallback` is `PCSPA@3506`, `SPAglide` is `PCSPA@1298`).

What should move: frame 306's lean off −37° toward about +80°. Frame 304's lean off −2° toward the 33–37° its own side views already measure. The glide lean (31–36°) is already near the 28° head-to-waist of frames 10 and 30; do not push it to 80° just because 306 needs 80°.

Risk: the eight drawings are not one rigid pose. `FINDINGS.md` measured that, and frame 322's skate mask shows it. A shared pose will raise IoU error on a facing that was hand-drawn differently. That increase is the point of the next item: report it per facing instead of hiding it. Also, φ is 25° for upright art and nearer 45–55° for the fall art. A single φ will not hit both the side-view angle and the north-view length of 306 (21 px versus 30 px). Fit φ per pose, or accept a length error on the end-on view. Do not "fix" it by bending the bones.

Size: medium. The pose vector and the camera already exist. The new part is the shared pose and the seed. Do not free `Lt`, `Lua`, `Lth` and the radii. A previous refit pinned them at the minimums in `tmpl.joints` and the legs disappeared (`fit_joints95` docstring).

### 2. Score the axis, not only the silhouette

Add the screen angle of the trunk and of the body axis, on every facing, to the score. Weight the side facings. Keep IoU and wrong-colour. They are the right test of shape and of colour once the root is right, and they are the wrong test of pitch on an end-on view.

Files: `fit_joints95.loss`, `fit_joints95.metrics_of`, `tilt95_measure` for the target angles. Write the per-facing angle error next to the existing means in `data/fit_joints95.json`.

What should move: frame 306 can no longer gain 0.036 of wrong-colour and 0.032 of IoU while its side-view axis stays 80° away from the sprite. The current means (old 0.290 / 0.794, new 0.253 / 0.813 on 18 frames) stay as the shape score. They are not a pitch score.

Risk: the joint term is already small (`0.010 * joint_rmse`, plus 0.08 if the error exceeds 12 px) and the angle term can dominate and fold a limb. Cap it, and do not let it fight a human tag. There are no human orientation tags on these fall frames; the auto `face_down` / `face_up` / `in_between` values are what the code uses today.

Size: small. One term in `loss`, and a column in the json.

### 3. Joints along the body axis when the frame is not upright

`posefit` already does this in 2D. The measurement script's waist and neck are the same idea on `body_masks`: project onto the head-to-pants axis, take the end nearer the head. Use that whenever `tags_final.orientation` is `face_down`, `face_up` or `in_between`. Keep the current screen-down rules for `upright`. Do not overwrite a human orientation, and do not invent one: 870 of 1134 orientation tags are the bounding-box rule (`shape`), which calls a tall sprite upright. Frame 306 is `face_down` only because the census name says so (conf 0.7). A tall end-on lie will keep being called upright by the bbox rule until a person tags it or the animation name does. The side-view siblings are how the fitter finds out anyway, which is priority 1. The joint placer should follow the pose, not the bbox.

Files: `joints95.joints_of`, `joints95._legs`, `joints95._head_neck`, `joints95._shoulders_from_torso`. Leave `tags_final` as the only reader of the tag files.

What should move: on frame 322 the feet midpoint stops landing on the hands. On frame 306 the review check in `joints95.main` stops requiring the ankle to be below the hip in screen y. The chain along the body replaces that check.

Risk: `posefit`'s facing index. Convert with `tags_final.OLD_DIR` or, better, do not call `posefit`. Copy the axis projection. A wrong left/right on a lying frame poisons the bone the average skeleton is built from.

Size: medium. One module, the landmark rules. The upright path stays.

### 4. Read the stick from its pixels

`fit_frame` tries the parametric stick (`STICKP`) and then keeps it only if IoU and wrong-colour both pass the 0.003 gate. On this refit the tag is `pose` for 17 frames and `kept` for frame 288. No frame took `pose+stick`. Frame 0 has no stick dict because the Nov 2026 fit had none. The other 17 still have the old stick. The owner is right that the stick was not re-solved.

`stickfit.stick2d` and `skater_skeleton.stick` already read shaft index 136 and the black blade pixels. `FINDINGS.md` says fitting the stick as a template part fails, and that it is drawn differently in every direction. Solve it per facing, after the body, and lift it with `stickfit.lift`. Do not put it in the shared pose.

Files: `fit_joints95.fit_frame`, `3D-Player-Model-EXPERIMENTAL/scripts/stickfit.py`. The viewer export is `model_compare95.export`.

What should move: the stick on frames 25, 184 and 306, where the sheet shows the old shaft missing the hands. There is no separate stick metric today; add the fraction of index-136 pixels the render covers, so a stick can win without having to improve the body IoU.

Risk: blade pixels are also skate-blade indices (`joints95.BLADE_I` is 8, 11, 17, 28, 30, 31). A blade solve that grabs skate pixels will plant the toe on the boot. Keep the "pixels off the shaft line, near one end" test in `stick2d`.

Size: small. The reader exists. The fitter has to call it and stop gating it on the body score.

### 5. Render every colour zone, and shade it

The template has nine classes (`tmpl.CL`: head, skin, torso, sleeve, glove, pants, sock, skate, stick). `model_compare95.CLASS_IDX` paints them with one medium index each: 190, 134, 166, 157, 0, 180, 182, 0, 136. Gloves and skates are both index 0. Yoke (159, 161–163), shoulder patch (160), waist (168–176 except 170), arm stripes (147–155), forearm (144–146), sock stripes (181–189), crest (192–251) and the second helmet shade (191) are not represented. The comparison sheets are flat. The viewer (`model.js` `mvRender`) does shade, with `0.45 + 0.55 * max(0, n·L)`, but the normal is the direction from the part centroid (`model_compare95.export`), and the nine colours are the hard-coded `MV_COLS`, not the ACT palette.

Paint light / medium / dark from the real indices of that zone. `FINDINGS.md` already fits a light for the 96 sprites (mostly overhead). Use the same idea here so a chest facing the ice goes dark and a chest facing up goes light. That is what makes a 13° lean readable, and it is the shade the Genesis expansion has to copy.

Files: `tmpl.build` (the class per surface point, or a zone id instead of a class), `model_compare95.paint`, `model.js` `MV_COLS` and `mvRender`, `scripts/model3d_img.py`.

What should move: a count of palette indices present on the sprite and absent from the render. Today that count is "everything outside the nine mediums". No such count is stored; add it next to wrong-colour. Wrong-colour itself will rise at first, because it currently treats every shade of a part as one class (`fit_joints95.labels`). Report both: the old class score, and a zone score that distinguishes shades.

Risk: team palettes recolour the jersey. Shade must be chosen in zone space (which index of the ramp), then coloured by the palette, or a team jersey will be scored as wrong. `palettes/locked_stock.json` is the set that does not change per team.

Size: medium. The mesh and the palette exist. The missing piece is a zone id on each surface point, and a normal that is not the part centroid.

### 6. Goalie mesh: pads, blocker, catcher, mask

249 frames are class goalie. `joints95` already places a goalie head on the mask, and wrists on the blocker and catcher cuffs, and it has pad tops for the hip and knee. `model.js` says goalies have no mesh. `tmpl.build` has no pad, blocker, catcher or mask. Frames 407 and 419 are the eight facings of `SPAgglover`; the body axis there is on the order of 15° from upright, and the trunk landmark collapses because pad colour and pants colour mix.

Add those four parts as tubes on the existing joints. Do not build a second skeleton. Keep the skater path free of pad pixels, which `body_masks` already strips out of pants.

Files: `tmpl.py` (or a `tmpl_goalie` beside it, so the skater fit cannot grow pads), `fit_joints95.labels` (the class map already has a pad branch that paints class 5, pants), `model.js`.

What should move: frames 407 and 419 off "No model for this frame". There is no goalie score today. Use the same IoU and wrong-colour, on goalie frames only, and keep them out of the skater mean.

Risk: the mask uses sock colours on 95 PC (`model3d_img.py` notes index 185). A class map that trusts the index alone will call the mask a sock. The sub-zone `mask` is the authority, as `joints95._head_neck` already treats it.

Size: large. New surfaces, new labels, a separate fit so it cannot move the skater radii.

### 7. Bone lengths stay. The average skeleton stays upright.

`skeleton3d.priors` builds median bone lengths from joints seen in at least three facings, and it skips lying frames. Squash 0.4. Leave-one-out error on the part centroids is median 3.75 px overall and 3.93 px on 95 PC (`data/skeleton3d.json`), with close ≤ 2.5 px and far > 8 px. That average is the upright player. It is the right rest pose.

Apply it after the root pitch, which is what `tmpl.joints` does when `lean` is free. Do not refit lengths on the fall frames. A foreshortened north view will ask for a short torso, and that is the camera, not the bone.

Files: `skeleton3d.priors`, `tmpl.joints` minimums. Read only, until a length is shown to be wrong on upright frames.

What should move: nothing in the lengths. The test that it worked is that upright frames (0, 10, 184, 369) keep their current IoU while 306's pitch changes.

Risk: low, if lengths are actually left alone. The failure mode is someone "fixing" a short 306 by shrinking `Lt`.

Size: small. A constraint, not a feature.

### 8. Continuity inside the animation

`skeleton3d.AnimFit` already pulls neighbouring steps together (`w_time` 0.6) and then throws away `face_up` and `face_down`, so the fall's held frame is not in the chain. `fit_joints95` has no time term at all. `SPAfallfwd` steps are 6, 6, 100, 8 ticks. Step 2 is the lie measured here; step 0 is the 35° pose; the pose has to get from one to the other.

Extend the time term to the lying steps once priority 1 gives them a pitch. Do not average a lying step into the upright skeleton.

Files: `skeleton3d.AnimFit._obs_arrays`, `skeleton3d.fit_squash`, `skeleton3d.priors`. The edges already come from `build_poses`.

What should move: the temporal outlier count. Today it is computed only on the frames the fit keeps, which excludes the lies. After the change, step 0 to step 2 of `SPAfallfwd` should be one chain whose pitch goes from about 35° to about 82°, and a limb that jumps between them shows up in `toutliers`.

Risk: a shared frame. Frame 369 is step 0 of several SPAs and also a later step. Tying those together is correct only when it is the same drawing, which it is. Frame 290 is also inside other SPAs (`PCSPA@4902`, `PCSPA@5142`, `PCSPA@7850`) at other slots, and its direction tag is ambiguous. Do not let a second SPA pull its pitch. `tags_final` is the facing; the SPA slot is the facing only when the tag is `table` and names that SPA.

Size: medium. The solver exists. The change is which observations it keeps, and a guard on shared frames.

### 9. Held-out test by facing

The current held-out set is frames 2, 64, 96, 144, 160, 200 and 272. Frame 40 is in the source list and is skipped because it has no direction tag. On six of the seven the joint-guided score equals the colour-only score. Frame 272, the north view of the start of the fallback, goes from wrong-colour 0.680 to 0.593 and IoU 0.484 to 0.480. The joint term is not moving poses the fitter has not seen, and the set has no side view of a lie.

Hold out one facing of a step that has all eight. Fit on the other seven, including a side view. Report the held-out facing's axis error in degrees and its IoU. Do this for the glide (the 13° pose), fall-forward step 0 (the 35° pose) and fall-forward step 2 (the 82° pose). A model that only works on the facings it was shown will fail the held-out side view of 306.

Files: `fit_joints95.held_out`. Keep the 18-frame mean as the in-sample number. Do not add the held-out frames to it.

Risk: low. It is a report. The risk is treating the in-sample 0.253 / 0.813 as evidence the pitch is right. It is not.

Size: small.

### 10. Feed the two expansions off the pose

Backport of 95 PC onto Genesis colours is a palette map and is already in `palettes/pc_to_genesis_map.json` and the `port_*.json` files. This plan does not reopen it.

Forward expansion is the opposite. One Genesis index is several PC zones. The expander has to decide which PC zone a Genesis pixel becomes, and which shade.

- 94 Genesis. `scripts/genesis_stripes_ml.py` learns stripes from frames linked to 95 PC. On the held-out pixels (`data/genesis_stripes_ml.json`, 113 frames, 25247 px) yoke is usable (inner precision 0.815, recall 0.741; outer 0.782 / 0.716) and the limb stripes are not (pants stripe precision 0.479, recall 0.164; arm 0.612 / 0.287; waist 0.608 / 0.498). A posed mesh with a zone id on each point (priorities 1 and 5) replaces that guess for the frames that have a linked 95 PC pose: project the Genesis pixel onto the mesh and take the zone. The stripe recall is the number that should move. It will not move on a frame whose pose is still upright while the sprite is at 35° or 82°.
- The front-torso expander in `sprite-textures/EXPANDED_ZONES.md` counts band rows upward from the bottom of the column and was built on the anthem front (experimental frame 370, which is tagger frame 369, the upright control). A 35° or 82° trunk makes "up the column" not "up the torso". Run it only on upright frames until priority 1 supplies a pitch, then count the row along the trunk axis instead of screen y.
- 94 SNES. The tagger's 94S set is the exclusives, 208 frames (`data/subzones_stats.json`). Shared SNES frames are the census link, not a second copy of the sheet. Exclusives need a pose of their own before they can take PC zones. The same root-pitch and zone-id path applies. The SNES guide palette is already ported (`palettes/port_snesguide_to_95pc.json`); the port is colour, not which pixel is a stripe. Geometry still has to say which pixel.

Human tags stay the facing, the orientation and the class on both source games. Auto labels fill only the untagged frames. No step here writes frame pixels.

## Order

1, then 2, then 3. The pitch is the owner's complaint and the reason the current IoU can rise while the pose stays wrong. The axis score stops the next fit from doing it again. The joint placer stops feeding that fit an upright skeleton on a lying frame.

4 and 5 next, together. A stick solved from pixels, and a render that shows yoke, stripes, waist and shade, are what make the new pose checkable. 5 is also what the Genesis expansion copies.

6 after the skater path is stable, so pads cannot move skater radii.

7 and 9 once a step has one pose. 8 is a constraint that runs the whole time. 10 starts producing labels only after 1 and 5, and only on upright frames until then.

## What not to change

- Frame pixels, the tag files, and any human direction, orientation or class.
- Bone lengths and radii, until an upright frame shows they are wrong.
- The 18-frame IoU mean, as a claim about pitch. Keep it. Add the axis error beside it.
- `posefit`'s facing index. Use the axis idea, not the function, until the index is converted.
