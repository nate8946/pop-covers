import json,os,time,zipfile,urllib.request,urllib.parse,urllib.error
UA='PopByNumbersBot/1.0 (https://twitter.com/PopByNumbers; personal stats project) python-urllib'
def get(u,tries=6):
    w=10
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=40).read().decode('utf8','replace')
        except urllib.error.HTTPError as e:
            if e.code in (429,503):
                ra=e.headers.get('Retry-After')
                s=int(ra) if ra and ra.isdigit() else w
                print('   rate limited, waiting',s,'s');time.sleep(s);w=min(w*2,120)
            else:raise
    raise Exception('gave up after retries')
def wd(n):
    s=json.loads(get('https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=6&search='+urllib.parse.quote(n)))
    ids=[e['id'] for e in s.get('search',[])]
    if not ids:return None,None
    time.sleep(3)
    c=json.loads(get('https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=claims|descriptions&languages=en&ids='+'|'.join(ids)))
    for i in ids:
        en=c['entities'][i];cl=en.get('claims',{}).get('P1902')
        if cl:return cl[0]['mainsnak']['datavalue']['value'],n+' - '+en.get('descriptions',{}).get('en',{}).get('value','')
    return None,None
names=[n.strip() for n in open('kpop_names.txt') if n.strip()]
cache=json.load(open('kworb_ids.json')) if os.path.exists('kworb_ids.json') else {}
os.makedirs('kworb_kpop',exist_ok=True)
for n in names:
    fn='kworb_kpop/'+n.replace(' ','_').replace('/','_')+'.html'
    if os.path.exists(fn):print(n,'already done');continue
    try:
        if n not in cache:
            i,d=wd(n);cache[n]=[i,d];json.dump(cache,open('kworb_ids.json','w'),indent=1);time.sleep(4)
        i,d=cache[n]
        if not i:print(n,'NOT FOUND on Wikidata');continue
        page=get('https://kworb.net/spotify/artist/'+i+'_songs.html')
        open(fn,'w',encoding='utf8').write(page);print(n,i,d);time.sleep(4)
    except Exception as e:
        print(n,'ERROR',e)
z=zipfile.ZipFile('kworb_kpop.zip','w',zipfile.ZIP_DEFLATED)
for f in os.listdir('kworb_kpop'):z.write('kworb_kpop/'+f,f)
if os.path.exists('kworb_ids.json'):z.write('kworb_ids.json')
z.close();print('done: kworb_kpop.zip')
