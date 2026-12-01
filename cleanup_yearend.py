#!/usr/bin/env python3
"""Clean up the year-end Deezer photo run. Run from the repo folder:
  python3 cleanup_yearend.py
Moves into _to_delete/yearend/ (nothing is deleted):
  - photos of the wrong artist (checked by eye, plus Deezer near-matches that were another act)
  - Deezer's blank placeholder images (32,022 or 16,802 bytes) for names in wanted_yearend.txt
Then writes wanted_yearend_retry.txt: every name now without a photo, to try from another source."""
import os, re, shutil, unicodedata
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
WRONG = ["98 Degrees", "Chill", "Charlie Rich", "Jive Bunny and the Mastermixers", "C.J. & Company", "Lord David Dundas", "The Blackout All-Stars", "Rythm Syndicate", "A'me Lorain", "Blue Ridge Rangers", "The D.E.Y.", "Raiders", "Snow", "Kyla", "Edmee", "Lea", "Ali", "Vita", "Do", "Dream", "Silk", "Divine", "Amil", "Nicole", "Changing Faces", "Domino", "Ahmad", "Dino", "Calloway", "Regina", "Rockwell", "Hot", "Silver", "Fancy", "Climax", "Ocean", "Huntrix", "DJ Frank E", "Sabi", "Nitti", "Chad Brock", "Sons of the Desert", "Pras Michel", "Eric Williams", "JD", "Hammer", "Wendy Fraser", "Dream Academy", "Christie"]
PLACEHOLDER_SIZES = {32022, 16802}
names = [l.strip() for l in open("wanted_yearend.txt", encoding="utf-8") if l.strip() and not l.startswith("#")]
out = "_to_delete/yearend"; os.makedirs(out, exist_ok=True)
moved_wrong = moved_blank = 0; retry = []
for n in names:
    f = f"deezer_photos/{slug(n)}.jpg"
    if not os.path.exists(f):
        retry.append(n); continue
    if n in WRONG:
        shutil.move(f, f"{out}/{slug(n)}.jpg"); moved_wrong += 1; retry.append(n)
    elif os.path.getsize(f) in PLACEHOLDER_SIZES:
        shutil.move(f, f"{out}/{slug(n)}.jpg"); moved_blank += 1; retry.append(n)
open("wanted_yearend_retry.txt", "w", encoding="utf-8").write("\n".join(retry) + "\n")
print(f"Moved {moved_wrong} wrong-artist photos and {moved_blank} blank placeholders to {out}/")
print(f"{len(retry)} names still need a photo -> wanted_yearend_retry.txt")
