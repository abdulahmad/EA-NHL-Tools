"""r2_try.py role N key=json ... : render N test lines with parameter overrides (top-level keys, or kind.KEY.field), print the round-2 distances + rate/pitch summary."""
import sys, os, csv, json, random, copy, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import voice2, vmetrics, vsummary as S, repitch, r2_eval, r2_stats as R
role = sys.argv[1]; N = int(sys.argv[2]); ov = dict(a.split("=", 1) for a in sys.argv[3:])
P = copy.deepcopy(voice2.PARAMS[role])
for k, v in ov.items():
    v = json.loads(v)
    if k.startswith("kind."): _, kd, f = k.split("."); P["kinds"][kd][f] = v
    elif k == "eq": pass
    else: P[k] = v
tag = "_".join(f"{k}{v}" for k, v in ov.items())[:60].replace("/", "") or "base"; OUT = f"/workspace/voice-review/work/try_{role}_{tag}"; os.makedirs(OUT, exist_ok=True)
rows = [r for r in csv.DictReader(open(f"{voice2.BASE}/port/mods/voice-clips/clips.csv", newline="", encoding="utf-8")) if r["role"] == role]
seen = {}; [seen.setdefault(r["game file"], r) for r in rows]; rows = list(seen.values()); random.seed(11); random.shuffle(rows)
if role != "scouting-host":
    kinds = {}; sel = []
    for r in rows:
        if kinds.get(r["kind"], 0) < max(2, N // 4): kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1; sel.append(r)
else: sel = [r for r in rows if r["kind"] == "player"][:N]
res = {}
for r in sel:
    fn = r["clip"].replace("/", "_").replace(".PCM", "").replace(".", "_")
    m, g = voice2.render(role, r["text said"], r["kind"], r["clip"], eq=(ov.get("eq", "1") != "0"), P=P)
    p = f"{OUT}/{fn}.wav"; voice2.write16(p, g, voice2.RATE[role]); v = vmetrics.measure(p); v.update(repitch.core(p)); v["syl"] = S.syllables(voice2.lexicon.normalise(r["text said"])); v["sps"] = v["syl"] / max(v["span"], .05); v["kind"] = r["kind"]; res[fn] = v
json.dump(res, open(f"{OUT}/metrics.json", "w"))
ref = json.load(open("/workspace/voice-review/metrics/before_core.json")); lab = {"rink-announcer": "orig_rink", "highlights-host": "orig_hl", "scouting-host": "orig_scout"}[role]
for kd in sorted({v["kind"] for v in res.values()}):
    o = [v for k, v in ref.items() if k.startswith(lab + "|") and S.kind_of(k.split("|")[1]) == (kd if role != "scouting-host" else "PCM") and (role != "scouting-host" or v["dur"] > 10)]
    mine = [v for v in res.values() if v["kind"] == kd]; f = lambda L, k: np.nanmedian([x[k] for x in L if np.isfinite(x.get(k, np.nan)) and x.get(k, 0) > 0] or [np.nan])
    print(f"  {kd:6s} f0c {f(o,'f0c_med'):4.0f}/{f(mine,'f0c_med'):4.0f} sps {f(o,'sps'):.2f}/{f(mine,'sps'):.2f} cen {f(o,'centroid'):4.0f}/{f(mine,'centroid'):4.0f} tail {f(o,'tail'):.2f}/{f(mine,'tail'):.2f} rms {np.nanmedian([x['rms_db'] for x in o]):.1f}/{np.nanmedian([x['rms_db'] for x in mine]):.1f} pk {np.nanmedian([x['peak_db'] for x in o]):.1f}/{np.nanmedian([x['peak_db'] for x in mine]):.1f} dur {f(o,'dur'):.2f}/{f(mine,'dur'):.2f}  (orig/ours)")
r2_eval.evaluate(role, OUT)
