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
