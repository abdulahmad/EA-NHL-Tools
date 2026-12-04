# Next steps after round A

Planning note after `d818bd6e` on `cursor/tilt-root-pitch-11fa`. Round A painted zones on the frozen pose from `572a73e5`. Abdul's review: the tape on 306 is not black, the arms are still off, the waist is missing stripe colours the sprite has, the texture has no shading pass, and the stick is vertical in the 3D view. He accepts rounds B, C and the equipment shapes, and the model is not there yet.

The target is a deviation of at most 1–2 px in any area of a control sprite: shape, texture mapping and shading. Pixel-perfect is not the goal. The drawings are hand-made and each one is a little warped, so the fit is a shared base plus a small per-frame warp, capped at 2 px. The existing sprites are the control set. New frames are generated from the base, without that warp.

No code in this commit. Frames, pixels and tags are not written.

## Why it is not converging

The numbers that accept a pose cannot see a 2 px error, and they cannot separate a wrong base from a hand-drawn warp.

The nine-class score treats upper arm, the three arm stripes and the forearm as one class, and the whole waist as jersey. A glove within 1 px of a black hand is a hit even when the elbow is somewhere else. Round A lowered the missing-index count from 48.9 to 21.9 and left wrong-colour at 0.398 / 0.692. That is the same pose. The sheets that judged it put the sprite and the model in separate columns, so an arm in the wrong place still looks close.

The bands are equal slices of each bone, taken from the row count of `abdul_layout_v4_template.png`. They were not measured on the sprite. The straight-band check (worst gap 0.2 px) only says the slices are equal. It does not say a slice sits on the stripe pixels.

Waist indices 168 and 169 are two rows (odd and even). 171, 172 and 173 are three rows or three shades of the next stripe, and 174, 175 and 176 are the third. Round A gave the torso three rings and then kept one index per point, chosen by the up-component of the normal. A ring around a limb has a sideways normal, so the up-component is near 0 and the ring stays on the medium index. The other colours of that stripe never get a pixel. That is why the shading pass reads as not done: there is no shade layer on the texture, and the mesh rule does not fire on a stripe.

The stick is the same kind of miss. `solve_stick` lifts the whole shaft at the glove's depth. On frame 306 the shaft runs up the sprite. At constant depth that screen line is mostly world-up, because screen y mixes world y and world z through the 25° camera. The north picture can cover the shaft while yaw 90 shows a vertical stick. Tape was painted with index 1 (light grey). On main, `colour_zone_map.json` names index 0 "skates / gloves / stick tape / eyes". The tape is black.

One facing must not own the pose. The fix is to score every facing, not to fit each facing on its own. Upright frames still hold the run-1 arm angles so the nine-class colour stays put, which also freezes the elbows.

## Rules

`tags_final` is the facing, the orientation and the class. A human tag is final. Sheets stay at most 1000 px wide, labels large, platform line "95 PC", palette `abdul_palette_complete.act`. Annotation colours stay colour-blind safe: no red beside green. A diagnostic uses blue and orange, or a hatch, with a written label.

The primary number is the boundary deviation in the next section. A control frame passes when every zone's 95th percentile and its maximum are both at most 2 px, on shape, on zone boundaries and on shade boundaries. Joints on their own pixels, wrong-colour and IoU stay in the table for comparison. Run 1 (0.287 / 0.786, axis 25.5°, 1.83 misses) and `572a73e5` (0.398 / 0.692, axis 7.7°, 1.39 misses) stay there. Say when run 1 is ahead. Call no frame correct.

The wrap source stays `sprite-textures/templates/abdul_layout_v4_template.png`, byte for byte. Generated atlases under `sprite-textures/textures/` stay history.

## The 2 px check

This is the acceptance test for every step below. Wrong-colour, IoU, axis and joint misses are printed beside it and do not pass a frame on their own.

For a frame and a zone (one palette index, or one shade step inside an index):

- The sprite boundary is the 4-connected outline of each component of that zone with at least 8 pixels. A one-pixel speck or a gap in the ink is not a boundary.
- The model boundary is the same outline on the render, at the score offset.
- Distance is measured both ways: each sprite boundary pixel to the nearest model boundary pixel, and each model boundary pixel to the nearest sprite boundary pixel.
- Report the 95th percentile and the maximum of those distances, in pixels, per zone, per frame.

Three layers, same statistic:

- Shape: the silhouette, body against empty.
- Mapping: each zone index (waist 168 and 169 separately, each arm stripe, tape, blade).
- Shading: the boundary between light, medium and dark inside a zone.

A zone passes when both the 95th percentile and the maximum are at most 2 px. The aim inside that is a 95th percentile of 1 px. A zone with fewer than 8 boundary pixels is listed and not a pass or a fail. A frame passes when every counted zone passes on all three layers. The control set is the 18 fitted frames plus 314. The sheet for 306, 314, 25, 184 and 290 is the overlay from step 1, with the worst zone's 95th and max written on it.

## Shared base, bounded per-frame warp

The sprites of one step are one player drawn eight times, and each drawing is slightly warped. Fitting a full pose per frame (that was run 2) makes the 3D view fall apart. Freezing one pose for every facing (the current lying steps, and the upright angles held from run 1) leaves a residual the hand drawing will not close.

The base is one pose per animation step: angles, bone scale, band edges, shade layer. It is what a new frame uses. Depth comes only from the base. One facing does not set a limb's depth.

On top of the base, each control frame gets a warp of the projected mesh. A vertex may move by at most 2 px on that frame's screen, and it may not move along the camera ray. A UV slide on that frame is at most 2 px on the sprite, and it may not move a pixel into a different zone. The warp is stored beside the base as a per-frame delta. It is not a second pose.

If the bounded warp still leaves a zone over 2 px, the base is wrong and the base is what changes. The 2 px cap is not raised. After the control set passes, a new frame is the base projected at that facing, with no warp. The stored warps are the record of how far the hand drawings sit from the base. They are not copied onto generated frames. Blending two control warps to invent a frame would bake the ink error into the model.

## 1. Overlay the model on the sprite

**Goal.** The arm, the waist and the stick are judged on top of the pixels they claim, on 306, 314, 25, 184 and 290.

**Method.** Project the zoned mesh with the same camera and the same offset the score uses. Draw it at 50% over the sprite. One sheet per frame, three panels: sprite, overlay, model. Gloves marked L and R. The sheet is the review image and the source of the next numbers.

**Check.** The sheet prints, per zone, the 95th percentile and the maximum boundary distance. This first sheet is the baseline: round A will fail the 2 px test, and the worst zone is the number the next step has to move. Wrong-colour and IoU stay on the sheet for comparison with run 1 and `572a73e5`. Width at most 1000 px.

**Effort.** Small. `tilt_sheets.py` already has the projection and the zone paint.

**Risk.** A 50% blend hides a one-pixel miss. The coverage fraction is the number; the picture is for the eye.

## 2. Put each stripe row where the sprite has it

**Goal.** Every waist colour the sprite draws is a ring on the model, on the part of the torso where that colour sits. Arm stripes sit on the stripe pixels, not on a fixed fraction of the forearm.

**Method.** On each facing of a step, project the spine and record where each index falls along it (fraction from hip to neck, or from shoulder to wrist for the arm). The band edge is the median of the facings that show that index. 168 and 169 are two rows. 178 and 179 are the side-rear and side-front pant stripes (names on main), two strips of constant angle, not a light and a dark of one stripe. A ramp is a shade only when its indices share one row and differ around the body. The rings stay equal thickness inside a row. The boundary between rows comes from the sprite. One facing does not move the boundary.

**Check.** On the five overlays, waist 168, 169, 171–176 and arm stripes 147–155 each have 95th percentile and maximum at most 2 px where the sprite has 8 or more boundary pixels. The straight-band gap stays within 1 px. Occupancy of the v4 template stays 0. A zone still over 2 px after the median edges is a base error, not a warp.

**Effort.** Medium. `zones95.py` band edges, plus a measurement along the projected spine. The pose stays frozen for this step.

**Risk.** A lying sprite foreshortens the waist, so one facing's fraction is noisy. The median across facings is the guard. A facing with no waist pixels is left out of the median.

## 3. Black tape, and a stick that lies with the body

**Goal.** Tape on 306 is black. In the yaw-90 view the shaft lies along the body, not up in the air.

**Method.** Tape uses index 0, the index main names as stick tape. The white tip on the round A viewer is index 1 and comes off the blade. The shaft still comes from index 136, and the point nearest the glove is still the glove. Depth changes along the shaft so the 3D shaft is the spine direction (`tmpl.joints` spine). The toe follows that plane. The parametric toe `(sin sba, 0, cos sba)` stays in the horizontal plane today; it is rebuilt in the shaft plane. If the sprite's shaft does not lie on the projected spine, report the gap in pixels. Do not go back to one depth to hide that gap.

**Check.** Tape and shaft are zones in the 2 px test: on 306 and 25 their 95th percentile and maximum are at most 2 px, the tape index is 0, and no stick pixel is index 1. Yaw 90: the shaft's angle to the spine is under 15°. The toe does not take skate-blade indices 8, 11, 17, 28, 30, 31. Viewer `docs/tilt/frame_306_viewer.png` replaced. Joint misses stay in the comparison column.

**Effort.** Small. `fit_joints95.solve_stick`, the toe in `tmpl.joints`, the tape index in `zones95.py`.

**Risk.** Index 136 on the neck is not a stick. Keep the test that the shaft is off the body. A north view of a lie hides the difference between "along the body" and "vertical"; the yaw-90 angle is the check that matters.

## 4. A shading pass on the texture

**Goal.** Light, medium and dark of a zone are a layer on the texture, taken from the sprite, and they show on the model.

**Method.** Keep the flat template as the colour. Write a second image, same 54×32 grid, same occupancy: each drawn texel stores the ramp step (light, medium, dark) of its zone. The step comes from the sprite pixels of that zone, counted around the body on the facings that show it. Where the sprite uses only the medium, the layer says medium. The mesh samples colour from the template and the step from this layer. The world-up normal no longer picks the index. `abdul_palette_complete.act` still supplies the RGB. Team recolours swap the ramp in zone space, then the palette.

**Check.** The shade image has 0 occupancy difference against the template. Shade boundaries are the third layer of the 2 px test: on 25 and 306, each ramp step the sprite actually draws has 95th percentile and maximum at most 2 px. A step the sprite does not use is absent. The nine-class score is printed beside it and is not the accept test.

**Effort.** Medium. One image next to `sprite-textures/templates/derived/`, sampled in the viewer and in `paint_idx`.

**Risk.** Mixing a shade step with a different stripe row puts 168 and 169 back into one ring. Step 2 decides which indices are rows. This step only shades inside a row.

## 5. Arms from the overlay, one pose

**Goal.** The elbow sits on the bend in the sleeve, on every facing of the step. The glove stays on the black hand of that side.

**Method.** Fit the shared base so that a 2 px screen warp can finish the job. The loss is the boundary deviation of upper arm, arm stripes and forearm, summed over all eight facings, after the per-frame warp has done its 2 px. A trial that moves a glove, skate or helmet off its pixels by more than 2 px is refused. The upper arm stays within 40° of the sleeve axis so one view cannot raise it. The warp then takes the last 2 px on each control frame and does not change depth. Upright steps may leave the run-1 angles only when the post-warp deviation falls and the nine-class mean stays inside the old gate (wrong-colour up by at most 0.02, IoU down by at most 0.02).

**Check.** Every control frame passes the 2 px test on the arm zones, shape included. The table lists, per frame, the post-warp 95th and max, the size of the warp (it must be ≤ 2 px), glove/skate/helmet misses, wrong-colour and IoU. Frame 306 stays face down with skates on. 290 is called out when run 1 is still ahead on misses and on colour. A facing that passes only because the warp used the full 2 px is printed, and it does not get its own angles.

**Effort.** Medium. Same search shape as the current arm nudge. The new term is the overlay, which step 1 makes cheap to recompute.

**Risk.** The eight drawings are not one arm pose. Report the facing that misses. Do not give that facing its own angles.

## 6. Wrap shift, then equipment

**Goal.** After the bands and the shade match the sprite, small seam shifts are allowed. Then the equipment gets a real shape.

**Method.** Round C shifts only the seam angle and which template row sits on a band, pose frozen. Keep a shift when overlay coverage rises and the straight-band check still passes. Then replace the plain shapes. A helmet is a shell with a face opening. A skate is a boot, a holder and a blade on the existing ankle. A glove is a cuff and a padded hand on the existing wrist. A goalie stick is a wide paddle. A mask, a trapper, a blocker and a leg pad are new surfaces on the joints `joints95` already places. Each piece is a box or a straight extrusion, UV linear, sampled from that part's rectangle in the v4 template. No new texels. Goalie surfaces live beside the skater build so a skater fit cannot grow pads.

**Check.** The control set still passes the 2 px test after the new surfaces, including the helmet opening, the skate holder and the glove cuff as their own zones. Nine-class numbers are printed beside that. Goalie frames 407 and 419 are scored on their own, with the same 2 px rule, and stay out of the skater mean. Names for those parts come from main's `colour_zone_map.json` (below), not from the copy on this branch.

**Effort.** The wrap shift is small. The shapes are large.

**Risk.** A bigger glove covers different pixels and can add a glove miss. The overlay coverage, not the nine-class score, decides. A goalie pad that shares the pants class would move the skater score; it stays out of `tmpl.build`.

Built. The helmet is a shell with a face opening. The glove is a cuff and a padded hand. The skate is a boot, a holder and a blade. The shoulder pad and the hips are flatter. The goalie mask, trapper, blocker, pads and paddle are `tmpl.goalie`. They are not in `tmpl.build`. The warp cap is still 2 px.

The body is a triangle mesh. Faces are filled in the fit, the sprite render and the viewer. Lengths stay inside ordinary hockey-player ratios, so a neck cannot grow into a stalk. A model part is scored against its own sprite part. A part under 8 px is listed and is not compared with the other hand. The goalie step has its own stance.

The skater is now one closed skin: head, neck, torso, arms and legs share the joint rings, and the equipment sits on that surface. The pant stripe is one column of the thigh. The glove cuff covers the end of the forearm. The goalie chest, mask, pads, blocker and trapper use the Grant Fuhr textures, and the mask uses the goalie mask zones. Celebrate, glide, fall-forward, fallback, the goalie stance and the skate are fitted with one pose per step and the tagger's direction as the yaw. The sheets are in docs/tilt/anim/. The shot and the goalie save are not fitted yet.

## Rig and a skinned mesh, before the equipment shapes

Built. The body is one rest-pose mesh with a clavicle, linear blend skinning, and dual-quaternion skinning only where a joint pinches. UV is taken from the rest pose, so a stripe stays straight there. The warp cap is still 2 px. Equipment stays rigid on its joint. The shapes are the ones in step 6.

The notes that follow are the specification of that build. With the arms out, a separate tube used to start at the shoulder and the chest did not follow it. The skin is what closes that join. The texture wrap stays non-wavy, and the 1–2 px boundary test stays the number that accepts a frame.

**Where it goes.** After step 5 (the shared arm base and the 2 px warp) and before the equipment shapes in step 6. The skinned surface is the base those shapes attach to. Doing the shapes first would parent them to the tubes and then move the surface under them. The wrap-seam shift in step 6 stays after the skin, because the seam is measured on the surface that ships.

**Skeleton.** Keep the bones we already fit: shoulder, elbow, wrist, hip, knee, ankle. Add a clavicle from the chest line out to the shoulder, so the shoulder joint is the end of the clavicle and not a point on the torso shell. Limits, in the rest pose the fit already uses: clavicle raise and swing about ±20°, shoulder inside a 40° cone of the clavicle (the same idea as the sleeve-axis cap), elbow a hinge from straight to about 150°, wrist about ±30°, hip and knee the limits `anatomy_ok` already enforces, ankle small. One facing does not set a limit. Depth still comes only from the base.

**Mesh.** One vertex set in the rest pose. Each vertex has a bone and a weight. Along a bone the weight is 1. Within a short distance of the shoulder, elbow, hip or knee it blends to the neighbouring bone. Skinning is linear blend. Dual-quaternion skinning is the fallback at a joint that pinches, not the first build. Equipment stays a rigid piece on a joint: helmet on the head, skate on the ankle, glove on the wrist, pads on the leg. Their shapes are still step 6. They are not skinned.

**UV.** u is the angle around the bone and v is the fraction along it, read from `abdul_layout_v4_template.png`, both taken from the rest pose. Skinning moves the vertex and does not move u or v, so a band stays straight on the rest pose and the straight-band check still runs there. A weight that slid with the bent frame would wave the stripes. It does not.

**Fit.** The bones are what the fit moves. The per-frame warp is still at most 2 px on the screen and still does not move along the camera ray. A zone that is past 2 px after that warp changes the bone or the weight. The cap is not raised. New frames use the base with no warp.

**Effort.** Medium, and smaller than the equipment shapes. `tmpl.joints` already has the limb bones. The new pieces are the clavicle, the weight array, and the zone painter and the viewer reading one mesh instead of a list of tubes.

**Risks.** Linear blend skinning collapses a sharp elbow (the volume pinches). The 2 px test shows that, and the fix is dual-quaternion skinning on that joint only. A smooth shoulder moves the sleeve zones, so the arm base is fit again after the skin; that is a base change, and the warp cap stays 2 px. Goalie pads stay out of the skater mesh, parented to the same joints, so a pad cannot move the skater score.

## 7. Colour expansion, after the model holds

Start this only when the five overlays meet steps 2–5. The source of zone names and of the console map is `colour_zone_map.json` on main (`c93edeca`, pull request 289), which this branch does not have yet. Read it from main. Do not edit it here. Index 0 is stick tape as well as skates and gloves. Indices 144–152 carry blocker and catching glove beside the arm zones. 164 is pads. 184–189 carry the goalie mask beside the sock stripes. 94G index 33 is skate blade, goalie pads and goalie mask. 94G index 34 is skates, gloves, catching glove and blocker.

Generated sprites are new files under `docs/tilt/expand/`. They are not written into `frames/` and they do not change tags.

**94G to 95 PC.** One Genesis index is several PC zones. Project a linked 94G pixel onto the posed mesh and take the zone id. The shade step comes from the shade layer of that zone. Where the frame has no mesh, count the row along the body axis, not up the screen. Check: on the held-out pixels in `data/genesis_stripes_ml.json`, pants-stripe recall above 0.164, arm-stripe recall above 0.287, waist recall above 0.498. Those are the current learned numbers. Print yoke too (inner recall 0.741) so a gain on the limbs is not a loss on the yoke.

**95 PC to Genesis.** This direction is the map `pc_to_genesis`: many PC zones collapse to one console zone. Look up the console field. The mesh is not asked to invent a Genesis index. Check: on linked frames, every PC pixel's Genesis index equals that field, and pixels whose console field is empty are listed, not guessed.

**SNES to 95 PC style.** Use `reverse_priority` so each SNES zone becomes one PC zone, then the shade layer of that zone. Shared frames that have a 95 PC twin are the check: the expanded sprite's zone counts against the twin. Exclusives (the 208-frame 94S set) are a separate table. They need a pose, or a body-axis row count, before a stripe is assigned. A frame with no pose is reported as skipped.

**Check for the phase.** A generated frame has no hand drawing to warp to, so it is accepted by construction from a base that already passes the control set. On a linked pair that does have a target sprite, the same 2 px boundary test is the number, and the old recalls stay beside it: pants-stripe above 0.164, arm-stripe above 0.287, waist above 0.498. A sheet of one linked pair per direction, overlay, at most 1000 px. Human tags on both games stay the facing, the orientation and the class. The control warps are not applied to these frames.

**Effort.** Large, and only after steps 1–6. The map and the mesh exist. The new part is the projection and the three reports.

**Risk.** Expanding before the waist rings sit on the sprite copies the round A bands into 94G. That is why this step is last. A goalie pixel whose PC index is also an arm stripe (144–152) follows the goalie name when the frame is class goalie, and the arm name otherwise. The class tag is the switch.

## Order

1 first, so every later step is scored with the 2 px boundary test. Then 2 and 4 together (rows first, shade inside a row). 3 as soon as the overlay exists, because the vertical stick is already identified. 5 fits the shared base and only then applies the per-frame warp. The rig and the skinned mesh come after 5 and before the equipment shapes in 6. 7 last, from the base alone.

## Out of this plan

Editing any frame, pixel or tag. Giving a facing its own pose, or a warp bigger than 2 px. Using a generated atlas as the wrap. Copying control warps onto a generated frame. Treating wrong-colour or IoU as proof that a stripe or an elbow is within 2 px.
