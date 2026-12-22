import sys, os, csv, re, glob; sys.path.insert(0, os.path.dirname(__file__))
from asr import transcribe
from difflib import SequenceMatcher
def norm(t): return re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ").replace("st.", "saint")).split()
rows = []
for f in sys.argv[2:]:
    for r in csv.DictReader(open(f)):
        p = f"out/{r['role']}/game/{r['file']}"; h = transcribe(p)
        s = SequenceMatcher(None, norm(r["text said"]), norm(h)).ratio()
        rows.append([r["clip"], r["role"], r["text said"], h, f"{s:.2f}"]); print(f"{s:.2f}", r["clip"], "|", r["text said"], "|", h, flush=True)
with open(sys.argv[1], "w", newline="") as fo:
    w = csv.writer(fo); w.writerow(["clip", "role", "text", "asr heard", "match"]); w.writerows(rows)
