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
4. **Save** (or Ctrl+S) writes `data/94g.tags.json` / `data/95pc.tags.json` / `data/93g.tags.json` / `data/94s.tags.json` in place, and the Colour Zones names and labels to `data/94g.zones.json` / `data/93g.zones.json`. Then commit them with git.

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
| colours | **Colours**: 95 PC frames default to *95 PC guide palette*; 94G / 93G / 94S default to *Zone-view colours (unique per index)*. Also *Abdul's Genesis palette (fight PSD)*, *95 PC guide palette backported to Genesis*, *Body-part groups* (no red or green), *Team jersey, 94G (C port)* or *Team jersey, 95 PC* (95 PC frames only) |
| adjacency | **Adjacency**: which zones touch which, over the whole sheet. Column and row labels are short forms (for example T, BLD, BLK, PNTD) with a legend (short form = index + full name + swatch). Each cell is the contact count and that count as a percent of the row zone's total neighbour contacts (each row sums to 100%). Toggle 4-neighbour (up/down/left/right, default) or 8-neighbour (includes diagonals) |

**Direction** is the way the sprite faces (not the way it moves): N = up the screen, then clockwise. **Left/right**
is the player's own. Both describe the frame as stored (unflipped); right-handed players are drawn mirrored in game.

Badges under each sprite: dashed = automatic, **blue dashed with ?** = ambiguous or low confidence, **white ✔** = reviewed, **gold ?  dir** = direction flagged questionable (value unchanged).
Hover a sprite for its details at once (source animation tables, candidates, shape-model scores).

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
| zoom | 1x to 48x, crisp pixels. Pinch or Ctrl+wheel (around the cursor; small trackpad pinches step smoothly through integer zoom), **−** / **+**, the zoom list, Ctrl+= / Ctrl+-; **Fit** (Ctrl+0) fits the columns (a single sprite is fitted to the height too). A pixel grid shows from 12x |
| pan | Scroll or two-finger drag (including sideways), the **Hand** tool (H), hold Space and drag, or drag with the middle button |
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

## Files

```
Sprite-Tagger/
  index.html app.js app.css   the tool (no build step)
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
  frames/*.frames.json        pixel values of every frame (read-only input for the tool)
  zones/genesis94.json        what every Genesis sprite palette value means
  zones/pc95.json             what every 95 PC sprite palette index means
  zones/snes94.json           94S zones (Genesis-style line 2 plus other indices)
  palettes/teams_94g.json     28 teams x home/away, 16 colours (Genesis words too), as the C port reads them
  palettes/teams_95pc.json    28 teams x home/away, 256 colours per 95 PC sprite index
  palettes/pc_to_genesis_map.json   95 PC index -> 94G value (the backport's zone map)
  palettes/abdul_genesis_fight_psd.json  Abdul's Genesis palette, extracted from abdul_expanded.psd
  palettes/unique_pc_to_genesis.json    unique 95 PC guide palette backported to Genesis indices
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
| `scripts/screenshots.py` | headless check of the tool and the sample screenshots |
| `scripts/cz_check.py` | headless check of the Colour Zones tools, data and sample 23 (saves are intercepted; nothing on disk changes) |
| `scripts/cz_ui_check.py` | headless check of the Colour Zones header, frame changing, hover outline, zone picking, zone-only tools, status / request, the NHL9XStudio look (including stacked icon-over-label buttons) and samples 24–28 |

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
