# Voice tuning, round 2 (tooling only; no audio, no original recordings)

Style reference only: the era's clips are measured (pitch, rate, pauses, loudness, brightness, MFCC/formants, pitch-contour shape) and our stock Kokoro voices are tuned toward those numbers. Nothing is trained or cloned.

- `voice2.py` + `voice2_params.json` + `voice2_eq.json`: the renderer (stock-voice blend, lexicon phonemes, explicit pauses, PSOLA pitch/contour template, word-break articulation for the rink announcer, broad EQ, gentler compression, PA/arena colour, era noise floor).
- `lexicon.py`: pronunciation lexicon and text normalisation (league abbreviations spelled out, names as IPA).
- `r2_stats.py`, `r2_eval.py`, `r2_try.py`, `r2_gaps.py`, `r2_contour.py`, `timbre_search.py`: the measurements and the blend search (run on the local reference clips, which are not in the repo).
- `make_review*.py`, `make_figure*.py`, `tune2.py`, `calib_eq.py`, `asr_*.py`, `review_asr.py`: review samples, summary figures, EQ calibration and speech-recognition read-back.

## Round 3
- Rink: voice blend fenrir 0.7 / michael 0.3 with a 1.15 formant shift (Praat Change gender), stressed-vowel lengthening per clip kind (`stretch`), word-break articulation with a shallower valley threshold, EQ recalibrated.
- Highlights: blend santa 0.7 / michael 0.3, stressed-vowel lengthening, EQ recalibrated.
- Scouting: faster pacing (speed 1.17, shorter sentence pauses, more dropped commas); same blend as round 2 (a wider search did not beat it on the full metric).
- `timbre_search.py` now includes bm_* voices and formant-shift options; `r3_nuc.py` measures the stressed-vowel length proxy; `make_review_r3.py` builds the short-snippet reels.
