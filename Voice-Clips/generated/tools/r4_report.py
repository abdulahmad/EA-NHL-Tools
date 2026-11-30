"""r4_report.py verA verB : matched-phrase gaps on the held-out half (odd index of the sorted pair ids), same pairs for both versions, pairs whose DTW cost is in the worst 15% (word/transcript mismatch) dropped."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import r4_agg
def report(vers, quiet=False):
    out = {}
    for role in ("rink-announcer", "highlights-host", "scouting-host"):
        D = {v: r4_agg.load(v, role) for v in vers}; keys = sorted(set.intersection(*[set(d) for d in D.values()])); test = [k for i, k in enumerate(keys) if i % 2 == 1]
        c0 = np.array([D[vers[0]][k]["cost"] for k in test]); thr = np.quantile(c0, 0.85); test = [k for k in test if D[vers[0]][k]["cost"] <= thr]
        kinds = sorted({D[vers[0]][k]["kind"] for k in test}) + [None]
        for kind in kinds:
            ks = [k for k in test if kind is None or D[vers[0]][k]["kind"] == kind]
            for v in vers:
                m = lambda f: float(np.nanmedian([D[v][k][f] for k in ks])); out[(role, kind or "all", v)] = dict(n=len(ks), cost=m("cost"), f0=m("f0_rmse_st"), env=m("env_rmse_db"), dur=m("dur_ratio"), absdur=float(np.nanmedian([abs(np.log(D[v][k]["dur_ratio"])) for k in ks])), fin=m("final_stretch"))
            if not quiet: print(role[:5], kind or "all", "n", len(ks), " | ".join(f"{v}: cost {out[(role, kind or 'all', v)]['cost']:.2f} f0 {out[(role, kind or 'all', v)]['f0']:.2f} env {out[(role, kind or 'all', v)]['env']:.2f} |log dur| {out[(role, kind or 'all', v)]['absdur']:.2f}" for v in vers))
    return out
if __name__ == "__main__": report(sys.argv[1:])
