import sys, os, csv, json; sys.path.insert(0, os.path.dirname(__file__))
import asr_best, make_review_sets as MS
out = json.load(open(f'{MS.R}/metrics/review_asr.json')) if os.path.exists(f'{MS.R}/metrics/review_asr.json') else {}; VERS = sys.argv[1:] or ['BEFORE', 'AFTER']
for role, clips in MS.SETS.items():
    for c in clips:
        base = c.replace("/", "_").replace(".PCM", "").replace(".", "_"); text = MS.rows[c]["text said"]
        for ver in VERS:
            w, h, d = asr_best.best(f"{MS.R}/samples/{role}/{base}__{ver}.wav", text)
            out[f"{role}|{c}|{ver}"] = dict(text=text, heard=h, wer=round(w, 3), diff=d); print(f"{ver:6s} {c:18s} WER {w:.2f} | {h[:110]} | {d[:3]}", flush=True)
json.dump(out, open(f"{MS.R}/metrics/review_asr.json", "w"), indent=1)
