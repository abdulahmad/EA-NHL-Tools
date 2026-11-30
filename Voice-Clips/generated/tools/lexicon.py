"""Pronunciation lexicon and text normalisation for the Kokoro voices.
Kokoro's own phonemiser (espeak-ng) turns every abbreviation's period into a sentence stop ("A. H. L." -> three 0.25 s pauses, "St. Louis" ->
"sent. Louis", "J.T." -> "J. T."), reads "Jr." as the letters J R, and gets a number of hockey names wrong. Here the text is normalised first and the
words in LEX are given as IPA (Kokoro's phoneme set), the rest goes through espeak-ng as before."""
import re
LETTERS = {"A": "ˈA", "B": "bˈi", "C": "sˈi", "D": "dˈi", "E": "ˈi", "F": "ˈɛf", "G": "ʤˈi", "H": "ˈAʧ", "I": "ˈI", "J": "ʤˈA", "K": "kˈA", "L": "ˈɛl", "M": "ˈɛm", "N": "ˈɛn", "O": "ˈO",
           "P": "pˈi", "Q": "kjˈu", "R": "ˈɑɹ", "S": "ˈɛs", "T": "tˈi", "U": "jˈu", "V": "vˈi", "W": "dˈʌbᵊlju", "X": "ˈɛks", "Y": "wˈI", "Z": "zˈi"}
def spell(word): return " ".join(LETTERS[c] for c in word if c in LETTERS)
# league and body abbreviations said letter by letter (a space between letters, no stops, so no pauses)
SPELLED = ["NHL", "AHL", "OHL", "WHL", "SHL", "DEL", "NL", "SL", "KHL", "QMJHL", "NCAA", "USHL", "ECHL", "MHL", "CIS", "NTDP", "USDP", "MVP", "HC", "EV", "ZSC", "GC", "HPK", "BK", "IF", "ERC", "IK", "HV", "SC", "EHC", "TPS", "ICEHL"]
# names and terms: the way a hockey fan says them (IPA; checked by speech recognition on the rendered clip)
NAMES = {
    "Hart": "hˈɑɹt", "Conn": "kˈɑn", "Smythe": "smˈɪθ", "Selke": "sˈɛlki", "Liiga": "lˈiɡɑ", "Michal": "mˈikɑl", "Matias": "mɑtˈiɑs", "Libor": "lˈibɔɹ", "Dalibor": "dˈɑlibɔɹ", "Ligue": "lˈiɡ", "Pustertal": "pˈʊstəɹtˌɑl", "Ingolstadt": "ˈɪŋɡɔlʃtˌɑt",
    "Pardubice": "pˈɑɹdubˌitsɛ", "Vitkovice": "vˈɪtkɔvˌitsɛ", "Vítkovice": "vˈɪtkɔvˌitsɛ", "Ocelari": "ˈɔtsɛlˌɑɹi", "Oceláři": "ˈɔtsɛlˌɑɹi", "Trinec": "tɹˈɪnɛts", "Třinec": "tɹˈɪnɛts", "Sandis": "sˈɑndɪs",
    "Vezina": "vɛzˈinə", "Joonas": "jˈOnɑs", "Eetu": "ˈAtu", "Piteå": "pˈitɛˌO", "Pitea": "pˈitɛˌO", "Brynäs": "bɹˈinɛs", "Rimouski": "ɹɪmˈuski",
    "Charle-Edouard": "ʃɑɹlˈA ˈɛdwɑɹd", "Charle-Édouard": "ʃɑɹlˈA ˈɛdwɑɹd", "Kaedan": "kˈAdən", "Marat": "mɑɹˈɑt", "Shakir": "ʃɑkˈiɹ", "Coquitlam": "kOkwˈɪtləm",
    "Anze": "ˈɑnʒA", "Anže": "ˈɑnʒA", "Jakub": "jˈɑkʊb", "Juraj": "jˈuɹaI", "Jiri": "jˈɪɹi", "Jiří": "jˈɪɹi", "Teemu": "tˈɛmu", "Karel": "kˈɑɹɛl", "Byng": "bˈɪŋ",
    "Ajoie": "ɑʒwˈɑ", "Västerås": "vˈɛstəɹˌOs", "Vasteras": "vˈɛstəɹˌOs", "Fischtown": "fˈɪʃtaʊn", "Pinguins": "pˈɪŋɡwɪnz", "Piotta": "pjˈɔtɑ", "Ambrì": "ˈɑmbɹi", "Ambri": "ˈɑmbɹi", "Santagiulia": "sˈɑntɑ ʤˈuljɑ", "Junior": "ʤˈunjəɹ", "Senior": "sˈinjəɹ", "University": "jˌunəvˈɜɹsəti",
}
SAY = [(r"\bSt\. (?=[A-Z])", "Saint "), (r"\bSt\.", "Saint"), (r"\bJr\.", "Junior"), (r"\bSr\.", "Senior"), (r"\bUniv\.", "University"), (r"\bMt\.", "Mount"), (r"\bvs\.", "versus"),
       (r"\bpercent\b", "per cent"), (r"Kölner Haie", "Kerlner Hy-uh"), (r"Metal Ligaen", "Metal Lee-gen"), 
       (r"\bCrypto\.com\b", "Crypto dot com"), (r"\bT-Mobile\b", "T Mobile"), (r"\bSAP\b", "S A P"), (r"\bTD\b", "T D"), (r"\bUBS\b", "U B S"), (r"\bPPG\b", "P P G"), (r"\bKeyBank\b", "Key Bank"),
       (r"Milano", "Milahno"), (r"Czechia", "Checkia")]
def normalise(t):
    """text -> text the phonemiser reads without stops that are not sentence ends"""
    t = re.sub(r"\b((?:[A-Z]\.){2,})", lambda m: " ".join(m.group(1).replace(".", "")) + " ", t)           # J.T. -> J T
    t = re.sub(r"\b((?:[A-Z]\. ){1,}[A-Z]\.)", lambda m: " ".join(m.group(1).replace(".", "").split()) + " ", t)   # A. H. L. -> A H L
    for a, b in SAY: t = re.sub(a, b, t)
    t = re.sub(r"'(\d\d)-(\d\d)", lambda m: f"{m.group(1)} {m.group(2)}", t)
    t = re.sub(r"'(\d\d)\b", r"\1", t)
    return re.sub(r"[ \t]+", " ", t).strip()
_pat = None
def _pattern():
    global _pat
    if _pat is None:
        keys = sorted(list(NAMES) + SPELLED + ["A H L"], key=len, reverse=True)
        _pat = re.compile(r"(?<![\w'])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w])")
    return _pat
def ipa_for(w):
    if w in NAMES: return NAMES[w]
    if w == "A H L": return spell("AHL")
    return spell(w)
def to_phonemes(k, text):
    """normalise, then phonemise with the lexicon words given as IPA; returns the phoneme string for Kokoro(is_phonemes=True)"""
    t = normalise(text); t = re.sub(r"\b([A-Z])\b(?: ([A-Z])\b)+", lambda m: m.group(0), t)
    parts = _pattern().split(t); out = ""
    for i, p in enumerate(parts):
        if i % 2: s = ipa_for(p)
        else:
            if not p.strip(): out += " " if p else ""; continue
            s = k.tokenizer.phonemize(p, "en-us").strip()
            lead = p[:len(p) - len(p.lstrip())]; s = (" " if lead else "") + s
        out += s if (not out or s[:1] in ",.;:!?" or out.endswith(" ") or s[:1] == " ") else " " + s
    return re.sub(r"\s+", " ", out).strip()
