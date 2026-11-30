"""Round-3 review reels (short snippets only): the original reference, then for the same lines round 2 and round 3. Scouting uses short phrases (3-5 s), never full paragraphs.
make_review_r3.py [role ...]   -> /workspace/voice-review/send/<role>_reel_r3.mp3 and /workspace/voice-review/samples_r3/<role>/"""
import sys, os, json, copy, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2, vmetrics
R = "/workspace/voice-review"; B = voice2.BASE
P2 = json.load(open(f"{R}/r2/params_with_eq.json"))
REF = {"rink-announcer": f"{B}/reference/rink-announcer-95pc/BOS_FRM.wav", "highlights-host": f"{B}/reference/ron-barr-95pc/ANA_RNK.wav", "scouting-host": f"{B}/reference/ron-barr-segacd/RON0266_PCM.wav"}
LINES = {"rink-announcer": [("USA.TEA", "TEA", "United States."), ("USA.FRM", "FRM", "from the United States,"), ("CZE.FRM", "FRM", "from Czechia,"), ("INSTIGAT.PEN", "PEN", "for instigating.")],
         "highlights-host": [("LAK.RNK", "RNK", "Crypto.com Arena in Los Angeles,"), ("STL.RNK", "RNK", "Enterprise Center in St. Louis,"), ("OLY.RNK", "RNK", "Milano Santagiulia Ice Hockey Arena in Milan,"), ("CBJ.HOM", "HOM", "the Columbus Blue Jackets.")],
         "scouting-host": [("DEA/TBLX2.PCM", "player", "Charle-Edouard had 12 goals and 39 points for Brynäs IF in the SHL."), ("1993-94/BUFG.PCM", "player", "He won the Vezina Trophy in '88."),
                           ("1993-94/ANHRD.PCM", "player", "Last season he had 1 goal and 4 points in 6 games for Fredericton in the AHL."), ("OLY/FIN70.PCM", "player", "Joonas has played 303 NHL games in goal, with 126 wins.")]}
def fn(c): return c.replace("/", "_").replace(".PCM", "").replace(".", "_")
def excerpt(path, lo=3.2, hi=5.2):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; e, fr = vmetrics.frames_db(x.astype(float), sr, 10); thr = np.percentile(e, 95) - 28; q = e < thr; best = None
    for i in range(int(lo * 100), min(len(e) - 1, int(hi * 100))):
        if q[i] and q[i + 1]: best = i; break
    end = (best if best else int(4.2 * 100)) * 0.01 + 0.05; seg = x[: int(end * sr)].copy(); f = int(0.03 * sr); seg[-f:] *= np.linspace(1, 0, f); return seg, sr
if __name__ == "__main__":
    os.makedirs(f"{R}/send", exist_ok=True)
    for role in (sys.argv[1:] or LINES):
        rate = voice2.RATE[role]; d = f"{R}/samples_r3/{role}"; os.makedirs(d, exist_ok=True); g1 = np.zeros(int(rate * 0.5)); g2 = np.zeros(int(rate * 1.3))
        if role == "scouting-host": ref, sr0 = excerpt(REF[role])
        else: ref, sr0 = sf.read(REF[role])
        reel = [ref, g2, g2]
        for clip, kind, text in LINES[role]:
            m, a = voice2.render(role, text, kind, clip, P=copy.deepcopy(P2[role])); voice2.write16(f"{d}/{fn(clip)}__R2.wav", a, rate)
            m, b = voice2.render(role, text, kind, clip); voice2.write16(f"{d}/{fn(clip)}__R3.wav", b, rate)
            a, _ = sf.read(f"{d}/{fn(clip)}__R2.wav"); b, _ = sf.read(f"{d}/{fn(clip)}__R3.wav"); reel += [a, g1, b, g2]; print(role, clip, "r2 %.1fs r3 %.1fs" % (len(a) / rate, len(b) / rate), "|", text[:60], flush=True)
        sf.write(f"{d}/_reel_r3.wav", np.concatenate(reel), rate, subtype="PCM_16")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/_reel_r3.wav", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "128k", f"{R}/send/{role}_reel_r3.mp3"], check=True)
