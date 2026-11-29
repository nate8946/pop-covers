#!/usr/bin/env python3
"""Test several free photo sources for given artists.
Usage (from the repo folder):  python3 test_photo_sources.py "Taylor Swift" "Beyoncé"
Saves up to ~N images per source into source_test/<slug>/NN-<source>.jpg and writes source_test/log.txt."""
import sys, os, re, json, time, unicodedata, urllib.request, urllib.parse, urllib.error

UA = {"User-Agent": "PopByNumbersPhotoTest/1.0 (personal project)"}
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def get(url, binary=False, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                d = r.read(); return d if binary else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(8 * (k + 1)); continue
            return None
        except Exception: time.sleep(3)
    return None
def q(s): return urllib.parse.quote(s)

def deezer(name):
    j = get("https://api.deezer.com/search/artist?limit=5&q=" + q(name)) or {}
    for x in j.get("data", []):
        if x["name"].lower() == name.lower() and x.get("picture_xl"): return [("deezer", x["picture_xl"], f"fans {x.get('nb_fan')}")]
    return []
def audiodb(name):
    j = get("https://www.theaudiodb.com/api/v1/json/2/search.php?s=" + q(name)) or {}
    a = (j.get("artists") or [None])[0]; out = []
    if a:
        for f in ("strArtistThumb","strArtistFanart","strArtistFanart2","strArtistFanart3","strArtistFanart4","strArtistWideThumb","strArtistCutout"):
            if a.get(f): out.append(("audiodb", a[f], f))
    return out
def wikidata(name):
    j = get("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=5&search=" + q(name)) or {}
    for e in j.get("search", []):
        d = (e.get("description") or "").lower()
        if any(w in d for w in ("singer","rapper","musician","band","group","songwriter","vocalist")):
            c = get("https://www.wikidata.org/w/api.php?action=wbgetclaims&format=json&property=P18&entity=" + e["id"]) or {}
            out = []
            for cl in c.get("claims", {}).get("P18", []):
                fn = cl["mainsnak"]["datavalue"]["value"]
                out.append(("wikidata", "https://commons.wikimedia.org/wiki/Special:FilePath/" + q(fn) + "?width=900", fn))
            return out
    return []
def commons(name, n=12):
    u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=%d&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=900&format=json&gsrsearch=" % n) + q(name + " portrait")
    j = get(u) or {}; out = []
    for p in sorted((j.get("query", {}).get("pages", {})).values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
            out.append(("commons", ii["thumburl"], p["title"]))
    return out
def openverse(name, n=12):
    j = get("https://api.openverse.org/v1/images/?page_size=%d&category=photograph&source=wikimedia,flickr&q=%s" % (n, q(name))) or {}
    return [("openverse", x["url"], f"{x.get('title')} | {x.get('license')} | {x.get('creator')}") for x in j.get("results", []) if (x.get("width") or 0) >= 700]


def commons_cat(name, n=30):
    for title in ("Category:" + name,):
        u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=categorymembers&gcmtype=file&gcmlimit=%d&gcmtitle=%s&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=900&format=json" % (n, q(title)))
        j = get(u) or {}
        pages = list((j.get("query", {}).get("pages", {})).values())
        out = []
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
                out.append(("cat", ii["thumburl"], p["title"]))
        if out: return out
    # fall back: find the category by search
    j = get("https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=14&srlimit=1&format=json&srsearch=" + q(name)) or {}
    r = j.get("query", {}).get("search", [])
    if r and r[0]["title"] != "Category:" + name:
        return commons_cat_title(r[0]["title"], n)
    return []
def commons_cat_title(title, n):
    u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=categorymembers&gcmtype=file&gcmlimit=%d&gcmtitle=%s&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=900&format=json" % (n, q(title)))
    j = get(u) or {}; out = []
    for p in (j.get("query", {}).get("pages", {})).values():
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
            out.append(("cat", ii["thumburl"], p["title"]))
    return out
def bandsintown(name):
    j = get("https://rest.bandsintown.com/artists/%s?app_id=popbynumbers" % q(name)) or {}
    out = []
    for k in ("image_url", "thumb_url"):
        if j.get(k): out.append(("bit", j[k], k))
    return out

NEW = len(sys.argv) > 1 and sys.argv[1] == "--new"
if NEW: sys.argv.pop(1)
SRC = [commons_cat, bandsintown] if NEW else [deezer, audiodb, wikidata, commons, openverse]
ROOT = "source_test2" if NEW else "source_test"
os.makedirs(ROOT, exist_ok=True)
log = open(ROOT + "/log.txt", "a", encoding="utf-8")
for name in sys.argv[1:]:
    d = f"{ROOT}/{slug(name)}"; os.makedirs(d, exist_ok=True); i = 0
    for fn in SRC:
        try: items = fn(name)
        except Exception as e: items = []; print(fn.__name__, "error", e)
        print(f"{name} / {fn.__name__}: {len(items)} candidates")
        for src, url, note in items[:30 if NEW else 10]:
            img = get(url, binary=True)
            if not img or len(img) < 8000: continue
            i += 1; open(f"{d}/{i:02d}-{src}.jpg", "wb").write(img)
            log.write(f"{name} | {i:02d}-{src}.jpg | {note} | {url}\n"); time.sleep(0.5)
print("Done ->", ROOT + "/")
