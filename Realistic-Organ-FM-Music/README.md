# Realistic organ FM music (NHL '94 Genesis)

Tools and findings from an experiment: can the Genesis cartridge's in-game arena organ sound
like a real Hammond organ, with echo, on the real YM2612, without changing the sound driver?

Short answer: yes. Replacing **one 32-byte FM patch** (patch 11) gives a Hammond-style organ that
plays through the game's own driver, so it fits a ROM hack on real hardware. Echo can be done
on hardware too, by writing delayed, quieter copies of the notes into the song data.

No game data or audio is in this folder. The tools read your own ROM, and the songs you render
stay on your machine.

## What's here

| Path | What it does |
|---|---|
| `harness/songrender.c` + `harness/fm_hal.c` | Runs the game's own sound driver (from the NHL94Genesis C port) for N frames and logs every YM2612 register write with its master-clock time. An optional 60-hex-character argument replaces FM patch 11. |
| `harness/ymrender.c` | Plays a write log through [Nuked-OPN2](https://github.com/nukeykt/Nuked-OPN2) (cycle-accurate YM2612 mode) to 53267 Hz float stereo. |
| `build.sh`, `render.sh` | Build both programs, and render a song id to MP3 (needs ffmpeg). |
| `patches/patches.txt` | The original organ patch, the Hammond patches and the FM instrument patches. |
| `tools/fmsong.py` | Writes note lists as cartridge song streams, limits voices by channel priority, and installs a stream into a ROM copy. |
| `tools/cartparse.py` | Reads a cartridge song stream back into a note list. |
| `tools/cart_echo.py` | Adds hardware FM echo to the in-game organ tunes. |
| `tools/patches.py` | Lists which ROM patch each FM channel loads in a write log. |
| `tools/onlinesequencer-export.js` | Exports an onlinesequencer.net sequence (paste into the console on its page). |
| `tools/*_render.py` | Example arrangements: they map one sequence's instruments onto FM channels, drums and echo. Bring your own sequence data. |

### Build and render

```sh
PORT=../NHL94Genesis-C-Port NUKED=../Nuked-OPN2 ./build.sh
# the game's organ tune $42 with the smooth Hammond patch:
./render.sh nhl94.bin 42 1200 tune42.mp3 06110253000000005F1F1F1F111F809F00000000F8180818000000002FD3
# the same tune with hardware echo added:
python3 tools/cart_echo.py nhl94.bin nhl94-echo.bin 18
./render.sh nhl94-echo.bin 42 1200 tune42-echo.mp3 06110253000000005F1F1F1F111F809F00000000F8180818000000002FD3
```

`songrender` takes the song id in decimal (`render.sh` converts from hex). A frame is 1/60 s.

## Findings

### How the cartridge plays the organ

- Every in-game organ tune (song ids `$30`-`$77`) uses **FM patch 11** (ROM `$2C248 + 11*32`):
  algorithm 5, feedback 7, `$B4 = $C0`. None of the tunes use LFO, but the game already sets
  YM `$22 = $0C` (LFO on, 6.02 Hz), so a new patch can use vibrato and tremolo at no cost.
- Patches are 32 bytes. The first 30 are register values, written per group in operator order
  S1, S3, S2, S4 (op1, op3, op2, op4): DT/MUL, TL, RS/AR, AM/D1R, D2R, SL/RR, SSG-EG, then `$B0`
  (FB/ALG) and `$B4` (L/R/AMS/PMS). Bytes 30-31 are `02 00`.
- **The driver writes the same TL to every carrier** when it sets a note's volume. A patch's own
  carrier TLs are therefore overwritten, so you can't balance Hammond "drawbars" with TL. Put the
  balance in the envelope instead: sustain level (SL) and first decay rate (D1R) set how loud each
  carrier settles.
- Song streams: the first byte is a delay, then 4-byte events `[status, d1, d2, next delay]` at
  60 Hz frames. The status high nibble is `$80` key off, `$90` key on, `$B0` controller (7 =
  volume), `$C0` program, `$E0` pitch bend. `$FF` is skipped (used as filler for delays over 255
  frames), and a status of 0 ends the stream. Each track can use midi channels 0-7 only, because the
  voice table has 64 entries (8 tracks x 8 channels).
- The driver has 5 FM channels plus a PCM channel. A new key-on takes a free channel or steals the
  oldest note. The organ tunes already use all 5, so there is no spare channel for a dedicated echo voice.
- Pitch: note 60 on a MUL=1 carrier sounds as C4. The Hammond patch's main voice is MUL=2 (8'), so
  arrangements written for it are transposed down an octave.

### The Hammond patch

```
06110253 00000000 5F1F1F1F 111F809F 00000000 F8180818 00000000 2FD3   (hammond-smooth)
```

- Algorithm 7 (four carriers). With notes written an octave down: op3 MUL 1 = 16', op2 MUL 2 = 8',
  op4 MUL 3 = 5⅓', and op1 MUL 6 = 2⅔' with feedback 5 and a fast first decay. That one sounds at the
  attack and then fades, giving the "click" of a real Hammond's percussion.
- `$B4 = $D3`: PMS 3 and AMS 1 give a gentle vibrato/tremolo from the game's 6 Hz LFO, which
  approximates a Leslie.
- **Release matters.** The first version used the fastest release (RR 15), like a real organ, but many
  of the game's organ notes are only 1-4 frames long. With an instant release they came out as
  clicks ("very choppy"). The game's own patch 11 has carrier RR 5-8, which smooths those short notes.
  `hammond-smooth` uses RR 8, and `hammond-long-release` (RR 7) gives a longer tail.

### Echo on real hardware

The driver has no echo, and there is no free FM channel for a separate echo voice. The trick is to
write the echo into the song itself:

1. Copy every note, delayed (18 frames for the in-game tunes; an eighth or dotted eighth for
   arrangements) and at about 45% velocity.
2. Put the copies on midi channel 7, the lowest priority.
3. Limit the result to 5 sounding notes by channel priority (`fmsong.limit_prio`). Echo copies only
   sound when a channel is free, so they never steal a real note. Dense songs keep fewer echoes, and
   sparse intros keep nearly all of them.

The result is ordinary song data: it plays on a real Genesis with the stock driver. A port can
add a true delay effect afterwards (see `aecho` below), which the hardware can't.

### Sega CD

The Sega CD version plays the same song ids from CD audio: song `$30`-`$77` is CD-DA track
`id - $29` (for example `$5A` is track 49, `$40` is track 23 and `$34` is track 11). This made it
easy to compare cartridge FM, custom FM and the CD recordings tune by tune.

### Rendering notes

- Nuked-OPN2: one `OPN2_Clock` is 42 master clocks, and 24 clocks make one output sample at
  53267 Hz. Scale the summed output by 1/(24·256) to avoid clipping.
- Post-processing used for listening clips: `highpass=f=15, aresample=44100, loudnorm=I=-16:TP=-1.5`.
- Port-only "arena" echo (not possible on hardware):
  `aecho=0.85:0.6:60|113|187|271|397|563:0.42|0.36|0.30|0.24|0.18|0.12`.
- The song area from song `$30`'s stream (`$2CEF2`) to `$490E2` (about 115 KB) holds the new streams.
  The tools write over it in a ROM copy and repoint `SoundStreamTable` (`$2C648`), so new songs
  can reuse existing ids.

### New songs (FM instruments)

The `tools/*_render.py` scripts turn a multi-instrument onlinesequencer.net sequence into a
cartridge stream:

- Each instrument family maps to an FM patch in slots 20-25: synth, piano/pad, bass, guitar, and FM kick and snare.
- Drums: find kick and snare by where they fall in the bar (position mod 16 steps). Drop hi-hats and
  cymbals, because 5 FM voices can't spare them.
- Priorities: drums > bass > lead > rhythm > pads > echo. Thin chords to top + bottom note before
  adding echo, or the echo never finds a free voice.
- Timing: one sequencer step is `60/bpm/4` seconds. Tempo is the page's global `bpm`.

Copyrighted songs: arrange them for your own builds only. Don't distribute the note data or the audio.
