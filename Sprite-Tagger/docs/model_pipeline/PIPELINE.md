# 95 PC player model pipeline

This is the current path from a tagged sprite to a posed, textured player, and the checks that decide whether a frame is close. The live outputs are the latest version in `iterations/`. That version is named in `CURRENT`.

The platform line on every sheet is `95 PC`. Sheets stay at most 1000 px wide. The palette is `NHL-exclusive-sprites-PC-colors/abdul/act/abdul_palette_complete.act`. Annotation colours are colour-blind safe: a pass or a fail is written in words, not as red beside green. Human tags are final. Do not edit `abdul_layout_v4_template.png` or `Sprite-Tagger/data/colour_zone_map.json`.

## Inputs

- Sprites and the final tags. `tags_final.py` supplies the facing. The facing index is `joints95.DIRS`: N=0, NE=1, E=2, SE=3, S=4, SW=5, W=6, NW=7. That is not the old direction numbering. Camera yaw is 45° times the index. Camera pitch is 25°.
- `colour_zone_map.json`. Index 0 is shared by skates, gloves, stick tape and eyes. Ice shadow 88 and transparent 255 are not body zones. Index 1 stays one interior point of the right glove, not on the stick.
- The wrap template `sprite-textures/templates/abdul_layout_v4_template.png`, byte for byte, and the shade layer `sprite-textures/templates/derived/shade_v4.png`.
- Goalie gear `sprite-textures/v2_38x32/goalie10/goalie_texture_v2_indexed.png`. The pixel values are zone indices. Show them with Abdul's palette, not the palette embedded in an older goalie sheet.

## Stages

1. **Read the sprite.** `joints95.sprite` and `joints95.palette`. Body frame: x is the player's right, y is up, z is forward.

2. **Landmarks.** For Celebrate, `celebrate_skel.py` places each joint on a point measured from the pixels. The point is the centre of that joint, not any pixel of the right colour.
   - Head: centre of the helmet. A real face (skin on the helmet, not the two or three collar pixels) pulls the point halfway from the top of the helmet to the chin.
   - Neck: centre of the collar, the yoke just under the helmet, including the skin in the opening.
   - Shoulder: centre of the seam where the sleeve meets the yoke.
   - Elbow: centre of that arm's width at the stripe, and the stripe has to lie on the segment from shoulder to wrist. A one-pixel arm has no separate bend.
   - Wrist: centre of the edge where the sleeve meets the glove. A black blob is a glove only when it touches a sleeve. Tape on the stick does not.
   - Hip: centre of the top of that thigh, just under the waist.
   - Knee: centre of the leg at the pant/sock boundary.
   - Heel: centre of the skate, just above the back of the blade, on the boot. The blade sits on the inner side, so the width includes the blade. This replaces the ankle. On a side view both heels share the back of that one skate.

   `joints95.py` is the older anatomical placer. It is not the Celebrate landmark test. `skel95.py` is the pixel-first pass from v07. Do not run `skel95.main()`. It refits the mesh and writes GIFs.

3. **One pose for the eight facings.** `fit_joints95.py`. A step shares one pose. One facing does not set a limb's depth. The limb direction used by the mesh is `limb(sgn, a1, a2)`: x = sgn*sin(a2), y = -cos(a2)*cos(a1), z = cos(a2)*sin(a1). a1 and a2 are absolute directions. a1=0, a2=0 points down. The forearm stays near the upper-arm angles when the hand is overhead.

4. **Warp.** `warp95.py`. A vertex may move at most 2 px on the screen and may not move along the camera ray. A UV slide may not enter another zone. If a zone is still past 2 px, change the base. Do not raise the cap.

5. **Mesh and rig.** `3D-Player-Model-EXPERIMENTAL/scripts/tmpl.py`. Upright radii use FILL=1.42. A lean of 35° or more stays thin. Shoulder raise is 170°. The shoulder cone of 40° is the sleeve fold, not the elevation. Elbow 150°. Clavicle 20°. Goalie surfaces are `tmpl.goalie`. They are not called from `tmpl.build`, and goalie frames stay out of the 18-frame skater mean. Do not edit `tmpl.py` while a round is only fixing the 2D skeleton.

6. **Texture.** Straight stripes, 1 or 2 px on the target. The template rows are the colour. `shade_v4.png` is the light, medium and dark step. Tape wraps the middle of the blade (t 0.35–0.65), index 0, and the ends stay shaft wood 136. Blade indices 8, 11, 17, 28, 30 and 31 weigh 0.2 when a zone is ranked. Do not lengthen the stick to chase the tape.

7. **Render.** Overlays from `overlay95.py`. Game-speed GIFs from `anim95.py` at 60 ticks per second. A GIF is a real animation (model beside sprite) or a turntable. Do not animate a static sheet or a grid. Static sheets stay PNG. `anim95.grids()` writes GIFs; do not call it for a sheet.

8. **Score.** See below. `boundary95.py` is the 2 px boundary test. `fit_joints95.json` stores the 18-frame wrong-colour fraction and the silhouette IoU. Run 1 is the `old` column.

## Commands

Latest sheets, from this worktree:

```
python3 Sprite-Tagger/scripts/celebrate_skel.py
```

The same command, named as a version:

```
python3 Sprite-Tagger/scripts/pipeline_version.py --version v08-landmark-skel --run
```

That writes `Sprite-Tagger/docs/tilt/skel_check/celebrate_<dir>.png` and `celebrate_joints.json`. Those paths are the live copy of `iterations/v08-landmark-skel`.

An older version is the commit in `iterations/<version>/config/version.json`. Check that commit out. Those rounds did not leave one command line. The field says `not recorded` when that is so.

## Outputs

| What | Live path | Archive |
| --- | --- | --- |
| Celebrate landmark sheets | `docs/tilt/skel_check/` | `iterations/v08-landmark-skel/renders/` |
| Game-speed GIFs and the turntable | `docs/tilt/anim/` | the version that rendered them, currently v05 through v07 |
| Texture sheet | `docs/tilt/textures_used.png` | `iterations/v07-pixel-first-skel/textures/` and v08, which reused it |
| 18-frame score | `data/fit_joints95.json` | `iterations/<version>/metrics/` |
| 2D Celebrate landmarks | `docs/tilt/skel_check/celebrate_joints.json` | `iterations/v08-landmark-skel/models/` |

## Metrics and pass targets

- **Boundary.** For each zone, both ways between the sprite outline and the model outline: the 95th percentile and the maximum are at most 2 px. The aim inside that is a 95th percentile of 1 px. Shape, zone index, and shade are three layers of the same test. A zone with fewer than 8 boundary pixels is listed and is not a pass or a fail. This is the number that accepts a frame. Wrong-colour and IoU do not.
- **Landmarks.** Distance from the joint to the point defined above. Pass is 1 px or less. Missing pixels are a fail, written `no pixels`, not a invented joint.
- **Silhouette.** Count of model pixels on transparent sprite pixels. The target is 0. It is not met. Do not report a frame as clean on this test.
- **18-frame mean.** Wrong-colour fraction and silhouette IoU, skater frames only. Run 1 (`old`) is 0.287 and 0.786. It is still ahead. Frame 290 in the v07 file is 0.697 and 0.408, against run 1's 0.246 and 0.772. Say so when those numbers are quoted. Call no frame correct.
- **Warp.** The stored warp on a control frame is at most 2 px.

## What a later round updates

At the end of a round, add `iterations/vNN-name/` with the five folders, copy the outputs that round actually wrote, and mark anything that cannot be recovered as `not recorded`. Update `ITERATIONS.md`, `HANDOFF.md` and `CURRENT`. Point the live output path at the new version. Do not delete the older folders.
