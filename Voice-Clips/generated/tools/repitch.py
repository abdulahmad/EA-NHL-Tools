"""f0 on the core of the speech only: frames within 12 dB of the loudest (the reverb tail and the noise floor excluded)."""
import sys, glob, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__)); import vmetrics
def core(path):
    x, sr = sf.read(path); x = x.astype(np.float64); x = x if x.ndim == 1 else x[:, 0]
    e, fr = vmetrics.frames_db(x, sr, 10); f = vmetrics.pitch(x, sr); n = min(len(e), len(f))
    m = (f[:n] > 0) & (e[:n] > e.max() - 12); fv = f[:n][m]
    if len(fv) < 3: return dict(f0c_med=0, f0c_p10=0, f0c_p90=0, f0c_range_st=0, f0c_first=0, f0c_last=0, nvc=int(len(fv)))
    st = 12 * np.log2(fv / 100); q = max(2, len(fv) // 4)
    return dict(f0c_med=float(np.median(fv)), f0c_p10=float(np.percentile(fv, 10)), f0c_p90=float(np.percentile(fv, 90)), f0c_range_st=float(np.percentile(st, 90) - np.percentile(st, 10)),
                f0c_first=float(np.median(fv[:q])), f0c_last=float(np.median(fv[-q:])), nvc=int(len(fv)))
if __name__ == "__main__":
    res = json.load(open(sys.argv[1])); src = dict(a.split("=", 1) for a in sys.argv[3:])
    for k, v in res.items():
        lab, fn = k.split("|")
        if "error" in v or "f0c_med" in v: continue
        p = os.path.join(src[lab], fn)
        if os.path.exists(p): v.update(core(p))
    json.dump(res, open(sys.argv[2], "w"))
