import json, sys, os, re; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import landing
from resolve_util import fold
r = json.load(open("data/resolved.json")); ok = {}
ALIAS = {"Sandis Ozolins": "Sandis Ozolinsh", "Teodors Bļugers": "Teddy Blueger"}
for k, v in r.items():
    name, team = k.split("|"); name = ALIAS.get(name, name)
    if not v: continue
    d = landing(v[1]); fn, ln = fold(d["firstName"]["default"]), fold(d["lastName"]["default"])
    tf, tl = fold(name.split()[0]), fold(name.split()[-1])
    if not (tl in ln or ln in tl): continue
    if not (fn.startswith(tf[:2]) or tf.startswith(fn[:2])): continue
    seasons = {s["season"] for s in d.get("seasonTotals", [])}
    if team.startswith("OLY:") and not seasons & {20232024, 20242025, 20252026}: continue
    ok[k] = v[1]
json.dump(ok, open("data/player_ids.json", "w"), indent=0)
print(len(ok), "of", len(r), "validated; missing:", [k for k in r if k not in ok])
