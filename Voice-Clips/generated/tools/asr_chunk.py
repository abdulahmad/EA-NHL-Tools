"""asr_chunk.py: read-back by sentence. The clip is cut at its pauses (>= 0.2 s) into pieces of at most ~8 s, each is transcribed alone (the recogniser drops words or stops early on whole 20 s paragraphs), and the pieces are joined."""
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.signal import resample_poly
from math import gcd
import asr_diff as D
_m = None
def model():
    global _m
    if _m is None:
        from faster_whisper import WhisperModel; _m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("ASR_THREADS", "2")))
    return _m
KW = dict(language="en", beam_size=5, condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None)
def pieces(y, sr=16000, minpause=0.2, maxlen=8.0):
    h = int(0.01 * sr); n = len(y) // h; e = 20 * np.log10(np.sqrt(np.mean(y[:n * h].reshape(n, h) ** 2, axis=1)) + 1e-9); q = e < np.percentile(e, 95) - 26
    cuts = []; i = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * 0.01 >= minpause and i > 0 and j < n: cuts.append((i + j) // 2)
            i = j
        else: i += 1
    segs = []; a = 0
    for c in cuts:
        if (c - a) * 0.01 >= 2.0: segs.append((a, c)); a = c
    segs.append((a, n)); out = []
    for a, b in segs:
        while (b - a) * 0.01 > maxlen + 2: out.append((a, a + int(maxlen * 100))); a += int(maxlen * 100)
        out.append((a, b))
    return [y[a * h: b * h] for a, b in out]
def heard(path):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; g = gcd(sr, 16000); y = resample_poly(x.astype(np.float32), 16000 // g, sr // g).astype(np.float32); hs = []
    for p in pieces(y):
        s, _ = model().transcribe(np.concatenate([np.zeros(4000, np.float32), p, np.zeros(8000, np.float32)]), **KW); hs.append(" ".join(t.text.strip() for t in s))
    return " ".join(hs)
