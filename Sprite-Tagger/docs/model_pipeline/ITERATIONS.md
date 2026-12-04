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

- Branch `cursor/celebrate-skel-11fa`, from merge `293219a4`. No pull request. The commit is the one that adds this folder.
- Celebrate joints only. The mesh, the textures and the GIFs were not changed.
- Each joint is the landmark measured from the pixels. The sheet reports the distance to that landmark. Pass is 1 px or less. Heel replaces ankle.
- Frames 184 and 185, facing north, were placed first. Wrists are the centre of the sleeve/glove edge. Heels are the centre of the skate just above the back of the blade. The other fourteen frames use the same rules.
- Frame 186, facing NE, has no left sleeve. The black pixels beside the head do not touch a sleeve, so they are not a glove. Shoulder, elbow and wrist on the left are `no pixels`.
- Frames 196 and 197, facing west, keep a far arm that is only a few sleeve pixels at the glove. Shoulder, elbow and wrist sit on that short span. There is no longer arm to move them onto.
- The 18-frame colour score was not rerun. It is still the v07 number. Run 1 is still ahead.
- Live sheets: `docs/tilt/skel_check/celebrate_<dir>.png`. The same files are in `renders/`.
