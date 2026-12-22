"""Second, independent check of the modern paragraphs' NHL numbers against hockey-reference.com player pages (rate limited)."""
import json, re, os, sys, time, unicodedata, urllib.request, collections
P = json.load(open("data/paragraphs_missing_final.json")); C = "data/hrcache"; os.makedirs(C, exist_ok=True)
def fetch(url):
    fn = os.path.join(C, re.sub(r"[^a-z0-9]", "_", url.lower())[-120:])
    if os.path.exists(fn): return open(fn, errors="ignore").read()
    for i in range(3):
        try:
            s = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8", "ignore"); time.sleep(3.2)
            open(fn, "w").write(s); return s
        except urllib.error.HTTPError as e:
            time.sleep(3.2)
            if e.code == 404: open(fn, "w").write(""); return ""
            if e.code == 429: time.sleep(60)
        except Exception: time.sleep(5)
    return ""
def asc(s): return unicodedata.normalize("NFKD", s.replace("ø", "o")).encode("ascii", "ignore").decode()
def rows(html):
    out = {}
    for m in re.finditer(r'<tr[^>]*id="(player_stats|goalie_stats)\.(\d{4})"[^>]*>(.*?)</tr>', html, re.S):
        cells = {k: re.sub("<[^>]+>", "", v) for k, v in re.findall(r'data-stat="([a-z_]+)"[^>]*>(.*?)</t[dh]>', m.group(3))}
        yid = cells.get("year_id", ""); tm = cells.get("team_name_abbr", "")
        if not yid or re.match(r"\dTM|TOT", tm or "") is None and yid in out and False: pass
        out.setdefault(yid, []).append(cells)
    return out
def season_cells(r, yid):
    cs = r.get(yid, [])
    tot = [c for c in cs if re.match(r"\d+TM|TOT", c.get("team_name_abbr", ""))]
    return tot[0] if tot else (cs[0] if len(cs) == 1 else None)
def num(x):
    try: return float(x)
    except Exception: return None
OVR = {"Voronkov": "v/vorondi", "Marchessault": "a/audymjo", "Riemsdyk": "v/vanritr", "Novak": "n/novakth", "Compher": "c/comphj.", "Lilleberg": "l/lillee","Stutzle": "s/stutzti", "Stützle": "s/stutzti", "DeAngelo": "d/deangan", "Chinakhov": "c/chinaeg", "Moser": "m/moserja", "Peterka": "p/peterjo", "Ek": "e/eriksjo", "Bertschy": "b/bertsch", "Costa": "d/dacosst"}
def candidates(first, last):
    if last in OVR: return [f"https://www.hockey-reference.com/players/{OVR[last]}{n:02d}.html" for n in range(1, 4)]
    l = re.sub(r"[^a-z]", "", asc(last).lower())[:5]; f = re.sub(r"[^a-z]", "", asc(first).lower())[:2]
    return [f"https://www.hockey-reference.com/players/{l[0]}/{l}{f}{n:02d}.html" for n in range(1, 5)]
def yid(season): return f"{str(season)[:4]}-{str(season)[6:8]}"
res = {}; todo = [(c, v) for c, v in P.items() if v["kind"] == "player" and not v["facts"].get("manual") and not c.startswith("1993") and (v["facts"].get("gp") or 0) > 0]
todo = [t for t in todo if t[0] in {"OPE/CBJX2.PCM","OPE/NSHX3.PCM","OPE/TBLX2.PCM","DEA/DETX1.PCM","DEA/WSHX1.PCM","CUR/PITX3.PCM"}]
if len(sys.argv) > 1: todo = todo[: int(sys.argv[1])]
seen = {}
for i, (clip, v) in enumerate(todo):
    f = v["facts"]; name = v["rows"][0][3]; first, last = name.split()[0], " ".join(name.split()[1:])
    key = f["playerId"]
    if key not in seen:
        page = None
        for u in candidates(first, last.split()[-1] if " " in last else last):
            h = fetch(u)
            if not h: break
            r = rows(h); ln = f.get("last_nhl")
            if ln and season_cells(r, yid(ln["season"])) and int(num(season_cells(r, yid(ln["season"])).get("games") or season_cells(r, yid(ln["season"])).get("goalie_games")) or -1) == ln["gp"]: page = (u, r); break
        seen[key] = page
    page = seen[key]; probs = []
    if not page: res[clip] = ["not found on hockey-reference"]; continue
    u, r = page; ln = f.get("last_nhl"); c = season_cells(r, yid(ln["season"]))
    if f["pos"] == "G":
        sv = num(c.get("save_pct") or c.get("save_pct_goalie")); 
        if sv is not None and ln.get("sv") and abs(sv - ln["sv"]) > 0.0015: probs.append(f"sv {ln['sv']:.3f} vs HR {sv}")
    else:
        for k, hk in (("g", "goals"), ("p", "points")):
            if num(c.get(hk)) is not None and int(num(c.get(hk))) != ln[k]: probs.append(f"{yid(ln['season'])} {k} {ln[k]} vs HR {c.get(hk)}")
        ts = f.get("tip_season") or {}; tip = re.split(r"(?<=[.!?])\s+", v["text"])[-1]
        for k, hk, word in (("shots", "shots", "shots"), ("gwg", "goals_gw", "game-winning"), ("shg", "goals_sh", "shorthanded"), ("pm", "plus_minus", "plus "), ("a", "assists", "assists")):
            if word in tip and ts.get(k) is not None and num(c.get(hk)) is not None and int(num(c[hk])) != ts[k]: probs.append(f"tip {k} {ts[k]} vs HR {c[hk]}")
        if "power play points" in tip or "points came on the power play" in tip:
            hp = (num(c.get("goals_pp")) or 0) + (num(c.get("assists_pp")) or 0)
            if c.get("assists_pp") not in (None, "") and int(hp) != ts.get("ppp"): probs.append(f"tip ppp {ts.get('ppp')} vs HR {int(hp)}")
        if f.get("ppg_last") is not None and num(c.get("goals_pp")) is not None and int(num(c["goals_pp"])) != f["ppg_last"]: probs.append(f"ppg {f['ppg_last']} vs HR {c['goals_pp']}")
        # career through the cutoff
        tg = tp = tgp = 0
        for y, cs in r.items():
            if not re.match(r"\d{4}-\d\d$", y) or int(y[:4]) * 10000 + int(y[:4]) + 1 >= f["before"]: continue
            cc = season_cells(r, y)
            if cc and cc.get("lg_id", "NHL") == "NHL": tgp += int(num(cc.get("games") or cc.get("goalie_games")) or 0); tg += int(num(cc.get("goals")) or 0); tp += int(num(cc.get("points")) or 0)
        if tgp and (tgp, tp) != (f["gp"], f["p"]): probs.append(f"career gp/p {f['gp']}/{f['p']} vs HR {tgp}/{tp}")
    res[clip] = probs or ["ok"]
    if i % 25 == 0: print(i, clip, res[clip], flush=True)
json.dump(res, open("checks/verify_hr_missing2.json", "w"), indent=0)
c = collections.Counter("ok" if v == ["ok"] else ("not found" if v == ["not found on hockey-reference"] else "mismatch") for v in res.values()); print(c)
for k, v in res.items():
    if v not in (["ok"], ["not found on hockey-reference"]): print(k, v)
