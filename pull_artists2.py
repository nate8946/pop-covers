#!/usr/bin/env python3
"""
pull_artists2.py - fetch, filter and pick photos for 123 more artists (divas, legends, Latin, rap, boy bands, rock, matchups).

Run from ~/PopByNumbers/repo :
    pip3 install pillow opencv-python requests          # requests optional, falls back to urllib
    python3 pull_artists2.py                              # all 30, 4 picks each
    python3 pull_artists2.py --n 5 --only "Drake,Queen"   # subset / more picks
    python3 pull_artists2.py --review-only                # rebuild the overview sheet from what is on disk

Optional (strongly recommended, fixes the "wrong person" problem):
    pip3 install face_recognition                       # needs dlib; skip if it will not install

Output (all under the repo folder):
    candidates/<slug>/NN-<source>.jpg    every downloaded candidate (kept, so reruns are cheap)
    approved/<slug>/1.jpg .. N.jpg       the photos this script thinks are good (best first)
    photo_review2.jpg                     one overview sheet, one row per artist, picks highlighted
    photo_report2.csv                     source URL, scores and why each pick was chosen / rejected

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
    ('Céline Dion', '4S9EykWXhStSc15wEx8QFK'),
    ('Aretha Franklin', '7nwUJBm0HE4ZxD3f5cy5ok'),
    ('Barbra Streisand', '7jmTilWYlKOuavFfmQAcu6'),
    ('Diana Ross', '3MdG05syQeRYPPcClLaUGl'),
    ('Tina Turner', '1zuJe6b1roixEKMOtyrEak'),
    ('Janet Jackson', '4qwGe91Bz9K2T8jXTZ815W'),
    ('Christina Aguilera', '1l7ZsJRRS8wlW3WfJfPfNS'),
    ('Cher', '72OaDtakiy6yFqkt4TsiFt'),
    ('Donna Summer', '2eogQKWWoohI3BSnoG7E2U'),
    ('Gloria Estefan', '5IFCkqu9J6xdWeYMk5I889'),
    ('Toni Braxton', '3X458ddYA2YcVWuVIGGOYe'),
    ('Mary J. Blige', '1XkoF8ryArs86LZvFOkbyr'),
    ('Jennifer Hudson', '35GL8Cu2GKTcHzKGi75xl5'),
    ('Kelly Clarkson', '3BmGtnKgCSGYIUhmivXKWX'),
    ('Drake', '3TVXtAsR1Inumwj472S9r4'),
    ('Bad Bunny', '4q3ewBCX7sLwd24euuV69X'),
    ('The Weeknd', '1Xyo4u8uXC1ZmMpatF05PJ'),
    ('Justin Bieber', '1uNFoZAHBGtllmzznpCI3s'),
    ('Kanye West', '5K4W6rqBFWDnAN6FQUkS6x'),
    ('Travis Scott', '0Y5tJX1MQlPlqiwlOH1tJY'),
    ('Eminem', '7dGJo4pcD2V6oG8kP0tJRR'),
    ('Future', '1RyvyyTE3xzB2ZywiAwp0i'),
    ('J Balvin', '1vyhD5VmyZ7KMfW5gqLgo5'),
    ('Kendrick Lamar', '2YZyLoL8N0Wb9xBt1NhZWg'),
    ('Ed Sheeran', '6eUKZXaKkcviH0Ku9w2n3V'),
    ('Ozuna', '1i8SpTcr7yvPOmcqrbnVXY'),
    ('Chris Brown', '7bXgB6jMjp9ATFy66eO08Z'),
    ('Anuel AA', '2R21vXR83lH98kGeO99Y66'),
    ('Post Malone', '246dkjvS1zLTtiykXe5h60'),
    ('Juice WRLD', '4MCBfE4596Uoi2O4DtmEMz'),
    ('Lil Wayne', '55Aa2cqylxrFIXC767Z865'),
    ('David Guetta', '1Cs0zKBU1kc0i8ypK3B9ai'),
    ('Rauw Alejandro', '1mcTU81TzQhprhouKaTkpq'),
    ('Bruno Mars', '0du5cEVh5yTK9QJze8zA0C'),
    ('Daddy Yankee', '4VMYDCV2IEDYJArk749S6m'),
    ('Lil Baby', '5f7VJjfbwm532GiveGC0ZK'),
    ('Myke Towers', '7iK8PXO48WeuP03g8YR51W'),
    ('21 Savage', '1URnnhqYAYcrqrcwql10ft'),
    ('Maluma', '1r4hJ1h58CWwUQe3MxPuau'),
    ('Peso Pluma', '12GqGscKJx3aE4t07u7eVZ'),
    ('Feid', '2LRoIwlKmHjgvigdNGBHNo'),
    ('Morgan Wallen', '4oUHIQIBe0LHzYfvXNW4QM'),
    ('Lil Uzi Vert', '4O15NlyKLIASxsJ0PrXPfz'),
    ('Fuerza Regida', '0ys2OFYzWYB5hRDLCsBqxt'),
    ('Nicky Jam', '1SupJlEpv7RS2tPNRaHViT'),
    ('Wisin & Yandel', '1wZtkThiXbVNtj6hee6dz9'),
    ('Enrique Iglesias', '7qG3b048QCHVRO5Pv1T5lw'),
    ('Camilo', '28gNT5KBp7IjEOQoevXf9N'),
    ('Mora', '0Q8NcsJwoCbZOHHW63su5S'),
    ('Eladio Carrion', '5XJDexmWFLWOkjOEjOVX3e'),
    ('Quevedo', '52iwsT98xCoGgiGntTiR7K'),
    ('Grupo Frontera', '6XkjpgcEsYab502Vr1bBeW'),
    ('Junior H', '7Gi6gjaWy3DxyilpF1a8Is'),
    ('Christian Nodal', '0XwVARXT135rw8lyw1EeWP'),
    ('Sebastian Yatra', '07YUOmWljBTXwIseAUd9TW'),
    ('Ricky Martin', '7slfeZO9LsJbWgpkIoXBUJ'),
    ('Marc Anthony', '4wLXwxDeWQ8mtUIRPxGiD6'),
    ('Carlos Vives', '4vhNDa5ycK0ST968ek7kRr'),
    ('Don Omar', '33ScadVnbm2X8kkUqOkC6Z'),
    ('Arcángel', '4SsVbpTthjScTS7U2hmr1X'),
    ('Bizarrap', '716NhGYqD1jl2wI1Qkgq36'),
    ('Manuel Turizo', '0tmwSHipWxN12fsoLcFU3B'),
    ('Tito Double P', '5eumcnUkdmGvkvcsx1WFNG'),
    ('Yandel', '0eHQ9o50hj6ZDNBt6Ys1sD'),
    ('Tainy', '0GM7qgcRCORpGnfcN2tCiB'),
    ('One Direction', '4AK6F7OLvEQ5QYCBNiQWHq'),
    ('Backstreet Boys', '5rSXSAkZ67PYJSvpUpkOr7'),
    ('NSYNC', '6Ff53KvcvAj5U7Z1vojB5o'),
    ('Jonas Brothers', '7gOdHgIoIKoe4i9Tta6qdD'),
    ("Why Don't We", '2jnIB6XdLvnJUeNTy5A0J2'),
    ('Westlife', '5Z1CCuBsyhEHngq3U5IraY'),
    ('New Kids On The Block', '55qiaow2sDYtjqu1mwRua6'),
    ('Boyz II Men', '6O74knDqdv3XaWtkII7Xjp'),
    ('5 Seconds of Summer', '5Rl15oVamLq7FbSb0NNBNy'),
    ('TOMORROW X TOGETHER', '0ghlgldX5Dd6720Q3qFyQB'),
    ('ENHYPEN', '5t5FqBwTcgKTaWmfEbwQY9'),
    ('EXO', '3cjEqqelV9zb4BYE3qDQ4O'),
    ('NCT 127', '7f4ignuCJhLXfZ9giKT7rH'),
    ('NCT DREAM', '1gBUSTR3TyDdTVFIaQnc02'),
    ('NCT', '48eO052eSDcn8aTxiv6QaG'),
    ('ATEEZ', '68KmkJeZGfwe1OUaivBa2L'),
    ('Big Time Rush', '0GWCNkPi54upO9WLlwjAHd'),
    ('The Wanted', '2NhdGz9EDv2FeUw6udu2g1'),
    ('JLS', '5xi3SZpllRPAkoPVbjB6nc'),
    ('Take That', '1XgFuvRd7r5g0h844A5ZUQ'),
    ('Imagine Dragons', '53XhwfbYqKCa1cC15pYq2q'),
    ('Maroon 5', '04gDigrS5kc9YWfZHwBETP'),
    ('BIGBANG', '4Kxlr1PRlDKEB0ekOCyHgX'),
    ('SHINee', '2hRQKC0gqlZGPrmUKbcchR'),
    ('MONSTA X', '4TnGh5PKbSjpYqpIdlW5nz'),
    ('GOT7', '6nfDaffa50mKtEOwR8g4df'),
    ('SUPER JUNIOR', '6gzXCdfYfFe5XKhPKkYqxV'),
    ('CNCO', '0eecdvMrqBftK0M1VKhaF4'),
    ('TWS', '4GgBKgxhc649frZDHcXIEz'),
    ('ZEROBASEONE', '7cjg7EkeZy3OI5o9Qthc6n'),
    ('TREASURE', '3KonOYiLsU53m4yT7gNotP'),
    ('Boyzone', '6X9aYHnQ75YI8o08aoa0iS'),
    ('Blue', '2yEkZBBjhzKzt6LF5XMaFi'),
    ('The Jackson 5', '2iE18Oxc8YSumAU232n4rW'),
    ('Maná', '7okwEbXzyT2VffBmyQBWLz'),
    ('The Beatles', '3WrFJ7ztbogyGnTHbHJFl2'),
    ('Harry Styles', '6KImCVD70vtIoJWnq6nGn3'),
    ('JAY-Z', '3nFkdlSjzX9mRTtwJOzDYB'),
    ('Queen', '1dfeR4HaWDbWqFHLkxsg1d'),
    ('Fleetwood Mac', '08GQAI4eElDnROBrJRGE0X'),
    ('Coldplay', '4gzpq5DPGxSnKTe4SA8HAU'),
    ('Arctic Monkeys', '7Ln80lUS6He07XvHI8qqHH'),
    ('Tame Impala', '5INjqkS1o8h1imAzPqGZBb'),
    ('Amy Winehouse', '6Q192DXotxtaysaqNPy5yR'),
    ('Luke Combs', '718COspgdWOnwOFpJHRZHS'),
    ('Michael Jackson', '3fMbdgg4jU18AjLCKBhRSm'),
    ('Prince', '5a2EaR3hamoenG9rDuVn8j'),
    ('J. Cole', '6l3HvQ5sa6mXTsMTB19rO5'),
    ('XXXTENTACION', '15UsOTVnJzReFVN1VCnxy4'),
    ('Playboi Carti', '699OTQXzgjhIYAHMy9RyPD'),
    ('Metro Boomin', '0iEtIxbK0KxaSlF7G42ZOp'),
    ('50 Cent', '3q7HBObVc0L8jNeTe5Gofh'),
    ('Snoop Dogg', '7hJcb9fa4alzcOq3EaNPoG'),
    ('A$AP Rocky', '13ubrt8QOOCPljQ2FL1Kca'),
    ('Migos', '6oMuImdp5ZcFhWP0ESe6mG'),
    ('Roddy Ricch', '757aE44tKEUQEqRuT6GnEB'),
    ('Lil Nas X', '7jVv8c5Fj3E9VhNjxT4snq'),
    ('Don Toliver', '4Gso3d4CscCijv0lmajZWs'),
]
GROUPS = ['5 Seconds of Summer', 'ATEEZ', 'Arctic Monkeys', 'BIGBANG', 'Backstreet Boys', 'Big Time Rush', 'Blue', 'Boyz II Men', 'Boyzone', 'CNCO', 'Coldplay', 'ENHYPEN', 'EXO', 'Fleetwood Mac', 'Fuerza Regida', 'GOT7', 'Grupo Frontera', 'Imagine Dragons', 'JLS', 'Jonas Brothers', 'MONSTA X', 'Maná', 'Maroon 5', 'Migos', 'NCT', 'NCT 127', 'NCT DREAM', 'NSYNC', 'New Kids On The Block', 'One Direction', 'Queen', 'SHINee', 'SUPER JUNIOR', 'TOMORROW X TOGETHER', 'TREASURE', 'TWS', 'Take That', 'Tame Impala', 'The Beatles', 'The Jackson 5', 'The Wanted', 'Westlife', "Why Don't We", 'Wisin & Yandel', 'ZEROBASEONE']   # bands / groups: group shots are allowed and the single-face identity check is skipped
# Florence + The Machine is a band: we search for the frontwoman, but keep the Spotify id of the band for Wikidata.
SEARCH_NAME = {}   # used for Deezer / Wikipedia fallbacks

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

CUR_GROUP = False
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
        if len(fl) >= 3 and not CUR_GROUP and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": f"{len(fl)} faces (group shot)"}
        x, y, fw, fh = max(fl, key=lambda b: b[2])
        r["face_frac"] = fw / sw
        r["face_cy"] = (y + fh / 2) / sh
        if r["face_frac"] < (0.03 if CUR_GROUP else FACE_MIN_FRAC) and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": "face too small"}
        if not (0.10 <= r["face_cy"] <= 0.65) and not CUR_GROUP and TRUST.get(source, 0) < 1: return {**r, "ok": False, "why": "face placement"}
    return r

def score(r, source):
    ff = r.get("face_frac", 0.15)
    place = 1 - abs(r.get("face_cy", 0.35) - 0.35) * 1.5
    res = min(1.0, min(r["w"], r["h"]) / 1200)
    return (ff * 3.0 + min(r["sharp"] / 800, 1.0) * 1.2 + res * 0.8 + place * 0.6) * (0.55 + 0.45 * TRUST.get(source, 0.4))


# ------------------------------------------------------------------------------ main flow
def process(name, sid, n, root):
    global CUR_GROUP
    CUR_GROUP = name in GROUPS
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
    fr = None if CUR_GROUP else fr_mod(); anchors = []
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
    out = os.path.join(root, "photo_review2.jpg"); sheet.save(out, quality=88); print("\nOverview sheet:", out)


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
    with open(os.path.join(a.root, "photo_report2.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["artist", "file", "source", "pick", "usable", "why_rejected", "faces", "face_frac", "sharpness", "id_distance", "url"])
        w.writerows(report)
    overview(a.root, names, a.n)
    print("Done. Approved photos are in approved/<slug>/ . Skim photo_review2.jpg and delete any you dislike.")


if __name__ == "__main__":
    main()
