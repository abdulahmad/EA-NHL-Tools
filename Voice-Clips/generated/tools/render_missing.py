import json, os, sys; sys.path.insert(0, os.path.dirname(__file__)); os.environ.setdefault("OMP_NUM_THREADS", "2")
from multiprocessing import Pool
import make_paras
P = json.load(open("data/paragraphs_missing_final.json"))
items = [(k, v["text"]) for k, v in P.items()]
if __name__ == "__main__":
    with Pool(int(os.environ.get("JOBS", "4"))) as pool:
        for i, r in enumerate(pool.imap_unordered(make_paras.job, items)):
            if r: print(i, r[0], f"{r[1]:.1f}s", flush=True)
