#!/usr/bin/env python3
"""resolve_ids.py names.txt - find Spotify artist IDs via MusicBrainz url-rels; writes kworb_ids.json + resolve_report.txt"""
import sys,json,time,re,unicodedata,urllib.request,urllib.parse
H={"User-Agent":"PopByNumbers-resolver/1.0 (nate8946@users.noreply.github.com)"}
def norm(s):return re.sub(r'[^a-z0-9]+','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def get(u):
    time.sleep(1.1)
    for _ in range(3):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30))
        except Exception as e:err=e;time.sleep(3)
    raise err
ids=json.load(open('kworb_ids.json'));rep=[]
for n in [l.strip() for l in open(sys.argv[1]) if l.strip()]:
    if (ids.get(n) or [None])[0]:rep.append(f'HAVE {n}');continue
    try:
        r=get('https://musicbrainz.org/ws/2/artist?fmt=json&limit=8&query='+urllib.parse.quote('artist:"%s"'%n))
        c=[a for a in r.get('artists',[]) if norm(a['name'])==norm(n) or any(norm(x.get('name',''))==norm(n) for x in a.get('aliases',[]))]
        c.sort(key=lambda a:-a.get('score',0));found=None
        for a in c[:3]:
            d=get('https://musicbrainz.org/ws/2/artist/%s?fmt=json&inc=url-rels'%a['id'])
            for rel in d.get('relations',[]):
                u=rel.get('url',{}).get('resource','')
                m=re.search(r'open\.spotify\.com/artist/([A-Za-z0-9]{22})',u)
                if m:found=(m.group(1),a['name']+' | '+(a.get('disambiguation') or a.get('country') or ''));break
            if found:break
        if found:ids[n]=[found[0],'musicbrainz: '+found[1]];rep.append(f'OK   {n} -> {found[0]} ({found[1]})')
        else:rep.append(f'NONE {n}')
    except Exception as e:rep.append(f'ERR  {n}: {e}')
json.dump(ids,open('kworb_ids.json','w'),indent=1,ensure_ascii=False)
open('resolve_report.txt','w').write('\n'.join(rep)+'\n');print('\n'.join(rep))
