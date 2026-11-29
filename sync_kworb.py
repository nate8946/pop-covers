import re,sys,json,time,os,html,subprocess,urllib.request
N=next((int(a) for a in sys.argv[1:] if a.isdigit()),800)
H={'User-Agent':'Mozilla/5.0'};OUT='kworb_data';os.makedirs(OUT,exist_ok=True)
def get(u):
    for t in range(3):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode('utf8','replace')
        except Exception as e:err=e;time.sleep(3)
    raise err
num=lambda s:int(s.replace(',','')) if s.strip().replace(',','').lstrip('-').isdigit() else 0
lst=get('https://kworb.net/spotify/listeners.html')
art=re.findall(r'<a href="artist/([A-Za-z0-9]{22})_songs\.html">(.*?)</a>',lst)[:N]
print(len(art),'artists');idx={};fails=[]
for k,(i,name) in enumerate(art,1):
    try:
        p=get(f'https://kworb.net/spotify/artist/{i}_songs.html')
        u=re.search(r'Last updated: (\d{4}/\d\d/\d\d)',p).group(1)
        sm={}
        for lab,key in (('Streams','streams'),('Daily','daily'),('Tracks','tracks')):
            m=re.search(r'<td class="text">'+lab+r'</td>(.*?)</tr>',p,re.S)
            sm[key]=[num(x) for x in re.findall(r'<td[^>]*>([\d,]+)</td>',m.group(1))] if m else []
        body=p[p.index('addpos'):]
        rows=[]
        for tr in re.findall(r'<tr><td class="text"><div>(.*?)</div></td><td>([\d,]+)</td><td>([\d,]+)</td></tr>',body,re.S):
            t=html.unescape(re.sub(r'<.*?>','',tr[0]).strip())
            rows.append([t,num(tr[1]),num(tr[2])])
        json.dump({'id':i,'name':html.unescape(name),'updated':u,'summary':sm,'rows':rows},open(f'{OUT}/{i}.json','w'),ensure_ascii=False)
        idx[i]={'name':html.unescape(name),'updated':u,'songs':len(rows)}
        if k%25==0:print(k,name,u,flush=True)
    except Exception as e:
        fails.append((name,str(e)));print('FAIL',name,e)
    time.sleep(1)
json.dump(idx,open(f'{OUT}/index.json','w'),ensure_ascii=False)
print('done',len(idx),'ok',len(fails),'failed')
if '--push' in sys.argv:
    subprocess.run(['git','add',OUT]);subprocess.run(['git','commit','-m','kworb sync '+time.strftime('%Y-%m-%d')]);subprocess.run(['git','push'])
