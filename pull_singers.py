#!/usr/bin/env python3
"""
pull_singers.py - fresh kworb data + artist photos for the singers in singers_100_for_images.xlsx

Run from ~/PopByNumbers/repo (needs internet; openpyxl optional, falls back to a CSV/txt):

    python3 pull_singers.py singers_100_for_images.xlsx            # data + photos
    python3 pull_singers.py singers_100_for_images.xlsx --push     # ...then git add/commit/push
    python3 pull_singers.py singers_100_for_images.xlsx --data-only
    python3 pull_singers.py singers_100_for_images.xlsx --photos-only
    python3 pull_singers.py names.txt                              # plain list, one name per line
    python3 pull_singers.py singers.xlsx --max-age 1               # stricter freshness (days, default 3)
    python3 pull_singers.py singers.xlsx --only "Brandy,Monica"    # subset

What it does
  1. Reads the "Singers" sheet: column "Singer" and column "Matchup partner suggestion"
     (partner cells like "Brandy (R&B)" or "Brandy / Monica" are split and cleaned), dedupes.
  2. DATA: for each name finds the Spotify artist ID
        kworb_ids.json cache -> existing kworb_data names -> kworb listeners list -> Wikidata (P1902)
     then downloads https://kworb.net/spotify/artist/<id>_songs.html and writes
     kworb_data/<id>.json in exactly the format sync_kworb.py uses. Anything updated within
     --max-age days is skipped. New IDs are saved back into kworb_ids.json.
  3. PHOTOS: a name counts as "has a photo" if any of these exist:
        approved/<slug>/N.jpg, artists/<slug>.jpg, deezer_photos/<slug>.jpg, source_test4/<slug>/*.jpg
     Names with none get a Deezer artist picture (picture_xl) in deezer_photos/<slug>.jpg.
     Deezer matches must be an exact normalised name match (else listed as FUZZY, not saved).
  4. Writes singers_pull_report.txt: unresolved IDs, stale/failed data, no-photo names, fuzzy Deezer hits.
"""
import sys, os, re, json, time, glob, html, unicodedata, subprocess, urllib.request, urllib.parse, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
H = {"User-Agent": "Mozilla/5.0"}
DATA = "kworb_data"; IDS = "kworb_ids.json"; PH = "deezer_photos"
os.makedirs(DATA, exist_ok=True); os.makedirs(PH, exist_ok=True)

args = sys.argv[1:]
def opt(flag, default=None):
    if flag in args:
        i = args.index(flag)
        return args[i + 1] if i + 1 < len(args) else default
    return default
SRC = next((a for a in args if not a.startswith("--") and a not in (opt("--max-age"), opt("--only"))), None)
PUSH = "--push" in args
DO_DATA = "--photos-only" not in args
DO_PHOTOS = "--data-only" not in args
MAX_AGE = int(opt("--max-age", 3))
ONLY = [s.strip().lower() for s in (opt("--only") or "").split(",") if s.strip()]

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)

def get(url, binary=False, tries=4):
    wait = 3
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30) as r:
                d = r.read()
                return d if binary else d.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(wait); wait *= 2
        except Exception:
            time.sleep(wait); wait *= 2
    return None

# ------------------------------------------------------------------ names
def clean_cell(s):
    s = re.sub(r"\([^)]*\)", "", str(s or ""))          # drop "(R&B)" notes
    out = []
    for part in re.split(r"\s*(?:/|;|\+|\bvs\.?\b)\s*", s):
        part = part.strip(" -–—,")
        if part and part.lower() not in ("none", "n/a", "-", "tbd"): out.append(part)
    return out

def xlsx_rows(path, sheet="Singers"):
    """Stdlib-only xlsx reader (no openpyxl needed)."""
    import zipfile, xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(path)
    sst = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            sst.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    sheets = wb.find("m:sheets", ns).findall("m:sheet", ns)
    pick = next((x for x in sheets if x.get("name") == sheet), sheets[0])
    t = rels[pick.get("{%s}id" % ns["r"])].lstrip("/")
    ws = ET.fromstring(z.read(t if t.startswith("xl/") else "xl/" + t))
    rows = []
    for row in ws.iter("{%s}row" % ns["m"]):
        cells = {}
        for c in row.findall("m:c", ns):
            col = 0
            for ch in re.match(r"[A-Z]+", c.get("r")).group(): col = col * 26 + ord(ch) - 64
            v = c.find("m:v", ns); ty = c.get("t")
            if ty == "inlineStr": val = "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"]))
            elif v is None: val = None
            elif ty == "s": val = sst[int(v.text)]
            else: val = v.text
            cells[col - 1] = val
        rows.append(tuple(cells.get(i) for i in range(max(cells) + 1)) if cells else ())
    return rows

def read_names(path):
    names = []
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            ws = wb["Singers"] if "Singers" in wb.sheetnames else wb.worksheets[0]
            rows = list(ws.iter_rows(values_only=True))
        except ImportError:
            rows = xlsx_rows(path)
        hdr = next(i for i, r in enumerate(rows) if r and any(str(c).strip().lower() == "singer" for c in r if c))
        cols = [str(c or "").strip().lower() for c in rows[hdr]]
        si = cols.index("singer")
        pi = next((i for i, c in enumerate(cols) if c.startswith("matchup")), None)
        for r in rows[hdr + 1:]:
            if not r or len(r) <= si or not r[si]: continue
            names += clean_cell(r[si])
            if pi is not None and len(r) > pi and r[pi]: names += clean_cell(r[pi])
    else:
        names = [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")]
    seen, out = set(), []
    for n in names:
        k = norm(n)
        if k and k not in seen: seen.add(k); out.append(n)
    return out

# ------------------------------------------------------------------ id resolution
ids = json.load(open(IDS, encoding="utf-8")) if os.path.exists(IDS) else {}
by_norm = {norm(k): v[0] for k, v in ids.items() if v and v[0]}
for f in glob.glob(f"{DATA}/*.json"):
    if f.endswith("index.json"): continue
    try:
        d = json.load(open(f, encoding="utf-8")); by_norm.setdefault(norm(d["name"]), d["id"])
    except Exception: pass

_listing = None
def kworb_listing():
    global _listing
    if _listing is None:
        _listing = {}
        for page in ("listeners.html", "artists.html"):
            p = get(f"https://kworb.net/spotify/{page}")
            for i, n in re.findall(r'<a href="artist/([A-Za-z0-9]{22})_songs\.html">(.*?)</a>', p or ""):
                _listing.setdefault(norm(html.unescape(n)), i)
    return _listing

def wikidata_id(name):
    q = urllib.parse.urlencode({"action": "wbsearchentities", "search": name, "language": "en", "type": "item", "limit": 6, "format": "json"})
    r = get("https://www.wikidata.org/w/api.php?" + q)
    if not r: return None
    for hit in json.loads(r).get("search", []):
        e = get(f"https://www.wikidata.org/wiki/Special:EntityData/{hit['id']}.json")
        if not e: continue
        ent = json.loads(e)["entities"][hit["id"]]
        cl = ent.get("claims", {}).get("P1902")
        if cl and norm(ent["labels"].get("en", {}).get("value", "")) == norm(name):
            return cl[0]["mainsnak"]["datavalue"]["value"]
        time.sleep(0.3)
    return None

def resolve(name):
    k = norm(name)
    if k in by_norm: return by_norm[k]
    i = kworb_listing().get(k) or wikidata_id(name)
    if i:
        by_norm[k] = i; ids[name] = [i, "pull_singers"]
    return i

# ------------------------------------------------------------------ kworb fetch (same parsing as sync_kworb.py)
num = lambda s: int(s.replace(",", "")) if s.strip().replace(",", "").lstrip("-").isdigit() else 0
def fetch_artist(i):
    p = get(f"https://kworb.net/spotify/artist/{i}_songs.html")
    if not p: return None
    u = re.search(r"Last updated: (\d{4}/\d\d/\d\d)", p)
    nm = re.search(r"<title>(.*?)</title>", p)
    summ = {}
    for lab in ("Streams", "Daily", "Tracks"):
        m = re.search(r'<td class="text">' + lab + r'</td><td>([\d,]+)</td>', p)
        if m: summ[lab] = num(m.group(1))
    if "addpos" not in p: return None
    body = p[p.index("addpos"):]
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", t)).strip(), num(a), num(b)]
            for t, a, b in re.findall(r'<tr><td class="text"><div>(.*?)</div></td><td>([\d,]+)</td><td>([\d,]+)</td></tr>', body)]
    if not rows: return None
    name = html.unescape(nm.group(1).split(" - ")[0]).strip() if nm else i
    return {"id": i, "name": name, "updated": u.group(1) if u else "", "summary": summ, "rows": rows}

def fresh(i):
    f = f"{DATA}/{i}.json"
    if not os.path.exists(f): return False
    try:
        u = json.load(open(f, encoding="utf-8")).get("updated", "")
        d = datetime.datetime.strptime(u, "%Y/%m/%d").date()
        return (datetime.date.today() - d).days <= MAX_AGE
    except Exception: return False

# ------------------------------------------------------------------ photos
def have_photo(n):
    s = slug(n)
    return bool(glob.glob(f"approved/{s}/*.jpg") or glob.glob(f"artists/{s}.jpg") or
                glob.glob(f"{PH}/{s}.jpg") or glob.glob(f"source_test4/{s}/*.jpg"))

def deezer_photo(n):
    r = get("https://api.deezer.com/search/artist?" + urllib.parse.urlencode({"q": n, "limit": 8}))
    if not r: return None, None
    data = json.loads(r).get("data", [])
    exact = [x for x in data if norm(x["name"]) == norm(n)]
    if exact:
        x = max(exact, key=lambda x: x.get("nb_fan", 0))
        img = x.get("picture_xl") or x.get("picture_big")
        if img and "/artist//" not in img:
            b = get(img, binary=True)
            if b and len(b) > 5000: return b, x["name"]
        return None, None
    return None, ("FUZZY: " + ", ".join(x["name"] for x in data[:3])) if data else None

# ------------------------------------------------------------------ main
def main():
    if not SRC: sys.exit(__doc__)
    names = read_names(SRC)
    if ONLY: names = [n for n in names if n.lower() in ONLY]
    print(f"{len(names)} unique names from {SRC}")
    rep = {"no_id": [], "data_fail": [], "no_photo": [], "fuzzy": []}
    got = skipped = 0

    if DO_DATA:
        print("\n== DATA ==")
        for k, n in enumerate(names, 1):
            i = resolve(n)
            if not i:
                print(f"[{k}/{len(names)}] NO ID  {n}"); rep["no_id"].append(n); continue
            if fresh(i):
                print(f"[{k}/{len(names)}] fresh  {n}"); skipped += 1; continue
            d = fetch_artist(i)
            if not d:
                print(f"[{k}/{len(names)}] FAIL   {n} ({i})"); rep["data_fail"].append(f"{n} ({i})"); continue
            json.dump(d, open(f"{DATA}/{i}.json", "w", encoding="utf-8"), ensure_ascii=False)
            got += 1
            print(f"[{k}/{len(names)}] saved  {n}  rows={len(d['rows'])} updated={d['updated']}")
            if got % 10 == 0: json.dump(ids, open(IDS, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            time.sleep(1)
        json.dump(ids, open(IDS, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        # rebuild index.json if the repo keeps one
        try:
            idx = []
            for f in sorted(glob.glob(f"{DATA}/*.json")):
                if f.endswith("index.json"): continue
                d = json.load(open(f, encoding="utf-8"))
                idx.append({"id": d["id"], "name": d["name"], "updated": d.get("updated", ""), "rows": len(d["rows"])})
            json.dump(idx, open(f"{DATA}/index.json", "w", encoding="utf-8"), ensure_ascii=False)
        except Exception as e: print("index.json not rebuilt:", e)

    if DO_PHOTOS:
        print("\n== PHOTOS ==")
        for k, n in enumerate(names, 1):
            if have_photo(n): continue
            b, info = deezer_photo(n)
            if b:
                open(f"{PH}/{slug(n)}.jpg", "wb").write(b); print(f"[{k}] photo  {n}  (Deezer: {info})")
            else:
                rep["no_photo"].append(n)
                if info: rep["fuzzy"].append(f"{n} -> {info}")
                print(f"[{k}] NONE   {n}  {info or ''}")
            time.sleep(0.5)

    with open("singers_pull_report.txt", "w", encoding="utf-8") as f:
        f.write(f"Run {datetime.datetime.now():%Y-%m-%d %H:%M}   names={len(names)}  saved={got}  already fresh={skipped}\n")
        for t, lab in (("no_id", "NO SPOTIFY ID FOUND (add to kworb_ids.json by hand: \"Name\": [\"22charID\", \"\"])"),
                       ("data_fail", "KWORB FETCH FAILED"), ("no_photo", "NO PHOTO (add manually to approved/<slug>/1.jpg)"),
                       ("fuzzy", "DEEZER FUZZY MATCHES (not saved - check)")):
            f.write(f"\n## {lab}  ({len(rep[t])})\n" + "\n".join(rep[t]) + "\n")
    print(f"\nDone. saved {got}, fresh {skipped}, no id {len(rep['no_id'])}, data fail {len(rep['data_fail'])}, "
          f"no photo {len(rep['no_photo'])}.  See singers_pull_report.txt")

    if PUSH:
        subprocess.run(["git", "add", DATA, IDS, PH])
        subprocess.run(["git", "commit", "-m", f"Fresh kworb data + photos for singers ({datetime.date.today()})"])
        subprocess.run(["git", "push"])

main()
