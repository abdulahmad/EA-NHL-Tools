# Gameplay differences: 94G, 94S and 95 PC, as a spec for selectable gameplay styles

This page compares how NHL 94 Genesis (94G), NHL 94 SNES (94S) and NHL Hockey '95 PC (95 PC) play, down to the routines
and constants. It is written as a spec: each area ends with an **Option spec** that lists what a "Genesis style / SNES
style / PC style" switch in the NHL 94 native C port would change. 95G and 95S are noted where it was cheap to check.

It does not repeat the lineage pages. Which game has which feature, and the older formula tables, are in:

- [Game-Lineage](Game-Lineage.md): who inherited what, from the boxes, manuals and code.
- [NHL94PC `docs/CONSOLE_LINEAGE.md`](https://github.com/abdulahmad/NHL94PC/blob/main/docs/CONSOLE_LINEAGE.md): 93G / 93S / 94G / 94S / 94 PC physics and goalie-reaction tables.
- [NHL95PC `docs/CONSOLE_LINEAGE.md`](https://github.com/abdulahmad/NHL95PC/blob/main/docs/CONSOLE_LINEAGE.md): 95 PC against 94 PC and the consoles.
- [Feature-Candidates](Feature-Candidates.md): what 94G and 95 PC could take from the other games.

Phase 1 (this page now) covers one-timer targeting and goalie control. The remaining areas are listed in
[Gap list](#gap-list-phase-2) with a one-line status each.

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

### Verdict on the community claim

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
centre slot (flat, quick) and $3A for the wing pass (lofted). Units of `puckvz` and the real flight time are Inferred,
not traced.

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
and `doinput.asm`, and `Goal.asm` counts one-timers. Not diffed against 94S.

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
or within 12 px (<= $90) under a further animation-byte condition that was not traced. A B or A event (`regd1` bit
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

Open items (not decoded here): the exact B / A / C button sequence for starting a Genesis one-timer in play (the
trigger order above is read from the routines, not played), the units of `puckvz` in `OneTimerPass`, and a numeric
diff of 95S against 94S.
