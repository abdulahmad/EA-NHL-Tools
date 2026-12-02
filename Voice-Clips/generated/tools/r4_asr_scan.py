"""r4_asr_scan.py: Whisper read-back error counts per kind over all matched-phrase renders, r3 vs r4 (pronunciation / artifact regression check)."""
import sys, os, json, collections, glob
sys.path.insert(0, os.path.dirname(__file__))
import asr_best, r4_run
R = "/workspace/voice-review"; pr = {p["id"]: p for p in r4_run.pairs()}; out = {}
for role, dirs in (("rink-announcer", ("r3", "r4c")),):
    for v in dirs:
        for f in sorted(glob.glob(f"{R}/work/r4/{v}/{role}/*.wav")):
            i = os.path.basename(f)[:-4]; p = pr.get(i)
            if not p or (role == "rink-announcer" and p["kind"] != "TEA"): continue
            w, h, _ = asr_best.best(f, p["text"]); out[f"{v}|{role}|{i}"] = dict(err=w, kind=p["kind"], hyp=h, text=p["text"])
json.dump(out, open(f"{R}/metrics/r4_asr_scan.json", "w"), indent=1)
agg = collections.defaultdict(lambda: [0, 0])
for k, v in out.items():
    ver, role, i = k.split("|"); a = agg[(role[:4], v["kind"], "r3" if ver == "r3" else "r4")]; a[0] += v["err"]; a[1] += 1
for k in sorted(agg): print(k, agg[k])
