"""Original voices + post-processing for the Voice-Clips mod lists. Output: master/ (44100 Hz) and game/ (game rate), 16-bit mono."""
import numpy as np, soundfile as sf, os, re
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt, fftconvolve
from math import gcd
from kokoro_onnx import Kokoro
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_k = None
def kokoro():
    global _k
    if _k is None:
        n = os.environ.get("ORT_THREADS")
        if n:
            import onnxruntime as ort
            so = ort.SessionOptions(); so.intra_op_num_threads = int(n); so.inter_op_num_threads = 1
            _k = Kokoro.from_session(ort.InferenceSession(f"{BASE}/models/kokoro-v1.0.onnx", so, providers=["CPUExecutionProvider"]), f"{BASE}/models/voices-v1.0.bin")
        else: _k = Kokoro(f"{BASE}/models/kokoro-v1.0.onnx", f"{BASE}/models/voices-v1.0.bin")
    return _k
# Each role: an original voice (a weighted blend of Kokoro's stock voice styles, so it is nobody's real voice)
ROLES = {
  "rink-announcer": dict(name="Walt Kerrigan", blend={"am_fenrir": .6, "am_adam": .4}, speed=0.85, rate=11025,
                         rms=-17.5, peak=-1.5, lp_game=4800, reverb=True),
  "highlights-host": dict(name="Dale Whitmore", blend={"am_eric": .7, "am_fenrir": .3}, speed=1.12, rate=11025,
                          rms=-14.3, peak=-1.2, lp_game=4800, reverb=False),
  "scouting-host": dict(name="Grant Ellery", blend={"am_eric": .6, "am_adam": .4}, speed=1.12, rate=16276,
                        rms=-18.5, peak=-0.3, lp_game=7000, reverb=False),
}
def style(role):
    k = kokoro(); return sum(w * k.get_voice_style(v) for v, w in ROLES[role]["blend"].items()).astype(np.float32)
def rs(x, a, b):
    g = gcd(a, b); return resample_poly(x, b // g, a // g)
def env_db(x, sr, ms=10):
    fr = int(sr * ms / 1000); n = len(x) // fr
    return 20 * np.log10(np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1)) + 1e-9), fr
def speech_bounds(x, sr, rel=-40):
    e, fr = env_db(x, sr); a = np.where(e > e.max() + rel)[0]
    return a[0] * fr, (a[-1] + 1) * fr
_ir = None
def arena_ir(sr=44100, rt=1.5, seed=7):
    global _ir
    if _ir is not None: return _ir
    rng = np.random.default_rng(seed); n = int(sr * rt * 1.1); t = np.arange(n) / sr
    lo = sosfilt(butter(2, 1500, "low", fs=sr, output="sos"), rng.standard_normal(n)) * np.exp(-6.91 * t / rt)
    hi = sosfilt(butter(2, 1500, "high", fs=sr, output="sos"), rng.standard_normal(n)) * np.exp(-6.91 * t / (rt * 0.55))
    ir = (lo + 0.6 * hi); ir[: int(0.03 * sr)] *= np.linspace(0, 1, int(0.03 * sr)) ** 2   # 30 ms pre-delay ramp
    for d, g in ((0.045, .5), (0.09, .35), (0.14, .28), (0.21, .2), (0.33, .14)):       # slap-back off the far stands
        ir[int(d * sr)] += g * np.sqrt(np.sum(ir ** 2)) * 0.25
    _ir = ir / np.sqrt(np.sum(ir ** 2)); return _ir
def pa_colour(x, sr):
    x = sosfilt(butter(2, 170, "high", fs=sr, output="sos"), x)
    x = sosfilt(butter(4, 5500, "low", fs=sr, output="sos"), x)
    pres = sosfilt(butter(2, [1500, 3500], "band", fs=sr, output="sos"), x)
    y = x + 0.5 * pres
    return np.tanh(1.6 * y / (np.max(np.abs(y)) + 1e-9)) * np.max(np.abs(y))   # a little horn-driver saturation
def booth(x, sr):
    x = sosfilt(butter(2, 85, "high", fs=sr, output="sos"), x)
    warm = sosfilt(butter(2, [180, 450], "band", fs=sr, output="sos"), x)
    return x + 0.2 * warm
def compress(x, sr, thr_db=-22, ratio=3.0):
    e = np.abs(x); a = np.exp(-1 / (0.003 * sr)); r = np.exp(-1 / (0.08 * sr))
    g = np.zeros_like(e); lv = 0
    for i, v in enumerate(e):
        lv = a * lv + (1 - a) * v if v > lv else r * lv + (1 - r) * v; g[i] = lv
    ldb = 20 * np.log10(g + 1e-9); over = np.maximum(ldb - thr_db, 0)
    return x * 10 ** (-(over - over / ratio) / 20)
def active_rms_db(x, sr):
    e, fr = env_db(x, sr, 20); m = e > e.max() - 35
    seg = x[:len(e) * fr].reshape(len(e), fr)[m]; return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
def level(x, sr, rms, peak):
    for _ in range(6):
        x = x * 10 ** ((rms - active_rms_db(x, sr)) / 20)
        p = 10 ** (peak / 20); x = np.where(np.abs(x) > p * 0.7, np.sign(x) * (p * 0.7 + (p * 0.3) * np.tanh((np.abs(x) - p * 0.7) / (p * 0.3))), x)
    return np.clip(x, -10 ** (peak / 20), 10 ** (peak / 20))
def synth(role, text, speed=None):
    R = ROLES[role]; a, sr = kokoro().create(text, voice=style(role), speed=speed or R["speed"], lang="en-us")
    return a.astype(np.float64), sr
def process(role, a, sr, tail=0.3, lead=0.04):
    R = ROLES[role]; x = rs(a, sr, 44100); sr = 44100
    s, e = speech_bounds(x, sr); x = x[max(0, s - int(lead * sr)):e + int(0.02 * sr)]
    x = np.concatenate([np.zeros(int(0.002 * sr)), x])
    if R["reverb"]:
        dry = pa_colour(x, sr); wet = fftconvolve(dry, arena_ir(sr))[: len(dry) + int(tail * sr)]
        y = np.concatenate([dry, np.zeros(len(wet) - len(dry))]) + 0.55 * wet
        f = int(0.08 * sr); y[-f:] *= np.linspace(1, 0, f) ** 2
    else:
        y = booth(x, sr); y = np.concatenate([y, np.zeros(int(tail * sr))]); f = int(0.01 * sr); y[-f:] *= np.linspace(1, 0, f)
    y = compress(y, sr, -24 if role == "highlights-host" else -22, 3.0 if role == "highlights-host" else 2.0)
    master = level(y / (np.max(np.abs(y)) + 1e-9), sr, R["rms"] + 1.0, -1.0)
    g = sosfiltfilt(butter(8, R["lp_game"], "low", fs=sr, output="sos"), y)
    g = rs(g, sr, R["rate"]); game = level(g, R["rate"], R["rms"], R["peak"])
    return master, game
def write16(path, x, sr):
    os.makedirs(os.path.dirname(path), exist_ok=True); sf.write(path, x, sr, subtype="PCM_16")
