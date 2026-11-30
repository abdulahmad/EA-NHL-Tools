"""Measure a speech clip: pitch (Praat), speaking rate, pauses, loudness, spectral tilt/brightness, bandwidth, lead/tail silence.
The same measurement is run on the retail reference clips (read-only style reference, never shipped) and on our generated clips."""
import sys, os, json, numpy as np, soundfile as sf
import parselmouth
from scipy.signal import welch, resample_poly
from math import gcd
def frames_db(x, sr, ms=10):
    fr = int(sr * ms / 1000); n = len(x) // fr
    return 20 * np.log10(np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1)) + 1e-9), fr
def pitch(x, sr):
    p = parselmouth.Sound(x, sr).to_pitch_ac(time_step=0.01, pitch_floor=70, pitch_ceiling=400, voicing_threshold=0.5, silence_threshold=0.05)
    f = p.selected_array["frequency"]; return f
def measure(path):
    x, sr = sf.read(path); x = x.astype(np.float64)
    if x.ndim > 1: x = x[:, 0]
    e, fr = frames_db(x, sr, 10)
    peak = float(np.max(np.abs(x))); p95 = np.percentile(e, 95); floor = np.percentile(e, 5)
    act = e > e.max() - 35
    # active region = first..last frame within 30 dB of the loudest (speech), and its internal pauses
    thr = max(floor + 6, p95 - 30)
    s = np.where(e > thr)[0]
    lead = s[0] * 0.01 if len(s) else 0; tail = (len(e) - 1 - s[-1]) * 0.01 if len(s) else 0
    span = (s[-1] - s[0] + 1) * 0.01 if len(s) else 0
    quiet = (e <= thr)
    pauses = []; i = s[0] if len(s) else 0; end = s[-1] if len(s) else -1
    while i <= end:
        if quiet[i]:
            j = i
            while j <= end and quiet[j]: j += 1
            pauses.append((j - i) * 0.01); i = j
        else: i += 1
    pa = np.array([q for q in pauses if q >= 0.10])
    # pitch
    f = pitch(x, sr); fv = f[f > 0]
    # pitch only where the clip is loud enough (avoid the hiss)
    ne = min(len(f), len(e)); keep = (f[:ne] > 0) & (e[:ne] > p95 - 25); fv = f[:ne][keep] if keep.sum() > 3 else fv
    st = 12 * np.log2(fv / 100) if len(fv) else np.array([0.0])
    # spectrum of the active frames
    seg = x[:len(e) * fr].reshape(len(e), fr)[act]
    fx, P = welch(seg.reshape(-1), sr, nperseg=1024); Pd = 10 * np.log10(P + 1e-18)
    m = (fx >= 200) & (fx <= 3500); tilt = float(np.polyfit(np.log2(fx[m]), Pd[m], 1)[0])
    c = np.cumsum(P) / np.sum(P); r95 = fx[np.searchsorted(c, .95)]; r99 = fx[np.searchsorted(c, .99)]
    cen = float(np.sum(fx * P) / np.sum(P)); hi = float(np.sum(P[fx > 2000]) / np.sum(P))
    return dict(dur=len(x) / sr, sr=sr, peak_db=20 * np.log10(peak + 1e-9), rms_db=float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)), noise_db=float(floor),
                lead=lead, tail=tail, span=span, n_pauses=int(len(pa)), pause_med=float(np.median(pa)) if len(pa) else 0.0, pause_p90=float(np.percentile(pa, 90)) if len(pa) else 0.0,
                pause_total=float(pa.sum()) if len(pa) else 0.0, pauses=[round(float(q), 2) for q in pa],
                f0_med=float(np.median(fv)) if len(fv) else 0, f0_p10=float(np.percentile(fv, 10)) if len(fv) else 0, f0_p90=float(np.percentile(fv, 90)) if len(fv) else 0,
                f0_range_st=float(np.percentile(st, 90) - np.percentile(st, 10)), f0_sd_st=float(np.std(st)), f0_end=float(np.median(fv[-5:])) if len(fv) else 0,
                voiced=float(keep.sum() / max(1, (e > p95 - 25).sum())), tilt=tilt, centroid=cen, hi2k=hi, roll95=float(r95), roll99=float(r99))
_m = None
def whisper_words(path):
    global _m
    if _m is None:
        from faster_whisper import WhisperModel
        _m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=2)
    x, sr = sf.read(path); x = x.astype(np.float32)
    if x.ndim > 1: x = x[:, 0]
    g = gcd(sr, 16000); x = resample_poly(x, 16000 // g, sr // g).astype(np.float32)
    x = np.concatenate([np.zeros(4000, np.float32), x, np.zeros(8000, np.float32)])
    segs, _ = _m.transcribe(x, beam_size=5, language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False, temperature=0,
                            no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None)
    W = [(w.word.strip(), round(w.start - 0.25, 3), round(w.end - 0.25, 3)) for s in segs for w in s.words]
    return W
def full(path):
    r = measure(path)
    try: W = whisper_words(path)
    except Exception as ex: W = []
    r["words"] = W; r["text"] = " ".join(w[0] for w in W); n = len(W)
    if n >= 2:
        t = max(0.05, r["span"]); r["n_words"] = n; r["wps"] = n / t   # words a second over the spoken span (pauses included)
        gaps = np.array([max(0, W[i + 1][1] - W[i][2]) for i in range(n - 1)])
        art = t - float(gaps[gaps >= 0.15].sum()); r["art_wps"] = n / max(0.05, art)       # articulation rate: pauses of 150 ms or more taken out
        r["gap_med"] = float(np.median(gaps)); r["gaps"] = [round(float(g), 3) for g in gaps]
    else:
        r["n_words"] = n; r["wps"] = 0; r["art_wps"] = 0; r["gap_med"] = 0; r["gaps"] = []
    return r
def run(args):
    key, path = args
    try: return key, full(path)
    except Exception as ex: return key, {"error": str(ex)}
if __name__ == "__main__":
    # vmetrics.py out.json label=glob-or-dir ...
    import glob; from multiprocessing import Pool
    out = sys.argv[1]; items = []
    for a in sys.argv[2:]:
        lab, pat = a.split("=", 1)
        for p in sorted(glob.glob(pat)): items.append((f"{lab}|{os.path.basename(p)}", p))
    res = json.load(open(out)) if os.path.exists(out) else {}
    items = [i for i in items if i[0] not in res]
    with Pool(int(os.environ.get("JOBS", "4"))) as pool:
        for i, (k, r) in enumerate(pool.imap_unordered(run, items)):
            res[k] = r
            if i % 25 == 0: print(i, len(items), flush=True); json.dump(res, open(out, "w"))
    json.dump(res, open(out, "w"))
