# Generated voice clips: what was made and how

These are the files that go with the lists in `../missing/`. They are the **text, tools and checks** for three new, original
voices. **No audio is in this folder** (see "Audio" below), and nothing here comes from the games' audio or script.

| Role (voice name) | Voice | Clips made | List rows |
| --- | --- | --- | --- |
| 95 PC rink announcer ("Walt Kerrigan") | Kokoro-82M blend: 60% `am_fenrir`, 40% `am_adam`, 11025 Hz | 45 | 45 |
| 95 PC highlights host ("Dale Whitmore") | Kokoro blend: 70% `am_eric`, 30% `am_fenrir`, 11025 Hz | 75 | 75 |
| Sega CD scouting host ("Grant Ellery"): welcomes | Kokoro blend: 60% `am_eric`, 40% `am_adam`, 16276 Hz | 44 | 44 |
| Sega CD scouting host: team write-ups | same | 108 | 108 |
| Sega CD scouting host: player write-ups | same | 1,212 | 1,212 |
| Sega CD scouting host: modern players that had no clip (added later, see below) | same | 175 | 215 (32 reuse a clip, 8 share one) |

Every row of the four lists has a clip (1,484 of 1,484). The 12 Olympic coaches are in
`../missing/ron_barr_segacd_coaches_optional.csv` and are not recorded (see `not_rendered.csv`). The voices are original
blends of stock voices, not clones of anyone, and no clip says the original announcers' names.

## Files

| Path | What it is |
| --- | --- |
| `clips.csv` | Every clip: name, role, the words said (all 1,364 scouting texts included), length in seconds, file name, speech-recognition match |
| `style-rink-announcer.md`, `style-highlights-host.md`, `style-scouting-host.md` | The style sheets, one per role |
| `paragraphs.json` | Each write-up with the facts and source URLs it was built from |
| `manual_paragraphs.json` | The 5 players with no NHL record, written by hand from public pages, with the sources |
| `not_rendered.csv` | Rows with no clip, and why |
| `checks/` | Fact checks, speech-recognition read-backs, tip distribution (JSON, CSV, text) |
| `tools/` | The scripts: `voice.py` (voices and sound), `make_short.py`, `make_paras.py`, `write_paras.py`, `finalize.py`, the checks |

File names: a clip `1993-94/BOSC_TD.PCM` is stored as `1993-94_BOSC_TD.wav` (slash to underscore, `.PCM` dropped); `.TEA`-type
clips keep the dot as an underscore (`SEA.TEA` is `SEA_TEA.wav`). Each role has `master/<name>.wav` (44100 Hz, 16-bit mono,
with the role's room) and `game/<name>.wav` (16-bit mono at 11025 or 16276 Hz, level-matched, band-limited, not packed: the mod's
tools pack it). Each scouting clip also has a `text/<name>.txt` beside the audio (the words, wrapped at 60 characters);
those files sit with the audio on the box and are not committed: `clips.csv` has the same words.

## Audio

The WAVs are on the machine that made them, not here. The Sega CD set alone is about 680 MB of game-format files, too big
for a source repository, so none of the audio is committed. Nothing derived from the games' own audio is committed either: no
reference WAVs, no splice test files, and no transcripts of the games' scripts.

## The modern players added later

The port plays a scouting clip by the player's name, and about a third of the first-line players shown in the 2025-26 Opening Night,
2025-26 Trade Deadline and Current matchups had no clip (the first lists had six players a team). The 215 rows
(`missing_modern_players_input.csv`, from the port's coverage report) were checked first: none of them has a clip that fails to match on
spelling, accents, hyphens or "Jr." (no clip of the same set and team has the same name or a near one), so they were all written fresh.

- `missing_modern_players.csv`: every row with its clip name (`OPE/<TEAM>X<n>.PCM`, `DEA/...`, `CUR/...`), and how it got its audio:
  `new` (175 clips rendered), `same text as` (8 rows: the player is in both 2025-26 sets with the same "last season", so the Trade Deadline row
  uses the Opening Night file) or `reuse of` (32 rows: the same player already had a clip in the other 2025-26 set, with the same facts and no
  teammate named that is not on the new row's team, so that file is used).
- `missing_modern_paragraphs.json`: each text with the facts it was built from and its source URLs (the NHL.com player page and stats
  service of the player, and his NHL.com player page). Written by the same writer as the rest (`tools/write_missing.py` calls `write_paras.py`),
  with the same shape rules and the same tip choice (balanced against the tips already used). A junior or college season split between
  two clubs of one league is summed (the NHL page lists each club's part).
- Checks (`checks/`): `verify_nhl_missing.json` (the text against the NHL.com stats service it was built from, so not an independent check: 0 mismatches in 175), `verify_hr_missing*.json`
  (hockey-reference.com: 166 match, 1 player not found there, 8 junior/college players with no NHL games not covered; 0 mismatches),
  `verify_bio_missing.json` (NHL Records draft table and the stats service's bios table: draft year, round, pick and team, birth year and
  city, height, shooting side: 0 mismatches), `render_missing.json` (length, level, clipping), `asr_missing.json` (speech-recognition read-back).
- Pronunciation: the respellings in `tools/make_paras.py` (`RESPELL`) were tried one by one against the speech recogniser (for
  example "Eh-too", "Rim-oo-ski", "Veh-zee-nuh", and "A. H. L.", which the recogniser hears as the league where "A H L" came out as "N H L").

## Rules the write-ups follow

- Every number comes from the NHL's public stats service (`api.nhle.com`) and player pages (`api-web.nhle.com`), saved with the
  text in `paragraphs.json`. "Last season" means the season before the set: 1992-93 for the 1993-94 sets, 2024-25 for the
  2025-26 Opening Night, 2025-26 Trade Deadline and 2026 Olympic sets, and 2025-26 for Current.
- Checked twice: against the NHL stats service (`checks/verify_nhl.json`, 0 mismatches in 1,207 paragraphs) and against
  hockey-reference.com for the modern sets (`checks/verify_hr.json`: 745 match, 6 players not found there, 0 mismatches).
- Awards: the one or two most notable trophies, every year each was won, in one sentence.
- Closing tips are built from the player's own numbers and linemates (804 different tips across the 1,207 NHL-based write-ups, about 17% mention the power play; the first
  version had 11 tips and 39%. `checks/tip_distribution.json` has the count before and after).
- Non-NHL league numbers (for Europeans and juniors) come from NHL.com player pages only; EliteProspects blocks automated
  reads. The 5 hand-written paragraphs use at least two public pages each (`manual_paragraphs.json`).
- Facts like "played at N World Championships" are NHL.com's season list, not independently checked.
- Team write-ups use standings as of the dates in `paragraphs.json`; the "Current" ones will go stale.

## Making them again

Needs `pip install kokoro-onnx faster-whisper scipy soundfile numpy` and the Kokoro ONNX model files. Run from a working folder
that has `repo/Voice-Clips` and `data/`:

```
python tools/write_paras.py            # writes data/paragraphs.json from the NHL data
python tools/make_short.py <role>      # rink-announcer | highlights-host | scouting-host (welcomes)
python tools/make_paras.py             # renders the write-ups (skips files that exist)
python tools/finalize.py               # clips.csv, coverage, length and name checks
python tools/verify.py; python tools/verify_hr.py
```
`tools/analyse.py` and the other measuring scripts read the reference WAVs you export yourself; they are not needed to render.
