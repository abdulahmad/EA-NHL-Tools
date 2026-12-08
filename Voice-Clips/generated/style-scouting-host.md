# Style sheet: scouting-report host (NHL '94 Sega CD), new voice "Grant Ellery"

Source: 227 reference clips (`RON*.PCM` paragraphs and the 28 + 2 welcome clips), measured the same way. For pace, the word counts come
from the disc's script lines (used only to count words; no game text is reused in the new paragraphs).

## Shape of a paragraph
- 196 paragraphs measured: median 52 words (27 to 77), 5 lines (4 to 8), lines up to 60 characters (one of 66).
- A player paragraph opens with the first name, gives a career fact or two, and ends with a tip for the person playing.

## Pace and pauses
- Calm and even: **3.5 words a second** (10th to 90th percentile 3.1 to 3.9).
- About 3 pauses of 150 ms or more a paragraph, median 0.38 s (90th percentile 0.5 s), at full stops; commas get short breaths.
- Paragraph length: median 16.6 s (3.0 to 19.6 s); welcome clips median 5.5 s.

## Pitch and energy
- Conversational, authoritative male voice; median about 175 Hz (paragraphs) and 207 Hz (welcomes, a bit brighter), range 133 to 260 Hz.
- Sentences fall at the end (end pitch about 138 to 144 Hz).

## Room
- Dry booth, no music or effects. The welcome clips carry about 1.5 s of padding after the voice.

## Format sound
- 16276 Hz mono, 7-bit sign-magnitude PCM (RF5C164). Noise floor about -43 to -45 dB.
- 99% of the energy under about 3.8 to 4.0 kHz; fricatives reach 6 to 8 kHz.

## Loudness (game files)
- Peaks right at full scale (median -0.2 dBFS); active RMS -18.5 dBFS (-22.4 to -16.6). New clips: -18.5 dBFS active RMS, peak -0.3.

## How the new voice is made
- An original blend of Kokoro-82M styles (60% `am_eric`, 40% `am_adam`) at 1.12x, giving about 3.4 to 3.6 words a second.
- Booth: high-pass 85 Hz, light warmth, 2:1 compression; 0.25 s of silence after the last word.
- `game/`: low-pass 7 kHz, 16276 Hz, 16-bit, levelled as above. Not packed into 7-bit sign-magnitude: the mod's tools do that.
- Seasons are written `'24-25` and said "twenty-four twenty-five"; league names (AHL, SHL, NL) are spelled out letter by letter.
