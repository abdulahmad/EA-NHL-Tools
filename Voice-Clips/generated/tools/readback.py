"""ASR read-back of finished clips (game + master files), with and without a hockey-context prompt."""
import sys, wave, re, numpy as np
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
from math import gcd
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
def load(p):
    w = wave.open(p); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    g = gcd(16000, sr); return np.pad(resample_poly(x, 16000 // g, sr // g).astype(np.float32), (4000, 4000))
PROMPT = "Hockey arena. Teams: Czechia, Slovakia, Canada, Finland. SAP Center, San Jose Sharks."
def heard(p, prompt=None):
    return " ".join(s.text.strip() for s in m.transcribe(load(p), beam_size=5, language="en", initial_prompt=prompt, temperature=0)[0])
if __name__ == "__main__":
    for p in sys.argv[1:]: print(p.split("out/")[-1], "|", heard(p), "|", heard(p, PROMPT))
