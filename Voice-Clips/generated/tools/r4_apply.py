"""r4_apply.py version : write the per-kind templates derived from phrase-matched pairs (train half) into voice2_params.json: duration template (dtmpl), loudness template (gtmpl),
pitch contour template (tmpl), and a rate correction (sps / speed). Strength factors shrink the measured gaps so noise in a few dozen pairs is not over-fitted."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import r4_agg
ver = sys.argv[1]; INC = len(sys.argv) > 2 and sys.argv[2] == "inc"; T = r4_agg.derive(ver); p = json.load(open(os.path.join(os.path.dirname(__file__), "voice2_params.json")))
D = 0.7; G = 0.6; PT = 0.85
def sm(v): v = np.array(v, float); return np.convolve(np.pad(v, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
for key, t in T.items():
    role, kind = key.split("|"); P = p[role]
    d = r4_agg.trim_cost(r4_agg.load(ver, role)); tr, te = r4_agg.split(d); rows = [v for v in tr.values() if v["kind"] == kind]; ratio = float(np.nanmedian([v["dur_ratio"] for v in rows]))
    dt = np.clip(np.exp(D * np.log(np.array(t["dur"]))), 0.7, 1.4); gt = np.clip(G * sm(t["gain"]), -3.5, 3.5)
    if INC:
        old_d = np.array((P.get("sdtmpl") if role == "scouting-host" else P["kinds"][kind].get("dtmpl")) or [1.0] * 8); old_g = np.array((P.get("sgtmpl") if role == "scouting-host" else P["kinds"][kind].get("gtmpl")) or [0.0] * 8)
        dt = np.clip(old_d * np.exp(0.5 * np.log(np.array(t["dur"]))), 0.65, 1.6); gt = np.clip(old_g + 0.5 * sm(np.clip(t["gain"], -4, 4)), -4, 4)
    dt = [round(float(x), 3) for x in dt]; gt = [round(float(x), 2) for x in gt]
    if role == "scouting-host":
        P["sdtmpl"] = dt; P["sgtmpl"] = gt; P["speed"] = round(float(np.clip(P["speed"] * ratio ** 0.8, 0.9, 1.5)), 3); print(key, "speed ->", P["speed"], "ratio", round(ratio, 3), "dtmpl", dt, "gtmpl", gt); continue
    kp = P["kinds"][kind]; kp["dtmpl"] = dt; kp["gtmpl"] = gt; kp["sps"] = round(float(kp["sps"] / ratio ** 0.8), 3)
    if INC: kp["tmpl"] = [round(float(x), 2) for x in np.clip(np.array(kp["tmpl"]) - 0.6 * sm(np.clip(t["dpitch"], -4, 4)), -4.5, 4.5)]
    else: kp["tmpl"] = [round(float(x), 2) for x in np.clip(PT * sm(t["tgt"]), -4.5, 4.5)]
    kp["tscale"] = 1.0
    print(key, "sps ->", kp["sps"], "ratio", round(ratio, 3), "dtmpl", dt, "gtmpl", gt, "tmpl", kp["tmpl"])
json.dump(p, open(os.path.join(os.path.dirname(__file__), "voice2_params.json"), "w"), indent=1)
