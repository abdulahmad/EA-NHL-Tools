"""Round-4 phrase-matched review: for each role the SAME words are rendered with round-2, round-3 and round-4 settings and played after the original (measurement reference, box only).
make_review_r4.py [role ...] -> /workspace/voice-review/send/<role>_reel_r4.mp3, /workspace/voice-review/samples_r4/<role>/, metrics/r4_matched_phrases.json"""
import sys, os, json, copy, subprocess, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
import voice2, r4_run, r4_match, asr_best
R = "/workspace/voice-review"
P2 = json.load(open(f"{R}/r2/params_with_eq.json")); P3 = json.load(open(f"{R}/r3/params_with_eq.json"))
IDS = {"rink-announcer": ["BOS_FRM", "NYR_FRM", "LA_TEA", "ROUGHING_PEN"], "highlights-host": ["BOS_RNK", "CHI_RNK", "BOS_AWA", "ANA_HOM"], "scouting-host": ["RON0028_PCM_0", "HARTFORD_PCM_0", "RON0388_PCM_1", "RON0104_PCM_2"]}
def norm(t): return "".join(c for c in t.lower() if c.isalnum() or c == " ").split()
if __name__ == "__main__":
    roles = sys.argv[1:] or list(IDS); allp = {p["id"]: p for p in r4_run.pairs()}; out = {}
    for role in roles:
        rate = voice2.RATE[role]; d = f"{R}/samples_r4/{role}"; os.makedirs(d, exist_ok=True); g1 = np.zeros(int(rate * 0.45)); g2 = np.zeros(int(rate * 1.3)); reel = []
        for i in IDS[role]:
            p = allp[i]; o, sro = sf.read(p["orig"]); o = o if o.ndim == 1 else o[:, 0]; row = dict(text=p["text"], kind=p["kind"]); parts = [o]
            if sro != rate:
                from scipy.signal import resample_poly; from math import gcd; g = gcd(int(sro), int(rate)); parts = [resample_poly(o, rate // g, int(sro) // g)]
            for ver, P in (("R2", copy.deepcopy(P2[role])), ("R3", copy.deepcopy(P3[role])), ("R4", dict(json.load(open(f"{voice2.BASE}/tools/voice2_params_r4.json"))[role], eq=voice2.EQ.get(role)))):
                m, a = voice2.render(role, p["text"], p["kind"], p["id"], P=P); f = f"{d}/{i}__{ver}.wav"; voice2.write16(f, a, rate)
                r = r4_match.compare(p["orig"], f); rb = asr_best.best(f, p["text"]); row[ver] = dict(cost=r["cost"], f0=r["f0_rmse_st"], env=r["env_rmse_db"], dur_ratio=r["dur_ratio"], asr=rb[1], asr_err=rb[0], dur=len(a) / rate)
                x, _ = sf.read(f); parts.append(x)
            fo = f"{d}/{i}__orig.wav"; sf.write(fo, parts[0], rate, subtype="PCM_16")
            reel += [parts[0], g1, parts[1], g1, parts[2], g1, parts[3], g2]; out[f"{role}|{i}"] = row
            print(role, i, p["text"], {v: (round(row[v]["cost"], 2), round(row[v]["f0"], 2), round(row[v]["env"], 2), round(row[v]["dur_ratio"], 2), row[v]["asr"]) for v in ("R2", "R3", "R4")}, flush=True)
        sf.write(f"{d}/_reel_r4.wav", np.concatenate(reel), rate, subtype="PCM_16")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/_reel_r4.wav", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "128k", f"{R}/send/{role}_reel_r4.mp3"], check=True)
    old = json.load(open(f"{R}/metrics/r4_matched_phrases.json")) if os.path.exists(f"{R}/metrics/r4_matched_phrases.json") else {}
    old.update(out); json.dump(old, open(f"{R}/metrics/r4_matched_phrases.json", "w"), indent=1)
