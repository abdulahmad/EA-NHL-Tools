"""Broad tonal-balance EQ per role: render calibration lines with the EQ off, compare the long-term average spectrum (1/3-octave, 150 Hz - 4.5 kHz,
active frames, level-normalised) with the era's clips of the same role, smooth over an octave, clamp to +-8 dB. The curve is a tonal balance for the
whole voice, not a per-word match. calib_eq.py [n_per_role]"""
import sys, os, csv, json, random, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2, vsummary as S
from scipy.signal import welch
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
FC = 150 * 2 ** (np.arange(0, 15) / 3.0); FC = FC[FC <= 4600]
def ltas(path):
    x, sr = sf.read(path); x = x.astype(np.float64); fr = int(sr * 0.02); n = len(x) // fr
    e = np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1)); m = e > e.max() * 10 ** (-30 / 20)
    seg = x[:n * fr].reshape(n, fr)[m].reshape(-1); f, P = welch(seg, sr, nperseg=1024)
    b = np.array([P[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() for c in FC]); b = 10 * np.log10(b + 1e-18); return b - 10 * np.log10(np.sum(10 ** (b / 10)))
def smooth(db):
    out = np.zeros_like(db)
    for i in range(len(db)): out[i] = np.mean(db[max(0, i - 1): i + 2])
    return out
refdirs = {"rink-announcer": ("reference/rink-announcer-95pc", ("TEA", "FRM", "PEN", "COR")), "highlights-host": ("reference/ron-barr-95pc", ("RNK", "AWA", "HOM", "BAR")), "scouting-host": ("reference/ron-barr-segacd", ("PCM",))}
out = json.load(open("tools/voice2_eq.json")) if os.path.exists("tools/voice2_eq.json") and len(sys.argv) > 2 else {}
for role, (d, kinds) in refdirs.items():
    if len(sys.argv) > 2 and role not in sys.argv[2:]: continue
    ref = [ltas(p) for p in sorted(glob.glob(d + "/*.wav")) if S.kind_of(os.path.basename(p)) in kinds]
    R = np.median(ref, axis=0)
    rows = [r for r in csv.DictReader(open("port/mods/voice-clips/clips.csv", newline="", encoding="utf-8")) if r["role"] == role]
    seen = {}; [seen.setdefault(r["game file"], r) for r in rows]; rows = list(seen.values()); random.seed(3); random.shuffle(rows)
    rows = [r for r in rows if r["kind"] == "player"][:N] if role == "scouting-host" else rows[:N]
    mine = []
    for r in rows:
        m, g = voice2.render(role, r["text said"], r["kind"], r["clip"], eq=False); p = "/tmp/_cal.wav"; voice2.write16(p, g, voice2.RATE[role]); mine.append(ltas(p))
    M = np.median(mine, axis=0); diff = smooth(R - M); diff = np.clip(diff, -8, 8)
    diff[FC < 220] *= 0.5                                       # leave the lows alone
    out[role] = {"f": [round(float(f), 1) for f in FC], "db": [round(float(v), 2) for v in diff]}
    print(role, "orig n=%d mine n=%d" % (len(ref), len(mine))); print("  f :", " ".join(f"{f:5.0f}" for f in FC)); print("  orig-mine dB:", " ".join(f"{v:5.1f}" for v in diff))
json.dump(out, open("tools/voice2_eq.json", "w"), indent=1)
