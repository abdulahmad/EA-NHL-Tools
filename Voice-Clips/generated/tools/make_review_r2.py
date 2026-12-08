"""Round-2 review: per role the original reference, then for the same 4 lines the round-1 AFTER and the round-2 AFTER (reel as MP3 in /workspace/voice-review/send/)."""
import sys, os, csv, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2
from make_review import SETS, REF, rows, fn
R = "/workspace/voice-review"; os.makedirs(f"{R}/send", exist_ok=True)
for role, clips in SETS.items():
    rate = voice2.RATE[role]; d = f"{R}/samples_r2/{role}"; os.makedirs(d, exist_ok=True); g1 = np.zeros(int(rate * 0.6)); g2 = np.zeros(int(rate * 1.6))
    ref, _ = sf.read(REF[role]); reel = [ref, g2]
    for c in clips:
        r = rows[c]; base = fn(c); m, g = voice2.render(role, r["text said"], r["kind"], c); voice2.write16(f"{d}/{base}__R2.wav", g, rate)
        a, _ = sf.read(f"{R}/r1/samples/{role}/{base}__AFTER.wav"); b, _ = sf.read(f"{d}/{base}__R2.wav"); reel += [a, g1, b, g2]
        print(role, c, "|", r["text said"][:60], flush=True)
    sf.write(f"{d}/_reel_r2.wav", np.concatenate(reel), rate, subtype="PCM_16")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/_reel_r2.wav", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "128k", f"{R}/send/{role}_reel_r2.mp3"], check=True)
