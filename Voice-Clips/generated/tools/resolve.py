import csv, json, sys, os, unicodedata, re; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import search, landing
from concurrent.futures import ThreadPoolExecutor
L = "repo/Voice-Clips/missing/ron_barr_segacd_players.csv"
NAT = {"CAN": "CAN", "CZE": "CZE", "DEN": "DNK", "FIN": "FIN", "FRA": "FRA", "GER": "DEU", "ITA": "ITA", "LAT": "LVA", "SUI": "CHE", "SVK": "SVK", "SWE": "SWE", "USA": "USA"}
# roster team codes -> NHL API abbreviations used in seasonTotals teamName is a name; compare by abbrev via search 'lastTeamAbbrev' not reliable for history
ASCII = lambda s: unicodedata.normalize("NFKD", s.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("ł", "l")).encode("ascii", "ignore").decode()
def fold(s): return re.sub(r"[^a-z]", "", ASCII(s).lower())
NATNAME = {"CAN": "Canada", "CZE": "Czechia", "DEN": "Denmark", "FIN": "Finland", "FRA": "France", "GER": "Germany", "ITA": "Italy", "LAT": "Latvia", "SUI": "Switzerland", "SVK": "Slovakia", "SWE": "Sweden", "USA": "USA"}
rows = [r for r in csv.DictReader(open(L)) if r["slot"] != "COACH"]
people = {}
for r in rows:
    key = (r["player"], r["team"] if not r["set"].startswith("2026") else "OLY:" + r["team"])
    people.setdefault(key, []).append(r)
def season_of(setname): return {"1993-94 Opening Night": 19931994, "1993-94 Trade Deadline": 19931994, "2025-26 Opening Night": 20252026,
                                "2025-26 Trade Deadline": 20252026, "Current": 20262027, "2026 Olympics": 20252026}[setname]
TEAMNAMES = json.load(open("data/teamnames.json"))
ASCII = lambda s: unicodedata.normalize("NFKD", s.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("ł", "l")).encode("ascii", "ignore").decode()
ALIAS = {"Sandis Ozolins": "Sandis Ozolinsh", "Teodors Bļugers": "Teddy Blueger"}
def candidates(name):
    name = ALIAS.get(name, name)
    c, seen = [], set()
    for q in (name, ASCII(name), ASCII(name).replace("-", " "), ASCII(name.split()[-1])):
        for x in search(q):
            if x["playerId"] not in seen: seen.add(x["playerId"]); c.append(x)
    return [x for x in c if fold(x["name"]) == fold(name)] or [x for x in c if fold(x["name"].split()[-1]) == fold(name.split()[-1])]
def resolve(key):
    name, team = key; rs = people[key]; seasons = {season_of(r["set"]) for r in rs}
    best = None
    for c in candidates(name)[:12]:
        try: d = landing(c["playerId"])
        except Exception: continue
        score = 0
        if fold(d["firstName"]["default"] + d["lastName"]["default"]) in (fold(name), fold(ALIAS.get(name, name))): score += 2
        tots = [s for s in d.get("seasonTotals", []) if s.get("leagueAbbrev") == "NHL" and s.get("gameTypeId") == 2]
        if team.startswith("OLY:"):
            if d.get("birthCountry") == NAT[team[4:]]: score += 3
            elif any(x.get("teamName", {}).get("default") == NATNAME[team[4:]] for x in d.get("seasonTotals", [])): score += 3
            if any(s["season"] in (20242025, 20252026) for s in d.get("seasonTotals", [])): score += 1
        else:
            names = set(TEAMNAMES.get(team, []))
            for s in d.get("seasonTotals", []):
                if s["season"] in seasons or s["season"] in {x - 10001 for x in seasons} or s["season"] in {x + 10001 for x in seasons}:
                    score += 1
                    if s.get("teamName", {}).get("default") in names: score += 3
        if best is None or score > best[0]: best = (score, c["playerId"], d["firstName"]["default"], d["lastName"]["default"])
    return key, best
with ThreadPoolExecutor(8) as ex: res = list(ex.map(resolve, people))
out = {f"{k[0]}|{k[1]}": v for k, v in res}
json.dump(out, open("data/resolved.json", "w"), indent=0)
bad = [k for k, v in out.items() if v is None or v[0] < 4]
print(len(out), "people;", len(bad), "unresolved/weak"); print(bad[:80])
