"""regen_readback.py <mods/voice-clips dir> <out.jsonl> [N]: Whisper read-back of the regenerated clips that is not fooled by the 16 kHz hiss of the Sega CD game files:
 - rink and highlights clips: their 44.1 kHz master files (the same take as the game file);
 - scouting clips: the dry synthesis of the same text and clip seed (voice2.synth, before the game chain), for the N clips with the most unusual words plus a random sample.
Best-of-six read-back (asr_best); resumable."""
import sys, os, re, csv, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ASR_THREADS", "2")
from multiprocessing import Pool
import numpy as np, soundfile as sf
def job(t):
    import voice2, asr_best, asr_diff as D
    try:
        if t["master"]: f = f"{t['root']}/{t['master']}"
        else: a, sr = voice2.synth(t["role"], t["text"], t["kind"], t["clip"]); f = f"/tmp/rb_{os.getpid()}.wav"; sf.write(f, a, sr)
        w, h, d = asr_best.best(f, t["text"], stop=0.03); return dict(file=t["game"], clip=t["clip"], text=t["text"], heard=h, wer=w, diff=d, role=t["role"])
    except Exception as ex: return dict(file=t["game"], error=str(ex))
if __name__ == "__main__":
    root, out = sys.argv[1:3]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 150; seen = {}
    for r in csv.DictReader(open(f"{root}/clips.csv", newline="", encoding="utf-8")): seen.setdefault(r["game file"], r)
    T = [dict(root=root, role=r["role"], kind=r["kind"], clip=r["clip"], text=r["text said"], game=k, master=r["master file"]) for k, r in seen.items()]
    short = [t for t in T if t["master"]]; sc = [t for t in T if not t["master"]]
    cnt = {}
    for t in sc:
        for w in set(re.findall(r"[A-Za-zÀ-ÿ'’.-]+", t["text"])): cnt[w] = cnt.get(w, 0) + 1
    odd = lambda t: sum(1 for w in set(re.findall(r"[A-Za-zÀ-ÿ'’.-]+", t["text"])) if cnt[w] <= 2 and w[:1].isupper())
    random.seed(5); pick = sorted(sc, key=lambda t: -odd(t))[: N // 2]; rest = [t for t in sc if t not in pick]; pick += random.sample(rest, N - len(pick))
    todo = short + pick; done = {json.loads(l)["file"] for l in open(out)} if os.path.exists(out) else set(); todo = [t for t in todo if t["game"] not in done]; print(len(todo), "to read back", flush=True)
    with Pool(int(os.environ.get("JOBS", "4"))) as pool, open(out, "a") as fo:
        for r in pool.imap_unordered(job, todo, 1): fo.write(json.dumps(r) + "\n"); fo.flush()
