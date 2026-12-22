"""r4_agg.py version.. : per role and kind, medians of the matched-pair gaps (train half = even index, test half = odd); r4_agg.py derive version -> per-kind templates from the train half"""
import sys, os, json, glob, numpy as np
R = "/workspace/voice-review"
def load(ver, role=None):
    out = {}
    for f in glob.glob(f"{R}/metrics/r4_{ver}_*.json"):
        d = json.load(open(f)); out.update({k: v for k, v in d.items() if role is None or v["role"] == role})
    return out
def split(d):
    keys = sorted(d); return {k: d[k] for i, k in enumerate(keys) if i % 2 == 0}, {k: d[k] for i, k in enumerate(keys) if i % 2 == 1}
def trim_cost(d, q=0.85):
    if not d: return d
    c = np.array([v["cost"] for v in d.values()]); thr = np.quantile(c, q); return {k: v for k, v in d.items() if v["cost"] <= thr}
def summ(d):
    f = lambda k: float(np.nanmedian([v[k] for v in d.values()])); return dict(n=len(d), cost=f("cost"), f0=f("f0_rmse_st"), env=f("env_rmse_db"), dur=f("dur_ratio"), fin=f("final_stretch"))
def derive(ver):
    out = {}
    for role in ("rink-announcer", "highlights-host", "scouting-host"):
        d = trim_cost(load(ver, role)); tr, te = split(d)
        for kind in sorted({v["kind"] for v in tr.values()}):
            rows = [v for v in tr.values() if v["kind"] == kind]
            if len(rows) < 3: continue
            st = np.array([v["stretch"] for v in rows], float); dst = np.array([v["dst"] for v in rows], float); tg = np.array([v["tgt"] for v in rows], float); de = np.array([v["de"] for v in rows], float)
            ls = np.exp(np.nanmedian(np.log(np.clip(st, .3, 3)), 0)); ls = ls / np.exp(np.mean(np.log(ls)))
            out[f"{role}|{kind}"] = dict(n=len(rows), dur=[round(float(x), 3) for x in ls], dpitch=[round(float(x), 2) for x in np.nan_to_num(np.nanmedian(dst, 0))], tgt=[round(float(x), 2) for x in np.nan_to_num(np.nanmedian(tg, 0))], gain=[round(float(x), 2) for x in np.nan_to_num(np.nanmedian(de, 0) - np.nanmedian(np.nanmedian(de, 0)))])
    return out
if __name__ == "__main__":
    if sys.argv[1] == "derive":
        o = derive(sys.argv[2]); json.dump(o, open(f"{R}/metrics/r4_templates_{sys.argv[2]}.json", "w"), indent=1)
        for k, v in o.items(): print(k, v["n"], "dur", v["dur"], "dpitch", v["dpitch"], "gain", v["gain"])
    else:
        for ver in sys.argv[1:]:
            for role in ("rink-announcer", "highlights-host", "scouting-host"):
                d = trim_cost(load(ver, role)); tr, te = split(d)
                for nm, dd in (("test", te),):
                    for kind in sorted({v["kind"] for v in dd.values()}) + [None]:
                        sub = {k: v for k, v in dd.items() if kind is None or v["kind"] == kind}
                        if sub: print(ver, role[:5], nm, kind or "all", {k: round(v, 2) for k, v in summ(sub).items()})
