"""asr_pass2.py <mods/voice-clips dir> <first-pass asr.jsonl> <out.jsonl>: the best-of-six read-back (asr_best, which copes with the recogniser stopping early on long clips) for every clip whose first-pass read-back differs by more than 10% of its words. Resumable."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ASR_THREADS", "2")
from multiprocessing import Pool
import asr_best, asr_diff as D
def job(r):
    try: w, h, d = asr_best.best(r["file"], r["text"], stop=0.03); return dict(file=r["file"], text=r["text"], heard=h, wer=w, diff=d)
    except Exception as ex: return dict(file=r["file"], text=r["text"], error=str(ex))
if __name__ == "__main__":
    root, first, out = sys.argv[1:4]; R = [json.loads(l) for l in open(first)]
    todo = [r for r in R if "heard" in r and D.diff(r["text"], r["heard"])[1] > 0.10]; done = {json.loads(l)["file"] for l in open(out)} if os.path.exists(out) else set()
    todo = [r for r in todo if r["file"] not in done]; print(len(todo), "to retry", flush=True)
    with Pool(int(os.environ.get("JOBS", "4"))) as pool, open(out, "a") as fo:
        for r in pool.imap_unordered(job, todo, 1): fo.write(json.dumps(r) + "\n"); fo.flush()
