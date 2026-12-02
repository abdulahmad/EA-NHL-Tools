"""Render test lines with voice2 and compare with the measured original targets. tune2.py role [n] [outdir]"""
import sys, os, csv, json, random, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2, vmetrics, vsummary as S, repitch
ROLE = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 12; OUT = sys.argv[3] if len(sys.argv) > 3 else f"/workspace/voice-review/work/t2_{ROLE}"
os.makedirs(OUT, exist_ok=True)
EQ_ON = os.environ.get("EQ", "1") == "1"
rows = [r for r in csv.DictReader(open(f"{voice2.BASE}/port/mods/voice-clips/clips.csv", newline="", encoding="utf-8")) if r["role"] == ROLE]
seen = {}; [seen.setdefault(r["game file"], r) for r in rows]; rows = list(seen.values())
random.seed(11); random.shuffle(rows)
if ROLE != "scouting-host":
    kinds = {}; sel = []
    for r in rows:
        if kinds.get(r["kind"], 0) < max(2, N // 4): kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1; sel.append(r)
else: sel = [r for r in rows if r["kind"] == "player"][:N]
res = {}
for r in sel:
    fn = r["clip"].replace("/", "_").replace(".PCM", "").replace(".", "_")
    m, g = voice2.render(ROLE, r["text said"], r["kind"], r["clip"], eq=EQ_ON)
    p = f"{OUT}/{fn}.wav"; voice2.write16(p, g, voice2.RATE[ROLE])
    v = vmetrics.measure(p); v.update(repitch.core(p)); v["syl"] = S.syllables(voice2.lexicon.normalise(r["text said"])); v["sps"] = v["syl"] / max(v["span"], .05)
    v["kind"] = r["kind"]; res[fn] = v
json.dump(res, open(f"{OUT}/metrics.json", "w"))
ref = json.load(open("/workspace/voice-review/metrics/before_core.json")); lab = {"rink-announcer": "orig_rink", "highlights-host": "orig_hl", "scouting-host": "orig_scout"}[ROLE]
def show(name, rs_):
    f = lambda k: np.nanmedian([x[k] for x in rs_ if x.get(k, 0) is not None and np.isfinite(x.get(k, 0)) and (x.get(k, 0) > 0 or not k.startswith("f0"))] or [np.nan])
    print(f"{name:12s} n={len(rs_):2d} f0c={f('f0c_med'):4.0f} rng={f('f0c_range_st'):4.1f} first={f('f0c_first'):4.0f} last={f('f0c_last'):4.0f} sps={f('sps'):4.2f} art={f('art_sps') if rs_[0].get('art_sps') else float('nan'):4.2f} cen={f('centroid'):4.0f} tilt={f('tilt'):5.1f} hi2k={f('hi2k'):.3f} r95={f('roll95'):4.0f} r99={f('roll99'):4.0f} lead={f('lead'):.2f} tail={f('tail'):.2f} dur={f('dur'):5.2f} rms={f('rms_db'):5.1f} pk={f('peak_db'):5.1f}")
kinds = sorted({v["kind"] for v in res.values()})
for kd in kinds:
    o = [v for k, v in ref.items() if k.startswith(lab + "|") and S.kind_of(k.split("|")[1]) == (kd if ROLE != "scouting-host" else "PCM")]
    show("orig " + kd, o); show("new  " + kd, [v for v in res.values() if v["kind"] == kd])
if ROLE == "scouting-host":
    for nm, rs_ in (("orig", [v for k, v in ref.items() if k.startswith(lab + "|")]), ("new", list(res.values()))):
        P = np.concatenate([v["pauses"] for v in rs_ if v["pauses"]]); n = len(rs_)
        print(nm, "pauses/clip 100-200: %.2f 200-400: %.2f >400: %.2f  median %.2f  total %.2f s/clip" % (((P >= .1) & (P < .2)).sum() / n, ((P >= .2) & (P < .4)).sum() / n, (P >= .4).sum() / n, np.median(P), np.sum(P) / n))
