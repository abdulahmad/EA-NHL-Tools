# Sprite Tagger (v1)

A local tool for tagging NHL player and goalie sprite frames: which way each frame faces, its orientation, and what is
inside each colour zone (the **Colour Zones** view, with per-pixel labels). Tags start as automatic guesses, you
review and correct them in the browser, and the result is a JSON file you commit with git.

Games: **94G** (Genesis, frames numbered from 1), **95 PC** (frames numbered from 0), **93G exclusives** and **94S exclusives** (only frames that do not exist in 94G; both numbered from 1).

![94G frames facing up](samples/01_94g_direction_N.png)

![Header and toolbar buttons, icon on top and text below](samples/25_94g_studio_buttons.png)

![Grouped header and tag bar, with a 3x3 direction compass](samples/26_94g_toolbar_layout.png)

![Compact direction compass, in line with Class and Actions](samples/27_94g_compact_compass.png)

The look follows **NHL9XStudio**: its colour tokens, Inter / Segoe UI, outlined 8px buttons with an amber hover, small uppercase field labels, and its line icon set (`button-icons.js` is copied from `NHL9XStudio/public/button-icons.js`, with a few tagger icons added). Header and toolbar icon buttons are stacked the same way as Studio's (icon on top, text below; sizing and spacing copied from `public/viewer.css`). Controls sit in labelled groups (File, Edit, Views, Class, Direction, Actions) that wrap as wholes and never split internally. The eight direction buttons are a compact 3×3 compass (NW N NE / W · E / SW S SE), about the height of one stacked-button row, that stays together at 1000 px and narrower. Tooltips appear instantly. Selection and highlight colours avoid red and green.

## Open it

1. You need Python 3 (nothing else to install).
2. Windows: double-click **`serve.cmd`**. Other systems: `python serve.py`.
3. The browser opens http://127.0.0.1:8765/. Leave the window running while you tag.
4. **Save** (or Ctrl+S) writes `data/94g.tags.json` / `data/95pc.tags.json` / `data/93g.tags.json` / `data/94s.tags.json` in place, the Colour Zones names and labels to `data/94g.zones.json` / `data/93g.zones.json`, and `data/colour_zone_map.json` if you edited the Colour map. Then commit them with git.

Without the server (opening `index.html` directly) the page cannot read its files. Use **Open files** and pick the
tag file, the frames file and the zones file. Save then asks where to write (Chrome/Edge) or downloads the file.

## Using it

| what | how |
|---|---|
| choose what to review | **Layer**: class, direction, orientation |
| see all frames facing one way | **Filter** = a value, e.g. `↑ N`; **Group** puts a heading over each value |
| work through guesses | **Filter** = *Ambiguous / guessed* or *Low confidence* |
| players / goalies | **Show** check boxes. Excluded (puck, arrows, siren, glass, crowd...) are hidden unless ticked. **Show Excluded** starts off for every set (your choice is remembered if you change it). Setting a frame to Excluded does not turn the checkbox on; the frame disappears from the grid while Excluded is hidden |
| change class | **Set class on selected: Player / Goalie / Excluded** (also in the zoom view). Works with multi-select. The badge turns white (reviewed); rebuilds never overwrite a reviewed class |
| questionable direction | **Questionable** (toolbar, zoom view, and animation sidebar; works on a multi-selection). Stores `dir_questionable: true` on the frame without changing the direction value or reviewed state. Gold **?  dir** badge. Filter *Direction: questionable* lists them |
| undo / redo | **Undo** / **Redo** on the toolbar, or Ctrl+Z / Ctrl+Y (Ctrl+Shift+Z). Every tag edit in this session is one step (class, direction, questionable, accept, clear, paint, bulk). Still works after Save |
| animations | Click a frame: the **right-hand sidebar** lists every SPA and SPF group it belongs to, a direction rose (solid = this frame is in that direction, hatched = not), and a playable preview in the current Colours palette with real table timings, play/pause, speed, and direction buttons. The preview starts on its own when you click a frame that belongs to an SPA, or pick an animation or direction (Pause is still there). If the frame is not in any SPA, the preview shows only that frame and does not play a leftover animation. Its box stays a fixed size for that animation and direction, with each frame anchored on the sprite origin (0,0), not the puck hotspot, and an integer scale computed once for the panel width (the preview and the controls below it do not jump while it plays). The status line stays on one row. Drag the left edge of the sidebar to resize it (the width is remembered). The sidebar is also collapsible |
| select | click; Shift+click = range; Ctrl+click = add/remove; drag a box on empty space; Ctrl+A = all shown |
| retag | value buttons, or keys 1-8 in button order |
| accept the auto value | **Accept as correct** or Enter |
| one frame up close | double-click, or Z. ← / → step through the current list, Esc closes |
| sprite size | **Size** slider (1x-16x) or Ctrl+mouse wheel; scroll to pan. For more zoom use **Colour Zones** (up to 48x) |
| colours | 94S opens in the **94S guide palette** (locked game colours kept). The *94S guide*, *Abdul's Genesis* and *95 PC guide backported* options work on every set, using that system's port (94S uses `port_abdulgen_to_94s` / `port_pcguide_to_94s`; 94G / 93G / 95 PC use `port_snesguide_to_*`). **Colours**: 95 PC frames default to *95 PC guide palette*; 94G / 93G / 94S default to *Zone-view colours (unique per index)*. Also *Abdul's Genesis palette (fight PSD)*, *95 PC guide palette backported to Genesis*, *Body-part groups* (no red or green), *Team jersey, 94G (C port)* or *Team jersey, 95 PC* (95 PC frames only) |
| adjacency | **Adjacency**: which zones touch which, over the whole sheet. Column and row labels are short forms (for example T, BLD, BLK, PNTD) with a legend (short form = index + full name + swatch). Each cell is the contact count and that count as a percent of the row zone's total neighbour contacts (each row sums to 100%). Toggle 4-neighbour (up/down/left/right, default) or 8-neighbour (includes diagonals) |

**Direction** is the way the sprite faces (not the way it moves): N = up the screen, then clockwise. **Left/right**
is the player's own. Both describe the frame as stored (unflipped); right-handed players are drawn mirrored in game.

Badges under each sprite: dashed = automatic, **blue dashed with ?** = ambiguous or low confidence, **white ✔** = reviewed, **gold ?  dir** = direction flagged questionable (value unchanged).
Hover a sprite for its details at once (source animation tables, candidates, shape-model scores).

### Parts review: sub-zones of the black colour zone (GEO-45 step 1)

Open it with the **Parts** button in the header (next to Animation Map; it then reads *Back to sheet*), on 94G, 93G, 94S and 95 PC. It reviews a layer of **sub-zones** on top of the palette colour zones. Step 1 splits the **black** zone:

- players: `skate_R`, `skate_L`, `skate_blade_R`, `skate_blade_L`, `glove_R`, `glove_L`, `stick_tape`, `eye_R`, `eye_L`, `mouth`, `face`, `hand_R`, `hand_L`, `stick`, `helmet`, `yoke_inner`, `yoke_outer`, `waist_stripe`, `arm_stripe_R`, `arm_stripe_L`, `pant_stripe_R`, `pant_stripe_L`, `sock_stripe_R`, `sock_stripe_L`;
- goalies: `catcher` (catching glove), `blocker`, `mask`, `pad_R`, `pad_L`, plus the same skates, skate blades, eyes, mouth, face, stick, yoke, stripes and stick tape (goalies have no helmet: the `mask` is the whole head) (no `glove_L` / `glove_R` or bare hands). The catching glove is taken as the player's left hand (left-catching goalie, the usual case); a right-catching goalie is fixed with the brush.

Right and left are always **the player's own**, not the screen's.

**Multi-frame approval** (opens first). Tick the parts on the right you want to review (all are ticked to start). Only ticked parts are listed, bulk-approved, and used for the confidence score (the lowest of those parts when per-part scores are present). Click a part name, or use the Part filter (keys 1-9; 0 = all parts), to highlight it in the grid. Click frames to select them (Shift+click a range, Page / All LIKELY buttons, Ctrl+A), then **Approve selected** (Enter) to accept the ticked parts as detected; parts you already edited are left alone, and unticked parts stay automatic. Page Up / Page Down turn pages; *Medium/Small/Large* sizes the cells. Order (low or high confidence, or frame number), Show (needs review / all / done) and the header's Players / Goalies / Filter apply. Look (Outline, Dim others, and Tint) sits on its own toolbar row; Select / Approve / Page stay on one line below it at 1000 px. Dim others and Tint are independent sliders (0–100%): Dim fades pixels that are not the selected part, Tint blends the part toward its colour, and both at 0% shows the frame exactly as it is. Outline is its own toggle. These Look values are kept while you move between frames, pages, and the detail editor.

**Detail editor.** Double-click a frame (or select it and press E, or the *Detail editor* button) to open the **Colour Zones editor in sub-zone mode**: the same canvas and tools as Colour Zones (Rectangle, Polygon, Magic, Pencil, Eraser, Hand; Replace / Add / Subtract; zoom; Dim others and Tint sliders, Outline toggle). Pick a part in the sidebar, then select or paint pixels and they take that part at once (one undo step). Parts are shown pixel by pixel in their own colour, with **no text on the canvas**; hover any pixel for the part name and state. The clean frame stays beside the canvas. *Approve all in sprite* approves the frame; an edited frame is saved as `edited`. *Back to grid* (or Esc) returns to the multi-frame view. Your real Colour Zones data is not touched: the editor works on a temporary document built from the sub-zones.

![Before and after the editor rebuild](samples/84_subzones_editor_before_after.png)

**Contiguity (hard rules).** Per frame each named part is one 8-connected region or absent (one per side for L/R parts; one mouth, one face, one helmet). The stick may be several pieces where the hands cross it. Eyes are one right and one left. The detector assigns whole 8-connected components (8, because outlines, boots and sticks are 1-px diagonal strokes), keeps the best single component per part and leaves the rest unassigned and flagged. `python3 scripts/subzones_eval.py` counts violations per part (currently 0). Goalie mask, pads, catcher and blocker are also taken from their colour zones (PC 164/184-189/147-152, Genesis and SNES index 33). Stick tape exists on 94S and 95 PC only (Genesis tape is not a separate black), so 94G shows 0.

![Multi-frame approval](samples/81_subzones_multiframe_approval.png)

![Detail editor](samples/82_subzones_detail_editor.png)

![Grid dim and outline, before and after](samples/85_subzones_grid_dim_outline_before_after.png)

![Editor sidebar, before and after](samples/86_subzones_editor_sidebar_before_after.png)

![Part checkboxes, Outline, Dim others, and Tint](samples/89_subzones_part_checkboxes_look.png)

![94G #22 eyes (the 45 pupils the component rule had missed)](samples/88_subzones_94g_22_eyes.png)

![94G celebration frames: mouth, not an eye](samples/90_subzones_94g_mouth.png)

![New parts overview, a few frames per game](samples/91_subzones_new_parts_overview.png)

- Detections come from `python3 scripts/detect_subzones.py` (writes `data/subzones_<game>.auto.json`) using the direction and orientation tags, the animation sequences (left/right is kept consistent along each sequence), rotation matches in other games (`frame_matches.json`) and geometry (skates at the bottom, gloves at the arm ends, mask at the head, pads on the lower body, tape on the stick). Eyes are a pair on the same row in the upper face hole; a lone dark pixel below them is the `mouth` (same indexes as the pupils: Genesis/SNES 34 or 45, PC 0 or 140). The helmet is the cap above the face/collar (PC 190/191; Genesis/SNES 43/44, never the jersey). Stripes and yoke use SNES 40/41/42 and 38/45, and the matching 95 PC zones (including the arm-stripe remap 148→41, 151→42, 154→40). Genesis has no unique stripe indexes, so its stripes and yoke are learned from frames linked to 95 PC (`scripts/genesis_stripes_ml.py`, run after `detect_subzones.py`; held-out precision in `data/genesis_stripes_ml.json`). Bare hands are skin on fight frames (93G exclusives; 94G fight frames are tagged exclude). Each part also gets a `conf_parts` score; spatial checks (blade under the skate, sock stripe above the skate, arm stripe by the glove, eyes in the face/helmet, pant stripe between waist and sock) raise or lower it. Every frame gets a confidence 0-1; under 0.5 is flagged. Goalie detection is rougher than player detection (few black pixels per goalie frame): most goalie frames are flagged for review.
- **Save** writes `data/subzones_<game>.json` (per-frame status `approved` or `edited`; a frame not in it is `auto`). Frame pixels and tag files are never changed.
- `data/subzones_schema.json` lists the sub-zones (with the classes each applies to) and the planned later steps, which reuse this mechanism. `python3 scripts/subzones_eval.py` writes `data/subzones_stats.json`. `scripts/sb_check.py` is the headless check; `scripts/subzones_sample_image.py` makes samples 80 and 83.

![Sub-zones sample sheet](samples/80_subzones_sample_sheet.png)

![Goalie parts](samples/83_subzones_goalie_parts.png)

### Skeleton viewer (Views > Skeleton)

Plays an animation with the fitted 3D skeleton (`scripts/skeleton3d.py`, data in `data/skeleton3d_poses.json`) over the sprite. Pick an SPA (its SPF frames in time order), **Step** / **Play** (`,` `.` and space), turn through the eight facings with the compass buttons or **Left** / **Right** (`Q` / `E`). Circles are the 3D joints projected into the facing, squares the detected part centroids (dashed line between them). Player's right is sky blue, left orange, centre yellow, head white. Flags: pink ring **off** (far from the 3D pose), dotted pink **jump** (moves too far between steps), white ring **swap** (left/right swapped to fit), dashed yellow **swap?** (may be swapped, not changed). The side panel is the 3D pose: drag to rotate, **Match facing** resets it; under it are the frame's flags and suggestions. The **Skeleton** menu switches between the 3D fit, the average skeleton (diamonds), the per-direction skeleton (triangles) or both. Read only. Samples 97 and 99.


### Model viewer (Views > Model)

Plays every 95 PC SPA (all 119, real SPAtab names from NHL9XStudio, raw `PCSPA@` id in brackets) with its SPF frames and times, and shows the 95 PC skater mesh beside the sprite. The shape is the Nov 2026 template (`3D-Player-Model-EXPERIMENTAL`, v5 fit). The poses on its 18 sprites (the 8 glide frames, the two standing controls and 8 fall frames) were refit on the joint centres in `data/joints95.json`. The viewer shows that mesh for those frames and "No model for this frame" for every other frame, including all goalie animations. Controls: **Frame** / **Play** (`,` `.` space; SPA times at 60 ticks a second, Speed 0.25x to 2x), compass buttons for the facing, **Left** / **Right** (`Q` / `E`), drag to turn the model, **Match facing**, **Large** or sprite-size view, **Sprite** (Game must be 95 PC). Colours are Abdul's 95 PC guide palette (`abdul_palette_complete.act`). Data: `data/model_old_95pc.json`. Read only. Sample 102 (`scripts/model_viewer_image.py`).

### Colour map (Views > Colour map)

**Colour map** on the toolbar opens a view of the 95 PC ↔ 94 Genesis and 95 PC ↔ 94 SNES colour-zone map. A compact **Mapping** control at the top chooses the view: **95 PC → 94 Genesis**, **95 PC → 94 SNES**, **94 Genesis → 95 PC**, or **94 SNES → 95 PC**. All four are views of the same stored file (`data/colour_zone_map.json`): each 95 PC zone maps to one console zone (many-to-one). In the console→PC views each console row lists its PC zones as chips (★ = priority, hover previews the zone, click focuses it, × removes it). In the PC→console views each PC row picks exactly one console zone. A compact list under the rows shows every target-palette zone: hover to preview its outline, click to add or assign it to the selected row. Clicking a zone on the target sprite does the same; the source sprite still selects and scrolls to its row. A status line reports what was added or moved. **Undo** / **Redo** (and Ctrl+Z / Ctrl+Y) cover mapping edits, including renames. Both views edit the same data and can rename both sides.

Palette pickers sit in a resizable left-hand pane. The main area shows a 95 PC sprite beside the matching Genesis or SNES sprite when a linked pair exists (approved Animation Map SPA alignment first, then a census frame match). Pick an **SPA**, a **direction / facing**, and a **frame** within that SPA. Wheel to zoom and drag to pan; both panels stay in sync. **Fit** resets that view. Hover uses a thin dotted outline; the selected zone (and its mapped zone) use a heavy solid outline, with a matching row highlight (thickness and pattern, not hue alone). **Dim others** and **Highlight** match Colour Zones. **Outline all zones** is off by default. Each side has the same palette list as the rest of the tagger (including team palettes and live ported palettes). Defaults: 95 PC guide (`abdul_palette_complete.act`) and, on Genesis, Abdul's fight-PSD palette. Zone-view / debug index colours are not used. **Save** writes `data/colour_zone_map.json` only. Frame pixels and tags are never changed.


### Colour Zones (Genesis: 94G and 93G)

**Colour Zones** on the toolbar opens a view under the main header (the button then reads *Back to sheet*) for naming
what is inside each palette zone and labelling pixels. The header keeps the options that make sense there and the
view updates live: **Game**, **Show** (players / goalies / excluded), **Layer**, **Filter**, **Colours** (palette,
team, home / away), Undo, Redo, Save. It uses the frames the sheet shows, or only the selected ones (*Selected only*,
ticked for you when more than one frame is selected). Every sprite is placed on its own origin (0,0), the same
convention as the animation preview (not the puck hotspot). Frame pixels are never changed.

![Colour Zones view](samples/23_94g_colour_zones.png)

![Hover outline next to a picked zone](samples/24_94g_colour_zones_hover.png)

![Magic tool: heavy zone outline and lighter connected-block preview](samples/28_94g_magic_preview.png)

| what | how |
|---|---|
| change frames | **Prev** / **Next** (or ← / →) move the active sprite; type a frame number in the box and press Enter; **All sprites / Active only** shows the whole list or just the active sprite; **Class (active)** sets Player / Goalie / Excluded on it (undoable) |
| zoom | 1x to 48x, crisp pixels. Mouse wheel zooms around the cursor, as do pinch or Ctrl+wheel (small trackpad pinches step smoothly through integer zoom), **−** / **+**, the zoom list, Ctrl+= / Ctrl+-; **Fit** (Ctrl+0) fits the columns (a single sprite is fitted to the height too). A pixel grid shows from 12x |
| pan | Two-finger drag on a trackpad (including sideways), the **Hand** tool (H), hold Space and drag, or drag with the middle button |
| Dim others | with a zone picked, the **Dim others** checkbox greys out every other pixel. The **Dim** slider next to it (0–100%) sets how strongly; 0% leaves their colour, 100% is fully dimmed. The value is kept in the browser for next time |
| hover | the zone under the cursor, and every picked zone, gets a **heavy** dotted outline around all of its pixels in every visible sprite (on top of the solid highlight of a picked zone). With the **Magic** tool, hovering a pixel of a picked zone also draws a **lighter**, distinct dotted outline around only the 4-connected block a click would select (a preview of the selection, not the whole zone) |
| pick a zone | click its swatch in the list, or click a pixel of it with the **Zone** tool (Z, the default). Both do exactly the same thing (same state, same panel). Ctrl/Shift+click adds or removes a zone. With any other tool, **Ctrl+click** on a pixel picks its zone (Ctrl+Shift+click adds). While hovering a sprite pixel, with any tool, **C** picks that pixel's colour zone (same as the swatch) and **Shift+C** adds it; both are ignored while a text field is focused. Picked zones turn yellow, cyan, pink, white, orange, blue; everything else is dimmed (see Dim others). No red or green |
| name a zone | the picked zone opens at the top of the panel: an optional name and a list of **sub-names** (what is inside it, e.g. 43: helmet, socks). Names and sub-names are **game-wide**: they belong to the palette index of the whole game and apply to every frame, not just the sprites on screen |
| sub-zones without pixels | a sub-name does not need any pixels. Create it now (it shows **0 px** on the current sprite) and assign pixels later, by hand or by auto-split. The count beside each sub-name is the **current sprite** only; the game-wide total is in its tooltip |
| label pixels | click a sub-name to make it active (its already-labelled pixels in the visible sprites are selected, and the row is marked **active**). While it is active, **Pencil** (B), **Magic**, **Rectangle** and **Polygon** apply immediately: Replace/Add assign those pixels to the sub-name, Subtract removes them; each action is one undo step. No **Apply** click is needed. If no sub-name is active, the tools only select. One label per pixel. While hovering a labelled pixel, with any tool, **S** activates the sub-name or shared group it is labelled with, picking its zone if needed (same as clicking that row: clears the selection, selects its pixels, auto-applies). If the pixel has no sub-name, a short hint says so. **S** is ignored while a text field is focused. **Eraser** (E) and **Remove labels** clear them |
| tools stay inside the picked zone(s) | Rectangle, Polygon, Magic, Pencil, Eraser and Add / Subtract only ever touch pixels of the zone(s) currently picked; pixels of other zones are never selected or painted (with no zone picked, nothing is selectable). Changing the picked zones drops anything selected outside them |
| select | **Rectangle** (M), **Polygon** (L: click points, click the first point / double-click / Enter to close, Backspace drops a point), **Magic** (W: click any pixel of a picked zone to flood-fill its 4-connected block in that sprite). With several zones picked, Magic fills across all of them, so one click can grab a whole blob in every shade. Modes Replace / Add (Shift, or key +) / Subtract (Alt, or key -). Esc or Ctrl+D deselects; Esc again goes back to the sheet |
| shared sub-names | pick two or more zones (Ctrl+click) and add a name once (e.g. left pant / right pant for light, medium and dark pants). It spans those zones. Selections and the pencil apply it to pixels of any of those shades; each pixel is stored under its own zone, tagged with the shared name. Per-zone sub-names still work as before. The count beside a name is this sprite only; the game-wide total is in its tooltip |
| zone status | each zone is *not started* (no sub-names), *sub-zones defined*, *suggested* (has suggested labels), *labelled* or *approved*. A summary above the zone list counts zones per status, and each row shows its status |
| request auto-split | **Request auto-split** on a zone marks it as ready for processing (needs at least one sub-name). The processor reads `request` and `status` in `data/94g.zones.json`, splits that zone's pixels into its sub-names using class, direction, orientation and the labels already approved, and writes them as *suggested* |
| suggested vs approved | your labels are approved. Suggested labels (from the auto-split step) show darker with a black dot; **Approve** one, **Approve all in sprite**, or **Approve zone** (every suggested label of the zone in all sprites, and the zone becomes approved), or fix them with the tools (an edited label becomes approved). **Next** jumps to the next sprite with suggestions |
| undo / save | Undo / Redo / Save are the header's (Ctrl+Z / Ctrl+Y / Ctrl+S or Cmd+S). Save works in the sheet and in Colour Zones, including while a text field is focused, and stops the browser's save-page dialog. Save writes `data/94g.zones.json` or `data/93g.zones.json`; the tag file is only rewritten when a tag changed. **Download zones** is in the header while the view is open |

**Left and right always mean the player's own body side**, not the side of the screen. A mirrored or flipped frame
keeps its body-side meaning: the player's left arm is "left" even when it is drawn on the right. Name sub-zones
"left yoke" / "right yoke" accordingly. (Mapping the names to 95 PC names by hand is not planned.)

Not built yet: the auto-split itself (only the `czSuggest()` hook), propagating approved labels along an animation
from the nearest approved frame, a confidence score with a review queue sorted by it, and SNES / PC (the button is
greyed out for them).

SNES and PC are not enabled yet; the zones file is keyed by palette index, so PC's 256 indices fit the same format.

The older sub-zone painting experiment (shoulder_patch / gloves region layers) is **hidden**, not removed: its
layers and the 95 PC shoulder-patch regions are still in the tag files, and the tool leaves them untouched.

### 95 PC exclusives

The **95 PC** set shows only the **399** PC frames with **no 94G equivalent** (of 1134). Criterion, from the
platform census (`frames_matrix.csv`, PC numbers 0-based like the game), in `data/95pc.exclusives.json`:

- the census `G94_class` of the PC frame is `none` (its best 94G candidate scored below the ambiguous threshold, so
  there is no 94G match and no ambiguous match), **and**
- no 94G frame names it as its PC match or ambiguous match (reverse check; this drops no extra frames), **and**
- the frame is not empty (PC 393 is blank).

The other 734 PC frames have a 94G equivalent (481 of them at the usual 94G N = PC N−1). Of the 399: 174 are
census "exclusive" (in no other set), 225 have no 94G equivalent but appear in 93G or 94S. Two weak N−1 pairs
(PC 389, 809) score below the match threshold and are kept. By class: 177 player, 178 goalie, 28 non-player,
15 celebration, 1 fight. **`data/95pc.tags.json` is not changed**: every 95 PC tag stays in it, the other frames
are only hidden (the status line says how many). Rebuild the list with `scripts/build_pc_exclusives.py`.

### Animation Map (93G, 94G, 94S, 95 PC)

**Animation Map** (Views) links animations across the four games, in every direction. "93G" is the 93G
exclusives plus all 93G animation data (every 93G frame previews). Abdul's "93S" is this set: 93S was dropped.

| what | how |
|---|---|
| level | **SPA** (animations), **SPF** (frame groups), or **Loose frames**. Named groups come from the game data: 94G / 93G / 94S from their disassembly SPF equates; **95 PC from NHL9XStudio `data/frames95pc.asm`** (47 groups, SPFskatewp 0–39 … SPFref95 1128–1133; names are the C strings in HOCKEY.EXE at 0x109030), the same source NHL9X Studio shows. Frames with no real SPF name become **frame ranges** (`frames 41–44`, id `#41-44`): consecutive frames of one SPA not in a named SPF; frames in no SPA and no SPF are a range marked *no SPA* (94G 838–845). **Loose frames** lists every frame not referenced by any SPA, individually (including those that still sit inside a named SPF range), so they can be linked one-by-one like SPA/SPF. Counts come from the animation tables: 93G 14, 94G 69, 94S 120, 95 PC 16 exclusives (21 before the exclusives filter). Names are never invented. The **Other …** picker sits at the top of every column (named groups first, then frame ranges) |
| source | the left-hand list, the **Source** dropdown and the SPA / SPF / Loose frames level default to the game in the header **Game** menu (filtered options such as “95 PC exclusives” map to that base game). The other three games are the comparison columns, **94G included** when 95 PC (or 93G / 94S) is the source, and every pair can be linked. Source can still be changed in the map without switching Game. The source has a preview (the sidebar player: real timings, origin-anchored fixed box) |
| previews | every preview (source and all columns) uses **one shared whole-number scale** (nearest-neighbour) and one fixed box. Each sprite sits on its game **0,0 origin** (the frame anchor from `data/origins_*.json`) at the exact centre, with a faint crosshair. The box is the largest extent around 0,0 over all visible previews, so cards match and frames don't jitter. **Size**: Auto (largest scale that fits every card) or 1x–6x |
| steps | every preview shows its **step count**. Animations with more than one step also get a **loop progress bar** that advances with the shared clock (timing-aware, with notches at each step boundary) and follows **Pause**, **Step**, **Restart** and **Speed** |
| targets | one column per other game: linked, inferred, suggested, then the best candidates (ranked by census frame matches and name); **Other …** picks any and immediately shows and plays it as a **Picked** preview card with a Link button (SPA, SPF and Loose). Same direction (compass), one shared clock: **Play/Pause**, **Restart**, **Step**, **Speed** run every preview in sync |
| link / unlink | **Link** / **Unlink** on a card. Links are **transitive**: explicit links are edges, classes are computed (union-find). A pair joined only through others is **inferred** and shows its chain (`via 94G SPAskate`). Unlinking an edge recomputes the classes; an inferred pair cannot be unlinked directly (the tooltip names the edges) |
| suggestions | Linking two SPAs suggests links between their SPF groups and frames, per direction in sequence order (1:1 when the lengths match, otherwise proportional). Linked frames suggest their SPF groups. Linking SPF groups suggests the SPAs that use them when **all** or **most** (≥ half, both ways) of their groups link. **Approve** makes a suggestion an approved link; **Dismiss** stores it as rejected so it stays gone |
| auto guesses | `scripts/build_anim_guesses.py` pre-fills `data/anim_map.json` with **suggested** links to 94G (never approved): same SPA / SPF names, with 95 PC using the Studio / HOCKEY.EXE names; confidence from the census share of frames that match; and census pixel frame matches. Each carries `src: guess`, `conf` (high / medium / low), `score` and `why`. Re-running replaces earlier guesses and never touches approved, rejected or human entries. **Approve all** approves every suggestion not in conflict, after a confirm that shows the count by confidence. **Approve this level** does the same for the listed level. Each is one undo step. Dismiss works per item; rejected stays rejected |
| conflicts | orange ⚠: a class holding two members of one game, a suggestion that would create one, or one node suggested to two different nodes of one game (for SPF groups only when their frame ranges overlap, so one 94G group split over several PC ranges is fine) |
| classes | **Linked classes** lists every class at the current level with its members (click to make one the source) and its inferred pairs with chains |
| palette | **Palette** stays in sync with the header **Colours** control (team jerseys included). One choice applies to every column: each system uses its native version or its port (`palettes/port_*.json`, `palettes/zone_map.json` `snes_to_genesis`, or the PC to Genesis map). Unmapped zones keep that system's zone-view colour. A 95 PC team palette has no map onto 94G / 93G / 94S (one Genesis zone stands for several PC zones); those columns stay on zone-view colours and the tooltip says so. Non-player objects (puck, cup, glass, siren, net, arrows, pads, replay, refs) always use the game ice / rink palette (`palettes/object_palettes.json`) in every mode |
| save | **Save** or Ctrl+S / Cmd+S writes `data/anim_map.json`; **Download map**; Undo/Redo (Ctrl+Z / Ctrl+Y). Esc returns to the sheet; Space plays/pauses; ↑/↓ step the source list. If the status shows unsaved, Back to sheet, switching views, changing game, or closing/reloading asks first: an in-app box with **Save**, **Don't save** and **Cancel**, or the browser leave prompt on close/reload |

Colours: linked = blue, inferred = violet dashed, suggested = amber dashed, conflict = orange ⚠ (no red or green).

## Files

```
Sprite-Tagger/
  index.html app.js app.css cm.js   the tool (no build step; Colour map is cm.js)
  serve.py serve.cmd          local server; saves into data/
  data/94g.tags.json          tags, 94G (frames from 1)            <- you edit these through the tool
  data/95pc.tags.json         tags, 95 PC (frames from 0)
  data/93g.tags.json          tags, 93G exclusives (frames from 1)
  data/94s.tags.json          tags, 94S exclusives (frames from 1)
  data/adjacency_94g.json     zone adjacency counts (players, goalies)
  data/adjacency_95pc.json
  data/adjacency_93g.json     93G exclusives
  data/adjacency_94s.json     94S exclusives
  data/build_stats.json       counts from the last auto build
  data/anims_94g.json        SPA sequences + SPF groups + timings (from the disassembly tables)
  data/anims_95pc.json
  data/anims_93g.json
  data/anims_94s.json
  data/95pc.exclusives.json   the 399 95 PC frames shown (no 94G equivalent); criterion inside
  data/anim_map.json          Animation Map links                  <- you edit this through the tool
  data/colour_zone_map.json   95 PC colour -> Genesis / SNES zone  <- Colour map view
  data/frame_matches.json     census frame matches between the 4 games (ranks Animation Map candidates)
  frames/93g.anim.frames.json, frames/94s.anim.frames.json   every 93G / 94S frame, for Animation Map previews
  frames/*.frames.json        pixel values of every frame (read-only input for the tool)
  zones/genesis94.json        what every Genesis sprite palette value means
  zones/pc95.json             what every 95 PC sprite palette index means
  zones/snes94.json           94S zones (Genesis-style line 2 plus other indices)
  palettes/teams_94g.json     28 teams x home/away, 16 colours (Genesis words too), as the C port reads them
  palettes/teams_95pc.json    28 teams x home/away, 256 colours per 95 PC sprite index
  palettes/pc_to_genesis_map.json   95 PC index -> 94G value (the backport's zone map)
  palettes/abdul_genesis_fight_psd.json  Abdul's Genesis palette, extracted from abdul_expanded.psd
  palettes/unique_pc_to_genesis.json    unique 95 PC guide palette backported to Genesis indices
  palettes/snes94_guide.json  NHL 94 SNES guide palette in the style of Abdul's Genesis guide (one hue per part, brightness steps for light/medium/dark; locked game colours kept; 33 skate blade, 36 pants and 34 skate / stick tape (locked black) confirmed, as are 38/45 yoke and 40/41/42 stripes). scripts/build_snes_guide.py
  scripts/                    auto-tagging and checks (Python 3 + numpy, scipy, scikit-learn, Pillow)
  docs/DESIGN.md              tag model, how auto tags feed review, roadmap
  samples/                    screenshots
```

### Tag file format (`nhl-sprite-tags`, version 1)

```json
{
 "format": "nhl-sprite-tags", "version": 1, "game": "94G", "frame_base": 1,
 "zones": "../zones/genesis94.json", "frames_file": "../frames/94g.frames.json",
 "layers": {
  "direction":   {"kind": "frame", "values": ["N","NE","E","SE","S","SW","W","NW"]},
  "orientation": {"kind": "frame", "values": ["upright","face_down","face_up","in_between"]},
  "shoulder_patch": {"kind": "region", "subzones": ["shoulder_patch_L","shoulder_patch_R"]}
 },
 "subzones": {"shoulder_patch_L": {"parent": [160], "label": "shoulder patch, player's left", "rgb": [255,255,0]}},
 "frames": {
  "13": {
   "class":       {"value": "player", "src": "auto", "conf": 0.95, "why": "SPF player group"},
   "direction":   {"value": "E", "src": "table", "conf": 0.95, "why": "SPAskatewp slot 2",
                   "model": {"E": 0.7, "NE": 0.2}},
   "orientation": {"value": "upright", "src": "shape", "conf": 0.6},
   "regions": {"shoulder_patch_L": {"runs": [[118, 2], [134, 1]], "src": "auto", "conf": 0.8, "rule": "lr"}}
  }
 }
}
```

- A **frame tag** is `{value, src, conf, reviewed, why, candidates, model}`.
  `src`: `table` (animation tables), `ambiguous` (tables list several directions; the shape model picked one of
  the `candidates`), `model` (in no table; shape model only), `shape` (bounding box), `table-name` (from the
  animation's name, e.g. falling forward), `auto` (other rule), `human` (set in the tool).
  `reviewed: true` means a person checked it. When you retag, the old guess is kept under `auto`.
- A **region tag** (the old sub-zone experiment, hidden in the tool) lists the pixels as `runs`: `[start, length]` pairs over row-major pixel order
  (`index = y * width + x` in the frame from `frames/*.frames.json`).
- `value: null` = not tagged.
- Frames file: `frames[n] = {w, h, b64}`; `b64` is the frame's palette values, one byte per pixel, row-major.
  Transparent is 0 on 94G and 255 on 95 PC.

### Colour Zones file format (`nhl-sprite-colour-zones`, version 2)

`data/94g.zones.json` and `data/93g.zones.json`, separate from the tag files:

```json
{
 "format": "nhl-sprite-colour-zones", "version": 2, "game": "94G", "frame_base": 1,
 "palette_zones": "../zones/genesis94.json", "frames_file": "../frames/94g.frames.json",
 "zones": {
  "43": {"name": "jersey medium", "subs": [{"id": "s1", "name": "helmet"}, {"id": "s2", "name": "socks"}], "next": 3,
         "status": "sub-zones defined", "request": {"kind": "auto-split", "at": "2026-12-01T21:00:00.000Z"}}
 },
 "groups": {
  "g1": {"id": "g1", "name": "left pant", "zones": [40, 41, 42]},
  "g2": {"id": "g2", "name": "right pant", "zones": [40, 41, 42]}
 },
 "nextGroup": 3,
 "labels": {
  "137": {
   "43/s1": {"runs": [[118, 2], [134, 1]], "state": "approved", "src": "human"},
   "43/s2": {"runs": [[901, 3]], "state": "suggested", "src": "auto"},
   "40/g1": {"runs": [[200, 4]], "state": "approved", "src": "human"},
   "41/g1": {"runs": [[240, 3]], "state": "approved", "src": "human"}
  }
 }
}
```

- `zones` is keyed by **palette index** (the same values as in `frames/*.frames.json`). `name` is optional; `subs`
  are the sub-names. A sub-name's `id` never changes, so renaming keeps its labels; `next` is the next free id.
- `groups` (version 2) is a map of game-wide **shared sub-names**. Each entry is `{id, name, zones: [indices]}`.
  A shared name (e.g. left pant) spans several palette indices (light / medium / dark of the same part).
  `nextGroup` is the next free group id (`g1`, `g2`, …). Version 1 files have no `groups` and still load.
- `labels[frame]["<index>/<sub id>"]` or `labels[frame]["<index>/<group id>"]` lists that label's pixels as
  `runs` (`[start, length]` over `index = y * width + x`, as for region tags). A pixel has at most one label
  and only pixels of that palette index carry it — a shared name stores each pixel under its own zone
  (`40/g1`, `41/g1`, …). `state` is `approved` or `suggested`; `src` is `human` or `auto`.
- `status` is written by the tool: `none`, `defined` (sub-names, no labelled pixels), `suggested`, `labelled` or
  `approved` (set by **Approve zone**; it drops back if new suggestions arrive). `request` (optional) marks a zone
  as ready for auto-split. `approved: true` is the Approve-zone flag. A sub-name may have no labelled pixels.
- Names and sub-names are game-wide (keyed by palette index); only `labels` are per frame. Left / right in a name
  means the player's body side.
- Frames with no labels and zones with no name, sub-names, request or approval are left out.

### Animation Map file format (`nhl-anim-map`, version 1)

`data/anim_map.json`, game-agnostic (any game key may appear):

```json
{
 "format": "nhl-anim-map", "version": 1, "about": "...",
 "games": {"94G": {"anims": "data/anims_94g.json", "frame_base": 1, "note": "NHL 94 Genesis"},
           "95PC": {"anims": "data/anims_95pc.json", "frame_base": 0, "note": "..."}},
 "links": [
  {"a": "93G|spa|SPAskate", "b": "94G|spa|SPAskate", "kind": "spa", "state": "approved", "src": "human", "at": "2026-12-02T04:10:00.000Z"},
  {"a": "94G|spf|SPFskate", "b": "95PC|spf|SPFskate", "kind": "spf", "state": "approved", "src": "suggestion", "at": "...", "why": "94G SPAskate ↔ 95 PC SPAskate (32 aligned frames)"},
  {"a": "94G|frame|43", "b": "95PC|frame|42", "kind": "frame", "state": "rejected", "src": "human", "at": "..."}
 ]
}
```

- A node is `<game>|<kind>|<id>`. `spa`: the SPA name (95 PC: `PCSPA@<byte offset in HOCKEY.EXE SPAtab>`; the view shows the NHL9X Studio name, e.g. PCSPA@1490 = SPAskate, stored as `alias` in `data/anims_95pc.json`). `spf`: the SPF name, or
  `#<start>-<end>` for an unnamed frame range. `frame`: the frame number in that game's own numbering
  (`frame_base`: 95 PC from 0, consoles from 1).
- `links` are the explicit edges, both nodes of the same `kind` and of different games. `state`: `approved` (a link)
  or `rejected` (a dismissed suggestion). `src`: `human` (Link button) or `suggestion` (Approve); `why` keeps the
  suggestion's reason. `at` is a UTC timestamp.
- Classes, inferred links and suggestions are **computed** when the file is read (union-find over approved
  links); they are never stored. Removing an edge removes it from `links`.

## Scripts

Run from `Sprite-Tagger/`. Every script keeps tags that a person set or accepted.

| script | what it does |
|---|---|
| `scripts/make_zones.py` | writes `zones/*.json` from `NHL-exclusive-sprites-PC-colors` (tools/zones.py, status/abdul_palette_indices.csv, Abdul's ACT) |
| `scripts/build_exclusives.py` | 93G / 94S exclusive frames and tags (keeps reviewed class/direction and `dir_questionable`) |
| `scripts/build_anims.py` | SPA/SPF animation tables with timings for the sidebar (does not touch tag files) |
| `scripts/build_origins.py` | sprite origin (0,0) in each cropped frame (`data/origins_*.json`) from piece/SPIT offsets, not the puck hotspot (does not touch tag files) |
| `scripts/build_tags.py` | auto class, direction and orientation from the animation tables and the sprite shapes; writes `frames/` too. Inputs: env vars `NHL_ALL_PKL`, `NHL_CENSUS_CSV`, `NHL94G_FRAMES_ASM`, `NHL95PC_SPA_ASM` (see the file) |
| `scripts/anim_tables.py` | reads the 94G `frames94.asm` and 95 PC `SPAtab` animation tables |
| `scripts/team_palettes.py` | writes `palettes/` (env `NHL94G_ROM`, default the disassembly's build; `NHL95_DIR` for the 95 PC game files) |
| `scripts/subdivide.py` | old sub-zone experiment: writes auto region tags (hidden in the tool now; kept so existing data can be regenerated) |
| `scripts/adjacency.py` | counts which palette values touch which, 4-neighbour (`pairs`) and 8-neighbour (`pairs8`, includes diagonals), per game and class |
| `scripts/validate_adjacency.py` | flags pixels whose neighbours break the observed rules, e.g. in backported sprites. `--mode 4` (default) or `--mode 8` |
| `scripts/build_pc_exclusives.py` | `data/95pc.exclusives.json` from the census (env `NHL_CENSUS_CSV`); does not touch `95pc.tags.json` |
| `scripts/build_anim_map_data.py` | `frames/93g.anim.frames.json`, `frames/94s.anim.frames.json` (every frame, from all.pkl) and `data/frame_matches.json` (env `NHL_ALL_PKL`, `NHL_CENSUS_CSV`); no tag or zones files |
| `scripts/screenshots.py` | headless check of the tool and the sample screenshots |
| `scripts/cz_check.py` | headless check of the Colour Zones tools, data and sample 23 (saves are intercepted; nothing on disk changes) |
| `scripts/cz_ui_check.py` | headless check of the Colour Zones header, frame changing, hover outline, zone picking, zone-only tools, status / request, the NHL9XStudio look (including stacked icon-over-label buttons) and samples 24–28 |
| `scripts/build_object_palettes.py` | `palettes/object_palettes.json`: ice / rink colours for non-player sprites, from `setupIceRinkPal` (94G C port, 93G `IceRinkMap`), 94S `RinkPalette` / `setupice.asm`, and 95 PC `RINKPAL.QFS` (player-sprite shadow indices 82 and 88 remapped to slot 99, (64, 160, 224)). Applied in every palette mode to object indices only. `scripts/object_palette_image.py` draws sample 42; `scripts/build_locked_stock.py` writes `palettes/locked_stock.json` (in-game RGB for stock uniform colours, including 95 PC 128-143 from createjerseyShadowfixed.act); `scripts/pc95_shadow_helmet_image.py` draws sample 46; `scripts/snesguide_genesis_image.py` draws sample 50 (94S guide on 94G/93G, before/after); `scripts/snes_goalie_image.py` draws samples 51 and 52 (94S goalie role fills, and the earlier centroid overlay); `scripts/goalie_port_image.py` draws sample 59 (before/after of the first confirmed 95 PC ↔ 94S goalie guide maps); `scripts/goalie_map_add_image.py` draws sample 64 (before/after of the 2 Dec 2026 additions: 185→40, 188→42, 181→37 tentative, on #406 and #534); `scripts/pc146_to_35_image.py` draws sample 69 (before/after of 146→35 on #193, #194 and #418); `scripts/goalie_pixel_grid_image.py` also draws samples 60–63 (back-facing 95 PC #406 / 94S #534; 95 PC #369 anthem grid with big cells on 62 and its arm/glove legend on 63) and samples 65–68 (95 PC #193 SPAcelebrate S arms-up with PC 146 yellow-ringed, and the comparable 94S #194, each with a separate legend) and sample 69 (before/after of PC 146 → SNES 35 on #193, #194 and goalie #418) and sample 70 (SNES 35 is the arm base; stripe zones 40/41/42; `scripts/arm_zone_35_image.py`) and sample 71 (lighter goalie mask in the SNES guide; `scripts/goalie_mask_image.py`) and sample 72 (goalie arms use SNES 35 / PC 157, same as players; `scripts/goalie_arm_35_image.py`) and sample 73 (goalie stripes vs waist, and SNES 45 outer yoke; `scripts/goalie_stripes_yoke_image.py`) and sample 74 (known original-art stray 45 pixels on 94S #236 socks; SNES 38/45 are yoke-only; `scripts/snes_38_45_elsewhere_image.py`) and samples 75–76 (the three guide palettes — Abdul's Genesis palette (fight PSD), 95 PC guide palette backported to Genesis, 94S guide palette — on 94G, 93G, 94S and 95 PC, player arms-up and goalie; `scripts/guide_palettes_grid_image.py`) and samples 77–78 (pixel grids of the two stacked sample-75 cells in the 95 PC guide column: 94S #194 and 95 PC #193, as-is beside numbered indices; `scripts/gpcguide_player_grids_image.py`) and sample 79 (before/after of PC 148→SNES 41, 151→42, 154→40 on player #193 and goalie #418 under the 94S guide, with 94S #194 as reference; `scripts/arm_stripe_mediums_image.py`); `scripts/anim_name_conflicts.py` writes `docs/anim_name_conflicts.csv` / `anim_name_conflicts_usage.csv` and draws samples 56–58 (animation names that differ between approved links, with a proposed canonical name; report only); `scripts/goalie_pixel_grid_image.py` draws samples 53–55 (per-pixel grids of 94S #546 / #534 and 95 PC #418, with the index inside every cell); `scripts/pc95_eyes_frame64_image.py` draws sample 47 (frame 64 eyes are index 0 / black in the game) |
| `scripts/build_snes_guide.py` | `palettes/snes94_guide.json` in the style of Abdul's Genesis guide. SNES indices **0, 2, 7, 14, 15 are locked** (transparent, black, skin, stick, shadow: same colour in all 56 team palettes; `setplayercolors.asm` SetTeamColors). Other indices take their colour from `abdul_genesis_fight_psd.json` via `zone_map.json`, with light/medium/dark of the same part as brightness steps of one hue. 33 skate blade, 36 pants and 34 skate / stick tape (still the locked black; label only) are confirmed, as are 38 inner yoke, 45 outer yoke, and 40/41/42 arm, waist, pant and sock stripes (t1676u, t1677u, t1679u: bottom sock is 42). 35 and 43 are distinct brightnesses of the jersey blue. The old unique-per-index palette is not kept in the picker. `scripts/snes_guide_image.py` draws samples 33 and 37. `scripts/snes_index_overlay.py` draws sample 39 (stripe roles on celebrate S) and sample 40 (pants / skate 33, 34 and 36 on frames 194 and 54) |
| `scripts/build_colour_zone_map.py` | Builds or migrates `data/colour_zone_map.json` (version 2): each 95 PC zone -> one 94 Genesis zone and one 94 SNES zone, plus reverse_priority and editable names. Genesis prefills come from the inverted v1 map and `palettes/pc_to_genesis_map.json`; SNES prefills come from the converted v1 data only. Re-running keeps corrections. Does not write frames or tags |
| `scripts/build_palette_ports.py` | `palettes/zone_map.json` (94S ↔ 94G zone map from origin-aligned pixel overlap on 540 census-matched frames plus team-colour agreement; 95 PC ↔ 94G from `pc_to_genesis_map.json`) and `palettes/port_*.json`: Abdul's Genesis palette and the 95 PC guide on 94S, the 94S guide on 94G and 95 PC. Locked indices keep the target's game colour. Ambiguous census zones are listed and left unmapped, except role overrides from confirmed SNES roles: the 94S guide on 95 PC applies stripe (`stripe_role_map`), helmet 190/191 (`helmet_role_map`), pants 177/180 (`pants_role_map`) and socks base 181-183 (`socks_base_role_map`); the 95 PC guide on 94S maps SNES 33/36/37/40/42/45 (skate blade / pads, pants, socks, sock stripes, outer yoke) via `pc_to_snes_role_map`; Abdul -> 94S and gteam / gguide on 94S use `snes_from_genesis_role_map` for 33/36/40/45 (SNES 42 stays unmapped: colour C is the yoke). The 94S guide on 95 PC also paints PC 144/158/167 (Genesis 45, no unique SNES index) with SNES guide 45 (`genesis_45_pc_shade_map`). The 94S guide on 94G paints Genesis pants 35/36/37, ramp B dark 40 and jersey dark 45 as brightness steps of the confirmed part hue (census left those unmapped and the guide looked corrupted on Genesis sprites). Genesis has no unique sock-base or top/bottom waist-stripe index. `scripts/port_compare_image.py` draws sample 34; `scripts/pc95_shadow_helmet_image.py` draws sample 46 |
| `scripts/skeleton3d.py` | 3D skeleton per SPF pose from the part centroids over the eight facings and over time (SPA order), with bone lengths and part adjacency; raises / lowers `conf_parts`, flags outliers, applies only strict left/right swaps, adds suggestions, writes `data/skeleton3d.json` and `data/skeleton3d_poses.json`. Run after `genesis_stripes_ml.py`, before `subzones_eval.py` (order: `detect_subzones.py` → `genesis_stripes_ml.py` → `skeleton3d.py` → `subzones_eval.py`). `--compare` also runs the rotation-only and no-part-adjacency variants. Samples 94–96: `scripts/skeleton3d_pose_image.py`, `skeleton3d_fixes_image.py`, `skeleton3d_time_image.py`; sample 97: `scripts/skeleton_viewer_image.py`. See `docs/CONSISTENCY.md` |
| `scripts/model_old_export.py`, `fit_joints95.py`, `model_compare95.py`, `model_viewer_image.py` | Model viewer mesh (18 sprites, poses refit on joint centres) and sample 102 |
| `scripts/lr_resplit.py` | left/right overlap pass: re-splits touching or merged L/R gloves, skates, blades, arm / sock / pant stripes only when the 3D joints, SPF neighbours and part adjacency agree, else flags; writes `data/lr_resplit.json`. Run after `skeleton3d.py`. Sample 98: `scripts/lr_resplit_image.py` |
| `scripts/avg_dir_skeleton.py` | average (trimmed) vs per-direction skeleton per pose; classes ok / hand-drawn / maybe detection error; refunds part of the skeleton penalties on hand-drawn parts; writes `data/avgdir.json` and `data/skeleton_avgdir.json` (viewer). Run after `lr_resplit.py`. Sample 99: `scripts/avg_dir_image.py` |
| `scripts/consistency_audit.py` | read-only audit of SPF / SPA names, starts and frame lists: disassembly / decompilation vs native C port vs NHL9X Studio vs tagger (see `docs/CONSISTENCY.md`) |
| `scripts/am_check.py` | headless check of the 95 PC exclusive set and the Animation Map: transitivity (inferred with chain, unlink recomputes, undo/redo), SPA→SPF/frame and SPF→SPA suggestions, approve/dismiss, conflicts, synced previews, Help, Save/Ctrl+S (intercepted) and samples 29–31 |

### Old sub-zone rules (hidden experiment)

The region layers these write are hidden in the tool; use Colour Zones instead. For reference: commit your tag file, then run (or ask the agent to run) `subdivide.py` with a parent zone and a rule:

```
python scripts/subdivide.py --game 95PC --rule lr  --parent 160 --name shoulder_patch
python scripts/subdivide.py --game 95PC --rule top --parent 190,191,165,166,167 --name goalie_mask --frac 0.3 --class goalie
python scripts/subdivide.py --game 94G  --rule components --parent 34 --name black_part --min-px 3
```

- `lr`: the player's own left/right, from the frame's direction.
- `top`: parent pixels in the top part of the sprite.
- `components`: one sub-zone per connected piece.

The proposals come in as auto (dashed badges) with a confidence. Review them in the tool. New rules are added to
`subdivide.py` as functions.

### Adjacency check

```
python scripts/adjacency.py                       # rebuild data/adjacency_*.json after retagging classes (writes 4- and 8-neighbour tables)
python scripts/validate_adjacency.py --game 94G --class player my_sprite.png --overlay out/
python scripts/validate_adjacency.py --game 95PC --frames 352-400 --min 3
python scripts/validate_adjacency.py --game 94G --class player --mode 8 my_sprite.png   # 8-neighbour; default --mode 4 is unchanged
```

PNG input holds raw palette values (mode P or L). For 94G, both 32-47 and 0-15 (line 2) work. `--min N` flags
pairs seen fewer than N times in the game's own frames (default 1 = never seen).

### Stick parts
`stick_shaft`, `stick_blade` (and `stick_tape` where the game has it) replace the single `stick` sub-zone, and the Skeleton viewer shows the chain hand - shaft - blade. Measured sizes and method: `docs/CONSISTENCY.md`, `data/stick_measurements.json`, sample `samples/100_stick_parts.png`. Stick joints are knob, heel and tip (`samples/101_stick_points.png`): visible points sit on stick-capable pixels; a point hidden by the body may be inferred along the visible stick line (hollow marker). Rebuild with `scripts/stick_parts.py` then the pipeline.
