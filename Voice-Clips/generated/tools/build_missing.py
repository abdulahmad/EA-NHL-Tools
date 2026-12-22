"""Joins the plan and the written paragraphs: one text per player and 'last season' (shared by the rows that have it), the rest reuse an
existing clip of the same player. Writes data/paragraphs_missing_final.json (clips to render, rows[] = every row that uses it) and
data/rows_missing.json (every missing row -> clip name, file, text, how it got there)."""
import csv, json, re, sys, unicodedata, collections
ASCII = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
fold = lambda s: re.sub(r"[^a-z0-9]", "", ASCII(s).lower())
SETABBR = {"2025-26 Opening Night": "OPE", "2025-26 Trade Deadline": "DEA", "Current": "CUR"}; ORDER = list(SETABBR)
CUT = {"2025-26 Opening Night": 20252026, "2025-26 Trade Deadline": 20252026, "Current": 20262027}
plan = json.load(open("data/plan_missing.json")); gen = json.load(open("data/paragraphs_missing.json"))
clips = list(csv.DictReader(open("port/mods/voice-clips/clips.csv")))
ros = collections.defaultdict(set)
for c in clips:
    if c["kind"] == "player": ros[(c["set"], c["team"])].add(fold(c["player"].split()[-1]))
genrow = {(v["rows"][0][0], v["rows"][0][1], v["player"]): (k, v) for k, v in gen.items()}
rows = sorted(plan, key=lambda r: (ORDER.index(r["set"]), r["team"], r["player"]))
cnt = collections.Counter(); final = collections.OrderedDict(); out = []; leader = {}
for r in rows:
    s, t, p = r["set"], r["team"], r["player"]; cnt[(s, t)] += 1
    clip = f"{SETABBR[s]}/{t}X{cnt[(s, t)]}.PCM"; fn = clip.replace("/", "_").replace(".PCM", ".wav")
    a = r["action"]
    if a and a[0] == "reuse":
        out.append(dict(set=s, team=t, player=p, clip=clip, file=a[2], text=a[3], how="reuse of " + a[1])); continue
    gk, gv = genrow[(s, t, p)]; text = gv["text"]
    lead = leader.get((fold(p), CUT[s]))
    if lead and s != "Current":
        lk = final[lead]
        names = {n for n in re.findall(r"[A-Z][a-z]+", lk["text"]) if fold(n) in ros[(lk["rows"][0][0], lk["rows"][0][1])] | ros[(s, t)]}
        if all(fold(n) in ros[(s, t)] or fold(n) == fold(p.split()[0]) for n in names):
            lk["rows"].append([s, t, "X", p]); out.append(dict(set=s, team=t, player=p, clip=clip, file=f"scouting-host/game/{lead.replace('/', '_').replace('.PCM', '.wav')}", text=lk["text"], how="same text as " + lead)); continue
    final[clip] = dict(player=p, text=text, kind="player", rows=[[s, t, "X", p]], facts=gv["facts"], clip_gen=gk)
    leader[(fold(p), CUT[s])] = clip
    out.append(dict(set=s, team=t, player=p, clip=clip, file=f"scouting-host/game/{fn}", text=text, how="new"))
json.dump(final, open("data/paragraphs_missing_final.json", "w"), indent=1, default=str); json.dump(out, open("data/rows_missing.json", "w"), indent=1)
print(len(out), "rows;", sum(1 for o in out if o["how"] == "new"), "new clips;", sum(1 for o in out if o["how"].startswith("same")), "share a new clip;", sum(1 for o in out if o["how"].startswith("reuse")), "reuse an existing clip")
