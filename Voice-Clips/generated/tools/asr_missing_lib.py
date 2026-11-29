"""Speech-recognition read-back of every new scouting clip (master WAV): word error rate, and which capitalised words (names, places, clubs) were not heard."""
import json, re, sys, os, wave, difflib, unicodedata, numpy as np
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
P = json.load(open("data/paragraphs_missing_final.json"))
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6)
def load(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return np.concatenate([np.zeros(4000, np.float32), resample_poly(x, 160, 441).astype(np.float32), np.zeros(8000, np.float32)])
A = lambda s: unicodedata.normalize("NFKD", s.replace("ø", "o")).encode("ascii", "ignore").decode()
def norm(s): return re.sub(r"[^a-z0-9 ]", " ", A(s).lower().replace("'", "")).split()
def wer(r, h):
    d = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, b in enumerate(h, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a != b))
    return d[-1] / max(1, len(r))

def read(k, **kw):
    n = k.replace('/', '_').replace('.PCM', '')
    s, _ = m.transcribe(load(f'out/scouting-host/master/{n}.wav'), beam_size=5, language='en', **kw)
    return ' '.join(t.text.strip() for t in list(s))
def names_missing(ref, hyp):
    hw = norm(hyp); miss = []
    for w in dict.fromkeys([w for w in re.findall(r"(?<![.!?] )(?<!^)\b[A-Z][\w'.-]+", ref)] + [ref.split()[0]]):
        nw = norm(w)
        if nw and not any(difflib.SequenceMatcher(None, nw[0], h).ratio() >= 0.8 for h in hw): miss.append(w)
    return miss
