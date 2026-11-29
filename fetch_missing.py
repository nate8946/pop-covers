import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

ALBUMS = """
Ed Sheeran|+|ed-sheeran--plus.jpg
Ed Sheeran|x|ed-sheeran--multiply.jpg
Ed Sheeran|÷|ed-sheeran--divide.jpg
Ed Sheeran|No.6 Collaborations Project|ed-sheeran--no-6-collaborations-project.jpg
Ed Sheeran|=|ed-sheeran--equals.jpg
Ed Sheeran|-|ed-sheeran--subtract.jpg
Ed Sheeran|Autumn Variations|ed-sheeran--autumn-variations.jpg
Ed Sheeran|Play|ed-sheeran--play.jpg
Justin Bieber|My World 2.0|justin-bieber--my-world-2-0.jpg
Justin Bieber|Believe|justin-bieber--believe.jpg
Justin Bieber|Journals|justin-bieber--journals.jpg
Justin Bieber|Changes|justin-bieber--changes.jpg
Justin Bieber|Justice|justin-bieber--justice.jpg
Justin Bieber|SWAG|justin-bieber--swag.jpg
Coldplay|Parachutes|coldplay--parachutes.jpg
Coldplay|A Rush of Blood to the Head|coldplay--a-rush-of-blood-to-the-head.jpg
Coldplay|X&Y|coldplay--x-y.jpg
Coldplay|Mylo Xyloto|coldplay--mylo-xyloto.jpg
Coldplay|Ghost Stories|coldplay--ghost-stories.jpg
Coldplay|A Head Full of Dreams|coldplay--a-head-full-of-dreams.jpg
Coldplay|Everyday Life|coldplay--everyday-life.jpg
Coldplay|Music of the Spheres|coldplay--music-of-the-spheres.jpg
Coldplay|Moon Music|coldplay--moon-music.jpg
Eminem|The Slim Shady LP|eminem--the-slim-shady-lp.jpg
Eminem|The Eminem Show|eminem--the-eminem-show.jpg
Eminem|Encore|eminem--encore.jpg
Eminem|Relapse|eminem--relapse.jpg
Eminem|Revival|eminem--revival.jpg
Eminem|Music to Be Murdered By|eminem--music-to-be-murdered-by.jpg
Eminem|The Death of Slim Shady (Coup de Grâce)|eminem--the-death-of-slim-shady-coup-de-grace.jpg
Kanye West|The College Dropout|kanye-west--the-college-dropout.jpg
Kanye West|Late Registration|kanye-west--late-registration.jpg
Kanye West|Graduation|kanye-west--graduation.jpg
Kanye West|808s & Heartbreak|kanye-west--808s-heartbreak.jpg
Kanye West|Yeezus|kanye-west--yeezus.jpg
Kanye West|The Life of Pablo|kanye-west--the-life-of-pablo.jpg
Kanye West|ye|kanye-west--ye.jpg
Kanye West|Donda|kanye-west--donda.jpg
Harry Styles|Harry Styles|harry-styles--harry-styles.jpg
Harry Styles|Harry's House|harry-styles--harry-s-house.jpg
Bruno Mars|Doo-Wops & Hooligans|bruno-mars--doo-wops-hooligans.jpg
Bruno Mars|Unorthodox Jukebox|bruno-mars--unorthodox-jukebox.jpg
Bruno Mars|An Evening with Silk Sonic|bruno-mars--an-evening-with-silk-sonic.jpg
Travis Scott|Rodeo|travis-scott--rodeo.jpg
Travis Scott|UTOPIA|travis-scott--utopia.jpg
One Direction|Up All Night|one-direction--up-all-night.jpg
One Direction|Midnight Memories|one-direction--midnight-memories.jpg
One Direction|FOUR|one-direction--four.jpg
One Direction|Made in the A.M.|one-direction--made-in-the-a-m.jpg
Arctic Monkeys|Whatever People Say I Am, That's What I'm Not|arctic-monkeys--whatever-people-say-i-am-that-s-what-i-m-not.jpg
Arctic Monkeys|Favourite Worst Nightmare|arctic-monkeys--favourite-worst-nightmare.jpg
Arctic Monkeys|Humbug|arctic-monkeys--humbug.jpg
Arctic Monkeys|Suck It and See|arctic-monkeys--suck-it-and-see.jpg
Arctic Monkeys|Tranquility Base Hotel & Casino|arctic-monkeys--tranquility-base-hotel-casino.jpg
Arctic Monkeys|The Car|arctic-monkeys--the-car.jpg
Imagine Dragons|Smoke + Mirrors|imagine-dragons--smoke-mirrors.jpg
Imagine Dragons|Evolve|imagine-dragons--evolve.jpg
Imagine Dragons|Origins|imagine-dragons--origins.jpg
Imagine Dragons|Mercury - Acts 1 & 2|imagine-dragons--mercury-acts-1-2.jpg
Imagine Dragons|LOOM|imagine-dragons--loom.jpg
Shawn Mendes|Handwritten|shawn-mendes--handwritten.jpg
Shawn Mendes|Shawn Mendes|shawn-mendes--shawn-mendes.jpg
Shawn Mendes|Wonder|shawn-mendes--wonder.jpg
Shawn Mendes|Shawn|shawn-mendes--shawn.jpg
Linkin Park|Meteora|linkin-park--meteora.jpg
Linkin Park|Minutes to Midnight|linkin-park--minutes-to-midnight.jpg
Linkin Park|From Zero|linkin-park--from-zero.jpg
Mac Miller|Blue Slide Park|mac-miller--blue-slide-park.jpg
Mac Miller|Watching Movies with the Sound Off|mac-miller--watching-movies-with-the-sound-off.jpg
Mac Miller|GO:OD AM|mac-miller--go-od-am.jpg
Mac Miller|The Divine Feminine|mac-miller--the-divine-feminine.jpg
Mac Miller|Balloonerism|mac-miller--balloonerism.jpg
5 Seconds of Summer|5 Seconds of Summer|5-seconds-of-summer--5-seconds-of-summer.jpg
5 Seconds of Summer|Sounds Good Feels Good|5-seconds-of-summer--sounds-good-feels-good.jpg
5 Seconds of Summer|CALM|5-seconds-of-summer--calm.jpg
5 Seconds of Summer|5SOS5|5-seconds-of-summer--5sos5.jpg
Zayn|Icarus Falls|zayn--icarus-falls.jpg
Zayn|Nobody Is Listening|zayn--nobody-is-listening.jpg
Zayn|Room Under the Stairs|zayn--room-under-the-stairs.jpg
Niall Horan|Heartbreak Weather|niall-horan--heartbreak-weather.jpg
Niall Horan|The Show|niall-horan--the-show.jpg
Tame Impala|Innerspeaker|tame-impala--innerspeaker.jpg
Tame Impala|Deadbeat|tame-impala--deadbeat.jpg
Troye Sivan|Blue Neighbourhood|troye-sivan--blue-neighbourhood.jpg
Troye Sivan|Bloom|troye-sivan--bloom.jpg
Troye Sivan|Something to Give Each Other|troye-sivan--something-to-give-each-other.jpg
Conan Gray|Kid Krow|conan-gray--kid-krow.jpg
Conan Gray|Found Heaven|conan-gray--found-heaven.jpg
Conan Gray|Wishbone|conan-gray--wishbone.jpg
Justin Timberlake|Justified|justin-timberlake--justified.jpg
Justin Timberlake|The 20/20 Experience|justin-timberlake--the-20-20-experience.jpg
Justin Timberlake|Man of the Woods|justin-timberlake--man-of-the-woods.jpg
Charlie Puth|Nine Track Mind|charlie-puth--nine-track-mind.jpg
Charlie Puth|CHARLIE|charlie-puth--charlie.jpg
Joji|BALLADS 1|joji--ballads-1.jpg
Joji|Nectar|joji--nectar.jpg
Khalid|Sincere|khalid--sincere.jpg
The Killers|Sam's Town|the-killers--sam-s-town.jpg
Panic! At The Disco|Pray for the Wicked|panic-at-the-disco--pray-for-the-wicked.jpg
Panic! At The Disco|Death of a Bachelor|panic-at-the-disco--death-of-a-bachelor.jpg
""".strip().splitlines()

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "albums")
DRY = "--dry-run" in sys.argv

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    return re.sub(r"[^a-z0-9+=x÷-]+", " ", s).strip()

def search(term, limit=50):
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": term, "entity": "album", "limit": limit, "country": "US"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return json.load(r).get("results", [])
        except Exception:
            time.sleep(3 * (attempt + 1))
    return []

def pick(artist, album, results):
    a, t = norm(artist), norm(album)
    mine = [r for r in results if a in norm(r.get("artistName", ""))]
    exact = [r for r in mine if norm(r.get("collectionName", "")) == t]
    starts = [r for r in mine if norm(r.get("collectionName", "")).startswith(t)]
    for group in (exact, starts):
        if group:
            return sorted(group, key=lambda r: len(r.get("collectionName", "")))[0]
    return None

def main():
    os.makedirs(OUT, exist_ok=True)
    got, skipped, missed = 0, 0, []
    for line in ALBUMS:
        artist, album, fname = line.split("|")
        path = os.path.join(OUT, fname)
        if os.path.exists(path):
            skipped += 1; continue
        symbol = not re.search(r"[A-Za-z0-9]", album)
        res = search(artist if symbol else f"{artist} {album}", 200 if symbol else 50)
        if symbol:
            hit = next((r for r in res if r.get("collectionName", "").split(" (")[0].strip() == album
                        and "sheeran" in r.get("artistName", "").lower()), None)
        else:
            hit = pick(artist, album, res)
        if not hit:
            missed.append(f"{artist} - {album}"); print(f"  MISS  {artist} - {album}"); continue
        art = hit["artworkUrl100"].replace("100x100bb", "1000x1000bb")
        print(f"  OK    {fname:<60} <- {hit['collectionName']}")
        if not DRY:
            urllib.request.urlretrieve(art, path)
        got += 1
        time.sleep(0.4)
    print(f"\nDownloaded {got}, already had {skipped}, missed {len(missed)}")
    if missed:
        print("Grab these by hand:"); [print("  -", m) for m in missed]
    if got and not DRY:
        print("\nNext:  git add albums && git commit -m 'Add missing covers' && git push")

if __name__ == "__main__":
    main()
