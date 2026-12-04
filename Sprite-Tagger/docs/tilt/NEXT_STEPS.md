# Next steps: shape, texture, fit

Planning note for the pass after `572a73e5` on `cursor/tilt-root-pitch-11fa`. No code in this commit.

Frame 306 of that commit lies face down. One glove is still off its black pixels (gloves 1, skates 0, helmet 0; wrong-colour 0.310, IoU 0.649, axis 10.1°). Run 1 on that same north sprite has no joint miss and scores 0.233 / 0.793. Frame 25 matches run 1's wrong-colour (0.414) with the same one glove miss; IoU is 0.693 against run 1's 0.700. The mean on the 18 frames is wrong-colour 0.398, IoU 0.692, axis 7.7°, joint misses 1.39. Run 1 remains ahead on colour (0.287 / 0.786).

The mesh paints nine classes with one medium index each (`tmpl.CL`, `model_compare95.CLASS_IDX`: 190, 134, 166, 157, 0, 180, 182, 0, 136). Gloves and skates are both index 0. Yoke, shoulder patch, waist stripes, arm stripes, forearm, sock stripes and the crest are absent. `tmpl.build` already has a blade tube and a stick-blade tube; both wear the parent colour, so they do not read. The viewer shades with `MV_COLS`, not `abdul_palette_complete.act`, and the normal is the direction from the part centroid.

## Rules that stay

Sprite Tagger frames, pixels and tags are not written. `tags_final` is the facing, the orientation and the class. A human tag is final. Sheets stay at most 1000 px wide, sprites centred, labels large, platform line "95 PC", Abdul's ACT palette. Review colours stay colour-blind safe: no red beside green. A diagnostic panel uses blue and orange, or a hatch, with a written label.

A frame is judged by joints on their own pixels (glove on the black hand of that side, skate on skate pixels, helmet on the helmet) and by wrong-colour and IoU, against run 1 and against this pass. The sheet prints the numbers.

## Which textures can be wrapped

**Use, byte for byte.** `sprite-textures/templates/abdul_layout_v4_template.png` is the layout. It is 54×32, 794 drawn texels, background (252,0,252). The templates README already says scripts load that file and do not redraw it. `ref_chicago_sheet.png` and `ref_montreal_sheet.png` are the colour references for those jerseys, not a second layout. The five swatches attached with this note are the picture of a good texture: one colour per row, straight edges, a rectangle you can name (sleeve stripes, waist, sock stripes). The implementation commit copies those five files as sent into `sprite-textures/templates/swatches/` and does not redraw them.

**History, not a wrap source.** `sprite-textures/textures/v4` through `v7`, `v10`, `v12`, `capacity/` and `jerseys/` are earlier generated atlases. Crests in that set do not match a hand drawing: `textures/v4/tex_wild_home_torso_front_crest.png` is a few red pixels on green and does not read as a mark, and `FINDINGS.md` records crest rows skipped on frames 895, 897 and 898. `playerlayout/v5/textures/chicago_home_top.png` keeps the template's silhouette (0 texels added, 0 removed against the magenta) and then paints skin, gloves, skates and the stick green (0,220,0). Green on magenta is the fringe in the comparison sheet, and it fails the colour-blind rule. The v5 script also moves stripe rows to force column alignment (`check_v5.json`). That file proves the silhouette can be copied. It is not the texture.

`textures/reference_atlas_{checker,candy,uv,design,labelled}.png` are test patterns for the old 512 atlas. Use a new checker drawn on the 54×32 grid. Do not wrap the old atlas.

`textures/gloves/`, `textures/stick/stick_mcdavid_flat_1x26.png` and `textures/goalie_fuhr/` are other layouts. The goalie mesh stays out of this pass.

`v2_38x32/` is a sprite-to-texel map with a control diff of 0 on 11 frames. Its straight-row rule is the idea to keep. Its 38-wide image is not the mesh texture.

## 1. Zone ids on the mesh, painted from the ACT palette

**Goal.** Every 95 PC colour zone that the sprites use has a place on the model: yoke, shoulder patch, jersey, crest, waist stripes, upper arm, three arm stripes, forearm, glove, pants, pants stripes, sock, sock stripes, skate boot, skate blade, stick shaft, stick tape. The boot and the blade are different colours. The shaft and the tape are different colours.

**Method.** Add a zone id on each surface point in `tmpl.build`. The tubes already return `t` along the bone and `ang` around it, so a band is a range of `t`: forearm is the lower half of the forearm tube, arm stripes are three rings at the elbow, waist is three rings at the bottom of the torso, the blade is the existing blade tube. Paint with the medium index of that zone from `abdul_palette_complete.act` (`joints95` already loads it). Blade indices are 8, 11, 17, 28, 30, 31. Tape is the light pixels on the stick that are not shaft index 136; the band still exists on a frame that has no tape pixels, and those pixels are left out of that frame's colour score. The viewer `MV_COLS` and `model_compare95.CLASS_IDX` read the same table.

Shading is a second number, the ramp step inside the zone (light / medium / dark indices that already belong to that zone). The normal is the tube radial, not the direction from the part centroid. A chest toward the ice takes the dark index. Team recolours pick the ramp in zone space, then the palette. `palettes/locked_stock.json` is what does not change per team.

**Check.** On the 18 frames, count palette indices present on the sprite and absent from the render. That count sits beside wrong-colour. Keep the old nine-class wrong-colour and IoU so this pass can be compared with run 1 (0.287 / 0.786) and with `572a73e5` (0.398 / 0.692). A blade joint is on when it is within 1 px of a blade-index pixel; the boot stays on the black skate pixels. Sheets: `docs/tilt/`, same frames as now (25, 184, 290, 304, 306, 314), old column is `572a73e5`, new column is this mesh, both in the ACT palette.

**Effort.** Medium. `tmpl.build`, `model_compare95.paint`, `model.js` `mvRender`, `model3d_img.py`. The mesh and the palette exist. New data is a zone id and a real normal per point.

**Risk.** Wrong-colour will rise while the score still treats every shade of a part as one class. Publish both scores. A class map that trusts the index alone will call some mask pixels socks (index 185). The `mask` sub-zone stays the authority.

## 2. A wrap that cannot wave

**Goal.** The texture on the player is the template, row for row. A stripe that is straight in the file is a ring of constant thickness on the body.

**Method.** UV is built from the tube, not from the sprite. `u` is the angle around the bone, linear. `v` is the fraction along the bone, linear. One template row is one `v`. The row is copied around the cylinder. The seam sits on the inner face, toward the midline. The crest is the 5×4 block of the template (rows 10–13, the drawn Indian head), copied onto the front of the chest. No geodesic, no per-pixel assignment, no Hungarian fill. Those are what pushed overflow pixels onto neighbouring rows in the v5.1 mapper and made the stripes wiggle.

Derive every team texture from the template with a script. Occupancy is a copy: a texel is drawn exactly where the template is drawn. Chicago home keeps his crest pixels. Another team substitutes a listed role colour and leaves the crest block as that team's crest, still inside the same 5×4. The script prints a per-texel diff and exits non-zero on any added, removed, or unexplained texel.

**Check.** Paint each template row with its own index, render the 18 frames, and measure the band: pixels of one row form one ring, and the ring's thickness along the bone is within 1 px of the other rows of that part. A 2×2 checker on the template is 2×2 on the unwrap. The occupancy diff against `abdul_layout_v4_template.png` is 0. Sheets show the template, the unwrap, and the sprite, at most 1000 px wide.

**Effort.** Medium. New UV on the parts `tmpl.build` already emits, plus one derive script next to `scripts/playerlayout/textures_v5.py`. The v5 role table is the starting dictionary; recompute it from the template file each run.

**Risk.** A part whose mesh is an ellipsoid (head, glove, skate boot) has no single axis. Give those a box unwrap: six faces, each a rectangle cut from the template's own rectangle for that part, seams on the hidden faces. A cylinder forced through a glove will shear the cuff.

## 3. The stick follows the hand and the body

**Goal.** The shaft passes through the glove, and it lies along the body when the body lies down. On frame 25 the stick is visible. Tape reads on the blade.

**Method.** `solve_stick` lifts the whole shaft at the glove's depth. A shaft that is long on the screen then stands up in world Y, which is the vertical stick on the run-3 306 view. Replace that lift. The 2D shaft still comes from index 136, and the point nearest the glove is still the glove joint. Depth then changes along the shaft so the 3D shaft lies in the plane of the spine (`tmpl.joints` already has `spine`). The blade is the black pixels at one end of the shaft that are not a hand. Its 3D direction follows that plane. The parametric toe in `tmpl.joints` is `(sin sba, 0, cos sba)`, so it stays in the horizontal plane; build the toe along the shaft plane instead.

Frame 25 keeps the run-1 stick today so the colour score matches, and that stick does not show. The sprite's own stick sits in a position the body cannot hold. Draw the model stick from the glove in the spine plane anyway, and score shaft coverage (fraction of index 136 the render covers) as its own number. A wild sprite stick cannot delete the model stick to protect wrong-colour.

Tape is a band on the blade tube, zone from step 1, the light end of the blade rectangle in the template.

**Check.** Frame 306 yaw 90 in the viewer: the shaft's angle to the spine is under 15°. Shaft coverage on 306 and on 25 is reported next to wrong-colour. Glove misses do not increase (306 is at 1, 25 is at 1). The toe stays off the skate: blade-index pixels within a skate mask are not stick pixels. Sheet `docs/tilt/frame_25.png` and `frame_306.png` show the shaft.

**Effort.** Small. `fit_joints95.solve_stick` and the toe line in `tmpl.joints`. The 2D reader already exists.

**Risk.** Index 136 on the neck is not a stick. Keep the existing "off the body" test. A blade solve that takes skate-blade indices plants the toe on the boot.

## 4. Elbows and hands

**Goal.** On a lying frame the elbows bend the way the sprite draws them: left arm like `<`, right arm like `>`, gloves on the black hand of that side. Upright frames keep the run-1 arm angles unless a change removes a glove miss and stays inside the colour gate already used for bone scale (mean wrong-colour up by at most 0.02, mean IoU down by at most 0.02).

**Method.** On a lying step, search `Ra1`, `Ra2`, `Rf1`, `Rf2` and the left pair on the one shared pose, scored on all eight facings together. A trial that adds a glove, skate or helmet miss is refused. The upper arm stays within 40° of the sleeve-mask axis measured on those facings, so one view cannot raise the arm. Forearm flexion is what makes the `<` and `>`. The hand is still the black blob that touches the sleeve; a glove tag on the stick blade is the blade; a tag on the wrong side of the midline keeps the side the other facings agree on.

Frame 306 is the first check: the glove miss goes from 1 toward 0, skates stay at 0, the lean stays face down. Frame 25's one glove miss is the upright check, and the colour stays at 0.414 / 0.693 or better.

**Check.** The same 18-frame table as `572a73e5`: axis, glove/skate/helmet misses, wrong-colour, IoU, against run 1 and against that commit. 306's skate misses stay 0. 290 is called out on its own, because run 1 is ahead there on both misses and colour (1 miss, 0.246 / 0.772 against 4 misses, 0.666 / 0.410).

**Effort.** Small. The search is the same shape as `_hold_colour`. The sleeve axis is a new measurement on masks that already exist.

**Risk.** Eight drawings of one step are not one arm pose. The shared pose will miss a glove on a facing that was drawn differently. Report that facing. Do not fit the facing on its own.

## 5. The loop

**Goal.** Three rounds of: fit the shape, shift the wrap, compare to the sprite, keep the change only when the checks move the right way.

**Method.** Round A is steps 1 and 2 with the pose frozen at `572a73e5`. Round B is steps 3 and 4, then a re-score. Round C shifts only the wrap: seam angle and which template row sits on which band, with the pose frozen, and keeps a shift when the zone-index count falls and the straight-band check still passes. Each round rewrites `docs/tilt/` for frames 25, 184, 290, 304, 306 and 314, plus the yaw-90 viewer of 306, and adds one row to the mean table in `CONSISTENCY.md`.

A round that improves a sheet and worsens the 18-frame wrong-colour past run 1's gap without cutting joint misses is kept only with both numbers printed. The pose from run 1 stays in the table.

**Check.** After round C the zone-index count is below the round A count, the straight-band check still passes, glove/skate/helmet misses are at or under the `572a73e5` mean of 1.39, and frame 306 still has both ankles on skate pixels. Shaft coverage and the 306 spine angle from step 3 are in the same table.

**Effort.** Medium, almost all of it in the sheets and the three re-scores. The fitters from steps 3 and 4 are what the rounds call.

**Risk.** Chasing one frame's colour will move a shared lying pose off the other seven facings. The accept test is the eight-facing miss count plus the mean, never one sprite.

## 6. Shape the equipment (after round C)

**Goal.** The skater's helmet, skates and gloves read as that equipment. The goalie's stick, mask, trapper, blocker and pads read as that equipment. The pose, the zone ids and the straight wrap stay.

**Method.** Replace the ellipsoid or plain tube for each of those parts. A helmet is a shell with a face opening and a crown, not a ball. A skate is a boot, a holder and a blade, three pieces on the existing ankle. A glove is a cuff plus a padded hand, on the existing wrist. A goalie stick is a wide paddle on the shaft the skater stick already uses. A mask, a trapper, a blocker and a leg pad are new surfaces on the goalie joints `joints95` already places (mask on the head, blocker and catcher at the wrists, pad tops at the hip and knee). Each new piece is a box or a straight extrusion. Its UV is linear, the same rule as step 2, sampled from that part's rectangle in `abdul_layout_v4_template.png`. No new texels. The goalie surfaces live beside the skater template so a skater fit cannot grow pads.

**Check.** The nine-class wrong-colour and IoU on the 18 skater frames stay at the round A numbers, or the change is printed beside them. Blade pixels still land on blade indices, the boot on black skate pixels, the glove on the black hand. A new sheet for one upright frame and for frame 306 shows the helmet opening, the skate holder and the glove cuff. Goalie frames 407 and 419 leave "no model" only when those four parts exist, and their IoU is reported on its own, not inside the skater mean. The straight-band check still passes.

**Effort.** Large. New surfaces in `tmpl.py` for the skater pieces, and a separate goalie build so the skater radii cannot move. The mask uses sock colours on 95 PC; the `mask` sub-zone stays the authority.

**Risk.** A shaped glove that is larger than the ellipsoid covers a different set of pixels and can add a glove miss. Keep the joint on the black hand. A goalie pad that shares the pants class will move the skater score; keep it out of `tmpl.build`.

## Out of this pass

Genesis and SNES expansion. Editing any frame, pixel or tag. Treating a generated atlas as the texture. Fitting one facing on its own. Rounds B and C (the stick plane, the elbow search, and wrap shifts) are not started.
