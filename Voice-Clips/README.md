# Voice clips the mods need

The NHL 94 Genesis C port ([NHL94Genesis-C-Port](https://github.com/abdulahmad/NHL94Genesis-C-Port)) can speak with three
voices from other EA NHL games, read from the player's own copies of those games. Its mods add teams and players those
games never had: the 1993-94 rosters, the 2025-26 Opening Night, 2025-26 Trade Deadline and Current rosters, and the 2026
men's Olympic teams. This folder lists every clip each voice would need to say the new teams and players, with the words to
say and the format each clip has to be in.

Nothing here is the games' audio or the games' script. The lists hold team names, arena names, player names and the words
to record. `export_reference.py` turns your own game files into WAVs to use as reference material. Those WAVs stay on your
computer.

| File | What it is |
| --- | --- |
| `missing/rink_announcer_95pc.csv` | The 95 PC rink announcer: team clips and penalty clips |
| `missing/ron_barr_95pc_highlights.csv` | Ron Barr's 95 PC highlight intro: rink, away team and home team clips |
| `missing/ron_barr_segacd_teams.csv` | Ron Barr's Sega CD scouting report: the welcome and each team's write-up |
| `missing/ron_barr_segacd_players.csv` | Ron Barr's Sega CD scouting report: each starter's write-up |
| `missing/ron_barr_segacd_coaches_optional.csv` | The 12 Olympic coaches, kept out of the player list (a coach never starts a matchup) |
| `generated/` | The new voices' clip list, scouting texts, style sheets, tools and checks (no audio): see `generated/README.md` |
| `make_list.py` | Makes the four lists from the roster sets (and, for 1993-94, your Sega CD disc) |
| `export_reference.py` | Your own NHL 95 PC and Sega CD clips as WAVs, a folder per voice, for the voice prompt |
| `GROK_PROMPT.md` | A prompt for a voice generator to make the missing clips in a sound-alike original voice |

## Totals

| Voice | 1993-94 sets | Modern sets (3) | 2026 Olympics | Every set |
| --- | --- | --- | --- | --- |
| 95 PC rink announcer | 0 | 18 (8 new teams, plus Anaheim to check) | 24 | 2 penalties (+1 optional) |
| Ron Barr, 95 PC highlights | 0 | 50 (32 rinks, 18 team names) | 25 | |
| Ron Barr, Sega CD welcome | 0 | 32 | 12 | |
| Ron Barr, Sega CD team write-ups | 0 | 96 (32 a set) | 12 | |
| Ron Barr, Sega CD player write-ups | 185 slots (128 new, 57 the disc has elsewhere) | 576 slots (333 different players) | 72 once the lines are set (300 listed) | |

## The voices

### 1. The 95 PC rink announcer (Game page: Rink announcer)

`native/announcer.c` and `mods/pascript.c` in the port. The voice comes from NHL 95 PC's `XBRUCE2.VIV`. The words
follow 95 PC's `SayGoal`, `SayPenalty`, `SayPenaltyShot`, `SayPlayerNumber` and `SayOneMinuteLeft`
(NHL95PC `src/front/announcer`):

- goal: `<team>.TEA` `goalnum.cor` `<n>.num`, then `asstnum.cor` `<n>.num` and `andnum.cor` `<n>.num`
- penalty: `<team>.TEA` `pennum.cor` (or `pensnum.cor`) `<n>.num` `2min.cor` / `5min.cor` `<type>.PEN`, then `at.cor` and the time
- penalty shot: `<team>.TEA` `penshot.cor` `<n>.num`, then the time
- three stars: `1ststar.cor` `<team>.FRM` `number.cor` `<n>.num`
- last minute: `oneleft.cor`

It never says a player's name, only his number. Numbers 0 to 99 and 01 to 09 are all in the bank, and every number on the
new rosters is between 1 and 98. **No player needs a clip.** Only teams do.

The bank has `.TEA` and `.FRM` for 95 PC's 26 teams and the two All-Star teams. A roster set's team plays as one of the
cartridge's 28 art slots, and today the voice says that slot's team. Carolina is called Hartford, Colorado is called
Quebec, Seattle is called San Jose, and Utah is called Winnipeg. The new clips:

- **Modern sets:** `.TEA` and `.FRM` for Carolina, Columbus, Colorado, Minnesota, Nashville, Seattle, Utah and Vegas.
  Anaheim is listed so it can be checked by ear: the old `.TEA` and `.FRM` clips say just "Anaheim", so they
  already work (a new take is listed anyway); the highlights `.AWA` and `.HOM` clips say "The Mighty Ducks of Anaheim". The other 23 teams have the same city
  and name as in 1995, so their old clips work.
- **Olympics:** `.TEA` and `.FRM` for the 12 nations.
- **Every set:** `FIGHTING.PEN` and `INSTIGAT.PEN`. The cartridge calls fighting and instigator penalties, but 95 PC has
  no clip for them, so the call stops after "5 minutes". A `4MIN.COR` for double minors is optional, because "4" plus
  "minutes" already works.

Format: 11025 Hz mono, packed as 4-bit Fibonacci deltas (two samples a byte, `word_D7414`). The `.TEA`
clips run 0.7 to 1.1 s and the `.FRM` clips 1.2 to 1.7 s. The next clip starts 0.26 s before the last one ends
(`SpeechTimerTick`), so leave that much tail. The stoppage waits for the line, and the port takes its length from a fixed
table (`clip_ticks` in `mods/pascript.c`), so each new clip's length goes into that table too.

### 2. Ron Barr, 95 PC highlight intro (part of the Rink announcer)

`PA_HIGHLIGHT` in `native/announcer.c`, following 95 PC's `SayHighlightIntro`:
`takeynow.bar` `<home>.RNK` `highlite.bar` `of.bar` `gamebtwn.bar` `<away>.AWA` `and.bar` `<home>.HOM`. The voice is NHL 95
PC's `XRBARR2.VIV`, and `XBRUCE2.VIV` keeps copies. The All-Star teams have no `.RNK`, so `.RNK` names the home rink. Its
lengths (1.0 to 2.3 s) fit an arena name, which would also have changed since 1995. That is a guess from the lengths:
check one by ear.

- **Modern sets:** a `.RNK` for all 32 teams (every arena is new). `.AWA` and `.HOM` for the 8 new teams, plus Anaheim
  to check by ear.
- **Olympics:** one `OLY.RNK` for the neutral site, plus `.AWA` and `.HOM` for the 12 nations.

`.AWA` is said mid-sentence and `.HOM` ends the sentence, so `.HOM` has a falling pitch. The format is 11025 Hz mono
8-bit, delta coded and then byte-pair packed (`47 FB`, 95 PC `UnpackBytePair` / `ReadSpeechSample`). 95 PC also has Ron
Barr lines that the port doesn't say: the tonight intro, playoff series, scoring by period, lineups and good night. If
those are ever added, the Olympic tournament would also need its own round names (quarter-final, semi-final, bronze and
gold medal games). They are not in the lists.

### 3. Ron Barr, Sega CD scouting report (Game page: Ron Barr voice)

`native/segacd.c` and `src/scout.c` in the port, from NHL '94 Sega CD's `GRAPH2.BIN` script and its `RON<line>.PCM` clips
(NHL94Genesis `docs/segacd_announce.md`). The disc says:

1. "Hi, I'm Ron Barr for EA Sports." (`RON0028`)
2. The welcome: "Welcome to a sold out `<arena>`, home of the `<nickname>`." There is one clip for each of the 28 teams, named for the
   home team (`BOSTON.PCM` ...).
3. "Let's take a look at tonight's matchups." (`RON0037`)
4. Both teams' write-ups. Each team has 7 paragraphs at `26h + art x 7`: the team, then its centre, two defencemen, goalie,
   left wing and right wing.
5. The six matchups, home player and then visitor. Each is the write-up for that team's position.
6. "Hit the start button to begin..." (`RON0034`)

The hot and cold players, crowd record and goalie lines are typed only and never spoken, so they need nothing.

The port picks a write-up by the team's art slot and the position, not by the player. That has these results:

- **1993-94 sets:** the welcome and team write-ups work. Of the 336 starters (2 sets x 28 teams x 6), 151 are the player
  the disc's write-up is about. 34 have a write-up in another slot on the same team (for example Bourque is the left
  defenceman, but his write-up is the right defenceman's paragraph), so the port would need to pick by player. 23 have one
  under another team, and the text may name that team. 128 have none.
- **Modern sets:** every team needs a new welcome (new arenas, and new teams), a team write-up for each set, and a
  write-up for each of its six starters in each set (576 slots, 333 different players).
- **Olympics:** a welcome and a write-up for each nation. Each starter needs a write-up. The list has all 312 players,
  because the Olympic set's lines, which pick the 6 a team, aren't made yet.

These write-ups have to be **written** before they are recorded. A disc paragraph is about 40 to 80 words over 5 to 7
lines. It opens with the player's first name, gives a fact or two from his career, and ends with a tip for the player
("use him on the power play", "put him on a checking line"). The `say` column gives the subject, not the text.

Format: 16276 Hz mono (the RF5C164 at frequency `$0400`). Each byte is sign-magnitude (bit 7 set means positive), and
`FF` ends the clip. A paragraph's clip runs as long as the paragraph takes to type, and the typer waits for the voice.

### Checked and not needed

- The Sega CD's EA SPORTS logo voice (`STARTER.BIN`): it names no team.
- The Sega CD team video card (`PLAYER.BIN` `PlRecordTable`): it is game footage, not a voice. New teams get a plain page.
- NHL 94 PC's announcer (`XBRUCE2.VIV` with `NUMBER.MSC`, `MTL.CTY`): the port skips it and uses 95 PC's.
- The 95, 96 and 97 PC ports and NHL9X Studio: they play or decode the original rosters only, so they need no new clips.

## Clip names

- Every row of `ron_barr_segacd_players.csv` has its own clip name. In the two 1993-94 sets the folder and the slot names are
  the same (`1993-94/BOSC.PCM`), and a Trade Deadline starter can be a different player from the Opening Night one, so every
  1993-94 Trade Deadline row ends in `_TD` (`1993-94/BOSC_TD.PCM`). Opening Night keeps the plain name.
- The coaches' old names (`OLY/CAN.PCM` and so on) were the same as the Olympic welcome clips. Coaches now live in
  `ron_barr_segacd_coaches_optional.csv` as `OLY/CANCOACH.PCM`.
- The `say` column of `rink_announcer_95pc.csv` is the words exactly as said: `.FRM` is "from Boston" (Anaheim: "from
  Anaheim", the same as the old clips: no "Ducks"), `.PEN` is "for roughing". The Olympic welcome names the United States as
  "the United States' game", not "Team United States's game".

## Making the lists again

```
python3 make_list.py --modern <roster sets folder> --olympics <olympics rosters.csv> \
    --season9394 <NHL94Genesis-C-Port>/native/rosters9394.inc --graph2 <your Sega CD>/GRAPH2.BIN
```

`--modern` is a folder with `opening/`, `deadline/` and `current/`, in the game's roster folder format (NHL94Genesis-C-Port
`tools/rosters-modern`). Without `--graph2`, the 1993-94 rows say "unknown". The clip names in the lists (`NOW/BOS.PCM`,
`OPE/BOSC.PCM` and so on) are only suggestions. The port doesn't read new clips yet. Playing them needs a change to the
port: a voice folder beside the program, team clips chosen by the roster's own abbreviation instead of the art slot, and
Sega CD write-ups chosen by player.

## Reference WAVs

```
python3 export_reference.py --pc95 <folder with XBRUCE2.VIV and XRBARR2.VIV> --segacd <Sega CD data track folder> --out reference
```

This writes `reference/rink-announcer-95pc/` (200 clips), `reference/ron-barr-95pc/` (136) and `reference/ron-barr-segacd/`
(227), each at the game's own rate, with a `listing.csv`. Keep `reference/` out of any repository.
