# Voice tuning, round 2 (tooling only; no audio, no original recordings)

Style reference only: the era's clips are measured (pitch, rate, pauses, loudness, brightness, MFCC/formants, pitch-contour shape) and our stock Kokoro voices are tuned toward those numbers. Nothing is trained or cloned.

- `voice2.py` + `voice2_params.json` + `voice2_eq.json`: the renderer (stock-voice blend, lexicon phonemes, explicit pauses, PSOLA pitch/contour template, word-break articulation for the rink announcer, broad EQ, gentler compression, PA/arena colour, era noise floor).
- `lexicon.py`: pronunciation lexicon and text normalisation (league abbreviations spelled out, names as IPA).
- `r2_stats.py`, `r2_eval.py`, `r2_try.py`, `r2_gaps.py`, `r2_contour.py`, `timbre_search.py`: the measurements and the blend search (run on the local reference clips, which are not in the repo).
- `make_review*.py`, `make_figure*.py`, `tune2.py`, `calib_eq.py`, `asr_*.py`, `review_asr.py`: review samples, summary figures, EQ calibration and speech-recognition read-back.
