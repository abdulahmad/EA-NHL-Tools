"""Round-2 style features per clip (timbre: MFCC / LTAS / formants / HNR; dynamics; contour shape; final-run share; decay), plus distances to a set of original clips.
The originals are used for measurement only (never as training data, never shipped)."""
import sys, os, glob, json, numpy as np, soundfile as sf, parselmouth
from parselmouth.praat import call
sys.path.insert(0, os.path.dirname(__file__)); import vmetrics
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _mel(f): return 2595 * np.log10(1 + f / 700)
def _imel(m): return 700 * (10 ** (m / 2595) - 1)
def mfcc_frames(x, sr, n_mfcc=13, nfilt=24, fmax=5000):
    n = int(0.025 * sr); h = int(0.010 * sr); nfft = 1024; fmax = min(fmax, sr / 2 - 100)
    w = np.hanning(n); xs = np.append(x[0], x[1:] - 0.97 * x[:-1]); fr = np.array([xs[i:i + n] * w for i in range(0, len(xs) - n, h)])
    P = np.abs(np.fft.rfft(fr, nfft)) ** 2; mp = np.linspace(_mel(100), _mel(fmax), nfilt + 2); fb = np.floor((nfft + 1) * _imel(mp) / sr).astype(int)
    F = np.zeros((nfilt, nfft // 2 + 1))
    for i in range(nfilt):
        a, b, c = fb[i], fb[i + 1], fb[i + 2]
        if b > a: F[i, a:b] = (np.arange(a, b) - a) / (b - a)
        if c > b: F[i, b:c] = (c - np.arange(b, c)) / (c - b)
    L = np.log(P @ F.T + 1e-10); k = np.arange(nfilt)
    D = np.cos(np.pi / nfilt * (k[None, :] + .5) * np.arange(n_mfcc)[:, None]); return L @ D.T
BANDS = 100 * 2 ** (np.arange(0, 17) / 3)   # 100 Hz .. ~4 kHz, third octaves
def feat(path):
    x, sr = sf.read(path); x = x.astype(np.float64); x = x if x.ndim == 1 else x[:, 0]
    e, fr = vmetrics.frames_db(x, sr, 10); f = vmetrics.pitch(x, sr); n = min(len(e), len(f)); e = e[:n]; f = f[:n]
    loud = e > e.max() - 25; voiced = (f > 0) & loud
    M = mfcc_frames(x, sr); m = min(len(M), n); sel = voiced[:m]
    if sel.sum() < 5: return None
    mf = M[:m][sel]
    seg = x[:n * fr].reshape(n, fr)[e > e.max() - 25]
    S = np.abs(np.fft.rfft(seg * np.hanning(fr), 2048)) ** 2
    fq = np.fft.rfftfreq(2048, 1 / sr); P = S.mean(0); lt = []
    for a, b in zip(BANDS[:-1], BANDS[1:]):
        mk = (fq >= a) & (fq < b); lt.append(10 * np.log10(P[mk].mean() + 1e-18))
    lt = np.array(lt); lt -= lt.mean()
    snd = parselmouth.Sound(x, sr)
    try:
        fm = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=5000, window_length=0.03)
        ts = np.arange(n) * 0.01 + 0.005; F = np.array([[fm.get_value_at_time(k, t) for k in (1, 2, 3)] for t in ts[voiced]]); F = F[np.isfinite(F).all(1)]; forms = np.median(F, 0)
    except Exception: forms = np.array([np.nan] * 3)
    try:
        h = snd.to_harmonicity_cc(time_step=0.01, minimum_pitch=75); H = np.array([h.get_value(t) for t in (np.arange(n) * 0.01 + 0.005)]); hnr = float(np.nanmedian(H[voiced & (H > -100)]))
    except Exception: hnr = np.nan
    ev = e[loud]; pk = 20 * np.log10(np.max(np.abs(x)) + 1e-9); rms = float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9))
    # contour: voiced loud frames, normalised time, 8 bins, semitones relative to the median
    idx = np.where(voiced)[0]; st = 12 * np.log2(f[idx] / np.median(f[idx])); t = (idx - idx[0]) / max(1, idx[-1] - idx[0])
    nb = 8; cur = np.array([np.median(st[(t >= i / nb) & (t <= (i + 1) / nb)]) if ((t >= i / nb) & (t <= (i + 1) / nb)).any() else np.nan for i in range(nb)])
    ok = np.isfinite(cur); cur = np.interp(np.arange(nb), np.where(ok)[0], cur[ok]) if ok.sum() >= 2 else np.zeros(nb)
    runs = []; s = idx[0]; p = idx[0]
    for i in idx[1:]:
        if i - p > 3: runs.append((s, p)); s = i
        p = i
    runs.append((s, p)); lr = (runs[-1][1] - runs[-1][0] + 1) / max(1, sum(b - a + 1 for a, b in runs))
    last = np.where(loud)[0][-1]; k = min(len(e) - 1, last + 10); decay = float(e[last] - e[k])
    return dict(mfcc=mf.mean(0)[1:].tolist(), mfcc_sd=mf.std(0)[1:].tolist(), ltas=lt.tolist(), formants=forms.tolist(), hnr=hnr, crest=float(pk - rms), dyn=float(np.percentile(ev, 90) - np.percentile(ev, 10)),
                contour=cur.tolist(), peakpos=float(np.argmax(cur) / (nb - 1)), lastrun=float(lr), decay=decay, noise=float(np.percentile(e, 5)), rms=rms, peak=float(pk), dur=len(x) / sr)
def avg(fs, key): return np.nanmean([f[key] for f in fs], 0)
def dists(fs, ref):
    """distance of the clip-set fs to the original-set ref"""
    d = {}
    d["mfcc"] = float(np.linalg.norm(avg(fs, "mfcc")[:12] - avg(ref, "mfcc")[:12]))
    d["ltas_db"] = float(np.sqrt(np.mean((avg(fs, "ltas") - avg(ref, "ltas")) ** 2)))
    d["formant_hz"] = [float(v) for v in (avg(fs, "formants") - avg(ref, "formants"))]
    for k in ("hnr", "crest", "dyn", "decay", "noise", "lastrun", "peakpos", "rms"): d[k] = float(avg(fs, k) - avg(ref, k))
    d["contour_mae_st"] = float(np.mean(np.abs(avg(fs, "contour") - avg(ref, "contour"))))
    return d
def load_set(files, cache=None):
    out = []
    for p in files:
        try:
            r = feat(p)
        except Exception as ex: r = None
        if r: out.append(r)
    return out
REFS = {"rink-announcer": [f"{BASE}/reference/rink-announcer-95pc/*_{k}.wav" for k in ("TEA", "FRM", "PEN", "COR")], "highlights-host": [f"{BASE}/reference/ron-barr-95pc/*_{k}.wav" for k in ("AWA", "HOM", "RNK")],
        "scouting-host": [f"{BASE}/reference/ron-barr-segacd/*_PCM.wav"]}
def ref_files(role, kind=None):
    pats = [p for p in REFS[role] if kind is None or p.endswith(f"_{kind}.wav")]; fs = sorted(sum((glob.glob(p) for p in pats), []))
    if role == "scouting-host": fs = [f for f in fs if sf.info(f).duration > 10]
    return fs
if __name__ == "__main__":
    out = {}
    for role in REFS:
        for kind in ([None] + (["TEA", "FRM", "PEN", "COR"] if role == "rink-announcer" else ["AWA", "HOM", "RNK"] if role == "highlights-host" else [])):
            out[f"{role}|{kind}"] = load_set(ref_files(role, kind)); print(role, kind, len(out[f"{role}|{kind}"]), flush=True)
    json.dump(out, open("/workspace/voice-review/metrics/r2_orig_feats.json", "w"))
