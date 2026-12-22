"""Writes the Sega CD scouting paragraphs from public NHL data (api-web.nhle.com / api.nhle.com), never from game text.
Every number in a paragraph comes from the API record saved beside it (data/facts/<clip>.json)."""
import csv, json, os, sys, re, hashlib, textwrap, collections; sys.path.insert(0, os.path.dirname(__file__))
from nhlapi import get, landing
M = "repo/Voice-Clips/missing"; os.makedirs("data/facts", exist_ok=True)
IDS = json.load(open("data/player_ids.json"))
MANUAL = json.load(open("data/manual_paragraphs.json"))
CUT = {"1993-94 Opening Night": 19931994, "1993-94 Trade Deadline": 19931994, "2025-26 Opening Night": 20252026,
       "2025-26 Trade Deadline": 20252026, "Current": 20262027, "2026 Olympics": 20252026}
NATION = {"CAN": "Canada", "CZE": "Czechia", "DEN": "Denmark", "FIN": "Finland", "FRA": "France", "GER": "Germany", "ITA": "Italy",
          "LAT": "Latvia", "SUI": "Switzerland", "SVK": "Slovakia", "SWE": "Sweden", "USA": "the United States"}
AWARD_SHORT = {"Hart Memorial Trophy": "the Hart Trophy as league MVP", "Art Ross Trophy": "the Art Ross Trophy as the scoring leader",
  "Vezina Trophy": "the Vezina Trophy", "James Norris Memorial Trophy": "the Norris Trophy", "Calder Memorial Trophy": "the Calder Trophy as top rookie",
  "Conn Smythe Trophy": "the Conn Smythe Trophy", "Ted Lindsay Award": "the Ted Lindsay Award", "Lester B. Pearson Award": "the Pearson Award",
  "Maurice \"Rocket\" Richard Trophy": "the Rocket Richard Trophy as top goal scorer", "Frank J. Selke Trophy": "the Selke Trophy as best defensive forward",
  "Lady Byng Memorial Trophy": "the Lady Byng Trophy", "William M. Jennings Trophy": "the Jennings Trophy", "Bill Masterton Memorial Trophy": "the Masterton Trophy",
  "King Clancy Memorial Trophy": "the King Clancy Trophy", "Stanley Cup": "the Stanley Cup", "Mark Messier Leadership Award": "the Messier Leadership Award"}
TEAM = {"ANA": "Anaheim", "BOS": "Boston", "BUF": "Buffalo", "CGY": "Calgary", "CAR": "Carolina", "CHI": "Chicago", "COL": "Colorado", "CBJ": "Columbus",
  "DAL": "Dallas", "DET": "Detroit", "EDM": "Edmonton", "FLA": "Florida", "LAK": "Los Angeles", "MIN": "Minnesota", "MTL": "Montreal", "NSH": "Nashville",
  "NJD": "New Jersey", "NYI": "the Islanders", "NYR": "the Rangers", "OTT": "Ottawa", "PHI": "Philadelphia", "PIT": "Pittsburgh", "SJS": "San Jose",
  "SEA": "Seattle", "STL": "St. Louis", "TBL": "Tampa Bay", "TOR": "Toronto", "UTA": "Utah", "VAN": "Vancouver", "VGK": "Vegas", "WSH": "Washington",
  "WPG": "Winnipeg", "HFD": "Hartford", "QUE": "Quebec", "MNS": "Minnesota", "ATL": "Atlanta", "ARI": "Arizona", "PHX": "Phoenix", "WIN": "Winnipeg",
  "AFM": "Atlanta", "CLR": "Colorado", "KCS": "Kansas City", "CLE": "Cleveland"}
COUNTRY = {"CAN": "Canada", "USA": "", "SWE": "Sweden", "FIN": "Finland", "CZE": "Czechia", "SVK": "Slovakia", "RUS": "Russia", "DEU": "Germany",
  "CHE": "Switzerland", "LVA": "Latvia", "DNK": "Denmark", "FRA": "France", "ITA": "Italy", "AUT": "Austria", "NOR": "Norway", "BLR": "Belarus",
  "UKR": "Ukraine", "KAZ": "Kazakhstan", "SVN": "Slovenia", "GBR": "Britain", "AUS": "Australia", "POL": "Poland", "LTU": "Lithuania", "NLD": "the Netherlands"}
RANK = ["Hart Memorial Trophy", "Stanley Cup", "Art Ross Trophy", "James Norris Memorial Trophy", "Vezina Trophy", "Conn Smythe Trophy",
        "Maurice \"Rocket\" Richard Trophy", "Ted Lindsay Award", "Lester B. Pearson Award", "Calder Memorial Trophy", "Frank J. Selke Trophy",
        "William M. Jennings Trophy", "Lady Byng Memorial Trophy", "Bill Masterton Memorial Trophy", "King Clancy Memorial Trophy", "Mark Messier Leadership Award"]
def years_list(ys):
    ys = [end_year(y) for y in sorted(set(ys))]
    return ys[0] if len(ys) == 1 else ", ".join(ys[:-1]) + " and " + ys[-1]
PLURAL = {"Hart Memorial Trophy": "Hart Trophies as MVP", "Art Ross Trophy": "Art Ross Trophies as scoring leader", "Vezina Trophy": "Vezina Trophies",
  "James Norris Memorial Trophy": "Norris Trophies", "Conn Smythe Trophy": "Conn Smythe Trophies", "Stanley Cup": "Stanley Cups",
  "Maurice \"Rocket\" Richard Trophy": "Rocket Richard Trophies", "Ted Lindsay Award": "Ted Lindsay Awards", "Frank J. Selke Trophy": "Selke Trophies",
  "William M. Jennings Trophy": "Jennings Trophies", "Lady Byng Memorial Trophy": "Lady Byng Trophies", "Lester B. Pearson Award": "Pearson Awards"}
def award_sentences(aw):
    """The one or two most notable trophies, each with every year it was won, merged into one sentence."""
    by = collections.defaultdict(set)
    for t, s in aw:
        t = t.replace("\u201c", '"').replace("\u201d", '"')
        if t in AWARD_SHORT: by[t].add(s)
    top = sorted(by, key=lambda t: RANK.index(t) if t in RANK else 99)[:2]
    if not top: return []
    def one(t, lead):
        n = len(by[t]); name = AWARD_SHORT[t]
        if n == 1: return f"{lead}won {name} in {years_list(by[t])}"
        return f"{lead}{num(n)} {PLURAL.get(t, name)}, in {years_list(by[t])}"
    lead1 = "He has " if len(by[top[0]]) > 1 else "He "
    if len(top) == 1: return [one(top[0], lead1) + "."]
    t1, t2 = top
    if by[t1] == by[t2]:
        return [f"He won both {AWARD_SHORT[t1]} and {AWARD_SHORT[t2]} in {years_list(by[t1])}."]
    s2 = one(t2, "" if len(by[t2]) > 1 else "")
    if len(by[t2]) == 1: s2 = s2  # "won X in 'yy"
    out = one(t1, lead1) + ", and " + s2 + "."
    if len(by[t1]) == 1 and len(by[t2]) > 1: out = f"He won {AWARD_SHORT[t1]} in {years_list(by[t1])}, and has {num(len(by[t2]))} {PLURAL.get(t2, AWARD_SHORT[t2])}, in {years_list(by[t2])}."
    if len(by[t1]) == 1 and len(by[t2]) == 1: out = f"He won {AWARD_SHORT[t1]} in {years_list(by[t1])} and {AWARD_SHORT[t2]} in {years_list(by[t2])}."
    if len(by[t1]) > 1 and len(by[t2]) == 1: out = one(t1, lead1) + f", and won {AWARD_SHORT[t2]} in {years_list(by[t2])}."
    if len(out.split()) > 34: out = one(t1, lead1) + "."
    return [out]
def yr(season): return f"{str(season)[2:4]}-{str(season)[6:8]}"   # 20242025 -> 24-25
def spoken_season(season): return f"'{str(season)[2:4]}-{str(season)[6:8]}"   # 19921993 -> '92-93
def end_year(season): return f"'{str(season)[6:8]}"                              # the year a season's trophy was won
def pick(key, opts): return opts[int(hashlib.md5(key.encode()).hexdigest(), 16) % len(opts)]
def num(n):
    words = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    return words[n] if 0 <= n <= 20 else str(n)
def ordinal(n): return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh"}.get(n, f"{n}th")
def nhl_regular(d, before):
    return [s for s in d.get("seasonTotals", []) if s.get("leagueAbbrev") == "NHL" and s.get("gameTypeId") == 2 and s["season"] < before]
def rest_rows(pid, goalie):
    return get(f"https://api.nhle.com/stats/rest/en/{'goalie' if goalie else 'skater'}/summary?limit=-1&cayenneExp=playerId={pid}%20and%20gameTypeId=2")["data"]
def rest_seasons(pid, goalie, before):
    by = collections.OrderedDict()
    for r in sorted(rest_rows(pid, goalie), key=lambda r: r["seasonId"]):
        if r["seasonId"] >= before: continue
        b = by.setdefault(r["seasonId"], dict(season=r["seasonId"], teams=[], gp=0, g=0, a=0, p=0, pim=0, w=0, so=0, ppg=0, sa=0, saves=0, ga=0, toi=0,
                                              shots=0, shg=0, gwg=0, pm=0, ppp=0, toisum=0, fo=None, l=0, gs=0))
        if not goalie:
            b["shots"] += r.get("shots") or 0; b["shg"] += r.get("shGoals") or 0; b["gwg"] += r.get("gameWinningGoals") or 0
            b["pm"] += r.get("plusMinus") or 0; b["ppp"] += r.get("ppPoints") or 0
            if r.get("timeOnIcePerGame"): b["toisum"] += r["timeOnIcePerGame"] * r["gamesPlayed"]
            if r.get("faceoffWinPct") is not None: b["fo"] = r["faceoffWinPct"]
        else: b["l"] += r.get("losses") or 0; b["gs"] += r.get("gamesStarted") or 0
        b["teams"] += (r.get("teamAbbrevs") or "").split(","); b["gp"] += r["gamesPlayed"]
        for k, kk in (("g", "goals"), ("a", "assists"), ("p", "points"), ("pim", "penaltyMinutes"), ("w", "wins"), ("so", "shutouts"), ("ppg", "ppGoals"),
                      ("sa", "shotsAgainst"), ("saves", "saves"), ("ga", "goalsAgainst"), ("toi", "timeOnIce")): b[k] += r.get(kk, 0) or 0
    for b in by.values():
        b["sv"] = b["saves"] / b["sa"] if b["sa"] else None; b["gaa"] = b["ga"] * 3600 / b["toi"] if b["toi"] else None
    return list(by.values())
def merge_seasons(ss):
    by = collections.OrderedDict()
    for s in ss:
        b = by.setdefault(s["season"], dict(season=s["season"], teams=[], gp=0, g=0, a=0, p=0, pim=0, w=0, sv=None, gaa=None, so=0))
        b["teams"].append(s["teamName"]["default"]); b["gp"] += s.get("gamesPlayed", 0) or 0
        for k, kk in (("g", "goals"), ("a", "assists"), ("p", "points"), ("pim", "pim"), ("w", "wins"), ("so", "shutouts")): b[k] += s.get(kk, 0) or 0
        if s.get("savePctg") is not None: b["sv"] = s["savePctg"]; b["gaa"] = s.get("goalsAgainstAvg")
    return list(by.values())
INTL = re.compile(r"WC|WJC|OG|EJC|U1|U2|Jr|4 Nations|WHC|EHT|Prospects|Olympics|International|Euro|Cup|Exhib|Challenge|Spengler|Games|CHL-|Summit|Classic|Showcase", re.I)
NATIONS = {"Canada", "USA", "Sweden", "Finland", "Czechia", "Czech Republic", "Slovakia", "Russia", "Germany", "Switzerland", "Latvia", "Denmark", "France",
           "Italy", "Norway", "Austria", "Belarus", "Kazakhstan", "Slovenia", "Team CHL", "Team Canada", "Team USA"}
LEAGUE_AS_COUNTRY = {"Germany": "in Germany", "Sweden": "in Sweden", "Finland": "in Finland", "CIS": "in the CIS league", "USSR": "in the Soviet league",
    "Russia": "in Russia", "Czech": "in the Czech league", "Czechoslovakia": "in Czechoslovakia", "Czechia": "in the Czech league", "Czech2": "in the Czech second league", "Switzerland": "in Switzerland", "Italy": "in Italy",
    "Austria": "in Austria", "Norway": "in Norway", "Denmark": "in Denmark", "France": "in France", "Slovakia": "in Slovakia", "Latvia": "in Latvia"}
def league_phrase(lg): return LEAGUE_AS_COUNTRY.get(lg, f"in the {lg}")
def last_other_league(d, before):
    ss = [s for s in d.get("seasonTotals", []) if s["season"] < before and s.get("gameTypeId", 2) == 2 and s.get("leagueAbbrev") != "NHL"
          and not INTL.search(s.get("leagueAbbrev", "")) and s.get("teamName", {}).get("default") not in NATIONS and (s.get("gamesPlayed") or 0) >= 5]
    if not ss: return None
    top = max(s["season"] for s in ss); ss = [s for s in ss if s["season"] == top]
    return max(ss, key=lambda s: s.get("gamesPlayed") or 0)
STATE = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida",
  "GA": "Georgia", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine",
  "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
  "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio",
  "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
  "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
  "AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick", "NL": "Newfoundland", "NS": "Nova Scotia", "ON": "Ontario",
  "PE": "Prince Edward Island", "QC": "Quebec", "SK": "Saskatchewan"}
def birthplace(d):
    c = d.get("birthCity", {}).get("default") if d.get("birthCity") else None
    if not c: return None
    st = d.get("birthStateProvince", {}).get("default") if d.get("birthStateProvince") else None
    where = STATE.get(st) if st else COUNTRY.get(d.get("birthCountry"), "")
    if where and where == c: where = ""
    return f"{c}, {where}" if where else c
def height(h): return f"{h // 12} foot {h % 12}" if h % 12 else f"{h // 12} foot"
def ordinal(n):
    w = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth", 11: "eleventh", 12: "twelfth"}
    if n in w: return w[n]
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

TIP_USE = collections.Counter(); ROSTER = {}; TIP_MEMO = {}
def mates(row, slots):
    return [p for p, sl in ROSTER.get((row["set"], row["team"]), []) if sl in slots and p != row["player"]]
def tip_options(row, first, pos, last, in_nhl_now, o, gp, n, d):
    """Closing tips built from what this player actually did; each option names a skill, a situation or a teammate, like the disc's
    endings, and is only offered when the numbers behind it are true."""
    T = []; L = last if in_nhl_now else None; lastname = row["player"].split()[-1]
    F = lambda tag, *opts: pick(row["player"] + str(d["playerId"]) + tag, list(opts))
    wingers = mates(row, ("LW", "RW")); centre = mates(row, ("C",)); dpart = mates(row, ("LD", "RD")) if pos == "D" else []
    if pos == "G":
        if L and L["sv"]:
            sv = L["sv"]; gpl = L["gp"]
            if sv >= 0.915 and gpl >= 40: T += [(9, F("A", f"With a save percentage like his, {first} can steal a game: lean on him when you are outshot.", f"Ride {first} in the big games; at {sv*100:.1f} percent he will stop more than his share.", f"{first} is the reason to play a patient game: let the other team shoot from outside and trust him."))]
            if gpl >= 55: T += [(7, F("B", f"He started {L['gs'] or gpl} games last season, so you can play {first} every night without a drop-off.", f"{first} can carry a heavy workload: keep him in net for the whole season."))]
            if gpl < 30: T += [(6, F("C", f"Use {first} to give your starter a rest in the second game of a back-to-back.", f"{first} is a sound backup: start him against the weaker teams."))]
            if L["so"] >= 4: T += [(8, F("D", f"He had {L['so']} shutouts last season: protect the front of the net and he will keep the zeros coming.", f"With {L['so']} shutouts last year, {first} can close the door once you get a lead."))]
            if sv < 0.900: T += [(8, F("E", f"Keep the play in front of {first} simple: clear the rebounds and block the point shots.", f"Help {first} out with a tight defensive system and keep the shooters to the outside."))]
            if d.get("heightInInches", 0) >= 76: T += [(5, F("F", f"At {height(d['heightInInches'])}, {first} takes away the top of the net: make the shooters go low.", f"{first} fills the net, so keep the rebounds away from the slot and he will do the rest."))]
        elif o:
            T += [(6, F("G", f"{first} comes in from {league_phrase(o['leagueAbbrev'])[3:] if league_phrase(o['leagueAbbrev']).startswith('in ') else o['leagueAbbrev']}: give him a few starts to settle in.", f"Bring {first} along slowly and keep a veteran ready behind him."))]
        if not T: T = [(1, F("H", f"Play a tight game in front of {first} and clear the rebounds.", f"Keep the shots to the outside and {first} will make the saves."))]
        return T
    if L:
        gpl = max(L["gp"], 1); ppg = L["p"] / gpl; toi = L["toisum"] / gpl / 60 if L["toisum"] else None
        if L["ppp"] >= 25: T += [(9, F("A", f"{L['ppp']} of his {L['p']} points came on the power play, so put {first} on your first unit.", f"Make {first} the trigger on your power play; {L['ppp']} power play points last season say why.", f"When you get a man advantage, get the puck to {first}: he had {L['ppp']} power play points."))]
        if L["shg"] >= 3: T += [(8, F("B", f"He scored {L['shg']} shorthanded goals last season, so send {first} out to kill penalties.", f"Use {first} on the penalty kill: he is a threat to score even a man down."))]
        if L["gwg"] >= 6: T += [(8, F("C", f"He had {L['gwg']} game-winning goals: have {first} on the ice in the last minutes of a close game.", f"{first} scores the big ones, with {L['gwg']} winners last season; double-shift him late in the third."))]
        if L["shots"] >= 230: T += [(7, F("D", f"He fired {L['shots']} shots last season: get {first} the puck in the high slot and let it go.", f"{first} shoots from everywhere, {L['shots']} times last season, so park a big body in front of the goalie."))]
        if L["g"] >= 12 and L["shots"] and L["g"] / L["shots"] >= 0.17: T += [(6, F("E", f"{first} scored on {L['g']/L['shots']*100:.0f} percent of his shots: pick your spot with him, he rarely misses.", f"Don't waste {first}'s shot from the boards; set him up in close where he finishes."))]
        if L["a"] >= 1.6 * max(L["g"], 1) and L["a"] >= 25: T += [(7, F("F", f"A passer first, {first} had {L['a']} assists: put a shooter like {wingers[0] if wingers and pos != 'D' else 'your best sniper'} on his wing." if pos != "D" else f"{first} had {L['a']} assists from the blue line: let him make the first pass out of your zone.", f"Let {first} carry the puck and look for the late man; he had {L['a']} assists."))]
        if L["fo"] is not None and pos == "C" and L["fo"] >= 0.54 and L["gp"] >= 40: T += [(7, F("G", f"He won {L['fo']*100:.0f} percent of his faceoffs, so send {first} out for the big draws in your own zone.", f"Count on {first} in the faceoff circle: he won {L['fo']*100:.0f} percent last season."))]
        if L["pm"] >= 18: T += [(7, F("H", f"He was plus {L['pm']} last season: trust {first} to protect a one-goal lead.", f"Put {first} out against the other team's top line; he finished plus {L['pm']}."))]
        if L["pim"] >= 90: T += [(7, F("I", f"With {L['pim']} penalty minutes, {first} will stand up for his teammates, but keep him out of the box late in games.", f"Use {first} to rough up the other team's stars, and watch his temper on the power play."))]
        if toi and toi >= 23.5 and pos == "D": T += [(7, F("J", f"He averaged almost {int(toi)} minutes a night: double-shift {first} when the game is close.", f"{first} can play big minutes, so lean on him in all situations."))]
        if pos == "D" and ppg < 0.3 and L["gp"] >= 40: T += [(6, F("K", f"Keep {first} at home and let {dpart[0] if dpart else 'his partner'} join the rush.", f"Use {first} to clear the crease and make the safe play up the boards.", f"{first} is at his best moving bodies out from in front of your net."))]
        if pos == "D" and ppg >= 0.6: T += [(8, F("L", f"Put {first} on the point with the man advantage and let him walk the line.", f"Let {first} jump into the play; he scores like a forward from the back end."))]
        if pos != "D" and ppg >= 1.1: T += [(8, F("M", f"Build your top line around {first} and keep him out there as much as you can.", f"{first} is the player the other team has to stop: give him every shift you can.", f"Get {first} the puck in open ice and let him create something."))]
        if pos != "D" and 0.45 <= ppg < 1.1 and centre and pos in ("LW", "RW"): T += [(5, F("N", f"Play {first} with {centre[0]} and he will find the open spots.", f"Keep {first} on {centre[0]}'s wing and watch for the give-and-go."))]
        if pos != "D" and ppg < 0.4 and L["gp"] >= 40: T += [(5, F("O", f"Use {first} on your checking line to wear down the other team's top players.", f"{first} is a third-line grinder: send him in hard on the forecheck.", f"Put {first} on the ice to kill time and finish his checks."))]
        if n <= 2: T += [(4, F("P", f"{first} is still learning the NHL game, so give him second-line minutes and some power play time.", f"Bring {first} along with sheltered minutes and he will keep improving."))]
    elif o:
        op = (o.get("points") or 0) / max(o["gamesPlayed"], 1)
        T += [(6, F("Q", f"{first} put up {o.get('points', 0)} points in {o['gamesPlayed']} games: use him on your second power play unit.", f"Give {first} offensive minutes and let him use the skill that got him {o.get('points', 0)} points.") if op >= 0.7 else
                   F("R", f"Use {first} in a depth role and keep his shifts short.", f"{first} is a solid depth player: play him on the third line and the penalty kill.", f"Keep {first}'s game simple: chip the puck in and go to work in the corners."))]
        if (o.get("pim") or 0) >= 60: T += [(5, F("S", f"With {o['pim']} penalty minutes, {first} brings an edge: use him to finish checks.", f"{first} plays with an edge, so send him in on the forecheck."))]
    if not T: T = [(1, F("Z", f"Use {first} on your second line, where he can chip in.", f"Give {first} regular shifts and keep it simple."))]
    return T
def choose_tip(T):
    T = sorted(T, key=lambda t: -t[0]); best = T[0][0]
    pool = [t for t in T if t[0] >= best - 2] or T
    tip = min(pool, key=lambda t: (TIP_USE[t[1][:28]], -t[0]))[1]; TIP_USE[tip[:28]] += 1
    return tip
def player_para(row, d):
    first = row["player"].split()[0]
    if first in ("J.", "J.T.") or len(first.rstrip(".")) <= 1: first = d["firstName"]["default"]
    key = row["player"] + row["set"]; before = CUT[row["set"]]; pos = d.get("position", "?"); lastyear = before - 10001
    seasons = rest_seasons(d["playerId"], pos == "G", before); n = len(seasons)
    gp = sum(s["gp"] for s in seasons); g = sum(s["g"] for s in seasons); p = sum(s["p"] for s in seasons); last = seasons[-1] if seasons else None
    aw = [(x["trophy"]["default"], s["seasonId"]) for x in d.get("awards", []) for s in x["seasons"] if s["seasonId"] < before]
    dd = d.get("draftDetails"); o = last_other_league(d, before)
    facts = dict(nhl_seasons=n, gp=gp, g=g, p=p, last_nhl=last, other_last=o, awards=aw, draft=dd, before=before, pos=pos)
    in_nhl_now = bool(last and last["season"] == lastyear and last["gp"] >= 20)
    core, extras = [], []
    when = lambda s: "Last season" if s == lastyear else "In " + spoken_season(s)
    if pos == "G":
        w = sum(s["w"] for s in seasons); so = sum(s["so"] for s in seasons); facts.update(w=w, so=so)
        if gp >= 30:
            core.append(pick(key, [f"{first} has played {gp} NHL games in goal over {num(n)} seasons, with {w} wins.",
                                   f"{first} brings {num(n)} NHL seasons and {w} career wins in {gp} games to the crease."]))
        elif gp > 0: core.append(f"{first} has played {gp} NHL games in goal.")
        if last and last["gp"] >= 10 and last["sv"]:
            core.append(f"{when(last['season'])} he played {last['gp']} NHL games and stopped {last['sv']*100:.1f} percent of the shots.")
            if last["gaa"]: extras.append(f"His goals against average was {last['gaa']:.2f}.")
        if not in_nhl_now and o and (not last or o["season"] >= last["season"]):
            core.append(f"{when(o['season'])} he played {o['gamesPlayed']} games for {o['teamName']['default']} {league_phrase(o['leagueAbbrev'])}" +
                        (f" and stopped {o['savePctg']*100:.1f} percent of the shots." if o.get("savePctg") else "."))
        if not core: return None, facts
        if not core[0].startswith(first):
            core[0] = re.sub(r"^(Last season|In '\d\d-\d\d) he played (.*)$", lambda m: f"{first} played {m.group(2)[:-1].replace(' games for ', ' games in goal for ', 1).replace(' and stopped', ' ' + (m.group(1).lower() if m.group(1) == 'Last season' else m.group(1)) + ' and stopped', 1) if ' and stopped' in m.group(2) else m.group(2)[:-1].replace(' games for ', ' games in goal for ', 1) + ' ' + (m.group(1).lower() if m.group(1) == 'Last season' else m.group(1))}.", core[0])
        if so >= 10: extras.append(f"He has {so} career NHL shutouts.")
        tip = pick(key, ["Give him the big games and keep the shots to the outside.", "Clear the rebounds in front of him and he will keep you in the game.",
                         "Play a tight defensive game in front of him and he will make the saves."])
        sv = last["sv"] if in_nhl_now else (o.get("savePctg") if o else None)
        if sv and sv < 0.895: tip = "Keep the shots to the outside and clear the rebounds in front of him."
        ppg_last = pim_last = 0
    else:
        if gp >= 30:
            core.append(pick(key, [f"{first} has {p} points in {gp} NHL games over {num(n)} seasons.",
                                   f"{first} brings {num(n)} NHL seasons and {p} points in {gp} games to the lineup.",
                                   f"{first} has scored {g} goals and {p} points in {gp} games over {num(n)} NHL seasons."]) if n > 1 else
                        f"{first} played {gp} NHL games in {spoken_season(last['season'])}, his first season, with {g} goals and {p} points.")
        elif gp > 0: core.append(f"{first} has played {gp} NHL games{' so far' if last['season'] == lastyear else ''}.")
        if in_nhl_now and n > 1:
            core.append(f"Last season he had {last['g']} goals and {last['p']} points in {last['gp']} games.")
            ppg_last, pim_last = last["p"] / last["gp"], last["pim"]
        elif o and (not last or o["season"] >= last["season"]):
            core.append(f"{when(o['season'])} he had {o.get('goals', 0)} goals and {o.get('points', 0)} points in {o['gamesPlayed']} games for {o['teamName']['default']} {league_phrase(o['leagueAbbrev'])}.")
            ppg_last, pim_last = (o.get("points", 0) or 0) / o["gamesPlayed"] * (0.6 if gp < 30 else 1), o.get("pim", 0) or 0
        elif last: ppg_last, pim_last = last["p"] / max(last["gp"], 1), last["pim"]
        else: return None, facts
        if not core[0].startswith(first):
            core[0] = re.sub(r"^(Last season|In '\d\d-\d\d) he had (.*) for (.*)\.$", lambda m: f"{first} had {m.group(2)} for {m.group(3)} {m.group(1).lower() if m.group(1) == 'Last season' else m.group(1)}.", core[0])
            if not core[0].startswith(first): core[0] = f"{first} is a {'defenceman' if pos == 'D' else 'forward'}. " + core[0]
        best = max(seasons, key=lambda s: s["p"]) if seasons else None
        if best and n > 2 and best is not last and best["p"] >= 40: extras.append(f"His best year was {spoken_season(best['season'])}, with {best['p']} points.")
        if pim_last >= 90: extras.append(f"He plays a physical game, with {pim_last} penalty minutes last season.")
        if last and in_nhl_now:
            ppgs = last["ppg"]
            if ppgs >= 8: extras.append(f"{num(ppgs).capitalize() if ppgs <= 20 else ppgs} of his {last['g']} goals in {spoken_season(last['season'])} came on the power play."); facts["ppg_last"] = ppgs; facts["ppg_season"] = last["season"]
        if pos == "D":
            tip = ("Put him on the point on the power play and let him shoot." if ppg_last >= 0.55 else
                   "Use him to clear the front of your net and move the puck up quickly." if ppg_last < 0.3 else
                   "Pair him with a stay-at-home partner and let him join the rush.")
        else:
            tip = ("Give him lots of power play time." if ppg_last >= 0.8 else
                   "Put him on a checking line and send him in on the forecheck." if pim_last >= 80 or ppg_last < 0.35 else
                   ("Keep him on the ice when you need a goal late in the game." if ppg_last >= 0.6 else "Use him on your second line, where he can chip in."))
    for sent in award_sentences(aw)[::-1]: extras.insert(0, sent)
    if dd and dd["year"] <= before // 10000 and dd["year"] >= 1970:
        extras.append(f"{TEAM.get(dd['teamAbbrev'], dd['teamAbbrev'])} drafted him {'first overall' if dd['overallPick'] == 1 else ('in the first round' if dd['round'] == 1 else 'in the ' + ordinal(dd['round']) + ' round')} in {dd['year']}.")
    if seasons:
        nteams = len({t for s_ in seasons for t in s_["teams"]})
        if nteams >= 3: extras.append(f"He has played for {num(nteams)} NHL teams."); facts["nteams"] = nteams
    bp = birthplace(d)
    wc = len({x["season"] for x in d.get("seasonTotals", []) if x["season"] < before and re.match(r"^WC(-A)?$", x.get("leagueAbbrev", ""))})
    if wc >= 2: extras.insert(2, f"He has played at {num(wc)} World Championships."); facts["worlds"] = wc
    if o and not in_nhl_now:
        prev = [x for x in d.get("seasonTotals", []) if x["season"] == o["season"] - 10001 and x.get("leagueAbbrev") == o.get("leagueAbbrev") and (x.get("gamesPlayed") or 0) >= 10 and x.get("gameTypeId", 2) == 2]
        if prev and pos != "G": extras.insert(1, f"The season before, he had {prev[0].get('points', 0)} points in {prev[0]['gamesPlayed']} games.")
        if prev and pos == "G" and prev[0].get("savePctg"): extras.insert(1, f"The season before, he played {prev[0]['gamesPlayed']} games and stopped {prev[0]['savePctg']*100:.1f} percent.")
    by = (d.get("birthDate") or "")[:4]
    if bp: extras.append(f"He was born in {bp}{' in ' + by if by else ''}.")
    if d.get("heightInInches") and d.get("shootsCatches"):
        h = d["heightInInches"]; extras.append(f"He stands {height(h)} and {'catches' if pos == 'G' else 'shoots'} {'left' if d['shootsCatches'] == 'L' else 'right'}.")
    mk = (d["playerId"], before)
    facts["tip_season"] = {k: last.get(k) for k in ("season", "gp", "g", "a", "p", "pim", "shots", "shg", "gwg", "pm", "ppp", "fo", "so", "sv", "gs")} if last else None
    if mk not in TIP_MEMO: TIP_MEMO[mk] = choose_tip(tip_options(row, first, pos, last, in_nhl_now, o, gp, n, d))
    tip = TIP_MEMO[mk]
    if "power play" in tip: extras = [e for e in extras if "power play" not in e]
    text = assemble(core, extras, tip)
    text = re.sub(r"(^|\. )the ", lambda m: m.group(1) + "The ", text); text = re.sub(r"\b1 points\b", "1 point", text); text = re.sub(r"\b1 goals\b", "1 goal", text)
    return text, facts
def wrap(text):
    return textwrap.wrap(text, 60)
def fits(text):
    w = len(text.split()); n = len(wrap(text)); return 40 <= w <= 80 and 5 <= n <= 7
def assemble(core, extras, tip):
    """core sentences always; extras added in order while it is short; tip last. Shape: 40-80 words, 5-7 lines of <= 60 chars."""
    text = " ".join(core + [tip])
    for e in extras:
        if len(text.split()) >= 50 and len(wrap(text)) >= 5: break
        t2 = " ".join(core + [e] + [tip])
        if len(t2.split()) <= 78 and len(wrap(t2)) <= 7: core = core + [e]; text = t2
    return text
# ---------------- teams ----------------
def standings(date): return {t["teamAbbrev"]["default"]: t for t in get(f"https://api-web.nhle.com/v1/standings/{date}")["standings"]}
def summary(season): return {t["teamFullName"]: t for t in get(f"https://api.nhle.com/stats/rest/en/team/summary?cayenneExp=seasonId={season}%20and%20gameTypeId=2")["data"]}
def playoff_round(season):
    out = {}
    for r in get(f"https://api-web.nhle.com/v1/playoff-series/carousel/{season}/")["rounds"]:
        for s in r["series"]:
            for side in ("topSeed", "bottomSeed"):
                ab = s[side]["abbrev"]; out[ab] = max(out.get(ab, 0), r["roundNumber"])
                if r["roundNumber"] == 4 and s.get("winningTeamId") == s[side]["id"]: out[ab] = 5
    return out
TEAM_FULL = None
def rank(table, key, ab, high_good=True):
    v = sorted(table.values(), key=lambda t: t[key], reverse=high_good); return 1 + [t["_ab"] for t in v].index(ab)
def team_para(row, starters):
    global TEAM_FULL
    ab = row["team"]; setn = row["set"]; key = ab + setn
    if setn == "2025-26 Opening Night": st = standings("2025-04-17"); sm = summary(20242025); po = playoff_round(20242025); when = "Last season"
    elif setn == "2025-26 Trade Deadline": st = standings("2026-03-06"); sm = None; po = None; when = "At the trade deadline"
    else: st = standings("2026-11-27"); sm = None; po = playoff_round(20252026); when = "So far this season"; prev = standings("2026-04-16")
    for k, t in st.items(): t["_ab"] = k; t["_gfpg"] = t["goalFor"] / t["gamesPlayed"]; t["_gapg"] = t["goalAgainst"] / t["gamesPlayed"]
    t = st[ab]; name = t["teamName"]["default"].replace("Montréal", "Montreal"); gfr = rank(st, "_gfpg", ab); gar = rank(st, "_gapg", ab, False)
    facts = dict(record=[t["wins"], t["losses"], t["otLosses"]], points=t["points"], gp=t["gamesPlayed"], gf=t["goalFor"], ga=t["goalAgainst"], gf_rank=gfr, ga_rank=gar, set=setn)
    core = [f"{when} the {name} {'went' if when == 'Last season' else 'are'} {t['wins']}, {t['losses']} and {t['otLosses']}, with {t['points']} points in {t['gamesPlayed']} games."]
    if when == "Last season" and po is not None:
        r = po.get(ab, 0); facts["playoff_round"] = r
        core.append({0: "They missed the playoffs.", 1: "They went out in the first round of the playoffs.", 2: "They reached the second round of the playoffs.",
                     3: "They reached the conference final.", 4: "They reached the Stanley Cup Final.", 5: "They won the Stanley Cup."}[r])
    if when == "So far this season" and po is not None:
        r = po.get(ab, 0); facts["prev_playoff_round"] = r
        if r >= 4: core.append("They are the defending champions." if r == 5 else "They reached the Stanley Cup Final last spring.")
    att = "one of the league's best attacks" if gfr <= 8 else ("an attack that struggles to score" if gfr >= 21 else "an average attack")
    dfn = "one of the stingiest defences" if gar <= 8 else ("a defence that gives up a lot of goals" if gar >= 21 else "a defence in the middle of the pack")
    core.append(f"They have {att}, {ordinal(gfr)} in goals scored, and {dfn}, {ordinal(gar)} in goals against.")
    extras = []
    if sm:
        s = sm[[k for k in sm if k.replace("Montréal", "Montreal") == name][0]]; pp, pk = s["powerPlayPct"] * 100, s["penaltyKillPct"] * 100
        facts.update(pp=round(pp, 1), pk=round(pk, 1)); extras.append(f"Their power play scored on {pp:.1f} percent of chances, and the penalty kill stopped {pk:.1f} percent.")
    lead = sorted([p for p in starters if p[1] != "G" and p[2] is not None], key=lambda p: -p[2])[:2]; facts["leaders"] = lead
    goalie = [p for p in starters if p[1] == "G"]
    if len(lead) == 2: extras.insert(0, f"Among the starters, {lead[0][0]} and {lead[1][0]} had the most points last season.")
    if goalie: extras.append(f"{goalie[0][0]} starts in goal.")
    if gfr <= 8 and gar <= 8: tip = "Playing against them, keep it simple and wait for your chances."
    elif gfr <= 8: tip = "Play them in a shootout style at your own risk; tighten up and make them work for every shot."
    elif gar <= 8: tip = "Be patient against them and get bodies in front of the net."
    elif gar >= 21: tip = "Against them, shoot early and often and crash the net."
    else: tip = pick(key, ["Win the faceoffs and you will control the game.", "Get the puck deep and work the corners against them."])
    tip = tip.replace("Play them in a shootout style at your own risk; tighten up and make them work for every shot.", "Against them, keep your shifts short and take away the middle of the ice.")
    return assemble(core, extras, tip), facts
OLY_FACTS = {  # checked on olympics.com / olympedia.org / IIHF (2026-11-28)
  "CAN": "Canada has won nine Olympic gold medals, the last in 2014.", "USA": "The United States won Olympic gold in 1960 and 1980.",
  "SWE": "Sweden won Olympic gold in 1994 and 2006.", "FIN": "Finland won its first Olympic gold in 2022.", "CZE": "Czechia won gold in 1998.",
  "SVK": "Slovakia won its first Olympic medal, a bronze, in 2022.", "GER": "Germany won silver in 2018.", "SUI": "Switzerland won bronze in 1928 and 1948.",
  "LAT": "Latvia qualified for the sixth time in the last seven Olympic cycles.", "DEN": "Denmark is back for its second Olympics after its debut in 2022.",
  "FRA": "France is in the tournament for the first time since 2002, taking the place of the banned Russian team.", "ITA": "Italy gets its place as the host nation."}
OLY_GROUP = {"CAN": "A", "SUI": "A", "CZE": "A", "FRA": "A", "FIN": "B", "SWE": "B", "SVK": "B", "ITA": "B", "USA": "C", "GER": "C", "LAT": "C", "DEN": "C"}
def oly_team_para(row, roster):
    ab = row["team"]; nat = NATION[ab]; Nat = nat[0].upper() + nat[1:]; key = "OLY" + ab
    nhl = [(n, s, pos) for n, s, pos in roster if s and s["gp"] > 0]; facts = dict(roster=len(roster), nhl_2425=len(nhl), group=OLY_GROUP[ab])
    mates = [NATION[x] for x, g in OLY_GROUP.items() if g == OLY_GROUP[ab] and x != ab]
    core = [OLY_FACTS[ab]]
    core.append(f"{num(len(nhl)).capitalize() if len(nhl) <= 20 else len(nhl)} of the players on this roster played in the NHL in '24-25." if nhl else "None of the players on this roster played in the NHL in '24-25.")
    top = sorted([x for x in nhl if x[2] != "G"], key=lambda x: -x[1]["p"])[:2]
    if len(top) == 2: core.append(f"{top[0][0]} and {top[1][0]} had the most NHL points.")
    elif len(top) == 1: core.append(f"{top[0][0]} had the most NHL points.")
    g = sorted([x for x in nhl if x[2] == "G"], key=lambda x: -x[1]["gp"])
    extras = [f"In Group {OLY_GROUP[ab]} they face {mates[0]}, {mates[1]} and {mates[2]}."]
    if g: extras.append(f"{g[0][0]} played {g[0][1]['gp']} NHL games in goal that season.")
    tip = ("Roll all four lines and keep the pressure on." if len(nhl) >= 15 else
           "Keep it tight in your own zone and make the most of your power plays." if len(nhl) <= 3 else
           "Get the puck to your best players and play a patient game.")
    facts["top"] = [(n, s["p"]) for n, s, _ in top]; facts["goalie"] = [(n, s["gp"]) for n, s, _ in g[:1]]
    return assemble(core, extras, tip), facts
# ---------------- main ----------------
def last_nhl(d, before):
    ss = merge_seasons([s for s in nhl_regular(d, before) if s["season"] == before - 10001]); return ss[0] if ss else None
if __name__ == "__main__":
    out = {}; skipped = []
    players = [r for r in csv.DictReader(open(f"{M}/ron_barr_segacd_players.csv"))]
    names = collections.Counter(r["clip"] for r in players); clipplayers = collections.defaultdict(set)
    for r in players: clipplayers[r["clip"]].add(r["player"])
    for r in players:
        if r["slot"] != "COACH": ROSTER.setdefault((r["set"], r["team"]), []).append((r["player"], r["slot"]))
    for r in players:
        if r["slot"] == "COACH": skipped.append((r["clip"], r["player"], "coach row: not a starter")); continue
        k = f"{r['player']}|{'OLY:' + r['team'] if r['set'].startswith('2026') else r['team']}"
        clip = r["clip"]
        if clip in MANUAL:     # no NHL record: written by hand from public league / IIHF pages, sources saved beside the text
            m = MANUAL[clip]; out.setdefault(clip, dict(text=m["text"], kind="player", rows=[], facts=dict(m["facts"], sources=m["sources"], manual=True)))["rows"].append([r["set"], r["team"], r["slot"], r["player"]]); continue
        if k not in IDS: skipped.append((clip, r["player"], "no public NHL record found")); continue
        d = landing(IDS[k]); text, facts = player_para(r, d)
        if not text: skipped.append((clip, r["player"], "no season data before the set")); continue
        facts.update(playerId=IDS[k], source=f"https://api-web.nhle.com/v1/player/{IDS[k]}/landing")
        if clip in out and out[clip]["text"] != text: clip = clip.replace(".PCM", "_" + r["set"][:3].upper() + ".PCM")
        out.setdefault(clip, dict(text=text, kind="player", rows=[], facts=facts))["rows"].append([r["set"], r["team"], r["slot"], r["player"]])
    teams = [r for r in csv.DictReader(open(f"{M}/ron_barr_segacd_teams.csv")) if r["say"].startswith("(write it)")]
    for r in teams:
        if r["set"].startswith("2026"):
            roster = []
            for p in players:
                if p["set"].startswith("2026") and p["team"] == r["team"] and p["slot"] != "COACH":
                    k = f"{p['player']}|OLY:{p['team']}"; roster.append((p["player"], last_nhl(landing(IDS[k]), 20252026) if k in IDS else None, p["slot"]))
            text, facts = oly_team_para(r, roster)
        else:
            st = []
            for p in players:
                if p["set"] == r["set"] and p["team"] == r["team"]:
                    k = f"{p['player']}|{p['team']}"; ln = last_nhl(landing(IDS[k]), CUT[r["set"]] if r["set"] != "2025-26 Trade Deadline" else 20252026) if k in IDS else None
                    st.append((p["player"], p["slot"], ln["p"] if ln else None))
            text, facts = team_para(r, st)
        out[r["clip"]] = dict(text=text, kind="team", rows=[[r["set"], r["team"], "TEAM", ""]], facts=facts)
    for c, v in out.items(): v["lines"] = wrap(v["text"]); v["words"] = len(v["text"].split()); v["fits"] = fits(v["text"])
    json.dump(out, open("data/paragraphs.json", "w"), indent=1, default=str)
    json.dump(skipped, open("data/skipped.json", "w"), indent=1)
    bad = [c for c, v in out.items() if not v["fits"]]
    print(len(out), "paragraphs;", len(skipped), "skipped;", len(bad), "outside the shape rules")
    for c in bad[:15]: print(c, out[c]["words"], len(out[c]["lines"]), out[c]["text"])
