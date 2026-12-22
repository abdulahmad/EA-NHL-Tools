import sys, os, csv, json, glob, re, numpy as np, soundfile as sf; sys.path.insert(0, os.path.dirname(__file__))
from checks import chain, fib_pack_unpack, bytepair8, sm7
from voice import write16, active_rms_db
M = "repo/Voice-Clips/missing"; O = "out"
P = json.load(open("data/paragraphs.json")); skipped = json.load(open("data/skipped.json"))
rows = []
for f in ("clips_short_rink-announcer.csv", "clips_short_highlights-host.csv", "clips_short_scouting-host.csv"):
    for r in csv.DictReader(open(f"{O}/{f}")): rows.append(dict(clip=r["clip"], role=r["role"], text=r["text said"], seconds=float(r["seconds"]), file=r["file"], asr=r.get("asr match", "")))
for clip, v in P.items():
    fn = clip.replace("/", "_").replace(".PCM", "") + ".wav"; p = f"{O}/scouting-host/game/{fn}"
    if os.path.exists(p): rows.append(dict(clip=clip, role="scouting-host", text=v["text"], seconds=round(sf.info(p).duration, 2), file=fn, asr=""))
with open(f"{O}/clips.csv", "w", newline="") as fo:
    w = csv.writer(fo); w.writerow(["clip", "role", "text said", "length in seconds", "file (master/ and game/)", "asr match"])
    for r in rows: w.writerow([r["clip"], r["role"], r["text"], f"{r['seconds']:.2f}", r["file"], r["asr"]])
have = {r["clip"] for r in rows}
# coverage: every row of every list
cov = []
for name, key in (("rink_announcer_95pc.csv", "clip"), ("ron_barr_95pc_highlights.csv", "clip"), ("ron_barr_segacd_teams.csv", "clip")):
    for r in csv.DictReader(open(f"{M}/{name}")): cov.append((name, r[key], r[key] in have))
pl = list(csv.DictReader(open(f"{M}/ron_barr_segacd_players.csv")))
for r in pl:
    c = r["clip"]; ok = c in P and os.path.exists(f"{O}/scouting-host/game/{c.replace('/', '_').replace('.PCM', '')}.wav") and os.path.exists(f"{O}/scouting-host/master/{c.replace('/', '_').replace('.PCM', '')}.wav") and os.path.exists(f"{O}/scouting-host/text/{c.replace('/', '_').replace('.PCM', '')}.txt")
    cov.append(("ron_barr_segacd_players.csv", c + " " + r["player"] + " (" + r["set"] + ")", ok))
miss = [c for c in cov if not c[2]]
print("coverage:", len(cov) - len(miss), "of", len(cov), "rows have a clip")
json.dump(miss, open("checks/missing_rows.json", "w"), indent=0)
# lengths vs the longest old clip of each kind
ref = {}
for d in glob.glob("reference/*/listing.csv"):
    for r in csv.DictReader(open(d)): k = r["clip"].split(".")[-1]; ref[k] = max(ref.get(k, 0), float(r["seconds"]))
over = [(r["clip"], r["seconds"], ref.get(r["clip"].split(".")[-1])) for r in rows if r["role"] != "scouting-host" and r["seconds"] > ref.get(r["clip"].split(".")[-1], 99)]
print("clips longer than the longest old clip of their kind:", over)
bad = [r["clip"] for r in rows if re.search(r"ron barr|bruce", r["text"], re.I)]
print("texts naming the original announcers:", bad)
