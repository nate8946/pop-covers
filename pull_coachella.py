#!/usr/bin/env python3
# pull_coachella.py - fresh kworb per-song pages for the Coachella lineup. Run from ~/PopByNumbers/repo
import os, re, time, random, unicodedata, urllib.request
NAMES = ["Dua Lipa", "Madonna", "Zara Larsson", "Steve Lacy", "JISOO", "Diljit Dosanjh", "Peggy Gou", "Kehlani", "Giorgio Moroder", "Social Distortion", "Pinegrove", "Leon Thomas", "Drain Gang", "Milo J", "SG Lewis", "Kelela", "Fetty Wap", "The Damned", "ATARASHII GAKKO!", "Nettspend", "American Football", "La Dispute", "Bea Miller", "Gang of Youths", "Rafael", "Tame Impala", "Phoebe Bridgers", "Weezer", "Tiesto", "Martin Garrix", "Robyn", "Role Model", "ADELA", "Maneskin", "Solomun", "NCT", "Enigma", "Underworld", "Charlotte de Witte", "Leon Bridges", "Cloonee", "Magdalena Bay", "Barry Can't Swim", "Boy Harsher", "KI/KI", "Mariah the Scientist", "Bad Gyal", "underscores", "SB19", "Murda Beatz", "SZA", "Don Toliver", "Kygo", "Empire of the Sun", "The Neighbourhood", "Becky G", "BABYMONSTER", "Four Tet", "Remi Wolf", "Tove Lo", "Victoria Monet", "EsDeeKid", "Caroline Polachek", "Chase & Status", "MUNA", "Jorja Smith", "The Avalanches", "Freddie Gibbs", "Shygirl", "Ayra Starr", "Zack Fox", "Fat Dog", "Genesis Owusu", "Lambrini Girls", "Daddy Yankee", "Justice", "Sara Landry", "Amelie Lens", "Boris Brejcha", "Pennywise", "Basement", "Twin Tribes", "Los Pibes Chorros", "Kolter", "Dinner Party", "Jazzy", "Chanel Beads", "Sidney Charles"]
KNOWN = {"Dua Lipa": "6M2wZ9GZgrQXHCFfjv46we", "Madonna": "6tbjWDEIzxoDsBA1FuhfPW", "Zara Larsson": "1Xylc3o4UrD53lo9CvFvVg", "Steve Lacy": "57vWImR43h4CaDao012Ofp", "JISOO": "6UZ0ba50XreR4TM8u322gs", "Peggy Gou": "2mLA48B366zkELXYx7hcDN", "Kehlani": "0cGUm45nv7Z6M6qdXYQGTX", "Leon Thomas": "0nnBZ8FXWjG9wZgM2cpfeb", "Fetty Wap": "6PXS4YHDkKvl1wkIl4V8DL", "Tame Impala": "5INjqkS1o8h1imAzPqGZBb", "Phoebe Bridgers": "1r1uxoy19fzMxunt3ONAkG", "Tiesto": "2o5jDhtHVPhrJdv3cEQ99Z", "Martin Garrix": "60d24wfXkVzDSfLS6hyCjZ", "Role Model": "1dy5WNgIKQU6ezkpZs4y8z", "Maneskin": "0lAWpj5szCSwM4rUMHYmrr", "NCT": "48eO052eSDcn8aTxiv6QaG", "Mariah the Scientist": "7HO5fOXE4gh3lzZn64tX2E", "Bad Gyal": "4F4pp8NUW08JuXwnoxglpN", "SZA": "7tYKF4w9nC0nq9CsPZTHyP", "Don Toliver": "4Gso3d4CscCijv0lmajZWs", "Kygo": "23fqKkggKUBHNkbKtXEls4", "Empire of the Sun": "67hb7towEyKvt5Z8Bx306c", "The Neighbourhood": "77SW9BnxLY8rJ0RciFqkHh", "Becky G": "4obzFoKoKRHIphyHzJ35G3", "BABYMONSTER": "1SIocsqdEefUTE6XKGUiVS", "Tove Lo": "4NHQUGzhtTLFvgF5SZesLK", "Victoria Monet": "63XBtGSEZINSyXylZxEUbv", "Jorja Smith": "1CoZyIx7UvdxT5c8UkMzHd", "Ayra Starr": "3ZpEKRjHaHANcpk10u6Ntq", "Daddy Yankee": "4VMYDCV2IEDYJArk749S6m", "Justice": "1gR0gsQYfi6joyO1dlp76N"}
OUT = "sources/kworb_coachella"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) PopByNumbers-research"}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "ignore")
nm = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode())
ids = dict(KNOWN)
need = [n for n in NAMES if n not in ids]
if need:
    # kworb top-artists list (name -> id) to find acts not already known
    for page in ("listeners.html", "artists.html"):
        try:
            html = get("https://kworb.net/spotify/" + page)
        except Exception as e:
            print("list page failed", page, e); continue
        found = {nm(t): i for i, t in re.findall(r'href="artist/([A-Za-z0-9]+)\.html">([^<]+)<', html)}
        for n in need:
            if n not in ids and nm(n) in found: ids[n] = found[nm(n)]
        time.sleep(2)
print("ids found for %d of %d acts; no kworb id for: %s" % (len(ids), len(NAMES), [n for n in NAMES if n not in ids]))
ok = 0
for i, (n, sid) in enumerate(ids.items(), 1):
    fn = os.path.join(OUT, nm(n) + ".html")
    try:
        data = get("https://kworb.net/spotify/artist/%s_songs.html" % sid)
        open(fn, "w", encoding="utf-8").write(data); ok += 1
        print("OK   [%d/%d] %s" % (i, len(ids), n))
    except Exception as e:
        print("MISS [%d/%d] %s %s" % (i, len(ids), n, e))
    time.sleep(random.uniform(1.5, 3.0))
print("Done. saved %d of %d -> %s (paste me the last ~15 lines)" % (ok, len(ids), OUT))
