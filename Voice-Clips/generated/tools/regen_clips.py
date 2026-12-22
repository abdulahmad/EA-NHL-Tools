"""regen_clips.py <mods/voice-clips dir> [--workers N] [--role R] [--only SUBSTR] [--limit N]
Re-render every game file (and the 44.1 kHz masters of the rink and highlights voices) listed in the port's clips.csv with the locked voices (voice2_params.json),
from each row's `text said`. Writes lossless FLAC (ffmpeg flac, level 12, no tags) to the same paths and logs rate, frames and PCM SHA-256 per file to
/workspace/voice-review/regen/results.jsonl (resumable: files already in the log are skipped). Rink and highlights clips are kept within the longest retail clip of their kind
(the port's RULE_ANNOUNCE timing contract): a take that runs longer is re-rendered 5% faster until it fits."""
import sys, os, csv, json, hashlib, subprocess, tempfile, argparse, collections, wave, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LIM = {"TEA": 1.58, "FRM": 2.23, "PEN": 1.86, "COR": 2.14, "AWA": 1.31, "HOM": 1.66, "RNK": 2.30}
LOG = "/workspace/voice-review/regen/results.jsonl"
def tasks(root):
    g = collections.OrderedDict()
    for r in csv.DictReader(open(f"{root}/clips.csv")):
        k = r["game file"]
        if k not in g: g[k] = dict(role=r["role"], kind=r["kind"], clip=r["clip"], text=r["text said"], game=k, master=r["master file"])
    return list(g.values())
def to_flac(x16, rate, out):
    d = tempfile.mkdtemp(); w = f"{d}/a.wav"
    with wave.open(w, "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(x16.tobytes())
    os.makedirs(os.path.dirname(out), exist_ok=True); tmp = out + ".tmp.flac"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, "-map_metadata", "-1", "-fflags", "+bitexact", "-c:a", "flac", "-compression_level", "12", tmp], capture_output=True)
    if r.returncode: raise RuntimeError(r.stderr.decode()[:200])
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-f", "s16le", "-"], capture_output=True).stdout
    if dec != x16.tobytes(): raise RuntimeError("flac decode differs")
    os.replace(tmp, out); os.remove(w); os.rmdir(d)
def pcm16(a): return np.clip(np.round(np.asarray(a) * 32767), -32768, 32767).astype("<i2")
def work(t):
    import voice2
    root = work.root; role = t["role"]; rate = voice2.RATE[role]; P = voice2.PARAMS[role]; sp = None; n = 0
    while True:
        m, g = voice2.render(role, t["text"], t["kind"], t["clip"], speed=sp)
        d = len(g) / rate; hard = LIM.get(t["kind"]) if role != "scouting-host" else None
        if hard is None or d <= hard or n >= 12: break
        sp = (sp or voice2.kp_speed(P, t["kind"])) * 1.05; n += 1
    g16 = pcm16(g); to_flac(g16, rate, f"{root}/{t['game']}")
    if t["master"]: to_flac(pcm16(m), 44100, f"{root}/{t['master']}")
    res = dict(file=t["game"], clip=t["clip"], role=role, rate=rate, frames=int(len(g16)), sha=hashlib.sha256(g16.tobytes()).hexdigest(), seconds=len(g16) / rate, flac=os.path.getsize(f"{root}/{t['game']}"), sped=n)
    if t["master"]:
        m16 = pcm16(m); res["master"] = dict(file=t["master"], rate=44100, frames=int(len(m16)), sha=hashlib.sha256(m16.tobytes()).hexdigest(), flac=os.path.getsize(f"{root}/{t['master']}"))
    return res
def init(root): work.root = root
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--role"); ap.add_argument("--only"); ap.add_argument("--limit", type=int); ap.add_argument("--redo", help="file with one game-file path per line: re-render these even if logged")
    a = ap.parse_args(); os.makedirs(os.path.dirname(LOG), exist_ok=True)
    done = {json.loads(l)["file"] for l in open(LOG)} if os.path.exists(LOG) else set()
    redo = set(open(a.redo).read().split()) if a.redo else set()
    T = [t for t in tasks(a.root) if (t["game"] in redo or (not redo and t["game"] not in done)) and (not a.role or t["role"] == a.role) and (not a.only or a.only in t["game"])]
    if a.limit: T = T[: a.limit]
    print(len(T), "to render", flush=True)
    from multiprocessing import Pool
    with Pool(a.workers, initializer=init, initargs=(a.root,)) as pool, open(LOG, "a") as lg:
        for i, r in enumerate(pool.imap_unordered(work, T, 1)):
            lg.write(json.dumps(r) + "\n"); lg.flush()
            if i % 20 == 0: print(i, r["file"], round(r["seconds"], 2), r["sped"], flush=True)
