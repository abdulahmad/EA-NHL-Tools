# Sprite Tagger: design

## Goal

Know what every pixel of every player and goalie frame is: which way the frame faces, whether the player is upright
or lying down, and which part of the body a colour zone is on (left vs right shoulder patch, goalie mask vs helmet,
gloves). The tags are used both ways:

- **94G → 95 PC**: tag the Genesis frames so their zones can be expanded into the richer PC zones.
- **95 PC → Genesis** (backport): tag the PC frames so the backport knows each part, and check the result.

## Layered tag model

A tag file per game (`data/94g.tags.json`, `data/95pc.tags.json`) holds **layers**. Each layer is one question.

| kind | holds | examples |
|---|---|---|
| frame layer | one value per frame | class (player / goalie / exclude), direction (8 ways), orientation |
| region layer | pixel sets per frame, one per sub-zone | shoulder_patch_L / _R, goalie_mask, gloves |

Layers build on each other:

```
palette zones (zones/*.json: what each palette value means)
  └ class            player / goalie / exclude
      └ direction    N NE E SE S SW W NW (screen facing; table slot order 0-7)
          └ orientation   upright / face_down / face_up / in_between
              └ sub-zones   a zone split by body side or part: shoulder_patch_L/R, gloves_L/R, goalie_mask ...
```

- **Palette zones** are fixed per game. The Genesis file is new (line-2 values 33-47 plus the line-0/1 extras).
  The PC file is built from the existing PC zone list (NHL9XStudio zones plus the guessed rink-palette entries).
- **Sub-zones** refine a zone. Each one has a name, parent zone(s), a label and an overlay colour
  (`subzones` in the tag file). Pixels are stored as run-length `runs` on the frame. A pixel belongs to at most one
  sub-zone at a time.
- Every tag carries **where it came from** (`src`), a **confidence** (`conf`, 0-1), a reason (`why`) and whether a
  person **reviewed** it. When a person changes a value, the old auto value is kept under `auto`, so later we can
  measure how good each auto rule was.

## Auto-detection feeds review

```
animation tables + frame shapes ──► build_tags.py ──► auto tags (src, conf)
                                                        │
                    subdivide.py (rules) ──► auto region tags
                                                        │
                                 Sprite Tagger: filter, batch-select, retag / accept
                                                        │
                                               data/*.tags.json (git)
                                                        │
                re-run build_tags / subdivide: keeps every reviewed tag; learns from them
```

### Direction

Direction is the way the sprite **faces**, not the way the player moves (Abdul, 1 Dec 2026). N = slot 0 = up the
screen, then clockwise. This is what the tables hold: the game picks the table slot from `facedir(a3)`
(NHL94Genesis `src/engine/logic94.asm`, animation update `.ia`), mirrored to slot `(8-d)&7` when the player's sprite
is drawn flipped (attribute bit 3: right-handed). Frames are stored unflipped, so a table slot is the stored frame's
facing, also for skating backwards. Tags describe the stored (unflipped) frame; for a flipped player the facing
mirrors (E <-> W, NE <-> NW, SE <-> SW) and so do left and right.

1. **Animation tables.** 94G `frames94.asm` (66 SPA tables) and the 95 PC `SPAtab` (119 tables) list frames per
   direction slot 0-7. A frame listed in exactly one slot (and never in a table that shares one list between
   several slots) gets that direction, `src: table`, conf 0.95.
2. **Ambiguous.** Some tables reuse one list for several slots (turns, wall jumps, falls, injuries, the unnamed
   frames after 94G 658), or one frame shows up in different slots of different tables. These frames get
   `src: ambiguous` and the list of `candidates`.
3. **Shape model.** A random forest per class (player / goalie), trained on the table-tagged frames (and on every
   reviewed frame), scores all 8 directions from downscaled masks of the outline, skin, jersey, pants, trim and stick
   pixels. For ambiguous frames it picks the best candidate; frames in no table get its best guess (`src: model`).
   Cross-validated on the table frames it gets the exact direction 39-59% of the time and is within one step
   (45°) 74-89% of the time (`data/build_stats.json`). So its picks stay low-confidence and blue-badged until reviewed. As Abdul
   reviews frames, re-running `build_tags.py` trains on them too.
4. When the shape model strongly disagrees with a table direction, the conf drops to 0.7 and the tooltip says so.

### Orientation

- From animation names: 94G `SPAfallfwd` steps 3-4 = face_down, `SPAfallback` steps 3-4 = face_up, their first steps
  and the getting-up frame = in_between, `SPAflip` / `SPAflail` = in_between. 95 PC frames inherit these through the
  census 95 PC ↔ 94G frame match.
- Otherwise from the bounding box: tall = upright (0.6), wide = lying with front/back unknown (left untagged,
  candidates face_down / face_up), in between = in_between (0.3).

### Colour Zones (zone contents and pixel labels)

The first step after class / direction / orientation: say what is inside each palette zone, then label pixels.
Data is `data/<game>.zones.json` (format in the README), never the tag file, so Abdul's tags are not rewritten.
The model is per game and per palette index, so SNES and PC (many more zones) can use it later; v1 enables 94G and
93G only.

- **View**: one canvas for many sprites (viewport drawing, so 48x does not need a huge DOM). Each sprite is drawn
  at 1x into an offscreen canvas and scaled with smoothing off; cells share one box built from the sprites'
  origins (`data/origins_*.json`), so every sprite stands on its own 0,0.
- **Highlight**: chosen zones get a fixed colour each (yellow, cyan, pink, white, orange, blue); other pixels become
  dark grey, with a **Dim** slider (0–100%, in `localStorage`) controlling the strength. Label colours start with
  sky blue / white / orange so they stay apart from the first highlight (yellow). No red or green.
- **Labels**: a label is a sub-name of one zone (`"<index>/<sub id>"`). Pixels of other zones are refused, and a
  pixel has one label at most. Selection (rectangle, polygon, magic = 4-connected same index of a picked zone;
  replace / add / subtract) is kept per sprite and is not saved. Clicking a sub-name selects the pixels already
  assigned to it in the visible sprites. While a sub-name is active, those selection tools auto-apply to it
  (each action is one undo step); with none active they only select. The px count beside a sub-name is the
  active frame only; the game-wide total lives in the tooltip. Shared sub-names (`groups` in the v2 zones
  file) span several palette indices; labels are still stored per zone as `"<index>/<group id>"`. Magic with
  several zones picked flood-fills across all of them.
- **Suggested vs approved**: every label carries `state`. A later auto-suggest step (from the sub-names Abdul
  enters) writes `suggested` labels; the view shows them darker with a dot, lets him approve one, all in a
  sprite, or edit them (an edited label becomes `approved`). `czSuggest(frame, key, pixels)` in `cz.js` is the
  hook for that step.
- **Look**: the tokens, fonts and icon approach come from NHL9XStudio (`public/viewer.css`,
  `public/button-icons.js`). Icons are CSS masks keyed by `data-ico` (so code that rewrites a button's text keeps its
  icon); the fallback tooltip goes through `data-tip`, the tagger's instant tooltip. Header and toolbar icon buttons
  use Studio's stacked icon-over-label rule (icon on top, 18px, 56×46 min, 11px label) copied from `viewer.css`.
  Header, tag bar and Colour Zones toolbar are labelled groups (File, Edit, Views, Class, Direction, Actions, …)
  that wrap as wholes (`flex-wrap: nowrap` inside a group). Direction is a compact 3×3 compass (16px cells, 50px overall, in line with a stacked-button row) that does not break.
- **Header stays**: Colour Zones sits under the main header; Game, Show, Layer, Filter, Colours follow live because
  `render()` ends by refreshing the view when it is open. Sheet-only controls hide (`.sheetonly`).
- **Pick and hover**: `czPickZone()` is the single entry for a list click and a pixel click (Zone tool, or Ctrl+click
  with another tool). While hovering a sprite pixel, **C** / **Shift+C** pick or add that zone with any tool, and **S** activates the sub-name or shared group the pixel is labelled with (or a short hint if it has none); those keys are ignored in a text field. **Ctrl+S** / **Cmd+S** save in both views, even with focus in an input, and prevent the browser save dialog. The hovered zone and every picked zone get a heavy dotted outline around all their pixels
  (`czEdges`, `czDotOutline(..., 'heavy')`). With the Magic tool, hovering a picked-zone pixel also draws a lighter,
  distinct dotted outline around only the 4-connected block a click would select (`czFlood`, `czDotOutline(..., 'light')`).
  Both outlines use a dark under-stroke (colour-blind safe, no red or green).
- **Zone-only tools**: `czPixOK()` admits only pixels of the picked zones; every selection and paint path uses it, and
  picking prunes the selection.
- **Zone status** (`czStatus`): none / defined / suggested / labelled / approved, derived from the sub-names and
  labels and written into each zone entry (`czSyncStatus`). `request` is the hand-off marker for the auto-split step;
  **Approve zone** approves a zone's suggested labels everywhere. Next phase (not built): propagate labels within an
  animation from the nearest approved frame, a confidence score and a review queue sorted by it.
- Left / right in names is the player's body side, never the screen side, including for mirrored or flipped frames.
- **Undo** snapshots include the zones data, so one history covers tags and zones. **Save** writes each file only
  when its text changed.

### Sub-zones (old experiment, hidden)

The region layers below (shoulder_patch, gloves) are hidden in the tool since Colour Zones; their data stays in the
tag files untouched. Left and right are always the **player's own** left and right (confirmed by Abdul), on the stored frame.

`subdivide.py` turns a rule into auto region tags. v1 rules: `lr` (player's own left/right from the direction:
each connected piece of the zone is placed left or right of the torso along the player's right-hand vector),
`top` (top part of the sprite), `components` (each connected piece). 95 PC shoulder patches (index 160) are
proposed with `lr`. Abdul can paint new sub-zones by hand in the tool, commit, and ask for a rule that copies the
pattern to the other frames.

### Colours

The Colours menu, in order: *Abdul's Genesis palette (fight PSD)* (modal RGB of each Genesis index in
`NHL-exclusive-sprites-PC-colors/abdul/abdul_expanded.psd`, the fight-sprite PSD; see
`palettes/abdul_genesis_fight_psd.json`); *Zone-view colours (unique per index)* (the old `tools/zones.py` /
pal3.py colours, previously mislabelled "Genesis guide palette"; default for 94G frames — Abdul's fight-PSD
palette is unique on every line-2 zone 33–47, but it has no colours for the rare line-1 extras 17, 18, 19, 22,
23, 25); *95 PC guide palette backported to Genesis* (the unique 95 PC guide palette mapped onto Genesis
indices, from `unique_pc_to_genesis_palette.csv` produced by `palette_backport.py`; see
`palettes/unique_pc_to_genesis.json`; pants medium and pants light share (252,0,252) in that file); *Body-part
groups* (no red or green); Abdul's 95 PC guide palette (ACT), which is the default for 95 PC frames; a team's
94G jersey palette (read from the ROM the way the native C port's `rosters_read` does; home = CRAM line 2,
away = line 3); and a team's 95 PC jersey palette (HOMEPALS / AWAYPALS from the 95 PC game files; the 94 C
port has no PC palettes). 95 PC frames can be shown in any of the Genesis palettes through the backport's
PC zone -> Genesis zone map (`palettes/pc_to_genesis_map.json`). 94S frames can be shown in a 94G team
(or Genesis zone-view) palette through `palettes/zone_map.json` (`snes_to_genesis`) where the map is unique;
unmapped SNES zones keep their zone-view colours. 94G / 93G frames cannot be shown in PC palettes
(one Genesis zone stands for several PC zones). The Animation Map Palette control stays in sync with this
Colours menu, so a team jersey applies to every preview (ported per system the same way). Non-player objects (puck, Stanley Cup, broken glass, siren, net, arrows, pads, replay, refs, ice chips) always use the game ice / rink palette (`palettes/object_palettes.json`) in every mode; player uniform indices still follow the chosen guide or team palette. On 95 PC, player-sprite shadow indices 82 and 88 display slot 99, (64, 160, 224), matching the HOMEPALS map and Studio's rinkpalShadowfixed.act. Stock colours that never change per team (94G/93G 33/34/38/39/46/47, 94S 34/39/46/47, 95 PC skin/eyes/stick 128-143 from createjerseyShadowfixed, 140 eyes = (96, 56, 28)) are re-applied in every palette mode from palettes/locked_stock.json. The 94S-guide port to PC maps helmet medium / dark (190 / 191) to SNES guide 43 / 45, pants base 177 / 180 to SNES 36, and sock base 181-183 to SNES 37. The 95 PC guide port to 94S maps SNES 36 / 37 / 40 / 42 to the PC pants, sock-base and sock-stripe colours. Shoulder-patch overlays on 95 PC are violet (left) and cyan
(right), chosen for luminance and hue contrast against the guide palette's yellow patch and helmet, and to
avoid red next to the green yoke. 94S frames default to the *94S guide palette* (`palettes/snes94_guide.json`), built in the style of Abdul's Genesis guide: locked SNES colours (0, 2, 7, 14, 15) are kept, and every other index takes a colour from `abdul_genesis_fight_psd.json` — one hue per part, light/medium/dark as brightness steps. 33 skate blade, 36 pants and 34 skate / stick tape (still the locked black; label only) are confirmed, as are 38 inner yoke, 45 outer yoke, and 40/41/42 stripes (top / middle / bottom arm and waist, top / bottom sock, plus side-pant front and rear) are confirmed roles (t1676u, t1677u, t1679u); 35 and 43 are distinct brightnesses of the jersey blue. The earlier unique-per-index palette is not in the picker. The 94S guide, Abdul's Genesis palette, and the 95 PC guide backport apply to every set through `palettes/port_*.json`. On 95 PC the SNES stripe roles map onto Studio zones arm stripe 1/2/3, waist 1/2/3, socks stripe 1 (40) / 2 (42) and pants stripe 2/1 (front/rear). Genesis has no unique top or bottom waist-stripe index: the one Genesis waist band is ramp B, which is PC waist 2; PC waist 1 is jersey and waist 3 is pants.

### Class

Class (player, goalie, exclude) can be set from the toolbar — **Set class on selected: Player / Goalie / Excluded** —
and from the same buttons in the single-frame zoom view. Multi-select works. A change is stored as
`{value, src: "human", conf: 1, reviewed: true}` (the previous auto value is kept under `auto`). The white reviewed
badge is the same as for direction. `build_tags.py` and `build_exclusives.py` never overwrite a tag with
`src` human or `reviewed` true, so a later rebuild keeps Abdul's class choices. **Show Excluded** defaults to off for every set (a later choice can be remembered in localStorage).
Setting a frame to Excluded does not auto-tick that checkbox; while Excluded is hidden the frame is
dropped from the grid and from the selection.

A Questionable flag on direction is stored as a separate field on the frame, `dir_questionable: true`.
It does not change the direction value or reviewed state. Older tag files without the field are treated
as not questionable. Rebuilds copy the field through. The gold `?  dir` badge and the Filter option
*Direction: questionable* list them. The toggle is on the toolbar, zoom view, and animation sidebar,
and works on a multi-selection.

Undo / Redo keep a per-session history of every tag edit (class, direction, questionable, accept, clear,
paint, bulk as one step). Ctrl+Z / Ctrl+Y / Ctrl+Shift+Z. Dirty state is measured against the last Save,
so undo after save is still possible.

### Animation sidebar

The right-hand sidebar (collapsible) shows, for the clicked frame, every SPA (animation script) and SPF
(named frame-list group) it belongs to, the directions it appears in, and a playable preview. Playback
uses the current Colours palette and real frame timings from the animation tables
(`scripts/build_anims.py` exports `data/anims_*.json` from the existing parsers; no ROM or audio).
Direction controls cover the eight table slots (N through NW). The default direction is one the clicked
frame belongs to. The compass rose draws those directions as solid filled wedges and the others as
hatched / hollow wedges, with text labels (high contrast; no red next to green). The animation list
marks entries that include the frame. If a set has no exported anim data, the sidebar says so.
Exclusive sets only contain some frames: a sequence step whose pixels are not in this set is shown as
a placeholder. The preview box is a fixed size for one animation and direction: each present frame is
placed on a shared sprite origin (0,0), and the box is the union of those placed extents. That origin
is the sprite's own frame origin, not the puck/stick GetHot hotspot — piece `xpos`/`ypos` for 94G and
93G, SNES piece x,y / opaque bbox for 94S, SPIT bytes 8 and 10 (`xOffset`,`yOffset`) for 95 PC
(`scripts/build_origins.py` writes `data/origins_*.json`). The canvas internal size stays that box
during playback. The CSS size uses an integer scale computed once for that animation, direction, and panel width (the preview container height does not change from frame to frame). The status line is a single fixed-height row (ellipsis, tabular numbers). If the clicked frame is not in any SPA table, the preview shows that frame statically and does not fall back to another animation (the first table, e.g. SPAgready, used to start by mistake). A short use-note is shown when the frame sits in a labelled SPF range but is unused by any SPA or engine routine (94G 714–737 in the SPFslambot label range). Playback starts when a frame that belongs to an SPA is clicked, or an
animation or direction is selected (Pause remains). The sidebar's left edge can be dragged to resize
it (min 220 px, max 720 px or about 55% of the window); the width is stored in
`localStorage` (`sprite-tagger-side-w`).

### 93G and 94S exclusives

The Game menu also has **93G exclusives** and **94S exclusives**: only frames that do not exist in 94G, taken from
the platform census (`exclusive` or `G94_class = none`; 93G also includes the fight/blood range 353–376, which
94G blanked). Frames are numbered from 1. Pixels come from the decoded frame cache used by `build_tags.py` (from
the 93G / 94S disassemblies). 93G reuses the Genesis line-2 zones; 94S uses `zones/snes94.json` (same 33–47
meanings, plus other indices seen in exclusive frames). Direction is filled from the game's animation tables
where a frame appears. Palette options are the Genesis ones (zone-view, Abdul's fight-PSD palette, backported
95 PC guide, body-part groups, 94G team jerseys). 95 PC palettes are disabled (no 93/94S → PC map).

### 95 PC exclusives

The 95 PC set is filtered, not rebuilt: `data/95pc.exclusives.json` (`nhl-sprite-frame-subset` v1) lists the 399
frames with no 94G equivalent (census `G94_class = none`, not named by any 94G frame as its PC match, not empty).
`app.js` loads it as `S.only`; the sheet, counts and status use only those frames, while `S.tags` (all 1134 frames)
is saved unchanged.

### Animation Map

`am.js`. Model: nodes `<game>|<kind>|<id>` (kind spa / spf / frame); `data/anim_map.json` stores only explicit
edges (`approved` or `rejected`). The left-hand source (list, Source dropdown, SPA / SPF / Loose frames) defaults
to the header Game menu; filtered options such as “95 PC exclusives” map to that base game. The other three
games are the comparison columns (94G included). Links stay transitive and are stored the same way from every
game's point of view. On every edit the view recomputes:

1. **Classes**: union-find over approved edges, per kind. A pair in one class with no direct edge is *inferred*; its
   chain is a BFS path over the edges. Unlink removes the edge and recomputes, so the class may split.
2. **Suggestions** (never stored): for every same-class SPA pair across games, each shared direction's unique
   frame sequences are aligned (1:1 if equal length, else proportional) → frame suggestions, and the SPF groups
   of the aligned frames → SPF suggestions. Linked frames → SPF suggestions. For SPF classes, two SPAs whose
   groups link with ratio ≥ 0.5 both ways → SPA suggestion (`all` at 1/1). Pairs already linked or rejected are
   skipped.
3. **Conflicts**: a class with two members of one game; a suggestion whose other side's class already has a
   member of its game; one node suggested to two nodes of one game (SPF ranges only when they overlap).

Unnamed groups: per SPA, maximal runs of consecutive frames not in a named SPF (merged where SPAs overlap) become
`#start-end` groups; frames in no SPA and no SPF become `no SPA` ranges. 95 PC: none (its 47 named groups from NHL9XStudio `data/frames95pc.asm` cover frames 0–1133); 94G: one (838–845). `scripts/build_anims.py 95PC` reads the SPF names and ranges (Studio symbols are 1-based, so start = symbol − 1) and the SPA names, matched to SPAtab by order and kept only when every direction's frame list agrees (118 of 119; PCSPA@10738 ≠ Studio SPArefhistick, see the consistency audit).
Candidates are ranked by census frame matches (`data/frame_matches.json`) plus name similarity. Picking an item in a column's Other … menu shows and plays it as a Picked preview card with a Link button, at SPA, SPF and Loose levels. Previews reuse
the sidebar player's origin-anchored union box and tick timing; one clock (`AM.clock`) drives every card. Each preview shows its step count; multi-step animations also get a timing-aware loop bar with notches at each step boundary, following Pause, Step, Restart and Speed. If the status shows unsaved work (tags, Colour Zones, the Animation Map or the Colour map), Back to sheet, switching views, changing game, and closing or reloading the page ask first: an in-app dialog with Save, Don't save and Cancel, or the browser's leave prompt on close/reload.
93G uses all 93G frames (`frames/93g.anim.frames.json`); "93S" in Abdul's request means this set.

### Colour map

`cm.js`. Four views of the same version-2 `data/colour_zone_map.json` (`pc_to_genesis`, `pc_to_snes`, `reverse_priority`, `names`): 95 PC → 94 Genesis, 95 PC → 94 SNES, and the two reverse views used to pick which PC zone a console zone recolours to and to rename either side. The header is one compact line. Palettes sit in a resizable left pane. Sprites fill the main area, origin-aligned, with shared zoom and pan and a Fit control. Frame picking is by SPA, direction and step; the other panel follows a linked pair (Animation Map approved SPA alignment, then census). Console rows list their PC zones as editable chips (hover previews, click focuses, × removes, priority) that write the same `pc_to_*` / `reverse_priority` data as the PC rows. A compact target-zone list under the rows (and a click on the target sprite) adds or assigns a zone to the selected row; the source sprite still selects its row. Mapping edits, including renames, go on a colour-map undo stack wired to the toolbar Undo/Redo buttons and Ctrl+Z / Ctrl+Y. Outline edges are cached per decoded frame object, not by frame size. Hover is a thin dotted outline; selection is a heavy solid double stroke plus a row highlight (thickness and pattern, colour-blind safe). Dimming still uses Colour Zones `dimTo` / `CZ_HL` mix. **Outline all zones** is off by default. Ported palettes recompute from the live map. Defaults: 95 PC guide and Abdul's Genesis fight-PSD palette; zone-view / debug index colours are excluded. Save writes only the map file. Frame pixels and tags are never changed. Unsaved work is included in the same leave prompt as tags, Colour Zones and the Animation Map.


### Adjacency rules

`adjacency.py` counts, over all player frames and all goalie frames of a game, which palette values touch which
(transparent included). It writes a 4-neighbour table (`pairs`: up, down, left, right) and an 8-neighbour table
(`pairs8`: those four plus the diagonals). `validate_adjacency.py` flags pixels in a new or backported sprite whose
neighbour pairs never (or rarely, `--min`) appear in the real frames. `--mode 4` (the default) uses `pairs`;
`--mode 8` uses `pairs8`. Existing invocations with no `--mode` stay on 4-neighbour. The tool shows a compact
matrix (Genesis / SNES line-2 zones) with 3–5 letter short forms (T, BLD, BLK, PNTD, …) for column and row
labels, a legend (short form = index + full name + swatch), and in each cell the contact count plus that
count as a percent of the row zone's total neighbour contacts (rows sum to 100%). A toggle switches 4- and
8-neighbour (default 4). For 95 PC (many palette values) it still shows a per-zone neighbour list, also with
count, row %, and the same toggle. Later: per-direction and per-sub-zone adjacency (e.g. what may touch the
left glove when facing E).

## Roadmap

1. **Direction** (v1: auto + review).
2. **Orientation** (v1: auto guess + review).
3. **Colour Zones** (v1, Genesis): name what is inside each zone, label pixels per sprite. Next: auto-suggest labels
   from the sub-names (left/right halves, stick blade vs shaft, eyes, armbands), Abdul approves or corrects them;
   then SNES and PC. The old shoulder-patch region layer is hidden.
4. **Gloves** L/R (black zone on Genesis; glove indices on PC). Planned layer.
5. **Zone subdivision** everywhere: goalie mask vs helmet, pads, blocker, numbers, stripes per limb.
   Batch apply in the tool (paint on one frame, copy to its neighbours in the same animation).
6. **Zone definitions**: Genesis done; 94S uses `zones/snes94.json` (line 2 plus extras); Genesis 93/95 can reuse the 94G file.
7. **Use**: drive 94G → PC zone expansion and PC → Genesis backport per sub-zone; validate backports with adjacency
   rules per class, direction and sub-zone.
8. **Animation Map** (v1: SPA / SPF / frame links across 93G, 94G, 94S, 95 PC, transitive, with suggestions). Next:
   bulk-approve a pair's suggestions, use frame links to carry direction tags and colour-zone labels across games.

## v1 limits / stubs

- Colour Zones: no auto-suggest yet (the `suggested` state and approve buttons are ready for it); no copy of
  labels between frames of one animation yet; a sub-name belongs to one palette index (a part that spans several
  shades needs the sub-name on each index); SNES and PC not enabled.
- Gloves layer is declared but not built.
- 95 PC class (player / goalie / exclude) comes from the census and is noisy for PC-only frames. Check it with the
  class layer.
