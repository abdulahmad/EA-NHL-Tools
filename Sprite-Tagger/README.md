# Sprite Tagger (v1)

A local tool for tagging NHL player and goalie sprite frames: which way each frame faces, its orientation, and
sub-zones of a colour zone (for example the left and right shoulder patch). Tags start as automatic guesses, you
review and correct them in the browser, and the result is a JSON file you commit with git.

Games: **94G** (Genesis, frames numbered from 1), **95 PC** (frames numbered from 0), **93G exclusives** and **94S exclusives** (only frames that do not exist in 94G; both numbered from 1).

![94G frames facing up](samples/01_94g_direction_N.png)

## Open it

1. You need Python 3 (nothing else to install).
2. Windows: double-click **`serve.cmd`**. Other systems: `python serve.py`.
3. The browser opens http://127.0.0.1:8765/. Leave the window running while you tag.
4. **Save** (or Ctrl+S) writes `data/94g.tags.json` / `data/95pc.tags.json` / `data/93g.tags.json` / `data/94s.tags.json` in place. Then commit them with git.

Without the server (opening `index.html` directly) the page cannot read its files. Use **Open files** and pick the
tag file, the frames file and the zones file. Save then asks where to write (Chrome/Edge) or downloads the file.

## Using it

| what | how |
|---|---|
| choose what to review | **Layer**: class, direction, orientation, shoulder_patch (95 PC) |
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
| sprite size | **Size** slider or Ctrl+mouse wheel; scroll to pan |
| colours | **Colours**: 95 PC frames default to *95 PC guide palette*; 94G / 93G / 94S default to *Zone-view colours (unique per index)*. Also *Abdul's Genesis palette (fight PSD)*, *95 PC guide palette backported to Genesis*, *Body-part groups* (no red or green), *Team jersey, 94G (C port)* or *Team jersey, 95 PC* (95 PC frames only) |
| adjacency | **Adjacency**: which zones touch which, over the whole sheet. Column and row labels are short forms (for example T, BLD, BLK, PNTD) with a legend (short form = index + full name + swatch). Each cell is the contact count and that count as a percent of the row zone's total neighbour contacts (each row sums to 100%). Toggle 4-neighbour (up/down/left/right, default) or 8-neighbour (includes diagonals) |

**Direction** is the way the sprite faces (not the way it moves): N = up the screen, then clockwise. **Left/right**
is the player's own. Both describe the frame as stored (unflipped); right-handed players are drawn mirrored in game.

Badges under each sprite: dashed = automatic, **blue dashed with ?** = ambiguous or low confidence, **white ✔** = reviewed, **gold ?  dir** = direction flagged questionable (value unchanged).
Hover a sprite for its details at once (source animation tables, candidates, shape-model scores).

### Sub-zones (painting)

In the single-frame view, the right panel lists the sub-zones. **+ New** makes one: a name and the parent palette
zone(s) it refines (for example `goalie_mask` from the helmet and jersey zones). Pick a sub-zone, then:

- **Brush** (size 1-3) paints pixels; only pixels of the parent zone(s) change.
- **Fill** takes the connected area of one palette value.
- **Erase** removes pixels from the sub-zone.
- **Dim other zones** greys every pixel outside the parent zone so the zone stands out.

A pixel belongs to one sub-zone at a time. Painted regions are saved as reviewed. The 95 PC shoulder-patch overlays are violet (player's left) and cyan (player's right): they stay distinct from the guide palette's yellow patch and helmet, and from the green yoke (no red next to green).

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
- A **region tag** (sub-zone) lists the pixels as `runs`: `[start, length]` pairs over row-major pixel order
  (`index = y * width + x` in the frame from `frames/*.frames.json`).
- `value: null` = not tagged.
- Frames file: `frames[n] = {w, h, b64}`; `b64` is the frame's palette values, one byte per pixel, row-major.
  Transparent is 0 on 94G and 255 on 95 PC.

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
| `scripts/subdivide.py` | proposes sub-zones of a zone and writes them as auto region tags (below) |
| `scripts/adjacency.py` | counts which palette values touch which, 4-neighbour (`pairs`) and 8-neighbour (`pairs8`, includes diagonals), per game and class |
| `scripts/validate_adjacency.py` | flags pixels whose neighbours break the observed rules, e.g. in backported sprites. `--mode 4` (default) or `--mode 8` |
| `scripts/screenshots.py` | headless check of the tool and the sample screenshots |

### Asking for a new sub-zone rule

Commit your tag file, then run (or ask the agent to run) `subdivide.py` with a parent zone and a rule:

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
