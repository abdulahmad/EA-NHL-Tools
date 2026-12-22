"""Round-4 alignment figure: pitch contours of the original (measurement reference) vs round 3 vs round 4 for the SAME words, one panel per phrase. -> /workspace/voice-review/voice_match_r4.png (<=1000 px wide)"""
import sys, os, json, numpy as np, soundfile as sf, parselmouth
sys.path.insert(0, os.path.dirname(__file__))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import make_review_r4 as M
R = "/workspace/voice-review"; J = json.load(open(f"{R}/metrics/r4_matched_phrases.json"))
COLS = [("rink-announcer", "Rink"), ("highlights-host", "Highlights"), ("scouting-host", "Scouting")]
def contour(path, fl=70, ce=450):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; p = parselmouth.Sound(x, sr).to_pitch_ac(time_step=0.01, pitch_floor=fl, pitch_ceiling=ce, voicing_threshold=0.5); f = p.selected_array["frequency"]; t = p.xs(); f = np.where(f > 0, f, np.nan)
    v = np.where(~np.isnan(f))[0]; return (t - t[v[0]], f) if len(v) else (t, f)
fig, ax = plt.subplots(4, 3, figsize=(10, 12.6), dpi=100)
for c, (role, lab) in enumerate(COLS):
    for r, i in enumerate(M.IDS[role]):
        a = ax[r, c]; d = f"{R}/samples_r4/{role}"; row = J[f"{role}|{i}"]
        for ver, col, ls, lw in (("orig", "#1b1b1b", "-", 4.0), ("R3", "#E69F00", "--", 2.6), ("R4", "#0072B2", "-", 2.6)):
            t, f = contour(f"{d}/{i}__{ver}.wav"); a.plot(t, f, color=col, ls=ls, lw=lw, label={"orig": "Original", "R3": "Round 3", "R4": "Round 4"}[ver])
        a.set_yscale("log"); a.set_yticks([80, 120, 180, 270]); a.set_yticklabels(["80", "120", "180", "270"]); a.minorticks_off(); a.set_ylim(70, 330); a.tick_params(labelsize=11); a.grid(alpha=.3)
        txt = row["text"]; txt = txt if len(txt) <= 30 else txt[:28].rsplit(" ", 1)[0] + " ..."
        a.set_title(f"\u201c{txt}\u201d", fontsize=11.5, fontweight="bold"); a.text(0.5, 0.04, "pitch err  R3 %.1f \u2192 R4 %.1f st" % (row["R3"]["f0"], row["R4"]["f0"]), transform=a.transAxes, ha="center", fontsize=10.5, bbox=dict(fc="white", ec="none", alpha=.85))
        if r == 0: a.annotate(lab, (0.5, 1.28), xycoords="axes fraction", ha="center", fontsize=17, fontweight="bold")
        if r == 3: a.set_xlabel("seconds from first voiced sound", fontsize=11)
        if c == 0: a.set_ylabel("pitch (Hz)", fontsize=12)
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, fontsize=14, frameon=False)
fig.suptitle("Same words, original vs round 3 vs round 4", fontsize=17, fontweight="bold", y=0.995); fig.tight_layout(rect=(0, 0.04, 1, 0.97), h_pad=1.6)
fig.savefig(f"{R}/voice_match_r4.png"); print("ok")
