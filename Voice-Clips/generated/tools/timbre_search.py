"""Pick the stock-voice blend whose timbre (formants F1-F3, MFCC c3-c12, HNR) is closest to the original role style average. Stock Kokoro voices only (no training).
timbre_search.py role -> /workspace/voice-review/metrics/timbre_<role>.json"""
import sys, os, csv, json, random, itertools, numpy as np
os.environ["OMP_NUM_THREADS"] = "2"
sys.path.insert(0, os.path.dirname(__file__))
import voice2, r2_stats as R
role = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 8
ORIG = json.load(open("/workspace/voice-review/metrics/r2_orig_feats.json"))
rows = [r for r in csv.DictReader(open(f"{voice2.BASE}/port/mods/voice-clips/clips.csv", newline="", encoding="utf-8")) if r["role"] == role]
seen = {}; [seen.setdefault(r["game file"], r) for r in rows]; rows = list(seen.values()); random.seed(5); random.shuffle(rows)
if role == "scouting-host": sel = [r for r in rows if r["kind"] == "player"][:4]
else:
    c = {}; sel = []
    for r in rows:
        if c.get(r["kind"], 0) < max(2, N // 3): c[r["kind"]] = c.get(r["kind"], 0) + 1; sel.append(r)
ref = ORIG[f"{role}|None"]; rf = np.array([R.avg(ref, "formants")]); rm = R.avg(ref, "mfcc"); rh = R.avg(ref, "hnr"); rl = R.avg(ref, "ltas")
def score(blend, tag, fs_=None):
    P = json.loads(json.dumps(voice2.PARAMS[role])); P["blend"] = blend
    if fs_: P["fshift"] = fs_
    fs = []
    for i, r in enumerate(sel):
        a, sr = voice2.synth(role, r["text said"], r["kind"], r["clip"], None, P); m, g = voice2.process(role, a, sr, r["kind"], eq=False, P=P)
        p = f"/workspace/voice-review/work/tb_{role}_{tag}.wav"; voice2.write16(p, g, voice2.RATE[role]); f = R.feat(p)
        if f: fs.append(f)
    fo = R.avg(fs, "formants"); d = dict(F=[float(x) for x in (fo - rf[0])], mfcc_hi=float(np.linalg.norm(R.avg(fs, "mfcc")[2:12] - rm[2:12])), hnr=float(R.avg(fs, "hnr") - rh), ltas=float(np.sqrt(np.mean((R.avg(fs, "ltas") - rl) ** 2))))
    d["score"] = float(np.mean(np.abs(d["F"]) / np.array([60, 120, 200])) + d["mfcc_hi"] / 3.0 + abs(d["hnr"]) / 6.0 + d["ltas"] / 3.0); d["blend"] = blend; return d
V = ["am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa", "bm_daniel", "bm_fable", "bm_george", "bm_lewis"]; res = []
cur = voice2.PARAMS[role]["blend"]; d = score(cur, "cur"); d["name"] = "current"; res.append(d); print("current", round(d["score"], 2), d, flush=True)
for v in V:
    d = score({v: 1.0}, "s"); d["name"] = v; res.append(d); print(v, round(d["score"], 2), [round(x) for x in d["F"]], round(d["mfcc_hi"], 1), round(d["hnr"], 1), round(d["ltas"], 1), flush=True)
top = [r["name"] for r in sorted(res[1:], key=lambda r: r["score"])[:4]]
for a, b in itertools.combinations(top, 2):
    for w in (0.5, 0.7):
        d = score({a: w, b: 1 - w}, "b"); d["name"] = f"{a}:{w}+{b}"; res.append(d); print(d["name"], round(d["score"], 2), [round(x) for x in d["F"]], round(d["mfcc_hi"], 1), round(d["hnr"], 1), round(d["ltas"], 1), flush=True)
for r0 in sorted(res, key=lambda r: r["score"])[:2]:
    for fsr in (0.95, 1.05, 1.1, 1.15):
        d = score(r0["blend"], "f", fsr); d["name"] = f"{r0['name']} fshift {fsr}"; d["fshift"] = fsr; res.append(d); print(d["name"], round(d["score"], 2), [round(x) for x in d["F"]], round(d["mfcc_hi"], 1), round(d["hnr"], 1), round(d["ltas"], 1), flush=True)
json.dump(res, open(f"/workspace/voice-review/metrics/timbre3_{role}.json", "w"), indent=1)
print("BEST", sorted(res, key=lambda r: r["score"])[0]["name"])
