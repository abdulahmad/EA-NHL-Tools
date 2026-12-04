# Gameplay differences: 94G, 94S and 95 PC, as a spec for selectable gameplay styles

This page compares how NHL 94 Genesis (94G), NHL 94 SNES (94S) and NHL Hockey '95 PC (95 PC) play, down to the routines
and constants. It is written as a spec: each area ends with an **Option spec** that lists what a "Genesis style / SNES
style / PC style" switch in the NHL 94 native C port would change. 95G and 95S are noted where it was cheap to check.

It does not repeat the lineage pages. Which game has which feature, and the older formula tables, are in:

- [Game-Lineage](Game-Lineage.md): who inherited what, from the boxes, manuals and code.
- [NHL94PC `docs/CONSOLE_LINEAGE.md`](https://github.com/abdulahmad/NHL94PC/blob/main/docs/CONSOLE_LINEAGE.md): 93G / 93S / 94G / 94S / 94 PC physics and goalie-reaction tables.
- [NHL95PC `docs/CONSOLE_LINEAGE.md`](https://github.com/abdulahmad/NHL95PC/blob/main/docs/CONSOLE_LINEAGE.md): 95 PC against 94 PC and the consoles.
- [Feature-Candidates](Feature-Candidates.md): what 94G and 95 PC could take from the other games.

Phase 1 covered one-timer targeting and goalie control. Phase 2 covers every other gameplay area, from
[Period length and overtime](#period-length-and-overtime) to [Shot lane and shot blocks](#shot-lane-and-shot-blocks).
The [Gap list](#gap-list-phase-2) says, area by area, what is done and what is still missing. Anything that could not
be settled from the code is in [Unverified / open](#unverified--open).

## Summary table

Short form of the sections below. "-" means not found in the code searched.

| Area | 94G | 94S | 95 PC |
|---|---|---|---|
| Period lengths | 5 / 10 / 20 min, 30 s | same | 5 / 10 / 20 / 20 min |
| Overtime (regular season) | 10:00, one period | 5:00, one period | regular season (`fullot`): 5:00; playoffs: the period length |
| Tied after overtime | regular season: game ends; playoffs: another overtime | same | same (`fullot` is the regular-season flag) |
| Goal in overtime | sudden death | sudden death | sudden death |
| Penalty options | Off / On / No off-side | same | separate switches |
| Two-line pass | - | - | yes |
| Icing wide-of-net test | yes | no | yes |
| Timeout | both teams rest | caller's team only | - |
| CPU goalie pull, goals behind | exactly 2 | 1 or 2 | 1 or 2 |
| Pause menu | Change Goalie, Record Holders | Def. Control, Exit Game | no list: hot keys (`HandleHotKey`): Esc exit request, R replay, F1-F8 line changes, F9 / F10 goalie banner, Tab numbers, Ctrl+S / Ctrl+M sound |
| Minor penalty length | 2 min | 2 min | 2 min minors, 5 min majors (`penmintab`) |
| Penalty roll (`checkagr`) | ((40-A)/2) x 13 | (20-A) x 16 | (20-A) x 16, many modifiers |
| Pass speed | 2 x passacc + $A0, intercept solve | from distance, rating adds jitter | 4 x passacc + $A0, intercept solve, random lift |
| Shot-speed multiplier | $5249, halved rating | $2570, velocity doubled | $5249 plus boosts |
| Fights | none (`checkfight` is an `rts`) | none (fight penalty ids unused) | none |
| Wall / board check test | wall contact (`pf3wall`) | coordinate band | coordinate band, plus boarding penalty |
| Injury chance on a carrier fall | (`impact` + 1) / 160 | ceil(`impact` / 2) / 150 | (`impact` + 1) / 160 (/ 200 human), option bit 4 |
| Game injury | hitter's checking field 6, 10, 12, 14 | 1 in 8 | roster byte and `lastimpact` |
| Goalie interference roll | `randomd0(40 - aggr)` <= 4 | `randoma8(20 - aggr)` < 2 | `randomd0(20 - aggr)` <= 2 |
| Energy drain per event | 33, 1 in 128 | 33, 1 in 64 | 40, 1 in 128 |
| Line changes | On / Off / Auto | Off / On / Automatic | on / off |
| Difficulty setting | none | none | none |
| Rating bonuses (PP, PK, home, third period) | yes, plus hot / cold | yes, plus hot / cold | yes (0-2 from team data), no hot / cold, `legspd` / `legstr` -3 |
| Crowd boost in play | +2 speed and agility, always on | none | none |
| Controller read | 3-button pad (A, B, C, Start) | SNES pad (B, A, Y, X, L, R, Select, Start) | keyboard, joystick or mouse: B, C and an A chord |
| Rink (sides x ends) | 136 x 298, blue 88, goal line 264 | same | 160 x 264, blue 78, goal line 232 |
| Camera dead zone / limits | 10 / 40; y -200..256, x +-60 | same | 10 / 40; y -188..236, x steps capped at 32 |
| Frame step | vblank, `d7` scaling, `$11` / `$16` step | 60-unit time base, `velstep` = `$10` x `d7` | 100 Hz timer to 60 fixed frames, step `0x10` |
| Random number | LCG `x $BB40E62D + 1` | two shift registers, `$1D87` | same LCG as 94G |
| Goalie poke / dive | no poke; dive when the puck is slow and close | poke 3.9 %, dive 1 / 32, cooldowns 240 / 360 | poke and dive 3.9 %, cooldowns 240 / 360 |
| Foul on a breakaway | penalty form of the foul | automatic penalty shot | automatic penalty shot (`QuickShotChk`) |
| Game modes | Regular Season, Continue / New Playoffs, 7-game, Shootout | same list | Exhibition, Playoff, League; no shootout |
| Options storage | `Opt*` words | setup rows | `gameopts` bit field (period, offsides, two-line pass, line change, sound, `fullot`, series length) |
| Faceoff winner roll | `randomd0($21)` against `$10` +/- stances | `RandomWord` & `$1F` + 1, same odds to one count | as 94G plus both centres' rating byte |
| Faceoff formation | 7 slots, goalie y -250 | same table | own table, goalie y -220, row shift for a pulled goalie |
| Computer faceoff draw | 1 in 8 draws at once, else waits | same | wait counter (home 40, visitor 20 + 0-9) |
| Computer pass roll (no threat) | 13 of (16 + `spodds`) | 9 of (16 + `spodds`) | 10 of (16 + `spodds`) |
| Pass over the blue line (offsides on) | refused | refused | allowed only as a drop pass |
| Control hand-off on a goalie pass | `passto` (`setc1player`) | `AssignPadIfFree` | `restorepl` / `changeplayer` |
| Shot-lane test (`ShotLaneOpen`) | - | - | yes |
| Puck friction per step | v - max(1, v >> 6), about 1.56 % | table by `timestep`, about 1.17 % (slides about a third farther) | as 94G |
| Human goalie movement | hard clamp at x +/-36, y 231 | pad lost outside x +/-48 / depth 228 | pad cannot skate the goalie |
| Skater shot block (dive) | - | - | yes (`CanBlockShot`, `BlockShotDive`) |

## How to read this page

Sources, all at `origin/main` of each repo on 3 Dec 2026:

| Game | Repo | Commit read |
|---|---|---|
| 94G | [NHL94Genesis](https://github.com/abdulahmad/NHL94Genesis) | `a1e6713` |
| 94S | [NHL94SNES](https://github.com/abdulahmad/NHL94SNES) | `1ebe0330` |
| 95 PC | [NHL95PC](https://github.com/abdulahmad/NHL95PC) | `732cb341` |
| 95G | [NHL95Genesis](https://github.com/abdulahmad/NHL95Genesis) | `7f03ec1` |
| 95S | [NHL95SNES](https://github.com/abdulahmad/NHL95SNES) | `331ca86` |

- Every routine, label and constant below was read in those trees. Paths are repo-relative.
- **Code** means the routine was read. **Inferred** means it follows from the code but was not run or traced end to end.
- Addresses are not given for 94G and 94S (they build to the retail ROMs). 95 PC addresses are `HOCKEY.EXE` offsets
  from the routine headers.
- Directions are 0-7: 0 = north (toward the top goal, +y), 1 = NE, 2 = E, 3 = SE, 4 = S, 5 = SW, 6 = W, 7 = NW
  (94G `dirtab`, `src/engine/logic94.asm`). 8 means "no direction". "Top goal" is the one at y = +$108 on the consoles
  (+$E8 on PC); `pfgoal` set means the player attacks it.
- `A` is a skater's or goalie's agility byte (`legstr`), `W` is `weight >> 3`.
- Rink units differ: the consoles' goal line is at |y| = $108 (264), 95 PC's at $E8 (232). See the 95 PC lineage page
  ("Rink size, aspect ratio and per-axis scale").

## One-timer targeting

### Verdict on the community claim: one-timers

The claim: SNES one-timers are aimed by the player; Genesis one-timers go to fixed spots (middle sides of both nets,
middle of the net, or top of the middle).

- **Genesis: confirmed, with a correction about which part is fixed.** There are two separate fixed things.
  1. The one-timer *pass* is thrown to a fixed ice spot chosen from a table (wing spots, a slot spot or a crease
     spot), not to the receiver. A human does not choose it.
  2. The one-timer *shot* is never aimed by the shooter, human or CPU. `doshot` calls `shotdiradj`, which for a
     one-timer picks one of four fixed shot targets from the opposing goalie's position: top of the middle
     (direction 0), the two sides at mid height (2 and 6), or the middle at mid height when there is no goalie (8).
     That matches the description exactly.
- **SNES: confirmed.** A human receiver's d-pad direction at the moment of the swing is the shot target, any of the
  nine `doshot_shotsets` entries. The pass is an ordinary pass; nothing is fixed. A computer receiver gets a random
  target on the open side.
- **95 PC: SNES-like for humans, Genesis-like for the computer.** A human receiver aims with the d-pad (like 94S).
  The pass is an ordinary pass. A computer receiver is aimed by the same four-way goalie rule as 94G (0 / 2 / 6 / 8).

### The nine shot targets (`shotsets`)

Used by every game's `doshot`: target x offset from the goal centre and puck height in the goal, indexed by the
direction `passdir`. Read from 94G `shotsets` (`logic94.asm`), 94S `doshot_shotsets` (`src/routines/logic/puck/doshot_shotsets.asm`)
and 95 PC `shotsets` / `shotsetz` (`src/data/engine/game_saveload.asm`).

| `passdir` | Meaning (d-pad) | 94G x, height | 94S x, height | 95 PC x, height |
|---|---|---|---|---|
| 0 | up: top of the middle | 0, 12 | 0, 12 | 0, 12 |
| 1 | up-right: right side, high | 16, 12 | 15, 12 | 16, 12 |
| 2 | right: right side, mid | 16, 6 | 15, 6 | 16, 6 |
| 3 | down-right: right side, low | 16, 0 | 15, 0 | 16, 0 |
| 4 | down: middle, low | 0, 0 | 0, 0 | 0, 0 |
| 5 | down-left: left side, low | -16, 0 | -15, 0 | -16, 0 |
| 6 | left: left side, mid | -16, 6 | -15, 6 | -16, 6 |
| 7 | up-left: left side, high | -16, 12 | -15, 12 | -16, 12 |
| 8 | neutral / no goalie: middle, mid | 0, 6 | 0, 6 | 0, 6 |

Confidence: Code. The 94G source comment labels on this table are shifted by one entry (the `passdir 1` comment sits
above the second pair); the values above are read pair by pair at `passdir * 4`, as `doshot` does. The 94S table is
the 94G one with 15 in place of 16. The shot goes to this target at the goal line of the shooter's end.

### 94G (Genesis)

Files: `src/engine/onetimer94.asm`, `src/engine/logic94.asm`, `src/helpers94.asm`. RAM: `src/ram94.asm`
(`onetimertargetx`, `onetimertargety`, `onetimerheight`, `onetimerflags`, `pf3onetimer`).

**Starting a one-timer** (Code, trigger order Inferred):

- *Pass.* A puck carrier who holds the A button (`d1` bit 6; the source comment there says "B") for `aholdtimer` = $F
  counts sets `sflags5` bit 3 and enters pass mode (`doinput_ispc`, `setpassmode`). The next B press goes to `dopass` in `passmode`, which clears that
  bit and, if it was set, takes the one-timer branch: `OneTimerTarget`, then `onetimerheight` = $12 (or $3A when
  `sflags6` bit 2 is set), then `OneTimerPass`. Without the bit it is a normal pass.
- *Receiver.* The receiver (`passReceiverPlayerNum`) gets assignment $23 (`assonetimer`, via `assreplace`) in two ways:
  a human passer who presses C while the pass is in flight (`doinput` in `logic94.asm`, the block just before `.noot`), or a
  human receiver who presses C (`doinput_onetimer`). Both need the puck loose and `PuckOnAttackHalf` true. The pad
  direction is never read.

**`OneTimerTarget`** (Code). It writes the pass target `onetimertargetx` / `onetimertargety`:

1. A goalie receiver (`position` = 0) uses `OneTimerGoalieTbl`. A skater computes his depth toward the net he attacks
   (`Ypos`, negated when `pfgoal` is clear). Depth below $58 (the blue line; 94S `Blueline` is also $58) uses
   `OneTimerNearTbl` and sets `sflags6` bit 2. Depth $58 or more uses `OneTimerFarTbl` and clears it.
   **The labels are the reverse of the geometry:** `OneTimerNearTbl` is the table used when the receiver is *far* from
   the net.
2. The table row is picked by facing: `facedir`, plus 4 (mod 8) when the player attacks the bottom net.
3. Table values (x, y), as signed words:

   | Table | Used when | Facings 0-3 (N..SE) | Facings 4-7 (S..NW) |
   |---|---|---|---|
   | `OneTimerNearTbl` | depth < $58 | (+116, 194) | (-116, 194) |
   | `OneTimerFarTbl` | depth >= $58 | (-5, 171) | (-5, 171) |
   | `OneTimerGoalieTbl` | goalie receiver | (-5, -9), (50, -9) x3 | (-5, -9), (-50, -9) x3 |

   So a skater who has not reached the blue line gets the pass at a wing spot 116 px off centre, 70 px short of the
   goal line (194 against 264). A skater in the zone gets it at a centre slot spot, 93 px out (171). The wing side
   follows his facing (N, NE, E, SE: right; S, SW, W, NW: left, for the top net).
4. Far-table override: when |`Ypos`| >= $8A (138) and |`Xpos`| <= $37 (55), y becomes $103 (259), in front of the
   crease.
5. For the bottom net x and y are negated, and then a random 0-9 (`randomd0(10)`) is added to each. The random add is
   not mirrored.
6. For a skater the target x is then pushed out so it is never within $3C (60) of the receiver on the side it is on:
   if the target is right of him it becomes at least `Xpos` + 60, if left, at most `Xpos` - 60.

**`OneTimerPass`** (Code). `puckvz` = `Sroot((12 * onetimerheight) << 16)`, that is 256 * sqrt(12 * height); `puckvx`
and `puckvy` are the distance to the target divided by `puckvz / 3`; then `puckflip`. The height is $12 for the
centre slot (flat, quick) and $3A for the wing pass (lofted). With the NTSC step (position += velocity x `$11` / 65536 per frame, gravity 102 per frame) the numbers close:
the puck reaches the target in (`puckvz` / 3) / 17 = `puckvz` / 51 frames, the same as its air time 2 x `puckvz` / 102, so it
lands on the target; the peak is `puckvz`^2 / 204 x 17 / 65536 = the height value in pixels. So `onetimerheight` is the
peak height in pixels: $12 (18 px) lands in about 74 frames (1.2 s), $3A (58 px) in about 132 frames (2.2 s). PAL
(`$16` step, gravity 132) gives the same shape in fewer frames. (Worked from the code; Inferred only in that it was not run.)

**`assonetimer`** (Code). On a new assignment it sets `pf3onetimer`, takes pad control of the receiver
(`setc1player` / `setc2player`, also pads 3 and 4), plays `SPAshotf` or `SPAshotb` (`setonetimeranim`, from the angle to
the goal line; `CheckOneTimerFacing` is dead code, it restores its registers), and locks the animation. Each frame it
checks the puck is within 60 px and heading at him (`.chkxvel` / `.chkyvel`), estimates the frames until arrival, and
winds up (`SPAnum` / `SPAcnt`) so the swing meets the puck. It ends in `EndOneTimer` (`helpers94.asm`).

**The shot** (Code):

- The puck reaching the receiver's stick calls `onetimershot` (from `puckstick` in `collide94.asm`). It sets `passdir`
  to 4, calls `doshot`, credits the last two touchers as assists, adds `$96` to `Crowdlevel`, `$A` to `CwdExciteLvl`
  and one to `tmOneTimers`.
- `doshot` calls `shotdiradj` first. `shotdiradj` returns without changes for a human on the joystick (`pfjoycon`),
  **except for a one-timer** (`pf3onetimer` set), which falls through to the aim. So a human one-timer is auto-aimed.
- The aim: find the opposing goalie; take his position plus half his velocity, relative to the puck; take the cross
  products against the two posts (x = +/-$12 at the goal line y = +/-$108) divided by his distance (`CalcAngleOffset`).
  Sum them into `d4`. If |`d4`| > $2C (44) the goalie does not cover the middle: `passdir` = 0 (top of the middle).
  Else `passdir` = 2 or 6 by the sign of `d4` (mirrored for the other net): the side he is leaving open. No goalie
  found: `passdir` = 8 (middle). During a penalty shot or shootout `PSandSOpassdir` takes over.
- `doshot` forces `passspeed` = $1F for a one-timer ("one timer min speed"), then scales it by shot power and energy as
  for any shot. A one-timer skips the in-close top-shelf lift (`puckvzadj`).
- The shot is then the usual `doshot` aim to the `shotsets` entry for `passdir`, with the usual aim error (see the
  lineage pages). So the one-timer lands at x = 0 / height 12, x = +16 / height 6 or x = -16 / height 6, or x = 0 / height
  6, plus aim error.

95G (Code): the same `OneTimerTarget` / `OneTimerPass` exist in `src/engine/input95.asm`, with the near table changed
from (+116, 194) to (+112, 197) (the source notes "94 $74, $C2"). The far and goalie tables are unchanged.

### 94S (SNES)

Files: `src/routines/logic/assignments/asspassrec.asm`, `src/routines/logic/puck/{dopass,doshot,shotdiradj,doshot_shotsets}.asm`,
`src/routines/logic/controls/doinput.asm`. There is no `OneTimerTarget` and no fixed-spot table anywhere in the 94S,
95S, 94 PC or 95 PC trees.

**Requesting a one-timer** (Code): `onetimerreq` is set when
- the pass receiver's pad presses shoot (`asspassrec`, `padnew1` bit $0080), or
- the passer presses A (`doinput`, bit $0080) while `passReceiverPlayerNum` is a computer-controlled team-mate who is
  available: the receiver is given the pad (`AssignPadPlayer`) and `onetimerreq` is incremented, or
- a computer receiver on a team with no human pads (`teampads` = 0) beyond the blue line takes it on a random bit
  (`RandomWord & $80`: about one pass in two).

**The swing** (Code). `asspassrec` waits for the pass (`passwait`). With `onetimerreq` set it:
- counts a swing (`tmOneTimerSwings`);
- builds the vector from the pass target (`passtargetx`, `passtargety` set by `dopass` = where the receiver meets the
  puck) to the goal centre at the goal line ($0108 or $FEF8), `vtoa`, then `Findhittype` to pick `SPAonetimeb` or
  `SPAonetimef`;
- each frame, with `nopuck` = $A and `SPAnum` < $10, takes the blade point (`GetHot`) and `ApproxLength` to the puck:
  under 8 shoots, under 12 also takes the puck (`stx puckc`).

**The aim** (Code), at the moment of the shot:
- Human receiver (`playerpad` >= 0): `passdir` = `paddir,y`, the d-pad direction of his pad (8 = neutral). **The
  player aims the one-timer** with the nine-way table above.
- Computer receiver: `passdir` = 8, then `doshot` calls `shotdiradj` (see below), which overwrites it.
- `passspeed` = $24, `pfalock` = $24, then `doshot` (`onetimer` = 1, `tmOneTimers` + 1, `CwdExciteLvl` + $A).

**`shotdiradj` in 94S** (Code) runs only for computer shooters (`playerpad` < 0; a human returns immediately). It uses
the same goalie cross-product test as 94G, with the window |`d4`| < about 45 ($FFD3 to $002C) instead of <= 44. Inside
it the result is random: `passdir` = (`RandomWord` & 3) + 1, that is 1 to 4 (right side high / mid / low, or middle
low), and 5 to 8 (left side low / mid / high, or middle mid) when `d4` is negative. Outside it, 0. No goalie: 8.
So a 94S computer one-timer is aimed to the open side but with a random height, where 94G always shoots height 6 (or
12 for the middle).

95S (Inferred): the 94S family. `NHL95SNES/src/routines/engine/input/` has `Findhittype.asm`, `doshot.asm`, `dopass.asm`
and `doinput.asm`, and `Goal.asm` counts one-timers. 95S is outside this page's scope (see the gap list), so it is not diffed.

**One-timer statistics** (Code). 94G counts attempts (`tmOneTimers`, `onetimer94.asm` line 461) and one-timer goals
(`tmOneTimerGoals`, `collide94.asm` line 1309, `sflags8` bit 7). 95 PC counts the attempt on the team struct (word at
`tmptr+18h`) and adds 100 to `Crowdlevel` when the one-timer is shot (`input.asm` lines 1598-1600). 94S keeps only the
request counter `onetimerreq` (`doinput.asm` line 214, `asspassrec.asm`), no team statistic. Display only; no play effect.

### 95 PC

Files: `src/engine/input/input.asm` (`assonetimer`, 50B55), `src/engine/input/OneTimerChk.c` (50E5C),
`src/engine/input/doinput.c`, `src/engine/puckphys/Findhittype.c`, `src/engine/pass/dopass.c` (C for `shotdiradj`,
`doshot`), `src/engine/puckphys/puckphys.asm` (`shotdiradj` 57A98, `doshot` 57C0B).

**Requesting** (Code):
- Human: a team-mate who is not under human control, with the puck loose and the passer pressing C (`doinput.c`)
  moves pad control to the receiver (`restorepl`) and sets `onetimerflag`. The receiver then keeps the d-pad.
- Computer: `OneTimerChk` (called from `asspassrec`, see the 95 PC lineage page). Conditions: receiver in the attacking
  zone, 4Fh <= |y| <= DDh, on the side he attacks; the opposing goalie is in net. If the receiver's x differs from the
  goalie's x: |goalie x| > 12 is a one-timer every time, |goalie x| > 6 is 1 in 2, otherwise 1 in 3.

**The swing** (Code). `assonetimer` plays `SPAonetimef` / `SPAonetimeb` (`Findhittype`: facing against the direction
to the goal line y = +/-$E8, forehand or backhand by the x-flip attribute), steps the frames to meet the puck (blade
offset table `assonetimer_blade`), and shoots when the blade is within 10 px of the puck (squared distance <= $64),
or within 12 px (<= $90) when the high byte of the shooter's `temp1` (signed, `ebx+027h`) is below -10 (`input.asm` lines 1572-1578). A B or A event (`regd1` bit
$10 or $40) in the first frames (`SPAnum` <= 2) turns it into `SPAfakeonetimef` / `b` and no shot is taken (95 PC
only, see the 95 PC lineage page).

**The aim** (Code):
- Human receiver: while he is the pass receiver `doinput.c` sets `passdir` = d-pad & $F every frame
  (`if (onetimerflag) passdir = regd0.w & 0xF`). `assonetimer` clamps `passdir` to 8 at most. `shotdiradj` returns at
  once for a joystick player (`pflags` bit 3 = `pfjoycon`), so the d-pad choice stands. **Human-aimed, as in 94S.**
  The header comment of `shotdiradj` in `dopass.c` says "computer players are skipped"; the code skips joystick
  players. The code decides.
- Computer receiver: `shotdiradj` runs the 94G algorithm: goalie position plus half his velocity, post cross products,
  |sum| > $2C gives `passdir` 0, else 2 or 6 by sign (mirrored by net), no goalie gives 8. No random direction, no
  random height. So the computer one-timer aim is **94G-style**, not 94S-style.
- `passspeed` = `shotspd / 2 + $1E` (94G: fixed $1F; 94S: fixed $24), then the usual `doshot` scaling.
- The pass itself is the normal `dopass`; there is no `OneTimerTarget` equivalent.

### Side by side

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Pass destination | Fixed spot from `OneTimerNearTbl` / `OneTimerFarTbl` (plus a random 0-9, pushed 60+ px off the receiver) | Normal pass to the receiver | Normal pass to the receiver |
| Who aims the shot | Nobody: `shotdiradj`, even for a human | Human: d-pad (`paddir`). Computer: `shotdiradj` | Human: d-pad (`regd0 & $F`). Computer: `shotdiradj` |
| Possible shot targets | `passdir` 0, 2, 6, 8 | Human: all 9. Computer: 0 or 1-8 at random height | Human: all 9. Computer: 0, 2, 6, 8 |
| Goalie test | Cross product, window |`d4`| <= $2C | Same, window -45..44, random height | Same as 94G |
| Shot speed seed | `passspeed` = $1F | `passspeed` = $24 | `shotspd / 2 + $1E` |
| Who starts it | Hold A, then B; or passer / receiver presses C | Receiver presses shoot; passer presses A; computer 1 in 2 past the blue line | Passer presses C; computer `OneTimerChk` |
| Fake one-timer | No | No | Yes (`SPAfakeonetimef` / `b`) |
| Goal line used for the aim | y = +/-$108 | y = +/-$108 | y = +/-$E8 |

### Option spec: one-timer style

A style value `onetimer_style` of GENESIS, SNES or PC selects (names are the disassembly labels; map to the port's
routines of the same names):

1. **Pass.**
   - GENESIS: `dopass` takes the one-timer branch; `OneTimerTarget` and `OneTimerPass` with the three tables above and
     heights $12 / $3A; keep the 60 px push and the unmirrored random add. Needs the A-hold timer ($F counts,
     `sflags5` bit 3) as the trigger.
   - SNES and PC: normal `dopass`; no fixed spot.
2. **Receiver start.**
   - GENESIS: `assonetimer` (assignment $23) from the passer's or receiver's C press, gated by `PuckOnAttackHalf`.
   - SNES: `onetimerreq` rules in `asspassrec` / `doinput`; CPU random only for teams with no human pads, past the
     blue line.
   - PC: `onetimerflag` set from the passer's C; CPU by `OneTimerChk` with the goalie-x odds.
3. **Aim source** (the core of the switch). One function `onetimer_aim(shooter)`:
   - GENESIS: always `shotdiradj` (window $2C; results 0 / 2 / 6 / 8), humans included.
   - SNES: human = d-pad; CPU = `shotdiradj` with the random 1-4 / 5-8 result.
   - PC: human = d-pad clamped to 8; CPU = `shotdiradj` 0 / 2 / 6 / 8.
   The d-pad value must be sampled at the swing frame (SNES `asspassrec` at ApproxLength < 8; PC continuously while
   `onetimerflag` is set, last value wins).
4. **Shot constants.** Minimum speed seed: GENESIS $1F, SNES $24, PC `shotspd / 2 + $1E`. Target table: shared, but
   x +/-16 (GENESIS, PC) or +/-15 (SNES). Goal line y: follow the port's rink; PC's $E8 only applies on the PC rink.
5. **Extras.** Fake one-timer animation: PC only (needs the `SPAfakeonetime*` frames the other games lack).
   Crowd and stat bookkeeping (`Crowdlevel` + $96 on 94G, `CwdExciteLvl` + $A on all three) can stay common.
6. **Test.** Per style, replay the same pass with the shooter's d-pad held in each of nine directions and with
   no goalie, and assert the `passdir` seen by `doshot`; this separates the three styles in a few lines.

Open items: the exact B / A / C button sequence for starting a Genesis one-timer in play (the trigger order above is read from the routines, not played: run-only), and a numeric diff of 95S against 94S (out of scope). The units of `puckvz` in `OneTimerPass` are worked out above.

## Goalie control and movement

### Verdict on the community claim: goalie control

The claim: goalie control on 95 PC is more like the SNES, and SNES goalies are faster than Genesis goalies.

- **"SNES goalies are faster than Genesis": partly true, and it depends on what "faster" means.**
  - Acceleration: yes. At the same ratings a 94S goalie's acceleration factor is larger than 94G's, and much larger for
    a human goalie (table below).
  - Top speed: no. 94G's top-speed table is higher ((n + 20) x 275 against x 261), and 94S also cuts a human goalie's
    limit by a quarter while he is inside the crease box.
  - Stopping: very different. A 94G goalie stops almost at once; a 94S human goalie halves his speed each call.
- **"95 PC goalie control is like the SNES": not as stated.** 95 PC is above 94G and the 94S computer goalie in
  acceleration (52 - W + 2A), but below the 94S human goalie once A is above 8. It has no human / computer split in the
  goalie physics, no goalie speed penalty, and **no manual goalie at all** (a human only handles the goalie while he
  holds the puck). The things it shares with 94S are the goalie
  tracking constants ($14 / $1C speeds, 30 px threshold) and a linear stopping friction of the same shape as 94S's
  computer goalie. The acceleration formula and the stopping rule are the 93-lineage ones with new numbers.
  Better wording: **95 PC goalies are quicker than 94G's, in the direction of 94S, but controlled like neither.**

### Movement

Every game accelerates a goalie through `playeracc`, which adds `dirtab` direction step x factor / 32 to the velocity
and refuses the step if the speed would pass the limit. `dirtab` step: 200 (141 diagonal) on the consoles, 200 / 141
scaled by (A + $30) / 64 on 95 PC (see the 95 PC lineage page for the `dirtab` values).

**Acceleration factor** (Code; `W` = weight >> 3, `A` = agility):

| | Skater | Goalie |
|---|---|---|
| 94G (`playeracc`, `logic94.asm`) | 32 - W + A/2 (+1 with the crowd boost) | 40 - W + A (+1 crowd). A joypad goalie carrying the puck: half |
| 94S (`playeracc.asm`) | 32 - W + 1.5A | Human (has a pad, not the carrier): 40 - W + 3.5A. Computer goalie or carrier: 40 - W + 1.5A, or 40 - W + 0.5A while a pass receiver exists |
| 95 PC (`playeracc`, `skate.asm`) | 32 - W + A | 52 - W + 2A, human and computer alike |

For example at A = 15: 94G 55 - W; 94S computer 62.5 - W, 94S human 92.5 - W; 95 PC 82 - W (before 95 PC's
(A + 48) / 64 scale, 0.98 at A = 15). The consoles also multiply each step by `d7` (frames since the last step); the
PC does not. Real acceleration per second therefore depends on `d7`, which has not been measured (see the gap list).

**Top-speed limit** (Code): all three index their `MaxSpeed` table by (energy x speed) and compare squared speed.
- 94G: table ((n + 20) x 275)^2. A goalie carrying the puck: limit halved (`asr.l #1`), about 0.71 of the speed.
- 94S (`src/data/tables/MaxSpeed.asm`): ((n + 20) x 261)^2. A goalie that has a pad and whose `goalieflags` bit 2 is
  clear gets a quarter off the squared limit (about 0.87 of the speed). `assgoalie.asm` clears bit 2 when he is inside
  the wide crease box (x from -$30 to $30, depth $E4 or more) and sets it again outside. So a human goalie is slowed
  in the crease and not outside it. Computer goalies: none.
- 95 PC (`MaxSpeed`, `game_saveload.asm`): its own table, 5400 to 8400. No goalie reduction (only the referee's fixed
  index and the injury 1/8).

**Stopping** (Code):
- 94G: `dostop` sends a goalie to `stopna2` (`src/front/crowd94.asm`): $7D0 = 2000 off each axis per call. A skater uses
  `stopna`: 150. (`goalieacc` also calls `stopna2` to hold a joystick goalie at his spot.) The existing lineage tables
  list only the skater's 150.
- 94S (`stopna` in `dostop.asm`): a human goalie (pad, not the carrier) has both velocities halved per call. A
  computer goalie or any skater loses ($70 + A) x `timestep` per axis.
- 95 PC (`stopna` in `EvadePlayers.c`): 200 + A per axis for a skater, 200 + 3A for a goalie, human or computer.

**Turning** (Code): 94G `goalieacc` and 95 PC `goalieacc.c` both turn `facedir` one step toward the wanted direction
per call, show `SPAgskate`, and call `playeracc`. Direction 9 stops him; 8 or above is the ready stance (`SPAgready`).
94S `goalieacc.asm` differs: only the carrier, a goalie going to the bench, or a goalie less than $98 from centre ice
turns one step per call; a goalie in his own end (|y| >= $98) skates toward the wanted direction in the ready stance
without turning (`facedir` kept), and a pad goalie in a dive or injury animation only gets friction (`stopna`).
Direction 8 stops a pad goalie only while he moves; a computer goalie stops only on 9 (`goalieacc.asm` `.t2`-`.2x`).
So the 94S goalie slides sideways facing the play, where 94G and 95 PC turn him.

### Who can control the goalie

- **94G** (Code): a per-pad manual-goalie flag, `goaliemode1` / `goaliemode2`, set at game setup
  (`optsetup94.asm`) and toggled from the pause menu by `ManualGoalieMenu` (`src/engine/period94.asm`). In manual
  mode B changes player and the goalie is reachable through the B-hold timer (`bholdtimer`, `logic94.asm` `doinput`).
  A joystick goalie runs `assgoaliectrl` (assignment `agoaliectrl`). Control drops back to the computer
  (`assgoaliecpu` via `checkanim`) while the goalie is off the camera view (`pf3gctrl` set: more than $74 across or $64
  up or down from the view centre). A joystick goalie who skates out to |y| <= $AA (near centre ice) with the clock
  running stops play (`AddPenalty2` reason 8; the source comment reads "clock stoppage due to goalie out of range").
- **94S** (Code): `goaliemode1` (word per team, `ram94s.asm`) and the pause item text `GoalieOptionText`. The X button
  (`doinput.asm`, branch `.17`) runs `PadTakeGoalie` when the team's flag is set. A human goalie (`assgoalie.asm`):
  A pressed saves, B held dives (in the pad direction, or at the puck when neutral), Y pressed pokes.
- **95 PC** (Code): no manual-goalie setting exists in the tree. A human can pass and shoot only while the goalie holds
  the puck; `doinput.c` returns for a goalie (`position` = 0) in every other case. See the 95 PC lineage page ("Manual
  goalie control").

Goalie buttons while a human has the goalie (and not the puck):

| Button | 94G (`doinput`, `doinput_cbut`, `logic94.asm`) | 94S (`assgoalie.asm`) | 95 PC |
|---|---|---|---|
| C | A new press turns the goalie to the puck and starts a save (`goaliesave`). The target is the puck's position plus its velocity x a lead time: (`gameclock` & 7) x 16 + `$A0`, minus `$40` when the puck is outside y -219..219 (`$FF25`..`$DB`). A target within 30 units is used as is; farther targets are scaled by `$12` / `$1A` over the distance (`$1A` when `sfssdir` is set). Held, it keeps the animation counter at `$A` once the save frame is reached (`.held`); `pf2aip` blocks a second save | none (C is not a goalie button in 94S) | none |
| A | with a direction held: dive toward it (`SPAgdive`, `nopuck` 8, `facedir` set, `Crowdlevel` + `$96`); without a direction, falls through to the C handler | A press saves | none |
| B | change player, or hold `$11` frames to take the goalie when manual mode is off | B held dives in the pad direction, or at the puck when neutral | none |
| Y | - | pokes | none |
| X | - | takes the goalie (`PadTakeGoalie`) when `goaliemode1` is set | none |

Code. 94G is the only game where C starts a goalie save and the lead time depends on the clock count (`gameclock` & 7), so
the lead factor runs from 160 to 272 (before the velocity scaling). 94S has no C-button goalie action. 95 PC ignores the pad for a goalie
that has no puck (`doinput.c`: `position` = 0 returns). In 94S `goalieflags` value 2 blocks pad input for the goalie (`doinput.asm` `.13`: value 1 skates, value 2 gives no input); [94S goalie flags](#94s-goalie-flags) gives what sets it.

### Computer goalie positioning

All three share the same skeleton in `assgoalie` (94G `assgoaliecpu` in `logic94.asm`, 94S `assgoalie.asm`, 95 PC
`src/engine/goalie/assgoalie.c`): stay at the crease spot when the puck is far, otherwise aim at where the puck will be,
scale the vector to a speed, and start a save when the puck crosses within a frame limit.

Constants read (Code):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Skate-back spot when off the crease | x 4 toward his side, y $E4 (`.nna2`, `skateto`) | x 4 toward his side, y $F4 (`assgoalie.asm` `.7`-`.9`: out of the crease is x outside -$35..$34 or depth $10F+ or under $D3) | x 4 toward his side, y $C4 (the 95 PC goal line is $E8, not $108) |
| Puck at the other end | y $F4 | x 0, y $F4 (`.1xxx`) | stand at the crease, y $D4 |
| Behind the goal line | x nudge of +/-$88 when |x| <= $2C, else hold x | past y $105: inside x -$2D..$2C the target x is the sideline on his side, else x 0 (`.4x`; pad goalies keep tracking) | x nudge of +/-$A0 ($88 x 1.176, Inferred) when |x| <= $30, else his own x |
| Lead on the puck | (`gameclock` & 7) x 16 + $A0, minus $40 when |puck y| > $DB | predicted y = `pucky` + 1.5 x (`puckvy` / 512); inside +/-$E0: `seed` & $380 = 0 (1 in 8) leads by 1.5 x (`puckvx` / 256), else by one `puckvx` / 256 step (the branch is the reverse of the source comment); outside: a pass or loose puck leads by `puckvx` / 512, else `seed` & $180 = 0 (1 in 4) takes the one-step lead, else 1.5 steps (`.25`-`.29`) | $E0, minus $40 when |puck y| > $BB |
| Vector speed | $12, +8 with a shot being aimed; x factor = speed + 8 | $14, $1C when `sfssdir` is set; x factor = speed + 6 | $14 / $1C with the shot lane open and |puck y| < $74, else $12 / $1A; x factor = speed + 8 |
| "Far enough to scale" threshold | squared distance > $384 (30 px) | 30 px (`cmp #$001E`) | 30 px (`dist >= 0x1E`) |
| Save starts | `pcframes` <= $22, crossing x within $18 | `pcframes` < $23, crossing x from -$19 to $18 | no frame test (see [the save](#when-the-computer-goalie-starts-a-save-side-by-side)) |
| Puck-hold release | `temp5` = $5A, opponent check within $1C y and $19 x, then `chk4pass` | after $5A frames held, a 1-in-4 roll per frame (`RandomWord` >= $C000); then an opponent within $23 (`puckdist`) makes him cover (knee hold within $14, `pf2aip` 90), else `chk4pass` with `threat` 1 (`.17`-`.19`) | `temp5` = $5A; knee hold (`SPAgokneehold`) when an attacker is within $14, else `chk4pass`; `AddPenalty2` reason 4 when `temp5` runs out |
| Reaction timer (`temp1`) | `aidef` / 4, one less with the crowd meter broken | the timer is added to its leftover: `temp1` += `aidef` / 2, floored at 0 (`assgoalie.asm` lines 189-195) | `aidef` / 3 |

What the "vector speed" (`regd4` in 95 PC) is, traced in `assgoalie.c` (`angle:` block) and `ClampYPosition.c`: the
predicted puck point (puck + velocity x the lead above) is turned into a vector from the middle of the goal line (y minus
the goal-line y, x unchanged, y limited to +-$E3 first). When its length (`vecdist`) is at least $1E, y is multiplied by
`regd4` and x by `regd4` + 8, and both are divided by length + 1. So the goalie's target is on a small ellipse around the
goal-line centre, in the direction of the puck, with a depth of about `regd4` ($12 to $1C, 18 to 28 units) and a width 8
more. A larger `regd4` (open lane, or the shot being aimed) makes him come further out and across; `regd4` is a gain on
that arc, not a speed in units per step. Under $1E units from the goal-line centre the target is the point itself.

The 95 PC tracking speeds ($14 / $1C) match 94S; its $12 / $1A pair and the +8 x factor follow 94G. All three use a
30 px threshold. This is a mix, in line with the 95 PC page's reading that 95 PC is the 94 PC engine, retuned.

### Option spec: goalie style

A style value `goalie_style` of GENESIS, SNES or PC selects:

1. **Acceleration factor** in `playeracc` for `position` = 0, per the table above. Inputs: `W`, `A`, whether a pad
   controls him, whether he carries the puck, whether `passReceiverPlayerNum` is valid (SNES), the crowd boost (GENESIS).
2. **Top-speed limit:** GENESIS halves the squared limit while he carries the puck; SNES takes a quarter off for a
   human goalie while he is in the crease box (`goalieflags` bit 2 clear); PC has none. Speed table per style: x275, x261 and the 95 PC table.
3. **Stopping:** GENESIS `stopna2` (2000 per call); SNES human halving, else ($70 + A) x `timestep`; PC 200 + 3A.
   (`timestep` is the 94S frame step; with `d7` handled the same way as the rest of the style switch, see the gap
   list.)
4. **Manual goalie:** GENESIS and SNES have the option (pause item per pad / per team, `goaliemode1/2`, B-hold or X to
   take him); PC has none. In PC style hide the option and keep the goalie computer-controlled except with the puck.
   GENESIS also needs `assgoaliectrl` with the `pf3gctrl` camera hand-back and the out-of-position stoppage.
5. **Positioning:** one parameter block (crease y, lead time, vector speed pair, x factor offset, close threshold) per
   style, from the table above (the 94S lead gate is the `seed` & $380 / $180 test in the lead row).
6. **Test:** with a scripted puck path, record goalie x over 60 steps per style; SNES / PC should lead the puck more
   than GENESIS's lead-time rule at the same ratings. (Inferred expectation, to be confirmed by the first run.)

The 94S `goalieacc.asm` turning, the crease-spot geometry and the save logic (`goaliesave`, `puckgoalie`) are read in the sections above and below; the 94 PC lineage page has the roll tables for 93G through 94 PC.

## Period length and overtime

### What each game does

Directions for `gsp` (game section): 0-2 are the three periods, 3 is overtime, 4 is game over (94G `PeriodOver`,
`src/engine/setup94.asm`; 94S `src/routines/setup/PeriodOver.asm`; 95 PC `src/engine/hockey/PeriodOver.c`).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Period length choices (seconds) | 300, 600, 1200, 30 (`GetPeriodTime` `.timetab`, `src/engine/hockey94.asm`; option `Optperlen`) | 300, 600, 1200, 30 (`src/data/tables/GetPeriodTime_timetab.asm`) | 300, 600, 1200, 1200 (`PerTimeTab`, `src/data/engine/game_state.asm`; index `gameopts.pertime`, `GetPeriodTime.c`) |
| Setup text | "Per. Length": 5 Minutes, 10 Minutes, 20 Minutes, 30 Seconds (`PerLengthValues`, `src/front/optsetup94.asm`) | "Period": 5 Minutes, 10 Minutes, 20 Minutes, 30 Seconds (`GameSetupChoices.asm`) | in the dialog art, not in code (see Unverified / open: setup text) |
| Regular-season overtime length | 600 s whatever the period length (`ResetClock`: `$258` when `gsp` >= 3 and `OptPlayMode` = 0) | 300 s (`ResetClock.asm`: `$012C`, same test) | the period length (`GetPeriodTime.c`); with `gameopts.fullot` set, `PerTimeTab[0]` = 300 s |
| Playoff overtime length | the period length | the period length | the period length: `fullot` is clear in playoff league games (`PlayLeagueGame.c` lines 249-252), so the split is through `fullot` |
| Tied at the end of overtime | Regular season: the game ends (`clockcont_0` `.eop`, `hockey94.asm`, `gsp` 3 and `OptPlayMode` 0 goes to the end-of-game path). Playoffs: another overtime (`PeriodOver` keeps `gsp` at 3) | Same structure: after overtime `gsp` is set back to 3, then to 4 unless `OptPlayMode` is non-zero (`PeriodOver.asm`) | Without `fullot`: `gsp` goes back to 3, another overtime. With `fullot`: `gsp` = 4, the game ends (`PeriodOver.c`) |
| Shootout clock | `shootoutclock` = `$19` (25) at `.setstopped` (`logic94.asm` line 5188, also for penalty shots); the vblank (`video94.asm` lines 47-54) takes `$AAA` off `shootoutjiffy` and one tick off the clock on each borrow, about one tick per 24 vblanks | `$19` (25) in `ResetClock` when `shootoutmode` is set | no shootout |
| Forced 30-second periods | Holding pad 1 = `$E0` as the game starts sets index 3 (`StartGame`) | not found | not found |

Code. 94G and 94S also set the period-end song and swap ends (`gmdir`) in `PeriodOver`; the 95 PC `PeriodOver.c`
swaps ends with `gmode ^= 2` and, with `fullot`, swaps back when overtime starts.

95 PC `fullot` ends a tied overtime in `clockcont_0` (`src/engine/control/findpc.c`): it clears the penalty buffer,
raises the crowd, sets `gmode |= 0x41` (clock stopped, end of game), removes joystick control from all 12 skaters and
calls `AddPenalty2(p, 2)` (game over). If the score is tied otherwise, it calls `AddPenalty2(p, 1)` (the usual period end, `findpc.c` line 791); a decided game goes on to the winner and cup scenes.
`MenuNewExhibition` (`src/front/desk_main/MainDeskLoop.c`) sets `gameopts.fullot = 1`, and `RunDemoGame`
(`src/front/title/RunDemoGame.c`) leaves it set (`[gameopts+1] |= 2`, then `&= 3`).

### Option spec: period style

A value `period_style` of GENESIS, SNES or PC selects:

1. **Overtime length** (regular season): GENESIS 600 s, SNES 300 s, PC 300 s (`fullot` is set for exhibition and
   regular-season league games). Playoffs: the period length in all three.
2. **Tied after overtime:** GENESIS and SNES end the game in a tie in the regular season and repeat overtime in the
   playoffs. PC does the same, through `fullot`. The port needs a "game mode" input (regular season
   vs playoff) for the first two.
3. **Period choices:** GENESIS and SNES offer 30 seconds as the fourth length; PC's fourth table entry is 1200 s.
   The port can keep one menu and map the fourth entry per style.
4. **Test:** for each style, run a tied game through period 3 and overtime and assert `gsp`, the overtime clock and
   whether a second overtime starts.

## Penalty and rule options

### Option values and where they are applied

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Option | Penalties: Off / On / "On, Except Off-sides" (`PenaltiesValues`, `optsetup94.asm`; `OptPen` 0 / 1 / 2) | Penalties: Off / On / "On, No Offside" (`GameSetupChoices.asm`; `OptPen`) | Separate bits in `gameopts` (`include/vars.h`): bit 0 penalties, bit 1 offsides, bit 3 two-line pass |
| Offsides switched on by | `StartGame` sets `gmoffs` in `gmode` only when `OptPen` = 1 | Same (`StartGame.asm`) | `gameopts.offsides` (`ChkDelayedOffside.c`, `checkob.c`) |
| Gate (`AddPenalty`) | Clock stopped: none. Icing: always. `OptPen` = 0: none. Player flag `pflags2` bit 2: none. Offsides only when `gmoffs`. Everything else passes | Clock stopped or `PenShotActive`: none. Icing and penalty shot: always. `OptPen` = 0: none. Offsides filtered when `gmoffs` is clear; everything else passes | Clock stopped, player `SCnum` $10 or `penshotlive`: none. Icing (6): always. Offside (8): only with offsides on. Two-line pass ($1D): only with the two-line option. Others need penalties on, fewer than 8 in the team's box (`PBnum`) and `CanRemovePlayer` |
| Two-line pass | not found | not found | `ChkTwoLinePass.c`, `MarkTwoLinePlayers.c`, penalty $1D from `a2touchpuck.c` |
| Shootout mode | Penalties forced Off, line changes Off (`GameSetUp`) | line changes forced Off (`PlayShootout.asm` saves `OptLine`, sets 0, restores it after); penalties are not forced Off (`SeatPenaltyBox` is skipped in a shootout) | no shootout |

Code. 95 PC numbers its penalties by table index (offside 8, icing 6), 94G by word offset into `Penaltylist`
(offsides `$10`, icing `$C`); they are the same penalties.

Defaults: `gameopts` defaults to `$FF` in its low byte (`vars.h`); the demo game sets all of them on
(`RunDemoGame.c`).

### Option spec: penalty option style

A value `penalty_style` of GENESIS, SNES or PC selects:

1. **Option shape:** GENESIS and SNES use one three-way setting (Off / On / On without off-sides). PC uses
   independent flags for penalties, offsides and the two-line pass.
2. **Icing:** always called in all three, with penalties off.
3. **Two-line pass:** PC only. In GENESIS and SNES style the rule does not exist.
4. **Box limit:** the "8 in the box" and `CanRemovePlayer` checks are PC only; 94G and 94S have none in `AddPenalty`
   (a 94G `PenBuf` slot limit of $20 entries exists, `AddPenalty2`).
5. **Test:** call the gate with each setting and each penalty kind and assert which pass.

## Icing

All three arm an icing check when a skater touches the puck in his own half, with his team not short-handed, and
call icing when the loose puck reaches the far goal line and an opposing skater then touches it. 94G code is
`a2touchpuck` and `PuckIChk` in `src/engine/logic94.asm`; 94S `a2touchpuck.asm` and `puckIChk.asm`; 95 PC
`src/engine/offsides/a2touchpuck.c` and `src/engine/puckphys/PuckIChk.c`.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Armed when | Touch with puck y in own half and team's `tmap` not below the other's | Same test in `a2touchpuck.asm` | Same test (`hmtmap[0] - awtmap`, `a2touchpuck.c`) |
| Goal line | `Blueline + goalline` = $108 | $108 | $E8 |
| Wide-of-net test | |x| > $2C: icing watch goes on to "crossed" (`ifcgl`). |x| <= $2C: watch cleared (`ifok` cleared) | None in `PuckIChk`: any loose puck past the line is "crossed" | |x| > $2C: icing. |x| <= $2C: watch cleared |
| Called when | An opposing skater (not a goalie) touches the puck after it crossed; a goalie touch starts a new check | Same (`a2touchpuck.asm`, `PenIcing`) | Same (`a2touchpuck.c`, penalty 6 on `icingPlayer`) |
| Wave-off | none found | `updateplayers.asm`: clears `ifcgl` and `ifok` when a player reaches the puck with `puckz` < $0D and the y speed under $2400 in magnitude ; the test runs inside the per-player distance loop for a skater (object < $18) within 30 of the puck, while icing is pending (`ifok` set, `ifcgl` clear) and the player's `pfgoal` matches the iced side (`ifdir`), so a defender who reaches a slow, low puck before the goal line waves it off (lines 259-286) | none found |
| Faceoff spot | In the icing team's end: y = +/-$258 clamped to +/-$CE (206), x clamped to +/-$46 (`Stop4Pen`) | same as 94G: y +/-$258 by the icing player's `pfgoal`, then past +/-$A6 the end dot y +/-$CE, x +/-$46 (`Stop4Pen.asm`) | y +/-$258 by the offender's `pflags` bit 7, x clamped to +/-$60, then past +/-$90 the end dot y +/-$B8, x +/-$60 (`Stop4Pen.c`) |
| Penalty | `PenIcing`, 0 minutes, whistle | `PenIcing` | penalty 6 |

Code. 94G `AddPenalty` lets icing through with penalties off; so do 94S and 95 PC (see above).

### Option spec: icing style

A value `icing_style` of GENESIS, SNES or PC selects:

1. **Goal line y** for the check: follow the port's rink ($108 GENESIS and SNES, $E8 PC on the PC rink only).
2. **Wide-of-net test:** GENESIS and PC apply |x| > $2C; SNES style skips it.
3. **Wave-off:** SNES style only, with the `updateplayers.asm` condition in the Icing table (lines 259-286).
4. **Faceoff spot:** the three rules are in the Icing table above (94G and 94S: end dot y +/-$CE, x +/-$46; 95 PC: y +/-$B8, x +/-$60).
5. **Test:** shoot the puck down the ice at x = 0, 40 and 60 and assert icing or not per style.

## Timeout

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Menu item | "Timeout" in `Pausemode_mlist` (`src/tables94.asm`) | "Timeout" in the in-game pause list (`PauseMenuItems.asm`) | none: the only in-game input is `HandleHotKey` (`HandleHotKey.c` cases F1-F10, Tab, R, M, S and Esc, which only sets `escrequest` so `StartHL2.c` lines 243 and 326 end the game), and no code, string or table in `src/` names a timeout |
| Uses | One per team: `TimeoutMenu` sets `tmftimeout` in `tmflags` and swaps the list to `PauseText2` (no Timeout) | One per team: `tmtimeouts` = 1 per team at `StartGame`, decremented in `TimeoutMenu` | - |
| Who rests | **Both teams**: `RestoreTeamEnergy` on both team structs (`src/front/stats94.asm`) | **Only the calling team**: `reenergizeteam` on team `a2` (`src/routines/stats/TimeoutMenu.asm`) | - |
| Pause after | `waitx` $78 | `WaitFrames_Inc` $96 frames (150; 94G `waitx` $78 is 120 vblanks or until a pad press) | - |

Code. 94G clears `tmftimeout` at the start of each game: `ClearGameStats` (`period94.asm` lines 84-96, called from `GameSetUp`) clears both team structs, `tmflags` included; nothing else clears the bit.

### Option spec: timeout style

A value `timeout_style` of GENESIS, SNES or PC selects: GENESIS rests both teams and allows one per team; SNES
rests the caller only, one per team; PC hides the menu item. Test: call the timeout and assert whose energy is
restored and that a second call is refused.

## CPU goalie pull

| | 94G (`CPgoalie`, `ChkGoalies`, `logic94.asm`) | 94S (`CPgoalie.asm`, `ChkGoalies.asm`) | 95 PC (`CPgoalie.c`, `ChkGoalies.c`, `ChkPullGoalieLate.c`) |
|---|---|---|---|
| Period | third (`gsp` = 2) | third | third |
| Goals behind | **exactly 2** (`cmp #2 / bne`; the source comment says "more than 2") | 1 or 2 (`bmi` / `beq` exit, `cmp #3 / bcs` exit) | 1 or 2 (`diff <= 0 \|\| diff > 2` returns) |
| Time left | 60 s or less (`cmpi #$3C / bgt`) | 60 s or less (`cmp #$3D / bcs`) | 60 s or less (`gameclock > 60` returns) |
| Puck | in the attacking half | in the attacking half | in the attacking half |
| Human teams | not pulled by `ChkGoalies` if the team is on `cont1team` or `cont2team` | not pulled if `teampads` is non-zero | `cont1team` / `cont2team` checked in `ChkGoalies.c`; at faceoffs `ChkPullGoalieLate` tests only `cont1team` (twice) |
| Delayed penalty | pulls (`gmpendel`, team has the puck) | pulls | pulls (`gmode & 8`) |
| Extra | - | - | not during a penalty shot (`penshotmode`) |

Code. `ChkGoalies` runs only while the clock is running in all three. 94G enters `CPgoalie` from `ReturnGoalies` at
faceoffs; 94S calls `ReturnGoalies` from `puckfaceoff.asm`; both are covered in [Stance and formations](#stance-and-formations).

### Option spec: goalie-pull style

A value `pull_style` of GENESIS, SNES or PC selects: the goals-behind test (GENESIS: exactly 2; SNES and PC: 1 to
2); the faceoff human check (PC style: controller 1 only, as decompiled; SNES and GENESIS: all human teams). Test:
set scores to 0-1, 0-2 and 0-3, 60 s left, puck in the attacking half, and assert the pull per style.

## Menus and setup options

Setup screen and pause menu contents differ. These are UI items, not rules; a style switch can choose which are
shown.

| | 94G | 94S |
|---|---|---|
| Setup rows | Play Mode, Players, Team 1, Team 2, Per. Length, Goalies, User Records, Penalties, Line Changes (`OptionNames`, `optsetup94.asm`) | Play Mode, Home, Visitor, Period, Penalties, Line Changes, Goalie (`GameSetupNames.asm`) |
| Play modes | Regular Season, Continue Playoffs, New Playoffs, New Playoffs/7 game, Shootout | Regular Season, Cont. Playoffs, New Playoffs, Best of 7, Shootout |
| Line changes | On, Off, Auto | Off, On, Automatic |
| Goalie | Manual Control / Auto Control | Automatic / Manual |
| User Records row | yes | none |
| Player counts | adds Three and Four (`FourWayPlay` list) | multitap, see the 95 PC lineage page |
| Pause list (in game) | Resume Game, Instant Replay, Change Goalie, Edit Lines, Game Stats, Player Stats, Scoring Summary, Penalty Summary, Team Roster, Other Scores, Crowd Meter, Timeout, Player Cards, Record Holders, Period Stats, Manual Goalie (`Pausemode_mlist`; `PauseText2` drops Timeout) | Resume Game, Instant Replay, Game Stats, Team Roster, Edit Lines, Timeout, Player Stats, Scoring Summary, Penalty Summary, Period Stats, Goalie, Def. Control, Player Cards, Other Scores, Crowd Level, Exit Game (`PauseMenuItems.asm`) |
| Only in this game | Change Goalie (`Pausemode_go`: pick the goalie or none), Record Holders, `Crowd Meter`; "Exit Game" is only on the end-of-game lists (`ExitGameText`, `ExitGameTextPO`, `tables94.asm` lines 671-701, shown at `gsp` 4), not in play | Def. Control (`PauseDefControl`: L / R take the defencemen, `PadTakeLeftDefense`, `PadTakeRightDefense`), Exit Game in the in-game list and "Exit Shootout" in the shootout lists (`PauseMenuItems.asm` lines 18, 65, 71) |

Code for the strings and handlers. 95 PC has no in-game pause list: `ReadHotKeys` queues the key (byte 2 of a `joyqueue` record) and `HandleHotKey` (`front/main/HandleHotKey.c`) acts on it: F1-F4 / F5-F8 set `lcrequest` / `lcreqchoice` for the home / away line, F9 / F10 show the goalie banners, Tab toggles `shownumbers`, Ctrl+S and Ctrl+M toggle sound effects and music (`gameopts` bits 7 / 6; `ReadHotKeys` in `main.asm` line 1027 tests the Ctrl key, scan `1Dh`, before S and M, and `HandleHotKey.c` only sees the key codes `1Fh` / `32h`), Esc sets `escrequest`, R (not in a replay or before the game) runs `InstantReplay`. The
Genesis list on screen (`Pausemode`, `hockey94.asm` lines 433-441): `PauseMenuItems` (the short list) in a shootout or
penalty shot (`gmode2` bit 0), `PauseText2` (no Timeout) once the pausing pad's team has used its timeout, else
`Pausemode_mlist`. Between periods `scoreboard94.asm` `.sslist` (lines 597-598) picks `StartGameText`, `IntermissionText`
(periods 1-3) or `ExitGameText` (after the game), each with a playoff form.

### Option spec: menu style

A value `menu_style` selects which rows are shown: Change Goalie / Record Holders / Crowd Meter (GENESIS), Def.
Control / Exit Game / Crowd Level (SNES). Defence control needs the `defcontrol` flag and the L / R button
handlers; Change Goalie needs `tmgoalie` and `setpersonel`. These are optional extras, not rules.

## Checking, holds and the penalty roll

Scope: the contact routines that decide whether a hit, hold or trip is called, and the penalty-shot trigger. Fall
animation odds (`FallDown`), the interference rule (`checkint`) outside 94G, and board-check triggers are still in the
[Gap list](#gap-list-phase-2). Files: 94G `src/engine/collide94.asm` (`CCStart`, `checkagr`, `holdcheck`, `Bcheck`,
`PenShotChk`); 94S `src/routines/collide/{checkcheck,checkagr,holdcheck,Bcheck}.asm` and
`src/routines/penalty/PenShotChk.asm`; 95 PC `src/engine/checking/{checkagr,checkcheck}.c`,
`src/engine/bodycheck/{holdcheck,Bcheck}.c` and `src/engine/penalty/QuickShotChk.c`.

Notation: `aggr`, `chk`, `legstr` are the player's aggression, checking and agility bytes. A "human" player is one
the pad controls (94G `pfjoycon`, 94S `playerpad` >= 0, 95 PC `pflags` bit 3). `randomd0(n)` is 0 to n - 1. 94G
ratings are on a doubled scale compared with 94S and 95 PC (settled from `setplayer`: see the rating scale note below; the 94G Bcheck constants are $20 / $18 against
94S's $10 / $0C); the tables still give the code constants.

### The aggression roll (`checkagr`)

Every penalty from contact is a roll of `checkagr`; the caller calls the penalty when the result is at or below a
cut-off. A low range means more penalties.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Range before modifiers | ((40 - aggr) / 2) x 13 | (20 - aggr) x 16 | (20 - aggr) x 16 |
| Human checker | x 2 | x 2 | x 2 |
| Puck within $28 in x and y | / 2 | / 2 | / 2 |
| Overtime (`gsp` > 2) | - | - | x 8 |
| Without `fullot` | - | - | x 2 |
| Opponent short-handed | - | - | x 4 per man up to 2 (x 16 at two men) |
| During a delayed-penalty call (`gmode` bit 3) | - | - | x 4 against the team without the puck |
| Final scaling | - | - | x 1.5 |
| Breakaway victim | Re-roll in 8 / 7 / 4 / 3 by distance from the goal line (y over $75, $3A, $2C) | - | - |
| Other team has a delayed penalty | Result forced to $7F (no penalty) | - | see delayed-penalty row |
| Call when result is | <= 4 charge / slash, <= 3 rough, <= 6 hold, <= 4 trip | = 0 for charge / rough / hold, < 5 for trip | <= 4 charge, <= 3 rough, <= 6 hold, <= 4 trip |

Code. Worked example, aggression 0, computer player, away from the puck, no modifiers: the charge roll hits 5 in
260 (1.9%) in 94G, 1 in 320 (0.3%) in 94S, and 5 in 960 (0.5%) in 95 PC without `fullot` (5 in 480, 1.0%, with it).
The 95 PC header calls the roll a "fight penalty" roll and says "x8 after the second period"; the code tests
`gsp > 2`, which is overtime, and the code is what is described here.

94G `aggress` wraps. `setplayer` (`collide94.asm` lines 2989-2995) loads the roster nibble into `d3`, runs it through `AttributeCalc` (x 5, plus the hot / cold value / 3, limited to 0-30; the other ratings are stored as that value), stores it, then does `andi.b #$F,aggress(a3)`. So the stored value is (5 x rating + hot / cold) mod 16 and is not monotonic in the rating. With roster ratings 0 to 6 (the sample data in `teamdata94.asm` lines 126-140 uses nibbles up to 6, the 6 x 5 = 30 limit matches the `$1E` clamp) and a zero hot / cold value, ratings 0, 1, 2, 3, 4, 5, 6 give 0, 5, 10, 15, 4, 9, 14, so the `checkagr` range is 260, 221, 195, 156, 234, 195, 169 (x 13 of 20, 17, 15, 12, 18, 15, 13; a smaller range means more penalties), so a rating 3 player is the most penalty-prone, more than ratings 4, 5 or 6. No 94G skater can reach a stored value above 15, so 94S's (20 - aggress) x 16 and 94G's ((40 - aggress) / 2) x 13 are not on the same footing: at the top 94G has 12 x 13 = 156 against 94S's 5 x 16 = 80. The masked value is the one read by `checkagr` and the interference roll (lines 343 and 468). The goalie's `aggress` slot is the left glove value (`GGSleft`), wrapped the same way, but the 94G save sums are dead (the `puckgoalie` note in Unverified / open, settled).

### The hit (`CCStart` / `checkcheck`)

A skater in the burst animation who touches another skater picks a check animation; for a hit on a skater the
strength decides whether the victim falls or the hitter may be penalised.

| | 94G (`CCStart`) | 94S (`checkcheck.asm`) | 95 PC (`checkcheck.c`) |
|---|---|---|---|
| Minimum impact | $14 | $20 | $14 (`force`) |
| Hit strength | $78, $F0 for a human checker; plus victim weight minus checker weight, halved | $78; same weight terms, halved | $A0 if the checker is human, $64 if not; $78 when the pair differ; same weight terms |
| Victim's impact subtracted | yes | yes | yes |
| Strength <= 0 | victim falls, then the roughing roll (also when `pf3wall` is set) | victim falls, then the roughing roll | the fall branch (below) |
| Otherwise | `randomd0(strength)` against `chk` / 2: above it, a charging roll and **no fall**; at or below, the fall branch | `randomd0(strength)` against `chk`: at or above it, the charging roll and no fall; below, the fall branch | `randomd0(strength)` above `chk`: charging roll (not on the referee, not highlight) and no fall; else the fall branch |
| Charging penalty | Charging or Slashing by `HVcount` bit 1, with `PenShotChk` | Same pair by `seed+1` bit 1, **no** `PenShotChk` | 0x0C or 0x0B by `randomd0(2)` |
| Fall branch penalty | Roughing or Cross Check by `HVcount` bit 1 when the roll is <= 3 | Roughing pair when the roll is 0 | Roll <= 3: by chance Cross-check pair (0x13 / 0x0E when the checker is in the cross-check animation), 0x19 (when `impact` > $23, 1 in 4), or 0x15 / 0x0D |
| Boarding | not in `CCStart` | not in `checkcheck` | 0x17 when `impact` > $23, both players face the boards (`FacingBoards`) and the roll is under $14 |
| Referee hit | no rule found | no rule found | Every third hit on the referee: penalty 0x16 |
| Fight chance after whistle | `impact` set to $100 when the clock is stopped | same | same (`gmode` bit 0) |

Code. 95 PC's hit animation is also chosen differently: when `randomd0(n)` is below the checker's aggression (n is
$14 if the victim is beyond x $90 or near the end boards, else $1E), the victim is in front, within $14 in both axes
and slow or crossing, animation `$ED7` is used; otherwise the facing table. The consoles use the facing table only
(`checkinglist`). Penalty numbers 0x0B-0x12 in 95 PC follow 94G's
numbering (`Penaltylist` offset / 2: charging 0x0B, slashing 0x0C, roughing 0x0D, cross check 0x0E, hooking 0x0F,
tripping 0x10, interference 0x11, holding 0x12); 0x13-0x1A are named in the [95 PC penalty table](#penalty-table-95-pc) (High Sticking, Boarding, Elbowing, Abuse of Official,
Checking From Behind, the major Boarding and Elbowing, Penalty Shot).

### Holds, hooks and trips

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Hold / hook roll | `checkagr` <= 6: Holding after `SPAHold2`, Hooking after `SPAhook2` | `checkagr` = 0: Holding (`#$28`) or Hooking | `checkagr` <= 6: 0x12 after `SPAHold2`, else 0x0F |
| Not on | goalies, fighters, locked animations | goalies, locked animations | locked / held players, the referee, non-skaters |
| Sweep check (`Bcheck`) human-only gate with penalties off | `randomd0($20 + chk - legstr)` (minus 2 with the crowd boost) must be >= $18 | `randomd0($10 + chk - legstr)` must be >= $0C | `randomd0(chk + $10 - legstr)` must be >= 12 |
| Trip roll | `checkagr` <= 4: Tripping | `checkagr` < 5: Tripping | `checkagr` <= 4: 0x10 |
| Direction | victim within one step of the hitter's facing | same | same |

Code. In every game the victim of a sweep check falls first, then the roll is taken for the penalty on the hitter.

### Penalty shots from contact

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Trigger | A penalty roll succeeds and the victim is on a breakaway (`pf3break`) with no shot pending (`PenShotChk`): the penalty becomes its penalty-shot form (7 forms, minutes $FF) | Any hold, sweep check or fall-branch hit on the **puck carrier on a breakaway** (`breakaway`, `CheckBreakaway`) is a penalty shot (`PenShot`), with **no** penalty roll | Any hold, sweep check or fall-branch hit on a puck carrier who is skating at the goal and facing it, with an open lane and a goalie in net (`QuickShotChk`, within |y| <= $E4) is a penalty shot (penalty 0x1A), with **no** penalty roll, only if penalties are on |
| Limit | one at a time (`BA_PS_flags`) | one at a time (`BA_Sktr_SCnum`) | one at a time (`penshotplayer`) |
| After a hold | puck stays | puck stays | puck set loose (`puckc` = -1) and the holder's `nopuck` = $20 |

Code. 94G's `PenShotPenalties` (`tables94.asm`) is read by `PenShotChk` as `move.w 0(a0,d0.w),d1` with no offset, so
`d0` is a byte offset into the table. The table has 24 words: 10 empty words, then `$38,$3C,$36,$3A,$2E,$30,$34`, then
7 empty words. So the offsets `$14`-`$20` hold those seven values and offset `$22` onward is empty. The callers pass
`PenCharging` + 0 or 2 (`$16` / `$18`, `collide94.asm` line 434), `PenRoughing` + 0 or 2 (`$1A` / `$1C`, line 446),
`$24` or `$1E` for a hold (line 580), and `$20` for a trip (line 632). Reading the table at those offsets:

| Roll | `d0` | Table value | Penalty-shot form it becomes |
|---|---|---|---|
| Charging | `$16` | `$3C` | Slashing PS |
| Slashing | `$18` | `$36` | Roughing PS |
| Roughing | `$1A` | `$3A` | Cross Check PS |
| Cross Check | `$1C` | `$2E` | Hooking PS |
| Hooking (hold animation `SPAhook2`) | `$1E` | `$30` | Tripping PS |
| Tripping | `$20` | `$34` | Interference PS |
| Holding (`SPAHold2`) | `$24` | -1 | none |

The seven values are in the order of the seven penalties they belong to (`PenChargingPS` ... `PenInterferencePS`), so
the table is one entry early against its callers: it would be right if it began at `$16` (11 empty words first). The
README says the retail build is verified byte for byte against `nhl94retail.bin`, so this is the retail ROM data and
not a source slip: in 94G a breakaway Charging call gets the Slashing penalty-shot form (and so on down the list),
and a breakaway Tripping call gets the Interference form. `pspenalty` is read only by the summary text in `setup94.asm` (line 2541), and the seven forms share the same
slow-down and minutes data (4 and `$FF`), so the visible effect is the penalty name shown and the referee signal: each `PenData*ps` entry carries the same
referee frame list as its normal penalty (`tables94.asm` lines 207-222, e.g. Charging `$0a01`/`$0b01`, Slashing
`$0201`/`$0301`), so a shifted call also shows the other penalty's signal. A native port should map each penalty to
its own penalty-shot form; to match 94G exactly use the shifted mapping above.

### Option spec: checking style

A value `check_style` of GENESIS, SNES or PC selects (names are the disassembly labels):

1. **Roll range** in `checkagr`: the three formulas above, with the 95 PC modifiers only in PC style. Rating bytes
   need a per-game scale if the port shares one rating file.
2. **Call cut-offs:** per the last row of the first table.
3. **Hit:** minimum impact ($14 / $20 / $14), strength constants and the `chk` comparison (half rating in GENESIS).
4. **Penalty shot:** GENESIS = penalty form on a successful roll; SNES = automatic on any foul against a breakaway
   carrier; PC = automatic when `QuickShotChk` holds. All three need the "no shot pending" guard.
5. **PC-only rules:** boarding (0x17), referee hits (0x16), the 0x19 and cross-check variants.
6. **Test:** with a seeded RNG, replay 10,000 contacts per style at aggression 0 and 10 and assert the call rates
   against the table; assert that a hold on a breakaway carrier gives a penalty shot with no roll in SNES and PC.

## Passing

Files: 94G `src/engine/logic94.asm` (`setpassmode`, `passmode`, `dopass`, `passto`, `passtoa0`); 94S
`src/routines/logic/{setpassmode,controls/passmode,puck/dopass}.asm`; 95 PC `src/engine/pass/{setpassmode,passmode,dopass,passtoa0,PassLaneChk,ScatterPass}.c`.
The one-timer pass is in [One-timer targeting](#one-timer-targeting); the 95 PC drop pass is in the
[95 PC lineage page](https://github.com/abdulahmad/NHL95PC/blob/main/docs/CONSOLE_LINEAGE.md#drop-pass).
`passacc` is the passer's pass-accuracy byte (94G 0-30, 94S and 95 PC 0-15).

### Pass input

All three: the pass button starts pass mode (`setpassmode`: `passdir` = facing, 0-7). In pass mode a d-pad press
sets `passdir` and passes at once (`passmode` falls into `dopass`); a change of the pass button also passes.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Goalie holding the puck behind the net | not special-cased | no default direction when the puck is within x -16..15 and y 264..271 | not special-cased |
| Extra start | Holding A for $F counts starts a one-timer pass (`sflags5` bit 3 makes `passmode` pass) | - | - |
| Pass-aim timer during a penalty shot | `BA_PS_flags` timer (`passmodetimer` = $64) | none: `passmode.asm` passes on the button change or the first direction, no timer | none (`setpassmode.c` says so) |
| Device gate | - | - | a mouse player (`pad1dev` = 1) waits for the button change |

### Who starts a pass, and automatic passes

Searched in all three trees for an auto-pass, flip-pass, lob-pass or saucer routine by name (`autopass`, `flippass`,
`lobpass`, `saucer`): none exists. `dopass` has exactly two callers in each game, so these are the only ways a pass
starts:

| Caller | 94G | 94S | 95 PC |
|---|---|---|---|
| Human puck carrier | `passmode` (`logic94.asm`), from `doinput_ispc` | `passmode.asm` from `doinput.asm` | `passmode.c` from `doinput.c` |
| Computer carrier or goalie | `chk4pass` | `chk4pass` | `chk4pass` |
| Anything else (timer, referee, scripts) | none | none | none |

The pass height is not an input. Each game's `dopass` computes the lift from the pass itself (see
[Pass speed, receiver and flight](#pass-speed-receiver-and-flight)), so there is no flip-pass button or double-tap. The
routine `puckflip` (94G `logic94.asm`) starts the puck's spin animation (`SPApflip`, called from `checkgoal` and `wallcoll`), not a pass type.

| Input detail | 94G | 94S | 95 PC |
|---|---|---|---|
| Pass-mode direction | `passdir` = facing at `setpassmode`; a d-pad press (`passmode`: bit 3 of `d0` clear) sets it and falls into `dopass` | the same (`passmode.asm`) | the same, except for a mouse player (below) |
| Pass on the button | a change of B (`d2` bit 4) passes | a change of the pass button (`$8000`) passes | a change of B (`regd2` bit 4) passes |
| Pass mode entered without B | A released before 15 counts, or held to 15 counts: `sflags5` bit 3 is set, `setpassmode` runs, and the next `passmode` call goes straight to `dopass` (one-timer pass: `OneTimerTarget`, `OneTimerPass`, `onetimerheight` `$12`, or `$3A` when `sflags6` bit 2) | none | none |
| Mouse | none | none | `pad1dev` = 1 is the mouse device (see [95 PC devices](#95-pc-devices)). The pointer always gives a direction, so a mouse player's direction only sets `passdir` and the pass waits for the button change; the direction follows the pointer until then |
| Goalie | `passmode` the same; `dopass` uses attribute 8 for a goalie | the same with 7 | the same with 8 |

Code. The 94G A-release pass (`sflags5` bit 3) is the only pass that fires without the pass button. It is tied to the
one-timer flow: a pass made that way goes to the one-timer target and the pass height is `onetimerheight`, not the
normal lift. In 94S and 95 PC the one-timer is requested by the receiver (see
[What each button does in play](#what-each-button-does-in-play)); the passer's input is the same as a normal pass.
The shot clock `passmodetimer` (`$64`) in 94G belongs to the penalty shot and shootout; it starts at the first
pass or shot press (`BA_PS_flags` bit 5) and ends the attempt when it runs out, so it is not an auto-pass either.

### Pass speed, receiver and flight

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Speed seed | passacc x 2 + $A0 (goalie: 8, giving $B0); odd passacc adds seed / 16 | passacc x 4 + $90 (goalie: 7) | passacc x 4 + $A0 (goalie: 8) |
| Is the seed used? | Yes: the intercept below and the blind pass | **No for a pass to a player**: `dopass_count` replaces `passspeed` by a distance band (below); not used by the blind pass either. Passer's accuracy only widens the random spread (`randomas(16 - passacc)`) | Yes, as 94G |
| Candidates | Teammates on the ice, not the passer, not a goalie, not unavailable (`pf2unav`) | Same, plus not off the ice (`position` < 0) | Same (`pflags2` bit 2) |
| Direction window | Within one 45 degree step of `passdir` | Same | Same |
| Choice | Smallest squared distance; one step off adds 65,536 | Smallest `puckdist2`; one step off adds $1000 (`puckdist2` is (dx^2 + dy^2) / 16: each offset is shifted right by 2 before squaring in `updateplayers.asm` and `CalcPuckDistances.asm`, so $1000 is $10000 squared, the same penalty as 94G) | Smallest squared distance; one step off adds $10000 |
| Intercept | Solve for the time t (1/8 s, 1 to $18) at which a pass at seed / 4 meets the receiver's velocity, trying both roots (`passtoa0`) | No solve: aim 24 frames ahead of the receiver; speed `2d/3` if that is $40-$4F, $40 (with lead d/4) if below, $50 (with lead d/5) if above | Same solve as 94G (`passtoa0.c`) |
| Lift (`puckvz` byte) | min(t, $C) | distance x 8 | min(t, $C); above 6 it becomes (n + 1) / 2 plus `randomd0(n / 2)` |
| Receiver's wait | `temp1` = 8t - 10; puck lockout 8t - 16 | `passwait` = lead + 6; passer's `nopuck` = lead; puck lockout 10 | Same as 94G |
| Passer lockout | `nopuck` $10 | $10, then the lead | $10 |
| No receiver (blind pass) | dirtab step x seed x 1024 / 3000, plus the passer's velocity, random lift 0-$FFF | dirtab step / 2 x $50 x 2, plus half the passer's velocity, random lift 0-$FFF | dirtab step x seed x 1024 / 3000 (`$BB8`), plus the passer's velocity, random lift 0-$FFF |
| Drop pass (`PassLaneChk`) | none found | none found | A human passer's pass goes through `PassLaneChk`, which is a drop-pass test, not a lane check (see [Shot lane and shot blocks](#shot-lane-and-shot-blocks)); when it holds, the pass is scattered to a trailing team-mate (`ScatterPass`). A computer passer uses its stored `passlane` |
| Goalie's pass | Turned up the ice; swing animation | Turned up the ice; the goalie stops and the pad goes to the receiver (`AssignPadIfFree`) | Turned up the ice; human goalie's pad goes to the receiver (`restorepl`) or the next player (`changeplayer`) |
| Pass count | `tmpasses` + 1 | `tmpasses` + 1 unless the clock is stopped | `tmpasses` + 1 unless highlight mode |

Code. A 94S pass is therefore not the 94G / 95 PC pass at a different scale: the speed comes from the distance, the
rating only adds jitter, and the lift is proportional to distance. A 95 PC pass keeps the 94G solve but lowers and
randomises the lift for longer passes (a 12-step pass gets 6-11 instead of 12). Who takes the pad after a skater's
pass is settled in [Control hand-off after a skater's pass](#control-hand-off-after-a-skaters-pass): it moves at pickup, not
at the pass.

### Option spec: pass style

A value `pass_style` of GENESIS, SNES or PC selects:

1. **Speed seed** formula and goalie constant; in SNES style the seed is dropped for passes to players.
2. **Flight:** GENESIS / PC intercept solve against SNES distance bands; lift rule per style (PC randomised).
3. **Rating use:** SNES style turns passacc into spread only.
4. **Drop pass and scatter:** PC style only (`PassLaneChk` is a drop-pass test).
5. **Input:** one pass button with d-pad direction in all three; the A-hold start is GENESIS only, the goalie
   no-direction rule is SNES only.
6. **Test:** with the receiver stationary 100 px away, record puck speed, lift and arrival frame per style at
   passacc 0, 8 and 15.

## Shooting (other than one-timers)

Re-verified against the code on 4 Dec 2026; the lineage-page numbers are marked as confirmed or corrected.
Files: 94G `src/engine/logic94.asm` (`ShotMode`, `doshot`, `shotsets`, `shotdiradj`); 94S
`src/routines/logic/controls/ShotMode.asm`, `src/routines/logic/puck/doshot.asm`; 95 PC `src/engine/puckphys/ShotMode.c`
and `src/engine/pass/dopass.c` (`doshot`, `shotdiradj`). The nine target spots (`shotsets`) and the one-timer aim are
above. `passspeed` below is the wind-up value that `doshot` turns into the shot speed.

### Wind-up and release

| | 94G (`ShotMode`) | 94S (`ShotMode.asm`) | 95 PC (`ShotMode.c`) |
|---|---|---|---|
| Shot taken at animation counter | $1C | $18 | 14 (0xE) |
| `passspeed` grows | by `d7` per call while the counter is under $10 | by `d7` per call while the counter is under $10 | by 1 per call while the counter is under 8 |
| Release of the shoot button | swings through from the current frame | same | same (mirrored frame, 14 - counter) |
| Weak shooter | `shotspd` under $14: swings automatically once the counter passes 8 | not found | `shotspd` under 10: swings once the counter passes 4 |
| Fake shot | none | none | A new press of B or A before counter 10 aborts: no shot, fake animation |
| In-close top shelf | `prepshot`: a high aim (`passdir` 0, 1 or 7) with the puck at depth $D8 or more sets `sflags5` bit 4; `puckvzadj` then lifts the shot (not for one-timers) | not found | not found |

Code. The counter units differ (94G and 94S step 4 per animation frame, the 95 PC header counts frames), so the
numbers are not comparable without the animation timing; [the next subsection](#wind-up-length-in-game-steps-and-shot-sounds) converts them to steps. The in-close
top-shelf search was by name (`puckvzadj`) in the 94S and 95 PC trees.


### Wind-up length in game steps and shot sounds

Files: 94G `src/engine/logic94.asm` (`ShotMode`, `doshot`, `updateanim`), `src/frames94.asm` (`SPAshotf`); 94S
`src/routines/logic/controls/ShotMode.asm`, `puck/doshot.asm`, `display/updateanim.asm`, `src/data/frames94s.asm`
(`SPAshotf`), `PuckSfx`; 95 PC `src/engine/puckphys/ShotMode.c`, `src/engine/pass/dopass.c` (`doshot`),
`src/engine/control/findpc.c` (animation step), `src/data/engine/frames.asm` (`SPAshotf`).

The counters in [Wind-up and release](#wind-up-and-release) are different units for the same animation: one animation
entry is 4 `SPAnum` bytes in 94G and 94S and 2 in 95 PC. Each entry of the forehand shot animation has a time of 4. The
animation counter `SPAcnt` loses one per step (94G and 94S: `d7` or `timestep`, which is 1 on a step that is not late; 95 PC:
`--SPAcnt`) and the entry changes when it goes below zero, so a time of 4 lasts 5 steps. At 60 steps a second:

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Entries before the shot is taken | 7 (`SPAnum` `$1C`) | 6 (`$18`); entries 5 and 6 have time 0 and last one step each | 7 (`SPAnum` 14) |
| Steps from the press to the shot, button held | 35 (0.58 s) | 22 (0.37 s) | 35 (0.58 s) |
| Steps in which shot power grows | 20 (first 4 entries; `d7` added per step) | 20 | 20 (+1 per step) |
| Release after k entries (k = 0 to 3) | the animation jumps to `$1C` - `SPAnum`; the shot is taken after about 10 k steps in all (k = 0 is at once, 1 is 10, 2 is 20, 3 is 30) | the same jump, clamped at `$18`: the shot is taken at once for k = 1 and 2 to 3 steps later for 2 and 3 | `SPAnum` set to 14 - `SPAnum`, but see the fake shot: B or A pressed before entry 5 aborts instead; a C release only jumps while `SPAnum` is under 8 |
| Weak shooter (swings on its own) | `shotspd` under `$14`: at entry 3, 30 steps in all | none | `shotspd` under 10: at entry 3, 30 steps in all |
| After the shot is taken | `pfalock`; the follow-through finishes the animation | the same | the same |

Code. In steps the three games have the same wind-up (35 steps, 20 of them counting power) except 94S, whose last two
entries take one step each, so its shot comes 13 steps (0.22 s) sooner. The 94G and 95 PC numbers match to the step, which
the different counters ($1C against 14) hid. The 94S comparison is by the data in `frames94s.asm` and `updateanim.asm`;
it assumes `timestep` is 1 on an on-time step. The fake-shot input in 95 PC is a new press of B or A (the code tests
`regd1`, the new presses), not a release; the first table row of [Wind-up and release](#wind-up-and-release) is corrected to say so.

Shot sound. Each game picks the shot sound inside `doshot`:

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Shooter has no puck (and not a one-timer) | `SFXshotwiff` (`$05`) | code 7 | `0x99` |
| Forehand | `SFXshotfh` (`$18`) + variant | code 1; code 2 when the power (`passspeed`, backhand cut included) is 30 or more | `0xAA`, or `0x9A` when slow |
| Backhand | `SFXshotbh` (`$14`) + variant (power cut by 1/4 first) | code 1 (power cut by 1/4 first), code 2 on 30 or more | `0xAA` (power cut by 1/4 first for backhand and one-timer backhand), `0x9A` when slow |
| Variant or slow test | variant 0-3 = max(0, 3 - `passspeed` / 16) after the energy and rating scaling; 0 above 47 | none; loudness and pitch come from the puck velocity (`PuckSfx`) | slow = 3 - `passspeed` / 16 above 0, i.e. `passspeed` under 48 after scaling |
| Pass sound for comparison | `SFXpass` (`$10`) + variant by `puckvz` | `PuckSfx` from `dopass` | `0x9A` when `3 - passspeed / 16` is above 0 (`dopass.c`) |

Code. The variants are real differences only for very weak shots: in 94G a variant above 0 needs `passspeed` under 48
after the scaling, which only a tap-released shot of a weak shooter reaches. The decompiled 95 PC code sets `snd` to
`0xAA` in both branches of the backhand test; the EXE asm of `doshot` (`puckphys.asm` lines 1437 and 1446) also stores `0AAh` in both branches, so it is the original behaviour and not a decompiler artefact: all shot sounds in 95 PC are `0xAA`, or `0x9A` when `3 - (passspeed >> 4)` is above 0.

The start power is 15 (`$F`) in all three (`SetShotMode`), so power before scaling runs 15 to 35. The 94S "hard" sound (30 or
more) needs 15 growing steps for a forehand; a backhand never reaches it (75 % of the maximum 35 is 26).

Option spec addition: `shot_timing_style` = `94s` shortens the wind-up to 22 steps; `94g` and `95pc` use 35 and the
weak-shooter swing at 30. The sound IDs follow the same switch. **Test:** hold the shoot button with a shooter of
`shotspd` 20 and count steps to the shot: 35, 22, 35. With `shotspd` 5 count 30, 22, 30.

### Shot speed

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Shot-power input | `shotspd` / 2, scaled by energy (`makepde`), + $14 | `shotspd`, scaled by energy, + $14 | `shotspd` with boosts (below), times energy >> 12, + $14 |
| Multiplier on `passspeed` | $5249 >> 16 | $2570 >> 16, then x, y velocity doubled when the shot vector is built | $5249 >> 16 |
| Backhand | minus a quarter | to three quarters | minus a quarter (backhand and backhand one-timer) |
| Shot-power boosts | none | none | +2 above 12 when |x| + |y| < $1F4; +1 above 14; +1 above 13; +1 above 10 (each on the running value) |
| Odd `shotspd` | 1/16 bonus computed but only used for the shot sound | not found | not found |
| One-timer floor | `passspeed` = $1F | $24 (set in `asspassrec`) | `shotspd / 2 + $1E` |
| Penalty shot | - | - | speed at least the shooter's velocity + $1F4 per axis (`penshotlive`) |

Code. Confirmed: $5249, $2570 with the doubling, the backhand cut, and the 95 PC boosts. Corrections to the lineage
tables: the 95 PC "+2 above 12 when closer than 500" is tested on |x| + |y| from centre ice, and since the board
limits are x $A0 and y $108 (`checkwallcoll`), the sum stays under $1F4 everywhere on the ice, so the +2 always
applies (Inferred from those limits). The 94G rating is on a doubled scale against 94S (0 to 30 against 0 to 15, see the rating scale note), halved before use, which makes 94S's $2570 x 2 the 0.91 x of 94G's $5249 that the lineage page derives.

### Accuracy, aim error and velocity

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Aim target | `shotsets` entry for `passdir` at the goal line y = +/-$108 | same, x +/-15 | same as 94G at y = +/-$E8, x +/-16 |
| Always perfect | Highlight; goalie pulled (`ReadGoaliePulled`); shootout | Highlight only (in `doshot`) | Highlight only (`gmode` bit 4) |
| Perfect when | Distance <= $C8 and `randomd0($10 + shotacc)` > $E | Distance <= $C8 and `randoma8($10 + shotacc)` >= $0F | Distance <= $C8 and `randomd0(shotacc + $10)` > $E |
| Aim error otherwise | (`passspeed` / 16 - `shotacc` / 2 + 16) x distance >> 6 | (`passspeed` / 8 - `shotacc` + 16) x distance >> 6 | (`passspeed` / 16 - `shotacc`' + 16) x distance >> 6, where `shotacc`' = `shotacc` + 1 above 14 and + 1 above 13 |
| Halved inside | distance <= 250 | distance <= 250 | distance < 250 |
| x cap | $88 | $88 (`Sideline`) | $A0 |
| y cap | $3C, halved when the y diff is negative | same | same |
| Height scatter | random up to error / 2 | same | error / 2, error / 3 inside $A0, error / 4 inside $50 |
| Puck velocity | speed x $44 x diff / distance | same, then x 2 | speed x 59 ($3B) x diff / distance |
| Lift (`puckvz`) | height x speed x $44 / distance + distance x $B33 / speed, cap $1800 | the first term x 2, the second halved, cap $1800 | height x speed x 68 / distance + distance x $B33 / speed, cap $1800 (the lift uses 68, not 59) |
| Puck y limit | $3810 / $C7F0 | sign forced toward the goal | not found |
| Who is aimed by `shotdiradj` | CPU shooters, and every one-timer (the source comment says the opposite) | CPU shooters | CPU shooters (human skipped: `pflags` bit 3) |

Code. Confirmed against the lineage tables: the $C8 perfect-shot range, the 250 halving, x caps 136 (consoles) and
160 (95 PC), y cap 60, $44 and 0x3B, $B33, $1800, and 94S's `#$C9` / `#$0F` test. Corrections: (1) the 94G cell
"perfect: accuracy / 2" does not match `doshot`: the perfect test adds `shotacc` unhalved; the halving is in the aim
error. (2) The 95 PC accuracy boosts ("+1 above 14 and 13") feed the aim error only, not the perfect test. (3) The 95
PC always-perfect rule has no pulled-goalie or shootout case in `doshot` (94G has both; 94S has neither).
Wrist versus slap: `doshot` in all three distinguishes only forehand and backhand; no separate slap constants found.

### Option spec: shot style

A value `shot_style` of GENESIS, SNES or PC selects:

1. **Wind-up:** swing counter, `passspeed` growth, and the weak-shooter auto-swing (GENESIS $14, PC 10, SNES none);
   fake shot PC only.
2. **Speed:** power input (halved rating GENESIS, raw SNES, boosted PC), multiplier ($5249, $2570 with doubled
   velocity, $5249), and backhand cut.
3. **Accuracy:** perfect-shot test (all three), always-perfect cases, error formula and caps (x $88 / $88 / $A0).
4. **Velocity and lift:** vector constants ($44, $44 x 2, 59) and the lift terms; the lift uses $44 in PC style.
5. **Top shelf:** `puckvzadj` in GENESIS style only.
6. **Test:** fire a shot from 100 and 220 px with `shotacc` 0 and 15, fixed seed, per style; assert `puckvx`,
   `puckvy`, `puckvz` against the formulas, and the perfect-shot rate over 10,000 shots.

## Falls, board checks and fights

Scope: what happens to the player who is hit: the stumble, the fall animation, the board check against the wall or
bench, the hit counters, and fights. Injuries that start in a fall are in [Injuries](#injuries). Files: 94G
`src/engine/collide94.asm` (`FallDown`, `checkfight`); 94S `src/routines/collide/FallDown.asm`; 95 PC
`src/engine/bodycheck/FallDown.c` (header comment, at `HOCKEY.EXE` 562DB). In all three, `FallDown(a2, a3)` makes
`a2` fall and `a3` is the hitter, and it is called from `checkcheck`/`CCStart`, `Bcheck` and `checkint` (and, in 95
PC, with the puck as the hitter, object `0Eh`).

### Fights

No game has fights. Code:

- 94G: `checkfight` is a bare `rts` ("there is no fighting"; the call in `checkcx` is kept). `fightinput`
  (`logic94.asm`) is also a bare `rts`. The `pf2fight` bit is still tested in a few places (`checkcheck` exits when
  the hitter has it, `logic94.asm` input and pass code), but nothing sets it. The player's `fighting` byte is the
  checking byte masked with `$E` (`collide94.asm`, player setup) and is only a displayed rating.
- 94S: no `checkfight` routine exists in `src/routines`; `setplayer.asm` loads `fighting` from the roster byte
  and `AttribFighting.asm` shows it. `PenFighting`, `PenFighting2` and `PenInst` exist in `ram94s.asm` as penalty
  numbers but are not referenced anywhere else in `src/`.
- 95 PC: no fight code. `pflags2` bit 0 is tested as "fighting" (`FallDown.c`, `checkob.c`, `CanBlockShot.c`) and
  never set in the files read.

Option spec: none, since no style has fights. Keep the `fighting` rating for display only.

### Stumble, fall and the hit counters

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Ignored when a2 is in animation | injury fall, injury 1, stumble, fall fwd, fall back, flip | injury 1, stumble, fall fwd, fall back, flip | the same set as 94G plus fighting (`pflags2` bit 0); 7 animation ids |
| Same pair as the last call | skipped (`PlayerChked` / `PlayerChking`) | not tested | not tested |
| One-timer player (either) | no fall | not tested | not tested |
| Stumble needs | `stickhand` >= `$18`, `nopuckb` = 0, hitter not on a wall | `stickhand` >= `$0C`, `nopuckb` = 0, clock running | `stickhand` >= `$0C` |
| Stumble roll | stumbles if (frame count & 15) + 16 > `impact` (16-31) | stumbles if (`seed` & 15) + 10 >= `impact` (10-25) | stumbles if `randomd0(16)` + 16 > `impact` (16-31) |
| After a stumble | `nopuckb` = `$3C`, puck kept | `nopuckb` = `$3C`, puck kept | timer word `$40` = `$3C` |
| Team check counter | `tmchecks` + player `pchecks` + `ChkCnt` (skater hitter) | `tmchecks` only, clock running, hitter not a goalie | team word `$24`, hitter not a goalie, not highlight, clock running |
| `nopuck` on the faller | `$78` | `$78` | `$78` |
| Crowd | +`$12C` level, +15 excite if neither is a goalie | +`$12C` level, +15 excite on every fall | +`$1F4` level (cap `$3E8`), +15 excite |

Code. The 94G roll uses `HVcount & $F` (the frame counter), not the RNG; 94S uses `seed`. The 94G test is
`cmp impact(a2),d0 ; ble` (no stumble if the roll is at or below `impact`); the 94S test is `sbc impact ; bmi`
(fall if the roll is below `impact`); so 94S stumbles on a tie and 94G does not. The thresholds are in each game's
rating scale (see the rating-scale note above); they are not equated here.

The fall animation, when the hit is not against a wall (all three):

- Hit from the front (the direction to the hitter, minus the faller's `facedir`, plus 1, mod 8, is 0-2): fall back
  (`SPAfallback`). Otherwise fall forward (`SPAfallfwd`).
- Flip (`SPAflip`) instead of the forward fall: faller `facedir` & 3 = 0 (facing straight along an axis), hitter a
  skater, and hitter `checking` >= `$14` in 94G, >= `$0A` in 94S, >= `$0A` in 95 PC (the 94G constant is double,
  which matches the 0-30 scale of 94G ratings, settled in the rating scale note). 94G also requires that the faller is not already in a board fall. 95 PC
  does this only for a hit from behind and also opens the penalty-box door (`SetBoxDoorObject`).
- Crowd bench cheers: 94S starts a bench cheer (`StartBenchCheer`) for the hitter's bench on an open-ice fall and for
  the faller's bench on a board fall. 94G and 95 PC have no bench-cheer call in `FallDown`.
- 95 PC alone: object `10h` (the box door) can be "hit" and swings; the puck can hit a player (`h->SCnum == 0Eh`).

### Board checks and bench checks

A fall that pins the player against the boards plays a board animation (`SPAboardfront`, `SPAboardright`,
`SPAboardback`, `SPAboardleft`) with the speed across the wall set to 0. How each game decides it is on the wall:

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Wall test | `wallcollduringcheck` sets `pf3wall` on a2 (a real contact with the wall) | position only: |x| >= `$68` (sides), y >= `$112` (front) or y < -`$113` (back) | position only: x >= `$80` or <= -`$80` (sides), y >= `$EE` or <= -`$F2` (ends) |
| Hitter direction | decided from where a2 and a3 are in x/y (towards or away from centre ice), see below | sides: direction to hitter 5-7 (right wall) or 1-3 (left wall); front (d+2) mod 8 >= 5; back (d+1) mod 8 < 3 | right wall d >= 5; left wall d = 1-3; top (d+2) mod 8 >= 5; bottom (d+1) mod 8 < 3 |
| Near the net / corner | needs a2 beyond the goal lines (y > `$10C` or < -`$10C`) or |x| > `$68`; inside that box the fall is the open-ice one; goalies (position 0) skip the wall code | corners (y beyond `$F0` / -`$F6` on a side, or |x| > `$50` at an end): a corner fall along a circle of centre (+/-`$48`, +/-`$EA`) (`.27`, `FallDown.asm` lines 393-480; settled in Unverified / open, falls and injuries) | `NetCollide` near the nets (|x| >= `$60`, |y| >= `$CA`) and in the corners; it may pick the fall |
| Pins a2 to the wall | no (zeroes Xvel / Yvel) | yes: x set to `$82` / -`$82`, y set to `$128` / -`$128` | yes: from the `FallDown_pin*` tables by `facedir` |
| Mirrored by sprite flip | `attribute` bit 3 | `attribute` bit `$0800` | `attribute` bit 3 |
| Bench check (`SPAbenchcheckl/r`) | left wall |y| <= `$59`, right wall |y| <= `$38`; left case also runs arena animation 7 | left wall |y| < `$58`; x set to -`$82` | left wall, y in -`$54`..-`$0A` or `$27`..`$74` (two ranges; `SPAbenchcheckr` `1027h` / `SPAbenchcheckl` `1055h`, by sprite flip) |
| Crowd | +`$96` level, +10 excite; hitter starts `SPAcrosscheck`, velocity cleared | +10 excite, faller's bench cheers, +300 level | +`$64` level |
| Penalty from the board check | none | none | boarding: `AddPenalty(h, 0x18)` if the faller's `impact` > `$23`, else `0x14` |

Code. The 95 PC boarding call needs the faller not to be the puck carrier, the referee roll `checkagr(h)` <= 3
and a board fall. The 95 PC rules also skip a hit between two players of the same team and a hit by a goalie
(`h->position == 0`) for the wall and boarding logic. In 94G the board-check test is the actual wall bit, so a
player a few units from the boards is not board-checked; in 94S and 95 PC it is a coordinate band and does not need
a wall contact.

94G `FallDown` decides "towards or away from centre ice" in three y zones. Between the goal lines (a2 on the ice
proper) it compares the x difference of a2 and a3 against 0 and +/-3, depending on which side of centre a3 is; behind
a net (`.bnet1` / `.bnet2`) it compares the y difference. "Toward centre" falls as in open ice (`.7`); "away"
becomes a board check (`.playerpos`). Whether this gives the same results as 94S's direction table in play was not
measured (see Unverified).

### Option spec: fall and board-check style

A value `fall_style` of GENESIS, SNES or PC selects:

1. **Stumble:** the `stickhand` threshold, the roll range and its tie rule (the table above), `nopuckb` gating
   (GENESIS and SNES), and clock gating (SNES).
2. **Fall choice:** front-fall rule is the same; flip threshold and its extra conditions (GENESIS: not in a board
   fall; PC: hit from behind and the box door).
3. **Wall test:** GENESIS contact-based (`wallcollduringcheck`), SNES and PC coordinate bands with the numbers
   above. Rink-size differences mean PC bands cannot be reused in a console-sized rink.
4. **Bench check ranges:** per column above (the two PC ranges for left wall).
5. **Boarding penalty:** PC only (`0x18` / `0x14`, referee roll <= 3).
6. **Counters and crowd:** the `tmchecks` rule per column (94G also keeps `pchecks`); crowd numbers are cosmetic
   and can be one table.
7. **Test:** drive a skater at 20 hits per style against a wall at several y values and assert board animation id,
   bench-check id and boarding penalty (PC only); assert stumble frequency over 10,000 hits at `stickhand` just
   below and above the threshold.

## Goalie interference (`checkint`)

Scope: the rule that knocks down a skater who runs into a goalie, and the interference penalty. Files: 94G
`src/engine/collide94.asm` (`checkint`, `.ci`); 94S `src/routines/collide/checkint.asm`; 95 PC
`src/engine/checking/checkint.c`. All three call `.ci` / the loop body for both orders of the colliding pair; the
first player must be a goalie (`position` = 0). 94G and 94S call it from `checkcx` / `checkplcoll`; 95 PC from the
collision code (header comment in `checkint.c`).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Exit when the clock is stopped | yes (`gmclock`) | yes (`gmclock`) | yes (`gmode` bit 0) |
| Skater counts if | carrying the puck, or `impact` > `$19` | carrying the puck, or `impact` >= `$1A` | carrying the puck, or `impact` > 25 |
| and | `impact` > 2 | `impact` >= 3 | `impact` > 2 |
| Skater falls (`FallDown`) | yes | yes | yes |
| Goalie's `impact` for a penalty | > `$1E` | >= `$1F` | > 30 |
| Skater already penalised | no call (`pf2pen`) | no call (`pf2pen`) | no call (`pflags2` bit 4); also no call for object 16 or a skater off the ice (`tmpdst` <= -3) |
| Who can be called | a CPU-team skater, or a pad team's joystick-controlled skater (`pfjoycon`) | any skater | any skater |
| Where | goalie in its crease: y from `$EF` to `$10A` toward its own goal (`pfgoal`), |x| <= `$14` | no position test; goalie flag bit 2 (`goalieflags` & 4) must be clear | goalie at least `$A0` from the centre line in y, and a goalie byte (`+6`, bit 2) clear |
| Impact floor of the last collision | none | none | `lastimpact` >= 8 (>= 10 if the skater carries the puck) |
| Roll | `randomd0(40 - aggr)` <= 4 | `randoma8(20 - aggr)` < 2 | `randomd0(20 - aggr)` <= 2 |
| Not in highlights | yes (`gmhl`) | yes (`gmhl`) | yes (`gmode` bit 4) |
| Penalty number | `$22` (`PenInterference`) | `$26` (`PenInterference`) | `0x11` |

Code, with the registers of the 94S routine traced (`x` = skater, `y` = goalie after the swaps). At aggression 10
the three call odds are 5/30 = 17 %, 2/10 = 20 % and 3/10 = 30 % per qualifying contact; in 94G the interference roll is `randomd0(40 - aggress)` with a call at 4 or less (`collide94.asm` lines 340-348), 5 / (40 - aggress): 5/30 = 17 % at a stored value of 10 (rating 2), 5/25 = 20 % at 15 and 5/36 = 14 % for a rating 4 (stored 4) — the doubled-scale equivalent of aggression 20 is never reached because of the `aggress` wrap (see the aggression roll). 94G's `.ci` comments call the goalie
check "needs a3 in the crease area", but the code tests `Ypos(a2)` and `(a2)`, the goalie's, not the skater's;
the table follows the code. In 94G the skater's team decides the joystick rule: a skater on a pad-controlled team (`cont1team` /
`cont2team` equals its team) can be called only if it is the joystick-controlled skater (`pfjoycon`); a skater on a
CPU team can be called whichever it is (read from the branch order in the same lines).

In 94S the flag tested here is `goalieflags` value 4: set while the goalie is outside the crease box, see [94S goalie flags](#94s-goalie-flags). In 95 PC the byte tested in `checkint` is not a flag: `Ypos` is a 32-bit field at `+4`, so `+6` is the low byte of the goalie's integer y, and `test byte [ecx+06h], 4` (`checking.asm` line 1214) is `(y & 4) == 0`. Interference is suppressed when that bit of his y is set, which in practice is a position-dependent coin flip over 4-unit bands; there is no crease or x test in 95 PC (only |y| >= `$A0`). 94G tests the crease directly (`collide94.asm` `.checkcrease`: y `$EF`-`$10A`, x within `$14`) and has no flag byte.

### Option spec: interference style

A value `interference_style` of GENESIS, SNES or PC selects:

1. **Qualifying contact:** impact floors (the three rows above; the 94S and 95 PC rows differ from 94G only by
   `>` against `>=`, so one threshold set covers SNES and PC if the compare is written the same way).
2. **Penalty gate:** GENESIS crease box and joystick rule; SNES goalie-flag rule; PC y-distance rule and
   `lastimpact` floor.
3. **Roll:** the three formulas; penalty id per game.
4. **Test:** with a seeded RNG, replay 10,000 skater-into-goalie contacts per style at aggression 0 and 10 and
   assert the call rate against the table; assert that a goalie outside its crease (GENESIS) or flagged (SNES)
   never draws a call.

## Injuries

Scope: how a hit injures a player, what the injury costs, and how long he is out. The fall animations that start it
are in [Falls, board checks and fights](#falls-board-checks-and-fights). Files: 94G `src/engine/collide94.asm`
(`FallDown` tail, `setInjuryType`), `src/ui94.asm` (`getFgtbyte`, `chkFgtBit1`), `src/engine/hockey94.asm`
(`CheckInjury`), `src/engine/scoreboard94.asm` (`reenergizeteam`), `src/engine/setup94.asm` (`ShowInjuryBox`); 94S
`src/routines/collide/{FallDown,setInjuryType,ResetBench}.asm`, `src/routines/setup/PeriodOver.asm`; 95 PC
`src/engine/bodycheck/FallDown.c`, `src/engine/pass/checkob.c` (`setInjuryType`), `src/engine/control/findpc.c`
(`reenergizeteam`).

### The trigger

The check runs only when the player who falls is the puck carrier, so only a hit on the carrier can injure.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Option | none (always on) | none (always on) | `gameopts` bit 4 (`optbit4`, the injuries switch; the name is not in the code) must be set |
| Not in | highlights | highlights, shootout (`OptPlayMode` = 4) | highlights, penalty shot (`penshotplayer` >= 0) |
| Clock | must be running | must be running | must be running (`gmode` bit 0 clear) |
| Hitter | a goalie can injure | a goalie cannot | a goalie can |
| Fall | `SPAfallback` | `SPAfallback` | `SPAfallback` |
| Facing | `facedir` & 3 = 0 | `facedir` & 3 = 0 | `facedir` & 3 = 0 |
| Already out | not `pf2pen` | not `pf2pen` | `pflags2` bit 4 clear |
| Roll | `randomd0($A0)` <= `impact` | 2 x `randoma8(150)` < `impact` | `randomd0($A0)` <= `impact`, `$C8` if the faller is human (`pflags` bit 3) |
| Chance | min(1, (`impact` + 1) / 160) | ceil(`impact` / 2) / 150 | min(1, (`impact` + 1) / 160), / 200 for a human |
| Extra | none | puck loose, hitter's speed reversed and halved | `CanRemovePlayer` (a replacement must exist) |

Code. The 94S comment calls the roll "random 0-298" and the test is `sbc impact ; bpl` (no injury if the roll is
at or above `impact`). 95 PC has a second route: the puck object (`h->SCnum == 0Eh`) hits a player from the side
(directions 3 or 7), the same gates apply, and the roll is `randomd0($C8 or $A0)` <= `$14`, with
`AddPenalty2(h, 0xA)` on the puck. The decompiled frame test for that route reads
`h->frame > 0x44F || h->frame > 0x467`; the EXE has both compares (`bodycheck.asm` lines 551-554), so the second clause is real code that can never decide, and the route needs the puck's frame at or below `0x44F` whatever the header comment ("outside its 450h-467h frames") says (settled, see [Unverified / open](#unverified--open)).

### The penalty on the hitter

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Hitter is a goalie, or penalties off | `AddPenalty2($14)`, the `PenNoText` stoppage | `AddPenalty2($16)` (`PenNoText2`) | `AddPenalty2(0xA)` |
| Penalties on, skater hitter | roughing (`$12`) plus `Stop4Pen` | `PenRoughing2` (`$14`) plus `Stop4Pen` | `0x17` if the hitter faces the faller from behind (both facing within 2 of the hitter's `facedir`), else `9`; both need room in the hitter's box (`PBnum` < 8) and a removable hitter; then `Stop4Pen` for the free slots |
| Option tested | `OptPen` | `OptPen` | `gameopts` bit 0 (`optbit0`, unnamed in the code; the penalties switch, also tested by `AddPenalty.c`) |

Code. 94G and 94S start `InjCntDown` = 4 (seconds); 94G `CheckInjury` runs once a second and, at zero, shows the
injury box (`ShowInjuryBox`: "Injury to:" + player + "Out for period" or "Out for game"). 95 PC posts a game-log
event (`PostInjuryEvent`: side, number, kind, minutes and seconds into the period) and removes the player from the
lines (`RemoveFromLines`); 95 PC shows no separate injury box: `PostInjuryEvent` queues the event and `BuildEventLines` rebuilds the game-log text lines, then `CloseTextOverlay` (`PostInjuryEvent.c`).

### Severity and return

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Status set | `tmpdst` = `$FFFD` (period) or `$FFFC` (game) | `TMPDOUT` (`$FFFD`) or `TMPDINJGAME` (`$FFFC`) | -3 (period) or -4 (game) |
| Game injury when | the hitter's `fighting` byte (checking field, even, 0-14) is 6, 10, 12 or 14 | 1 time in 8 (`randoma8(7)` = 0) | `randomd0(roster byte `+0Fh` + 8)` > 6 and `lastimpact` > `$2D` |
| Sound, crowd | sfx `$0D`, crowd +`$12C`, excite +`$1E`, screen locked on him | stream sound 4, crowd +`$12C` (held 60 frames), excite +30, screen locked | sfx `A1h`, crowd +300 (cap 1000), excite +30, screen locked |
| Back after the period | `reenergizeteam` turns `$FFFD` into bench (`$FFFE`); `$FFFC` stays out | `PeriodOver` turns `TMPDOUT` into bench; `TMPDINJGAME` stays out | `reenergizeteam`: -3 goes to bench; -4 stays out |
| Replacement | from the `sublist` (the "replace injured or penalized players" loop in `collide94.asm`) | `TryAddPlayerToList` / `SetPlList` skip `TMPDOUT` and `TMPDINJGAME` | `findpc.c` list builder skips `tmpdst` <= -3 |
| Reset by | intermission (`SetupTeamForIntermission`) | period change | period change and game start: `reenergizeteam` from `SetupTeamForIntermission.c` line 17, `FadeOutPalCycle.c` lines 101-104, `StartHL2.c` lines 137-143 |

Code. In 94G the severity depends on the hitter's rating field, the only deterministic rule; in 94S it is a flat
one in eight; in 95 PC it depends on the injured player's own roster byte and on the force of the last collision.
The 94G `getFgtbyte` / `chkFgtBit1` test is `fighting / 4` = 0 gives a period injury, 3 gives a game injury and 1 or
2 gives a game injury only when bit 1 of the byte is set (6 and 10); the source comment lists "2, 6, A" but 2 gives
0 and exits first.

### Option spec: injury style

A value `injury_style` of GENESIS, SNES or PC selects:

1. **Trigger:** the three rolls above; SNES shootout and goalie-hitter exclusions; PC option bit and
   `CanRemovePlayer`.
2. **Hitter's penalty:** per the table (the 95 PC "from behind" rule is PC only).
3. **Severity:** GENESIS from the hitter's checking field, SNES 1/8, PC from roster byte and `lastimpact`.
4. **Return:** all three bench a period injury at the next period and keep a game injury out; the port only needs
   one rule if the status value is a shared enum.
5. **Test:** seeded RNG, 10,000 carrier falls per style; assert the injury rate at `impact` 20, 40 and 60 against
   the table, that a goalie hitter injures only in GENESIS and PC, and that a game injury never returns.

## Fatigue and line changes

Scope: the energy value of each player (`tmpde`, full = `$1000`), what drains and restores it, what it does to
speed, the three line-change modes, and how the computer picks a line. Files: 94G `src/engine/logic94.asm`
(`playeracc` tail at "energy drain", `burst`, `SetLCmode`, `chk4lc`, `CompLine`, `SetFaceoffComputerLine`),
`src/engine/hockey94.asm` (`RestoreBenchEnergy`), `src/engine/scoreboard94.asm` (`reenergizeteam`,
`SetupTeamForIntermission`), `src/front/optsetup94.asm` (`SetupStart`); 94S
`src/routines/logic/skating/{playeracc,burst}.asm`, `src/routines/hockey/{RestoreBenchEnergy,periodicevents}.asm`,
`src/routines/logic/computer/chk4lc.asm`, `src/routines/logic/lines/CompLine.asm`; 95 PC
`src/engine/skate/EvadePlayers.c` (`playeracc`), `src/engine/pass/checkob.c` (`burst`, `chk4lc`),
`src/engine/hockey/RestoreBenchEnergy.c`, `src/engine/autolines/{CompLine,AvgCline}.c`,
`src/engine/linechange/SetLCmode.c`.

### The three modes

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Setup choices | On, Off, Auto (`LineChangeValues`) | Off, On, Automatic | on or off (`gameopts` bit 2, `linechanges`); no Auto found |
| Stored as | `OptLine` 0 = On, 1 = Off, 2 = Auto | `OptLine` 0 = Off, 1 = On, 2 = Auto | `gameopts.linechanges` |
| Auto | `SetupStart` copies `OptLine` to `TmpOptLine2`, clears `OptLine` to 0 and sets `sflags7` bit 4: fatigue and lines run as On, with the changes below | `OptLine` = 2 tested directly | none |
| Manual change | `SetLCmode` (carrier holds A, `aholdtimer`) needs `OptLine` = 0 and `sflags7` bit 4 clear, so not in Auto | `SetLCmode` needs `OptLine` = 1 and the team's `tmflags` bit 3 clear (`SetLCmode.asm`); called from `doinput` and `puckfaceoff` | `SetLCmode` needs `linechanges`, team not already in line-change mode |
| Computer team | changes at faceoffs (`SetFaceoffComputerLine`) when On and the computer controls it; in Auto the computer changes for both teams | `puckfaceoff.asm` calls `CompLine` when `OptLine` is 1 or 2 and no pad owns the team (`cont1team`..`cont5team`); with `OptLine` = 2 it also calls it for a team with pads (`.5` / `.6`), so Auto changes lines for the human teams too | `puckfaceoff.c` calls `CompLine` at faceoffs |
| Off | no drain, no recovery | no drain, no recovery | no drain, no recovery |

Code. In the 94G line editor (`CopyTeamLines`, `setup94.asm`) Off and Auto use line 1 (the no-line-change line) and
lines 3-8, On uses lines 2-8. In 94G the Auto branch (`bset #4,(sflags7)`) is the only place the bit is set that
was found; every other test of the bit is
a `btst`. What Auto does in 94G is therefore: no manual line-change box (`SetLCmode`, `SetFaceoffComputerLine`,
`chk4lc` all check bit 4), the computer changes lines for both teams at faceoffs (`.dochange`), and speed and burst
use energy `$1000` regardless (`playeracc` and `burst` set `d0` = `$1000` when the bit is set). The drain still runs
(`OptLine` = 0). 94S Auto: `playeracc` and `burst` use a fixed `$1000` for the speed class, the drain still runs,
and `burst` still charges `$CC`. 94S Auto does switch lines for the human teams (see [Faceoff line-change flow](#faceoff-line-change-flow-and-the-box-input)).

### Drain, burst cost and recovery

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Drain trigger (inside `playeracc`, so only while accelerating) | when `HVcount` & `$7F` = 0, about 1 call in 128 (beam counter) | when `seed` & `$3F` = 0, 1 call in 64 | `randomd0(128)` = 0, 1 call in 128 |
| Drain amount | `$21` (33) | `$21` (33) | `$28` (40) |
| Below `$C00` after the drain | stored | stored | stored (floor 0) |
| `$C00` or more | + `endurance` / 2 (+ 1 when `endurance` is odd and `Vcount` bit 0 is set) | + `endurance` | + `endurance`, capped at `$1000` |
| Who | any player, clock state not tested | any player, clock state not tested | not the referee, not goalies, clock running |
| Burst cost (check button) | `$CC` | `$CC` | `$CC` (floored at 0) |
| Burst speed | `energy` >> 7 along `facedir`, in `dirtab` units | `energy` x `$233` >> 16 (about `energy` / 117) | `energy` >> 7 |
| Bench recovery per second | + 9 (`RestoreBenchEnergy`, `tmpdst` = `$FFFE`) | + 10 (`tmpdst` = `TMPDBENCH`) | + 8 (`tmpdst` = bench) |
| Intermission | all players to `$1000`; period-injured go to the bench | same, through `reenergizeteam` and `PeriodOver` (`TMPDOUT` to bench) | `reenergizeteam` to `ENERGYMAX`; -3 to bench |
| Other `tmpde` writes | none found | none found | box exit `$800` (`assboxenter`), Stanley Cup `$300` (`assstanley`) |

Code. "Per second" is the once-a-second pass of the game loop (every 24 steps: `lldisp` is reloaded with `$18` in
94S and in 95 PC `hockey.asm`; 94G's `RestoreBenchEnergy` comment says "called once per second"). The 94G drain test
uses the beam counter `HVcount`, so its per-frame odds depend on the display; the port needs a fixed rate. The
recovery per call is 9, 10 and 8 on the same `$1000` scale, so recovery runs at about 0.22 %, 0.24 % and 0.20 % of
full per second. 94G `reenergizeteam` skips `$FFFC` (game injury) and `RestoreTeamEnergy` has a skip that can never
be true (the comment says so).

### Energy and speed

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Speed class | (`legspd` / 2) x `energy` / `$1000` (0-15 table index) | `legspd` x ((`energy` / 2 + `$800`) / `$1000`), so a drained player keeps at least half ; with line changes on Automatic (`OptLine` 2) the energy is fixed at `$1000` (`playeracc.asm` lines 117-121), so every skater is at his full class | `legspd` x `energy` / `$1000` (the table index) |
| Lowest class | 0 (energy 0) | half of the full-energy class | 0 (energy 0) |
| Odd `legspd` | the odd class is rounded halfway to the next (class < 15) | no halving: `legspd` x 16 x (`energy` / 2 + `$800`) >> 16, so every `legspd` value is its own class (`playeracc.asm` lines 115-138) | no halving: `legspd` x `energy` >> 12 (`EvadePlayers.c` line 247) |
| Max speed table | `MaxSpeed`: ((n + 20) x 275)^2, 16 entries: 5500 to 9625 | ((n + 20) x 261)^2 (`data/tables/MaxSpeed.asm`): 5220 to 9135, 5 % below 94G | ((n + 20) x (270 - 2n))^2 (`game_saveload.asm` line 507, decoded): 5400 to 8400, so a flatter curve: the fastest class is 13 % below 94G |
| Other effects of energy | none found | none found | scales pass speed (`dopass.c`) and the pass-lane checks (`PassLaneChk.c`), by `energy` x `stickhand` >> 12 |

Code, with the 94S numbers read from `Mul16x8U` use and not run. The 94G and 95 PC `legspd` values differ in scale
(94G halves it, 95 PC does not), which follows from the 0-30 rating scale of 94G (rating scale note); the 94S index arithmetic was read to the
`MaxSpeed` lookup only.

### Computer line changes in play (`chk4lc`)

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Off in | Auto (`sflags7` bit 4), line changes Off | `OptLine` = 2 (Auto) or 0 (Off) | line changes off |
| Puck | between centre ice and the attacking blue line: y 0 to `$58` toward the goal the carrier shoots at | same, 0 to `$57` | same, 0 to `$4E` (the 95 PC header says "own half"; the sign test is the same as 94G's) |
| Roll | 1 in 4 (`HVcount` & 3 = 0) | 1 in 4 (`seed` & 3 = 0) | `randomd0(4)` = 0 |
| Not when | already in line-change mode | already in line-change mode, penalty shot active | line-change mode, penalty shot live, `gameclock` < 15, shortest penalty < 15 (unequal teams) |
| Energy test | average line energy (`AvgCline`) <= `$C00` | average line energy <= `$C00` | skipped when the coach flag (team byte `+$D4`, bit 6) is set; else average <= `$F33` when the teams are unequal, otherwise the coach-mode limit (+`$D6`), and <= `$800` while `gameclock` is 15-29 |
| After | `CompLine`, `setpersonel`, then `CompShoot` | same | same |

Code. The line is picked by `CompLine`. 94G: with unequal skater counts it takes the pair of lines 3-4 (more
players) or 5-6 and the one with the higher energy; with equal counts it walks a table of line orders indexed by
the other team's current line and the score in the third period (rows: tied, leading, trailing), taking the first
line with energy above `$C00`. 94S: same opening and the same tables (see [CompLine tables](#faceoff-line-change-flow-and-the-box-input)). 95 PC: unequal counts use lines 4 or 6
and the next if its energy is higher and the first is under `$F33`; otherwise it walks four candidates in
`coachlinetab`, chosen by a coach mode, and keeps the freshest one whose energy is within the coach limit
(`UpdateCoachModes` sets `coachenergy`; `$CCC` appears as its reset value). The 95 PC coach modes are an addition
the consoles do not have.

### Faceoff line-change flow and the box input

**Faceoff flow (all three).** At each faceoff, once `ReturnGoalies` has run, a team that has a pad gets the line change
box and a countdown: home 600 steps (`$258`, `temp1`), visitors 360 steps (`$168`, `temp2`), counted down by the step
count `d7` (94G `UpdateFaceoffLineChangeTimer`, 94S `.t2xxx`, 95 PC `StartFaceoffLineChange.c`). The box owner is the
pad's player (`c1playernum`, `c2playernum` in 94G). When the timer runs out the box closes with choice 0 (`lcfound`
with `d2` = 0 in 94G and 94S); in 95 PC the highlighted choice is taken only on a button press, and the box otherwise
expires through `lctimer` (see below). No box is opened in a penalty shot (94S tests `penshot` / `penshotlive`; 94G
`check4bench`; 95 PC no line change), at the start of a period (94S `newperiod`) or with line changes Off. In 94G and 94S
the rink goes back to the vertical view for a human team (`ClrHor`). Computer teams change in two steps: the visitors first (94S `.3`, 94G `SetFaceoffComputerLine` with d0 = 2), the home team
once both boxes have closed (94S `.9`, 94G `WaitForFaceoffLineChanges` with d0 = 1).

**Box input.**

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Open | carrier holds A until `aholdtimer` ends (`SetLCmode`), or the faceoff flow | `doinput` or the faceoff flow | `doinput` and the faceoff flow, through `RequestLineChange` |
| Choices | A, B, C (bits 6, 4, 5 of the new presses) = rows 0, 1, 2 (`lineinput`) | Y, B, A = rows 0, 1, 2; Select (`$2000`) leaves with no change (`lineinput.asm`) | one button (bit 6): takes the highlighted choice; `lcsel` steps every 60 frames (`lctimer` `$3C`), mod 4 (mod 2 above line 3), `lcline` steps through `linenext`; blinks every 12 frames |
| Row to line | `getlchoice`: `.tab` index = choice + 3 x `tmline` (+21 when the counts differ, +42 when own has fewer); `$FF` = no line | the same table (byte for byte) | `lchoicetab`: choice + 4 x `tmline` (+32 bytes = `$20` when counts differ, +64 when own has fewer) |
| Counts compared | `tmap` of the other team minus own (negative = own has more) | the same | `op->tmap - tm->tmap` (positive = own has fewer) |
| Skate while boxed | `doplayeracc` | `doplayeracc` (if `pfjoycon`, not locked) | `doplayeracc` |

Choice tables by `tmline` (each cell gives the line for the 3 or 4 choices):

| Counts | 94G and 94S (tmline 0-6, choices 0-2) | 95 PC (tmline 0-7, choices 0-3) |
|---|---|---|
| Even | 0: 0 1 2; 1: 1 2 0; 2: 2 0 1; 3-6: 0 1 2 | 0: 0 1 2 3; 1: 1 2 3 0; 2: 2 3 0 1; 3: 3 0 1 2; 4-7: 0 1 2 3 |
| Own more players | 0-3, 5, 6: 3 4 -; 4: 4 3 - | 0-4, 6, 7: 4 5 - -; 5: 5 4 - - |
| Own fewer | 0-5: 5 6 -; 6: 6 5 - | 0-6: 6 7 - -; 7: 7 6 - - |

In 95 PC, `lcfound` also steps `tmlcnt` mod 3 for lines below 4 and redraws the panel only when the line changed. The 95 PC
`linenext` comment names the lines 4-5 pair "PK" and 6-7 "PP", the opposite of `getlchoice` (own more players is the row
with lines 4-5) and `CompLine` (`diff` > 0 picks line 4); the code is taken as the rule.

**CompLine tables (computer team).** Common to all: the team's own on-ice count `tmap` against the other's decides.

| Case | 94G | 94S | 95 PC |
|---|---|---|---|
| Own more | line 3 or 4, whichever has the higher `getlinee` energy (ties 3) | same | line 4, then 5 if its energy is higher and line 4 is under `$F33` |
| Own fewer | line 5 or 6, same rule | same | line 6, then 7, same rule |
| Equal, home | row by the opponent's `tmline`, rows (tied / leading / trailing in the 3rd period only): 0 1 2 0 1 0 1; 2 0 1 2 0 2 0; 0 1 0 0 1 0 1; taken if its energy is above `$C00` | same rows, taken if energy >= `$C01`; but a home team with `OptLine` = 2 and pad 1 on it skips this and uses the visitors rule | coach tables by mode (below) |
| Equal, visitors (and home when the row fails) | try up to 3 lines in order tied 0 1 2, leading 0 2 1, trailing 0 1 0; the first with energy above `$C00`, else the last tried | same lists; the first with energy >= `$F34`, else the last tried | coach tables |
| Third period | only the 3rd period (`gsp` = 2) uses the leading and trailing rows | same | coach mode only |
| Unequal teams | no energy floor; fresher of the pair | no energy floor | the pair test above |

95 PC coach tables (`coachlinetab`, rows of 4 bytes indexed by current line; byte `+D5` = coach mode; `FF` ends the
row; the first candidate with energy above the limit at `+D6` stops the walk, otherwise the freshest candidate wins):

| Mode | Table | Rows (current line 0, 1, 2, 3 ...) |
|---|---|---|
| 0 | `CoachRotateFour` | 2 1 0 3 / 0 3 2 1 / 3 2 1 0 / 1 0 3 2 |
| 1 | `CoachRotateThree` | 1 2 3 - / 2 0 3 - / 0 1 3 - / 0 1 2 - ; second block (used when bit 7 of `+D4` is set, `line` + 4): 1 2 3 - / 2 0 3 - / 3 0 1 - / 0 1 2 - |
| 2 | `CoachRotateThreeTop` | 2 1 0 - / 0 2 1 - / 1 2 0 - / 1 0 2 - |
| 3 | `CoachRotateFourEven` | 2 1 0 3 / 0 1 2 3 / 3 2 1 0 / 1 0 3 2 |
| 4 | `CoachRotateFourMixed` | 2 1 0 3 / 0 1 3 2 / 3 2 1 0 / 1 0 3 2 |
| 5 | `CoachRotateThreeEven` | 2 1 0 - / 0 1 2 - / 2 1 0 - / 1 0 2 - |
| 6 | `CoachSpecialUnits` | 5 4 - - / 4 5 - - / 4 5 - - / 4 5 - - (lines 4-5 only) |
| 7 | `CoachRotateTwo` | 1 0 - - / 0 1 - - / 0 1 - - / 0 1 - - |
| 8 | `CoachRotateTwoDeep` | 1 2 - - / 2 0 - - / 0 1 - - / 0 1 2 - |
| 9 | `CoachRotateFourShort` | 1 2 3 - / 2 3 0 - / 3 0 1 - / 0 1 2 - |

`CoachRotateThreeShort` is in the data and no `coachlinetab` entry points at it. When the 95 PC coach rows are not
needed, the consoles' fixed tables above are the closest port.

### Option spec: fatigue style

A value `fatigue_style` of GENESIS, SNES or PC selects:

1. **Mode set:** GENESIS and SNES three modes (Off, On, Auto) with the flag rules above; PC on or off only.
2. **Drain:** amount (33 / 33 / 40), rate (1 in 128 / 64 / 128 per accelerate call), endurance add-back
   (half / full), PC exclusions (goalies, clock stopped). The port should key the rate to its own step so it does
   not depend on a display counter.
3. **Recovery:** 9, 10 or 8 per second on the bench; intermission refill.
4. **Speed from energy:** the three formulas; SNES keeps a half-speed floor.
5. **Burst:** cost `$CC` in all three; speed constants (SNES `$233`, others `>> 7`).
6. **Computer changes:** `chk4lc` conditions per column; `CompLine` per game (PC coach modes only in PC style).
7. **Test:** run 60 s of a skater accelerating at `legspd` just below the table step and assert energy after 60 s
   against the drain constants; assert that Off style has no drain, and that Auto never opens the change box.

## Faceoffs

Scope: who wins the draw, where the puck goes, and (in [Stance and formations](#stance-and-formations)) the stance
input and the player formation. The referee's drop is in the "After" row below (only 95 PC moves him: assignment `1Fh`, `refXvel` +/-`$500`). The box at a faceoff: 94S `SeatPenaltyBox` (called from `puckfaceoff2`, skipped in penalty shots and shootouts) puts every boxed player straight onto his box spot (x `Sideline`, y from `PenBoxSpot`) and gives him `assdopen`; 94G has no such step: the penalized player skates to the box (`logic94.asm` lines 2440-2464: skate to `temp3`/`temp4`, slide in at `Xvel` `$1000`, hop with `SPAwallright`, then `assdopen`). `assdopen` does the same in 94G and 95 PC (`assdopen.c`; 94G packs both teams in one `PBnum` byte, +`$10` home, +1 away): +1 to the team's `PBnum`, position set negative. Files: 94G `src/engine/logic94.asm` (`puckfaceoff2`, `updatefaceoff`, `Endfaceoff`,
`.ftab`); 94S `src/routines/logic/puck/Endfaceoff.asm`; 95 PC `src/engine/referee/assrefwhistle.c` (`Endfaceoff`, 4DA7B),
`src/data/engine/game_saveload.asm` (`Endfaceoff_ftab_m1`) and `src/engine/faceoff/puckfaceoff.c`.

### Who wins

In all three, each side's faceoff stance gives a frame index 0, 8 or `$10` through a 3-entry table (`.ftab`,
`.14`, `Endfaceoff_ftab_m1`: 0, 8, `$10`, repeated for the second side). The two entries are the records of the two
centres (`fofdata2`, two records, with the stance in the frame field). The odds number `d2` starts at `$10`.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| `d2` | `$10` - stance(first) + stance(second) | `$10` - stance(first) + stance(second) | `$10` - stance(home) + stance(away) + away centre's rating byte - home centre's rating byte |
| Roll | `randomd0($21)`, 0-32 | `RandomWord` & `$1F` + 1, 1-32 | `randomd0($21)`, 0-32 |
| Second record (visitors) wins when | roll < `d2` | roll (1-32) < `d2` | roll < `d2` |
| Chance for the second | `d2` / 33 | (`d2` - 1) / 32 | `d2` / 33 |
| Ratings used | none | none | yes: byte `+13h` of each centre's 14h-byte attribute record (`hmplattr_b13` / `awplattr_b13`, the skaters with position 4) |

Code. With equal stances `d2` = `$10` and the draw is 16/33 (94G, 95 PC with equal ratings) or 15/32 (94S) for the
second side. The stance values 0, 8 and `$10` change `d2` by up to 16. The header comment of the 95 PC routine calls
the byte "faceoff rating"; the byte is the Faceoffs rating (`Endfaceoff` reads it, see the faceoff bullet under Unverified / open). The 94G and 94S rolls differ by
one count, which is below any measurable effect; a port can use one formula unless it wants bit-exact replays.

### Where the puck goes

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Winner's direction | joystick direction (`fodir1` home, `fodir2` visitors) if given, used 3 times in 4 | same | same (`randomd0(4)` = 0 replaces it) |
| Otherwise | random of five directions around the y axis (`randomd0(5)` - 2, mod 8), turned round for the home winner | same (`randoma8(5)`) | same, mirrored by the sign of the y speed |
| 3-in-4 source | `HVcount` & 3 | `seed` & 3 | `randomd0(4)` |
| Puck velocity | `dirtab` x 32, y plus or minus `$800` | same | same |
| Random lift | `randomd0($800)` | `RandomWord` & `$7FF` | `randomd0($800)` |
| Puck is touched by | nobody | the centre of the team the puck is heading to (`.13`, `a2touchpuck`), if found | `lasttouch` is set to the winning centre |
| After | `pucknorm` | `pnorm` | `pucknorm`; referee takes assignment `1Fh`, `refXvel` = +/-`$500` |
| Sound | `SFXpuckice + 3` | sfx 7 | sfx `ABh` |

Code. Only 95 PC rates the centres. 94S and 95 PC also record the draw winner (94S through `a2touchpuck`,
95 PC through `lasttouch`), so the winner gets the puck-touch credit; 94G records no touch here. In 94S `a2touchpuck` only records the touch (`ltx`, `lty`, the last-touch list for assists, then the offside and icing checks); it does not set `puckc`, so the draw gives no possession, the puck is loose as in 94G.

### Option spec: faceoff style

A value `faceoff_style` of GENESIS, SNES or PC selects:

1. **Odds:** `d2` from stances; PC adds the centre rating difference (needs the roster byte `+13h`; without it the
   term is 0).
2. **Roll range:** 33 values (GENESIS, PC) or 32 (SNES).
3. **Direction and speed:** identical in all three; the 3-in-4 source is just a seeded RNG draw.
4. **Touch credit:** SNES and PC give the winner the touch, GENESIS none.
5. **Test:** 20,000 draws with equal stances: second side wins 16/33, 15/32 and 16/33; PC with a rating gap of 5
   shifts the chance by 5/33.

### Stance and formations

Files: 94G `src/engine/logic94.asm` (`faceoffinput`, `assfaceoffpl`, `puckfaceoff2` with `.apl` and `.ptab`); 94S
`src/routines/logic/controls/faceoffinput.asm`, `src/routines/logic/assignments/assfaceoffpl.asm`,
`src/routines/logic/puck/puckfaceoff2.asm` (`.19`, `.20`, `.21`); 95 PC `src/engine/input/faceoffinput.c`,
`src/engine/puckcarrier/assfaceoffpl.c`, `src/engine/faceoff/puckfaceoff.c`, `src/data/engine/game_state.asm`
(`apl`, `puckfaceoff2_ptab`).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Human input | the stick direction goes to `fodir1` / `fodir2` by end every frame; B starts the draw (`SPAfaceoff`), otherwise the ready stance (`SPAfaceoffr`) | the same (B = `$8000`) | the same, plus: B before the drop timer `pucktemp1` is 11h or more gives `SPAfaceoffpoke`, from 11h down `SPAfaceoff` and the player is frozen (`pflags` bit 5); `temp5` counts down to the ready stance while B is not pressed |
| Computer centre's draw | decides once, when the faceoff opens: if the drop timer (`temp1` of the puck) is over `$10`, 1 in 8 draws at once and 7 in 8 stand ready (`SPAfaceoffr`); at `$10` or under, always draws | the same rule (`RandomWord` & 7 = 0 draws) | a wait counter `temp5` is set at the start: 40 for the home side, 20 + `randomd0(10)` for the visitor; he stands ready until it runs out unless the drop timer is over `0x10` with a 7 in 8 roll, else he draws |
| Frame for the big faceoff sprite | `SPAnum` / 4 + 1, +3 when right-handed (`fofdata2`, +4 for the visitor) | the same | frames `0x169` / `0x16E` give 2, `0x16A` / `0x16F` give 3, else 1; +3 when right-handed; sound `0x9E` + side on the last count |

Code. The source comments on the 94G and 94S computer-stance code say "1 in 8 take the alternate stance"; the code does
the opposite (7 in 8 take the ready stance while the timer is over `$10`). Because the roll is taken once, a
computer centre has no frame-by-frame chance of drawing early in 94G and 94S. The 95 PC wait counter makes the home
centre draw 20 steps after the visitor on average (home 40, visitor 20 to 29), and the countdown runs once per finished animation, not once per frame, so it does reach zero (settled in Unverified / open; the length of one loop in steps was not read, so the wait in seconds is not given).

Formation. The 6 skaters (or 5, or 4 when someone is in the box) are placed at slots from a table indexed by the
number on the ice:

| Players on ice (`tmap`, the goalie or the extra skater counts) | Position 1 to 6 to slot (94G `.apl`, 94S `.19`, 95 PC `apl`; the same) |
|---|---|
| 6 | 1, 2, 3, 4, 5, 6 |
| 5 | 1, 5, 3, 4, 2 |
| 4 | 3, 5, 1, 4 |

| Slot (x, y offset from the spot, home side at the bottom; negated for the other) | 94G and 94S | 95 PC |
|---|---|---|
| 0 goalie | (0, -250) | (0, -220) |
| 1 | (-35, -50) | (-35, -45) |
| 2 | (35, -50) | (35, -45) |
| 3 | (-50, -10) | (-52, -10) |
| 4 centre | (0, -15) | (0, -8) |
| 5 | (50, -10) | (52, -10) |
| 6 | (0, -60) | (0, -55) |

Code. After the offset, the first three slots, 0 to 2 (94S: `d4` below 9, 4 bytes a slot; 95 PC: the doubled index 4 or less; 94G: the slot
offset `d4` = slot x 4 is 8 or less, `logic94.asm` lines 6128-6142, read line by line and the same) are pulled toward the faceoff spot by `fox` / 4 in x, and by `foy` / 8 in y when the spot is on the other side of the slot.
Then the spot (`fox`, `foy`) is added. Each skater faces the direction from the puck to himself and starts the glide
animation. 94S has a penalty-shot formation (`.20`: everyone at slot 4). 95 PC shifts the table row by one when the team
has no goalie on the ice (`tmgoalie` < 0, a pulled goalie) so the extra skater takes a slot; 94G and 94S need no shift because their
`tmap` row already counts the extra skater (see "Pulled goalie at a faceoff" below). 95 PC's table is a little tighter (goalie 30 units closer, skaters 5 closer in y, wingers 2 wider).

Pulled goalie at a faceoff. 94G has no special formation. `tmap` is 6 minus the players in the box (at most 2)
(`InProgress_ap`, `penalty94.asm`), so it is the on-ice count with or without a goalie. `SetPlList` skips position 0
when `tmgoalie` is negative and fills position 6 instead, so the extra skater takes row 0's slot 6 and the goalie slot is
unused (`position` below 0 is skipped in `puckfaceoff2`). `ReturnGoalies` runs before every faceoff (`puckfaceoff`):
it clears `tmgoalie`, so a pulled goalie returns; a human team stays in net, and a computer team may pull again at once
through `CPgoalie` (third period, exactly 2 behind, 60 s or less, faceoff in the attacking half). 94S's `ReturnGoalies.asm` does the
same, called from `puckfaceoff.asm` at the same point: for each team with a pulled goalie (`tmgoalie` negative; the low byte
is the goalie 0 / 1 and survives the pull) it restores the low byte, stops there when the team has pads (`teampads`),
and otherwise runs `CPgoalie` with the faceoff y (`foy`). 94G tests `cont1team` / `cont2team` instead of `teampads`;
the effect is the same. 95 PC's row shift differs only for a pulled goalie
combined with a penalty (`tmap` < 6): 94G uses the normal row for `tmap`, 95 PC the row one up.

Option spec addition: `faceoff_style` also selects the formation table (94G and 94S share one, 95 PC its own), the
pulled-goalie row shift (PC only) and the computer centre's draw rule. **Test:** place 6 skaters at a neutral-zone spot
for each style and assert the slot positions of the table; assert PC with no goalie uses the 5-skater row.


## Goalie saves (puck hits goalie)

Scope: what happens when the puck touches a goalie's body: hold, rebound, or pass over a diving goalie. The goalie's
positioning and reaction are in [Goalie control and movement](#goalie-control-and-movement). Files: 94G
`src/engine/collide94.asm` (`puckgoalie`, `.list`, `.list2`, `.bounceoff`) and `src/engine/logic94.asm`
(`goaliesave`, the animation pick); 94S `src/routines/collide/puckgoalie.asm`; 95 PC
`src/engine/puckphys/puckgoalie.c` (57096).

### Hold or rebound

A puck that touches the goalie is always counted as a save (`ChkShotStat`, `a2touchpuck`): none of the three has a
"goal through the goalie" roll in this routine. What the roll decides is whether the goalie holds the puck
(`puckglue`) or it rebounds. A hold needs a loose puck, an available goalie, and both puck speed components under a
random limit built from the goalie's `shotspd` byte.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Limit | 2 x (`randomd0((2 + shotspd) x 512)` + `$C00`) = `$1800` to `$1800` + 2 x n | `randomd0((2 + shotspd) x 512)` + `$2000` | `randomd0(((shotspd x 5) / 4 + 2) x 512)` + `$2000` |
| Near the net | limit / 4 when the puck is inside |x| <= `$2C`, |y| <= `$10E` and |y| > `$D2`, and the goalie is not mid-animation (`pf2aip`) | none | none |
| Hold when | |`puckvx`| and |`puckvy`| are both under the limit, goalie not `pf2unav` | same | same, goalie `pflags2` bit 2 clear |
| Hold effect | puck velocity z = 0, `puckglue` | `puckvz` = 0, `puckglue` | puck z capped at 8, x and y velocity / 4, `puckglue` |
| Puck carried when hit | the carrier loses it, `nopuck` = 20 | same | same |
| Goalie in a dive (loose puck) | always a rebound (`SPAgdive`) | no such rule found | no such rule found |
| Passes over a diving goalie | no rule found | dive frames `SPFgdive`..+15 and `puckz` >= 5: no save | frames `206h`-`215h` and `puckz` >= 5: no save |
| Rebound | puck velocity high bytes from the puck-goalie gap, `nopuck` 10 on the goalie | same, y flipped against the goalie's y speed | gap / 2, y flipped against the goalie's y speed, z capped at `$A` |
| "Big save" flag | none | none | byte `+63h` = 1 for a hard shot (|vx| + |vy| > `$4268`, or > `$1770` in a fall animation) from over `$58` out, by the other team's last shooter |

Code. At `shotspd` 10 the mean limits are `$3000` (94G: 2 x (3072 + 3072)), `$2C00` (94S: 3072 + 8192) and `$2E00`
(95 PC: 14 x 512 / 2 + 8192 = 11776). 94G's range is the widest (`$1800` to about `$4800`), 94S's is `$2000` to `$3800`
and 95 PC's `$2000` to `$3C00`. The goalie's `shotspd` is the byte the 94G code calls "puck control".

### The side and frame tables (unused odds)

All three build a "save side" value (low or high puck by `Zpos` <= 8, left or right by the facing and the sprite
flip). 94G and 94S also build `d1` = goalie save attribute + 15 from `GGSleft`, `passacc`, `spodds` or `endurance`
(`.list`), and 94G indexes the frame tables `.list2` and `.list3` (2 bits per quadrant per goalie frame, values 0-3)
with it. In the code read, neither the attribute sum nor the table value is compared with a random number, so they
do not decide anything in `puckgoalie`; 95 PC has the side value only. That is settled for both: in 94G both registers are overwritten before any read on every path (`collide94.asm` lines 2262-2340), and in 94S `d1` (`GGSleft` etc. + 15, `puckgoalie.asm` lines 46-66) is only reassigned at `.6` (the puck-goalie y difference) and `.9` never reads it (lines 142-207), so nothing tests the sum. The lineage pages describe save rolls for 93G to 94 PC that these routines do not
show.

`goaliesave` in 94G (`logic94.asm`) picks the animation for a puck about to cross the goal line: glove, stack, kick,
high shoulder or stick save by the puck's direction relative to the goalie's facing, its height (`puckz` > 8 or
`puckvz` > `$800` is high) and the frames until the crossing (`pcframes`); a glove save becomes a reach-out glove
save (`SPAgglovel2`) if `GGSleft` >= `$0B`. It also adds crowd +`$96` and excitement +10. The 94S and 95 PC
equivalents are in [When the computer goalie starts a save](#when-the-computer-goalie-starts-a-save-side-by-side).

### When the computer goalie starts a save, side by side

Files: 94G `src/engine/logic94.asm` (`assgoalie` save test, `goaliesave`); 94S `src/routines/logic/assignments/assgoalie.asm` (there
is no `goaliesave` routine in 94S: the choice is inline at `.t1x2` to `.42`, with the table `assgoalie_list` in
`src/data/tables/assgoalie_list.asm`); 95 PC `src/engine/goalie/assgoalie.c` (`goaliesave_saveanim_m2` table).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Time test (`pcframes`, frames until the puck crosses) | 34 or fewer, and 12 or fewer to save at once | fewer than 35, and fewer than 19 to save | no frame test; the save runs when the puck is not carried, |`puckx`| < 100 and `puckz` < 20, and the goalie is not skating to a crossing point (`puckdist` over 25 or |`pucky`| over 232 means skate instead) |
| Crossing x test | within +/-24 (`$18`, `$FFE8`) | within -25..24 (`$FFE7`, `$19`) | in the "skate or save" test, via the `pc` entry |
| Puck y | within +/-264 (`$108`, `$FEF8`) | within -265..264 | no y test beyond the 232 skate test |
| Shortcut save | not in a shootout, shot direction mode, puck beyond +/-208 in y toward the net, goalie x within +/-20, `gameclock` bit 1 clear | none | none |
| Human goalie | C or A (see [Who can control the goalie](#who-can-control-the-goalie)) | A press | none |
| Once per shot | `pf2aip` blocks a second save | `pf2aip` (a per-player word in 94S) non-zero skips the new animation (`assgoalie.asm` lines 142, 177) | `pflags2` bit 1 (`pf2aip`) set at the save |
| On the save | `Xvel` and `Yvel` quartered (two `asr`); glove-left save becomes the reach-out glove (`SPAgglovel2`) when the turn is not 0 or 4 and the goalie's glove-left rating is 11 or more | Xvel and Yvel halved | Xvel and Yvel halved |
| Direction rule | `vtoa` from the goalie to the crossing point (`puckcross`), minus `facedir`, 0-7; the side is the turn halved (0-3 one side, 4-7 the other), flipped for a mirrored goalie (`attribute` bit 3). No random choice | `vtoa` of the puck plus 1/1024 of its velocity from the goalie, minus `facedir` (`.t1x2`) | the same as 94S (`regd3` from `vtoa`, or `puckdir` for a deflection) |
| Facing 0 or 4 | not special: the same half-turn rule | side by the sign of dx | the same |
| Facing 1 / 5, 3 / 7 | the same half-turn rule | side by |dx| against |dy| | the same |
| Other facings | the same half-turn rule (no random side) | `seed` & 1 | `randomd0(2)` |
| Stand-up (centre) save | none: the table has no stand-up entry | puck coming straight at him, |`puckvy`| under `$800` | puck straight at him and |`puckvx`| + |`puckvy`| at most `$1200` |
| High or low | `puckz` over 8 or `puckvz` over `$800` is high: glove (side by the turn) unless the crossing x is within 16 of the goalie, then high shoulder (+6). Otherwise low (+4): kick when `pcframes` is 8 or fewer and the crossing is within 16 of the goalie, stick save (+4 more) when it is wider; with `pcframes` over 8 the kick, or when he faces 2 or 6 or the puck is loose; a carried puck gives a pad stack with a slide toward the post (x moved by 6, `Xvel` `$1000`) | turn of 3 steps or more is a wide save; otherwise low | `puckz` under 10 and `puckvz` under `$800` with a turn of 2 or more is the wide row (+6); `puckz` under 8 is low (+4, -2 for a carried puck in close) |
| Crowd | +`$96`, excitement +10 | +`$96`, `crowdhold` 30, excitement +10, with `pfalock` 150 and no new dive for 360 frames (`goaliedivewait`; `assgoalie.asm` lines 386-406) | `CROWDUP` |

Code. 94S and 95 PC share the direction rule and the facing table; 94G (`goaliesave`, read line by line) uses a fixed
half-turn rule with no random side and no stand-up save. The
differences that change play are the timing and the stand-up rule: 94S starts the save 6 frames earlier than 94G (18
against 12 frames from the line), 95 PC has no frame window and starts the save whenever the puck is near, and the stand-up
test differs (94G has none, 94S y speed only, 95 PC the sum of both speeds). The animation tables themselves (`SPAgglover`,
`SPAgstackr` and the rest) were listed by name only: `assgoalie_list` in 94S holds glove, stack, stick and fall saves to each side,
and `goaliesave_saveanim_m2` in 95 PC is indexed by `regd0` (0 to 8 plus the side). A frame-by-frame comparison of the save
sprites is graphics work and is not attempted here.

### Option spec: goalie save style

A value `save_style` of GENESIS, SNES or PC selects:

1. **Limit formula** (the first row), with the `shotspd` byte as input.
2. **Near-net divisor** (GENESIS only).
3. **Dive rules:** GENESIS no pass-over, SNES and PC pass over a diving goalie when the puck is at height 5 or more.
4. **Hold and rebound effects** as in the table; the PC "big save" flag only in PC style (it drives speech and replays).
5. **Test:** 10,000 shots at fixed speeds against `shotspd` 5, 10 and 15; assert the hold rate against the limit
   distributions, and that a puck at height 6 passes a diving goalie in SNES and PC but not GENESIS.

## Computer goalie: poke, dive and knee-hold odds

Scope: the decisions the computer goalie makes when the puck is not a shot: cover the puck, poke check, dive, pass. The
save animation chosen for a shot (`goaliesave`) and the hold or rebound rule are in
[Goalie saves (puck hits goalie)](#goalie-saves-puck-hits-goalie).
Files: 94G `src/engine/logic94.asm` (`assgoaliectrl`, `goaliesave`); 94S
`src/routines/logic/assignments/assgoalie.asm`, `src/routines/logic/players/updateplayers.asm`; 95 PC
`src/engine/goalie/assgoalie.c`, `assgoalietopuck.c`.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Decision rate | every `aidef` / 4 frames (`assgoaliectrl`; 1 lower with the crowd flag) | every `aidef` / 2 frames, adding the leftover (`lsr aidef`) | every `aidef` / 3 steps (`temp1`) |
| Holding the puck: hold count | `temp5` set to `$5A` (90) | `$5A` | `$5A` |
| Holding the puck: act | 1 frame in 4 (`HVcount` & 3 = 0, the beam position) | 1 in 4 (`RandomWord` >= `$C000`) | 1 in 4 (`randomd0(4)` = 0) |
| Opponent close: cover (knee-hold) | never (`SPAgokneehold` is not used in the 94G logic); the goalie just does not pass while an opponent is within x +-25 and y +-28 of the puck | an opponent with `puckdist` < `$14` triggers `SPAgokneehold` (lock 90 frames); one at `$14`-`$22` stops the scan and he keeps the puck | an opponent (skater, available) with `puckdist` < `0x14` triggers `SPAgokneehold`; one at `0x14`-`0x22` is skipped and the scan goes on |
| No opponent close | `threat` = 1 then `chk4pass` | same | same |
| Poke check | none (`SPAgoaliepoke` is not used in the 94G logic) | the other team carries the puck, `goaliedivewait` = 0, `puckdist` < `$23`, puck y inside the goal lines, `RandomWord` < `$0A00` (10 / 256, 3.9 %; the source comment says "1 in 6") | the other team carries the puck, cooldown (`+4A`) = 0, `puckdist` < `0x23`, \|puck y\| < `0xE9`, `randomd0(256)` < 10 (3.9 %) |
| Poke cooldown | - | 240 frames (`goaliedivewait`, counted down by `timestep`) | 240 steps (`+4A`, counted down each step) |
| Dive for a loose puck | no random: puck x within +-`$14` of the goalie and y within +-`$1E`, inside the goal lines, `\|puckvx\| + \|puckvy\|` <= `$1000` (a slow puck) | `temp4` = 0, `puckdist` < `$2D`, puck y inside the goal lines, nearest opponent (`tmnear`) < `$3C`, `RandomWord` < `$0800` (1 / 32) | `temp4` = 0, `puckdist` < `0x2D`, \|puck y\| < `0xE9`, nearest opponent < `0x3C`, `randomd0(256)` < 10 (3.9 %) |
| Dive cooldown | none | 360 frames (`goaliedivewait`) | 360 steps (`+4A`) |
| Crowd | +150 crowd level on a dive | +150 level, +10 excitement | the `CROWDUP` macro (+150 up to `0x4B0`) |

Code. Poke and dive share one cooldown word in 94S and 95 PC, so a poke blocks a dive for 4 s and a dive blocks a
poke for 6 s. The 94S poke rate compares with `$0A00` of `$10000`, which is the same 10 in 256 as 95 PC, although the
comment says 1 in 6. The 94S human-goalie code (`.23`) uses buttons: Y presses poke (d-pad aims it; neutral pokes at the
puck), B held dives; it is not a computer decision. The 94G dive has no random roll, so it fires every decision while the
conditions hold, which makes a slow loose puck near a 94G goalie almost always draw a dive.

### Option spec: goalie behaviour style

A value `goalie_ai_style` of GENESIS, SNES or PC selects: whether poke and knee-hold exist (SNES and PC only); the
dive trigger (a deterministic slow-puck window in GENESIS, a roll in the others); the roll sizes (1 / 32 or 10 / 256);
the cooldowns (none, 240 / 360); and the decision interval divisor (`aidef` / 4, / 2, / 3). **Test:** drop a loose
puck 20 units from each style's goalie 10,000 times with an opponent near and count dives: GENESIS every time, SNES
about 3 %, PC about 3.9 %; assert no GENESIS poke ever occurs.

## Player ratings: which routine reads which rating

Scope: where each skater rating byte is read in the gameplay code. This is the index to the per-area sections above,
not a re-derivation. Method: a script over the sources. 94G: references to the field offsets (`weight(a3)` ...) in
`logic94`, `collide94`, `hockey94`, `setup94`, `scoreboard94` and `penalty94`, attributed to the enclosing label.
94S: references in `src/routines/**` by file. 95 PC: `->field` in `src/engine/**/*.c`, plus (second pass) every `+field` reference in
`src/engine/**/*.asm`, attributed to the enclosing label (`skate.asm`, `puckphys.asm`, `puckcarrier.asm`, `pass.asm`,
`input.asm`, `faceoff.asm`, `bodycheck.asm`, `checking.asm`, `collide.asm`; `goal.asm` only loads the bytes in `setplayer`). `setplayer` /
`changeplayer` only load the byte. The byte names are the 94G RAM names (`ram94.asm`); goalies reuse four of them
(`GGSleft` = `aggress`, then `passacc`, `spodds`, `endurance` as glove / stick save values, see
[Goalie saves](#goalie-saves-puck-hits-goalie)).

| Rating byte (rating name) | 94G | 94S | 95 PC |
|---|---|---|---|
| `weight` (Weight) | `CCStart`, `checkcx`, `playeracc` | `checkcheck`, `checkplcoll`, `playeracc` | `EvadePlayers` (`playeracc`), `checkcheck`, `checkcx` |
| `legstr` (Agility) | `Bcheck`, `checkpuckcoll`, `playeracc` | `Bcheck`, `dostop`, `playeracc` | `Bcheck`, `EvadePlayers`, `stopna` (asm, `skate.asm`) |
| `legspd` (Speed) | `playeracc`, `assnearest` | `playeracc` | `EvadePlayers` |
| `aioff` (Off. Awareness) | `assdefo`, `assnearest`, `asspuckc` | `assdefo`, `assnearest`, `asspuckc` | `asscenterd`, `assgoalie`, `assrefwhistle`, `assnearest` (asm, `puckcarrier.asm`) |
| `aidef` (Def. Awareness) | `asscenterd`, `asscentero`, `assdefd`, `asswingd`, `asswingo`, `assgoaliectrl`, `assgoalietopuck`, `checkanim` | the same set plus `dopass` (instead of `checkanim`) | `assdefo`, `assgoalie`, `assgoalietopuck`, `assrefwhistle` |
| `shotspd` (Shot Power) | `ShotMode`, `doshot`, `puckgoalie` | `doshot`, `puckgoalie` | `ShotMode`, `dopass` (`doshot`), `CanBlockShot`, `checkob`, `puckgoalie`, `assonetimer` (asm, `input.asm`), `SkillForAnim` (goalie value) |
| `shotacc` (Accuracy) | `doshot` | `doshot` | `dopass` (`doshot`) |
| `passacc` (Passing) | `dopass` | `dopass`, `assdumpin`, `puckgoalie` (goalie value) | `dopass`, `ScatterPass`, `checkob` |
| `spodds` (Shoot/Pass Bias) | `chk4pass`, `chk4shot` | `chk4pass`, `chk4shot`, `puckgoalie` (goalie value) | `checkob` (`chk4pass`, `chk4shot`) |
| `stickhand` (StickHandling) | `FallDown`, `puckstick` | `FallDown`, `puckstick` | `FallDown`, `PassLaneChk` |
| `endurance` (Endurance) | `playeracc` | `playeracc`, `puckgoalie` (goalie value) | `EvadePlayers`, `checkob` |
| `aggress` (Aggressiveness) | `checkagr`, `checkint` | `checkagr`, `checkint` | `checkagr`, `checkcheck`, `checkint`, `checkob`, `assgoalie` |
| `checking` (Checking) | `Bcheck`, `CCStart`, `FallDown`, `check4check`, `assnearest` | `Bcheck`, `checkcheck`, `FallDown`, `check4check`, `assnearest` | `Bcheck`, `checkcheck`, `FallDown`, `checkob` (`check4check`), `assgoalie` |
| `handed` (hand) | `assfaceoffpl`, `asspenalty`, `checkpuckcoll`, `goaliesave` | `assfaceoffpl`, `asspenalty` | `assfaceoffpl`, `puckfaceoff`, `puckfaceoff2` (asm, `faceoff.asm`), `BlockShotDive`, `StartShootoutPath`, `checkob`, `SkillForAnim` |
| Faceoffs | none | none | `Endfaceoff` (roster byte `+13h`) |

Code. What the table shows, with the sections that hold the numbers:

- **Same set in 94G and 94S.** Apart from `dopass` / `checkanim` for `aidef`, 94G and 94S read each byte in the same
  routines: `shotacc` only at the shot, `passacc` at the pass, `spodds` only in the computer shoot-or-pass decision,
  `stickhand` only in the fall and puck-stick routines, `endurance` only in the energy drain.
- **95 PC uses a rating where the consoles do not:** `stickhand` in the drop-pass test (`PassLaneChk`, with energy
  as in [Fatigue and line changes](#fatigue-and-line-changes)), `shotspd` in the shot-block test (`CanBlockShot`),
  `aggress` in `checkcheck`, `passacc` in `ScatterPass`, `handed` in the shot-block dive, and the faceoff rating.
- **`aidef` is the widest rating** in the consoles (9 routines): the computer's defensive assignments and goalie
  behaviour read it; 95 PC has it in fewer routines (the assembly pass added only `assnearest`).
- **95 PC assembly pass (settled):** the asm modules add `assnearest` (reads `aioff`, `aidef`, `aggress`, `checking`, as in
  the consoles), `stopna` (`legstr`, as 94S `dostop`), `assonetimer` (`shotspd`, the one-timer wait), `puckfaceoff2` (`handed`) and
  `SkillForAnim` (`pass.asm`, `checkob.c`): a goalie's save-animation rating, which picks `passacc`, `aggress`, `endurance`,
  `spodds` or `shotspd` by the glove / stick animation and hand (`handed` = 0 or not) and feeds the goalie stick reach in
  `PassLaneChk` (`puckstick`). None of the other asm modules (`collide.asm` `checkcx`, `checking.asm`, `bodycheck.asm`,
  `puckphys.asm`) reads a rating that the C scan had not listed.
- **Goalie bytes:** 94S `puckgoalie` loads the `.list` values but never tests them (settled in Goalie saves) and 95 PC
  `puckgoalie` reads `shotspd` only.

### Option spec: rating-use style

A value `ratings_style` of GENESIS, SNES or PC selects which rows apply: GENESIS and SNES share the console column
(with `dopass` reading `aidef` in SNES), PC adds the extra reads above. The port should keep one rating struct and gate
the PC-only reads by style. **Test:** for each PC-only read, set the rating to 0 and to max and assert the output
(lane result, block chance, scatter angle, faceoff odds) changes in PC style and does not in the console styles.

## Puck physics: boards, posts and glass

Scope: the puck against the boards (`wallcoll`), over the glass (`wallcollb`), and against the net frame and goal
mouth (`checkgoal`), plus friction, gravity, the ground bounce and the stick catch (puck glue). Files: 94G `src/engine/collide94.asm`
(`checkgoal`, `wallcollb`, `wallcoll`); 94S `src/routines/collide/{checkgoal,wallcollb,wallcoll}.asm`; 95 PC
`src/engine/collide/{checkgoal,wallcollb}.c` and `src/engine/pass/dopass.c` (`wallcoll`, 54DF4 file, with the pass code).

### Bounce off the boards (`wallcoll`)

The speed is split into a normal part `vn` (into the wall) and a tangent part `vt` with the wall's cosine and sine
(`Wallcos`, `Wallsin`), changed, and rotated back. In all three:

| | Puck | Player |
|---|---|---|
| Normal speed | `vn` / 4, reversed (no bounce if moving away) | `vn` / 4, reversed; if the result is above -900 (`$FC7C`) it is set to -1000 (`$FC18`) |
| Tangent speed | `vt` - `vt` / 64 - `vt` / 128 (about 0.977) | unchanged |
| Pop-up | hard hit only: `vn` / 4 <= -`$400` gives `Zvel` = random negative below `$800` and `puckflip` | `Zvel` cleared if upward |
| Collision | `sf2shot` cleared | no bounce when `vn` > `$3E8` (moving away); wall flag `pf3wall` set (94G) |
| Sound | by `vn`: 94G sfx `$28`-`$2B`, 94S puck sound 10 or 4, 95 PC `0x95` / `0x7B` / `0xAD` low, `0xAF` / `0xA5` / `0xA7` high | board hit when `vn` <= -`$1000` and `impact` >= 10: 94G `SFXplayerwall`, 94S sound `$0D`, 95 PC `0xB1` |

Code. The numbers are the same in the three engines; only the sound ids differ. 95 PC adds two things: a puck that
rebounds into the net (`nethit`) skips the sound, and a player in the net (`nethit`) is stopped at x = +/-`$18` and
y = +/-`$EC` (with the `+10` / `-6` margins). 95 PC also clears `shotongoal` and `onetimerflag` on every puck bounce and
ends a penalty shot if the puck is loose or beyond y `$E8`.

### Over the glass (`wallcollb`)

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Bounce (no out of play) when z is | <= `$12` | < `$16` | <= `$12` |
| Out of play when z is | > `$1D`, or > `$12` with y < `$118` | >= `$21`, or from `$16` with y < `$112` | > `$1D`, or > `$12` with y < `$F8` |
| Glass break (end glass) at | x `$0D`-`$0F`, `Yvel` >= `$FA0` | x 13-15, `puckvy` >= `$FA0` | |x| `$28`-`$38`, `Yvel` >= `$FA0`, `lty` >= `$26` |
| On a glass break | `Yvel` / 2, `SPAbglass`, sfx `$0E`, crowd +`$258`, excitement +15 | same, streamed sound 6, crowd +`$258` held 90 frames | `Yvel` / 2, glass at x `$3F` / -`$40`, y `$10B`, sfx `AEh`, crowd +1200 (cap 1500), excitement +15 |
| Out of play | whistle `PenOOP` (6) for `ltplayer` while the clock runs | `wallcollb_out`: screen lock (`sfslock`), puck to no-collision, sprite y-flipped below centre; while the clock runs `ShootoutWonBy` with d0 = 6 (`PenOOP`) for `ltplayer` (the shootout winner check, else the penalty); then `EndPenaltyShotPlay`, `breakaway` and `onetimer` cleared (`wallcollb.asm` lines 60-85) | penalty 3 for `lasttouch`, `EndPenaltyShot`, flags cleared |

Code. The 94S glass is about 4 units taller than 94G's (`$16` / `$21` against `$12` / `$1D`). The 95 PC rink is
larger, so its glass-break x range (`$28`-`$38`) is a different place in the rink (see the rink-size note at the top);
it is a different spot: the console break band x 13-15 is about 10% of the half-width (136) right of centre, the 95 PC band 40-56 is 25-35% of its half-width (160), on both sides. The 94S out-of-play routine
(`wallcollb_out`) is read in full (row above).

### Net frame and goal mouth (`checkgoal`)

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Over the frame | z > `$0D`: no contact | z >= `$0D`: no contact | z > `$0D`: no contact |
| Contact box | see [Net geometry](#net-geometry-puck-against-the-net) (puck radius is 5 in all three: x +/-21, y +/-7 in 94G and 95 PC; 94S -22 to 22, y +/-9) | | |
| From above (old z >= `$0D`) | put back on top, z velocity bounced | same, z velocity made positive | same, z velocity halved |
| Goal | see [Net geometry](#net-geometry-puck-against-the-net): crossing within 20 of the centre (94G, 95 PC), -17 to 17 (94S) | | |
| Post or bar (frame hit) | y speed random 0 to `$FFF` away from the net, x and z random +/-`$1000` | same | same |
| Frame-hit effects | `ChkShotStat`, sfx `$08` (clock running, else `$25`), crowd +`$12C` and excitement +40 only while the clock runs | `ChkShotStat`, breakaway and one-timer cleared, post sound 9, crowd +`$12C` held 60, excitement +40 | shot flag cleared (no `ChkShotStat`), sfx `ACh`, crowd +500 (cap 1200, clock running only), excitement +40, `EndPenaltyShot`, one-timer flags cleared |
| Back or side entry | `wallcoll` | `wallcoll`, with y speed raised to at least +/-`$800` on a back entry or own-goal bounce, and x speed to at least +/-`$800` on a side entry | `wallcoll` with `nethit` = 1 |

Code. The goal opening and mouth widths are in [Net geometry](#net-geometry-puck-against-the-net) (the puck radius there
is traced; the older "unknown radius" wording is withdrawn). In 94S a shot at exactly z = `$0D` never reaches the post test
(z of 13 or more has already returned), unlike 94G and 95 PC.

### Friction, gravity and the ground bounce

Friction and gravity are applied to the puck by the same loop as the players (94G `updateplayers`, 94S `updateplayers.asm`
`.9`-`.3x`, 95 PC `findpc.c` lines 560-600), once per step.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Step unit | `d7` frames elapsed; position step `$11` x `d7` (NTSC) or `$16` x `d7` (PAL) | `timestep` (1-10); `velstep` = 16 x `d7`, `gravstep` = 96 x `d7` | one step; 16 |
| When friction applies | only with `Zpos` = 0 (on the ice) | only with `puckz` = 0 (in the air no friction) | only with the integer part of `Zpos` = 0 |
| Friction on the ice | each axis: v - max(1, v >> 6), once per pass (not scaled by `d7`) | each axis: v x f / 256, f from a table by `timestep`: `$FD`, `$FA`, `$F7`, `$F4`, `$F1`, `$EE`, `$EB`, `$E8`, `$E6`, `$E3` for 1-10 | v - max(1, v >> 6) per step |
| Per step (1 step) | about 1.56 % off | `$FD` / 256: about 1.17 % off | about 1.56 % off |
| "Gliding" friction (`pfdoff`) | v >> 9 (about 0.2 %) | f = `$FF`, `$FF`, `$FE`, ... (about 0.4 % at `timestep` 1) | v >> 9 |
| Is the puck gliding | `pfdoff` is set on a falling player (`FallDown`) and a pass receiver (`asspassrec`), cleared on a stick touch (`puckstick`) and in `assnearest`; no writer for the puck itself found, so the puck uses >> 6 | same (`asspassrec`, `puckstick`, `assnearest`, `resetplstuff`); no puck writer | `pflags` bit 0 set in the pass-receive code (`CanBlockShot.c`), cleared on pickup |
| Speed cap | none found | none found | players only (`SCnum` < 12): +/-`$3E80` per axis; not the puck |
| Gravity (Zvel per step) | 6 x position step: 102 per `d7` NTSC (6 x `$11`), 132 PAL; the source comment says 96 but the step is `$11` | `gravstep`: 96 x `d7` | 6 x 16 = 96 |
| Height from Zvel | `Zpos` += Zvel x (position step) | `puckz` += `puckvz` x `velstep` | `Zpos` += Zvel x 16 |
| Landing | `Zpos` below 0: set to 0, `Zvel` = -`Zvel` / 2; sound `SFXpuckice` + (5 - Zvel low byte) when that is 0-3 | `puckz` below 0: 0, `puckvz` = -`puckvz` / 2; sound 7 with volume 4 x `puckvz` when `puckvz` >= `$200` | same halving; sfx `ABh` when (5 - `Zvel` byte) is 0-3 |
| Air with Zvel > 0 on the ice | gravity runs when `Zpos` > 0, or `Zpos` = 0 and `Zvel` != 0 | same (`puckz` > 0, or 0 with `puckvz` != 0) | same |

Code. The gravity-to-height ratio is 6 : 1 in all three, so a lift of the same `Zvel` gives the same arc; only the step
unit differs (17 or 22, 16, 16). The puck's friction is about 1.56 % per step in 94G and 95 PC and about 1.17 % in 94S, so
the 94S puck slides about a third farther. A port with one friction rule keeps the 94G numbers (`v - max(1, v >> 6)`) or the
94S table. The step scale of 94G (`$11` against 16) makes the 94G puck about 6 % faster for the same velocity; the ratings are not
scaled to compensate: the 94S `MaxSpeed` table is 5 % lower (factor 261 against 275, see [Fatigue and line changes](#fatigue-and-line-changes)), so a 94G skater's top speed per frame is about 12 % above 94S's (1.0625 x 1.054). 95 PC's curve is flatter ((n + 20) x (270 - 2n)): slow players are about as fast as in 94G and the fastest class is 13 % slower.

### Puck glue (the stick catch in `puckstick`)

A loose puck within reach of a skater's stick (the touch comes from `checkpuckcoll`) is caught (`puckglue`) when the puck
is slow enough. The test is puck speed squared (`puckvx`^2 + `puckvy`^2) against `limit`^2.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| `limit` | 350 x `stickhand` + `$32C8` (13000); no `stickhand` term after a shot (`sf2shot`) | 700 x `stickhand` + `$2710` (10000), + `$0BB8` (3000) for a goalie or the pass receiver; no `stickhand` term after a shot | 700 x `stickhand` + `$32C8` (13000); no `stickhand` term when `gmode2` bit 4 is set (the C name; the same bit as `sf2shot` is assumed, not proved) |
| Too fast | `nopuck` 8, `SFXstdef`, `deflect` | skater: if the stick distance squared is `$25` or more the puck passes; else `nopuck` 8 and the deflect; goalie: always the deflect | `nopuck` 8, sfx `99h`, `deflect`; but the pass receiver (`passplayer`) still catches on `randomd0(2)` |
| In an animation that cannot catch | none: `puckstick` tests no `SPA` for the catch (the only animation reads are `SPAnum` >= `$18` for a one-timer and `SPAgdive` for the goalie `temp5`) | none (no `SPA` test in `puckstick.asm`) | `SPAblockleft` to `SPAblockknee` (`$13C5`-`$14AD`, the shot-block dives) cannot catch; the consoles have no `SPAblock*` animations at all |
| After the catch | `puckc` = the player, pass and shot direction modes cleared, pad given to him (`.setd0player`); a goalie gets `temp5` `$8C` (5 after a dive) | same through `puckglue.asm` | `puckvz` = 0, `puckglue`; a goalie keeps it below z 8 and quarters the velocity |

The 95 PC and 94S `stickhand` factor is 700, 94G's is 350, so the same `stickhand` byte catches a faster puck in 94S and 95 PC
(for `stickhand` 10: 94G speed <= 16500, 94S <= 17000 (20000 for a goalie or receiver), 95 PC <= 20000). The 94G `stickhand` byte is on the 0-30 scale (settled, rating scale note), twice the 94S / 95 PC one for the same roster rating, so for the same roster rating 350 on 94G's byte is 700 on theirs and the factors agree.

Post rebounds in game: no measurement is needed for the numbers: a post or bar hit (mouth but not goal, or z exactly `$0D`)
gives the puck a y speed random 0 to `$FFF` away from the net and x and z random +/-`$1000` (table above), with the sound,
crowd and shot-count effects there.

### Option spec: puck-physics style

A value `puck_style` of GENESIS, SNES or PC selects: the bounce constants are shared (one set); the glass heights
(`$12` / `$1D`, `$16` / `$21`) and the out-of-play rules; the goal-mouth half width (16 or 17); the 94S minimum
rebound speed off the back of the net; the frame-hit crowd and sound; and the 95 PC `nethit` clamp. **Test:**
fire the puck at a wall at 20 angles and assert `vn` / 4 and the tangent factor against the formula; fire at the
post at x = 16 and 17 and assert frame hit or goal per style; lob the puck over the side glass at z = `$13`, `$17`
and `$22` and assert bounce or out of play per style.

## Shootout and penalty shot: shooter behaviour

Scope: who shoots and how the computer shooter skates and fires. The trigger for a penalty shot is in
[Penalty shots from contact](#penalty-shots-from-contact); setup and scoring are in [Shootout scoring and the shooter order](#shootout-scoring-and-the-shooter-order) and the
shootout rows of [Game modes and options](#game-modes-and-options) (94G forces penalties and line changes off in `GameSetUp`;
94S forces only line changes off in `PlayShootout`; the 25-tick shot clock). The shootout screens are display only.
Files: 94G `src/engine/logic94.asm` (`SelectPenaltyShotSkater`, `puckpenshot`, `puckshootout`),
`src/engine/shootoutpath94.asm` (`StartShootoutPath`, `ShootoutShootCheck`); 94S `src/routines/shootout/*.asm`
(`PlayShootout`, `InitShooters`, `PickShooterRow`, `SetShooter`, `ShootoutWonBy`); 95 PC
`src/engine/shootoutpath/{asspenshooter,StartShootoutPath}.c` and `src/engine/faceoff/PenShotAssign.c`.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Shootout mode | yes (`OptPlayMode` 4, run as league play with `gmode2` bit 0) | yes (`PlayShootout`: both shooter lists, a turn each, five rounds; `OptLine` forced to 0 for it) | no |
| Who shoots | `SelectPenaltyShotSkater`: a roster skater with `pldstick` > 1 and the highest rating sum | the human picks shooters per row (`PickShooterRow`, `SetShooter`; the 6 starters by default, `InitShooters`) | the player fouled (`penshotplayer`), others clear the ice (`PenShotAssign`) |
| Computer shooter's skating | one of 7 fixed paths, chosen at random (`StartShootoutPath`, `randomd0(8)` redrawn on 7) | `assbreakaway.asm` (assignment `$10`, `SetupPenaltyShot` gives it to the shooting team's 6 players; only the computer carrier follows it). A 4-point path (`.10`: x 40, -22, -22, 44 and y 120, 151, 224, 227, mirrored by side and end). Distance up the ice under `$2C`: starts at point 0 with side +-45; at `$2C` or more: a random side +-44 from point 2 (y 151) when |x| < 32, else the side of his own x. The random side follows the stick-hand bit (`attribute` & `$800`) 3 times in 4, else a coin flip (`$7F` minus a `$F0` roll) | a path from the distance: far out (>= `$27`) straight in or `$2C` to a side, close in `$3A` to a side; side by stick hand 3 times in 4 (`handed`), else a coin flip |
| When he shoots | `ShootoutShootCheck`: not in the first 3 ticks; after the path ends or when farther than `sopathend` from its last point; with the puck stopped from tick `$F` | at the path end (`sopathnext` < 0): keeps skating while his facing equals the path's; one step off: 1 in 32 per frame (`RandomWord` & `$F80`); two or more off: 1 in 4 (& `$600`) | past the path end (`sopathend` < 0): 1 in 4 per step if turned 3 or more steps from the path direction, else 1 in 32 |
| Shot | the normal shot code | direction 2 or 3 (+3 on the left), `passspeed` `$14`, aimed at the goal centre (`$108`), a one-timer swing two frames in, then `doshot` | pass direction 2-3 (+3 on the left), `passspeed` `$14`, aimed at the goal centre, `doshot` |

Code. The 94G rating sum for the shooter pick (`.scorecandidate`) adds the low nibble of `pldweight`, both nibbles
of `pldlegspd`, `pldaidef` and `pldstick`, and the high nibbles of `pldendur` and `pldpass`; a skater whose
roster offset equals `BA_Skater_Offset` gets `$7FFF`. Outside a shootout, `ShootoutShootCheck` returns "shoot
whenever", so a 94G penalty-shot shooter uses the normal computer logic. 95 PC uses the shot-speed `passspeed` of `$14`
(a slow shot), which is a floor of sorts: this was read only here, not in the `doshot` speed formula, which is
in [Shooting](#shooting-other-than-one-timers).

### Shootout scoring and the shooter order

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Goal counter | separate `homeshootgoals` / `awayshootgoals`, added in `Goal` (`collide94.asm`); the shooter's team is `shootoutteam` (0 home, 1 visitors) | `tmscore` (the winner test in `ShootoutWonBy` subtracts `tmscore` of the two teams) | no shootout |
| Which end counts | only the shooter's end: `pucky` sign by `shootoutteam` (a goal at the other end returns without counting) | normal goal code | |
| First shooter | home (`shootoutteam` cleared in the init at `shootout94.asm` line 97-101) | visitors (`PlayShootout` runs the `a2` = 2 turn first, `BA_Team` 2, `awayshooters`, then `a2` = 0, home) | |
| Rounds | `shootoutround` starts at 1; incremented after each visitors' shot (`CountShootoutGoals` `.switch` when `shootoutteam` toggles back to home) | `shootoutround` starts at 1, loop in `PlayShootout` | |
| Rounds before a result | the end test (`goals differ`) runs only after a visitors' shot in round 5 or later; before that it never ends | `shootoutdecider` is set before the first turn of every round of 5 or more | |
| Early clinch (team cannot catch up) | none (the comment says "cannot catch up" but the code only compares goals after both teams have shot) | none for the loop (it tests `tmscore` equal only after both turns); the "wins" banner (`ShootoutWonBy`) tests `tmscore` after any shot once `shootoutdecider` is set | |
| Tie after round 5 | sudden death: the same code, one round at a time, round 6, 7, ... | `PlayShootout` loops again while `tmscore` is equal | |
| Win | `EndShootout`: the winning side's five skaters celebrate (`assscore`), `shootoutdelay` `$60`, then `ExitToOpening` (`NextShooter` when `gmode2` bit 3 is set) | `ShootoutWonBy`: framed "<team> Wins!" (team 13 and 14 "WIN"), else the penalty text | |
| Shooter order | `InitShooters` copies the 6 starters (`LineSets` line 1, G LD RD LW C RW) with a pre-decrement, so they are stored in reverse; `homeshootnum` 0-4 gives RW, C, LW, RD, LD and wraps at 5 | `InitShooters` copies 8 bytes: byte 0 is the goalie, bytes 1-5 the shooters (LD, RD, LW, C, RW); round n shoots byte ((n-1) mod 5) + 1, so sudden death repeats the order | |
| Shooter pick | `SelectPenaltyShotSkater` skips the rating loop in a shootout (`gmode2` bit 0 branches to `.setskaterscnum`), so `BA_Skater_Offset` set by `NextShooter` is used as it is | `BA_Skater_Offset` = list byte - 1 (`PlayShootout` `.t1x` / `.t1xx`) | |

Code. `BA_Skater_Offset` is the roster index of the shooter. In a shootout 94G never rates skaters: `NextShooter`
(`shootout94.asm` lines 119-127) writes `BA_Skater_Offset` from the list and the pick routine keeps it. The `$7FFF`
bonus applies only to a normal penalty shot, where `BA_Skater_Offset` is the player who was fouled (`penalty94.asm`
line 211-212), so he takes the shot if he is eligible (`pldstick` > 1, on the bench or ice). The list order follows the line set
byte order (G, LD, RD, LW, C, RW; `teamdata94.asm` line 101): 94S shoots LD, RD, LW, C, RW and repeats; 94G stores the six
bytes reversed, so index 0-4 are RW, C, LW, RD, LD (the goalie is index 5 and is never used because the index wraps at 5).
`puckstart` in `hockey94.asm`
line 137 sets `BA_Skater_Offset` to 8 as a default for the shootout start; `NextShooter` overwrites it before each shot.

**Option spec: shootout style (94G or 94S).** The goal counter, the first shooter, the 5 rounds and the sudden-death
round shape are the style's. **Test:** per style, make each team score 0-5 goals with a tied then a decided count after
round 5 and check the winner, the round at which the result shows, and the order of shooters in round 6.

### The defending goalie in a penalty shot or shootout

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Flag for "penalty shot or shootout" | `BA_PS_flags` bit 2 (`logic94.asm` "check for PS or SO") | `PenShotActive` (+ `shootoutmode`) | `penshotmode`, `penshotlive`, `penshotplayer` |
| Goalie's own logic | the normal `assgoaliectrl` (pad) or `assgoaliecpu` (computer); neither tests `BA_PS_flags` | the normal `assgoalie` / `assgoalietopuck`; neither tests `PenShotActive` (checked in `assgoalie.asm`, `assgoalietopuck.asm`) | the normal `assgoalie`; its only penalty-shot test (`assgoalie.c` line 349: `p->SCnum != penshotplayer` before the nearest-skater search) is always true for a goalie |
| Who controls him | pads can switch only to the shooter (`BA_Sktr_SCnum`) and the goalie (`BA_Goalie_SCnum`) (`logic94.asm` line 1675); B does not switch (`.noswitch`) | `SetupPenaltyShot`: if the defending team has a pad and manual goalie mode (`goaliemode1`), `PadTakeGoalie` gives that pad the goalie | a pad can take him as in play; no penalty-shot rule found |
| The other goalie | `assgoaliebreakwait` parks him off the ice (y +401 or -401, speed cleared) | the other team's players are reassigned by `SetupPenaltyShot` | `PenShotAssign`: the goalie of side `penshotteam` stays (2Dh), the other leaves (27h) |
| Line changes | `check4bench` returns at once with bit 2 set | `chk4lc` tests `PenShotActive` | no line change (28h) |
| Shot timer | `passmodetimer` `$64` (via `setpassmode` / `SetShotMode`, bit 5 of `BA_PS_flags`) | `pstimer` = 1000, counted down by `d7` in `Gameloop`; at 0 `EndPenaltyShotPlay` | `penshottimer`; `EndPenaltyShot` at 0 (`ClockTick.c`) |

Code. In all three games the defending goalie plays with the ordinary goalie code: the penalty shot adds no extra reaction,
positioning or save rule. A human goalie is still limited by the zone rules in 94G and 94S (see [94S goalie flags](#94s-goalie-flags)); in 95 PC he cannot be skated by the pad at all.
The differences that matter are who may be controlled (94G only the shooter and goalie), the penalty-shot clock (94S 1000
steps, 94G `$64` for the aim mode, 95 PC `penshottimer`) and that line changes are off. The 94G `PSandSOpassdir` aim
direction is the only penalty-shot code in the pass and shot start (`logic94.asm` lines 2169-2178).

### Option spec: penalty-shot style

A value `penshot_style` of GENESIS, SNES or PC selects: the shooter pick (rating sum, human list, or the fouled
player); the computer's approach (7 random paths, or the PC distance and hand rule); the shoot test; and whether a
shootout mode exists (GENESIS and SNES). **Test:** run 10,000 computer penalty shots per style and assert that PC
shooters pick the stick-hand side 75 % + 12.5 % of the time, and that GENESIS uses every path.

## Calling a penalty: `AddPenalty` and `AddPenalty2`

Files: 94G `src/engine/penalty94.asm` (`AddPenalty`, `AddPenalty2`); 94S `src/routines/penalty/penalties/{AddPenalty,AddPenalty2,checkfornewpen}.asm`;
95 PC `src/engine/penalty/{AddPenalty,AddPenalty2}.c`, `src/engine/gamelog/PostPenaltyEvent.c`. `AddPenalty` is the checked
entry (called from checking, interference, offside, icing, goalie code); `AddPenalty2` is the unchecked one (also used by
forced stoppages such as the whistle, a goal, the end of the game and the shootout win).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| `AddPenalty` returns without a penalty when | clock stopped (`gmclock`); penalties off (`OptPen`), except icing (always); the player has `pflags2` bit 2 (set by `releasepl`); offsides with offsides off | clock stopped; `PenShotActive`; penalties off, except icing and the penalty shot (`PenShot`); offsides with offsides off | replay (`gmode` bit 0); the puck object (`SCnum` `$10`); `penshotlive`; penalty 8 (offside) with offsides off; 1Dh (two-line pass) with that option off; any other (not 6) with penalties off, 8 or more players already in that team's box (`PBnum`), or `CanRemovePlayer` false |
| `AddPenalty2` returns at once when | horizontal view (`sfhor`) | horizontal view (`sfhormode`) | replay (`sflags` bit 7) or `SortPending` |
| Crowd and sound | penalty `$E` (goal) and up: `Crowdlevel` + `$C8`; home player: boo (song `$C`); visitor: cheer (song `$B`) and `CwdExciteLvl` + 20 | `PenGoal` and up: `Crowdlevel` + `$C8`, `crowdhold` `$2D`; for a visitor the `$C8` is taken off again (net 0, floor 0); no song, no excitement | penalty 7 or more: `Crowdlevel` + 400 up to 800; visitor side (pflags `$40`): `CwdExciteLvl` + 20 and sfx `7Dh`, else sfx `A0h` |
| Banner | none (the message is printed later by `prefmes` / `SetPA`) | none here | `bannermsg` set from `penbannertab[pen]` if higher than the current one, timer `$50` (not for 6 or -1), skipped at a penalty-shot start |
| Buffer | `PenBuf`, 32 words; first empty slot gets (SCnum, penalty); full buffer: dropped | `PenBuf`, 32 words; a slot is free when its type byte is 0; type byte `$34` slots are skipped; a word is (SCnum << 8) or type | `PenBuf` 32 slots, first with type 0; type and SCnum in separate arrays |
| A penalty with time | non-negative minutes: `DelayedPen` bit 1 (home) or 2 (away) set; `pf2pen` set on the player, but if already set the new entry is cleared | minutes byte non-zero: `pf2pen` (`$4000`) set, entry cleared if already set; no `DelayedPen` | `penmintab[pen]` non-zero: `pflags2` bit 4 set, or the entry is cleared if already set |
| When the call is made | `checkfornewpen` in `PenaltyManager` | `checkfornewpen`: no minutes: call at once (`Stop4Pen`); with minutes: if no carrier, or the carrier is on the opposing team to the offender, the call is delayed (`gmpendel`, `PenDelay`, countdown `PenCntDwn` = delay byte x 32, longest kept); if the offender's own team has the puck, call at once | `checkfornewpen.c` |

Code. The visible difference is what a penalty to a visitor does to the crowd: in 94G it pleases the home crowd (+`$C8` and
+20 excitement), in 94S the `$C8` is cancelled for a visitor (net 0 and no excitement), and in 95 PC the rise is up to
+400 and capped at 800 and goes with a sound. 94S has no per-team "delayed penalty" flag (94G's `DelayedPen` is read by the
computer goalie-pull test in `ChkGoalies` and by `collide94.asm`); 94S uses `gmpendel` instead. `AddPenalty2` has the same
buffer and `pf2pen` rule in all three: a player already marked cannot get a second timed penalty from the same call chain.

## Penalty table (94G)

`Penaltylist` (`src/tables94.asm`) gives each penalty a slow-down time (half seconds) and a minutes byte; the
penalty is added by `AddPenalty` / `AddPenalty2` (`src/engine/penalty94.asm`).

| Penalty | Slow-down | Minutes |
|---|---|---|
| Charging, Slashing, Tripping, Roughing, Hooking, Cross Check, Interference, Holding | 4 | 2 |
| Roughing (`PenRoughing2`, forced) | $0A | 2 |
| Fighting, Fighting *, Fight Instigator | $28 | 5, 5, 2 |
| Icing, Offside, Face Off, Goal, Whistle, Delay | 1 or 0 | 0 |
| Penalty-shot forms of 7 penalties | 4 | $FF (no time served) |

Code. The Fighting entries are not referenced by any code (`checkfight` is a bare `rts`, `collide94.asm`).
The seven penalty-shot forms are Charging, Slashing, Roughing, Cross Check, Hooking, Tripping and Interference
(`PenShotPenalties`, used by `PenShotChk`, which needs the victim's breakaway flag `pf3break`). Holding has none.
A penalty with minutes sets a delayed call when the other team has the puck (`checkfornewpen`) and stops play at
once when the guilty team has it. 94S and 95 PC are below.

### Penalty table (94S)

`Penaltylist` in `src/data/tables/Penaltylist.asm` (numbers are word offsets, as in 94G, but with `PenNoText2` `$16`
and `PenNoText3` `$32` added, so the numbers differ from 94G's from `$10` on). The data bytes are the same as 94G's:

| Penalty | Type byte (minutes) | Slow-down |
|---|---|---|
| Charging, Slashing, Tripping, Roughing, Hooking, Cross Check, Interference, Holding | 2 | 4 |
| `PenRoughing2` (`$14`, forced roughing) | 2 | `$0A` |
| Fighting, Fighting *, Fight Instigator | 5, 5, 2 | `$28` |
| Icing, Off-side, Face Off, Goal, Whistle, Delay, no-text entries | 0 | 0-3 |
| `PenShot` (penalty shot) | type 1 | 4 |

Code. 94S has no penalty-shot forms of the seven penalties (the penalty shot is automatic, see the checking
section), and the fighting entries are unused (see Falls, board checks and fights). Minor penalties are 2 minutes in
both consoles.

### Penalty table (95 PC)

Penalties are numbered, not offset: `penaltynames` (`data/front/summary.asm`) is indexed by `pen - 9`
(`PostPenaltyEvent`), and `penmintab` (`data/engine/faceoff_hockey.asm`) by `pen`. Read together they give:

| `pen` | Name | Minutes (`penmintab`) |
|---|---|---|
| 9 | Roughing (forced) | 2 |
| `0xA` | no text (stoppage) | 0 |
| `0xB`-`0x10` | Charging, Slashing, Roughing, Cross Checking, Hooking, Tripping | 2 |
| `0x11`, `0x12` | Interference, Holding | 2 |
| `0x13`, `0x14`, `0x15` | High Sticking, Boarding, Elbowing | 2 |
| `0x16` | Abuse of Official | `$FF` (no time served, the 94G penalty-shot convention) |
| `0x17`, `0x18`, `0x19` | Checking From Behind, Boarding, Elbowing (the major versions) | 5 |
| `0x1A` | Penalty Shot | 0 |

Code. The name-to-number match is read: `InProgress.c` lines 80 and 93 post `pen - 9` to `PostPenaltyEvent`, and `BuildEventLines.c` line 91 prints `penaltynames[pen - 9]` (`data/front/summary.asm` lines 10-27). It agrees with every number already used in this page (`0x11`
interference, `0x12` holding, `0x14` / `0x18` boarding, `0x16` referee, `0x17` from behind, `0xA` stoppage). The
95 PC list has three penalties the consoles lack (High Sticking, Elbowing, Checking From Behind) and 5-minute majors.

## CPU AI and difficulty

Scope: what makes the computer players easier or harder, and which numbers drive the computer's decision rate. The role
tables themselves (who covers whom) are in the lineage pages; goalie AI is in
[Computer goalie positioning](#computer-goalie-positioning) and line choice in [Fatigue and line changes](#fatigue-and-line-changes).
Files: 94G `src/engine/collide94.asm` (`setplayer`, `ClampNibble`), `src/front/crowd94.asm` (`AttributeCalc`,
`Create_HotCold_Table`), `src/engine/logic94.asm` (`asswingo`, `assdefd` and the other `ass*` routines, `playeracc`),
`src/helpers94.asm` (`SetSflags8Bit1`); 94S `src/routines/collide/setplayer.asm`, `src/routines/crowd/*HotCold*.asm`,
`src/routines/logic/assignments/*.asm`; 95 PC `src/engine/chgplayer/changeplayer.c`,
`src/engine/{logic,referee,goalie,puckcarrier}/*.c`.

### No difficulty setting

None of the three games has a skill or difficulty level for the computer. `gamelevel` in 94G is the playoff round (0 to
3, 4 for the finals, in `setup94.asm`, `scoreboard94.asm` and `optsetup94.asm`) and is not read by any AI routine. 94S
has no reference in `src/routines/logic`, and a search for `skill`, `difficulty` and `gamelevel` in `NHL95PC/src/engine`
finds nothing. The computer's strength comes from the team's own ratings and from the bonuses below, which the human
team gets as well.

### How a rating becomes a reaction time

Every assignment routine counts a timer down by the frames elapsed (`d7` on the consoles) and, when it runs out, re-decides
(who to cover, where to stand, whether to switch role). The reload value is a rating converted to frames:

| | 94G (`setplayer`) | 94S (`setplayer.asm`) | 95 PC (`changeplayer.c`) |
|---|---|---|---|
| `aioff` (offence delay) | (30 - (OfA + bonuses clamped 0-30) / 2) / 2 (the rating is first scaled by 5 and clamped to `$1E`) | the rating, scaled x 5 / 2 (0-17), plus hot/cold, plus all four bonuses, clamped 0-15, then (15 - n + 15) / 2 | ((n ^ 15) + 15) / 2 with n the rating plus PP, PK, home and third-period bonuses, clamped 0-15 |
| `aidef` (defence delay) | same formula, home / away bonus only | same, home / away bonus only | same, home / away bonus only |
| Result | 7 (best rating) to 15 (worst), in frames | same range | same range |
| Reload on expiry | replaced: `move.b aidef,temp1` | the remainder is kept: `adc.w aidef,x` adds to the (negative) leftover | replaced: `((signed char *)p)[0x27] = p->aidef` |
| Goalie timer | `assgoaliectrl` and `assgoalietopuck`: `aidef` / 4 (1 lower when `sflags7` bit 6 is set) | `assgoalie.asm` reads `aidef` (line 190) | `assgoalie.c` `temp1 = aidef / 3`; `assgoalietopuck.c` `aidef >> 2` |

Code. A better offence or defence rating gives a shorter timer, so the player reacts more often. In 95 PC `asswingo` (in
`assrefwhistle.c`) also adds `aioff` to the x of the spot he picks (`temp3 = asswingo_dedata[d] + randomd0(...) + aioff`).
The 94G and PC routines replace the timer on expiry; the 94S routines add the rating to what is left, so a long frame
(`d7` > 1) shortens the next period in 94S only. `aioff` is the timer of `assdefo`, `asspuckc` and `assnearest` in 94G
(`aidef` for the other roles). In 94G a human-controlled skater (`pfjoycon`) leaves the assignment routine before the
timer; so do 94S (`playerpad` >= 0, after `check4bench`, `assdefo.asm` `.t2`) and 95 PC (`pflags & 8` returns before the
`aidef` countdown, `assdefo.c`), so in all three the timers only run for computer players.

### Situational bonuses (power play, penalty kill, home, third period) and hot / cold

All three games rebuild a skater's ratings every time he steps on the ice (`setplayer`, `changeplayer`). Goalies get no
bonus. The bonuses are, in rating points:

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Power play | the low nibble of `srpppk` (the source comment calls reading the low nibble a bug) | the low nibble of byte 1 of the scout report | 0 to 2 from a team-data byte (`td[0x2DD]`): 2 if over 6, 1 if 4 to 6, else 0 |
| Penalty kill | minus the high nibble of `srpppk` | minus the high nibble of byte 1 | minus (2 - the same 0-2 value from `td[0x2DC]`) |
| Home / away | home the high nibble of `srhomeaway`, away minus the low nibble | same (byte 2) | home 0 to 2 from `td[0x2DE]`, away minus (2 - the 0-2 value from `td[0x2DF]`) |
| Third period | 2 when the team is tied or trailing; when the period clock compares as below | same as 94G | 2 when tied or trailing |
| Third-period clock test | 3rd period only while `gameclock` >= half the period time (the comment says bug); always in overtime. The 94G clock counts down (`subq.w #1,(gameclock)` in `video94.asm`), so this is the first half of the period | same test as 94G | 3rd period only while `gameclock` < half the period time; always in overtime. The 95 PC clock counts down too (`ClockTick.c` line 20, reset to the period time in `ResetClock.c` line 11), so this is the second half |
| Hot / cold | per-player table of 16 random bytes, -9 to 8 each (`Create_HotCold_Table`), but `AttributeCalc` clears `d1` after loading the stat index `TempWord2`, so every rating of a player reads the same byte (`pnum` x 16, `crowd94.asm` lines 211-225); added as value / 3 on the 0-30 scale | one table for both teams, 52 players x 12 bytes, -12 to 12, added as value / 4 on the 0-15 scale; `LowerHotColdTable` drops four bytes per player by 2 while `HotColdRaised` is non-zero | none found |

The bonuses reach these ratings (the same set in all three, apart from the notes):

| Rating | 94G | 94S | 95 PC |
|---|---|---|---|
| `aioff` | PP, PK, home, third | PP, PK, home, third | PP, PK, home, third |
| `aidef` | home | home | home |
| `checking` | third | third | third |
| `stickhand`, `shotacc` | PP, PK, home | PP, PK, home | PP, PK, home |
| `passacc` | PP, home | PP, home | PP, home |
| `spodds` | 2 x third | 2 x third | 2 x third |
| `legstr`, `legspd`, `shotspd`, `endurance`, `aggress` | none (hot / cold only; `aggress` is also masked with `$F`) | none (hot / cold only) | none (and no hot / cold) |
| `weight` | none, no hot / cold | none, no hot / cold (`setplayer.asm` lines 184-188: high nibble x 8, stored as is) | none |

Code. 95 PC lowers `legspd` and `legstr` by `min(rating, 3)` for every skater and goalie (`changeplayer.c`, the
`d = p->legspd < 3 ? ...` lines); no such step was found in the console `setplayer` routines. 94G rebuilds the rating on a 0-30 scale and clamps to `$1E`
(`ClampNibble`); 94S and 95 PC use 0-15. In 94G the bonus nibbles are added to the 0-30 value before the `lsr.b #1` (`collide94.asm`
lines 2903-2915 for `aioff`: (30 - (OfA + bonuses) / 2) / 2), so one bonus point moves the stored `aioff` by a quarter step (half a step on the 0-15 scale before the timer inversion); in
94S and 95 PC the bonus is added on the 0-15 scale (`setplayer.asm` `.8`), so a bonus point is a full step, about twice
the 94G effect for the same team data.

### 94G "crowd boost" (always on)

94G carries a flag meant to boost players once the crowd meter passes the record (`sflags7` bit 6, rebuilt each frame in
`updateplayers` and set when `CurCrowdMeter` >= `CrowdRecord`). A second flag, `sflags8` bit 1, is set unconditionally every
frame by `SetSflags8Bit1` (the `bclr` before the `.set` label is jumped over, and the source comment says "always"). Every
test of the boost is `sflags8` bit 1 *or* `sflags7` bit 6, so in the code as shipped it is always applied:

| Where | Effect |
|---|---|
| `playeracc` (`logic94.asm` `.incagl`) | +2 to `legstr` in the acceleration term, skaters only |
| `playeracc` (`.incspd`) | +2 to `legspd`, capped at `$1E` |
| slot-carrier speed (`.spdboost`) | `legspd` +6 then +2 again |
| goalie reach (`collide94.asm` `.chkgoalie`) | +2 to `legstr` before the reach index |
| joystick checker's roll (`Bcheck` in `collide94.asm`, `OptPen` = 0, checker `pfjoycon`) | the range of the random roll is 2 lower (`.sub2`) |
| CPU timers (`assdefd`, `asswingd`, `asswingo`, `asscenterd`, `asscentero`, `assgoaliectrl`, `assgoalietopuck`) | the reload is 1 lower (not below 0) when `sflags7` bit 6 is set; `assdefo` also does it with the goalie pulled (`ReadGoaliePulled`) |

94S and 95 PC keep the crowd level only for sound, graphics and the crowd-meter screen (`Crowd_Noise.asm`,
`DecayCrowdLevel.c`); no skating, hit or AI routine reads it there. The CPU-timer row uses the
`sflags7` bit 6 test only, which depends on the real crowd meter and is not always on.

### Option spec: CPU style

A value `cpu_style` of GENESIS, SNES or PC selects: the rating-to-delay formula and the reload rule (replace or add leftover);
which bonuses apply and their sizes (per-game tables above); whether hot / cold tables exist; the PC `legspd`/`legstr` -3;
and, for GENESIS only, `crowd_boost_always` (+2 acceleration and speed for every skater). **Test:** for a skater with
the top offence rating, assert `aioff` is 7 in all three styles, and 15 for the lowest; assert a GENESIS skater's speed term is 2 higher than a SNES skater's
with identical ratings, and that a PC skater's `legspd` is 3 lower than the roster value.

## Controls: buttons, pads and PC input devices

Scope: which button does what in each game, how the pads are read, and the 95 PC device layer. Pass and shot behaviour
after the button press is in [Passing](#passing) and [Shooting (other than one-timers)](#shooting-other-than-one-timers).
Files: 94G `src/sound/sound94.asm` (`ReadJoyData`, `ReadPad3Button`, `PadDirTable`), `src/engine/middle94.asm`
(`ReadJoy1`..`ReadJoy4`, `jdtab`), `src/engine/logic94.asm` (`doinput`, `doinput_ispc`, `doinput_cbut`,
`doinput_onetimer`, `Holdplayer`, `burst`); 94S `src/routines/logic/controls/doinput.asm`; 95 PC
`src/engine/input/{doinput,ReadJoy1}.c` and `src/front/main/main.asm` (`SampleInputTick`, `ReadControllerPad`,
`ReadKeyboardPad`, `ReadJoyPad`, `ReadMousePad`).

### Pads and buttons read

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Controller type read | 3-button pad only (`ReadPad3Button`: TH low gives Start and A, TH high gives C, B and the d-pad). No 6-button (X, Y, Z, Mode) read | SNES pad: Start `$1000`, Select `$2000`, Y `$4000`, B `$8000`, A `$0080`, X `$0040`, L `$0020`, R `$0010` | no pad: mouse, keyboard or joystick, each reduced to a d-pad nibble and the buttons `$10`, `$20`, `$40` |
| Buttons used in play | B (bit 4), C (bit 5), A (bit 6), Start (bit 7) | B, A, Y, X, L, R, Select, Start | B (`$10`), C (`$20`), A (`$40`); no Start in `doinput`, the pause is a hot key |
| Players on pads | 2, or 4 through the 4-way adaptor (`FourWayPlay`; pads 3 and 4 read the same way) | up to 5 through the multitap (`Multi5Init`, `Multi5ConnectCheck`; `cont1team`-`cont5team`, `paddir` 5 words) | 2 controllers |
| Opposite d-pad directions | remapped by `PadDirTable` (left + right gives one of them, not neutral) | `PadDirection` (`data/tables/PadDirection.asm`): left + right or up + down gives 8, no direction | the key-direction table `keydirtab` (below) |
| Pad sampling | every vblank (`ReadJoyData`) | once per NMI: `NMI_FrameHookReturn` calls `Multi5Bios`, which waits for the auto joypad read (`HVBJOY` bit 0 clear), then reads pads 1 and 2 from `JOY1L` / `JOY2L` and pads 3 to 5 through the multitap serial port (`JOYSER1`); 60 reads a second | a timer callback every 5th tick appends a 3-byte record (pad 1, pad 2, hot key) to a 50-record queue; the game reads `joyrec` from the queue |

### What each button does in play

| Situation | 94G | 94S | 95 PC |
|---|---|---|---|
| Puck carrier: pass | B starts pass mode (`setpassmode`); releasing A (held less than 15 counts) also starts one with `sflags5` bit 3 set (the one-timer pass of [Pass input](#pass-input)) | B (`setpassmode`) | B (`setpassmode`) |
| Puck carrier: shot | C (`SetShotMode`, skaters only) | A (`SetShotMode`) | C (`SetShotMode`, skaters only) |
| Puck carrier: line change box | A held for 15 counts (`aholdtimer`) opens pass mode and then `SetLCmode` | Select (`.15`, not while the clock runs, one pad owns the box) | A at once (`SetLCmode`, not during a live penalty shot) |
| Puck carrier: other | - | Y starts the dump-in assignment (`adumpin`, `$14`) | - |
| No puck: hold | A (`Holdplayer`, when not set for a one-timer) | Y (`Holdplayer`) | A (`Holdplayer`) |
| No puck: change player | B pressed and released (`changeplayer`) | B (`findpc`) | B (`changeplayer`) |
| No puck: speed burst / check | C (`burst`; for the pass receiver C starts the one-timer instead) | A (`burst`) | C (`burst`) |
| Take the goalie | hold B for `$11` frames when the pad's goalie mode is off (`bholdtimer`, `.goalie`) | X, when the team's `goaliemode1` is set (`PadTakeGoalie`) | not on a button (see [Who can control the goalie](#who-can-control-the-goalie)) |
| Take a defenceman | - | L left, R right (`PadTakeLeftDefense`, `PadTakeRightDefense`) | - |
| Receiver one-timer | C when the receiver is a free team-mate (`doinput_onetimer`) | A with a free receiver (`onetimerreq`, `AssignPadPlayer`) | C with the puck loose and a free team-mate receiver |
| Pause | Start (`startpause1`..`4`) | Start (`startpause_pad`) | hot keys: Esc, Ctrl+S, Ctrl+M, F1-F10, Tab, R (`ReadHotKeys`) |
| Horizontal screen turn | the d-pad is turned 90 degrees when `sfhor` is set | same | no turn: `sfhor` is only cleared (`hockey.asm` line 3023) |

Code. The B+C chord in 94G: if B and C are both new presses, the code clears the B press and sets `pflags3` bit 6; the
next change of B while that bit is set clears it, restarts the `bholdtimer` at `$11` and drops the B change bit, so a
B + C press does not pass or change player and its release is swallowed too. The only other writers of that bit are
`changeplayer` (the newly chosen player) and `passto` (a pass receiver that is not joystick controlled). Bit 6 is never read (every `pflags3` reference was listed; settled in Unverified / open), so those two writes have no effect. 94S and 95 PC have no such chord. In 95 PC the hot-key and chord layers below replace it.

### 95 PC devices

`ReadControllerPad` takes a device code per controller (`pad1dev` / `pad2dev`): 8 keyboard, 2 joystick 1, 4 joystick 2,
1 mouse, anything else no input (the pad byte 8). Each reader returns a direction in bits 0-3 (8 is neutral) and
buttons in bits 4-6.

| | Keyboard (`ReadKeyboardPad`) | Joystick (`ReadJoyPad`) | Mouse (`ReadMousePad`) |
|---|---|---|---|
| Direction | arrow keys (scan 48h up, 50h down, 4Bh left, 4Dh right) and the keypad diagonals (47h, 49h, 51h, 4Fh), mapped through `keydirtab` | the low or high byte of the sampled joystick bits through the same table, only when the joystick is present (`joypresent`) | the pointer's offset from the screen centre (`A0h`, `64h`) through `vtoa`; none inside a radius of 50 (`9C4h` is 2500, the squared radius) |
| B (`$10`) | Ins (52h) or Alt (38h) | button 1 | left mouse button |
| C (`$20`) | Enter (1Ch) or Space (39h) | button 2 | right mouse button |
| A (`$40`) | Ins + Enter, or Alt + Space, together | buttons 1 and 2 together | both mouse buttons together |

Code. A pressed together with another button replaces the pair: A is a chord on all three devices, not a third
button. A player on a one-button input would have no A (line change, hold). The queue entry rate is one per 5 timer
ticks. The timer is the 100 Hz PIT (divisor `$2E9C`, see [Frame timing](#frame-timing-d7-and-random-numbers)), so
20 records a second, and each record is read for 3 frames, which gives the 60 fixed frames a second. The three games
therefore sample input at the same effective rate; only the 95 PC samples are held for 3 frames.

### Option spec: control style

A value `control_style` of GENESIS, SNES or PC selects the button map of the second table (as data: action per button per
situation), the goalie take-over rule (B hold, X, or none), whether defenders can be taken by L / R (SNES only), the line-change
button (A hold, Select, A), and the B + C chord (GENESIS only). A port with a modern pad can bind the map to any of
its buttons; the style fixes the *actions*, not the physical keys. **Test:** feed each style the same scripted presses
(pass, shot, hold, change player, burst) and assert the same assignment results; assert that a GENESIS B + C press does
not change the controlled player and that its release is swallowed.

## Rink geometry, scaling and camera

Scope: the rink dimensions the physics and AI use, the projection from rink units to the screen, and how the camera
follows the puck. Re-verified against code the numbers on the lineage pages
([95 PC lineage](https://github.com/abdulahmad/NHL95PC/blob/main/docs/CONSOLE_LINEAGE.md#rink-size-aspect-ratio-and-per-axis-scale)):
every wall, blue-line and goal-line value there matches the code; the "units per foot" and "feet" rows are arithmetic
on those values with real rink sizes, not code.
Files: 94G `src/ram94.asm` (`Blueline`, `Sideline`, `goalline`), `src/engine/collide94.asm` (`checkwallcoll`),
`src/engine/logic94.asm` (`checkwindow`, `freezewindow`), `src/engine/video94.asm` (`updatescroll`, `find3d`); 94S
`src/routines/collide/checkwallcoll.asm`, `src/routines/logic/collisions/checkwindow.asm`,
`src/routines/video/rink/{find3d,updatescroll}.asm`; 95 PC `src/engine/collide/checkwallcoll.c`,
`src/engine/hud/checkwindow.c`, `src/engine/input/CanBlockShot.c`, `src/engine/pass/dopass.c`,
`src/engine/intro/FadeOutPalCycle.c` (`viewscrollx`, `viewscrolly`), `src/front/main/DrawFrameSprite.c`.

### Rink dimensions (rink units; one unit is one pixel on both axes)

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Side boards (x, from centre) | `$88` = 136 (`checkwallcoll`; `Sideline`) | `$88` | `0xA0` = 160 |
| End boards (y, from centre) | `$12A` = 298 | `$12A` | `0x108` = 264 |
| Corner circle radius | `$40` = 64, centres at (boards - 64) on both axes | same | `0x40` = 64 |
| Corner test | inside when distance squared <= `$1000` | distance approximated as max(|dx|,|dy|) + min / 4, wall when that is $41 (65) or more (`checkwallcoll.asm` `.t2`-`.5`); on the diagonal the estimate is 0.88 of the true distance, so the 94S corner wall sits about 73 out at 45 degrees against 64 in 94G | pushes back at distance >= `0x40` |
| Blue line (y, from centre) | `$58` = 88 (`Blueline`) | `$58` (`DumpInTarget`, `assdefo`) | `0x4E` = 78 (`CanBlockShot`, `OneTimerChk`) |
| Goal line (y, from centre) | `$108` = 264 (the puck / shot code) | `$108` (`assgoalie.asm:417`) | `0xE8` = 232 (`dopass.c`) |
| Boards behind the goal line | 34 | 34 | 32 |
| Blue line to goal line | 176 (`goalline`) | 176 | 154 |

Code. 94G and 94S share a rink. 95 PC's is 24 units wider and 34 shorter, with both blue lines and goal lines pulled
in; the code has no per-axis scale factor, so x and y are the same unit. The lineage page's conversion to feet
(3.20 / 2.98 for 94G, 3.76 / 2.64 for 95 PC units per foot) comes from dividing these by a 200 x 85 ft rink and is
only a description. The 94G constants `goalline` (176) and the `$108` goal-line y give the same 264 as `Blueline` + 176.
Net position: the nets are objects 12 and 13, put back at each faceoff at x 0, y +/-`$10C` (268) in 94G
(`logic94.asm` lines 6049-6058) and 94S (`puckfaceoff2.asm` lines 134-139) and y +/-`0xEC` (236) in 95 PC (`puckfaceoff.c`
lines 239-244), 4 units behind the goal line in all three; `checkgoal` measures from that object. Size: see
[Net frame and goal mouth](#net-frame-and-goal-mouth-checkgoal).

### Projection to the screen

| | 94G (`find3d`) | 94S (`find3d.asm`) | 95 PC |
|---|---|---|---|
| Screen x | x - `Hpos` + `$100` (sprite origin), off screen outside -144..144 | x - `Hpos` + `$80`, off screen outside the same range | sprite x = x + `0xC0` minus the scroll (`DrawFrameSprite`) |
| Screen y | `$F0` - (y - `Vpos` + 1.5 z) (`$F0` = `$70` + the `$80` sprite origin) | `$70` - (y - `Vpos` + 1.5 z) (the flip constant is `$70` = 112; off screen at `$4E20`) | sprite y = `0x140` - y minus the scroll |
| Height lift | 1.5 z (z + z / 2) | 1.5 z (z x 3 / 2) | 1.5 z: `DrawFrameSprite(frame, x, z * 3 / 2 + y, ...)` for any object with z above 0 (`changeplayer.c` lines 337-350, 377-379) |
| Horizontal screen (`sfhor`) | x and y swapped, one axis negated, offset `horoff` | swapped, y negated, minus `$C5` (= 197, the same as 94G's `horoff` in `video94.asm` line 593) | none |
| Visible area | 256 x 224 | 256 x 224 | 320 x 168 above a 32-line score bar (`SetZoneScreen` width `0x140`, height `0xA8`) |
| Rink scroll | `Hscroll` = -`$40` - `Hpos`, `Vscroll` = -`Vpos` (`updatescroll`) | `updatescroll.asm` (rows queued as the view moves) | `viewscrollx` = `camx` + `0x20` clamped 0 to `0x40`; `viewscrolly` = `0x140` - `camy` - `0x54` clamped 0 to `0x1A8` |

### Camera (`checkwindow`)

The camera follows a target: the puck carrier (or the puck when loose), plus a lead in y.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Target y | carrier `Ypos` + `Yvel` / 128 + `yleader` | the same | carrier `Ypos` + `Yvel` / 256 + `yleader` |
| `yleader` | grows toward the attacked end by 2 x `d7` per call, limit +-`$32` (50) | limit +-50 by `impactstep` per call, which `Gameloop.asm` sets to 2 x `d7` (lines 27-37), so the same rate as 94G (`checkwindow.asm` lines 14-33) | +-2 per call toward the attacked end, limit +-`0x32`; when the referee carries the puck it is set to -`Yvel` / 256, which cancels the `Yvel` / 256 term so the camera aims at the referee's y with no lead |
| Dead zone | y within -10..+10 of `Vpos`; x within -40..+40 of `Hpos` | the same (`$FFF6`, `$000A`, `$FFD8`, `$0028`) | `ym` = 10, `xm` = `0x28` = 40 (0 at a faceoff dot) |
| Scroll limits | `Vpos` -200 to `$100` (256); `Hpos` +-`$3C` (60) | `Vpos` -199 to `$100`; `Hpos` +-60 | `camy` -188 (`-0xBC`) to 236 (`0xEC`); x target within +-`0x20` (32) of `camx` per step |
| Step | distance / 16, at least 1 | distance / 16, at least 1 (the comment says 8) | distance / 16 (/ 8 when the carrier skates fast, `Yvel` over 100 toward the goal), at least 1; capped at `0x20` per step in y (play stopped) and x |
| Lock | `freezewindow` sets `sfslock`; the old `xc1` / `yc1` are used | `sfslock` keeps the old target | `sflags` bit 6 keeps the old target |
| Extras | none | none | highlight mode (`gmode` bit 7): fixed point (-100, 15) with a slow pan; penalty count-down and referee steps follow the referee and lock onto the faceoff dot when he skates to it |

Code. The 95 PC lead divides `Yvel` by 256 where the 94 games divide by 128, so for the same velocity number the
95 PC lead is half as long; the velocity scales turn out to be close, so it can be converted: a position moves by `Yvel` x 16 / 65536 pixels per step in 94S (`velstep` = 16 x `d7`) and 95 PC (`findpc.c` `Ypos += Yvel * 0x10`), and by `Yvel` x `$11` x `d7` / 65536 in 94G (`logic94.asm` line 159, `mulu.w d7,d4`). The 94 lead of `Yvel` / 128 pixels is therefore about 32 steps of motion (half a second at 60 steps a second), the 95 PC lead of `Yvel` / 256 about 16 steps (a quarter second): the 95 PC camera looks half as far ahead. The 94G lead
grows by `d7` and so depends on the frame time; the 95 PC lead grows by a fixed 2 per step.

### Option spec: rink and camera style

A value `rink_style` of GENESIS (also SNES) or PC selects the wall, blue-line and goal-line constants above, and
`camera_style` selects dead zones, limits, lead and step. The projection (1.5 z lift, unit per pixel) is common; a
port that draws at a different resolution scales it afterwards, not inside the physics. **Test:** drive a puck at a
side board and an end board in each style and assert the contact positions are 136 / 298 (GENESIS, SNES) or 160 / 264
(PC); assert a carrier at the neutral zone moves the camera only after leaving the 10 / 40 unit dead zone.

## Frame timing (`d7`) and random numbers

Scope: how long a logic frame is, what the elapsed-frame count `d7` scales, how the game clock is driven, and which
random generator each game uses. This decides what a "per call" number elsewhere on this page means in a fixed-step
port. Files: 94G `src/engine/hockey94.asm` (`DoGameFrame`, `periodicevents`), `src/engine/video94.asm` (`VBlank`
clock), `src/engine/logic94.asm` (`updateplayers` speed scale), `src/engine/middle94.asm` (`randomd0`), `src/ram94.asm`
(`jps`, `jiffy`), `src/front/optsetup94.asm` (seeding); 94S `src/routines/hockey/{Gameloop,DoGameFrame}.asm`,
`src/routines/main/CheckPAL.asm`, `src/routines/video/NMI_SendOAM.asm` (`NMI_Tick`),
`src/routines/middle/{RandomWord,randoma8}.asm`, `src/routines/middle/math/randomd0A.asm`; 95 PC
`src/front/main/RunGameFrames.c`, `src/front/main/main.asm` (`SampleInputTick`), `src/lib/ea/ea_timer.asm`
(`InstallTimer`), `src/engine/hockey/{DoGameFrame,ClockTick,periodicevents}.c`,
`src/engine/asm_helpers/asm_helpers.asm` (`randomd0`).

### The frame step

| | 94G | 94S | 95 PC |
|---|---|---|---|
| What starts a logic frame | `DoGameFrame` waits until `Vcount` (a vblank counter, bumped in `VBlank`) has moved; `d7` = vblanks since the last frame | `Gameloop` waits for `Vcount` to move; `d7` = elapsed counts | `RunGameFrames(n)`: the main loop turns timer ticks into `n` whole frames; there is no `d7` |
| Frames per second | 60 (NTSC) or 50 (PAL), or fewer when a frame overruns | 60 on both: on PAL `NMI_Tick` adds `vcountstep` = `$3333` (0.2) to a fraction each vblank, so `Vcount` gains 1.2 per 50 Hz vblank | 60: a 100 Hz timer (`InstallTimer` loads PIT divisor `$2E9C` = 11932) and `frameaccum += ticks * 6; n = frameaccum / 10` |
| `d7` | whole vblanks since the last frame (1 when on time, 2 when a frame was dropped) | the same, as the elapsed `Vcount` | always 1 frame; none of the "x d7" terms exist |
| Pre-scaled steps | none; each routine multiplies by `d7` | `timestep` = `d7`, `impactstep` = 2 `d7`, `velstep` = 16 `d7`, `gravstep` = 96 `d7` (set once in `Gameloop`) | fixed: step 16, gravity 96 (lineage page), no scaling |
| Position step per frame | `$11` (NTSC) or `$16` (PAL) x `d7` (`updateplayers`; `PalMode` from the VDP status bit at boot) | `velstep` = `$10` x `d7` | `0x10` (lineage page) |
| Input read | every vblank (`ReadJoyData`) | `ReadPads` in `Gameloop` | one record per 3 frames (`inputframes` = 3) |

Code. In 94G the PAL step of `$16` x 50 = 1100 against `$11` x 60 = 1020 per second, so a PAL 94G skates about 8 %
faster in game terms (the RAM comment says "faster skating"); 94S and 95 PC are normalised to a 60-step clock instead.
94G also tests `PalMode` in `onetimer94.asm` with a comment that says the byte is never set, which is stale:
`Begin` in `hockey94.asm` is the only writer (`move.w d0,(PalMode).w`, d0 = VDP status bit 0 after the RAM clear) and every reader (`logic94.asm` line 155, `onetimer94.asm` lines 24 and 311) runs after it, so a PAL console has `PalMode` set in every game and the one-timer speed and distance scales use `$16` there too (the `.div` branch "always is" comment is wrong for PAL). Settled by tracing the writers. `d7` is also used for animation frame time, timers in the
assignments (see [CPU AI](#cpu-ai-and-difficulty)), crowd decay and friction.

### The game clock

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Driven by | the vblank handler: `gameclock+2` loses `jiffy` ($10000 / `jps` = `$AAA`) each vblank; a borrow takes one game second | `Gameloop`: per elapsed frame (`d7` times), the same `$0AAA` | `ClockTick` once per frame: `clockticks` counts 24 (`0x18`) per game second |
| Steps per game second | 24 (`jps`) | 24 | 24 |
| Real time per game second | 0.40 s at 60 Hz, 0.48 s at 50 Hz | 0.40 s on both | 0.40 s |
| Drops a frame | the clock keeps running (it is in the vblank handler) | the clock ticks `d7` times | `n` frames run, so the clock catches up |
| Stopped by | `gmclock`, pause (`sfpz`), or shootout mode | `gmclock`, pause, penalty shot timer | `gmode` bit 0, penalty shot (`penshotlive`) |
| "Once per second" jobs | `lldisp` counts down by `d7` and reloads `jps` (24) (`periodicevents`: goalie pull check, crowd excitement, late-game song, bench energy, injury box, power play) | `periodicevents` | every 24th frame (`lldisp`, toggling `lldispodd`) |

Direction. `gameclock` counts down (time left) in all three: 95 PC `ClockTick.c` does `gameclock = gameclock - 1`, the period starts at `gameclock = PerTimeTotal` (`ResetClock.c`) and ends at 0 (`assrefwhistle.c`: `!gameclock && !clockticks[0]`); 94G `subq.w #1,(gameclock)`; 94S `Gameloop.asm` `dec.w gameclock` (the clock is loaded as "clock seconds left" in `SaveRegsStartHL2.asm`). So `chk4lc`'s `gameclock` < 15 means under 15 s left. 95 PC names the elapsed time `left` in `setInjuryType` (`left = PerTimeTotal - gameclock`, minus 1 when under 60 with `clockticks` running) and `GetPeriodTimeRemaining.c` returns elapsed time too; both mean time into the period, as `GetPeriodTimeRemaining.asm` in 94S does (`sbc.w gameclock`), so the injury clock stamp is elapsed time.

Code. So a 5-minute period is 300 x 24 = 7200 steps, about 2 minutes real. A fixed-step port at 60 steps per second
with the clock at 24 steps per game second reproduces all three; the PAL variant of 94G needs a 50-step-per-second
base and the larger step to match. The "24 steps per second" of the 95 PC lineage page means 24 steps per game second.

### Random numbers

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Generator | 32-bit linear congruential: `seed = seed x $BB40E62D + 1` (`randomd0`) | two 16-bit shift-register generators (`seed`, `seed+2`; feedback `$1D87`; seeded `$A5A5` / `$B4B4` when 0), summed (`RandomWord`) | the 94G generator (`seed` x `$BB40E62D` + 1 in `randomd0`) |
| Range 0..n-1 | bits 8-23 of the seed x n >> 16 | n < 256: low byte of the word x n >> 8 (`randoma8`); n >= 256: 16-bit multiply (`randomd0A`) | bits 8-23 x n >> 16 |
| Signed range | `randomd0s`: random(2n) - n, values -(n-1)..n-1 | `randomd0s` | no `randomd0s`: written inline as `randomd0(2n) - n`, values -n..n-1 (`checkgoal.c` line 115, `assrefwhistle.c` line 193) |
| Seeding | from `HVcount` (the beam position) at Start press and demo start (`SetupStart`, `SetupDemo`) | no outside seed: both words start at 0 and become `$A5A5` / `$B4B4` on first use (`RandomWord.asm`); `IntroSequence` calls `RandomWord` every intro frame and `Gameloop` every game frame, so the state depends on how long the intro and menus run | mixed with `VisTeam` and `HomeTeam` at the game intro; the seed is saved and restored in saved games |
| Advanced per frame | no fixed call; only state-dependent calls (see below) | `Gameloop` calls `RandomWord` once or twice every frame, before the logic | yes: `DecayCrowdLevel` rolls every step while the crowd level is 0, plus state-dependent calls (see below) |

Code. A port that wants repeatable replays needs a seed it controls; 94G and 95 PC share the same sequence for the same
seed. 94S advances its generator every frame whether or not anything asks for a number, so 94S outcomes depend on the
frame count; 94G and 95 PC are traced below.

**RNG calls per frame (94G and 95 PC).**

| | 94G | 95 PC |
|---|---|---|
| Loop | `Gameloop` -> `DoGameFrame` once per vblank batch (`d7` = frames elapsed), `periodicevents`, `updateplayers` | `DoGameFrame`: `periodicevents`, `updateplayers`, `checkwindow`, `updatereplay`, once per step |
| Unconditional `seed` use | none: `Gameloop`, `DoGameFrame`, `periodicevents`, `PenaltyManager`, sound and arena animation have no `randomd0` (the engine files with `randomd0` are `collide94`, `logic94`, `hockey94` (`ResetClock`), `middle94`, `onetimer94`, `scoreboard94`, `setup94`, `shootoutpath94`) | `DecayCrowdLevel` (from `periodicevents`, every step): `randomd0(0x10)` whenever `Crowdlevel` is 0 after the decay, so one call per step in a quiet arena |
| Crowd | animation and the extra frame use `HVcount` (`updatecrowdf`), not the generator | the 20 rink-object slots: a free slot rolls `randomd0` when its timer runs out (spawn id, release delay); `updatecrowdf` once a second: `randomd0` for a crowd sound while the clock is stopped and `Crowdlevel` > `$258`; `Crowd_Noise` rolls 6 for pitch and pan when it runs |
| Energy drain | `HVcount` & `$7F` (no call) | `EvadePlayers` `.sube`: `randomd0(0x80)` per accelerating skater per step (not the referee or goalies, clock running, line changes on) |
| Computer puck carrier (`asspuckc`) | `chk4pass`: `randomd0` of `$10` + `spodds` every pass unless `threat` is set, and `randomd0(6)` for the target when it passes; `chk4shot` only when `Vcount` bit 1 is clear (human-team carriers always) | `chk4shot` then `chk4pass` (`asspuckc.c`), each returning at the first that acts; `randomd0(4)` for `temp3` |
| Computer skaters | `check4check` rolls `randomd0` (range `$28` - `checking`, doubled with penalties on) each pass for a skater reached through `assnearest`, `asswingd` or `assfwatch`; `asswingo` and `asscentero` roll `randomd0s` only when `temp1` (a countdown of `aidef` frames) expires | `checkcheck`, `PassLaneChk`, `checkob` rolls, same pattern; not counted per step |
| Per frame total | not constant: 0 with nobody carrying and nobody near the puck; otherwise 1 to several per pass | at least 1 per step in a quiet arena, more in play |

Code. Two ports that must keep `seed`-dependent behaviour in step with the originals have to advance the generator the
same way, which in 95 PC means the quiet-arena roll every step and in 94G means that a skipped (merged) frame also
skips its rolls, because `DoGameFrame` runs once for `d7` frames. A port with its own seed does not need either: the
gameplay does not depend on the number of calls, only on the distribution of each roll. The calls were counted from the
code paths named, not run, and the computer-skater rows list call sites, not an exact per-frame number.

### Option spec: timing and random style

A value `time_style` of GENESIS, SNES or PC selects the step base (60 or 50 steps per second, `d7` scaling or fixed), the
position step (`$11` / `$16`, `$10`), and the clock steps per game second (24 for all). `rng_style` selects the LCG
(GENESIS, PC) or the shift-register pair (SNES), and whether the generator advances every frame (SNES). **Test:** run
7200 steps and assert a 300-second period ends; run a seeded LCG for 10 outputs and compare with the code's recurrence;
for SNES assert two `RandomWord` calls per frame advance the state.

## Game modes and options

Scope: the play modes each game offers and where the gameplay options are stored and edited. The setup and pause-menu rows
of 94G and 94S are in [Menus and setup options](#menus-and-setup-options); the rule effects of each option are in
[Period length and overtime](#period-length-and-overtime) and [Penalty and rule options](#penalty-and-rule-options).
Files: 94G `src/front/optsetup94.asm`, `src/ram94.asm` (`OptPlayMode`, `OptLine`, `OptPen`, `FourWayPlay`); 94S
`src/routines/optsetup/*.asm`; 95 PC `src/include/vars.h` (`GameOpts`), `src/pc/{mode_settings,exh_settings,league_settings}/*.c`,
`src/front/lockerroom/DrawPanel3D.c`, `src/front/savegame/*.c`.

### Play modes

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Modes | Regular Season, Continue Playoffs, New Playoffs, New Playoffs / 7 game, Shootout (`OptPlayMode`) | Regular Season, Cont. Playoffs, New Playoffs, Best of 7, Shootout | `gamemode` 0 Exhibition, 1 Playoff, 2 League (`DrawSettingsHeading`); no shootout |
| Where the mode is stored | `OptPlayMode` (word); `gamelevel` is the playoff round | same idea | `gamemode`; each mode keeps its own saved state (`SaveModeState` / `LoadModeState`: `exhstate`, `postate`) |
| Rules editable during the mode | all rows on the setup screen | all rows | Exhibition: all; Playoff: the mode dialog; League: the mode dialog is view only (`ModeSetViewLoop`), so rules are fixed for the season |
| Playoff series length | playoffs use the round (`gamelevel`); `bosgames` is the game number 0-6 inside a best-of-seven series, 7 when not in one; the 7-game entry is a separate mode | `NewPO.asm`: play mode 2 (New Playoffs) sets `bosgames` = 7, single games; play mode 3 (Best of 7) clears `bosgames` and the series wins (`gspotwins` / `gspobwins`), and 4 wins decide a series (`ResolveGames.asm`; `clockcont_0.asm` shows the cup when the winner already had 3); `bosgames` and the wins go into the password (`EncodePW`, `ReadPassBits`) | `optbits12` = 1, 3, 5 or 7 games (`LeagueOptsToBits`), used by `IsCupClinched`; the league dialog greys out shorter lengths once games have been played (`LeagueSetHitTest`) |
| Players | 1 to 4 (4-way adaptor) | multitap (lineage page) | two controllers, device per side (mouse, joystick 1 or 2, keyboard) |

### Option storage

| Option | 94G | 94S | 95 PC (`gameopts` bit) |
|---|---|---|---|
| Period length | `Optperlen` (5, 10, 20 index) | period row | `pertime` bits 10-11 (`PerTimeTab` index); shown only in the exhibition and league dialogs |
| Penalties | `OptPen` (Off, On, No off-side) | Penalties row | separate bits: offsides (bit 1), two-line pass (bit 3); `optbit0` is the penalties switch (`AddPenalty.c` line 19, `Bcheck.c` line 17, `FallDown.c` line 177, `QuickShotChk.c` line 11, and `checkob.c` line 485, where it adds half again to a value), `optbit4` is injuries (`FallDown.c` lines 130 and 171), `optbit5` is only stored by the dialogs (`MenuExhibitionSettings.c`, `LeagueSettingsDlg.c`; no reader in `src/engine`, C or asm) |
| Line changes | `OptLine` (On, Off, Auto) | Off, On, Automatic | line changes (bit 2): on or off |
| Full overtime | no | no | `fullot` (bit 9), see [Period length and overtime](#period-length-and-overtime) |
| Goalie control | `OptGoalie` setup row | setup row | not a game option (see [Who can control the goalie](#who-can-control-the-goalie)) |
| Music and sound | `MusicOn` and menu | menu | music (bit 6), sound effects (bit 7), announcer speech (bit 8); greyed out by the sound device (`sounddev`), speech needs music on |
| Series length | none (round and `bosgames` game number) | mode choice | `optbits12` (bits 12-14: 1, 3, 5 or 7) |

Code. Switching 95 PC line changes off in the mode dialog (`MenuModeSettings`) clears the line-change box and every
player's `pflags2` bit 3, and resets all energy words (`hmtmpde`, `awtmpde`) to `0x1000`, so energy is full at once; 94G
and 94S do not reset energy on that switch (their `RestoreBenchEnergy` exits when `OptLine` is non-zero).

### Option spec: mode and option style

A value `mode_style` of GENESIS, SNES or PC selects the mode list (with or without Shootout, Exhibition / Playoff /
League), where options are locked (PC League), and the penalty-option representation (one 3-way setting or separate
offsides and two-line-pass switches). **Test:** for each style list the modes offered; in PC League assert the rule
options cannot change; in PC set line changes off and assert every energy word is `0x1000`.

## Computer pass choice (`chk4pass`) and the control hand-off

Files: 94G `src/engine/logic94.asm` (`chk4pass`, `passto`, `passtoa0`, `setc1player`, `restorepl`); 94S
`src/routines/logic/puck/chk4pass.asm`, `puck/dopass.asm` (`AssignPadIfFree`); 95 PC `src/engine/pass/checkob.c`
(`chk4pass`), `pass/dopass.c`, `pass/passtoa0.c`, `pass/PassLaneChk.c`. The caller in all three is the puck-carrier
and goalie assignments (`asspuckc`, `assgoalie`); a pass ends the calling assignment (`assexit`) for a skater.

| Step | 94G | 94S | 95 PC |
|---|---|---|---|
| Roll when no opponent is close (`threat` = 0) | `randomd0($10 + spodds)`, pass when 12 or less: 13 of (16 + `spodds`) | `randoma8($10 + spodds)`, pass when under 9: 9 of (16 + `spodds`) | `randomd0(spodds + 0x10)`, pass when 9 or less: 10 of (16 + `spodds`) |
| With `threat` set | always looks | always looks | always looks |
| Receiver | `randomd0(6)` (+6 on the visitor team), not himself | the same | the same |
| Receiver refused when | `position` <= 0 (goalie), `pf2unav` set, `pfalock` set | the same | `position` <= 0, `pflags2` bit 2, `pflags` bit 5 (the same flags) |
| Skater in own end, puck near the goal line | puck x within +/-40 and puck y beyond +/-204 (`$CC`, `$FF34`): no pass | the same limits to a unit (`$FFD7`, `$29`, `$FF33`, `$CD`: x within -41..+40, y beyond -205..+204) | puck x within +/-50 and y beyond 172: no pass when y is under 235; otherwise the receiver must be 60 or more from the centre, and a receiver on the other side across the far line is refused |
| Offsides on, receiver across the blue line (y 88 in the shooting direction) | no pass | no pass | allowed only as a drop pass: `PassLaneChk` (despite the name, the drop-pass test used by `dopass` for `ScatterPass`, see [Shot lane and shot blocks](#shot-lane-and-shot-blocks)) must return 1; the target is stored in the passer's word `48h` |
| Receiver within 15 of the passer's y while behind the blue line | no pass if the receiver is more than 15 units farther back (`$FFF1`) | the same | `PassLaneChk` (the drop-pass test) replaces the refusal: only a drop pass is made |
| Two-line pass option | none | none | `twolinepass` on: refuses a receiver with `pflags2` bit 7 set when the passer is behind -78 and the receiver is forward |
| Lane test | one direction (`vtoa`) is compared for the 6 opponents; an opponent nearer than the receiver in the same direction blocks the pass | direction `puckdir` - 4 compared against the same 6 opponents using `puckdist2` | the same compared directions plus, for a goalie passer, an opponent under 30 away blocks the pass; under 60 within 2 steps of the direction; under 40 at 3 or 7 steps |
| On a pass | `dopass(passdir)` and the assignment ends (`assexit`) | the same | the same |

Code. The roll is the single biggest number: the computer without pressure passes 81 % of the time at `spodds` 0 in
94G, 56 % in 94S, 62 % in 95 PC. The 94G constant is `$C` (`cmp #$C; bgt`). The 94S constant is 9. The 95 PC C test
reads `> 9`. The 94S comparison is `cmp #9; bcs`, so 8 is the highest roll that passes.

Control hand-off when a pass leaves. Only a human goalie's pass moves the pad on the pass itself:

| | 94G `passto` | 94S `dopass` | 95 PC `dopass` |
|---|---|---|---|
| Who | passer is `pfjoycon` and `position` = 0 | goalie with a pad | goalie with `pflags` bit 3 |
| Receiver already under a pad | nothing (bit 3 of the receiver's `pflags`) | `AssignPadIfFree` fails | nothing (`target->pflags & 8`) |
| Hand-off | `setc1player` / `setc2player` (the pad of the passer), or co-op / head-to-head by team; receiver's `pflags3` bit 6 is set | `AssignPadIfFree`, then `findpc` if the goalie still has a pad | `restorepl` on the passer's pad slot, or `changeplayer` |
| Goalie stops | via assignment | `Xvel`, `Yvel` = 0 | `pflags2` bit 1 |

A skater's pass changes no pad in `passto` / `dopass`. The pad reaches the receiver later through the receive
assignment (`$13`, inserted by `passtoa0`) and `findpc`, and that part is covered by the existing "Pass and puck
pick-up" section. 94G sets `tmpasses` for the passer's team in `passtoa0`; PC does the same except in highlight mode.

Option spec: `cpu_pass_style` = `94g` | `94s` | `95pc` sets the pass roll constant (13, 9 or 10 outcomes), the offsides
rule (no pass, or only a drop pass), the goalie-passer lane distances (PC only) and the `twolinepass` rule
(PC only). **Test:** with `threat` = 0, `spodds` = 0 and 100000 seeded calls count the pass starts: 81 %, 56 % and 62 %
within 1 %; with offsides on put a receiver across the blue line and assert 94G / 94S refuse and 95 PC passes only when the drop-pass test holds.

### Control hand-off after a skater's pass

Files: 94G `src/engine/logic94.asm` (`passtoa0`, `asspassrec`, `doinput`), `src/engine/collide94.asm`
(`.setd0player` in `puckglue`); 94S `src/routines/logic/puck/dopass.asm`, `assignments/asspassrec.asm`,
`collide/puckglue.asm`, `logic/PuckCarrierPad.asm`, `logic/AssignPadIfFree.asm`; 95 PC `src/engine/pass/passtoa0.c`,
`pass/dopass.c`, `input/doinput.c`, `puckphys/puckglue.c`, `goal/GiveControl.c`. Only a goalie's pass moves a pad at the
moment of the pass (see [Computer pass choice](#computer-pass-choice-chk4pass-and-the-control-hand-off)). For a skater's
pass the pad moves later:

| Moment | 94G | 94S | 95 PC |
|---|---|---|---|
| At the pass | `passtoa0`: `passReceiverPlayerNum` = receiver, receiver gets assignment `$13` (`apassrec`); no pad change | `dopass` stores the passer's pad in `passpad` for his team; the receiver gets `asspassrec` | `passtoa0`: `passplayer` = receiver, assignment `$13`; no pad change |
| Receiver's assignment, receiver already under a pad | `asspassrec` ends at once (`pfjoycon` set); control of a one-timer goes through `doinput_onetimer` / `assonetimer` with `inputjoy` = the pad | pad owner presses A (`$0080`) for `onetimerreq`, or B to leave | `asspassrec` hands over to `assonetimer` at once |
| Receiver without a pad | waits (`temp4` counter, `pfdoff` set); the computer may start a one-timer when his team has no pad, in the attacking zone (1 in 8 outside it, `randomd0(8)`) | waits `passwait`; a one-timer starts at random (half the time, bit 7 of `RandomWord`) only when his team has no pads and only beyond the blue line | waits until the puck is slow; the computer may arm a one-timer (`OneTimerChk`) only when neither pad is on his team |
| Human presses the one-timer button while the pass is in flight | `doinput_onetimer`: `assreplace` of `assonetimer` (`$23`) on the receiver; the pad stays on the passer | A: `onetimerreq` and `AssignPadPlayer` to the receiver | C: the pad is moved to the receiver at once with `restorepl`, `onetimerflag` = 1 |
| Receiver takes the puck | `puckglue` (`collide94.asm` `.setd0player`): nothing if a pad already has him; else the pad of his team (`cont1team` / `cont2team`; pads 3 and 4 are also checked when present) switches to him, pad 2 first if `lastplayer` is pad 2's player | the pad saved in `passpad` goes to him if he is the intended receiver (`AssignPadIfFree`); any other pickup: `PuckCarrierPad` gives the next pad of his team in turn (`puckpadnext`), if he has none | `puckglue` calls `GiveControl`: the same rule as 94G (pad 2 first when `lastplayer` is pad 2's player), through `restorepl` |
| Missed pass, picked up by the opponent | the same pickup rule for the new carrier's team | the same | the same |

Code. The 94G and 95 PC rule picks the pad by team and `lastplayer`: pad 2 if `lastplayer` is pad 2's player, else pad 1
(when his team is that pad's team). A pass therefore comes back to the pad that threw it, but a loose puck picked up by a
pad-less teammate always goes to pad 1, whoever was last. 94S ties the intended receiver to the passer's pad through
`passpad`, and for every other pickup rotates between the team's pads (`puckpadnext`). The difference shows only with two
pads on one team. The 94G `pflags3` bit-6 write in `passto` is for a goalie pass only (the receiver is not joystick
controlled), so a skater's pass never sets it.

Option spec addition: `pass_handoff_style` = `94g` | `94s` | `95pc` selects the pickup rule (team and `lastplayer`, or
`passpad` with rotating pads) and whether the one-timer button moves the pad at once (PC, 94S) or only the assignment
(94G). **Test:** two pads on the home team, a computer teammate loses the puck and a pad-less teammate picks it up twice in a row;
assert pad 1 both times for `94g` / `95pc`, and pad 1 then pad 2 (rotation) for `94s`. Then pad 2 passes to a free
player; assert pad 2 takes him in all three.


## Shot lane and shot blocks

Files: 95 PC `src/engine/penalty/InProgress.c` (`ShotLaneOpen`), `src/engine/penalty/QuickShotChk.c`,
`src/engine/pass/dopass.c`, `src/engine/pass/PassLaneChk.c`, `src/engine/goalie/assgoalie.c`,
`src/engine/input/CanBlockShot.c`, `src/engine/input/Holdplayer.c`, `src/engine/checking/TryBlockShot.c`,
`src/engine/checking/BlockShotDive.c`, `src/engine/pass/checkob.c` (`check4check`); data `blockspd` and `blockspd_y` in
`src/data/engine/game_saveload.asm`. 94G (`logic94.asm`) and 94S (`src/routines/...`) were searched for `ShotLaneOpen`,
`shotontarget`, `shotongoal`, `CanBlockShot`, `BlockShotDive` and the block frames (`SPAblockleft`, `SPAblockright`,
`SPAblockfront`, `SPAblockknee`) and have none of them. Only 94G's `shotplayer` store at line 1912 and its use at
2683 are shared.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Shot-lane test (`ShotLaneOpen`) | none | none | the puck carrier's lane is open (result 1, `shotontarget` = 1) when he is in the attacking half and every opposing skater (`position` > 0) is either behind him (y more than 4 past the carrier toward the goal is a fail) or skating away, or farther from the goal point (y = 232) than he is |
| Where it is used | | | `dopass` (shot start: `shotongoal` = `shotontarget`), `QuickShotChk`, `assgoalie`, `PassLaneChk` |
| Goalie response | | | `assgoalie`: when the puck is 30 or more away and `|pucky|` is under 116, an open lane sets `regd4` to `0x14` (`0x1C` when `sflags` bit 3), else `0x12` (`0x1A`) |
| Quick-shot test (`QuickShotChk`) | none | none | option bit 0 on, play on, the carrier skates toward the goal and faces it (direction 3-5 toward the top goal, not 2-6 by end), an open lane, `|y|` at most 228, goalie in net: a shot on goal counts |
| Drop-pass test (`PassLaneChk`) | no equivalent test found | no equivalent test found | not a goalie, lane blocked, passer past 78 toward the goal and not deeper than 118, receiver behind him within 60 in y and 40 in x, both skating that way, and the receiver's travel direction within one step of the way to the passer: the pass is a drop pass (`ScatterPass`) |
| Shot block by a skater | none | none | `CanBlockShot` then `BlockShotDive` |

Shot-block rules in 95 PC.

| Item | Rule |
|---|---|
| Computer trigger | `check4check` finds nobody to check, then `TryBlockShot`: `n` = 8 (4 when `gmode2` bit 5 is set and the player is on the side `gmode2` bit 6 names), + 15 - `aidef` (byte `5Ah`), halved; `randomd0(n)` of 0 or 1 passes (2 chances in `n`) |
| Human trigger | the hold button (`Holdplayer`): no impact target, no opponent in reach for a hook (`OppInReach`), then `CanBlockShot` |
| `CanBlockShot` | not when the player's team has the puck; puck 78 to 232 from centre; puck within 80 of him; puck heading for his goal (`puckcross` side at least 10); the shooter (carrier, or `shotplayer` of the other team when the puck is loose and moving at him) is in a shot / one-timer / fake shot frame; the player is between the puck and his goal and nearer the goalie than the puck; a computer-controlled player (no `pfjoy`) may not be straight sideways, must be 128 or more deep and within 100 of the middle |
| Dive direction | `CanBlockShot` returns 2, 3 or 4 (the turn + 1) or 10 (straight); 3 and 10 are the high blocks, 2 slides one way (speeds negated, `dir` < 3) and 4 the other |
| `BlockShotDive` | locks the animation (`pfalock`), faces the puck; high block: `SPAblockknee` if `puckz` < 3 and `puckvz` < 2000 else `SPAblockfront`; slide: speed from `blockspd` / `blockspd_y` (axis 4242, diagonal 3000 for a facing), old velocity cut by 1/8 when it opposes, otherwise by 1/2 when faster than the new speed, else 1/8, then the speed is added; `SPAblockleft` or `SPAblockright` by handedness and side |

Option spec: `shot_block` = `off` (94G, 94S) | `95pc` turns on `CanBlockShot`, `TryBlockShot` (in the computer's
check4check) and the human hold-button dive. `shot_lane` = `off` | `95pc` enables `ShotLaneOpen`, the quick-shot
count, the goalie `regd4` choice and the drop-pass test. **Test:** with `95pc`, place a defender between the carrier and the
goal and assert `ShotLaneOpen` returns 0; put him behind and assert 1; for the block assert the dive for a shooter in
a shot frame within 80 and none for a shooter on the defender's own team; with `off` assert no block animation starts.

## Computer shot decision (`chk4shot`, `CompShoot`)

Files: 94G `src/engine/logic94.asm` (`chk4shot`, `chkpk`, `CompShoot`, `assshoot`); 94S
`src/routines/logic/puck/chk4shot.asm`, `puck/CompShoot.asm`, `assignments/assshoot.asm`; 95 PC
`src/engine/pass/checkob.c` (`chk4shot`), `src/engine/shoot/CompShoot.c`. All three are called for a computer puck
carrier (`asspuckc`) after the pass test. The shooter in a penalty shot or shootout uses the same routine in 94S and
95 PC (see [Shootout and penalty shot](#shootout-and-penalty-shot-shooter-behaviour)); 94G's penalty-shot shooter also uses
it, gated by `ShootoutShootCheck` in a shootout.

| Step | 94G | 94S | 95 PC |
|---|---|---|---|
| Forced shot | none by the clock | clock running and `gameclock` under 5: shoots whatever the score | under 4 and behind (`tmscore`); or short-handed on the `gmode2` bit 6 side (`gmode2` bit 5) with `threat`, 1 in 4. Not in a penalty shot |
| Threatened carrier killing a penalty (`chkpk` Z set) | `threat` and `HVcount` & 3 = 0 (1 in 4 on the video counter): beyond his own blue line (y under -88 toward the goal he shoots at) he clears the puck by a straight pass (`sflags5` bit 3, `dopass`); elsewhere `CompShoot` | `threat`, |y| under 237 and `seed` & 3 = 0 (1 in 4): `StartDumpIn` (assignment `$14`) | none |
| Everyone else (label `.pkill` in 94G is misleading) | not a penalty killer, no threat, or the 1 in 4 roll failed: on a breakaway (`pf3break`), a roll `randomd0($1E)` + `$82` against the puck y, then `facedir` is jittered by `randomd0s(2)` and he shoots; otherwise the odds test below | only a penalty killer tests for the dump-in; others go straight to the odds test | none |
| Odds base `d4` | (`$20` - `spodds` / 2) x 16 | (`$20` - `spodds`) x 16 | `$20` - `spodds` |
| Distance test | radial: distance squared to the goal-line point over `$2710` (100 squared) keeps x16; inside it the base is divided by 16 | box: |dx| and |dy| under 100 divides by 16 (the radial compare in the source is not branched on) | radial over 10000 shifts the base left by 4; inside it the base stays |
| Each opposing skater in the shot line | base x 2 (direction `vtoa` to the goal equals his direction) | base x 2 (`puckdir` - 4 and 7 equals the goal direction) | base x 2 (`vtoa` equal) |
| Goalie busy (`pf2aip`) | base = 1 | base = 1 | base = 1 |
| Opponent net empty | not tested | not tested | base = 1 (`tmgoalie` < 0) |
| Roll | `randomd0(base)`: 7 or less shoots with odd `spodds`, 8 or less with even | `randomd0A(base)` under 9: 8 or less shoots | `randomd0(base)` 8 or less shoots |
| Zone limit | puck y toward his goal at least 0 and not past `$108`; `sf2offsig` blocks | the same, plus in a penalty shot (`PenShotActive`) the puck must be past 132 (`$84`); `sf2offsig` blocks | 0 to `0xE8`; in a penalty shot from 116 (`0x74`); `gmode2` bit 7 blocks |
| `CompShoot` | swing delay `temp2` = min((`$108` - y) / 8, 20); assignment `$12` | `temp2b` = the same delay; assignment `$13` (`assshoot`), released by the `$0080` button after the delay | `temp2` = min((`0xE8` - y) / 8, 20); assignment `0x12` |

Code. Close in, with no defender in the line and the goalie not busy, a shot rolls 9 of `d4` (8 of `d4` with an odd `spodds` in
94G). At `spodds` 0 that is 9 of 32 (28 %) in all three. At `spodds` 8, 94G's base is 28 (9 of 28, 32 %), 94S and 95 PC's is 24
(9 of 24, 38 %): 94G gives `spodds` half the weight. Each defender in the line doubles the base. 94S alone has the
unconditional clock shot and the dump-in clear; 95 PC alone has the empty-net rule and the score-aware end-of-game shot. 94S
releases the swing with the shoot button (`$0080`) in `assshoot`, so its swing timing is the one in
[Wind-up length in game steps](#wind-up-length-in-game-steps-and-shot-sounds). The 94S base shift is `lsr.b d4` in the
source; `d4` holds up to 512 there, and the routine runs with a 16-bit accumulator (no `sep` / `rep`, word immediates), so it is a 16-bit shift (settled).

Option spec: `cpu_shot_style` = `94g` | `94s` | `95pc` selects the odds base and distance test, the forced-shot rules,
the clear-the-puck rule (pass, dump-in, none) and the empty-net rule. **Test:** with `spodds` 0 and 8, a carrier 60 units from
the goal line with no defenders, count shots in 100000 calls: 28 % and 32 % (94G), 28 % and 38 % (94S, 95 PC), within 1 %.
Then add a defender in the line and assert the base doubles.

## Assignment numbers and offence positioning tables (`asswingo`, `asscentero`)

Files: 94G `src/tables94.asm` (`asstab`), `src/engine/logic94.asm` (`asswingo`, `asscentero`), `src/engine/collide94.asm`
(`Setplass`); 94S `src/data/tables/asstab.asm`, `src/routines/logic/assignments/{asswingo,asscentero}.asm`,
`src/routines/logic/CenterOSpots.asm`, `collide/Setplass.asm`; 95 PC `src/data/engine/faceoff_hockey.asm` (`asstab`),
`src/engine/referee/assrefwhistle.c` (`asswingo`, `asscentero`), `src/data/engine/game_saveload.asm` (the `*_dedata`
tables, `Setplass_alist`).

Assignment numbers. 94G and 95 PC share the first 24 entries (`$00` empty, `$01` `assdefo`, `$02` `assdefd`, `$03` `asswingd`,
`$04` `asswingo`, `$05` `asscenterd`, `$06` `asscentero`, `$07` `assscore`, `$08` `assstanley`, `$09` `asseben`, `$0A` `assepen`,
`$0B` `assbench`, `$0C` `asspenalty`, `$0D` `assdopen`, `$0E` `assgoalie`, `$0F` `assgoalietopuck`, `$10` `asspuckc`, `$11`
`assnearest`, `$12` `assshoot`, `$13` `asspassrec`; 94G then `$14` fight, `$15` fight watch, `$16` `assfaceoff`, `$17`
`assfaceoffpl`; 95 PC `$14` `assstarskate`, `$15` `assthreestars`, `$16` `assfaceoff`, `$17` `assfaceoffpl`). 94S numbers the
same roles differently: `$07` is the goalie and `abreakaway` (`$10`) and `adumpin` (`$14`) are extra entries, so a port
that shares assignment code must map by role, not by number. All three give a new player his first assignment from his
position through `Setplass`: goalie, defence, defence, winger-defence, centre-defence, winger-defence, centre-defence
(`assgoalie`, `assdefd`, `assdefd`, `asswingd`, `asscenterd`, `asswingd`, `asscenterd`) in 94G and 94S; the 95 PC list
`Setplass_alist` is `0E 02 02 03 05 03 05` (`game_saveload.asm`), the same list, so a port can take the 94G
order for all three.

Zone choice. Both offence routines pick a skating zone from the puck's y plus its y speed / 64 (`puckvy` >> 6), mirrored by
`pfgoal`: defensive, neutral, offensive, and past the goal line. A new spot is drawn when the zone changes or 1 frame in 128
(94G and 94S `HVcount` & `$7F`, 95 PC `randomd0($80)` = 0). The zone limits follow the rink:

| | 94G and 94S | 95 PC |
|---|---|---|
| Neutral zone starts | y >= -88 | y >= -78 |
| Offensive zone starts | puck y >= 88 and the team is not offside (`tmfoside` / `tmflags` bit 4) | puck y >= 78 and not offside |
| Past the goal line | y >= 264 | y >= 232 |
| Timer reload | `aidef` (`sflags7` bit 6 lowers it by 1) | `aioff` |
| Spot x | zone x + signed random | zone x + signed random + `aioff` (winger only) |
| Winger side | by position | by position (`position` 5 against the others) |

Winger spots `asswingo` (x, x random, y, y random, per zone: defensive, neutral, offensive, past goal line):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Defensive | 80, 20, -70, 10 | 80, 20, -70, 10 | 100, 20, -64, 10 |
| Neutral | 100, 20, 58, 5 | 100, 20, 60, 10 | 120, 20, 50, 5 |
| Offensive | 60, 50, 230, 20 | 60, 50, 230, 20 | 55, 50, 190, 20 |
| Past goal line | 80, 30, 250, 20 | 80, 30, 250, 20 | 100, 30, 218, 20 |

Centre spots `asscentero` (the same fields):

| | 94G | 94S (`CenterOSpots`) | 95 PC |
|---|---|---|---|
| Defensive | 0, 60, -70, 10 | 0, 60, -70, 10 | 0, 70, -64, 10 |
| Neutral | 0, 60, 60, 10 | 0, 60, 60, 10 | 0, 70, 52, 10 |
| Offensive | 0, 40, 170, 30 | 0, 40, 170, 30 | 0, 60, 160, 30 |
| Past goal line | 0, 80, 170, 20 | 0, 80, 170, 20 | 0, 100, 155, 20 |

Code. 94G and 94S agree except for the 94S winger neutral-zone y (60 +/- 10 against 58 +/- 5). 95 PC's tables are the same shape
with its smaller rink (goal line 232 against 264): the y values are about 0.88 of the 94G values and the x values are a little
wider; the 95 PC winger also shifts x by his offence rating `aioff`, which 94G and 94S do not. In 95 PC the centre's
x spread is wider by 10, 10 and 20 units in the first three zones.

Option spec: `cpu_offence_style` = `94g` | `94s` | `95pc` selects the zone limits, spot tables and the winger x offset. **Test:** put the
puck in the neutral zone with the team in possession, draw 1000 winger spots, and assert the mean and spread of x and y against
the rows above for each style.


### 94S play mode consumers (`OptPlayMode`)

`OptPlayMode` is 0 for Regular Season, 2 or another non-zero value for the playoff modes, and 4 for Shootout
(`ram94s.asm`; the code tests `0`, `2`, `4`). Every reader found by `grep OptPlayMode` in `src/`:

| Reader | Effect |
|---|---|
| `FallDown.asm` line 266 | no fall-back injury in shootout mode (4) |
| `ResetClock.asm` line 14 | overtime period (`gsp` 3 or more) is 300 s only in mode 0; in every other mode the normal period length is kept (so playoff and shootout setups do not shorten it) |
| `puckfaceoff2.asm` line 84 | no period-start song in shootout mode |
| `InitCrowdExcite.asm` line 9 | crowd excitement stage 0 for mode 0 and 4; stage 1 for the playoffs, stage 2 from round 2 and stage 3 from round 3 (`playoffRoundIdx`) |
| `clockcont_0.asm` lines 60 and 137 | the cup scene (everyone gets `astanley`) is skipped in mode 0; line 137 treats mode 0 as game over |
| `updatepwrplay.asm`, `printscores1.asm`, `setsortcords.asm` | `updatepwrplay` returns in mode 4 (power-play box off); in mode 4 `printscores1` prints the round number (`RoundTxt`, line 49) instead of the period, and `setsortcords` skips drawing players with a negative position (the benched skaters, line 60; `.t1` to `.8`); display only |
| `demoread.asm` | mode 4 with pad teams assigned allows pause from any assigned pad |
| `DoHiLights.asm`, `NewTicker3.asm`, `StartPer.asm`, `ReplayMode.asm`, `Opening.asm`, `BadPasswordPrompt.asm` | playoff screens, ticker and password flow (not gameplay) |

Code. For play itself the modes differ in three ways: injuries are off in a shootout, overtime is 300 s only in a
regular-season game, and the crowd excitement stage rises through the playoff rounds. 95 PC keeps per-mode state in
`gamemode` instead; its own overtime rule is the `fullot` bit.

### Net geometry (puck against the net)

Files: 94G `src/engine/collide94.asm` (`checkgoal`, line 1090; puck radius from `setup94.asm` `.list`); 94S
`src/routines/collide/checkgoal.asm` and `setup/defaultsprites_0.asm`; 95 PC `src/engine/collide/checkgoal.c` and
`ds2list` (`game_state.asm`). All three test the puck against a box around the goal object, centred on the goal's x and y.
The puck's collision radius is 5 by 5 in all three (94G `.list` puck row `5,5`; 94S `dw ... $0005,$0005 ; puck`; 95 PC
`ds2list` object 14 `5,5`). The goal net objects are at y +-268 in 94S (`$10C`), +-236 in 95 PC (object 12 and 13 y).

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Height | z over 13 (`$D`): no contact | z of 13 or more: no contact | z over `$D` |
| Mouth (x) | +-(16 + puck radius 5) = +-21 | -22 to +22, fixed (`$FFEA`, `$17`) | +-21 |
| Depth (y) | +-(2 + 5) = +-7 | +-9, fixed (`$A`, `$FFF7`) | +-7 |
| Came over the top | `OldZpos` 13 or more: puck set back on the bar and deflected | `puckoldz` 13 or more: "lands on the net", bounces | the same; z speed halved if falling |
| Goal | crossing x (shifted back to the goal line) within 20 of the centre (+-(21 - 1)), z not exactly 13: `Goal` | crossing x from -17 to 17 (`$FFEF` to under `$12`): `Goal` (the "z exactly 13" test in the code can never be true, because z of 13 or more has already returned) | within +-20, z not 13: `Goal` |
| Post or bar (mouth but not goal, or z exactly 13; 94G and 95 PC post zone is only x = +-21, 94S -22 to -18 and 18 to 22) | `ChkShotStat` (counts the shot); clock stopped: sfx `$25` only; clock running: sfx 8, crowd +`$12C`, excite +`$28`; rebound y `randomd0($1000)` away from the net (0 to `$FFF`), x and z `randomd0s($1000)` (+-`$FFF`); `puckflip` | `ChkShotStat` (counts), `breakaway` and `onetimer` cleared, post sound `$09` (no clock test: crowd +`$12C`, `crowdhold` 60, excite +40 always), then rebound y `RandomWord & $FFF` away from the net, x and z `(RandomWord & $1FFF) - $1000`, `puckflip` | no `ChkShotStat`: the shot flag is cleared (`gmode2 &= ~0x10`), crowd +500 (capped at 1200) and excite +40 when the clock runs, sfx `0xAC`; random rebound y 0 to `$FFF`, x and z `randomd0(0x2000)` - `$1000` (-4096 to 4095); `EndPenaltyShot`; `shotongoal` and `onetimerflag` cleared |
| Net-side hit | wall bounce (`wallcoll`) with the wall normal along x | back entry or own-goal shot: `puckvy` raised to at least +-`$800` then `wallcoll`; side entry: `puckvx` raised to at least +-`$800` then `wallcoll` | `wallcoll` with `nethit` set |
| Back entry, and a shot into one's own net (`pfgoal` set on the puck) | `wallcoll` (no goal) | same (`.7`) | same, `nethit` = 1 |
| Carrier on entry below the bar | loses the puck, `nopuck` 8, `pfgoal` set from his side of the ice | same | same |

Code. Checked line by line against `checkgoal.asm`, `collide94.asm` (`checkgoal`) and `checkgoal.c`. The real difference is the width of the goal itself: 94G and 95 PC score when the puck crosses within 20 of the
centre, 94S only within 17, so a 94S shot between 18 and 22 from the centre hits the post where a 94G or 95 PC shot
scores (three units a side, 41 against 35 wide). 94S also has a deeper mouth box (9 against 7). A native port with the 94G
numbers should take 20 for the goal opening and 21 for the mouth. 95 PC alone does not count a post hit as a shot on
goal (see [Shots on goal counting](#shots-on-goal-counting)); its crowd reward for a post is larger (+500, capped, against 300).

### Defence assignment tables (`assdefd`, `asswingd`, `asscenterd`, `assdefo`)

Files: 94G `src/engine/logic94.asm` (`assdefo` line 2700, `assdefd` 2768, `asswingd` 2901, `asscenterd` 3093); 94S
`src/routines/logic/assignments/{assdefo,assdefd,asswingd,asscenterd}.asm`; 95 PC `src/engine/logic/{assdefo,asscenterd}.c`,
`src/engine/referee/assrefwhistle.c` (`assdefd`, `asswingd`). Coordinates are in the player's own end view (the table
gives the value for `pfgoal` set; the other end is the mirror). 94G and 94S rink is 264 to the goal line, 95 PC 232.

Skeleton shared by all four routines: not while locked (`pfalock`); clock stopped = `donothing`; `check4bench`; a joystick
(94S pad) player is left alone; a new assignment clears `temp1` and sets `temp2` 8; then a re-think timer.

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Timer source | `assdefd`, `asswingd`, `asscenterd`: `aidef`; `assdefo`: `aioff` | `assdefd`, `asswingd`, `asscenterd`: `aidef`; `assdefo`: `aioff` | `assdefd`: `aidef`; `asswingd`, `asscenterd`: `aioff`; `assdefo`: `aidef` |
| Timer detail | reload one lower (not below 0) when the crowd meter is broken (`sflags7` bit 6) | the leftover is added on reload (`assdefd`, `asswingd`, `assdefo`); `asscenterd` reloads `aidef` plain; no crowd rule | the byte at `+$27` counts down and reloads |
| When the switch is tested | inside the timer block, after the reload (all four) | on every call, before the timer (all four) | inside the timer block (all four) |
| Own-team puck | `assdefd`: to `assdefo` only if the puck (plus its y velocity / 64) is past the blue line, not offside, his team is not killing a penalty (`chkpk` Z clear) and the carrier on his team; `asswingd` to `asswingo`; `asscenterd` to `asscentero` | all three switch to the offence routine as soon as his team has the puck; there is no blue-line or `chkpk` test (the code that computes it in `assdefd` is not used) | `assdefd` to 1 only past `$4E`, not offside, his own team has it (and the `gmode2` bit 5 / 6 side rule); `asswingd` to 4; `asscenterd` to 6 |

`assdefd` (defence on defence):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Spot x | +65 for position 2, -65 for the other; cleared to 0 when the puck is on the other side | the same | +80 for position 2, -80; 0 when the puck is on the other side |
| Spot y | $32 (50) beyond the deepest opposing skater (his y + forward y velocity / 16; the unavailable and empty are skipped), at most 190, else 220 | $28 (40) beyond; velocity / 32; the same 190 / 220 limit | $32 beyond; velocity / 16; $AA limit (170), else $C3 (195); with the puck on the other side and the limit hit, y = $B6 (182) |
| Move | `skateto` with `EvadePC`, then `check4check` | `skateto` with no evade, then `check4check` | `skateto` with `EvadePC`, then `check4check` |

`assdefo` (defence on offence, holds the blue line):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Back to `assdefd` when | team offside; puck y (own view) under $5D (93); other team has the puck | other team has the puck only; offside holds the line instead | team offside (`tmflags` bit 4); puck y under $53 (83); other team has the puck |
| Spot x | +80 for position 2, else -80; the puck's x when it is on that side, else halfway | the same | +100 / -100, the same puck rule |
| Spot y | $62 (98) | by puck y: puck deeper than -88: -216; -88 to 88: -78; past 88: 98. Offside: 98 | $58 (88) |
| Move | `EvadePC` | `EvadePC` | `EvadePC` |

`asswingd` (winger on defence):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Spot x | +100 (position 5: -100), mirrored with the end; the puck's x when the puck is on that side | the same | +120 (position 5: -120), the same puck rule |
| Spot y | default $9E (158); when the puck y is up to $4E, the puck y; past $108, the goal line ($108); offside: $4E | the same, plus: when the puck carrier is a goalie the winger holds at $4E | default $8E; puck y up to $44; the goal line $E8; offside $44 |
| Move | `skateto`, no evade | `skateto`, no evade | `skateto`, no evade |

`asscenterd` (centre on defence):

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Spot x | puck x / 2 | puck x / 2 | puck x / 2 |
| Spot y | $80 (128) deep in own end while the puck is deeper than -88; otherwise halfway between $80 and the puck y | the same | $71 (113) deep while the puck is deeper than -78; otherwise halfway (as decompiled: `(pucky - 0x71) >> 1`, negated for the other end, so it is the offset from $71 halved rather than the midpoint; a port should copy the expression as written) |
| Move | `skateto`, no evade | `skateto`, no evade | `skateto`, no evade |

Code. The 95 PC numbers are the 94 numbers scaled by about 0.88 (232 / 264) for y, with x scaled 1.2 for the winger and
the defenceman ($50 against $41) in `assdefd` and `asswingd`. 94S differs from 94G mainly in not testing the puck zone
before it hands the player to the offence routine, in leaving out the crowd-meter timer boost, and in the `assdefo` y
spots. A port that wants 94G behaviour should keep the blue-line and `chkpk` test in `assdefd`.

**Option spec: defence style.** `defence_style = GENESIS | SNES | PC`. GENESIS: timers per the table with the crowd
boost; `assdefd` hands to `assdefo` only past the blue line; `assdefo` holds y 98. SNES: hand-off on own-team puck at
once; `assdefo` y by puck zone (-216, -78, 98). PC: scaled spots, `aioff` or `aidef` per routine. **Test:** place the
puck at y = 0 and give the puck to the player's team: in GENESIS the defenceman stays in `assdefd` until the puck is
past the blue line; in SNES he becomes `assdefo` on the next call.

### Shots on goal counting

| | 94G | 94S | 95 PC |
|---|---|---|---|
| Flag set | `doshot` (`logic94.asm` line 1922): `sf2shot` when the shooter has the puck or is shooting a one-timer | `doshot.asm` (`sf2shot`) | `gmode2` bit 4 (93G `sf2shot`), set at the shot start |
| Counted by `ChkShotStat` | puck hits the goalie (`collide94.asm` 2282, 2125 on a goalie touch), a post or bar deflection (1174), a goal (1255, 1364) | `Goal`, `checkgoal`, `puckglue` (goalie made a save), `puckgoalie` | `findpc` (goal), `puckglue`, `puckgoalie` |
| Counted once | the call clears `sf2shot` first (`bclr`) | `trb sflags` | `gmode2 &= ~0x10` |
| Not counted | clock stopped (`gmclock`) or highlight | `gmclock` set | `gmode` bit 0 (nothing counted); a shot going away from the shooter's attacking goal; in a replay (`gmode` bit 4) only the crowd rises |
| Cleared otherwise | `logic94.asm` line 6646 when a player takes the puck (assist update, `a2touchpuck` path), and `wallcoll` (`collide94.asm` line 1603) when the puck hits a wall, as in 94S | `a2touchpuck.asm` (`trb sflags`) when a skater touches the puck, and `wallcoll.asm` when the puck hits a wall | `a2touchpuck.c` when a player with a position touches the puck, `wallcoll` (`dopass.c`, the puck, `SCnum` 0xE) when it hits a wall, and `checkgoal.c` before the goal-area bookkeeping |
| Also | a second path (`sflags4` bit 0) counts for the last scorer | none found | `ChkOffsides` calls `CountShotOnGoal` when the puck crosses the blue line (AI flag `shotongoal`, not the stat) |

Code. So a shot is a statistic only when the puck reaches the goalie, the net, or (94G and 94S only) a post or the bar before another player touches it;
a shot blocked by a skater, one that hits the boards (94S, 95 PC), or one that goes wide, is not counted. In all three the stat adds `tmshots`, the shooter's
shot count, the goalie's shots against, and raises the crowd (94G `Crowdlevel` +$64 and `CwdExciteLvl` +$A; 95 PC +100
and +10). The 95 PC `ChkShotStat` is in `checkob.c`. 94G and 94S therefore both use a shot flag plus call sites at
save and goal points; no other shots-on-goal counter exists in 94G.

### 94S goalie flags

`goalieflags` (`ram94s.asm`, per player, three bits used) is written by `assgoalie.asm`, `assgoalietopuck.asm`, `assbench.asm`,
`asseben.asm`, `AssignPadPlayer.asm` and `FaceoffPads.asm` (all writers; a grep of `goalieflags` finds no others).

| Value | Set | Cleared | Read by |
|---|---|---|---|
| 1 | `assgoalie` when the goalie holds the puck (`cpx puckc`, `.t1x`); `assbench` ORs `3` when a goalie is changed (`position` 0, "head for the door") | `FaceoffPads` (all 12), `asseben`, `AssignPadPlayer` when a pad skater takes the position-0 slot | `doinput.asm` `.13`: skate on the pad (`doplayeracc`); `assgoalie` `.12`: pad goalie does nothing more; `updateplayers.asm` (line 401): no crease clamp |
| 2 | every `assgoalie` / `assgoalietopuck` run (`$0006`) | when his x is within -$30..$30 and his depth (|y|) is at least `$E4` (the wide box) | `doinput.asm` `.13` and `assgoalie` `.12`: when set, a pad goalie gets no pad input and skates back to the crease (`.11`: x +-4, y `$F9` from his goal line); `goalieacc` and `skateto`: the puck-facing and slowdown branch |
| 4 | every run (`$0006`) | when his x is within -$28..$28 and his depth is `$E4`-`$103` (the crease box) | `playeracc.asm`: a goalie with a pad and value 4 clear (in the crease) gets the quarter-off speed limit; `checkint.asm`: a goalie with value 4 set (out of the crease) cannot be the victim of an interference penalty |

Code. Value 1 marks "holding or changing", so the goalie is always allowed to skate then. Values 2 and 4 are position
flags that start set each run and are cleared when the goalie is inside the wide and narrow boxes. A human goalie
therefore loses pad control when he strays beyond the wide box (x past +-$30 or less than `$E4` deep); the computer
routine then takes him back.

**94G and 95 PC counterparts (traced).** Neither game has a per-player goalie flag byte; each does the three jobs of the
94S flags a different way.

| Job | 94G | 94S | 95 PC |
|---|---|---|---|
| Keep a human goalie near his net | `doinput_chkanim` (`logic94.asm` lines 902-940): a hard clamp, no hand-over. Moving outward past x +36 or -36 zeroes `Xvel`; with |y| below 231 (`$E7`), moving toward the centre zeroes `Yvel`. Inside the box he skates normally (`doplayeracc`). The scratch bit is bit 1 of `BA_PS_flags` (set and read only in this routine, cleared at its start) | `goalieflags` value 2 (set every run; cleared inside x +/-48 and depth >= 228): no pad input and the computer skates him back (soft limit, wider box) | none: a pad cannot skate a goalie at all (`doinput.c`: a goalie with `position` = 0 returns before the skating code, with or without the puck); he can pass (A, `setpassmode`) and change line, not shoot (`SetShotMode` needs `position` != 0) |
| Goalie speed limit | `playeracc`: only a goalie carrying the puck, limit halved (the `asr.l #1` above); inside or outside the crease makes no difference | pad goalie with value 4 clear (in the crease): a quarter off the squared limit | none for a goalie (`playeracc` has no `position` test; goalies get double agility `legstr` + `$14` in the acceleration) |
| Goalie immune to interference | `checkint` `.checkcrease`: y `$EF`-`$10A` and x within `$14` | value 4 set (outside the crease box) cannot be the victim | `(y & 4) == 0` of the goalie's integer y (a position-dependent coin flip), plus |y| >= `$A0` |
| Holding or changing | no flag: the goalie holding the puck is simply the puck carrier (`puckc`) | value 1 | the carrier test only |

Code. A human goalie can walk 12 units farther sideways in 94S (48 against 36) before losing control, but in 94S he then
loses the pad entirely until he is back inside, while in 94G he is only stopped and keeps control. In 95 PC the human goalie
cannot be skated, so the 94S zone logic has no counterpart there. The numeric limits are 36 and 231 in 94G against 48 and 228
in 94S. The 95 PC interference rule is the only one that is not zone-based. **Test:** with a pad goalie, hold left from x = 0 and
assert he stops at 36 (94G) or loses control at 48 (94S); hold up from the crease and assert he stops at y 231 (94G); assert
that 95 PC ignores the stick.

**95 PC `pflags2` bit 6 (settled: nothing sets it).** `playeracc` (`EvadePlayers.c`) cuts the maximum speed to 1/8 and
`noturn0.c` picks `SPAstumble` when `pflags2` bit 6 is set. Every write to `pflags2` in `src/engine` (C and asm) was checked:
the sets are bits 1, 2, 3, 4, 5 and 7 (`|= 2`, `4`, `8`, `0x10`, `0x20`, `0x80`), the clears are `0xDB`, `0x7F`, `0xEF`, `0xFB`,
`setplayer` clears bit 6 (`and ah, 0BFh`, `goal.asm` line 690) and `resetplstuff` zeroes the byte. No instruction sets bit 6,
so the 1/8 speed and the stumble skate are dead code in 95 PC as decompiled (a set from a data table or a saved game was not
found).

## Unverified / open

- **95 PC overtime option naming (settled).** `gameopts` bit 9 is named `fullot` in the decompilation (`vars.h`: "overtime
  periods are full length"). Its effect is read above (`GetPeriodTime.c`, `PeriodOver.c`, `clockcont_0`). Settled: no
  screen sets it. It is the regular-season flag: `MenuNewExhibition` sets it (`MainDeskLoop.c` line 451), and a league game
  sets it when its schedule index is below `0x444` (the regular season) and clears it otherwise (playoffs; `PlayLeagueGame.c`
  lines 249-252). So 95 PC regular-season overtime is one 5:00 period that can end tied, and playoff overtime repeats. `GetPeriodTime.c` tests `curperiod > 3` while
  `PeriodOver.c` counts `gsp`; they are one apart: `gsp` starts at 0 (`StartGame.c`, `SetupGame.c`) and `curperiod` at 1
  (`ResetGameVars.c` line 120), each intermission adds 1 to both (`IntermissionPC.c` line 21), so `curperiod > 3` is overtime, as `gsp >= 3`.
- **95 PC period menu (settled):** `PerTimeTab` is 300, 600, 1200, 1200 s (`game_state.asm` line 35), indexed by `pertime` (`gameopts` bits 10-11, default 0 from the initial `gameopts` bytes `0FFh,07Bh`, `desk_main_main.asm` lines 314-316). The exhibition and league dialogs set only 0, 1 or 2 (`MenuExhibitionSettings.c` lines 168-171, `LeagueSettingsDlg.c` lines 412-418) and show a check for only those three (`ExhOptsToBits.c` switch), so the fourth entry (same 1200 s as the third) cannot be picked from a screen; it could only arrive from a saved mode state with the bits at 3.
- **Goal in overtime (settled):** sudden death in all three. After the goal, the next faceoff routine ends the period when `gsp` = 3 and the scores differ: 94G `logic94.asm` lines 5670-5674 (`HmGoals` / `AwGoals`, `clockcont_0`), 94S `puckfaceoff.asm` lines 36-44 (`tmscore`), 95 PC `puckfaceoff.c` line 55 (also `assrefwhistle.c` line 568, `assgoalie.c` line 555).
- **95 PC penalty names (settled):** `penaltynames[pen - 9]`, see [Penalty table (95 PC)](#penalty-table-95-pc).
- **94S `AddPenalty2` effects:** settled, see [Calling a penalty](#calling-a-penalty-addpenalty-and-addpenalty2).
- **Rating scales (settled):** 94G `setplayer` runs every roster rating through `AttributeCalc`: rating x 5 (`asl.w #2` plus the value) + hot/cold / 3, limited to 0 to `$1E` (`crowd94.asm` lines 211-240; `ClampNibble` also clamps to `$1E`, `collide94.asm` end of `setplayer`). 94S `setplayer.asm` takes a 3-bit rating (0-7) x 5 halved (0-17), adds the same kind of bonuses and the hot/cold clamp to 0-15 (`.8`). 95 PC `setplayer` (`goal.asm` lines 850-940) copies the stored byte and clamps sums to 0-15 (`cmp dx, 0Fh`). So 94G values are on a 0-30 scale, exactly twice the 0-15 of 94S and 95 PC for the same roster rating, which is why the 94G code halves or doubles the constants (`aioff` / `aidef` formula `(15 - n/2 + 15) / 2` against `(15 - n + 15) / 2`).
- **Settled:** 94S `puckdist2` is (dx^2 + dy^2) / 16 (the source comment says / 4; the code shifts each offset by 2 before squaring); 95 PC `pad1dev` = mouse and auto-pass: [Who starts a pass](#who-starts-a-pass-and-automatic-passes).
- **Wind-up length and shot sounds:** settled in [Wind-up length in game steps and shot sounds](#wind-up-length-in-game-steps-and-shot-sounds); the start power is 15 in all three. Settled: 94S `timestep` is `Vcount - OldVcount` (`Gameloop.asm`), `Gameloop` waits until `Vcount` has advanced, and `NMI_Tick` adds 1 per NMI on NTSC, so an on-time step is exactly 1; on PAL `vcountstep` = `$3333` gives an extra tick every fifth NMI, so about one step in six is 2 (the average is 60 per second). A late frame gives 2 or more. The weak-shooter rule does not exist in 94S (checked in `ShotMode.asm`).
- **94S icing wave-off (settled):** see the Icing table (`updateplayers.asm` lines 259-286).
- **Icing faceoff spot (settled):** see the Icing table (`Stop4Pen.asm`, `Stop4Pen.c`).
- **Timeout in 95 PC (settled):** there is none. The in-game input is only the hot-key dispatcher (`HandleHotKey.c`: F1-F10, Tab, R, Ctrl+M, Ctrl+S, Esc), Esc only ends the game (`escrequest`, `StartHL2.c`), and no energy refill is tied to a stoppage (see Fatigue).
- **95 PC setup text (settled as far as code goes):** the dialog rows for period length, penalties, offsides and line changes are drawn as part of the dialog bitmap; the code prints only the greyed `Music`, `Sound` and `Digitized Speech` strings over it (`ModeOptsToBits.c`, `ExhOptsToBits.c`). Their bit order is `optbit0` penalties, `offsides`, `linechanges`, `twolinepass`, `optbit4` injuries, `optbit5`, music, sfx, speech; the wording of the labels is in the art and is read only by running the game or opening the resource.
- **94G `tmftimeout` reset (settled):** `ClearGameStats` clears it, see Timeout.
- **Settled, falls and injuries:** 94S corner fall (`.27`, `FallDown.asm` lines 393-480: corner centre (+/-$48, +/-$EA), the same circle as `checkwallcoll`; a faller within 20 of the centre takes the open-ice fall (`.20`), otherwise he is pushed back along the curve by the unit vector from the centre); 95 PC puck-injury frame test `frame > 0x44F || frame > 0x467` (the EXE has both compares, `bodycheck.asm` lines 551-554; the route needs the puck's frame at or below `0x44F`). Run-only: whether 94G's contact-based and 94S's direction-table board-check zones give the same results in play.
- **Settled, shootout:** the 94S computer shooter uses `chk4shot` / `assshoot` ([Computer shot decision](#computer-shot-decision-chk4shot-compshoot)); `BA_Skater_Offset` does not repeat the shooter ([Shootout scoring](#shootout-scoring-and-the-shooter-order)); 94G `gmode2` bit 0 is the shootout mode for the whole game (`SetupStart`, `optsetup94.asm` line 1000) and bit 1 marks an attempt in progress (set with `shootoutclock` = 25 at `.setstopped`, `logic94.asm` line 5185, cleared at the next normal faceoff, line 5665; read by `ShootoutShootCheck`, the vblank shot clock and the scoreboard), so both are right for their job.
- **Phase 2, saves and faceoffs:** (settled for 94G and 94S: the save-attribute sum (`d1` = attribute + 15) and the frame-table value (`d0`) in `puckgoalie` are
  dead; both registers are overwritten before any read on every path, `.bounceoff` and `.chkanim`, `collide94.asm` lines
  2262-2340; every touch is a save, the outcome set by `shotspd` and the puck speed; 94S `puckgoalie.asm` likewise loads `d1` = rating + 15 at lines 46-66 and overwrites it at `.6` before any read, and `.9` never reads it); (`goaliesave` for 94S and 95 PC is compared in [When the computer goalie starts a save](#when-the-computer-goalie-starts-a-save-side-by-side)); (settled: the 95 PC 14h-byte attribute record, read in order by `setplayer`, `goal.asm` lines 850-1040, is 0 `handed`,
  1 `legspd`, 2 `legstr`, 3 `weight`, 4 `shotspd`, 5 `checking`, 6 `stickhand`, 7 `shotacc`, 8 skipped, 9 `passacc`, 0Ah `aioff`,
  0Bh `aidef`, 0Ch `aggress`, 0Dh `endurance`, 0Eh `spodds`; bytes 0Fh-12h are not loaded into the object and 13h is read only
  by `Endfaceoff`, so it is the Faceoffs rating); (settled: the stance value comes from input through the big-sprite frame: the index into `.ftab` is the record's frame
  word, `SPAnum` / 4 + 1 (+3 right-handed, see [Stance and formations](#stance-and-formations)), so a centre still in the ready
  stance at the drop gives 0, one partway into the B swing (`SPAfaceoff`) 8, one further on `$10`; pressing B so the swing is
  further along at the drop wins more often; `Endfaceoff`, `logic94.asm`); (settled: 94S `a2touchpuck` after the drop records the touch only, no possession).
- **Phase 2, fatigue:** settled; run-only: a check of the 94S energy-to-speed index (`Mul16x8U`, read in
  `playeracc.asm` lines 115-138); 94S Auto changes lines for human teams and the `CompLine` tables are compared in
  [Fatigue and line changes](#fatigue-and-line-changes); 95 PC refills energy (`reenergizeteam`) only between periods and
  at game start (`SetupTeamForIntermission.c` line 17, `FadeOutPalCycle.c` lines 101-104, `StartHL2.c` lines 137-143), never for a timeout (95 PC has none).
- **Settled, CPU AI:** a 94G bonus point is worth about half a 94S / 95 PC point (bonus table note); 94S and 95 PC skip human-controlled skaters before the timer (see the assignment timer note); the 95 PC team-record bytes `td[0x2DC]` and `td[0x2DD]` are the Penalty Killing and Power Play ratings: the scouting screen and the roster editor print the record bytes `+2DCh + scoutcatidx[k]` / `teamratingidx[i]` under those names (`PreGameScreen.c` lines 127-143, `RunEditRosters.c` line 132, `pregame_data.asm` lines 40-52, `rating_names.asm` lines 99-112: index 0 = Penalty Killing, 1 = Power Play, then 4-8, 0Ah, 0Bh), which matches `changeplayer.c` lines 109-119 (PK from `td[0x2DC]` when the player's team is the short-handed one). Indices 2 and 3 (`td[0x2DE]`, `td[0x2DF]`) are not in either list and are named home / away from use only. The 94G and 94S third-period test is inverted as the source comment says: `cmp` / `sbc` of `gameclock` from half the period time branches away from the bonus when half > `gameclock`, and both clocks count down (`video94.asm` line 34, `Gameloop.asm` line 81), so the bonus goes to the first half of the third period and overtime, and the 94S `beq` on equal gives the bonus (`setplayer.asm`, `collide94.asm` lines 2896-2903). 95 PC tests `gameclock < PerTimeTotal >> 1`, the second half.
- **Phase 2, controls:** (settled: every `pflags3` reference in `src/` was listed, not only the `pf3*` names: the only operations on bit 6 are the sets and clears at `logic94.asm` lines 524-533, 1058 and 1516, and the only other raw use is `btst #3` at line 1760, so bit 6 is never read); (settled: 94S Select `$2000` is tested only in `doinput.asm` line 62 (opens the line-change box) and `lineinput.asm` line 37 (leaves it); the other `$2000` bit tests in `pucknorm` and `puckfaceoff2` are sign tests on values, not pad reads; 95 PC hot keys are listed in [menu style](#option-spec-menu-style)). Settled since: the PC timer tick rate (100 Hz PIT, 20 records a second), 94S pad sampling (once per NMI), and 94G goalie C and A (see [Who can control the goalie](#who-can-control-the-goalie)).
- **Phase 2, rink and camera:** the 94S `updatescroll` row logic is graphics only (tile rows streamed for the camera; it does not touch positions or the camera target) and is outside this page; the 95 PC lift is settled (the `find3d` flip constant and horizontal offsets are settled in [Projection to the screen](#projection-to-the-screen)); 95 PC `yleader` for the referee case (settled: with the referee carrying the puck `checkwindow.c` line 114 sets `yleader` = -(`Yvel` >> 8) and line 127 adds `Yvel` >> 8 again, so the target y is the referee's y exactly: no lead).
- **Phase 2, timing and random:** (settled: 94S `RandomWord` is called once at the top of every `Gameloop` pass (`Gameloop.asm` line 29) and once more only when `gsp` = 2 and `MusicOn` is 0 (lines 17-22, the song roll); the other callers run on events (`Endfaceoff`, shots, passes, checks, the crowd), not on a fixed path; 94S `randomd0s` has one caller, `doshot.asm` line 164, once per shot; 95 PC has no `randomd0s` at all in `src/`); (settled: 94G calls `randomd0` on no fixed path, 95 PC every step through `DecayCrowdLevel`, see [Random numbers](#random-numbers)); run-only: the real frame rate of a Genesis or SNES frame that overruns (a measurement) and the PC timer rate (the PIT divisor in `InstallTimer` is read, the tick was not measured).
- **Settled, 95 PC `gameopts` bits 0, 4 and 5:** bit 0 has many consumers and is the penalties switch (`AddPenalty.c` line 19 returns when it is clear; `Bcheck.c`, `FallDown.c`, `QuickShotChk.c`, `checkob.c` line 485 and the asm tests at `bodycheck.asm` 733 / 832, `checking.asm` 332, `penalty.asm` 94 / 1965). Bit 4 is read only in `FallDown.c` (lines 130, 171: the injury branch needs it set) and `bodycheck.asm` lines 562 and 700, so it gates injuries (the dialog name is not in the code). Bit 5 is written and read by the three dialogs (`ExhOptsToBits`, `LeagueOptsToBits`, `ModeOptsToBits`) and has no `test` or `bt` in the C or asm (the asm only copies `gameopts` as a dword), so it has no effect in play that could be found.
- **Phase 2, modes and options (settled):** the 95 PC mode dialog (`ModeSetEditLoop`, `MenuModeSettings.c`) has 9 boxes, the nine `setbits` of `ModeOptsToBits.c` (`optbit0`, `offsides`, `linechanges`, `twolinepass`, `optbit4`, `optbit5`, music, sfx, speech) and no period length; the exhibition and league dialogs add the three period boxes. The 94S series length and the 95 PC mode state are settled (`exhstate` is the 75h-byte front-end mode block written by `WriteModeState`, byte 5Ah bit 7 = saved game; `postate` is the playoff block, byte 0 = 1 once seeded, `POSeedRound2.c`; neither is read by the game engine).
- **Phase 2, goalie decisions (settled except the run-only part):** the 94G `HVcount` is the VDP horizontal / vertical beam counter read from `$C00008` (`ram94.asm` line 72), so how evenly its low bits fall depends on where in the frame each test runs: run-only. The 94S computer goalie's "stack" saves are chosen in `assgoalie.asm` lines 806-826: for a low save (puck z under 8 and not rising fast) the row is the stick save (+4); when the crossing is more than 8 frames away (`pcframes` >= 9), the goalie does not face sideways (`facedir` not 2 or 6) and the puck is carried (`puckc` >= 0) the row drops by 2 to `SPAgstackr` / `SPAgstackl` (`assgoalie_list`, entries 2 and 3; side from the turn and the glove hand).
- **Settled, faceoff stance and formations:** the 94G `.ptab` goalie slot (y -250) and the 94S table are identical by value; `ReturnGoalies` is read in both.
- **Settled, 95 PC `chk4pass` limits:** the C in `checkob.c` is a same-size draft of the EXE function (`NHL95PC/C_PROGRESS.md`: "881 vs 881, every statement in place; register picks only"), so the constants `0xAC` and `0xEB` come from code that recompiles to the EXE's size with only register differences, which is the cross-check against the asm.
- **Settled, 95 PC computer centre's `temp5` countdown** (`assfaceoffpl.c`): `pflags2` bit 1 is `pf2aip`, "animation in progress" (`consts.h`). `updateanim` clears it when `SPA` is 0 or when the animation list ends (`hockey.asm` lines 1538 and 1601, `findpc.c` lines 692 and 714). So the countdown block runs once per finished animation, not once per frame: `temp5` (40 for the home side, 20 + `randomd0(10)` for the visitor) falls by one each time the ready animation finishes, and reaches -1 (the draw) after that many loops, unless the drop timer is over `$10` and the 7-in-8 roll lets him draw at once. The length of one loop in steps was not read, so the wait in seconds is not given.
- **Settled, computer pass choice:** 95 PC `p->passlane` (set by `chk4pass`) is read only by `dopass` (`dopass.c` line 61: a computer passer with a lane result uses `ScatterPass`) and cleared by `ScatterPass`, `changeplayer` and `puckfaceoff`. 94G `passtoa0` (`logic94.asm` line 1544) counts the pass, sets `passReceiverPlayerNum`, gives the receiver `apassrec` ($13) and solves the puck velocity to meet him; that is the whole hand-off. 94S `puckdist2` is settled above.
- **Settled, shot lane and blocks:** the `ShotLaneOpen` "low confidence" in `penalty.asm` is about its name and purpose; the body is the C in `InProgress.c` (lines 232-290, a near-exact draft: the puck carrier's distance to the net he attacks (y `0xE8`) must be shorter than that of every opposing skater who is nearer the net and not skating away, and no opponent may be beyond him). `CanBlockShot` returns the dive direction + 1 (`a + 1` with `a` = 1-3, so 2, 3 or 4; `CanBlockShot.c` lines 74-86) or 10 for a straight block (`b` = 2 and `a` = `b`), so `BlockShotDive` treats 3 and 10 as the high blocks (`SPAblockknee` or `SPAblockfront`), 2 as a slide one way (speeds negated by the `dir < 3` test) and 4 as the slide the other way.
- **Settled, 94S `lsr.b d4` in `chk4shot`:** `chk4shot.asm` has no `sep` / `rep` and loads word immediates (`lda.w #$0005`, `cmp.w #$2711`), so the accumulator and memory width is 16 bits and the four `lsr.b d4` (direct page, the `.b` is the address size) shift a 16-bit value.
- **Settled, computer shot decision:** `chkpk` Z set means the carrier's team is killing a power play (derived from the flag code, `logic94.asm` lines 4327-4345, with `sf2pwrtm` = the power-play team, 0 home; the 94S `chkpk.asm` header agrees; the 94G `chkpk2` comment states the opposite and is wrong). Only penalty killers take the clear-the-puck / dump-in test in `chk4shot`. The 94G `assshoot` release is the C button bit (`bset #cbut,d2`) fed to `ShotMode` when the swing time `temp2` runs out (`logic94.asm`, `assshoot`).
- **Settled, winger side rule:** `asswingd` has the same side rule in both: `position` 5 takes the negative x, the other winger the positive (94G `$64` = 100 against `$9E` blue line + 70 for y; 95 PC `0x78` = 120 and y `0x8E`, `logic.asm` lines 716-730, mirrored by `pflags` bit 7). `asswingo` was compared above.

## Gap list (phase 2)

One line per area, with what is already written down and what is missing. "Lineage" means one of the pages linked at
the top.

| Area | State | Written / missing |
|---|---|---|
| Checking and collisions | Done | Done above: hit strength, penalty roll, holds, trips, penalty shots. Falls, board and bench checks, fights and `checkint` are done in their own sections. The 94S box line "harder hitting defenders" (`Game-Lineage.md`) has no matching constant: 94S uses the base hit strength `$78` for every checker, where 94G doubles it to `$F0` for a human checker (see [The hit](#the-hit-ccstart--checkcheck)), so by the numbers 94S hits a human checker softer than 94G, and the box claim can only refer to the new cross-check and board-check animations. |
| Passing and flip passes | Done | Done: speed, receiver choice, flight, lift, drop-pass test, computer pass choice, goalie pass hand-off, who starts a pass (no auto-pass or flip-pass routine exists), skater hand-off at pickup. |
| Shooting (non-one-timer) | Done | Done: wind-up, wind-up length in steps, speed, accuracy, velocity, shot sounds, shot lane and shot-block hooks (95 PC only). |
| AI (skaters) | Done | Done above: no difficulty setting, rating-to-timer formulas, bonuses, hot / cold, 94G crowd boost. Done: assignment numbers, offence spot tables and defence assignment tables. Penalty-kill behaviour is `chkpk` in `chk4shot` (clear / dump-in) and `assdefd` (no `assdefo` while killing); the 94G manual's "tougher defence and goalies, computer shooter scoring moves" has no matching constant beyond the tables above. Missing: nothing in code. |
| Goalie saves | Done (sprites aside) | Done above: hold or rebound limit, dive pass-over, big-save flag, poke / dive / knee-hold odds per game. Save start and direction rules side by side (94S, 95 PC). 94G `goaliesave` read line by line. Missing: the save sprites. |
| Controls | Done | Done above: button maps per situation, pad reading, 95 PC keyboard, joystick and mouse, the 94G B + C chord. Done: 94S pad sampling, PC tick rate, goalie buttons. |
| Rink and camera | Done (rendering aside) | Done above: wall, blue-line and goal-line numbers re-verified, projection, camera follow. Net geometry done and re-checked against the code (see [Net geometry](#net-geometry-puck-against-the-net)). Missing: the 94S scroll row updates (rendering only). |
| Game modes and options | Done | Done above: mode lists, option storage per game, 95 PC `gameopts` bits and dialogs, League lock. Option bits and 94S mode consumers done. 94S series length and 95 PC mode state done. 95 PC mode dialog boxes done. Missing: the dialog label wording (art, run-only). |
| Penalty shots and shootout | Done | Shooter pick, approach and shoot test done above. Computer shot decision done above. Done: defending goalie, shootout scoring, `BA_Skater_Offset`. Missing: nothing found. |
| Line changes and energy | Done | Done above: modes, drain, burst cost, recovery, speed from energy, computer `chk4lc`. Done: `CompLine` tables, 94S Auto for human teams, manual change box input. Missing: nothing found. |
| Frame-rate and `d7` | Done (run-only left) | Done above: step source, `d7` scaling, clock steps, PAL handling, RNG per game. Per-frame RNG calls in 94G and 95 PC done above. Missing: measured overrun rate on hardware (run-only). |
| Crowd boost | Done | Done above: 94G `sflags8` bit 1 is always set, so the +2 applies always; 94S and 95 PC use the crowd for sound and graphics only. |
| Puck physics | Done | Boards, glass, net frame, friction, gravity, the ground bounce, the stick catch and post rebounds done above. Missing: nothing found. |
| Penalties and injuries | Done | Injuries done above (trigger, penalty, severity, return). Penalty names and minutes for 94S and 95 PC are in the penalty tables. 94S `AddPenalty2` done above. Missing: nothing found. |
| Player ratings use | Done | Done above (index of readers per rating; the 95 PC asm modules are scanned). Missing: nothing found; the numbers for `aioff` / `aidef` are in the assignment sections. |
| Faceoffs | Done | Done above: winner odds, direction, speed, stance input, computer draw rule, formation tables. 94G pulled-goalie formation, 94S `ReturnGoalies`. |
| 95S physics | Out of scope | The page covers 94G, 94S and 95 PC (Lineage "Limits"). |
