"""Whisper transcripts of the reference clips (measurement only): short rink/highlights clips whole, scouting clips with segment times. -> /workspace/voice-review/metrics/orig_transcripts.json"""
import sys, os, glob, json, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
B = "/workspace/voice-clips"; m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6); out = {}
def tr(path, prompt):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; x = resample_poly(x, 16000, sr).astype(np.float32); x = np.concatenate([np.zeros(6000, np.float32), x, np.zeros(8000, np.float32)])
    s, _ = m.transcribe(x, language="en", beam_size=5, temperature=0, condition_on_previous_text=False, initial_prompt=prompt, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None)
    s = list(s); return " ".join(t.text.strip() for t in s), [(round(t.start - 0.375, 2), round(t.end - 0.375, 2), t.text.strip()) for t in s], float(np.mean([t.avg_logprob for t in s])) if s else -9
for role, d, kinds, pr in (("rink-announcer", "rink-announcer-95pc", ("TEA", "FRM", "PEN", "COR"), "Hockey arena announcer. Team names and penalties."), ("highlights-host", "ron-barr-95pc", ("AWA", "HOM", "RNK"), "Hockey highlights. Arena and team names.")):
    for f in sorted(glob.glob(f"{B}/reference/{d}/*.wav")):
        b = os.path.basename(f)[:-4]
        if b.rsplit("_", 1)[-1] in kinds: t, seg, lp = tr(f, pr); out[f"{role}|{b}"] = dict(text=t, logprob=lp, dur=sf.info(f).duration); print(role, b, "|", t, round(lp, 2), flush=True)
fs = sorted(glob.glob(f"{B}/reference/ron-barr-segacd/*_PCM.wav"))[:40]
for f in fs:
    t, seg, lp = tr(f, "Hockey scouting report. Player names, teams and leagues."); out[f"scouting-host|{os.path.basename(f)[:-4]}"] = dict(text=t, segs=seg, logprob=lp, dur=sf.info(f).duration); print("scout", os.path.basename(f), t[:80], flush=True)
json.dump(out, open("/workspace/voice-review/metrics/orig_transcripts.json", "w"), indent=1)
