# Style sheet: highlights host (95 PC), new voice "Dale Whitmore"

Source: 136 reference clips from `XRBARR2.VIV` / `XBRUCE2.VIV`, measured the same way. The new voice copies the style and sound only.

## What the clips say
- The line is `takeynow.bar` "We take you now to..." `<home>.RNK` `highlite.bar` "for an EA Sports highlight" `of.bar`
  `gamebtwn.bar` "the game between" `<away>.AWA` `and.bar` `<home>.HOM`.
- `.RNK` names the rink, usually with "the" and the city: "the Spectrum in Philadelphia", "Maple Leaf Gardens in Toronto".
- `.AWA` / `.HOM` are "the Boston Bruins", "the Mighty Ducks of Anaheim": so the old ANA clips do say "Mighty Ducks" and need the new ones.

## Pace and stress
- Quick TV-studio read: about 3 words (5.5 syllables) a second. Stress on the team nickname and on the city.
- Median length (s): `.RNK` 1.59 (1.02 to 2.30), `.AWA` 1.14 (0.95 to 1.31), `.HOM` 1.35 (1.15 to 1.66), `.BAR` 1.40.

## Pitch and energy
- A bright, warm male voice, median about 180 to 210 Hz, range about 135 to 245 Hz.
- `.AWA` and `.RNK` stay up at the end (mid sentence). `.HOM` ends the sentence and falls: end pitch about 131 Hz against 147 Hz for
  `.AWA`, and the median drops from 203 to 181 Hz.

## Room
- Dry studio booth, no audible room. Decay after a word is the voice itself (0.4 to 0.9 s from the word's peak to the floor).
- `.HOM` keeps about 0.26 s of silence after the word; `.AWA` and `.RNK` are cut tight (0.02 to 0.04 s).

## Format sound
- 11025 Hz mono, 8-bit delta coded and byte-pair packed. Noise floor about -35 to -45 dB. A few clips have one-sample drop-outs.
- 99% of the energy under about 3.6 to 3.9 kHz.

## Loudness (game files)
- Peak about -1.2 dBFS, active RMS about -13 to -15 dBFS (`.RNK` -13.1, `.AWA` -13.4, `.HOM` -15.1): louder and more compressed than
  the rink announcer. New clips: -14.3 dBFS active RMS, -1.2 dBFS peak.

## How the new voice is made
- An original blend of Kokoro-82M styles (70% `am_eric`, 30% `am_fenrir`) at 1.12x, sped up to 1.5x where a long name has to fit
  inside the longest old clip of its kind.
- `.AWA`/`.RNK` are read with a trailing comma (mid-sentence lift); `.HOM` with a full stop (falling), never an exclamation.
- Booth: high-pass 85 Hz, a little low-mid warmth, 3:1 compression; 0.06 s tail after `.AWA`/`.RNK`, 0.12 s after `.HOM`.
- `game/`: low-pass 4.8 kHz, 11025 Hz, 16-bit, levelled as above. Takes picked by a speech recogniser, like the rink clips.
