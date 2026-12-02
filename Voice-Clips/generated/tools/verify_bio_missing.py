"""Second source for the draft, birth and height lines: NHL Records (records.nhl.com draft table) and the stats service's bios table,
against the player page the paragraph was written from."""
import json, re, sys, os; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import get, landing
from concurrent.futures import ThreadPoolExecutor
P = json.load(open("data/paragraphs_missing_final.json"))
def chk(item):
    clip, v = item; f = v["facts"]; pid = f["playerId"]; d = landing(pid); probs = []; txt = v["text"]
    kind = "goalie" if f["pos"] == "G" else "skater"
    m = re.search(r"(\w[\w. ]*?) drafted him (first overall|in the (\w+) round) in (\d{4})", txt)
    if m:
        rec = get(f"https://records.nhl.com/site/api/draft?cayenneExp=playerId={pid}")["data"]
        if not rec: probs.append("no NHL Records draft row")
        else:
            r = rec[0]
            if int(m.group(4)) != r["draftYear"]: probs.append(f"draft year text {m.group(4)} vs records {r['draftYear']}")
            if m.group(2) == "first overall" and r["overallPickNumber"] != 1: probs.append("first overall vs records " + str(r["overallPickNumber"]))
            if m.group(3):
                w = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7}.get(m.group(3))
                if w != r["roundNumber"]: probs.append(f"round text {m.group(3)} vs records {r['roundNumber']}")
            if f["draft"] and f["draft"]["teamAbbrev"] != r["triCode"]: probs.append(f"team {f['draft']['teamAbbrev']} vs records {r['triCode']}")
    b = get(f"https://api.nhle.com/stats/rest/en/{kind}/bios?cayenneExp=playerId={pid}")["data"]
    if not b: return clip, probs + ["no bios row"]
    b = b[0]
    m = re.search(r"born in ([^.]*?) in (\d{4})", txt)
    if m:
        if int(m.group(2)) != int(b["birthDate"][:4]): probs.append(f"birth year text {m.group(2)} vs bios {b['birthDate']}")
        city = m.group(1).split(",")[0]
        if city.lower().replace("é", "e")[:4] != b["birthCity"].lower().replace("é", "e")[:4]: probs.append(f"birth city text {city} vs bios {b['birthCity']}")
    m = re.search(r"He stands (\d) foot( (\d+))?", txt)
    if m:
        h = int(m.group(1)) * 12 + int(m.group(3) or 0)
        if h != b["height"]: probs.append(f"height text {h} vs bios {b['height']}")
    m = re.search(r"(shoots|catches) (left|right)", txt)
    if m and b.get("shootsCatches") != m.group(2)[0].upper(): probs.append(f"shoots text {m.group(2)} vs bios {b.get('shootsCatches')}")
    return clip, probs
with ThreadPoolExecutor(6) as ex: res = dict(ex.map(chk, P.items()))
bad = {k: v for k, v in res.items() if v}; json.dump(res, open("checks/verify_bio_missing.json", "w"), indent=0)
print(len(res), "checked;", len(bad), "with a mismatch"); [print(k, v) for k, v in bad.items()]
