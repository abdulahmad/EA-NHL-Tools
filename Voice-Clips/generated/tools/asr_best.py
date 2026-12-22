"""Best-of-three read-back (the recogniser stops early on some clips): returns the transcript closest to the intended text."""
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from scipy.signal import resample_poly
from math import gcd
import asr_diff as D
_m = None
CONF = [dict(beam_size=5, condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None),
        dict(beam_size=1, condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None, vad_filter=False),
        dict(beam_size=5, condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None, initial_prompt="Hockey scouting report. Names of players, teams and leagues.")]
def best(path, text, stop=0.0):
    global _m
    if _m is None:
        from faster_whisper import WhisperModel; _m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("ASR_THREADS", "4")))
    x, sr = sf.read(path); x = x.astype(np.float32); g = gcd(sr, 16000); x = resample_poly(x, 16000 // g, sr // g).astype(np.float32)
    outs = []
    for pad in (0, 1):
        xx = np.concatenate([np.zeros(4000, np.float32), x, np.zeros(8000 if not pad else 16000, np.float32)])
        for c in CONF:
            s, _ = _m.transcribe(xx, language="en", **c); h = " ".join(t.text.strip() for t in s); d, w = D.diff(text, h.replace("%", " percent ")); outs.append((w, h, d))
            if w <= stop: return min(outs, key=lambda o: o[0])
    return min(outs, key=lambda o: o[0])
