#!/usr/bin/env python3
"""
pull_ladies.py - fetch, filter and pick generic artist photos for 30 more women.

Run from ~/PopByNumbers/repo :
    pip3 install pillow opencv-python requests          # requests optional, falls back to urllib
    python3 pull_ladies.py                              # all 30, 4 picks each
    python3 pull_ladies.py --n 5 --only "Tems,Laufey"   # subset / more picks
    python3 pull_ladies.py --review-only                # rebuild the overview sheet from what is on disk

Optional (strongly recommended, fixes the "wrong person" problem):
    pip3 install face_recognition                       # needs dlib; skip if it will not install

Output (all under the repo folder):
    candidates/<slug>/NN-<source>.jpg    every downloaded candidate (kept, so reruns are cheap)
    approved/<slug>/1.jpg .. N.jpg       the photos this script thinks are good (best first)
    photo_review.jpg                     one overview sheet, one row per artist, picks highlighted
    photo_report.csv                     source URL, scores and why each pick was chosen / rejected

Sources (all keyless):
    spotify   Spotify oEmbed artist picture             (trusted anchor, always the right person)
    deezer    Deezer artist picture_xl                  (trusted anchor)
    wikidata  Wikidata P18 image via the Spotify-ID match (trusted anchor)
    commons   Wikimedia Commons "depicts" search + the artist's Commons category
    wiki      Wikipedia media lists (en/es/pt/ko/de/fr), found from the Wikidata sitelinks

How the picks are chosen (your standard: a clean face shot, or the artist performing):
    1. drop tiny images, logos, covers, posters, signatures, maps, group shots (3+ faces)
    2. drop near-duplicates (perceptual hash) keeping the sharper/larger one
    3. require one clear face of decent size, sitting in the upper-middle of the frame
    4. if face_recognition is installed, drop any face that does not match the trusted anchors
    5. score = face size + sharpness + resolution + source trust, pick the top N, at most 2 per source
"""
import os, re, io, sys, csv, json, time, argparse, unicodedata, urllib.request, urllib.parse, urllib.error
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

# --------------------------------------------------------------------------------------------
# The 30 (name, Spotify artist id).  Spotify ids come from the census, so Wikidata can be matched exactly.
LADIES = [
    ("Kali Uchis", "1U1el3k54VvEUzo3ybLPlM"), ("Anne-Marie", "1zNqDE7qDGCsyzJwohVaoX"),
    ("Mitski", "2uYWxilOVlUdk4oV9DvwqK"), ("Raye", "5KKpBU5eC2tJDzf0wmlRp2"),
    ("Alessia Cara", "2wUjUUtkb5lvLKcGKsKqsR"), ("Amy Winehouse", "6Q192DXotxtaysaqNPy5yR"),
    ("Avril Lavigne", "0p4nmQO2msCgU4IF37Wi3j"), ("Laufey", "7gW0r5CkdEUMm42w9XpyZO"),
    ("Phoebe Bridgers", "1r1uxoy19fzMxunt3ONAkG"), ("Gwen Stefani", "4yiQZ8tQPux8cPriYMWUFP"),
    ("Madison Beer", "2kRfqPViCqYdSGhYSM9R0Q"), ("Jessie J", "2gsggkzM5R49q6jpPvazou"),
    ("Whitney Houston", "6XpaIBNiVzIetEPCWDvAFP"), ("H.E.R.", "3Y7RZ31TRPVadSFVy1o8os"),
    ("Rita Ora", "5CCwRZC6euC8Odo6y9X8jr"), ("Florence Welch", "1moxjboGR7GNWYIMWsRjgG"),
    ("JENNIE", "250b0Wlc5Vk0CoUsaCY84M"), ("Rosé", "3eVa5w3URK5duf6eyVDbu9"),
    ("LISA", "5L1lO4eRHmJ7a0Q6csE5cT"), ("Maria Becerra", "1DxLCyH42yaHKGK3cl5bvG"),
    ("Natti Natasha", "1GDbiv3spRmZ1XdM1jQbT7"), ("Tini", "7vXDAI8JwjW531ouMGbfcp"),
    ("Nicki Nicole", "2UZIAOlrnyZmyzt1nuXr9y"), ("Young Miko", "3qsKSpcV3ncke3hw52JSMB"),
    ("Tems", "687cZJR45JO7jhk1LHIbgq"), ("Ayra Starr", "3ZpEKRjHaHANcpk10u6Ntq"),
    ("Kacey Musgraves", "70kkdajctXSbqSMJbQO424"), ("Maren Morris", "6WY7D3jk8zTrHtmkqqo5GI"),
    ("Carrie Underwood", "4xFUf1FHVy696Q1JQZMTRj"), ("Nelly Furtado", "2jw70GZXlAI8QzWeY2bgRc"),
]
# Florence + The Machine is a band: we search for the frontwoman, but keep the Spotify id of the band for Wikidata.
SEARCH_NAME = {"Florence Welch": "Florence + The Machine"}   # used for Deezer / Wikipedia fallbacks

UA = {"User-Agent": "PopByNumbersPhotoPull/2.0 (personal project; contact via @PopByNumbers)"}
BAD_TITLE = re.compile(r"logo|signature|autograph|album|cover|poster|stamp|map|flag|chart|discography|"
                       r"icon|symbol|coat of arms|\.svg|\.gif|\.png|wax|statue|billboard|ticket|screenshot", re.I)
TRUST = {"spotify": 1.0, "deezer": 1.0, "wikidata": 1.0, "commons": 0.55, "wiki": 0.4}
MIN_SIDE = 500          # shortest side in px
FACE_MIN_FRAC = 0.07    # largest face width as a fraction of image width
MAX_PER_SOURCE = 2      # variety rule for the final picks


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def q(s): return urllib.parse.quote(s)

def http(url, binary=False, retries=4):
    wait = 4
    for k in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                d = r.read()
                return d if binary else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                time.sleep(wait); wait = min(wait * 2, 60); continue
            if e.code in (404, 403, 400): return None
            time.sleep(wait)
        except Exception:
            time.sleep(wait)
    return None


# ------------------------------------------------------------------------------ sources
def qid_for(name, spotify_id):
    """Exact Wikidata item through the Spotify artist ID property (P1902)."""
    j = http("https://www.wikidata.org/w/api.php?action=query&list=search&format=json&srlimit=3&srsearch="
             + q(f"haswbstatement:P1902={spotify_id}")) or {}
    hits = j.get("query", {}).get("search", [])
    if hits: return hits[0]["title"]
    j = http("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=6&search="
             + q(SEARCH_NAME.get(name, name))) or {}
    for e in j.get("search", []):
        d = (e.get("description") or "").lower()
        if any(w in d for w in ("singer", "rapper", "musician", "band", "songwriter", "vocalist", "recording artist")):
            return e["id"]
    return None

def wikidata_entity(qid):
    j = http("https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=claims|sitelinks"
             f"&ids={qid}") or {}
    return j.get("entities", {}).get(qid, {})

def commons_thumb(filename, width=1200):
    return ("https://commons.wikimedia.org/wiki/Special:FilePath/" + q(filename.replace(" ", "_")) + f"?width={width}")

def src_spotify(name, sid, ent):
    j = http("https://open.spotify.com/oembed?url=" + q("https://open.spotify.com/artist/" + sid)) or {}
    return [("spotify", j["thumbnail_url"], "oembed")] if j.get("thumbnail_url") else []

def src_deezer(name, sid, ent):
    j = http("https://api.deezer.com/search/artist?q=" + q(SEARCH_NAME.get(name, name)) + "&limit=5") or {}
    want = slug(SEARCH_NAME.get(name, name))
    for a in j.get("data", []):
        if slug(a.get("name", "")) == want and a.get("picture_xl") and "/artist//" not in a["picture_xl"]:
            return [("deezer", a["picture_xl"], a["name"])]
    return []

def src_wikidata(name, sid, ent):
    out = []
    for c in ent.get("claims", {}).get("P18", [])[:3]:
        fn = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if fn: out.append(("wikidata", commons_thumb(fn), fn))
    return out

def src_commons(name, sid, ent, qid=None):
    out = []
    if qid:
        u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=50"
             "&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=1200&format=json&gsrsearch="
             + q(f"haswbstatement:P180={qid} filetype:bitmap"))
        j = http(u) or {}
        for p in sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
                out.append(("commons", ii["thumburl"], p["title"]))
    cats = ent.get("claims", {}).get("P373", [])
    if cats:
        cat = cats[0]["mainsnak"]["datavalue"]["value"]
        u = ("https://commons.wikimedia.org/w/api.php?action=query&generator=categorymembers&gcmnamespace=6&gcmlimit=60"
             "&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=1200&format=json&gcmtitle=" + q("Category:" + cat))
        j = http(u) or {}
        for p in j.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") == "image/jpeg" and ii.get("width", 0) >= 700 and ii.get("thumburl"):
                out.append(("commons", ii["thumburl"], p["title"]))
    return out

def src_wiki(name, sid, ent):
    out = []
    links = ent.get("sitelinks", {})
    for lang in ("en", "es", "pt", "ko", "de", "fr"):
        sl = links.get(lang + "wiki")
        if not sl: continue
        title = sl["title"].replace(" ", "_")
        m = http(f"https://{lang}.wikipedia.org/api/rest_v1/page/media-list/{q(title)}") or {}
        for it in m.get("items", []):
            if it.get("type") != "image": continue
            srcs = it.get("srcset") or []
            if not srcs: continue
            u = srcs[-1]["src"]; u = "https:" + u if u.startswith("//") else u
            out.append(("wiki", u, it.get("title", "")))
        time.sleep(0.3)
    return out


# ------------------------------------------------------------------------------ image analysis
def dhash(im, size=8):
    g = im.convert("L").resize((size + 1, size), Image.LANCZOS)
    px = list(g.getdata()); bits = 0
    for r in range(size):
        for c in range(size):
            bits = (bits << 1) | (px[r * (size + 1) + c] > px[r * (size + 1) + c + 1])
    return bits

def ham(a, b): return bin(a ^ b).count("1")

def sharpness(im):
    g = im.convert("L"); g.thumbnail((600, 600))
    e = g.filter(ImageFilter.FIND_EDGES); px = list(e.getdata()); m = sum(px) / len(px)
    return sum((p - m) ** 2 for p in px) / len(px)

_CASC = None
def cascades():
    global _CASC
    if _CASC is not None: return _CASC
    _CASC = []
    try:
        import cv2
        d = getattr(cv2, "data", None)
        base = d.haarcascades if d else ""
        for fn in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml"):
            p = os.path.join(base, fn)
            if os.path.exists(p): _CASC.append(cv2.CascadeClassifier(p))
        if not _CASC: print("   ! OpenCV has no bundled cascades: face filter disabled (install opencv-python).")
    except Exception as e:
        print("   ! OpenCV not available, face filter disabled:", e)
    return _CASC

def faces(im):
    """Return list of (x, y, w, h) in the coordinates of a <=800px copy, plus the copy size."""
    cs = cascades()
    if not cs: return None, im.size
    import cv2, numpy as np
    sm = im.copy(); sm.thumbnail((800, 800))
    g = cv2.equalizeHist(cv2.cvtColor(np.array(sm.convert("RGB")), cv2.COLOR_RGB2GRAY))
    found = []
    for c in cs[:2]:
        f = c.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6, minSize=(max(30, sm.width // 20),) * 2)
        found += [tuple(map(int, x)) for x in f]
    # merge overlapping boxes
    merged = []
    for b in sorted(found, key=lambda b: -b[2]):
        if not any(abs(b[0] - m[0]) < m[2] * .6 and abs(b[1] - m[1]) < m[2] * .6 for m in merged): merged.append(b)
    if not merged:
        f = cs[-1].detectMultiScale(g, 1.1, 6, minSize=(max(30, sm.width // 20),) * 2)
        merged = [tuple(map(int, x)) for x in f]
    return merged, sm.size

_FR = "unset"
def fr_mod():
    global _FR
    if _FR == "unset":
        try:
            import face_recognition; _FR = face_recognition
        except Exception:
            _FR = None
            print("   (face_recognition not installed: relying on trusted sources + face filter only)")
    return _FR

def embed(path):
    fr = fr_mod()
    if not fr: return []
    img = fr.load_image_file(path)
    h, w = img.shape[:2]
    s = 800 / max(h, w)
    if s < 1:
        import cv2; img = cv2.resize(img, (int(w * s), int(h * s)))
    return fr.face_encodings(img)

def analyse(path, source):
    try:
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    except Exception:
        return None
    w, h = im.size
    if min(w, h) < MIN_SIDE: return {"ok": False, "why": f"small {w}x{h}"}
    fl, (sw, sh) = faces(im)
    r = {"ok": True, "w": w, "h": h, "sharp": sharpness(im), "hash": dhash(im), "faces": None if fl is None else len(fl)}
    if fl is not None:
        if len(fl) == 0: return {**r, "ok": False, "why": "no face"}
        if len(fl) >= 3 and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": f"{len(fl)} faces (group shot)"}
        x, y, fw, fh = max(fl, key=lambda b: b[2])
        r["face_frac"] = fw / sw
        r["face_cy"] = (y + fh / 2) / sh
        if r["face_frac"] < FACE_MIN_FRAC and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": "face too small"}
        if not (0.10 <= r["face_cy"] <= 0.65) and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": "face placement"}
    return r

def score(r, source):
    ff = r.get("face_frac", 0.15)
    place = 1 - abs(r.get("face_cy", 0.35) - 0.35) * 1.5
    res = min(1.0, min(r["w"], r["h"]) / 1200)
    return (ff * 3.0 + min(r["sharp"] / 800, 1.0) * 1.2 + res * 0.8 + place * 0.6) * (0.55 + 0.45 * TRUST.get(source, 0.4))


# ------------------------------------------------------------------------------ main flow
def process(name, sid, n, root):
    sl = slug(name); cdir = os.path.join(root, "candidates", sl); adir = os.path.join(root, "approved", sl)
    os.makedirs(cdir, exist_ok=True); os.makedirs(adir, exist_ok=True)
    print(f"\n== {name} ({sl})")
    meta_path = os.path.join(cdir, "meta.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    existing = [f for f in os.listdir(cdir) if f.lower().endswith(".jpg")]
    if not existing:
        qid = qid_for(name, sid); ent = wikidata_entity(qid) if qid else {}
        print("   wikidata:", qid or "not found")
        items = []
        for fn in (src_spotify, src_deezer, src_wikidata):
            try: items += fn(name, sid, ent)
            except Exception as e: print("   source error", fn.__name__, e)
        try: items += src_commons(name, sid, ent, qid)
        except Exception as e: print("   source error commons", e)
        try: items += src_wiki(name, sid, ent)
        except Exception as e: print("   source error wiki", e)
        seen, k = set(), 0
        for src, url, note in items:
            key = (note or url).lower()
            if key in seen or (src in ("commons", "wiki") and BAD_TITLE.search(note or "")): continue
            seen.add(key)
            data = http(url, binary=True)
            if not data or len(data) < 12000: continue
            k += 1; fn = f"{k:02d}-{src}.jpg"
            try:
                Image.open(io.BytesIO(data)).convert("RGB").save(os.path.join(cdir, fn), quality=95)
            except Exception:
                k -= 1; continue
            meta[fn] = {"url": url, "note": note, "source": src}
            time.sleep(0.25)
        json.dump(meta, open(meta_path, "w"), indent=1)
        existing = sorted(f for f in os.listdir(cdir) if f.lower().endswith(".jpg"))
    existing = sorted(existing)
    print(f"   {len(existing)} candidates")

    rows = []
    for fn in existing:
        src = fn.split("-", 1)[1].rsplit(".", 1)[0]
        a = analyse(os.path.join(cdir, fn), src)
        if a is None: continue
        rows.append({"file": fn, "source": src, **a, "url": meta.get(fn, {}).get("url", "")})

    # anchors for identity check
    fr = fr_mod(); anchors = []
    if fr:
        for r in rows:
            if TRUST.get(r["source"], 0) >= 1 and r["ok"]:
                anchors += embed(os.path.join(cdir, r["file"]))[:1]
    for r in rows:
        if not r["ok"] or not fr or not anchors: continue
        if TRUST.get(r["source"], 0) >= 1: r["id"] = "anchor"; continue
        encs = embed(os.path.join(cdir, r["file"]))
        if not encs: r["ok"], r["why"] = False, "no encodable face"; continue
        import face_recognition as F
        best = min(min(F.face_distance(anchors, e)) for e in encs)
        r["id"] = round(float(best), 3)
        if best > 0.6: r["ok"], r["why"] = False, f"different person? (dist {best:.2f})"

    good = [r for r in rows if r["ok"]]
    good.sort(key=lambda r: -score(r, r["source"]))
    picks, hashes, per = [], [], {}
    for r in good:
        if any(ham(r["hash"], h) <= 6 for h in hashes): r["why"] = "near-duplicate"; continue
        if per.get(r["source"], 0) >= MAX_PER_SOURCE: r["why"] = "variety cap"; continue
        picks.append(r); hashes.append(r["hash"]); per[r["source"]] = per.get(r["source"], 0) + 1
        if len(picks) == n: break
    if len(picks) < n:   # not enough variety: relax the per-source cap
        for r in good:
            if r in picks or any(ham(r["hash"], h) <= 6 for h in hashes): continue
            picks.append(r); hashes.append(r["hash"]); r.pop("why", None)
            if len(picks) == n: break
    for f in os.listdir(adir): os.remove(os.path.join(adir, f))
    for i, r in enumerate(picks, 1):
        Image.open(os.path.join(cdir, r["file"])).convert("RGB").save(os.path.join(adir, f"{i}.jpg"), quality=95)
        r["pick"] = i
    print(f"   picked {len(picks)}: " + ", ".join(f"{r['file']}" for r in picks))
    if len(picks) < min(3, n):
        print("   ! fewer than 3 usable photos - check candidates/ by hand or add a source for this artist")
    return rows, picks


def overview(root, names, n):
    thumb = 240; label_w = 190
    rows = []
    for name, _ in names:
        sl = slug(name); adir = os.path.join(root, "approved", sl)
        ims = []
        for i in range(1, n + 1):
            p = os.path.join(adir, f"{i}.jpg")
            if os.path.exists(p):
                im = Image.open(p).convert("RGB"); im = ImageOps.fit(im, (thumb, thumb), Image.LANCZOS, centering=(0.5, 0.25)); ims.append(im)
        rows.append((name, ims))
    sheet = Image.new("RGB", (label_w + n * (thumb + 6), len(rows) * (thumb + 6)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    try: f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    except Exception: f = ImageFont.load_default()
    for r, (name, ims) in enumerate(rows):
        d.text((8, r * (thumb + 6) + thumb // 2 - 12), name, fill="white", font=f)
        for c, im in enumerate(ims): sheet.paste(im, (label_w + c * (thumb + 6), r * (thumb + 6)))
    out = os.path.join(root, "photo_review.jpg"); sheet.save(out, quality=88); print("\nOverview sheet:", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4, help="photos to approve per artist")
    ap.add_argument("--only", default="", help="comma separated names to run")
    ap.add_argument("--root", default=".", help="repo folder (default: current folder)")
    ap.add_argument("--review-only", action="store_true")
    ap.add_argument("--redo", action="store_true", help="re-download even if candidates exist")
    a = ap.parse_args()
    names = LADIES
    if a.only:
        want = {slug(x) for x in a.only.split(",")}
        names = [x for x in LADIES if slug(x[0]) in want or slug(SEARCH_NAME.get(x[0], x[0])) in want]
    if a.review_only:
        overview(a.root, names, a.n); return
    report = []
    for name, sid in names:
        if a.redo:
            import shutil; shutil.rmtree(os.path.join(a.root, "candidates", slug(name)), ignore_errors=True)
        rows, picks = process(name, sid, a.n, a.root)
        for r in rows:
            report.append([name, r["file"], r["source"], r.get("pick", ""), "yes" if r["ok"] else "no",
                           r.get("why", ""), r.get("faces", ""), round(r.get("face_frac", 0), 3),
                           round(r["sharp"], 1) if "sharp" in r else "", r.get("id", ""), r["url"]])
    with open(os.path.join(a.root, "photo_report.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["artist", "file", "source", "pick", "usable", "why_rejected", "faces", "face_frac", "sharpness", "id_distance", "url"])
        w.writerows(report)
    overview(a.root, names, a.n)
    print("Done. Approved photos are in approved/<slug>/ . Skim photo_review.jpg and delete any you dislike.")


if __name__ == "__main__":
    main()
