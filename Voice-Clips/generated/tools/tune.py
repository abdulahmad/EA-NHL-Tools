"""Try respellings / pacing for one short clip and print what the ASR hears (unprompted and with a hockey prompt)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__))
from voice import *
import make_short as ms
from asr import transcribe
role, clip, kind = sys.argv[1], sys.argv[2], sys.argv[3]; variants = json.loads(sys.argv[4]); speeds = [float(x) for x in sys.argv[5].split(",")]
PROMPT = "Hockey arena. Teams: Czechia, Slovakia, Canada, Finland. SAP Center, San Jose Sharks."
soft, hard = ms.LIM[kind]; base = ROLES[role]["speed"]
os.makedirs("/tmp/tune", exist_ok=True)
for i, v in enumerate(variants):
    for f in speeds:
        tail = 0.3 if role == "rink-announcer" else (0.06 if kind in ("AWA", "RNK") else 0.12)
        a, sr = synth(role, ms.spoken(v), base * f)
        if len(v.split()) > 1:
            from gaps import widen; a, gi = widen(a, sr, ms.spoken(v))
        m, g = process(role, a, sr, tail=tail); d = len(g) / ROLES[role]["rate"]
        p = f"/tmp/tune/{clip.replace('.', '_')}_{i}_{f}.wav"; write16(p, g, ROLES[role]["rate"])
        print(f"{v!r:34} x{f:<5} {d:.2f}s{' OVER' if d > hard else ''} | {transcribe(p)!r} | {transcribe(p, PROMPT)!r}", flush=True)
