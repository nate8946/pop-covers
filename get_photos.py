import sys, os, re, json, time, unicodedata, urllib.request, urllib.parse
UA = {"User-Agent": "PopByNumbersPhotoTool/1.0"}
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def get(url, binary=False):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                d = r.read(); return d if binary else json.loads(d)
        except Exception as e:
            time.sleep(2 * (i + 1))
    return None
def deezer(n):
    d = get("https://api.deezer.com/search/artist?" + urllib.parse.urlencode({"q": n, "limit": 10})) or {}
    for x in d.get("data", []):
        if slug(x["name"]) == slug(n): return x.get("picture_xl") or x.get("picture_big")
def wikipedia(n):
    d = get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "opensearch", "search": n, "limit": 3, "format": "json"})) or [0, [], [], []]
    for t in d[1]:
        s = get("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(t.replace(" ", "_")))
        if s and s.get("originalimage"): return s["originalimage"]["source"]
def wikidata(n):
    d = get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({"action": "wbsearchentities", "search": n, "language": "en", "limit": 3, "format": "json"})) or {}
    for e in d.get("search", []):
        c = get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({"action": "wbgetclaims", "entity": e["id"], "property": "P18", "format": "json"})) or {}
        for cl in c.get("claims", {}).get("P18", []):
            return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(cl["mainsnak"]["datavalue"]["value"]) + "?width=1200"
names = [l.strip() for l in open(sys.argv[1]) if l.strip()] if os.path.isfile(sys.argv[1]) else sys.argv[1:]
got = []
for n, name in enumerate(names, 1):
    folder = "candidates/" + slug(name); os.makedirs(folder, exist_ok=True)
    for i, (label, fn) in enumerate((("deezer", deezer), ("wikipedia", wikipedia), ("wikidata", wikidata)), 1):
        path = f"{folder}/{i:02d}-{label}.jpg"
        if not os.path.exists(path):
            url = fn(name); data = get(url, True) if url else None
            if data and len(data) > 5000: open(path, "wb").write(data); print(f"[{n}/{len(names)}] {name}: {label} ok")
            else: print(f"[{n}/{len(names)}] {name}: {label} none"); continue
        got.append((name, label, path))
try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Done. For numbered contact sheets run: pip3 install pillow  then run this again.")
tw = 260
for k in range(0, len(got), 20):
    ch = got[k:k + 20]; cv = Image.new("RGB", (tw * 5, (tw + 26) * ((len(ch) + 4) // 5)), "white"); d = ImageDraw.Draw(cv)
    for j, (name, label, path) in enumerate(ch):
        try: im = Image.open(path).convert("RGB"); im.thumbnail((tw, tw))
        except Exception: continue
        x, y = (j % 5) * tw, (j // 5) * (tw + 26); cv.paste(im, (x, y + 26)); d.text((x + 3, y + 4), f"{k + j + 1}: {name[:18]} {label}", fill="black")
    cv.save(f"sheet_{k // 20 + 1}.jpg"); print("wrote", f"sheet_{k // 20 + 1}.jpg")
