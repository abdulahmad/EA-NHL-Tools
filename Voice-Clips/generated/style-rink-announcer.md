# Style sheet: rink announcer (95 PC), new voice "Walt Kerrigan"

Source: 200 reference clips from `XBRUCE2.VIV` (decoded with `export_reference.py`), measured with `tools/analyse.py`,
`tools/pace_rt.py` and a speech recogniser run over the clips to read what each kind says. The new voice is an original blend; it
copies only the style and the sound below.

## What the clips say (the words around the new ones)
- `.TEA` opens a call with the bare city: "Boston." Then `goalnum.cor` "Goal scored by number", `penum.cor` "Penalty to number".
- `.FRM` is "**from** Boston", said after "EA Sports first star", before "number".
- `.PEN` is "**for** roughing", "for high-sticking", "for abuse of officials": it always starts with "for".
- So the new clips say: `SEA.TEA` "Seattle.", `SEA.FRM` "from Seattle,", `FIGHTING.PEN` "for fighting.", `INSTIGAT.PEN` "for instigating."
- `ANA.TEA` / `ANA.FRM` already say "Anaheim" / "from Anaheim" (no "Mighty Ducks"), so the old clips still work. New ones were made anyway.

## Pace and stress
- One word or phrase a clip, slow and drawn out: about 2 words (3 to 4.5 syllables) a second, including the echo.
- The stressed vowel of the city is held long ("BOS-ton", "Tor-ON-to"). Numbers are punched, then left to ring.
- Median length (s): `.TEA` 0.84 (0.74 to 1.58), `.FRM` 1.30 (1.21 to 2.23), `.PEN` 1.21 (1.02 to 1.86), `.NUM` 1.12, `.COR` 1.12.

## Pitch and energy
- Low-mid male voice, median about 130 to 170 Hz (10th to 90th percentile about 110 to 200 Hz).
- `.TEA` (opener) is flat-to-rising and bright; `.FRM` sits lower and slides down at the end (mid sentence, median 130 Hz);
  `.PEN` ends with a lift on the penalty word (end pitch about 195 Hz), because the time follows.
- Big, projected PA delivery, not shouted.

## Room
- An empty arena's PA: the words decay slowly with a reverb time of about **1.5 s** (decay-slope estimate, middle half 1.3 to 1.7 s),
  with slap-back off the far stands.
- The clips are cut while the echo still rings: 0.3 to 0.4 s after the word, at 30 to 40 dB under the peak.
  The game starts the next clip 0.26 s before this one ends, so the tails overlap.

## Format sound
- 11025 Hz mono, packed as 4-bit Fibonacci deltas (two samples a byte). That gives a hiss floor about -35 to -41 dB under full scale
  and a gritty, slew-limited top end.
- Bandwidth: 95% of the energy under about 1.8 to 2.6 kHz, 99% under 2.8 to 3.7 kHz; the hiss reaches Nyquist (5.5 kHz).

## Loudness (game files)
- Peak about -1.5 dBFS (median of the clips), loud phrases at -0.4.
- Average level of the active part (frames within 35 dB of the peak): about -17 to -19.5 dBFS (`.TEA` -17.1, `.FRM` -17.3,
  `.PEN` -16.9, `.NUM` -19.6). The new clips are set to -17.5 dBFS active RMS and -1.5 dBFS peak.

## How the new voice is made
- Voice: an original blend of two stock Kokoro-82M voice styles (60% `am_fenrir`, 40% `am_adam`) at 0.85x speed.
- PA colour: high-pass 170 Hz, low-pass 5.5 kHz, a +3 dB presence lift at 1.5 to 3.5 kHz, light horn-driver saturation.
- Arena: a synthetic impulse response (RT60 1.5 s, the highs dying at about half that rate, 30 ms pre-delay, five slap-back taps from
  45 to 330 ms), mixed at 55% wet. The tail is cut 0.3 s after the word with an 80 ms fade.
- `game/`: low-pass at 4.8 kHz, resampled to 11025 Hz, levelled as above, 16-bit. Not pre-packed: the mod's tools add the 4-bit grit.
- Each clip was rendered as several takes (spelling and speed variants) and the take a speech recogniser understood best was kept.
