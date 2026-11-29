#!/usr/bin/env python3
"""grammy_pull.py - pull fresh kworb data for every 2027 Grammy nominee and rank each category by Spotify streams.
Run from ~/PopByNumbers/repo (needs kworb_full.py next to it; standard library only):
    python3 grammy_pull.py
Optional: grammy_ids.txt with lines  Name=SPOTIFYID  for artists kworb's all-time list doesn't contain.
Writes grammy_out/ranked.csv (every category, ranked), grammy_out/report.txt (unmatched / needs-a-look rows),
grammy_out/raw/<slug>_songs.json and _albums.json (untouched kworb rows). Safe to re-run: existing raw files are reused
unless you pass  refresh  (kworb data older than 3 days should be refreshed)."""
import sys, os, re, json, csv, time, unicodedata, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kworb_full as K
REFRESH = "refresh" in sys.argv
OUT = "grammy_out"; RAW = OUT + "/raw"; os.makedirs(RAW, exist_ok=True)
SPEC = json.load(open("grammy_spec.json"))
slug = K.slug
def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    return re.sub(r"[^a-z0-9]", "", s)
def albums_parse(page):
    rows = []
    for cells, raw in K.rows(page):
        if len(cells) < 2: continue
        nums = [c for c in cells[1:] if re.fullmatch(r"[\d,]{5,}", c)]
        if not nums: continue
        rows.append({"title": re.sub(r"^\^\s*", "", cells[0]).strip(), "streams": int(nums[0].replace(",", ""))})
    return rows
ids = {}
if os.path.exists("grammy_ids.txt"):
    for l in open("grammy_ids.txt", encoding="utf-8"):
        if "=" in l:
            n, i = l.strip().split("=", 1); ids[slug(n)] = i.strip()
need = {}
for cat, kind, items in SPEC:
    for a, t in items:
        need.setdefault(a, set()).add("albums" if kind == "album" else "songs")
KNOWN = {"taylorswift":"06HL4z0CvFAxyc27GXpf02","brunomars":"0du5cEVh5yTK9QJze8zA0C","rosalia":"7ltDVBr6mKbRvohxheJ9h1",
         "tameimpala":"5INjqkS1o8h1imAzPqGZBb","arianagrande":"66CXWjxzNUsdJxJ2JdwvnR"}
def artist_index2():
    idx = {}
    for url in ("https://kworb.net/spotify/artists.html", "https://kworb.net/spotify/listeners.html"):
        page = K.get(url)
        if not page: print("could not load", url); continue
        print(url, "->", len(page), "chars")
        for m in re.finditer(r'<a\s+href=["\']?[^"\'>]*?([0-9A-Za-z]{22})(?:_songs)?\.html["\']?[^>]*>(.*?)</a>', page, flags=re.S | re.I):
            name = K.txt(m.group(2))
            if name: idx.setdefault(slug(name), (name, m.group(1)))
        time.sleep(3)
    print("kworb artist index:", len(idx), "artists")
    return idx
idx = artist_index2()
for _k, _v in KNOWN.items(): idx.setdefault(_k, (_k, _v))
def aid(a):
    return ids.get(slug(a)) or (idx.get(slug(a)) or (None, None))[1]
missing = []
for a, kinds in sorted(need.items()):
    i = aid(a)
    if not i: missing.append(a); continue
    for k in kinds:
        fp = f"{RAW}/{slug(a)}_{k}.json"
        if os.path.exists(fp) and not REFRESH: continue
        page = K.get(f"https://kworb.net/spotify/artist/{i}_{'songs' if k == 'songs' else 'albums'}.html")
        time.sleep(4)
        if not page: missing.append(a + " (" + k + ")"); continue
        if k == "songs":
            tot, songs = K.parse_songs(page)
            data = {"artist": a, "id": i, "pulled": datetime.date.today().isoformat(), "total": tot[0] if tot else sum(s for _, s, _ in songs),
                    "rows": [{"title": t, "streams": s, "feat": f} for t, s, f in songs]}
        else:
            data = {"artist": a, "id": i, "pulled": datetime.date.today().isoformat(), "rows": albums_parse(page)}
        json.dump(data, open(fp, "w"), ensure_ascii=False)
        print("pulled", a, k, len(data["rows"]))
def load(a, k):
    fp = f"{RAW}/{slug(a)}_{k}.json"
    return json.load(open(fp)) if os.path.exists(fp) else None
out = []; rep = []
for cat, kind, items in SPEC:
    res = []
    for a, t in items:
        if kind == "artist":
            d = load(a, "songs")
            res.append((d["total"] if d else None, a, a, "", "total streams" if d else "NO DATA"))
            continue
        d = load(a, "albums" if kind == "album" else "songs")
        if not d: res.append((None, a, t, "", "NO DATA")); continue
        nt = norm(t); hits = [r for r in d["rows"] if norm(r["title"]) == nt] or [r for r in d["rows"] if nt and norm(r["title"]).startswith(nt)]
        if not hits: res.append((None, a, t, "", "NOT FOUND")); continue
        b = max(hits, key=lambda r: r["streams"])
        others = "; ".join(f'{r["title"]} {r["streams"]:,}' for r in hits if r is not b)
        res.append((b["streams"], a, t, b["title"], "ok" + (" (other versions: " + others + ")" if others else "")))
    res.sort(key=lambda x: -(x[0] or -1))
    for n, (s, a, t, mt, st) in enumerate(res, 1):
        out.append([cat, kind, n, a, t, s if s is not None else "", mt, st])
        if st.startswith("NOT") or st.startswith("NO") or "other versions" in st:
            rep.append(f"{cat} | {a} - {t}: {st}")
with open(OUT + "/ranked.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["category", "kind", "rank", "artist", "nominee", "streams", "kworb_title", "status"]); w.writerows(out)
open(OUT + "/report.txt", "w", encoding="utf-8").write("\n".join(rep) + "\n\nNO KWORB ID FOUND (add Name=ID to grammy_ids.txt):\n" + "\n".join(sorted(set(missing))))
print("done ->", OUT + "/ranked.csv"); print(len(rep), "rows need a look; see", OUT + "/report.txt")
if missing: print("no kworb id for:", ", ".join(sorted(set(missing))))
