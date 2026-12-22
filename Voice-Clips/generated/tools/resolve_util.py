import unicodedata, re
ASCII = lambda s: unicodedata.normalize("NFKD", s.replace("ø", "o").replace("Ø", "O").replace("æ", "ae").replace("ł", "l")).encode("ascii", "ignore").decode()
def fold(s): return re.sub(r"[^a-z]", "", ASCII(s).lower())
