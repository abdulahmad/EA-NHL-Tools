"""Resolves the modern players still without a scouting clip to NHL player ids (public search + landing of nhl.com's API)."""
import csv, json, sys, os, re, unicodedata; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import search, landing
from concurrent.futures import ThreadPoolExecutor
SRC = sys.argv[1]
ASCII = lambda s: unicodedata.normalize("NFKD", s.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("ł", "l")).encode("ascii", "ignore").decode()
def fold(s): return re.sub(r"[^a-z]", "", ASCII(s).lower())
TEAMNAMES = json.load(open("data/teamnames.json"))
rows = list(csv.DictReader(open(SRC)))
SEASON = {"2025-26 Opening Night": 20252026, "2025-26 Trade Deadline": 20252026, "Current": 20262027}
people = {}
for r in rows: people.setdefault((r["player"], r["team"]), []).append(r)
def resolve(key):
    name, team = key; seasons = {SEASON[r["set"]] for r in people[key]}
    cands, seen = [], set()
    for q in (name, ASCII(name), ASCII(name).replace("-", " "), ASCII(name.split()[-1])):
        try: res = search(q)
        except Exception: continue
        for x in res:
            if x["playerId"] not in seen: seen.add(x["playerId"]); cands.append(x)
    cands = [x for x in cands if fold(x["name"]) == fold(name)] or [x for x in cands if fold(x["name"].split()[-1]) == fold(name.split()[-1])]
    best = None; names = set(TEAMNAMES.get(team, []))
    for c in cands[:12]:
        try: d = landing(c["playerId"])
        except Exception: continue
        score = 2 if fold(d["firstName"]["default"] + d["lastName"]["default"]) == fold(name) else 0
        for s in d.get("seasonTotals", []):
            if s["season"] in seasons or s["season"] in {x - 10001 for x in seasons}:
                score += 1
                if s.get("teamName", {}).get("default") in names: score += 3
        if best is None or score > best[0]: best = (score, c["playerId"], d["firstName"]["default"], d["lastName"]["default"])
    return key, best
with ThreadPoolExecutor(6) as ex: res = list(ex.map(resolve, people))
out = {f"{k[0]}|{k[1]}": v for k, v in res}
json.dump(out, open("data/resolved_missing.json", "w"), indent=0)
bad = [k for k, v in out.items() if v is None or v[0] < 4]
print(len(out), "people;", len(bad), "unresolved/weak"); print(bad)
