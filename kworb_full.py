#!/usr/bin/env python3
"""kworb_full.py - pull FULL kworb song pages (every song, not just the top 30) and YouTube lists.

Run from ~/PopByNumbers/repo (no installs needed, standard library only):

  python3 kworb_full.py songs "Taylor Swift" "Ariana Grande" "Nicki Minaj"
  python3 kworb_full.py songs --file names.txt            # one artist per line; "Name=SPOTIFYID" forces an id
  python3 kworb_full.py youtube topvideos_female topvideos_korean topvideos_hispanophone

Output (all in ./kworb_full/):
  songs/<slug>.csv      rank,title,streams,is_feature       every song kworb lists for the artist
  totals.csv            artist,id,total,as_lead,solo,as_feature,pct_lead,n_songs,
                        s1,s2,s3,s5,s10,s20,s30,s50,s100,s200,s300,s500   (streams of the Nth song; blank if fewer songs)
  youtube/<page>.csv    rank,title,views                    one file per kworb youtube list page
Artist names are matched against kworb's all-time artist list (https://kworb.net/spotify/artists.html).
Anything it cannot find is printed at the end: rerun with "Name=ID" (the id is in the artist's kworb url).
Be polite: it waits 4 seconds between pages.
"""
import sys, os, re, csv, time, html, unicodedata, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (PopByNumbers personal stats project)"}
OUT = "kworb_full"
NS = [1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500]

def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            print("  retry", k + 1, url, e)
            time.sleep(5 * (k + 1))
    return None

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def txt(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ").strip()

def num(s):
    d = re.sub(r"[^\d]", "", s)
    return int(d) if d else None

def rows(page):
    """yield list of cell texts, plus the raw cell html, for every table row"""
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S | re.I):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)
        if cells:
            yield [txt(c) for c in cells], cells

def artist_index():
    page = get("https://kworb.net/spotify/artists.html")
    if not page:
        sys.exit("could not load kworb artist list")
    idx = {}
    for m in re.finditer(r'<a href="(?:\.?/?artist/)?([0-9A-Za-z]{22})(?:_songs)?\.html"[^>]*>(.*?)</a>', page, flags=re.S):
        name = txt(m.group(2))
        idx.setdefault(slug(name), (name, m.group(1)))
    print("kworb artist list:", len(idx), "artists")
    return idx

def parse_songs(page):
    t = re.sub(r"\s+", " ", txt(page))
    tot = None
    m = re.search(r"Total[^\d]{0,12}([\d,]{5,}).{0,80}?As lead[^\d]{0,12}([\d,]{5,}).{0,80}?Solo[^\d]{0,12}([\d,]{5,}).{0,80}?As feature[^\d]{0,12}([\d,]+)", t, flags=re.I)
    if m:
        tot = [num(x) for x in m.groups()]
    songs = []
    for cells, raw in rows(page):
        if len(cells) < 2:
            continue
        s = num(cells[1])
        title = cells[0]
        if s is None or not title or title.lower() in ("song", "title"):
            continue
        feat = title.startswith("*") or title.endswith("*") or "*" in cells[0][:2]
        songs.append((title.strip("* ").strip(), s, feat))
    songs.sort(key=lambda x: -x[1])
    return tot, songs

def do_songs(names, idx):
    os.makedirs(f"{OUT}/songs", exist_ok=True)
    newfile = not os.path.exists(f"{OUT}/totals.csv")
    tf = open(f"{OUT}/totals.csv", "a", newline="", encoding="utf-8")
    tw = csv.writer(tf)
    if newfile:
        tw.writerow(["artist", "id", "total", "as_lead", "solo", "as_feature", "pct_lead", "n_songs"] + [f"s{n}" for n in NS])
    missing = []
    for raw in names:
        if "=" in raw:
            name, aid = [x.strip() for x in raw.split("=", 1)]
        else:
            name = raw.strip()
            hit = idx.get(slug(name))
            if not hit:
                missing.append(name); continue
            aid = hit[1]
        print("pulling", name, aid)
        page = get(f"https://kworb.net/spotify/artist/{aid}_songs.html")
        time.sleep(4)
        if not page:
            missing.append(name); continue
        tot, songs = parse_songs(page)
        if not songs:
            print("  no rows parsed - kworb layout may have changed"); missing.append(name); continue
        with open(f"{OUT}/songs/{slug(name)}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["rank", "title", "streams", "is_feature"])
            for i, (t, s, ft) in enumerate(songs, 1):
                w.writerow([i, t, s, int(ft)])
        total = tot[0] if tot else sum(s for _, s, _ in songs)
        lead = tot[1] if tot else sum(s for _, s, ft in songs if not ft)
        solo = tot[2] if tot else ""
        feat = tot[3] if tot else sum(s for _, s, ft in songs if ft)
        tw.writerow([name, aid, total, lead, solo, feat, round(100 * lead / total, 2) if total else "", len(songs)] +
                    [songs[n - 1][1] if len(songs) >= n else "" for n in NS])
        tf.flush()
        print(f"  {len(songs)} songs, top: {songs[0][0]} {songs[0][1]:,}")
    tf.close()
    if missing:
        print("\nNOT FOUND (rerun with Name=ID):", ", ".join(missing))

def do_youtube(pages):
    os.makedirs(f"{OUT}/youtube", exist_ok=True)
    for p in pages:
        p = p.replace(".html", "")
        page = get(f"https://kworb.net/youtube/{p}.html")
        time.sleep(4)
        if not page:
            continue
        n = 0
        with open(f"{OUT}/youtube/{p}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["rank", "title", "views"])
            for cells, raw in rows(page):
                if len(cells) >= 3 and cells[0].isdigit():
                    v = num(cells[2]) if num(cells[2]) and num(cells[2]) > 1000 else None
                    if v is None:
                        for c in cells[2:]:
                            if num(c) and num(c) > 1000:
                                v = num(c); break
                    if v:
                        w.writerow([cells[0], cells[1], v]); n += 1
        print(p, n, "rows")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    mode, rest = sys.argv[1], sys.argv[2:]
    if mode == "songs":
        if rest[0] == "--file":
            names = [l.strip() for l in open(rest[1], encoding="utf-8") if l.strip() and not l.startswith("#")]
        else:
            names = rest
        need_idx = any("=" not in n for n in names)
        do_songs(names, artist_index() if need_idx else {})
    elif mode == "youtube":
        do_youtube(rest)
    else:
        sys.exit(__doc__)
