"""Opens up squashed gaps between words in a short clip: finds the word boundaries (speech recogniser word timings), and where two
words run together (gap under min_gap), inserts silence at the quietest point near the boundary so the gap is about `target`."""
import numpy as np
from scipy.signal import resample_poly
def word_times(a, sr):
    from asr import model
    x = resample_poly(np.asarray(a, np.float64), 2, 3).astype(np.float32) if sr == 24000 else np.asarray(a, np.float32)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.5
    pad = 4000; x = np.concatenate([np.zeros(pad, np.float32), x, np.zeros(8000, np.float32)])
    segs, _ = model().transcribe(x, beam_size=5, language="en", word_timestamps=True, vad_filter=False, temperature=0.0, condition_on_previous_text=False)
    return [(w.start - pad / 16000, w.end - pad / 16000, w.word) for s in segs for w in s.words]
import re
def _n(w): return re.sub(r"[^a-z0-9]", "", w.lower())
def widen(a, sr, text=None, min_gap=0.06, target=0.10, search=0.04):
    ws = word_times(a, sr)
    if text is not None:
        want = [_n(w) for w in text.split() if _n(w)]; got = [_n(w[2]) for w in ws if _n(w[2])]
        if len(want) != len(got) or sum(x[:3] == y[:3] for x, y in zip(want, got)) < len(want) - 1: return a, [("skipped: timings unsure", " ".join(got))]
    out = a.copy(); shift = 0; info = []
    fr = int(0.005 * sr); e = np.array([np.sqrt(np.mean(a[i:i + fr] ** 2)) for i in range(0, len(a) - fr, fr)])
    for (s0, e0, w0), (s1, e1, w1) in zip(ws, ws[1:]):
        b = (e0 + s1) / 2; gap = s1 - e0
        lo, hi = max(0, int((b - search) * sr / fr)), min(len(e) - 1, int((b + search) * sr / fr))
        if hi <= lo: continue
        # measured gap: frames quieter than -35 dB of the clip peak around the boundary
        quiet = e[lo:hi + 1] < e.max() * 10 ** (-35 / 20); qgap = quiet.sum() * fr / sr
        if qgap >= min_gap: continue
        k = (lo + int(np.argmin(e[lo:hi + 1]))) * fr + fr // 2; add = int((target - qgap) * sr)
        pos = k + shift; f = int(0.004 * sr)
        seg_l, seg_r = out[:pos].copy(), out[pos:].copy()
        seg_l[-f:] *= np.linspace(1, 0, f); seg_r[:f] *= np.linspace(0, 1, f)
        out = np.concatenate([seg_l, np.zeros(add), seg_r]); shift += add; info.append((w0.strip(), w1.strip(), round(qgap, 3), round(add / sr, 3)))
    return out, info
