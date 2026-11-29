#!/usr/bin/env python3
"""Pull fresh kworb song tables (every song, lead + feature flag).
Run from ~/PopByNumbers/repo :  python3 pull_songs.py
Writes songs_data/<slug>.json = {artist,id,pulled,rows:[{title,streams,feat}]}. Existing files skipped; add 'refresh' to re-pull."""
import json,os,re,sys,time,unicodedata,urllib.request,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
ART=json.load(open(os.path.join(HERE,'song_artists.json')))
DD=os.path.join(HERE,'songs_data');os.makedirs(DD,exist_ok=True)
UA={'User-Agent':'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower();return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def parse(h):
    rows=[]
    for tr in re.findall(r'<tr.*?</tr>',h,re.S):
        cells=[re.sub(r'\s+',' ',re.sub(r'<.*?>','',c)).strip() for c in re.findall(r'<t[dh].*?</t[dh]>',tr,re.S)]
        if len(cells)<2:continue
        nums=[c for c in cells[1:] if re.fullmatch(r'[\d,]{5,}',c)]
        if not nums:continue
        t=cells[0];rows.append({'title':t.lstrip('* ').strip(),'streams':int(nums[0].replace(',','')),'feat':t.startswith('*')})
    return rows
for k,a in enumerate(ART,1):
    fp=os.path.join(DD,slug(a['name'])+'.json')
    if os.path.exists(fp) and 'refresh' not in sys.argv:continue
    try:
        r=urllib.request.Request(f"https://kworb.net/spotify/artist/{a['id']}_songs.html",headers=UA)
        rows=parse(urllib.request.urlopen(r,timeout=30).read().decode('utf8','ignore'))
        json.dump({'artist':a['name'],'id':a['id'],'pulled':datetime.date.today().isoformat(),'rows':rows},open(fp,'w'),ensure_ascii=False)
        print(f"[{k}/{len(ART)}] {a['name']}: {len(rows)} songs")
    except Exception as e:print(f"[{k}/{len(ART)}] {a['name']}: FAILED {e}")
    time.sleep(1.2)
print('Done ->songs_data/')
