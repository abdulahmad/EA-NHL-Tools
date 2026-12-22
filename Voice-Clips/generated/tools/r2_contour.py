import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import r2_stats as R
ORIG = json.load(open("/workspace/voice-review/metrics/r2_orig_feats.json"))
def show(role, d):
    meta = json.load(open(f"{d}/metrics.json")); ks = {}
    for fn, v in meta.items():
        r = R.feat(f"{d}/{fn}.wav")
        if r: ks.setdefault(v["kind"] if role != "scouting-host" else "PCM", []).append(r)
    for k, fs in ks.items():
        o = ORIG[f"{role}|{k if role != 'scouting-host' else None}"]
        print(role[:5], k, "orig", np.round(R.avg(o, "contour"), 1), " ours", np.round(R.avg(fs, "contour"), 1), " lastrun %.2f/%.2f peakpos %.2f/%.2f" % (R.avg(o, "lastrun"), R.avg(fs, "lastrun"), R.avg(o, "peakpos"), R.avg(fs, "peakpos")))
if __name__ == "__main__": show(sys.argv[1], sys.argv[2])
