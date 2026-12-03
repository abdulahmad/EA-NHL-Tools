# GEO-52: 94 SNES-exclusive animations in 95 PC style, in all 8 facings

Renders the 94 SNES celebrations and SNES-only board/bench checks in 95 PC zone colours, laid out the way the game plays them: one row per facing, one column per distinct frame of that facing's list. Built on EA-NHL-Tools `origin/main` `94aec457`. Nothing here is pushed.

Source pixels (the SNES frames, the 28 Nov SNES→PC conversions, and the 95 PC game frames) and Abdul's tags are only read. Derived 95 PC index arrays with crests live in `out/pc_idx_crest/`.

## Scope

Nine animations, taken from `NHL94SNES` `origin/main` (`1ebe0330`) `src/data/frames94s.asm`:

| SPA | Why it is in |
|---|---|
| SPAcelebrate, SPApump2 | Goal celebration (`assscore.asm` 77–84). `pfalock` is set, so the facing stays put until the list ends (`updateplayers.asm` 379–381, `doinput.asm` 72–73, `updateanim.asm` 74–77). |
| SPAstanley | Stanley Cup (`assstanley.asm` 19–20, 31–37). One cup-hold frame per facing. The cup overlay (`SPFcupover`) is a separate sprite and is not drawn here. |
| SPAboardfront / back / right / left, SPAbenchcheckr / l | Locked the same way in `FallDown.asm` (139, 388). |

**Dropped, at Abdul's request:** SPApump and SPAunused1–3. No routine ever starts those animations, so their exclusive odd frames never appear in play.

**Also left out:** animations Abdul already linked to 95 PC (crosscheck, the new goalie saves, onetimer, gwall). Under the links-are-final rule, 95 PC already has them.

## Direction lock (so lists are not mixed)

`updateanim.asm` 46–52 re-reads `facedir` every frame and picks that facing's list at the current step. If the player turned mid-animation, frames from two facings would be mixed. The celebrations and board/bench checks prevent that by writing `pfalock` when the animation starts, which skips skating (`doplayeracc`, the only routine that turns a skater) until `updateanim` clears the lock at the end of the list.

SPApump2 is eight different celebrations, not one move seen from eight angles (`frames94s.asm` 696–713): the number of pump2 frames, the order and the timing all change by facing, and NW starts with `SPFpump+14`. Each row is its own sequence.

**Board and bench checks only have four drawn facings.** The table pairs them (N/NE, E/SE, S/SW, W/NW) and reuses one list for each pair (`frames94s.asm` 715–755). Abdul asked to reuse those paired lists exactly, and not to invent new art for NE, SE, SW or NW. Grey rows on the sheets are the reused lists.

Right-handed players are shown with the opposite facing's list, flipped (`setplayer.asm` 299–310, `updateanim.asm` 35–44), except the bench checks, which start at SPAbenchcheckr and are not mirrored this way. The eight left-handed rows are therefore the complete set.

## Direction and crest rule

Abdul will tag 94S directions himself in the Sprite Tagger. Until then, the facing from the game table is a **provisional fallback**. A human direction or orientation tag in `Sprite-Tagger/data/94s.tags.json` overrides the fallback.

The resolver is `code/tags_resolve.py`. It reuses `is_human` and `AWAY_DIRS` from GEO-54's `Sprite-Tagger/scripts/tags_final.py` when that file is present (it is not on `origin/main` `94aec457`; this run imported `/workspace/geo54/Sprite-Tagger/scripts/tags_final.py`). Tag *values* are always read from this worktree's `94s.tags.json`, never from another worktree. If `tags_final.py` is missing, a short equivalent of `is_human()` is used. This should be unified on `tags_final.py` once that file lands on main.

Today `94s.tags.json` has **no human direction tags** (and no human orientation tags on these frames), so every one of the 312 cells uses the table fallback.

Crests follow the same rule as real 95 PC frames (measured on Abdul's 95 PC tags: N, NE and NW hold 0 crest pixels; E, SE, S, SW and W can show one):

- Converted frames facing **E, SE, S, SW or W** get a 5×4 chest crest (indices `192+16*row+col`) on jersey pixels, 1 px below the yoke. Implementation: `code/crest.py`, applied only to copies in `out/pc_idx_crest/`.
- Converted frames facing **N, NE or NW** stay crestless.
- When W and NW share a SNES list, the SNES drawing is reused, but the 95 PC crest follows the row: W gets a crest, NW does not.
- **Real 95 PC frames are never edited**, including away-facing cells that already have a crest.

### Real 95 PC crest cells that face away (left unchanged)

After dropping SPApump and the unused animations, **one** cell remains:

| SPA | Facing | SNES frame | 95 PC frame | Crest pixels |
|---|---|---|---|---|
| SPAboardback | NW | 308 | 299 | 4 |

(The earlier count of nine included SPApump N / PC 201 and several unused-animation cells, which are out of scope.)

### Crests that could not be placed

151 converted front/side cells received a crest (mean 15.9 pixels; a full logo is 20). **10 cells failed**, because the 28 Nov converter left too few jersey pixels (165–167) on the chest:

| Frames | Where | Why |
|---|---|---|
| S801 | SPApump2 E | Jersey pixels exist, but not in a chest window under the yoke (pose covers the chest). |
| S839 | SPAboardfront E and SE | Only 1 jersey pixel in the window (lying into the boards). |
| S847 | SPAboardfront W | Only 2 jersey pixels. |
| S905, S915 | bench checks E/SE and W | No jersey pixels in the conversion at all (torso likely mapped to another zone). |

These frames are shown as converted, without a crest. Log: `out/crest_log.csv`.

## Frame counts

**167 unique frames** across the nine animations (312 cells, because some frames appear in more than one SPA or in a paired facing):

| Source | Unique frames |
|---|---|
| SNES-only, converted (clear) | 82 |
| SNES redraw (a look-alike exists), converted | 56 |
| Real 95 PC frame (census match) | 28 |
| 94G twin, converted (#209) | 1 |

| SPA | Unique frames | Clear / redraw / real 95 PC / 94G |
|---|---|---|
| SPAcelebrate | 24 | 3 / 11 / 9 / 1 |
| SPApump2 | 56 | 16 / 28 / 12 / 0 |
| SPAstanley | 8 | 0 / 8 / 0 / 0 |
| SPAboardfront | 19 | 14 / 2 / 3 / 0 |
| SPAboardback | 20 | 13 / 3 / 4 / 0 |
| SPAboardright | 20 | 11 / 5 / 4 / 0 |
| SPAboardleft | 20 | 11 / 5 / 4 / 0 |
| SPAbenchcheckr | 13 | 11 / 2 / 0 / 0 |
| SPAbenchcheckl | 13 | 11 / 2 / 0 / 0 |

Lists: `out/frames_pc8.csv`, `out/playback_pc8.csv`, `out/direction_lock.json`.

### SNES #209

SNES #209 (`SPFpump+8`, the S-facing fist-pump start in SPAcelebrate) is pixel-identical to 94G #209 in the census and has no 95 PC match, so it was never in the SNES exclusive set. The 95 PC zones come from the existing final3j conversion (`g94_209_pcidx.npy`). `convert_93` (the no-joint zone step used for the other exclusives) was still running after ten minutes under a high box load, so it was not used. A crest was then placed the same way as the other S-facing converted frames (19 of 20 crest pixels). Files: `out/extra_pc_idx/s94_209_pc_idx.png`, `s94_209.json`.

### Please check: SNES #813 → 95 PC #1104

Census `frame_matches.json` pairs SNES #813 (a W-facing pump2 pose) with 95 PC #1104 at score **0.708, mirrored**. 95 PC #1104 is `SPFshotblock` / `PCSPA@10474` (a shot-block animation), not a celebration. The cell is shown as the real 95 PC frame and marked **?** in amber on the pump2 sheets. Please confirm whether that match should stand.

## Contact sheets

Each sheet has three versions, all ≤ 1000 px wide. The platform is in the banner. Sprites are centred in their columns.

| Sheet | Animations | Versions |
|---|---|---|
| `out/sheets/pc8_1_celebrate_stanley_{snes,abdul,bos}.png` | SPAcelebrate, SPAstanley | 94 SNES / Abdul's 95 PC palette / 95 PC Boston home |
| `out/sheets/pc8_2_pump2_{snes,abdul,bos}.png` | SPApump2 | same |
| `out/sheets/pc8_3_boardfront_{snes,abdul,bos}.png` | SPAboardfront | same |
| `out/sheets/pc8_4_boardback_{snes,abdul,bos}.png` | SPAboardback | same |
| `out/sheets/pc8_5_boardright_{snes,abdul,bos}.png` | SPAboardright | same |
| `out/sheets/pc8_6_boardleft_{snes,abdul,bos}.png` | SPAboardleft | same |
| `out/sheets/pc8_7_benchcheck_{snes,abdul,bos}.png` | SPAbenchcheckr, SPAbenchcheckl | same |

Captions: **C** = SNES-only converted, **A** = SNES redraw converted, **P** = real 95 PC (0-based), **G** = 94G twin converted, **S** = 94 SNES (from 1), **?** = flagged match.

Palettes: `abdul/act/abdul_palette_complete.act` and `Sprite-Tagger/palettes/teams_95pc.json` Boston home. The SNES original uses the SNES Boston home palette.

## How to rebuild

From `code/`, with the NHL94SNES clone at `/workspace/NHL94SNES` (read via `git show origin/main`):

```
python3 build_pc8.py
python3 apply_crests.py
python3 sheets_pc8.py
```

`conv209.py` is the convert_93 attempt for #209; the committed extra file is the final3j fallback described above.
