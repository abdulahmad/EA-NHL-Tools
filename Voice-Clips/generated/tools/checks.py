import sys, os, numpy as np, soundfile as sf; sys.path.insert(0, os.path.dirname(__file__))
from voice import active_rms_db, write16
FIB = np.array([-34, -21, -13, -8, -5, -3, -2, -1, 1, 2, 3, 5, 8, 13, 21, 34])
def fib_pack_unpack(x):
    """what the mod's packer would do to a rink clip (4-bit Fibonacci delta, 8-bit range): for listening checks only"""
    t = np.clip(np.round(x * 127), -128, 127); acc = 0; out = np.zeros(len(t))
    for i, v in enumerate(t):
        cand = (acc + FIB + 128) % 256 - 128; j = np.argmin(np.abs(cand - v)); acc = cand[j]; out[i] = acc
    return out / 128
def bytepair8(x):  # 8-bit quantise (95 PC speech) / 7-bit sign-magnitude (Sega CD)
    return np.round(x * 127) / 128
def sm7(x): return np.round(np.clip(x, -1, 1) * 127) / 128
def chain(paths, overlap=0.26, sr=11025):
    out = np.zeros(0)
    for p in paths:
        x, r = sf.read(p); assert r == sr, (p, r)
        start = max(0, len(out) - int(overlap * sr)) if len(out) else 0
        need = start + len(x)
        if need > len(out): out = np.concatenate([out, np.zeros(need - len(out))])
        out[start:start + len(x)] += x
    return out
