"""Summary image round 3: original (reference only) vs round 1, 2 and 3, per role: pitch, rate, pause, brightness, and the distance to the originals' style (timbre, pitch contour)."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import vsummary as S, r2_eval
R = "/workspace/voice-review"
ref = json.load(open(f"{R}/metrics/before_core.json"))
for k, v in ref.items(): v["kind"] = S.kind_of(k.split("|")[1])
J = lambda p: json.load(open(p))
ROLES = [("rink-announcer", "Rink announcer", "orig_rink", ("TEA", "FRM", "PEN", "COR")), ("highlights-host", "Highlights host", "orig_hl", ("AWA", "HOM", "RNK")), ("scouting-host", "Scouting host", "orig_scout", ("PCM",))]
def rows_of(role, which, lab):
    if which == "orig":
        rr = [v for k, v in ref.items() if k.startswith(lab + "|") and "error" not in v]
        return [dict(v, kind="PCM") for v in rr if v["dur"] > 10] if role == "scouting-host" else rr
    d = J(f"{R}/r1/t2_{role}/metrics.json") if which == "r1" else J(f"{R}/work/{which}_{role}/metrics.json")
    return [dict(v, kind="PCM") for v in d.values()] if role == "scouting-host" else list(d.values())
def med(rows, key, pos=False):
    x = [r[key] for r in rows if key in r and np.isfinite(r[key]) and (r[key] > 0 or not pos)]; return float(np.median(x)) if x else np.nan
def metric(role, rows, kinds, name):
    per = []
    for kd in kinds:
        rr = [r for r in rows if r["kind"] == kd]
        if not rr: continue
        if name == "pitch": per.append(med(rr, "f0c_med", True))
        elif name == "rate": per.append(med(rr, "sps"))
        elif name == "pause": per.append(float(np.median(np.concatenate([r["pauses"] for r in rr if r["pauses"]]))) if role == "scouting-host" else med(rr, "tail"))
        elif name == "bright": per.append(med(rr, "centroid"))
    return float(np.mean(per))
COL = {"Orig": "#1b1b1b", "R1": "#E69F00", "R2": "#56B4E9", "R3": "#0072B2"}; HATCH = {"Orig": "", "R1": "//", "R2": "xx", "R3": ""}
ROWSPEC = [("pitch", "Pitch, median (Hz)", "{:.0f}"), ("rate", "Rate (syllables/s)", "{:.1f}"), ("pause", "Pause (s)", "{:.2f}"), ("bright", "Brightness (Hz)", "{:.0f}"), ("mfcc", "Timbre distance\n(lower = closer)", "{:.1f}"), ("contour", "Pitch-contour error\n(semitones, lower = closer)", "{:.2f}")]
fig, axs = plt.subplots(6, 3, figsize=(10, 12.5), dpi=100); data = {}
for ci, (role, title, lab, kinds) in enumerate(ROLES):
    G = {"Orig": rows_of(role, "orig", lab), "R1": rows_of(role, "r1", lab), "R2": rows_of(role, "r2", lab), "R3": rows_of(role, "r3", lab)}
    ev = {"R1": r2_eval.evaluate(role, f"{R}/work/t2_{role}", False)["all"], "R2": r2_eval.evaluate(role, f"{R}/work/r2_{role}", False)["all"], "R3": r2_eval.evaluate(role, f"{R}/work/r3_{role}", False)["all"]}
    for ri, (key, label, fmt) in enumerate(ROWSPEC):
        ax = axs[ri, ci]
        if key in ("mfcc", "contour"):
            names = ["R1", "R2", "R3"]; vals = [ev[n]["mfcc" if key == "mfcc" else "contour_mae_st"] for n in names]
        else:
            names = list(G); vals = [metric(role, G[n], kinds, key) for n in names]
        data[f"{role}|{key}"] = dict(zip(names, vals))
        b = ax.bar(names, vals, color=[COL[n] for n in names], edgecolor="black", linewidth=1.5, width=0.75)
        for rect, n in zip(b, names): rect.set_hatch(HATCH[n])
        for rect, v in zip(b, vals): ax.text(rect.get_x() + rect.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=12, fontweight="bold")
        ax.set_ylim(0, max(vals) * 1.28); ax.tick_params(axis="x", labelsize=12); ax.tick_params(axis="y", labelsize=10); ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.3)
        if ri == 0: ax.set_title(title, fontsize=15, fontweight="bold")
        if ci == 0: ax.set_ylabel(label, fontsize=11)
        if key == "pause": ax.set_xlabel("between sentences (median)" if role == "scouting-host" else "silence at the clip's end", fontsize=10)
fig.suptitle("Original vs round 1, 2 and 3 (measured)", fontsize=16, fontweight="bold", y=0.995)
fig.text(0.5, 0.020, "Black = original (reference only)   Orange // = R1   Light blue xx = R2   Dark blue = R3", ha="center", fontsize=11, fontweight="bold")
fig.text(0.5, 0.004, "Medians; rink and highlights averaged over clip kinds. Timbre = MFCC distance to the original style average (stock voices only; no cloning).", ha="center", fontsize=10)
plt.tight_layout(rect=(0, 0.045, 1, 0.97)); plt.savefig(f"{R}/voice_gap_summary_r3.png", dpi=100); json.dump(data, open(f"{R}/metrics/figure_values_r3.json", "w"), indent=1)
for k, v in data.items(): print(k, {a: round(b, 2) for a, b in v.items()})
