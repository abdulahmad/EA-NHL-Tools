"""Review set: per role, an original reference clip (box only, never committed), and for 4 lines BEFORE (current clip) and AFTER (tuned)."""
import sys, os, csv, shutil, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2
R = "/workspace/voice-review"; B = voice2.BASE
rows = {r["clip"]: r for r in csv.DictReader(open(f"{B}/port/mods/voice-clips/clips.csv", newline="", encoding="utf-8"))}
SETS = {"rink-announcer": ["USA.TEA", "USA.FRM", "CZE.FRM", "INSTIGAT.PEN"], "highlights-host": ["LAK.RNK", "STL.RNK", "OLY.RNK", "CBJ.HOM"],
        "scouting-host": ["DEA/TBLX2.PCM", "1993-94/BUFG.PCM", "1993-94/ANHRD.PCM", "OLY/FIN70.PCM"]}
REF = {"rink-announcer": f"{B}/reference/rink-announcer-95pc/BOS_FRM.wav", "highlights-host": f"{B}/reference/ron-barr-95pc/ANA_RNK.wav", "scouting-host": f"{B}/reference/ron-barr-segacd/RON0266_PCM.wav"}
def fn(c): return c.replace("/", "_").replace(".PCM", "").replace(".", "_")
if __name__ == "__main__":
  for role, clips in SETS.items():
      d = f"{R}/samples/{role}"; os.makedirs(d, exist_ok=True); rate = voice2.RATE[role]
      shutil.copy(REF[role], f"{R}/originals/{role}_ORIGINAL_{os.path.basename(REF[role])}")
      reel = []; gap = np.zeros(int(rate * 0.8)); ref, sr = sf.read(REF[role]); reel += [ref, gap, gap]
      for c in clips:
          r = rows[c]; kind = r["kind"]; base = f"{c.replace('/', '_').replace('.PCM', '').replace('.', '_')}"
          shutil.copy(f"{B}/out/{role}/game/{base}.wav", f"{d}/{base}__BEFORE.wav")
          m, g = voice2.render(role, r["text said"], kind, c); voice2.write16(f"{d}/{base}__AFTER.wav", g, rate)
          b, _ = sf.read(f"{d}/{base}__BEFORE.wav"); a, _ = sf.read(f"{d}/{base}__AFTER.wav")
          reel += [b, gap, a, gap, gap]
          print(role, c, "|", r["text said"][:70], flush=True)
      sf.write(f"{d}/_REEL_original_then_before_after.wav", np.concatenate(reel), rate, subtype="PCM_16")
