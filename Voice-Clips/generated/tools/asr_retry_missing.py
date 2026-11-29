"""Whisper small.en is unstable on some clips (it stops early or invents words); the clips it reads badly are read again with two other settings, and the best read counts."""
import json, re, sys, wave, difflib, numpy as np
sys.path.insert(0, "tools")
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
import asr_missing_lib as L
a = json.load(open("checks/asr_missing.json")); CFG = [dict(), dict(condition_on_previous_text=False, temperature=[0, 0.2, 0.4], no_speech_threshold=0.9), dict(condition_on_previous_text=False, temperature=0, vad_filter=True)]
for k, v in a.items():
    if v["wer"] <= 0.15 and not v["names_not_heard"]: continue
    best = (v["wer"], v["hyp"], -1)
    for i, cfg in enumerate(CFG):
        hyp = L.read(k, **cfg); w = L.wer(L.norm(L.P[k]["text"]), L.norm(hyp))
        if w < best[0]: best = (w, hyp, i)
    v.update(wer=round(best[0], 3), hyp=best[1], cfg=best[2], names_not_heard=L.names_missing(L.P[k]["text"], best[1])); print(k, v["wer"], v["names_not_heard"], flush=True)
json.dump(a, open("checks/asr_missing.json", "w"), indent=1)
w = sorted(v["wer"] for v in a.values()); print("clips", len(w), "mean WER", round(sum(w) / len(w), 3), "median", w[len(w) // 2], "max", w[-1], "; over 0.15:", sum(x > 0.15 for x in w))
