#!/usr/bin/env python3
# Pulls up to 3 Wikipedia lead-image candidates per artist into ~/pbn_photos/<slug>/
# Nothing is written to the repo. Review the folders, then move the keepers to approved/<slug>/
import os,re,sys,json,time,unicodedata,urllib.parse,urllib.request,urllib.error
NAMES="""MØ|Daya|Cher Lloyd|Natalie La Rose|Alexandra Stan|INNA|Cascada|Owl City|Taio Cruz|Jay Sean|Iyaz|Sean Kingston|Em Beihold|NAYEON|Lali|Belinda|Danna|Kenia OS|Sofía Reyes|Greeicy|Nathy Peluso|Paloma Mami|Kany García|Mon Laferte|Julieta Venegas|Rebecca Black|ADÉLA|Perrie|Leigh-Anne|Griff|Maisie Peters|Holly Humberstone|Rachel Chinouriri|FLETCHER|King Princess|Orla Gartland|Chloe Qisha|Madison Rose|Mimi Webb|GAYLE|Isabel LaRosa|Hannah Diamond|Magdalena Bay|Allie X|Ethel Cain|Ashnikko|Bree Runway|Amaarae|Chlöe|Halle|Destin Conrad|Malcolm Todd|ARTMS|Loossemble|Billlie|izna|RESCENE|UNIS|SAY MY NAME|BADVILLAIN|YOUNG POSSE|H1-KEY|LIGHTSUM|PURPLE KISS|QWER|Chuu|Yves|SOMI|xikers|ELENA ROSE|Yeri Mua|Villano Antillano|Princesa Alba|Katteyes|Yami Safdie|Joaquina|LATIN MAFIA|Chuwi|Humbe|Lit Killah|Álvaro Díaz|Young Cister|SANTOS BRAVOS""".split("|")
HINT={"NAYEON":"Nayeon Twice","Danna":"Danna Paola","Halle":"Halle Bailey","Yves":"Yves singer Loona","Chuu":"Chuu Loona","SOMI":"Jeon Somi","Griff":"Griff singer","Daya":"Daya singer","INNA":"Inna singer","Perrie":"Perrie Edwards","Belinda":"Belinda Peregrín","Lali":"Lali Espósito","Madison Rose":"Madison Rose singer","Humbe":"Humbe singer","Kenia OS":"Kenia Os","SAY MY NAME":"Say My Name girl group","UNIS":"Unis girl group","izna":"Izna girl group","Yeri Mua":"Yeri Mua singer","Katteyes":"Katteyes singer","Joaquina":"Joaquina singer","Chuwi":"Chuwi singer","LATIN MAFIA":"Latin Mafia","Young Cister":"Young Cister rapper","Isabel LaRosa":"Isabel LaRosa singer"}
def slug(n):
    n=unicodedata.normalize("NFD",n.lower());n="".join(c for c in n if unicodedata.category(c)!="Mn").replace("\u00f8","o").replace("'","")
    return re.sub(r"[^a-z0-9]+","-",n).strip("-")
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15"}
def get(url,binary=False):
    err=None
    for i in range(6):
        try:
            time.sleep(0.6)
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40) as r:
                d=r.read();return d if binary else json.loads(d)
        except urllib.error.HTTPError as e:
            err=e;w=10*(i+1) if e.code==429 else 3
            print("  HTTP",e.code,"waiting",w,"s",flush=True);time.sleep(w)
        except Exception as e:
            err=e;time.sleep(3)
    raise err
OUT=os.path.expanduser("~/pbn_photos");os.makedirs(OUT,exist_ok=True)
rep=open(os.path.join(OUT,"report83.csv"),"a")
only=sys.argv[1:]
for n in NAMES:
    if only and n not in only:continue
    s=slug(n);d=os.path.join(OUT,s)
    if os.path.isdir(d) and os.listdir(d):print("skip (already have)",n);continue
    try:res=get("https://api.deezer.com/search/artist?"+urllib.parse.urlencode({"q":n,"limit":5})).get("data",[])
    except Exception as e:print("ERR",n,e);continue
    res=[r for r in res if r.get("picture_xl") and "/artist//" not in r["picture_xl"] and not r["picture_xl"].endswith("/1000x1000-000000-80-0-0.jpg") or r.get("picture_xl")]
    ex=[r for r in res if slug(r["name"])==s];ot=[r for r in res if r not in ex]
    pick=(ex+ot)[:2];got=0
    for r in pick:
        try:data=get(r["picture_xl"],True)
        except Exception as e:print("ERR dl",n,e);continue
        os.makedirs(d,exist_ok=True);got+=1
        open(os.path.join(d,f"{got}.jpg"),"wb").write(data)
        rep.write(f'"{n}",{got},"{r["name"]}","{"EXACT" if r in ex else "APPROX-CHECK"}",{r.get("nb_fan",0)},"{r["picture_xl"]}"\n');rep.flush()
    print(("OK  " if got else "NONE"),n,got,("exact" if ex else "approx") if got else "",flush=True)
print("done ->",OUT,"(report83.csv shows the Deezer name matched and whether it was exact)")
