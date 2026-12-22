import json, os, time, urllib.request, urllib.parse
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cache"); os.makedirs(CACHE, exist_ok=True)
def get(url):
    fn = os.path.join(CACHE, urllib.parse.quote(url, safe="")[:200] + ".json")
    if os.path.exists(fn): return json.load(open(fn))
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            d = json.load(urllib.request.urlopen(req, timeout=30)); json.dump(d, open(fn, "w")); return d
        except Exception as e:
            err = e; time.sleep(1 + i)
    raise err
def search(name, active=None):
    q = f"https://search.d3.nhle.com/api/v1/search/player?culture=en-us&limit=40&q={urllib.parse.quote(name)}"
    if active is not None: q += f"&active={'true' if active else 'false'}"
    return get(q)
def landing(pid): return get(f"https://api-web.nhle.com/v1/player/{pid}/landing")
