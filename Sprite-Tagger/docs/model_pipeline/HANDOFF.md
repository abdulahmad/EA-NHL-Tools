# Handoff

Read `PIPELINE.md` and `ITERATIONS.md` before changing the model. `CURRENT` names the latest version. Update this file and `ITERATIONS.md` at the end of every round.

## Where things stand

Branch `cursor/centred-skel-11fa`, work `8a9fc847`, from `origin/main` at `b6f0d9e5` (PR #298, v08). No pull request. The owner merges.

v09 is the skeleton refinement that v08's review asked for. It is not a mesh round. `tmpl.py`, the textures, `celebrate.gif` and `turntable.gif` were not edited.

## What Abdul said about the v08 sheets

- North looks pretty good.
- Rename HEEL back to ANKLE. A rig needs the ankle in the middle of the boot, just above the heel. He had said "heel" for the height only. On NE, E and other facings the points touched the heel edge and sat off-centre across the limb.
- SE 190: the right knee is out of line. The hips were taken from the outer pant stripe. Hips belong inside the pelvis, one pelvis width apart.
- NE, frames 186 and 187 and others: the neck sits at the back of the neck, so the head looks jutted forward. The neck goes directly under the head, in the middle of the neck.
- S 192: the left ankle is catching stick pixels. Stick and blade pixels are not part of a leg landmark.
- The skeleton is clearly better, and averaging should help. It still needs these refinements.

The same sheets also had a far arm marked `no pixels` on 186, a far wrist on the face on 196, three far-arm joints bunched at the neck on 198, a near arm stacked down the jersey and crossed legs on 188 and 190, and a distance of 0.0 that was the joint measured against itself.

## Plan, and why this round is the skeleton

Do this skeleton pass before the mesh.

The mesh problems are separate. The glove is the wrist plus 1.3 times the forearm direction. The yoke volume, the pant and sock radii, and the stick tip are in `tmpl.py`. A better skeleton does not remove them. Pants and socks can be scored against sprite pixels without a perfect skeleton. The arm cannot. It is built from the shoulder, the elbow and the wrist.

Fitting that mesh to the v08 joints would bake in a wrist on the face, a missing arm, and crossed legs, and the pose would have to be done again. North is usable. The side and diagonal failures are what the eight-facing average is for.

The joints, after this round:

- Ankle: the middle of the boot's width, just above the heel. The blade sets the height. Stick pixels and blade pixels are not in the boot.
- Neck: the head's screen x, just below the helmet.
- Hips: the north view of the step measures one pelvis width from the interior of the pants (indices 177 and 180, not the side stripes 178 and 179). Every facing uses that width, projected, and the point is pulled into the pants.
- Knee: on the hip-to-ankle line at the hem. If the middle of the leg is already within 1.5 px of that line, the knee takes the middle.
- An arm that reaches a real glove keeps the measured centres. A sleeve piled down the side of the jersey is rebuilt from the projected shoulder to that glove. A missing arm, or a wrist on the helmet, is the north arm of the same step, projected at this facing, and it stays inside the sprite and off the helmet and the stick.

The sheet does not score a joint against itself. `avg` is the distance to the skeleton from the other of the north and south views. `axis` is the distance to the middle of the part pixels around the joint. Stick, face and a crossed pair are words.

## Results

Sixteen Celebrate frames, steps 0 and 1 of `PCSPA@3682`. All 224 joints are on a legal pixel: none on the stick, none on the face, no crossed hip, knee or ankle pair. 25 joints are inferred.

Measured `axis`: mean 0.54 px, max 1.55 px, 199 joints. 17 of those are between 1.0 and 1.55. The north ankles are 1.12. The boot there is two pixels wide and the blade sits on one side, so the middle of the neighbourhood is about a pixel from the boot pixel the ankle occupies. The ankles are on the boot at the heel row, half a pixel from the v08 points Abdul said looked right.

`avg`: mean 3.01 px, max 12.89 px, 216 joints. The max is the extended wrist on east frame 188. That arm is drawn out to a glove. The north pose, projected, is a short foreshortened arm. The wrist stays on the glove. A large `avg` on a side view means the drawing is not a rigid turn of the north pose.

What is still wrong, honestly:

- Frame 186, NE. The left arm is not in the sprite. The inferred shoulder, elbow and wrist lie on the yoke behind the head and down the chest. The shoulder's `axis` is 3.5 px.
- Frame 196, west. The far wrist is on the black glove beside the cheek, not on a skin pixel. It is still close to the face, because that is where the glove is drawn. The shoulder is at the other shoulder's height, not on the helmet.
- Frame 198, NW. The far arm is inferred along the short sleeve beside the head. The shoulder's `axis` is 3.2 px. It is no longer three joints on one pixel.
- Frame 190, SE. The near arm reaches the side glove. The shoulder was lifted off the jersey stack to the yoke. The right knee is on the hip-to-ankle line. The hips are on interior pants, not the side stripe.
- Frame 192, south. Both ankles are on boot pixels. The left one is no longer on the stick. The stick still passes between the skates.

The 18-frame colour score was not rerun. It is still the v07 number, 0.570 wrong-colour and 0.563 IoU. Run 1 is 0.287 and 0.786 and is still ahead. Frame 290 in that fit file is 0.697 and 0.408, against run 1's 0.246 and 0.772. v04 (0.494 and 0.626) remains the best `new` mean. Call no frame correct.

Live sheets, static PNGs, 1000 px wide:

```
Sprite-Tagger/docs/tilt/skel_check/celebrate_N.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_NE.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_E.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_SE.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_S.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_SW.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_W.png
Sprite-Tagger/docs/tilt/skel_check/celebrate_NW.png
```

The same files are in `iterations/v09-centred-skel/renders/`. Numbers are in `celebrate_joints.json` and `metrics/summary.json`.

Regenerate with:

```
python3 Sprite-Tagger/scripts/pipeline_version.py --version v09-centred-skel --run
```

## Open problems

Do not fix these in the same breath as a skeleton change. One step at a time.

Seen on the Celebrate turntable, and written in `docs/tilt/skel_check/next_round.txt`. Unchanged this round:

- Forearms jammed into the gloves and poking out. The glove is built from the wrist plus 1.3 times the forearm direction.
- A shoulder yoke sticking out of the back.
- Pants too big.
- Socks too small.
- The stick tip floating loose from the blade.

Also still open, and not part of this skeleton:

- The goalie on frame 419 is too upright, with one arm out. Goalie frames stay out of the 18-frame skater mean.
- The shot (`SPAshotf`, `PCSPA@2034`) and the goalie save (`SPAgready` / `SPAgswing`) are not fitted.
- Model pixels still land on transparent sprite pixels. The target is 0. The count was not remeasured. `not recorded` for v09.
- Run 1 is still ahead on the 18-frame mean. Frame 290 is still behind run 1, at the v07 numbers above.

## Rules

- Static side-by-side sheets. Never an animated grid. A GIF is a real animation at game speed (60 ticks per second) or a turntable.
- A texture sheet of every texture used, at most 1000 px, nearest-neighbour, at every step that changes textures. This round did not change textures. The current sheet is `docs/tilt/textures_used.png`.
- His palette, never debug colours. Colour-blind safe: do not use red beside green as the only cue. Width at most 1000 px. Title line `95 PC`.
- Human tags are final. Facing comes from `tags_final` / `joints95.DIRS`. Do not use the old direction numbers. 407 tagged N is direction 0. 419 tagged S is direction 4.
- Warp cap stays 2 px. If the cap is used and a zone is still over 2 px, change the base.
- Do not edit `abdul_layout_v4_template.png` or `colour_zone_map.json`. Do not edit Sprite Tagger frames, pixels or tags.
- Index 0 is skates, gloves, stick tape and eyes. Shadow 88 and transparent 255 are not body. Index 1 stays one interior point of the right glove.
- Tape is the middle of the blade, t 0.35–0.65, index 0. Do not lengthen the stick to chase it.
- Verify every image yourself before reporting a frame as matching. A caption that disagrees with the pixel coordinates is wrong. Look at the coordinates.
- Go slowly. One step. Do not refit the mesh while placing 2D joints, and do not run `skel95.main()` or `anim95.grids()`.

## Next step

He reviews these sheets. The next model step, after that, is one of the turntable problems in `next_round.txt`, starting from the forearms jammed into the gloves, and only that. Keep this skeleton as the picture of the Celebrate pose while the mesh moves, and do not raise the warp cap to hide a miss.
