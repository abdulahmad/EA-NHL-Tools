# Handoff

Read `PIPELINE.md` and `ITERATIONS.md` before changing the model. `CURRENT` names the latest version. Update this file and `ITERATIONS.md` at the end of every round.

## Where things stand

Branch `cursor/celebrate-skel-11fa`, commit `b5f55394`, parent merge `293219a4` (PR #297, v07). No pull request for v08. The owner merges.

v08 places a 2D landmark skeleton on the 16 Celebrate frames (SPA `PCSPA@3682`, steps 0 and 1, all eight directions). The mesh, `tmpl.py`, the textures, `celebrate.gif` and `turntable.gif` were not edited.

Live sheets, static PNGs, at most 1000 px wide:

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

The same files are in `iterations/v08-landmark-skel/renders/`. Numbers are in `celebrate_joints.json`. A joint that was placed is the landmark, so the distance is 0.0. That 0.0 is the distance to the measured point, not the old "anywhere in the zone" check.

Frames 184 and 185 (north) were checked on the pixels first. The wrists are the middle of the sleeve/glove edge, not the outer forearm. The heels are the middle of the skate, just above the back of the blade, and they sit under the hips. Neck is the collar. Shoulders are the sleeve/yoke seam. Elbows are the centre of the arm at the stripe. Knees are the pant/sock boundary. Hips are the top of each thigh.

Frame 186 (NE) has no left sleeve. Left shoulder, elbow and wrist are `no pixels`. Do not invent that arm.

Frames 196 and 197 (west) have a far arm only a few pixels long, at the glove. The three arm joints sit on that span because there is nowhere else to put them.

Regenerate the sheets with:

```
python3 Sprite-Tagger/scripts/pipeline_version.py --version v08-landmark-skel --run
```

## Open problems

Do not fix these in the same breath as a skeleton change. One step at a time.

Seen on the Celebrate turntable, and written in `docs/tilt/skel_check/next_round.txt`:

- Forearms jammed into the gloves and poking out. The glove is built from the wrist plus 1.3 times the forearm direction.
- A shoulder yoke sticking out of the back.
- Pants too big.
- Socks too small.
- The stick tip floating loose from the blade.

Also still open, and not part of the Celebrate skeleton:

- The goalie on frame 419 is too upright, with one arm out. Goalie frames stay out of the 18-frame skater mean.
- The shot (`SPAshotf`, `PCSPA@2034`) and the goalie save (`SPAgready` / `SPAgswing`) are not fitted.
- Model pixels still land on transparent sprite pixels. The target is 0. The count was not remeasured this round. `not recorded` for v08.
- The 18-frame mean is still v07: 0.570 wrong-colour, 0.563 IoU. Run 1 is 0.287 and 0.786 and is still ahead. Frame 290 in the v07 fit file is 0.697 and 0.408, against run 1's 0.246 and 0.772. v04 (0.494 and 0.626) remains the best `new` mean. Call no frame correct.

## Rules

- Static side-by-side sheets. Never an animated grid. A GIF is a real animation at game speed (60 ticks per second) or a turntable.
- A texture sheet of every texture used, at most 1000 px, nearest-neighbour, at every step that changes textures. The current one is `docs/tilt/textures_used.png`.
- His palette, never debug colours. Colour-blind safe: do not use red beside green as the only cue. Width at most 1000 px. Title line `95 PC`.
- Human tags are final. Facing comes from `tags_final` / `joints95.DIRS`. Do not use the old direction numbers. 407 tagged N is direction 0. 419 tagged S is direction 4.
- Warp cap stays 2 px. If the cap is used and a zone is still over 2 px, change the base.
- Do not edit `abdul_layout_v4_template.png` or `colour_zone_map.json`. Do not edit Sprite Tagger frames, pixels or tags.
- Index 0 is skates, gloves, stick tape and eyes. Shadow 88 and transparent 255 are not body. Index 1 stays one interior point of the right glove.
- Tape is the middle of the blade, t 0.35–0.65, index 0. Do not lengthen the stick to chase it.
- Verify every image yourself before reporting a frame as matching. A caption that disagrees with the pixel coordinates is wrong. Look at the coordinates.
- Go slowly. One step. Do not refit the mesh while placing 2D joints, and do not run `skel95.main()` or `anim95.grids()`.

## Next step

The skeleton sheets are the current output. The next model step is one of the turntable problems in `next_round.txt`, starting from the forearms jammed into the gloves, and only that. Keep the landmark sheets as the picture of the Celebrate pose while the mesh moves, and do not raise the warp cap to hide a miss.

When that round ends, add `iterations/v09-...` with `models/`, `textures/`, `renders/`, `metrics/` and `config/`, point `CURRENT` at it, and write the entry here and in `ITERATIONS.md`.
