"""Which of the missing rows can share a clip that already exists (same player, same 'last season', so the same facts) and which need
a new paragraph and render. A text is only shared when it names no teammate that is missing from the new row's team roster."""
import csv, json, re, sys, unicodedata, collections
ASCII = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
fold = lambda s: re.sub(r"[^a-z0-9]", "", ASCII(s).lower())
CUT = {"2025-26 Opening Night": 20252026, "2025-26 Trade Deadline": 20252026, "Current": 20262027}
miss = list(csv.DictReader(open(sys.argv[1])))
clips = list(csv.DictReader(open("out/clips_port.csv"))) if False else list(csv.DictReader(open("port/mods/voice-clips/clips.csv")))
pl = [c for c in clips if c["kind"] == "player" and c["set"] in CUT]
ros = collections.defaultdict(list)
for c in pl: ros[(c["set"], c["team"])].append(c["player"])
gen = json.load(open("data/paragraphs_missing.json"))
gen_by_row = {tuple(v["rows"][0][:1] + v["rows"][0][1:2] + [v["player"]]): (k, v) for k, v in gen.items()}
plan = []
for m in miss:
    s, t, p = m["set"], m["team"], m["player"]
    action = None
    if s != "Current":
        other = [c for c in pl if c["set"] != s and c["set"] != "Current" and fold(c["player"]) == fold(p)]
        for c in other:
            names = {n for q in ros[(c["set"], c["team"])] for n in (fold(q.split()[-1]),) if q != p}
            txt = fold(c["text said"])
            named = {n for n in names if len(n) > 3 and n in txt}
            ok = all(any(n == fold(q.split()[-1]) for q in ros[(s, t)]) for n in named)
            if ok: action = ("reuse", c["clip"], c["game file"], c["text said"]); break
            else: action = ("render", "teammate named in " + c["clip"]) 
    plan.append((m, action))
n = collections.Counter(a[0] if a else "render" for _, a in plan); print(n)
json.dump([dict(set=m["set"], team=m["team"], player=m["player"], action=list(a) if a else None) for m, a in plan], open("data/plan_missing.json", "w"), indent=0)
for m, a in plan:
    if a and a[0] == "render": print("note", m["set"], m["team"], m["player"], a)
