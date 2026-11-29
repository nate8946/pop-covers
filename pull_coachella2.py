#!/usr/bin/env python3
# pull_coachella2.py - fresh kworb per-song pages for the rest of the Coachella lineup.
# Finds each act's Spotify id via kworb's top-artist lists, then MusicBrainz as a fallback.
# Run from ~/PopByNumbers/repo:  python3 pull_coachella2.py
import os, re, json, time, random, unicodedata, urllib.request, urllib.parse
NAMES = ["Dua Lipa", "Madonna", "Zara Larsson", "Steve Lacy", "JISOO", "Diljit Dosanjh", "Peggy Gou", "Kehlani", "Solid Grooves", "Giorgio Moroder", "Social Distortion", "Pinegrove", "Angine de Poitrine", "Leon Thomas", "Drain Gang", "Snow Strippers", "Mike D 5D", "CHRIS STASSY", "Milo J", "SG Lewis", "Kelela", "Franky Rizardo", "Fetty Wap", "Vintage Culture", "The Damned", "ATARASHII GAKKO!", "Nettspend", "American Football", "xaviersobased", "La Dispute", "Haute & Freddy", "The Hellp", "Disco Dom", "MPH", "Bella Kay", "This Is Lorelei", "The Womack Sisters", "mary in the junkyard", "Close Friends Only", "Obskür", "Jacob Lusk", "LEENALCHI", "Bea Miller", "Gang of Youths", "Love Spells", "Rafael", "Nirosta Steel", "Ragie Ban", "Eli", "Las Petunias", "Violet Grohl", "Jackie Hollander", "Jamback", "Marsolo", "NOYA", "Tame Impala", "Phoebe Bridgers", "Weezer", "Tiësto", "Martin Garrix", "Robyn", "Role Model", "ADÉLA", "Måneskin", "Solomun", "NCT", "Enigma", "Underworld", "Charlotte de Witte", "Leon Bridges", "Cloonee", "Magdalena Bay", "Barry Can't Swim", "Boy Harsher", "KI/KI", "Mariah the Scientist", "Bad Gyal", "Basement", "Brutalismus 3000", "Beltran", "underscores", "SB19", "Twin Tribes", "Odeal", "Bassvictim", "Los Pibes Chorros", "Tiffany Day", "no na", "Mathame", "ear", "Vandelux", "rommulas", "Apollonia", "Getdown Services", "Good Neighbours", "First Day Back", "Jimi Jules", "Twisted Teens", "Murda Beatz", "Villanelle", "Kolter", "Sidney Charles", "La Texana", "OMRI", "Volkoder", "Zimmer90", "LuSiD", "Dream Boat", "SZA", "Don Toliver", "DOM DOLLA", "Kygo", "Empire of the Sun", "Four Tet", "The Neighbourhood", "Becky G", "BABYMONSTER", "Amelie Lens", "Sara Landry", "Remi Wolf", "Tove Lo", "Victoria Monét", "EsDeeKid", "Caroline Polachek", "Chase & Status", "MUNA", "Boris Brejcha", "Jorja Smith", "The Avalanches", "BOLO", "Pennywise", "Freddie Gibbs", "Shygirl", "Julia Wolf", "Odd Mob", "Ayra Starr", "Lambrini Girls", "AKRIILA", "Dinner Party", "Silva Bumpa", "DJ Habibeats", "Chanel Beads", "Adam Ten", "Zack Fox", "Fat Dog", "Omar+", "Genesis Owusu", "Joshua Slone", "The Mainliners", "Marten Lou", "Alex Wann", "ChaseWest", "Florence Road", "Jazzy", "TUL8TE", "Jakob Nowell", "Talón", "Klave Efectiva", "Daddy Yankee", "Justice"]
OUT = "sources/kworb_coachella"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) PopByNumbers-research"}
def get(u, tries=2):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "ignore")
        except Exception as e:
            err = e; time.sleep(2)
    raise err
nm = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode())
have = {f[:-5] for f in os.listdir(OUT) if f.endswith(".html")}
todo = [n for n in NAMES if nm(n) not in have]
print("already saved:", len(NAMES) - len(todo), " to do:", len(todo))
# 1) kworb lists (name -> id)
found = {}
for page in ("listeners.html", "artists.html", "listeners2.html"):
    try:
        html = get("https://kworb.net/spotify/" + page)
        for i, t in re.findall(r'href="artist/([A-Za-z0-9]+)\.html"[^>]*>([^<]+)<', html):
            found.setdefault(nm(t), i)
        print("list", page, "ok, names so far:", len(found))
    except Exception as e:
        print("list", page, "failed:", e)
    time.sleep(2)
ids = {n: found[nm(n)] for n in todo if nm(n) in found}
print("ids from kworb lists:", len(ids), "of", len(todo))
# 2) MusicBrainz fallback (Spotify id from artist url relations)
def mb(name):
    q = urllib.parse.quote('artist:"%s"' % name)
    js = json.loads(get("https://musicbrainz.org/ws/2/artist/?query=%s&fmt=json&limit=3" % q))
    for a in js.get("artists", []):
        if nm(a["name"]) != nm(name): continue
        time.sleep(1.1)
        d = json.loads(get("https://musicbrainz.org/ws/2/artist/%s?inc=url-rels&fmt=json" % a["id"]))
        for r in d.get("relations", []):
            m = re.search(r"open\.spotify\.com/artist/([A-Za-z0-9]+)", r.get("url", {}).get("resource", ""))
            if m: return m.group(1)
    return None
for n in todo:
    if n in ids: continue
    try:
        sid = mb(n)
        if sid: ids[n] = sid
    except Exception as e:
        print("MB fail", n, e)
    time.sleep(1.1)
print("ids total:", len(ids), "of", len(todo), " no id for:", [n for n in todo if n not in ids])
# 3) pull kworb song pages
ok = 0
for i, (n, sid) in enumerate(ids.items(), 1):
    try:
        data = get("https://kworb.net/spotify/artist/%s_songs.html" % sid)
        if "Song Title" not in data: raise Exception("no song table")
        open(os.path.join(OUT, nm(n) + ".html"), "w", encoding="utf-8").write(data); ok += 1
        print("OK   [%d/%d] %s" % (i, len(ids), n))
    except Exception as e:
        print("MISS [%d/%d] %s %s" % (i, len(ids), n, e))
    time.sleep(random.uniform(1.5, 3.0))
print("Done. saved %d of %d -> %s (paste me the first 8 and last 15 lines)" % (ok, len(ids), OUT))
