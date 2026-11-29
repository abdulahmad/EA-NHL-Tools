import sys, os, json, re, csv; sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("OMP_NUM_THREADS", "2")
from multiprocessing import Pool
ROLE = "scouting-host"; OUT = "out/scouting-host"
LETTERS = {"NHL", "AHL", "OHL", "WHL", "SHL", "DEL", "NL", "SL", "ICEHL", "KHL", "HC", "EV", "ZSC", "GC", "HPK", "BK", "IF", "ERC", "IK", "HV", "SC", "EHC", "MHL", "NCAA", "USHL", "QMJHL", "CIS", "MVP", "TPS", "KalPa", "ECHL", "USDP", "NTDP"}
RESPELL = {"Eetu": "Eh-too", "Pitea": "Pee-teh-oh", "Brynäs": "Breen-ess", "Rimouski": "Rim-oo-ski", "Charle-Edouard": "Shar-lay Ed-wahr", "Joonas": "Yoh-nas",
           "Kaedan": "Kay-den", "Marat": "Mah-rat", "Shakir": "Shakeer", "Coquitlam": "Ko-kwit-lum", "Vezina": "Veh-zee-nuh", "Anze": "Ahn-zhay"}   # (checked by speech recognition)
def spoken(t):
    for a, b in RESPELL.items(): t = re.sub(r"\b" + a + r"\b", b, t)
    t = re.sub(r"'(\d\d)-(\d\d)", lambda m: f"{m.group(1)} {m.group(2)}", t)       # '24-25 -> "24 25"
    t = re.sub(r"'(\d\d)\b", r"\1", t)
    t = re.sub(r"\b([A-Z]{2,5})\b", lambda m: " ".join(m.group(1)) if m.group(1) in LETTERS or len(m.group(1)) <= 3 and m.group(1) not in ("NHL",) else m.group(1), t)
    t = t.replace("NHL", "N H L").replace("6 foot", "six foot").replace("5 foot", "five foot")
    for a, b in (("Kölner Haie", "Kerlner Hy-uh"), ("Metal Ligaen", "Metal Lee-gen"), ("Västerås", "Vesterose")): t = t.replace(a, b)
    t = t.replace("A H L", "A. H. L.")                                              # ("A H L" is heard as N H L)
    t = re.sub(r"\bUniv\.", "University", t)                                       # (the league tables' abbreviation)
    t = t.replace("percent", "per cent").replace(" St. ", " Saint ")
    return t
def job(item):
    clip, text = item
    from voice import synth, process, write16, ROLES
    from asr import transcribe
    fn = clip.replace("/", "_").replace(".PCM", "")
    if os.path.exists(f"{OUT}/game/{fn}.wav"): return None
    a, sr = synth(ROLE, spoken(text)); m, g = process(ROLE, a, sr, tail=0.25)
    write16(f"{OUT}/master/{fn}.wav", m, 44100); write16(f"{OUT}/game/{fn}.wav", g, 16276)
    os.makedirs(f"{OUT}/text", exist_ok=True)
    import textwrap; open(f"{OUT}/text/{fn}.txt", "w").write("\n".join(textwrap.wrap(text, 60, break_on_hyphens=False)) + "\n")
    return clip, len(g) / 16276
if __name__ == "__main__":
    P = json.load(open("data/paragraphs.json")); items = [(k, v["text"]) for k, v in P.items()]
    if len(sys.argv) > 1: items = items[: int(sys.argv[1])]
    with Pool(int(os.environ.get("JOBS", "4"))) as pool:
        for i, r in enumerate(pool.imap_unordered(job, items)):
            if r: print(i, r[0], f"{r[1]:.1f}s", flush=True)
