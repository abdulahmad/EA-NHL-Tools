"""ASR word-error check on a random sample of rendered scouting paragraphs (master WAVs)."""
import json, random, re, sys, wave, numpy as np
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
P = json.load(open("data/paragraphs.json")); random.seed(7)
keys = random.sample(sorted(P), int(sys.argv[1]) if len(sys.argv) > 1 else 30)
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
def load(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return resample_poly(x, 160, 441).astype(np.float32)
def norm(s): return re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("'", "")).split()
def wer(r, h):
    d = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, b in enumerate(h, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a != b))
    return d[-1] / max(1, len(r))
tot = []; out = []
for k in keys:
    n = k.replace("/", "_").replace(".PCM", "")
    hyp = " ".join(s.text for s in m.transcribe(load(f"out/scouting-host/master/{n}.wav"), beam_size=5, language="en")[0])
    w = wer(norm(P[k]["text"]), norm(hyp)); tot.append(w); out.append(dict(clip=k, wer=round(w, 3), hyp=hyp))
    print(f"{w:.3f} {k}", flush=True)
json.dump(out, open("checks/asr_paras.json", "w"), indent=1)
print("mean WER", round(sum(tot) / len(tot), 3), "median", sorted(tot)[len(tot) // 2])
