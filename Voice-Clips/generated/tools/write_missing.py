"""Scouting paragraphs for the modern players that had no clip (the port's VOICE_COVERAGE list: set, team, player).
Same writer as write_paras.py (public NHL.com data, same style rules, same tip diversification); nothing is rewritten that already has a clip.
Output: data/paragraphs_missing.json  (clip -> text, kind, rows, facts incl. sources)."""
import csv, json, os, sys, re, collections; sys.path.insert(0, os.path.dirname(__file__))
import write_paras as W
from nhlapi import landing
LIST = sys.argv[1]
def merge_split_seasons(d):
    """a junior / college / European season split between two clubs of one league is one season: sum it (the page lists each club's part)"""
    d = json.loads(json.dumps(d)); by = collections.OrderedDict(); rest = []
    for s in d.get("seasonTotals", []):
        if s.get("leagueAbbrev") == "NHL" or s.get("gameTypeId", 2) != 2: rest.append(s); continue
        by.setdefault((s["season"], s["leagueAbbrev"]), []).append(s)
    for (season, lg), ss in by.items():
        if len(ss) == 1: rest.append(ss[0]); continue
        ss = sorted(ss, key=lambda x: -(x.get("gamesPlayed") or 0)); m = dict(ss[0])
        for k in ("gamesPlayed", "goals", "assists", "points", "pim"): m[k] = sum((x.get(k) or 0) for x in ss)
        m["teamName"] = {"default": " and ".join(x["teamName"]["default"] for x in ss)}; m["merged_from"] = len(ss); rest.append(m)
    d["seasonTotals"] = sorted(rest, key=lambda x: (x["season"], x.get("sequence", 0))); return d

RES = json.load(open("data/resolved_missing.json"))
miss = list(csv.DictReader(open(LIST)))
P = json.load(open("data/paragraphs.json"))
# the roster context (linemates) exactly as write_paras builds it, plus the new players (slot unknown)
for r in csv.DictReader(open(f"{W.M}/ron_barr_segacd_players.csv")):
    if r["slot"] != "COACH": W.ROSTER.setdefault((r["set"], r["team"]), []).append((r["player"], r["slot"]))
# tip usage so far: the closing sentence of every existing modern paragraph (so new tips balance against the old ones)
for v in P.values():
    if v["kind"] == "player" and v["rows"][0][0] in W.CUT and not v["rows"][0][0].startswith(("1993", "2026")):
        W.TIP_USE[v["text"].rsplit(". ", 1)[-1][:28]] += 1
SETABBR = {"2025-26 Opening Night": "OPE", "2025-26 Trade Deadline": "DEA", "Current": "CUR"}
out = collections.OrderedDict(); skipped = []; counter = collections.Counter(); byText = {}
for r in sorted(miss, key=lambda r: (list(SETABBR).index(r["set"]), r["team"], r["player"])):
    k = f"{r['player']}|{r['team']}"
    pid = RES[k][1]; d = merge_split_seasons(landing(pid))
    row = dict(r)
    text, facts = W.player_para(row, d)
    if not text: skipped.append((r["set"], r["team"], r["player"], "no season data before the set")); continue
    facts.update(playerId=str(pid), source=f"https://api-web.nhle.com/v1/player/{pid}/landing",
                 sources=[f"https://api-web.nhle.com/v1/player/{pid}/landing",
                          f"https://api.nhle.com/stats/rest/en/{'goalie' if d.get('position') == 'G' else 'skater'}/summary?limit=-1&cayenneExp=playerId={pid}%20and%20gameTypeId=2",
                          f"https://www.nhl.com/player/{pid}"])
    key = (r["set"], r["team"], text)
    if text in byText.get((r["set"], r["team"]), {}) : continue
    counter[(r["set"], r["team"])] += 1
    clip = f"{SETABBR[r['set']]}/{r['team']}X{counter[(r['set'], r['team'])]}.PCM"
    out[clip] = dict(player=r["player"], text=text, kind="player", rows=[[r["set"], r["team"], "X", r["player"]]], facts=facts)
    byText.setdefault((r["set"], r["team"]), {})[text] = clip
for c, v in out.items(): v["lines"] = W.wrap(v["text"]); v["words"] = len(v["text"].split()); v["fits"] = W.fits(v["text"])
json.dump(out, open("data/paragraphs_missing.json", "w"), indent=1, default=str)
json.dump(skipped, open("data/skipped_missing.json", "w"), indent=1)
bad = [c for c, v in out.items() if not v["fits"]]
print(len(out), "paragraphs;", len(skipped), "skipped;", len(bad), "outside the shape rules")
for c in bad: print(c, out[c]["words"], len(out[c]["lines"]), out[c]["text"])
for s in skipped: print("SKIP", s)
