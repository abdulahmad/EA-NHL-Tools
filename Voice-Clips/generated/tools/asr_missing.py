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
out = {}; keys = sorted(P) if len(sys.argv) < 2 else sys.argv[1:]
for k in keys:
    n = k.replace("/", "_").replace(".PCM", "")
    s, _ = m.transcribe(load(f"out/scouting-host/master/{n}.wav"), beam_size=5, language="en", condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None); hyp = " ".join(t.text.strip() for t in list(s))
    ref = P[k]["text"]; hw = norm(hyp)
    names = [w for w in re.findall(r"(?<![.!?] )(?<!^)\b[A-Z][\w'.-]+", ref)] + [ref.split()[0]]
    miss = []
    for w in dict.fromkeys(names):
        nw = norm(w)
        if nw and not any(difflib.SequenceMatcher(None, nw[0], h).ratio() >= 0.8 for h in hw): miss.append(w)
    out[k] = dict(wer=round(wer(norm(ref), hw), 3), names_not_heard=miss, hyp=hyp)
    print(f"{out[k]['wer']:.3f} {k} {P[k]['player']} {miss}", flush=True)
json.dump(out, open("checks/asr_missing.json" if len(sys.argv) < 2 else "checks/asr_missing_part.json", "w"), indent=1)
w = sorted(v["wer"] for v in out.values()); print("clips", len(w), "mean WER", round(sum(w) / len(w), 3), "median", w[len(w) // 2], "max", w[-1], "; clips with a name not heard:", sum(1 for v in out.values() if v["names_not_heard"]))
