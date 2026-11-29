#!/usr/bin/env python3
"""Test TMDB + Fanart.tv photos for artists.
Keys come from environment variables (never put them in a file in the repo):
  export TMDB_KEY=...   export FANART_KEY=...
Usage: python3 photo_sources_v3.py "Taylor Swift" "Beyoncé"
Saves to source_test3/<slug>/NN-tmdb.jpg / NN-fanart.jpg and writes source_test3/log.txt"""
import sys, os, re, json, time, unicodedata, urllib.request, urllib.parse, urllib.error
TMDB = os.environ.get("TMDB_KEY", ""); FANART = os.environ.get("FANART_KEY", "")
UA = {"User-Agent": "PopByNumbersPhotoTest/1.0 (personal project)"}
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def q(s): return urllib.parse.quote(s)
def get(url, binary=False):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                d = r.read(); return d if binary else json.loads(d)
        except urllib.error.HTTPError as e:
            print("   HTTP", e.code, url.split("?")[0]);
            if e.code == 429: time.sleep(8 * (k + 1)); continue
            return None
        except Exception as e: time.sleep(3)
    return None
def tmdb(name):
    if not TMDB: print("   (no TMDB_KEY set)"); return []
    j = get(f"https://api.themoviedb.org/3/search/person?api_key={TMDB}&query={q(name)}") or {}
    res = j.get("results", [])
    if not res: return []
    p = max(res, key=lambda r: r.get("popularity", 0))
    im = get(f"https://api.themoviedb.org/3/person/{p['id']}/images?api_key={TMDB}") or {}
    out = []
    for x in sorted(im.get("profiles", []), key=lambda x: -x.get("vote_average", 0)):
        out.append(("tmdb", "https://image.tmdb.org/t/p/h632" + x["file_path"], f"{p['name']} {x['width']}x{x['height']}"))
    return out
def fanart(name):
    if not FANART: print("   (no FANART_KEY set)"); return []
    j = get("https://musicbrainz.org/ws/2/artist/?fmt=json&limit=3&query=artist:" + q('"' + name + '"')) or {}
    time.sleep(1.1)
    arts = j.get("artists", [])
    if not arts: return []
    mb = arts[0]["id"]
    f = get(f"https://webservice.fanart.tv/v3/music/{mb}?api_key={FANART}") or {}
    out = []
    for k in ("artistthumb", "artistbackground"):
        for x in f.get(k, []): out.append(("fanart", x["url"], f"{k} likes {x.get('likes')}"))
    return out
os.makedirs("source_test3", exist_ok=True); log = open("source_test3/log.txt", "a", encoding="utf-8")
for name in sys.argv[1:]:
    d = f"source_test3/{slug(name)}"; os.makedirs(d, exist_ok=True); i = 0
    for fn in (tmdb, fanart):
        items = fn(name); print(f"{name} / {fn.__name__}: {len(items)} candidates")
        for src, url, note in items[:12]:
            img = get(url, binary=True)
            if not img or len(img) < 8000: continue
            i += 1; open(f"{d}/{i:02d}-{src}.jpg", "wb").write(img); log.write(f"{name} | {i:02d}-{src}.jpg | {note} | {url}\n"); time.sleep(0.4)
print("Done -> source_test3/")
