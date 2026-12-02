import sys, os, glob, numpy as np, soundfile as sf, json
sys.path.insert(0, os.path.dirname(__file__)); import vmetrics, r2_stats as R
def dips(path, rel=-18, minms=30):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; e, fr = vmetrics.frames_db(x.astype(float), sr, 10); loud = np.where(e > e.max() - 25)[0]
    if len(loud) < 5: return None
    a, b = loud[0], loud[-1]; q = e[a:b + 1] < e.max() + rel; out = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if j - i >= minms // 10 and j < len(q): out.append((j - i) * 10)
            i = j
        else: i += 1
    syl = None; return dict(n=len(out), ms=float(np.sum(out)), span=(b - a + 1) * 0.01, mx=max(out) if out else 0)
def summarize(files):
    d = [dips(f) for f in files]; d = [x for x in d if x]; return dict(n_clips=len(d), dips_per_s=float(np.sum([x["n"] for x in d]) / np.sum([x["span"] for x in d])), frac=float(np.sum([x["ms"] / 1000 for x in d]) / np.sum([x["span"] for x in d])), mean_gap_ms=float(np.sum([x["ms"] for x in d]) / max(1, np.sum([x["n"] for x in d]))))
if __name__ == "__main__":
    role = sys.argv[1]
    for kind in ({"rink-announcer": ["TEA", "FRM", "PEN", "COR"], "highlights-host": ["AWA", "HOM", "RNK"], "scouting-host": [None]}[role]):
        print(role[:5], kind, "orig", {k: round(v, 2) for k, v in summarize(R.ref_files(role, kind)).items()})
        if len(sys.argv) > 2:
            fs = [f for f in glob.glob(sys.argv[2] + "/*.wav") if kind is None or f.endswith(f"_{kind}.wav")]
            print(role[:5], kind, "ours", {k: round(v, 2) for k, v in summarize(fs).items()})
