"""Diff ASR read-back against the intended text; list words the recogniser did not hear as intended (numbers left out) and aggregate by word."""
import sys, json, re, difflib, collections
def toks(t):
    t = t.lower().replace("’", "'"); t = re.sub(r"(\d),(\d)", r"\1\2", t)
    t = re.sub(r"'(\d\d)", r"\1", t)
    return [w for w in re.findall(r"[a-zà-ÿ]+(?:'[a-z]+)?|\d+", t)]
NUMW = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand and a".split())
def norm(ws): return [w for w in ws if not w.isdigit() and w not in NUMW]
def diff(text, heard):
    a, b = norm(toks(text)), norm(toks(heard)); sm = difflib.SequenceMatcher(None, a, b, autojunk=False); out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("replace", "delete"): out.append((" ".join(a[i1:i2]), " ".join(b[j1:j2])))
    wer = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal") / max(1, len(a)); return out, wer
if __name__ == "__main__":
    rows = [json.loads(l) for l in open(sys.argv[1])]; rows = [r for r in rows if "heard" in r]
    agg = collections.defaultdict(lambda: [0, collections.Counter()]); wers = []
    for r in rows:
        d, w = diff(r["text"], r["heard"]); wers.append(w)
        for a, b in d:
            if len(a.split()) <= 2: agg[a][0] += 1; agg[a][1][b] += 1
    print(len(rows), "clips; mean WER %.3f; clips with WER>0.15: %d" % (sum(wers) / len(wers), sum(w > .15 for w in wers)))
    for a, (n, c) in sorted(agg.items(), key=lambda kv: -kv[1][0])[:int(sys.argv[2]) if len(sys.argv) > 2 else 40]: print(f"{n:4d} {a!r:22s} heard as {dict(c.most_common(3))}")
