"""r4_run.py version [role ...]: render the matched phrases with a parameter version (r2 | r3 | r4) and compare each with its original. -> /workspace/voice-review/metrics/r4_<version>.json
Pairs: rink/highlights = every original clip with a clean transcript (its own exact words); scouting = 2-5.5 s phrases cut from the originals at pauses (box only)."""
import sys, os, re, json, copy, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2, r4_match, vmetrics
R = "/workspace/voice-review"; B = voice2.BASE; W = f"{R}/work/r4"
T = json.load(open(f"{R}/metrics/orig_transcripts.json"))
def clean(t):
    t = re.sub(r"[.!?]\s+(?=\S)", " ", t.strip()); t = t.replace("  ", " ")
    return t if t[-1:] in ".,!?" else t + "."
def pairs():
    out = []
    for k, v in T.items():
        role, b = k.split("|")
        if role == "scouting-host": continue
        kind = b.rsplit("_", 1)[1]
        if v["logprob"] < -0.75 or len(v["text"].split()) < 1: continue
        d = "rink-announcer-95pc" if role == "rink-announcer" else "ron-barr-95pc"
        out.append(dict(id=b, role=role, kind=kind, text=clean(v["text"]), orig=f"{B}/reference/{d}/{b}.wav"))
    os.makedirs(f"{W}/orig/scouting-host", exist_ok=True)
    for k, v in T.items():
        role, b = k.split("|")
        if role != "scouting-host": continue
        src = f"{B}/reference/ron-barr-segacd/{b}.wav"; x, sr = sf.read(src); x = x if x.ndim == 1 else x[:, 0]; e, _ = vmetrics.frames_db(x.astype(float), sr, 10); q = e < np.percentile(e, 95) - 28
        pa = [i for i in range(1, len(e) - 1) if q[i] and q[i + 1]]
        for si, (s, t_, txt) in enumerate(v["segs"]):
            if not (2.0 <= t_ - s <= 5.5) or len(txt.split()) < 4 or not txt.strip()[-1:] in ".!?": continue
            near = lambda tt: min(pa, key=lambda i: abs(i * 0.01 - tt)) * 0.01 if pa else tt
            a = max(0, near(s) if s > 0.3 else 0.0); z = near(t_) if t_ < len(x) / sr - 0.4 else len(x) / sr
            if not (1.8 <= z - a <= 6.0): continue
            p = f"{W}/orig/scouting-host/{b}_{si}.wav"; seg = x[int(a * sr): int(z * sr)].copy(); f = int(0.02 * sr); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f); sf.write(p, seg, sr)
            out.append(dict(id=f"{b}_{si}", role=role, kind="player", text=txt.strip(), orig=p))
    return out
def params(ver, role):
    if ver.startswith("r4"): P = copy.deepcopy(json.load(open(f"{voice2.BASE}/tools/voice2_params_r4.json"))[role]); P["eq"] = voice2.EQ.get(role); return P
    return copy.deepcopy(json.load(open(f"{R}/{ver}/params_with_eq.json"))[role])
if __name__ == "__main__":
    ver = sys.argv[1]; roles = sys.argv[2:] or ["rink-announcer", "highlights-host", "scouting-host"]; res = {}; allp = pairs()
    for p in allp:
        if p["role"] not in roles: continue
        d = f"{W}/{ver}/{p['role']}"; os.makedirs(d, exist_ok=True); out = f"{d}/{p['id']}.wav"
        try:
            m, g = voice2.render(p["role"], p["text"], p["kind"], p["id"], P=params(ver, p["role"])); voice2.write16(out, g, voice2.RATE[p["role"]])
            r = r4_match.compare(p["orig"], out); r.update(role=p["role"], kind=p["kind"], text=p["text"], id=p["id"]); res[f"{p['role']}|{p['id']}"] = r
            print(ver, p["role"], p["id"], "|", p["text"][:50], "cost %.2f f0 %.2f env %.2f dur %.2f" % (r["cost"], r["f0_rmse_st"], r["env_rmse_db"], r["dur_ratio"]), flush=True)
        except Exception as ex: print("ERR", p["id"], ex, flush=True)
    json.dump(res, open(f"{R}/metrics/r4_{ver}_{'_'.join(r[:3] for r in roles)}.json", "w"))
