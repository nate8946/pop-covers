#!/usr/bin/env python3
"""Pull raw source pages for sales / Grammys / YouTube boards.
Run from ~/PopByNumbers/repo :  python3 pull_sources.py
Writes sources/<kind>/<name>.(html|wikitext) + sources/_report.txt  (existing files skipped)."""
import os,re,sys,time,json,urllib.request,urllib.parse,urllib.error
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.path.join(HERE,'sources')
UA={'User-Agent':'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36 PopByNumbers-research (personal stats project; nathanh8946@gmail.com)'}
rep=[]
def get(url,timeout=40):
    for k in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=timeout).read().decode('utf8','ignore')
        except urllib.error.HTTPError as e:
            if e.code==429 and k<5:
                w=int(e.headers.get('Retry-After') or 0) or 15*(k+1);print(f'  429, waiting {w}s...');time.sleep(w);continue
            raise
def save(kind,name,text):
    d=os.path.join(OUT,kind);os.makedirs(d,exist_ok=True)
    fn=os.path.join(d,re.sub(r'[^A-Za-z0-9._-]+','_',name)[:120]);open(fn,'w').write(text);return fn
def have(kind,name):
    return os.path.exists(os.path.join(OUT,kind,re.sub(r'[^A-Za-z0-9._-]+','_',name)[:120]))
def log(s):print(s);rep.append(s)
# ---- 1) Wikipedia wikitext via API
ARTISTS="Taylor Swift,Ariana Grande,Billie Eilish,Olivia Rodrigo,Sabrina Carpenter,Dua Lipa,Lady Gaga,Rihanna,Beyoncé,Adele,Katy Perry,Miley Cyrus,Selena Gomez,Demi Lovato,Nicki Minaj,Doja Cat,SZA,Tate McRae,Gracie Abrams,Chappell Roan,Charli XCX,Halsey,Lana Del Rey,Lorde,Camila Cabello,Shakira,Britney Spears,Madonna,Mariah Carey,Jennifer Lopez,Alicia Keys,Kesha,Sia,Ellie Goulding,Zara Larsson,Anitta,Rosalía,Cardi B,Megan Thee Stallion,Kehlani,Summer Walker,Whitney Houston,Janet Jackson,Christina Aguilera,Latto,Little Mix,Fifth Harmony,Destiny's Child,Melanie Martinez,Marina Diamandis,Ne-Yo,Chris Brown,Usher,Harry Styles,One Direction,Bad Bunny,Karol G,Blackpink,Jennie,Lisa (rapper),Rosé (singer),Jisoo".split(',')
def wiki(title):
    u='https://en.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'parse','page':title,'prop':'wikitext','format':'json','redirects':1})
    j=json.loads(get(u))
    if 'parse' not in j:raise Exception(j.get('error',{}).get('info','no page'))
    return j['parse']['wikitext']['*']
for a in ARTISTS:
    for kind,title in (('wiki_awards',f'List of awards and nominations received by {a}'),('wiki_discog',f'{a} albums discography'),('wiki_discog',f'{a} discography')):
        if have(kind,a+'.wikitext'):break
        try:
            save(kind,a+'.wikitext',wiki(title));log(f'OK   {kind}: {title}');break
        except Exception as e:log(f'FAIL {kind}: {title}: {e}')
        time.sleep(2.0)
# ---- 2) kworb YouTube: index + linked /youtube/ pages
try:
    idx=get('https://kworb.net/youtube/');save('kworb_youtube','index.html',idx);log('OK   kworb youtube index')
    links=sorted(set(re.findall(r'href="([^"#?]+\.html)"',idx)))
    for l in links[:80]:
        if have('kworb_youtube',l):continue
        try:
            save('kworb_youtube',l.replace('/','_'),get(urllib.parse.urljoin('https://kworb.net/youtube/',l)));log(f'OK   kworb youtube {l}')
        except Exception as e:log(f'FAIL kworb youtube {l}: {e}')
        time.sleep(1.0)
except Exception as e:log(f'FAIL kworb youtube index: {e}')
# ---- 3) Chartmasters: home + pages that look like sales / first week
try:
    home=get('https://chartmasters.org/');save('chartmasters','home.html',home);log('OK   chartmasters home')
    links=sorted(set(re.findall(r'href="(https://chartmasters\.org/[^"#?]+)"',home)))
    pick=[l for l in links if re.search(r'first-week|week|sales|album|record|top|artist|rank',l,re.I)][:60]
    for l in pick:
        if have('chartmasters',l):continue
        try:
            save('chartmasters',l.replace('https://chartmasters.org/','').strip('/').replace('/','_')+'.html',get(l));log(f'OK   chartmasters {l}')
        except Exception as e:log(f'FAIL chartmasters {l}: {e}')
        time.sleep(1.0)
except Exception as e:log(f'FAIL chartmasters home: {e}')
open(os.path.join(OUT,'_report.txt'),'w').write('\n'.join(rep))
print('Done ->sources/  (paste me the last ~20 lines, especially any FAIL on chartmasters / kworb youtube)')
