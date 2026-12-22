import json, sys, numpy as np, collections, re
def load(p): return json.load(open(p))
def kind_of(fn):
    b = fn.rsplit(".", 1)[0]
    m = re.search(r"_(TEA|FRM|PEN|COR|NUM|RNK|AWA|HOM|BAR|PCM)$", b)
    return m.group(1) if m else ("PCM" if "PCM" in b else "other")
KEYS = ["dur", "rms_db", "peak_db", "noise_db", "f0_med", "f0_p10", "f0_p90", "f0_range_st", "f0_sd_st", "f0_end", "wps", "art_wps", "n_pauses", "pause_med", "pause_p90", "lead", "tail", "tilt", "centroid", "hi2k", "roll95", "roll99"]
def agg(rows, keys=KEYS, f=np.nanmedian):
    out = {}
    for k in keys:
        v = [r[k] for r in rows if k in r and r[k] is not None and np.isfinite(r[k]) and not (k.startswith("f0") and r[k] == 0)]
        out[k] = float(f(v)) if v else float("nan")
    out["n"] = len(rows); return out
def table(res, label, kinds=None):
    rows = [(k.split("|")[1], v) for k, v in res.items() if k.startswith(label + "|") and "error" not in v]
    by = collections.defaultdict(list)
    for fn, v in rows:
        by[kind_of(fn)].append(v)
    by["ALL"] = [v for _, v in rows]
    return {k: agg(v) for k, v in by.items() if kinds is None or k in kinds}
if __name__ == "__main__":
    res = load(sys.argv[1]); labs = sorted({k.split("|")[0] for k in res})
    for lab in labs:
        print("==", lab)
        for kd, a in table(res, lab).items():
            print(f"{kd:5s} n={a['n']:3d} dur={a['dur']:.2f} f0={a['f0_med']:.0f} [{a['f0_p10']:.0f}-{a['f0_p90']:.0f}] rng={a['f0_range_st']:.1f}st end={a['f0_end']:.0f} wps={a['wps']:.2f} art={a['art_wps']:.2f} np={a['n_pauses']:.1f} pmed={a['pause_med']:.2f} lead={a['lead']:.2f} tail={a['tail']:.2f} rms={a['rms_db']:.1f} pk={a['peak_db']:.1f} nz={a['noise_db']:.0f} tilt={a['tilt']:.1f} cen={a['centroid']:.0f} hi2k={a['hi2k']:.3f} r95={a['roll95']:.0f} r99={a['roll99']:.0f}")

_tok = None
VOW = "aeiouɑɐɒæəɚɛɜɪɔʊʌɨʉɵœøɤᵻɝ"
def syllables(text):
    """syllable nuclei of the words as spoken (numbers expanded by espeak): runs of vowel symbols in the phonemes"""
    global _tok
    if _tok is None:
        from kokoro_onnx.tokenizer import Tokenizer; _tok = Tokenizer()
    ph = _tok.phonemize(text, "en-us"); n = 0; prev = False
    for ch in ph:
        v = ch in VOW
        if v and not prev: n += 1
        prev = v
    return max(n, 1)
def add_syllables(res):
    for k, v in res.items():
        if "error" in v or "syl" in v: continue
        t = v.get("text", ""); n = syllables(t) if t.strip() else 0
        v["syl"] = n; sp = max(v.get("span", 0), 0.05)
        v["sps"] = n / sp if n else 0
        g = np.array(v.get("gaps", [])); tot = sum(g[g >= 0.15]) if len(g) else 0
        v["art_sps"] = n / max(0.05, sp - tot) if n else 0
    return res
