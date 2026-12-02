"""Per-name read-back statistics: for every capitalised word of the intended text (names, places, teams) count how often the recogniser heard it as written
(equal in the alignment) or as something else (a replace in the middle of the aligned region). The tail after the recogniser stopped early is not counted."""
import sys, json, re, difflib, collections
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import asr_diff as D
def fold(w): 
    import unicodedata; return "".join(c for c in unicodedata.normalize("NFD", w) if unicodedata.category(c) != "Mn")
def analyse(rows):
    seen = collections.Counter(); miss = collections.Counter(); heard = collections.defaultdict(collections.Counter); files = collections.defaultdict(list)
    for r in rows:
        if "heard" not in r: continue
        h = r["heard"].replace("%", " percent ")
        raw = re.findall(r"[A-Za-zÀ-ÿ'’\-\.]+|\d+", r["text"]); a = []; cap = []
        for i, w in enumerate(raw):
            w2 = re.sub(r"[^A-Za-zÀ-ÿ]", "", w)
            if not w2 or w.isdigit(): continue
            prev = raw[i - 1] if i else "."
            a.append(fold(w2).lower()); cap.append(w2[:1].isupper() and prev[-1:] not in ".!?" and i > 0)
        b = [fold(x) for x in D.toks(h) if not x.isdigit()]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False); ops = sm.get_opcodes()
        last = max([i2 for op, i1, i2, j1, j2 in ops if op == "equal"] or [0])
        for op, i1, i2, j1, j2 in ops:
            if i1 >= last: continue
            for i in range(i1, min(i2, last)):
                if not cap[i]: continue
                w = a[i]
                if op == "equal": seen[w] += 1
                elif op == "replace": seen[w] += 1; miss[w] += 1; heard[w][" ".join(b[j1:j2])] += 1; files[w].append(r["file"].split("/")[-1])
    return seen, miss, heard, files
if __name__ == "__main__":
    rows = [json.loads(l) for l in open(sys.argv[1])]; seen, miss, heard, files = analyse(rows)
    ordered = sorted(miss, key=lambda w: -miss[w])
    print(len(rows), "clips;", sum(seen.values()), "capitalised-word occurrences compared;", sum(miss.values()), "misses")
    for w in ordered[:int(sys.argv[2]) if len(sys.argv) > 2 else 60]: print(f"{miss[w]:3d}/{seen[w]:3d} {w:16s} -> {dict(heard[w].most_common(3))}")
