# EA-NHL-Tools 0.8

> **Making a mod, hack, port or other derivative work from this repo? You must credit me (abdulahmad) and everyone credited in this repo, clearly, in your own repo and in every release. See [Credits and derivative works](#credits-and-derivative-works).**
Tools for various EA NHL games

Recommend checking out Releases for latest stable release: https://github.com/abdulahmad/EA-NHL-Tools/releases

> **📀 Game files are not included.** ROMs and the PC games' files are not in the repo. Bring your own: put the ROM or game file a tool asks for next to it (for example `nhl92retail.bin` for NHL92FMTunes-To-MIDI, `nhlpa93retailRevA.bin` for JIM-Tools, your NHL 94 PC install in `Sprite-Viewer/pc94/`, the `.anim` files for ANIM-To-BMP). Never commit them.

Note that this suite of tools have only been tested on a windows machine. Some of the tools (the ones designed for NHL94/95 PC) use `gfxpak`, which is a windows only application.

## Tools included

`95-Team-Swap-Mod` - Unfinished Mod for NHL95PC that allows you to use teams/rosters/jerseys/logos from the '22-'23 season

`ANIM-To-BMP` - Extracts NHL92 Genesis `.ANIM` Sprite Animation files to `.BMP`

`ANIM94-To-BMP` - Extracts NHL93/94 Genesis `.ANIM` Sprite Animation files (directly from the ROM) to `.BMP`

`ANIM94SNES-To-BMP` - Extracts NHL94 SNES `.ANIM` Sprite Animation files (directly from the ROM) to `.BMP`

`ANIM95-To-BMP` - Extracts NHL95/96/97 Genesis `.ANIM` Sprite Animation files (directly from the ROM) to `.BMP`

`Asset-Extractor` - Extracts assets from the various EA NHL Genesis rom files. WIP.

`DIG-To-WAV` - Converts NHL94/95 PC `.DIG` files to `.WAV` (in-game sounds)

`Docs` - Documentation on various aspects of the NHL games.
  - [PC Port Code Evolution](Docs/PC-Port-Code-Evolution.md) - How EA changed the 93/94 console code for 94 PC and what 95 PC kept: referee, anthem, between-play scenes, music, sound effects, crowd noise, scoreboard, rink, speed, lines and ratings, with the 94 PC samples matched to 94 SNES.
  - [Game Lineage](Docs/Game-Lineage.md) - How features and gameplay changes carried between the EA NHL games, NHL 92 to NHL 96, across Genesis, SNES and the DOS games.
  - [Feature Candidates](Docs/Feature-Candidates.md) - Which features from the other NHL 92-96 games could be added to NHL 94 Genesis and to NHL 95 PC, with the donor code and a difficulty estimate.

`IFF-To-WAV` - Converts NHL95 PC `.IFF` files to `.WAV` (out of game music files)

`JIM-Tools` - Tools to import/export images from/to NHL 92 Genesis

`MID94-Tools` - Experiment in extracting music from NHL 94 Genesis

`NHL94-colored-faces` - All 144 NHL '94 Genesis player photos in colour, pixel for pixel (48 x 48 PNGs), with where each face's colour came from

`NHL-exclusive-sprites-PC-colors` - Every NHL 94 Genesis and NHLPA 93 sprite frame that NHL 95 PC lacks, catalogued (sheets, indexed PNGs, CSVs), with Abdul's and StaticEck's work re-colouring them to 95 PC palette indices, a status per frame, the plan to finish, and a byte-exact NHL 95 PC `.PPV` encoder

`PAL-To-ACT` - Convert NHL95 PC `!<palname>` & `<HOME/AWAY>PALS.bin` files to `.ACT`. For use with sprites extracted from PPV files & centre ice logos extracted

`PPV-To-BMP` - Extracts NHL95 PC `.PPV` files (in-game sprites), WIP: with ability to pass in .ACT palette
`PPV94-To-BMP` - Decodes NHL94 PC `.PPV` shape banks (a different format from NHL95 PC) to `.BMP`, with team colors from `HOMEPALS.BIN`/`AWAYPALS.BIN` and a drag-and-drop browser viewer. No `gfxpak` needed
`QPP94-To-PNG` - Decodes NHL94 PC `.QPP` files (EA Huffman `30FB` / BTree `46FB` shape banks) to `.PNG`, pure Node.js. Documents the QPP format

`QFS-To-BMP` - Convert NHL95 PC `.QFS` files to `.BMP` using defined mapping to ensure correct palette is used

`Realistic-Organ-FM-Music` - NHL 94 Genesis arena organ as a Hammond-style FM patch with echo that works on real hardware: renders the game's own sound driver through a cycle-accurate YM2612, the patches, and notes on the driver and Sega CD music

`Roster-Generator` - Pulls Teams, Players & Stats from public NHL APIs & scrapes `nhlratings.net` for NHL23 ratings to create a base for a modern roster for NHL 94/95

`SPIT-To-BMP` - Converts NHL95 PC SPIT format files to `.RAW` & `.BMP`, with ability to pass in .ACT palette

`Sprite-Viewer` - **NHL9X Studio** (moving to [NHL9XStudio](https://github.com/abdulahmad/NHL9XStudio)) — browser app for NHL 9x sprites, SPF/SPA, and pictures

`TIL-To-BMP` - WIP Converts NHL95 PC TIL/MAP format to .BMP (centre ice logos)

`Voice-Clips` - The voice clips the NHL 94 Genesis C port's mods need (95 PC rink announcer, Ron Barr's 95 PC highlights and Sega CD scouting report) for the 1993-94, 2025-26 and Olympic rosters: lists of the words to record, the clip formats, a reference-WAV exporter for your own game files and a prompt for a sound-alike voice generator

`VIV-To-WAV` - Converts NHL95 PC `.VIV` files to `.WAV` (menu & rink announcer sound)

## Release Notes

### 0.1
- First release of PPV-SPIT-Tools

### 0.2
- First release of IFF-To-WAV and DIG-To-WAV

### 0.3
- First release of VIV-To-WAV
- Moved gfxpak to common 3rd party tools folder

### 0.4
- `95 Team Swap Mod` added (WIP), included prototype jerseys for NSH, CBJ, WPG, MIN, SEA, VGK, All-Star Teams
- Documentation on expanding NHL95 PC to 32 teams added
- First release of `PAL-To-ACT`
- First release of `QFS-To-BMP`
- First release of `Roster-Generator`
- Split out `SPIT-To-BMP` from `PPV-To-BMP`
- Documentation on Centre Ice logos in `TIL-To-BMP`
- Added palette support to `SPIT-To-BMP`

### 0.5 ALPHA
- move source files to central `./NHL94INST` and `./NHL95CD`) folder
- WIP: Create batch to extract homepals & awaypals
- WIP: Create rinkpal-03-ingame
- WIP: Create rinkpal-01-jersey

### 0.6
- First release of `ANIM-To-BMP`

### 0.7
- First release of `ANIM94-To-BMP`
- First release of `JIM-Tools`
- clean up on documentation for various tools
- added command line usage info to all of the tools
- tools (outside of the ones that use gfxpak) are now mac/linux compatible
- support for batch export of NHL 95 PC sprites with specific team palette

### 0.8
- First release of `ANIM95-To-BMP`
- First release of `Asset-Extractor`

## New future version plans
- Refactor ANIM tools to be able to extract .anim files directly from rom, and dynamically parse .anim file.
- Add hotspot support to .anim tools
- Update `ANIM-To-BMP` & `ANIM94-To-BMP` & `ANIM95-To-BMP` to extract sprite components from `.ANIM` files
- Create tool to build `.ANIM` file from frame/sprite metadata/components
- SND extractor/builder

## Postponed future version plans
- Template to create in-game team specific assets (PALs/CRESTS/TIL) -- all share same palette
- Build tools to create in-game team specific assets (PALs/CRESTS/TIL) -- all share same palette
- TIL-To-BMP / BMP-To-TIL (include MAP/centre ice logo config)
- Tool to import/export rosters from NHL95PC
- Tool to import into QFS files
- Figure out how to rebuild CALLOGO Palette for new teams
- Tool to import IFF
- Tool to Export unknown viv format
- Tool to import unknown viv format
- .ACT to !PAL
- Reorg to use central NHL95CD folder
- Make similar functionality in PPV-To-BMP to extract with palette

## Credits and derivative works

Thanks to chaos, StaticEck, McMarkis (Mhopkinsinc) and Drezz, with special thanks to smozoma and kingraph.

This project is the result of my work (abdulahmad) and the work of the people credited above. If you build anything from it, including mods, ROM or EXE hacks, ports, released forks, tools, or any other derivative work, you must credit us:

- Put the credit in your repo's README and in the notes of every release you publish, including any text file shipped inside a release archive.
- Name me (abdulahmad) and link to this repository.
- If you use the project as a whole, also name everyone credited here: chaos, StaticEck, McMarkis (Mhopkinsinc) and Drezz, with special thanks to smozoma and kingraph.
- If you only use part of this repo (docs, a tool, labels, a file format description), the credit still applies. The faces in `NHL94-colored-faces` are credited to me alone: see that folder's README.
- If you only use one specific feature and you know for sure who built it, you can name just the people who built that feature instead of everyone. If you are not sure who built it, name everyone.

Credit is the condition for using this work. Please do not release a derivative without it.
