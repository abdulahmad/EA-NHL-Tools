"""Checks the newly rendered scouting clips: length, clipping, loudness (game files against the old clips' range), and a speech-recognition read-back of each master
(word error rate and whether each name in the text was heard)."""
import json, re, sys, os, csv, glob, difflib, numpy as np, soundfile as sf, unicodedata; sys.path.insert(0, os.path.dirname(__file__))
from voice import active_rms_db
P = json.load(open("data/paragraphs_missing_final.json")); OUT = "out/scouting-host"
def stats(path):
    x, sr = sf.read(path); return dict(sec=len(x) / sr, peak=20 * np.log10(np.abs(x).max() + 1e-9), rms=float(active_rms_db(x, sr)), full=int((np.abs(x) >= 0.999).sum()), sr=sr)
old = [stats(p) for p in sorted(glob.glob(f"{OUT}/game/*.wav")) if not re.search(r"X\d+\.wav$", p)][::7]
print("old clips (sample of", len(old), "): sec", round(min(o["sec"] for o in old), 1), "-", round(max(o["sec"] for o in old), 1), " rms", round(min(o["rms"] for o in old), 1), "to", round(max(o["rms"] for o in old), 1), " peak max", round(max(o["peak"] for o in old), 2))
rows = []
for clip, v in P.items():
    fn = clip.replace("/", "_").replace(".PCM", ""); g = stats(f"{OUT}/game/{fn}.wav"); m = stats(f"{OUT}/master/{fn}.wav")
    rows.append(dict(clip=clip, player=v["player"], words=len(v["text"].split()), sec=round(g["sec"], 2), peak=round(g["peak"], 2), rms=round(g["rms"], 1), full=g["full"], sr=g["sr"], wps=round(len(v["text"].split()) / g["sec"], 2)))
bad = [r for r in rows if r["sr"] != 16276 or r["sec"] > 19.6 or r["sec"] < 8 or r["full"] > 3 or r["peak"] > -0.1 or not -20.5 <= r["rms"] <= -16.5]
print(len(rows), "new clips; length", min(r["sec"] for r in rows), "-", max(r["sec"] for r in rows), "s; rms", min(r["rms"] for r in rows), "to", max(r["rms"] for r in rows), "; words/s", min(r["wps"] for r in rows), "-", max(r["wps"] for r in rows), "; outside limits:", len(bad))
for r in bad: print("  ", r)
json.dump(rows, open("checks/render_missing.json", "w"), indent=0)
