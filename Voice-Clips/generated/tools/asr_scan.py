"""ASR read-back of generated clips against the intended text. Output: jsonl, one line per clip: file, intended text, heard text."""
import sys, os, csv, json, random, re, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("OMP_NUM_THREADS", "2")
from multiprocessing import Pool
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd
_m = None
def heard(path):
    global _m
    if _m is None:
        from faster_whisper import WhisperModel
        _m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=2)
    x, sr = sf.read(path); x = x.astype(np.float32); g = gcd(sr, 16000); x = resample_poly(x, 16000 // g, sr // g).astype(np.float32)
    x = np.concatenate([np.zeros(4000, np.float32), x, np.zeros(8000, np.float32)])
    s, _ = _m.transcribe(x, beam_size=5, language="en", condition_on_previous_text=False, temperature=0, no_speech_threshold=None, log_prob_threshold=None, compression_ratio_threshold=None)
    return " ".join(t.text.strip() for t in s)
def job(a):
    f, text = a
    try: return dict(file=f, text=text, heard=heard(f))
    except Exception as ex: return dict(file=f, text=text, error=str(ex))
if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]   # src: folder with game wavs + csv (clips.csv of the port folder)
    rows = list(csv.DictReader(open(f"{src}/clips.csv", newline="", encoding="utf-8")))
    seen = {}; 
    for r in rows: seen.setdefault(r["game file"], r)
    items = [(f"{src}/{k}", r["text said"]) for k, r in seen.items()]
    hot = re.compile(r"\bAHL\b|Vezina|Univ\.|\bSt\.|\b[A-Z]\.[A-Z]\.|Jr\.|Joonas|Eetu")
    random.seed(1); random.shuffle(items); items.sort(key=lambda i: 0 if hot.search(i[1]) else 1)
    done = set()
    if os.path.exists(out): done = {json.loads(l)["file"] for l in open(out)}
    items = [i for i in items if i[0] not in done]
    with Pool(int(os.environ.get("JOBS", "3"))) as pool, open(out, "a") as fo:
        for i, r in enumerate(pool.imap_unordered(job, items)):
            fo.write(json.dumps(r) + "\n"); fo.flush()
