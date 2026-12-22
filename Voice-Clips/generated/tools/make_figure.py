"""Summary image: original (retail, reference only) vs before (current clips) vs after (tuned), per role: pitch, rate, pause, brightness."""
import sys, os, json, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import vsummary as S
R = "/workspace/voice-review"
ref = json.load(open(f"{R}/metrics/before_core.json"))
for k, v in ref.items(): v.setdefault("kind", S.kind_of(k.split("|")[1]))
AFTER = {"rink-announcer": json.load(open(f"{R}/work/t2_rink-announcer/metrics.json")), "highlights-host": json.load(open(f"{R}/work/t2_highlights-host/metrics.json")),
         "scouting-host": json.load(open(f"{R}/work/t2_scouting-host/metrics.json"))}
ROLES = [("rink-announcer", "Rink announcer", "orig_rink", "cur_rink", ("TEA", "FRM", "PEN", "COR")), ("highlights-host", "Highlights host", "orig_hl", "cur_hl", ("AWA", "HOM", "RNK")),
         ("scouting-host", "Scouting host", "orig_scout", "cur_scout", ("PCM",))]
def pop(role, lab, kinds, which):
    if which == "after":
        rows = [dict(v, kind=("PCM" if role == "scouting-host" else v["kind"])) for v in AFTER[role].values()]
    else:
        rows = [v for k, v in ref.items() if k.startswith(lab + "|") and "error" not in v]
        if role == "scouting-host": rows = [dict(v, kind="PCM") for v in rows if v["dur"] > 10]
    return {kd: [v for v in rows if v["kind"] == kd] for kd in kinds}
def med(rows, key, pos=False):
    x = [r[key] for r in rows if key in r and np.isfinite(r[key]) and (r[key] > 0 or not pos)]; return float(np.median(x)) if x else np.nan
def metric(role, groups, name):
    per = []
    for kd, rows in groups.items():
        if not rows: continue
        if name == "pitch": per.append(med(rows, "f0c_med", True))
        elif name == "rate": per.append(med(rows, "sps"))
        elif name == "pause":
            if role == "scouting-host": per.append(float(np.median(np.concatenate([r["pauses"] for r in rows if r["pauses"]]))))
            else: per.append(med(rows, "tail"))
        elif name == "bright": per.append(med(rows, "centroid"))
    return float(np.mean(per))
ROWS = [("pitch", "Pitch, median (Hz)", "{:.0f}"), ("rate", "Speaking rate (syllables/s)", "{:.1f}"), ("pause", None, "{:.2f}"), ("bright", "Brightness (centroid, Hz)", "{:.0f}")]
COL = {"Original": "#1b1b1b", "Before": "#E69F00", "After": "#0072B2"}; HATCH = {"Original": "", "Before": "//", "After": ""}
fig, axs = plt.subplots(4, 3, figsize=(10, 8.6), dpi=100); fig.patch.set_facecolor("white")
data = {}
for ci, (role, title, lab, curlab, kinds) in enumerate(ROLES):
    G = {"Original": pop(role, lab, kinds, "orig"), "Before": pop(role, curlab, kinds, "before"), "After": pop(role, None, kinds, "after")}
    kk = [k for k in kinds if all(len(G[g][k]) > 0 for g in G)]
    for g in G: G[g] = {k: G[g][k] for k in kk}
    for ri, (key, label, fmt) in enumerate(ROWS):
        ax = axs[ri, ci]; vals = [metric(role, G[g], key) for g in G]; print(role, key, vals, {g: {k: len(x) for k, x in G[g].items()} for g in G}) if not all(np.isfinite(vals)) else None; data[(role, key)] = dict(zip(G, vals))
        b = ax.bar(list(G), vals, color=[COL[g] for g in G], hatch=None, edgecolor="black", linewidth=1.5, width=0.7)
        for rect, g in zip(b, G): rect.set_hatch(HATCH[g])
        for rect, v in zip(b, vals): ax.text(rect.get_x() + rect.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(vals) * 1.25); ax.tick_params(axis="x", labelsize=10); ax.tick_params(axis="y", labelsize=9); ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.3)
        if ri == 0: ax.set_title(title, fontsize=14, fontweight="bold")
        if key == "pause": ax.set_ylabel("Pause (s)", fontsize=10); ax.set_xlabel("between sentences (median)" if role == "scouting-host" else "silence at the clip's end", fontsize=9)
        elif ci == 0: ax.set_ylabel(label, fontsize=10)
        if ci > 0 and key != "pause": ax.set_ylabel("")
fig.suptitle("Original retail clips vs our current clips vs tuned (measured)", fontsize=14, fontweight="bold", y=0.995)
fig.text(0.5, 0.022, "Black = original (reference only, not distributed)   Orange hatched = before (current)   Blue = after (tuned)", ha="center", fontsize=9.5, fontweight="bold")
fig.text(0.5, 0.004, "Medians; rink and highlights averaged over clip kinds. Rink 'before' pitch is inflated by the arena reverb (tracker bias).", ha="center", fontsize=8.5)
plt.tight_layout(rect=(0, 0.05, 1, 0.97)); plt.savefig(f"{R}/voice_gap_summary.png", dpi=100)
json.dump({f"{k[0]}|{k[1]}": v for k, v in data.items()}, open(f"{R}/metrics/figure_values.json", "w"), indent=1)
for k, v in data.items(): print(k, {g: round(x, 2) for g, x in v.items()})
