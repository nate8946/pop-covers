#!/usr/bin/env python3
"""Pull lead photos from Wikipedia (and Deezer by exact name) into source_test/<slug>/.
Usage: python3 wiki_photos.py            (runs the default list)
       python3 wiki_photos.py "Title=Wikipedia Page"  ...
Stdlib only."""
import json, os, re, sys, time, urllib.parse, urllib.request
UA = {"User-Agent": "PopByNumbersPhotoScript/1.0"}
DEFAULT = ["KATSEYE=KATSEYE", "Tyla=Tyla (South African singer)", "sombr=Sombr",
           "Sienna Spiro=Sienna Spiro", "Tones And I=Tones and I", "Ruth B.=Ruth B."]
def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = r.read()
    return d if binary else json.loads(d)
def slug(n): return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
def wiki(title):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "redirects": 1,
        "prop": "pageimages", "piprop": "original", "titles": title})
    pages = get("https://en.wikipedia.org/w/api.php?" + q)["query"]["pages"]
    for p in pages.values():
        o = p.get("original")
        if o: return o["source"]
def wsearch(name):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "list": "search",
        "srsearch": name + " musician singer", "srlimit": 3})
    return [h["title"] for h in get("https://en.wikipedia.org/w/api.php?" + q)["query"]["search"]]
def deezer(name):
    r = get("https://api.deezer.com/search/artist?q=" + urllib.parse.quote(name))["data"]
    return [(a["name"], a.get("picture_xl")) for a in r[:3]]
args = sys.argv[1:] or DEFAULT
for a in args:
    name, _, page = a.partition("=")
    d = os.path.join("source_test", slug(name)); os.makedirs(d, exist_ok=True)
    print(name)
    try:
        url = wiki(page or name)
        if not url:
            for t in wsearch(name):
                url = wiki(t)
                if url: print("  search hit:", t); break
        if url:
            ext = os.path.splitext(url)[1].lower() or ".jpg"
            open(os.path.join(d, "10-wikipedia" + ext), "wb").write(get(url, True))
            print("  wikipedia:", url)
        else: print("  wikipedia: none")
    except Exception as e: print("  wikipedia error:", e)
    try:
        for i, (n, u) in enumerate(deezer(name)):
            if u:
                open(os.path.join(d, f"11-deezer{i}-{slug(n)}.jpg"), "wb").write(get(u, True))
                print("  deezer:", n)
    except Exception as e: print("  deezer error:", e)
    time.sleep(2)
print("Done -> source_test/")
