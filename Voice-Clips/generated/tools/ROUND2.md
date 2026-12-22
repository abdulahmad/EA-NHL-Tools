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

## Round 4 (phrase-matched controls)
- `r4_transcribe*.py` Whisper transcripts of the original clips (measurement only). `r4_match.py` MFCC DTW alignment + per-bin stretch/pitch/energy gaps. `r4_run.py <ver> [role]` renders each original's exact words with a parameter version and compares. `r4_agg.py`/`r4_apply.py` derive per-kind duration (`dtmpl`), loudness (`gtmpl`) and pitch (`tmpl`) templates from the gaps (position-based, so they apply to any text). `r4_report.py r3 r4 ...` per-kind table. `r4_asr_scan.py` Whisper read-back regression check.
- `make_review_r4.py` reels (original, R2, R3, R4 of the SAME words, 4 phrases/role) and `make_figure_r4.py` (pitch contours original vs R3 vs R4 per phrase).
- Final R4 state: first-pass templates (`dtmpl`, `gtmpl`, per-kind `sps`), pitch `tmpl` for rink FRM/PEN/COR removed (it raised pitch RMSE); highlights keep pitch templates. The incremental second pass (stronger templates) and widened scouting pitch range (1.4) were tested and rejected (no gain / worse pitch RMSE).
- Rules: no cloning, voice conversion or training on the originals; stock Kokoro blends + DSP only; no audio committed.

## Final voices (chosen from the round-4 reels)
`voice2_params.json` holds the locked per-role settings (see its `_selection` entry): **rink announcer = Round 3**, **highlights host = Round 2**, **scouting host = Round 2**. The complete parameter sets of each round, with that round's EQ curve embedded, are kept as `voice2_params_r2.json`, `voice2_params_r3.json` and `voice2_params_r4.json` (the round-4 candidate; the round-4 tools read it from there). `voice2.py` reads `voice2_params.json` only. `regen_clips.py` renders every row of the port's `mods/voice-clips/clips.csv` with these settings.

## Full regeneration with the final voices (NHL94Genesis-C-Port `mods/voice-clips`)
- `regen_clips.py <mods/voice-clips> [--redo FILE]` renders each unique game file of `clips.csv` (1,659: 45 rink, 75 highlights, 1,539 scouting; masters for rink and highlights) from its `text said`, to FLAC; `finalize_regen.py` rewrites `pcm_sha256.csv` and the `length in seconds` column. Rink and highlights clips are held to the longest retail clip of their kind (re-rendered 5% faster per step until they fit): 20 highlights clips needed it (up to 1.55x).
- The 215 modern matchup players are all covered (175 own clips + 40 rows that reuse the same player's file in the other set); no rows had to be added.
- Read-back: whole-set Whisper on the 16 kHz game files is unreliable for the scouting voice (hiss; the recogniser drops words or stops early: mean WER about 0.7 even where the dry synthesis reads back at 0.15). `regen_readback.py` reads the rink/highlights masters and the dry synthesis of a scouting sample instead. Lexicon fixes: Michal, Matias, Libor, Dalibor (8 clips re-rendered).
