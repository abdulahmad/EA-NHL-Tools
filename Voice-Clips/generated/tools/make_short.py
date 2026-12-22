import sys, csv, os, json, re, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
from voice import *
L = f"{BASE}/repo/Voice-Clips/missing"; OUT = f"{BASE}/out"
SAY = {"Crypto.com": "Crypto dot com", "St. Louis": "Saint Louis", "T-Mobile": "T Mobile", "UBS": "U B S", "PPG": "P P G",
       "SAP Center": "S. A. P. Center", "TD Garden": "T D Garden", "Santagiulia": "Santa Julia", "Milano": "Milahno",
       "KeyBank": "Key Bank", "Czechia": "Checkia"}
def spoken(t):
    for a, b in SAY.items(): t = t.replace(a, b)
    return t
# soft target / hard max (the longest old clip of that kind)
LIM = {"TEA": (1.10, 1.58), "FRM": (1.70, 2.23), "PEN": (1.60, 1.86), "COR": (1.50, 2.14), "AWA": (1.31, 1.31), "HOM": (1.66, 1.66), "RNK": (2.30, 2.30), "PCM": (99, 99)}
def jobs():
    J = []
    for r in csv.DictReader(open(f"{L}/rink_announcer_95pc.csv")):
        c = r["clip"]; kind = c.split(".")[1]; say = r["say"]     # the list now holds the words exactly as said: "from Boston", "for roughing"
        if kind == "TEA": t = f"{say}."
        elif kind == "FRM": t = f"{say},"
        elif kind == "PEN": t = f"{say}."
        else: t = say[0].upper() + say[1:] + "."
        J.append(("rink-announcer", c, t, kind, r["set"] if "set" in r else r["sets"]))
    for r in csv.DictReader(open(f"{L}/ron_barr_95pc_highlights.csv")):
        c = r["clip"]; kind = c.split(".")[1]; t = r["say"]
        t = t + ("," if kind in ("AWA", "RNK") else ".")
        J.append(("highlights-host", c, t, kind, r["sets"]))
    for r in csv.DictReader(open(f"{L}/ron_barr_segacd_teams.csv")):
        if r["say"].startswith("(write it)"): continue
        J.append(("scouting-host", r["clip"], r["say"], "PCM", r["set"]))
    return J
RESPELL = {"Anaheim": ["Anaheim", "Anna-hime"], "Utah": ["Utah", "Yoo-taw"], "Czechia": ["Checkia", "Check-ee-uh"], "France": ["France", "Fraunce"]}
NOBANG = False
def variants(text):
    out = [text]
    for w, alts in RESPELL.items():
        if w in text: out = [text.replace(w, a) for a in alts]
    if text.endswith(".") and not NOBANG: out += [t[:-1] + "!" for t in out]
    return out
def score(text, heard):
    from difflib import SequenceMatcher
    n = lambda t: re.sub(r"[^a-z0-9]", "", t.lower().replace("st.", "saint"))
    return SequenceMatcher(None, n(text), n(heard)).ratio()
def render_best(role, clip, text, kind):
    from asr import transcribe
    soft, hard = LIM[kind]; base = ROLES[role]["speed"]; best = None
    for v in variants(text):
        for f in (1.0, 1.06, 1.12, 1.2, 1.3, 1.4):
            sp = base * f; tail = 0.3 if role == "rink-announcer" else (0.06 if kind in ("AWA", "RNK") else 0.12)
            a, sr = synth(role, spoken(v), sp)
            if len(text.split()) > 1 and kind != "PCM":   # gap widening is for the short two-word clips only
                from gaps import widen
                a, gi = widen(a, sr, spoken(v))
            m, g = process(role, a, sr, tail=tail); d = len(g) / ROLES[role]["rate"]
            if d > hard: continue
            write16("/tmp/take.wav", g, ROLES[role]["rate"]); h = transcribe("/tmp/take.wav")
            sc = score(text, h) - (0.05 if d > soft else 0)
            if best is None or sc > best[0] + 1e-6: best = (sc, m, g, d, sp, h, v)
            if sc >= (0.97 if f == 1.0 else 0.85): return best
    if best is None:
        m, g, d, sp = render(role, clip, text, kind); best = (0, m, g, d, sp, "", text)
    return best
def render(role, clip, text, kind):
    soft, hard = LIM[kind]; sp = ROLES[role]["speed"]; tail = 0.3 if role == "rink-announcer" else (0.12 if kind != "PCM" else 0.25)
    for i in range(12):
        a, sr = synth(role, spoken(text), sp); m, g = process(role, a, sr, tail=tail)
        d = len(g) / ROLES[role]["rate"]
        if d <= soft: break
        if d <= hard and i >= 3: break
        if role == "rink-announcer" and tail > 0.27: tail = 0.27
        else: sp *= 1.05
    return m, g, d, sp
sys.path.insert(0, os.path.dirname(__file__))
if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    pick = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
    rows = []
    for role, clip, text, kind, s in jobs():
        if only and role != only: continue
        if pick and clip not in pick: continue
        fn = clip.replace("/", "_").replace(".PCM", "") if kind == "PCM" else clip.replace("/", "_").replace(".", "_")
        globals()["NOBANG"] = kind == "HOM"
        sc, m, g, d, sp, heard, v = render_best(role, clip, text, kind)
        write16(f"{OUT}/{role}/master/{fn}.wav", m, 44100); write16(f"{OUT}/{role}/game/{fn}.wav", g, ROLES[role]["rate"])
        rows.append([clip, role, text, f"{d:.2f}", fn + ".wav", s, f"{sp:.2f}", LIM[kind][1], v, heard, f"{sc:.2f}"])
        print(role, clip, f"{d:.2f}", round(sp, 2), f"{sc:.2f}", "|", text, "|", heard, flush=True)
    with open(f"{OUT}/clips_short_{only or 'all'}{'_redo' if pick else ''}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["clip", "role", "text said", "seconds", "file", "set", "tts speed", "max old clip of kind", "tts input", "asr heard (game file)", "asr match"]); w.writerows(rows)
