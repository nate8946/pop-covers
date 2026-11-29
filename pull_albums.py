#!/usr/bin/env python3
"""Pull fresh kworb album-stream tables + iTunes album covers.
Run from ~/PopByNumbers/repo :  python3 pull_albums.py
Needs only the standard library + pillow (already installed).
Writes: albums_data/<slug>.json (every kworb row, untouched), albums/<slug>--<key>.jpg (covers),
        albums_data/_report.txt (artists/albums with no cover, artists with no photo folder).
Safe to re-run: existing files are skipped; use  python3 pull_albums.py refresh  to re-pull the tables."""
import json,os,re,sys,time,unicodedata,urllib.request,urllib.parse,io,datetime
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
ART=json.load(open(os.path.join(HERE,'album_artists.json')))
DD=os.path.join(HERE,'albums_data');AD=os.path.join(HERE,'albums');SRC=os.path.join(HERE,'source_test4')
os.makedirs(DD,exist_ok=True);os.makedirs(AD,exist_ok=True)
REFRESH='refresh' in sys.argv
UA={'User-Agent':'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
def get(u,t=30):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t).read()
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    s=re.sub(r"\(.*?\)|\[.*?\]|[-:].*(edition|version|deluxe|reloaded|remaster).*",'',s)
    return re.sub(r'[^a-z0-9]','',s)
def parse(html):
    rows=[]
    for tr in re.findall(r'<tr.*?</tr>',html,re.S):
        cells=[re.sub(r'\s+',' ',re.sub(r'<.*?>','',c)).strip() for c in re.findall(r'<t[dh].*?</t[dh]>',tr,re.S)]
        if len(cells)<2:continue
        nums=[c for c in cells[1:] if re.fullmatch(r'[\d,]{5,}',c)]
        if not nums:continue
        title=re.sub(r'^\^\s*','',cells[0]).strip()
        rows.append({'title':title,'streams':int(nums[0].replace(',','')),'flag':cells[0].startswith('^')})
    return rows
def cover(artist,title,out):
    q=urllib.parse.quote(f'{artist} {title}')
    try:j=json.loads(get(f'https://itunes.apple.com/search?term={q}&entity=album&limit=8'))
    except Exception as e:return False
    best=None
    for r in j.get('results',[]):
        a=norm(r.get('artistName',''));ac=norm(artist)
        if ac not in a and a not in ac:continue
        t=norm(r.get('collectionName',''))
        if t==norm(title) or t.startswith(norm(title)) or norm(title).startswith(t):best=r;break
    if not best:return False
    u=best['artworkUrl100'].replace('100x100bb','600x600bb')
    try:im=Image.open(io.BytesIO(get(u))).convert('RGB');im.save(out,quality=92);return True
    except Exception:return False
rep=[];today=datetime.date.today().isoformat()
for k,a in enumerate(ART,1):
    nm,id_=a['name'],a['id'];s=slug(nm);fp=os.path.join(DD,s+'.json')
    if REFRESH or not os.path.exists(fp):
        try:
            rows=parse(get(f'https://kworb.net/spotify/artist/{id_}_albums.html').decode('utf8','ignore'))
            json.dump({'artist':nm,'id':id_,'pulled':today,'rows':rows},open(fp,'w'),ensure_ascii=False,indent=0)
            print(f'[{k}/{len(ART)}] {nm}: {len(rows)} rows')
        except Exception as e:
            print(f'[{k}/{len(ART)}] {nm}: FAILED {e}');rep.append(f'TABLE FAILED: {nm}');time.sleep(2);continue
        time.sleep(1.2)
    rows=json.load(open(fp))['rows'];seen=set();n=0
    for r in sorted(rows,key=lambda r:-r['streams']):
        key=slug(norm(r['title']) or r['title'])
        if key in seen:continue
        seen.add(key);n+=1
        if n>14:break
        out=os.path.join(AD,f'{s}--{slug(r["title"])}.jpg')
        if os.path.exists(out):continue
        if not cover(nm,r['title'],out):rep.append(f'NO COVER: {nm} | {r["title"]} | {r["streams"]:,}')
        time.sleep(0.3)
    if not os.path.isdir(os.path.join(SRC,s)):rep.append(f'NO ARTIST PHOTOS: {nm} (folder {s})')
open(os.path.join(DD,'_report.txt'),'w').write('\n'.join(rep))
print('\nDone. Report ->albums_data/_report.txt  (',len(rep),'items )')
