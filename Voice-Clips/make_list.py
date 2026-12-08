#!/usr/bin/env python3
"""Lists the voice clips the NHL 94 Genesis C port's mods need but the original games don't have.

Reads the roster sets and (optionally) your own game files, and writes the CSVs in missing/. It writes names and the
words to say, never audio and never the games' own text. See README.md.

  python3 make_list.py --modern DIR --olympics FILE --season9394 FILE [--graph2 FILE] [--out missing]

  --modern      a folder with the modern roster sets as subfolders opening/, deadline/, current/ (the game's roster
                format: teams.csv, players.csv, goalies.csv, lines.csv; made by NHL94Genesis-C-Port tools/rosters-modern)
  --olympics    the 2026 Olympic rosters (country_code,pos,number,name,club)
  --season9394  NHL94Genesis-C-Port native/rosters9394.inc (the 1993-94 opening night and trade deadline sets)
  --graph2      NHL '94 Sega CD's GRAPH2.BIN, from your own disc: tells which 1993-94 starters Ron Barr already has a
                write-up for. Only first names are read from it; none of its text is written out.
"""
import argparse, csv, os, re, struct

# ---- the cartridge's 28 teams, in its order (the art slot a roster set's team plays as) --------------------------
CART = "ANH BOS BUF CGY CHI DAL DET EDM FLA HFD LA MTL NJ NYI NYR OTW PHI PIT QUE SJ STL TB TOR VAN WSH WPG ASE ASW".split()
PC95 = "ANA BOS BUF CGY CHI DAL DET EDM FLA HFD LA MTL NJ NYI NYR OTT PHI PIT QUE SJ STL TB TOR VAN WSH WPG ASE ASW".split()
SCD = ("ANAHEIM BOSTON BUFFALO CALGORY CHICAGO DALLAS DETROIT EDMONTON FLORIDA HARTFORD LAKINGS MONTREAL NJERSEY NEWYORK "
       "NYRANGER OTTAWA PHILLY PITTSBUR QUEBEC SANJOSE STLOUIS TAMPBAY TORONTO VANCUVER WASHINGT WINNIPEG ALLSTARE ALLSTARW").split()

# a modern team that plays as an old team's art slot but is a different team (city or name): the old clips say the wrong team
SAME_TEAM = {"ANA": "ANH", "BOS": "BOS", "BUF": "BUF", "CGY": "CGY", "CHI": "CHI", "DAL": "DAL", "DET": "DET", "EDM": "EDM",
             "FLA": "FLA", "LAK": "LA", "MTL": "MTL", "NJD": "NJ", "NYI": "NYI", "NYR": "NYR", "OTT": "OTW", "PHI": "PHI",
             "PIT": "PIT", "SJS": "SJ", "STL": "STL", "TBL": "TB", "TOR": "TOR", "VAN": "VAN", "WSH": "WSH", "WPG": "WPG"}
CHECK_BY_EAR = {"ANA": "95 PC's clips may say 'Mighty Ducks' (the name until 2006); the team is now the Anaheim Ducks"}

# where the rink is, when the team's name is a state or region (the .RNK line names the town), and names cut short in teams.csv
TOWN = {"CAR": "Raleigh", "COL": "Denver", "MIN": "Saint Paul", "UTA": "Salt Lake City", "FLA": "Sunrise", "TBL": "Tampa",
        "NJD": "Newark", "NYI": "Elmont", "NYR": "New York"}
ARENA = {"Benchmark International Ar": "Benchmark International Arena"}


def rnk(abbr, t):
    arena = ARENA.get(t["arena"], t["arena"])
    town = TOWN.get(abbr, t["city"])
    return arena if town.lower() in arena.lower() else f"{arena} in {town}"


OLYMPIC = {"CAN": "Canada", "CZE": "Czechia", "DEN": "Denmark", "FIN": "Finland", "FRA": "France", "GER": "Germany",
           "ITA": "Italy", "LAT": "Latvia", "SUI": "Switzerland", "SVK": "Slovakia", "SWE": "Sweden", "USA": "United States"}
def team_label(c, nm):
    """How the voices name an Olympic side: 'Team Canada', but 'the United States' (never 'Team United States')."""
    return "the United States" if c == "USA" else f"Team {nm}"


def poss(label):
    return label + ("'" if label.endswith("s") else "'s")


OLYMPIC_ARENA = "Milano Santagiulia Ice Hockey Arena"   # (the 2026 men's tournament's main rink; some games were at Milano Rho)

SETS = [("opening", "2025-26 Opening Night"), ("deadline", "2025-26 Trade Deadline"), ("current", "Current")]

# 95 PC rink announcer (XBRUCE2.VIV) and Ron Barr (XRBARR2.VIV) clip formats
RINK_FMT = "95 PC rink clip: 11025 Hz mono, 4-bit Fibonacci delta (2 samples a byte), in XBRUCE2.VIV"
BARR_FMT = "95 PC speech clip: 11025 Hz mono 8-bit, 47 FB byte-pair packed delta, in XRBARR2.VIV (copy in XBRUCE2.VIV)"
SCD_FMT = "Sega CD RF5C164 clip: 16276 Hz mono, sign-magnitude 8-bit, FF ends it (a .PCM file on the data track)"

# Ron Barr's Sega CD write-ups: a team's 7 paragraphs start at 0x26 + art * 7: the team, then C, RD, LD, G, LW, RW
# (src/scout.c: pos[] = { 1, 5, 6, 3, 2, 4 } for the matchups' C, LW, RW, LD, RD, G)
BIO_SLOT = {"C": 1, "RD": 2, "LD": 3, "G": 4, "LW": 5, "RW": 6}
SLOTS = ["C", "LW", "RW", "LD", "RD", "G"]


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def first(name): return name.split()[0].lower()


def last(name): return name.split()[-1].lower()


# ---- the Sega CD script: which first name each write-up is about -------------------------------------------------
def scd_bios(graph2):
    """{(art, slot): first name}; paragraphs counted as native/segacd.c scout_load counts them"""
    if not graph2: return {}
    b = open(graph2, "rb").read()
    lo, hi = struct.unpack(">II", b[:8])
    text = b[lo:hi] + b"\r\n"
    paras, i = [], 0
    while i < len(text):
        start = i
        while True:
            j = text.find(b"\r", i)
            if j < 0: j = len(text)
            i = j + 1
            if i < len(text) and text[i:i + 1] == b"\n":
                i += 1
                if i >= 3 and text[i - 3:i - 2] == b"!": continue
            break
        paras.append(text[start:i].decode("latin-1"))
    out = {}
    for art in range(28):
        for slot, k in BIO_SLOT.items():
            n = 0x26 + art * 7 + k
            if n < len(paras):
                words = [x.lower() for x in re.findall(r"[A-Za-z']+", paras[n])]
                if words: out[(art, slot)] = words
    return out


# ---- the 1993-94 sets from rosters9394.inc --------------------------------------------------------------------------
def season9394(path):
    src = open(path, encoding="utf-8").read()
    players = {}
    for m in re.finditer(r"static const struct season_player (s(\d)_(\w+))\[\] = \{(.*?)\n\};", src, re.S):
        players[m.group(1)] = [(p[0], int(p[1]), p[2]) for p in re.findall(r'\{ "([^"]+)", [^,]+, [^,]+, (\d+), \'(\w)\'', m.group(4))]
    table = src[src.index("season9394[2][28]"):]
    out = {}
    for si, block in enumerate(table.split("\n  },")[:2]):
        for m in re.finditer(r"\{ (\d+), (\d+), (\d+), \{ \{ ([\d, ]+) \}.*?(s\d_\w+) \},\s+/\* (\w+) \*/", block):
            line1 = [int(x) for x in m.group(4).split(",")]          # G LD RD LW C RW X, roster slots from 1
            pl = players[m.group(5)]
            pick = lambda k: pl[line1[k] - 1]
            out[(si, m.group(6))] = {"G": pick(0), "LD": pick(1), "RD": pick(2), "LW": pick(3), "C": pick(4), "RW": pick(5),
                                     "all": pl}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modern", required=True)
    ap.add_argument("--olympics", required=True)
    ap.add_argument("--season9394", required=True)
    ap.add_argument("--graph2")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "missing"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    modern = {}
    for key, label in SETS:
        d = os.path.join(a.modern, key)
        teams = rows(os.path.join(d, "teams.csv"))
        pl = {(r["team"], r["number"]): r for r in rows(os.path.join(d, "players.csv"))}
        gl = {(r["team"], r["number"]): dict(r, pos="G") for r in rows(os.path.join(d, "goalies.csv"))}
        lines = {r["team"]: r for r in rows(os.path.join(d, "lines.csv")) if r["line"] == "SC1"}
        modern[key] = (label, teams, pl, gl, lines)
    oly = rows(a.olympics)

    teams_any = {}
    for key, (label, teams, *_r) in modern.items():
        for t in teams: teams_any.setdefault(t["team"], t)

    # ---- 1. the 95 PC rink announcer -------------------------------------------------------------------------------
    rink = []
    for abbr, t in sorted(teams_any.items()):
        if abbr in SAME_TEAM and abbr not in CHECK_BY_EAR: continue
        note = CHECK_BY_EAR.get(abbr, f"new team (plays as the {t['art']} art slot, so today the voice says that team)")
        place, name = t["city"].replace("NY ", "New York "), t["nickname"]
        rink.append(["modern sets", abbr, f"{abbr}.TEA", f"{place}", "goal / penalty / penalty shot opener", note])
        rink.append(["modern sets", abbr, f"{abbr}.FRM", f"from {place}",
                     "three stars: 'first star, ___, number 9'",
                     note + "; the old .FRM clips say 'from Boston' (no team nickname, even for Anaheim)"])
    for c, nm in OLYMPIC.items():
        rink.append(["2026 Olympics", c, f"{c}.TEA", nm, "goal / penalty / penalty shot opener", "new team"])
        rink.append(["2026 Olympics", c, f"{c}.FRM", f"from {'the ' if c == 'USA' else ''}{nm}", "three stars", "new team"])
    rink.append(["all sets", "-", "FIGHTING.PEN", "for fighting", "penalty type after '5 minutes'",
                 "cartridge penalty 95 PC has no clip for (mods/pascript.c pen_clip says nothing today)"])
    rink.append(["all sets", "-", "INSTIGAT.PEN", "for instigating", "penalty type",
                 "the cartridge's 'Fight Instigator' penalty; 95 PC has no clip"])
    rink.append(["all sets", "-", "4MIN.COR", "four minutes", "double minor (RULE_PENALTIES)",
                 "optional: today it is said as '4' + 'minutes', which works"])
    with open(os.path.join(a.out, "rink_announcer_95pc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sets", "team", "clip", "say", "used in", "why"])
        w.writerows(rink)

    # ---- 2. Ron Barr's 95 PC highlight intro ("take you now to <rnk> highlights of game between <awa> and <hom>") ----
    barr = []
    for abbr, t in sorted(teams_any.items()):
        place = t["city"].replace("NY ", "New York ")
        full = f"the {place} {t['nickname']}" if not place.startswith("New York") else f"the New York {t['nickname']}"
        new = abbr not in SAME_TEAM
        why = "new team" if new else "the arena changed since 1994 (the old clip names the old rink: check by ear)"
        barr.append(["modern sets", abbr, f"{abbr}.RNK", rnk(abbr, t),
                     "where the game is: 'take you now to ___ highlights'", why])
        if new or abbr in CHECK_BY_EAR:
            note = "new team" if new else CHECK_BY_EAR[abbr]
            barr.append(["modern sets", abbr, f"{abbr}.AWA", full, "the away team, mid sentence", note])
            barr.append(["modern sets", abbr, f"{abbr}.HOM", full, "the home team, ends the sentence (falling)", note])
    barr.append(["2026 Olympics", "-", "OLY.RNK", f"{OLYMPIC_ARENA} in Milan", "where the game is", "neutral site: one clip for every game"])
    for c, nm in OLYMPIC.items():
        barr.append(["2026 Olympics", c, f"{c}.AWA", team_label(c, nm), "the away team, mid sentence", "new team"])
        barr.append(["2026 Olympics", c, f"{c}.HOM", team_label(c, nm), "the home team, ends the sentence", "new team"])
    with open(os.path.join(a.out, "ron_barr_95pc_highlights.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sets", "team", "clip", "say", "used in", "why"])
        w.writerows(barr)

    # ---- 3. Ron Barr's Sega CD welcome and team write-ups ----------------------------------------------------------
    welcome = []
    for key, (label, teams, *_r) in modern.items():
        for t in teams:
            if key == SETS[0][0]:                                    # (the welcome names the arena: the same in all three sets)
                welcome.append(["modern sets", t["team"], f"NOW/{t['team']}.PCM",
                                            f"Welcome to a sold out {ARENA.get(t['arena'], t['arena'])}, home of the {t['nickname']}.", "welcome (paragraph 1A)"])
            welcome.append([label, t["team"], f"{key.upper()[:3]}/{t['team']}T.PCM",
                            f"(write it) {t['city']} {t['nickname']}: a 5 to 7 line team write-up for {label}", "team write-up (art x 7 + 26h)"])
    for c, nm in OLYMPIC.items():
        welcome.append(["2026 Olympics", c, f"OLY/{c}.PCM", f"Welcome to a sold out {OLYMPIC_ARENA}, for {poss(team_label(c, nm))} game in the Olympic tournament.", "welcome"])
        welcome.append(["2026 Olympics", c, f"OLY/{c}T.PCM", f"(write it) {team_label(c, nm)[0].upper() + team_label(c, nm)[1:]}: a 5 to 7 line write-up of the 2026 Olympic team", "team write-up"])
    with open(os.path.join(a.out, "ron_barr_segacd_teams.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "team", "clip", "say", "paragraph"])
        w.writerows(welcome)

    # ---- 4. Ron Barr's Sega CD player write-ups: the six matchup starters of each team ----------------------------
    bios = scd_bios(a.graph2)
    s94 = season9394(a.season9394)
    out, have, need = [], 0, 0
    for si, label in enumerate(["1993-94 Opening Night", "1993-94 Trade Deadline"]):
        for art, abbr in enumerate(CART):
            T = s94.get((si, abbr))
            if not T: continue
            for slot in SLOTS:
                name, num, _pos = T[slot]
                status = "needs a write-up"
                if bios:
                    about = lambda ws: first(name) in ws[:12] or last(name) in ws     # (the write-up opens with his first name)
                    here = [sl for sl in SLOTS if (art, sl) in bios and about(bios[(art, sl)])]
                    if slot in here: status = "has one (same slot)"
                    elif here: status = f"has one (the {here[0]} paragraph: the port must pick by player, not by slot)"
                    else:
                        moved = [CART[x] for (x, sl), ws in bios.items() if x != art and first(name) in ws[:12] and last(name) in ws]
                        if moved: status = f"has one with {moved[0]} (it may name that team)"
                else: status = "unknown (no --graph2)"
                if status.startswith("has one (same"): have += 1
                else: need += 1
                # both 1993-94 sets share the folder and the slot names, so the Trade Deadline clip gets its own name
                out.append([label, abbr, slot, num, name, status,
                            f"{label[:7]}/{abbr}{slot}{'_TD' if label.endswith('Trade Deadline') else ''}.PCM"])
    for key, (label, teams, pl, gl, lines) in modern.items():
        for t in teams:
            L = lines.get(t["team"])
            if not L: continue
            for slot in SLOTS:
                n = L[slot]
                r = gl.get((t["team"], n)) if slot == "G" else pl.get((t["team"], n))
                out.append([label, t["team"], slot, n, r["name"] if r else "?", "needs a write-up", f"{key.upper()[:3]}/{t['team']}{slot}.PCM"])
    coaches = []
    for r in oly:
        if r["pos"] == "COACH":     # a coach is not one of the six starters; his old clip name (OLY/CAN.PCM) clashed with the welcome
            coaches.append(["2026 Olympics", r["country_code"], r["name"], f"OLY/{r['country_code']}COACH.PCM",
                            "optional: a coach never starts a matchup, so the scouting report has no use for this clip today"])
            continue
        out.append(["2026 Olympics", r["country_code"], r["pos"], r["number"], r["name"],
                    "needs a write-up if he starts (the Olympic set's lines pick 6 of the team's players)", f"OLY/{r['country_code']}{r['number']}.PCM"])
    with open(os.path.join(a.out, "ron_barr_segacd_coaches_optional.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "team", "coach", "clip", "note"])
        w.writerows(coaches)
    with open(os.path.join(a.out, "ron_barr_segacd_players.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "team", "slot", "number", "player", "status", "clip"])
        w.writerows(out)
    print(f"rink announcer {len(rink)}, Ron Barr 95 PC {len(barr)}, Sega CD teams {len(welcome)}, Sega CD players {len(out)}"
          f" (1993-94: {have} already voiced, {need} not)")


main()
