#!/usr/bin/env python3
"""Keyless photo sources test.
Usage: python3 photo_sources_v4.py "Taylor Swift|06HL4z0CvFAxyc27GXpf02" "Beyoncé|6vWDO969PvNqNYHIOW5v0m"
(name | optional Spotify artist id).  Saves to source_test4/<slug>/NN-<source>.jpg + log.txt"""
import sys, os, re, json, time, unicodedata, urllib.request, urllib.parse, urllib.error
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
            print("   HTTP", e.code, url[:90])
            if e.code == 429: time.sleep(8 * (k + 1)); continue
            return None
        except Exception: time.sleep(3)
    return None
def qid(name):
    j = get("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=6&search=" + q(name)) or {}
    for e in j.get("search", []):
        d = (e.get("description") or "").lower()
        if any(w in d for w in ("singer","rapper","musician","band","group","songwriter","vocalist","duo")): return e["id"]
    return None
def spotify(name, sid):
    if not sid: return []
    j = get("https://open.spotify.com/oembed?url=" + q("https://open.spotify.com/artist/" + sid)) or {}
    return [("spotify", j["thumbnail_url"], "oembed")] if j.get("thumbnail_url") else []
def wiki(name, sid):
    out = []
    for lang in ("en", "es", "pt", "ko", "de", "fr"):
        t = q(name.replace(" ", "_"))
        s = get(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{t}")
        title = (s or {}).get("title") or name
        m = get(f"https://{lang}.wikipedia.org/api/rest_v1/page/media-list/{q(title.replace(' ', '_'))}") or {}
        for it in m.get("items", []):
            if it.get("type") != "image": continue
            srcs = it.get("srcset") or []
            if not srcs: continue
            u = srcs[-1]["src"]; u = "https:" + u if u.startswith("//") else u
            if re.search(r"\.(svg|png|gif)", it.get("title", ""), re.I): continue
            out.append(("wiki" + lang, u, it.get("title")))
        time.sleep(0.3)
    seen = set(); res = []
    for s, u, t in out:
        if t in seen: continue
        seen.add(t); res.append((s, u, t))
    return res
def depicts(name, sid):
    qi = qid(name)
    if not qi: return []
    u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=40&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=900&format=json&gsrsearch=" + q(f"haswbstatement:P180={qi} filetype:bitmap"))
    j = get(u) or {}; out = []
    for p in sorted((j.get("query", {}).get("pages", {})).values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
            out.append(("depicts", ii["thumburl"], p["title"]))
    return out
os.makedirs("source_test4", exist_ok=True); log = open("source_test4/log.txt", "a", encoding="utf-8")
for arg in sys.argv[1:]:
    name, _, sid = arg.partition("|")
    d = f"source_test4/{slug(name)}"; os.makedirs(d, exist_ok=True); i = 0
    for fn in (spotify, wiki, depicts):
        items = fn(name, sid.strip()); print(f"{name} / {fn.__name__}: {len(items)} candidates")
        for src, url, note in items[:25]:
            img = get(url, binary=True)
            if not img or len(img) < 8000: continue
            i += 1; open(f"{d}/{i:02d}-{src}.jpg", "wb").write(img); log.write(f"{name} | {i:02d}-{src}.jpg | {note} | {url}\n"); time.sleep(0.4)
print("Done -> source_test4/")
