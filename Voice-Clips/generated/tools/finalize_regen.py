"""finalize_regen.py <mods/voice-clips dir>: after regen_clips.py, rewrite pcm_sha256.csv (game and master files; the anthems keep their own) and the `length in seconds` column of clips.csv from the regenerated files' logged frames."""
import sys, csv, json, io, os
root = sys.argv[1]; LOG = "/workspace/voice-review/regen/results.jsonl"
res = {}
for l in open(LOG):
    r = json.loads(l); res[r["file"]] = r
rows = list(csv.DictReader(open(f"{root}/clips.csv", newline="", encoding="utf-8"))); head = list(rows[0].keys())
miss = sorted({r["game file"] for r in rows} - set(res)); assert not miss, miss[:5]
for r in rows: x = res[r["game file"]]; r["length in seconds"] = f"{x['frames'] / x['rate']:.2f}"
raw = open(f"{root}/clips.csv", "rb").read(); nl = "\r\n" if b"\r\n" in raw[:2000] else "\n"
with open(f"{root}/clips.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator=nl); w.writerow(head)
    for r in rows: w.writerow([r[h] for h in head])
out = []
for k, x in res.items():
    out.append((k, x["rate"], x["frames"], x["sha"], x["frames"] * 2 + 44, x["flac"]))
    if "master" in x: m = x["master"]; out.append((m["file"], m["rate"], m["frames"], m["sha"], m["frames"] * 2 + 44, m["flac"]))
out.sort()
with open(f"{root}/pcm_sha256.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator=nl); w.writerow(["file", "rate", "frames", "pcm sha256", "wav bytes", "flac bytes"]); w.writerows(out)
print(len(rows), "clips rows;", len(out), "files hashed;", "game files", len(res))
