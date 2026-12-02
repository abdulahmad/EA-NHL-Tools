"""Checks every NHL number in the scouting paragraphs against NHL.com's stats service (api.nhle.com/stats/rest, a different service
from the player-page data the paragraphs were written from). 'Last season' = the last complete regular season before the set:
1993-94 sets -> 1992-93, 2025-26 Opening Night / Trade Deadline and 2026 Olympics -> 2024-25, Current (2026-27) -> 2025-26."""
import json, sys, os, re, collections; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import get
from concurrent.futures import ThreadPoolExecutor
P = json.load(open("data/paragraphs_missing_final.json"))
def rest(pid, kind):
    return get(f"https://api.nhle.com/stats/rest/en/{kind}/summary?limit=-1&cayenneExp=playerId={pid}%20and%20gameTypeId=2")["data"]
def check(item):
    clip, v = item; f = v["facts"]
    if v["kind"] != "player" or v["facts"].get("manual"): return clip, []   # hand-written from league pages: see data/manual_paragraphs.json
    pid = f["playerId"]; before = f["before"]; last = before - 10001; probs = []
    kind = "goalie" if f["pos"] == "G" else "skater"; rows = [r for r in rest(pid, kind) if r["seasonId"] < before]
    by = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        c = by[r["seasonId"]]; c["gp"] += r["gamesPlayed"]; c["g"] += r.get("goals", 0) or 0; c["p"] += r.get("points", 0) or 0
        c["pim"] += r.get("penaltyMinutes", 0) or 0; c["ppg"] += r.get("ppGoals", 0) or 0; c["w"] += r.get("wins", 0) or 0; c["so"] += r.get("shutouts", 0) or 0
        if kind == "goalie": c["sa"] += r.get("shotsAgainst", 0) or 0; c["sv"] += r.get("saves", 0) or 0; c["ga"] += r.get("goalsAgainst", 0) or 0; c["toi"] += r.get("timeOnIce", 0) or 0
    tot = sum(by.values(), collections.Counter())
    for k in (("gp",) if kind == "goalie" else ("gp", "g", "p")):
        if f.get(k) is not None and f[k] != tot[k]: probs.append(f"career {k}: text {f[k]} vs stats {tot[k]}")
    if kind == "goalie":
        for k in ("w", "so"):
            if f.get(k) is not None and f[k] != tot[k]: probs.append(f"career {k}: text {f[k]} vs stats {tot[k]}")
    if f.get("nhl_seasons") is not None and f["nhl_seasons"] != len(by): probs.append(f"seasons: text {f['nhl_seasons']} vs stats {len(by)}")
    ln = f.get("last_nhl")
    if ln:
        s = by.get(ln["season"])
        if not s: probs.append(f"no stats row for {ln['season']}")
        else:
            for k in (("gp",) if kind == "goalie" else ("gp", "g", "p", "pim")):
                if ln[k] != s[k]: probs.append(f"{ln['season']} {k}: text {ln[k]} vs stats {s[k]}")
            if kind == "goalie" and s["sa"] and ln.get("sv") is not None:
                if abs(round(ln["sv"] * 100, 1) - round(s["sv"] / s["sa"] * 100, 1)) > 0.1: probs.append(f"{ln['season']} sv%: text {ln['sv']*100:.1f} vs stats {s['sv']/s['sa']*100:.1f}")
            if kind == "goalie" and s["toi"] and ln.get("gaa") is not None and f"His goals against average was {ln['gaa']:.2f}" in v["text"]:
                if abs(ln["gaa"] - s["ga"] * 3600 / s["toi"]) > 0.015: probs.append(f"{ln['season']} gaa: text {ln['gaa']:.2f} vs stats {s['ga']*3600/s['toi']:.2f}")
    if f.get("ppg_last") is not None and by.get(last) and f["ppg_last"] != by[last]["ppg"]: probs.append(f"pp goals: text {f['ppg_last']} vs stats {by[last]['ppg']}")
    m = re.search(r"His best year was '(\d\d)-(\d\d), with (\d+) points", v["text"])
    if m:
        bs = max(by.items(), key=lambda kv: kv[1]["p"])
        if int(m.group(3)) != bs[1]["p"]: probs.append(f"best year: text {m.group(3)} vs stats {bs[1]['p']} ({bs[0]})")
    return clip, probs
with ThreadPoolExecutor(8) as ex: res = dict(ex.map(check, P.items()))
bad = {k: v for k, v in res.items() if v}
json.dump(bad, open("checks/verify_nhl_missing.json", "w"), indent=1)
print(len([k for k, v in P.items() if v["kind"] == "player" and not v["facts"].get("manual")]), "player paragraphs checked;", len(bad), "with a mismatch")
for k, v in list(bad.items())[:40]: print(k, v)
