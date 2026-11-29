#!/usr/bin/env python3
"""Pull each artist's own ChartMasters '<artist>-albums-and-songs-sales' page (per-album sales, first-week etc).
Run from ~/PopByNumbers/repo :  python3 pull_chartmasters.py
Writes sources/chartmasters_artists/<slug>.html + sources/chartmasters_artists/_report.txt.
Existing files are skipped, so you can stop (Ctrl-C) and restart."""
import os,re,sys,time,glob,urllib.request,urllib.error
VERSION='cm-v1';print('pull_chartmasters.py',VERSION)
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.path.join(HERE,'sources','chartmasters_artists');os.makedirs(OUT,exist_ok=True)
UA={'User-Agent':'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
def get(url):
    for k in range(5):
        try:return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40).read().decode('utf8','ignore')
        except urllib.error.HTTPError as e:
            if e.code in (429,503) and k<4:
                w=max(int(e.headers.get('Retry-After') or 0),30*(k+1));print(f'  {e.code}, waiting {w}s...',flush=True);time.sleep(w);continue
            raise
# 1) every artist page already linked from the pages we downloaded
slugs=set()
for f in glob.glob(os.path.join(HERE,'sources','chartmasters','*.html')):
    slugs|=set(re.findall(r'chartmasters\.org/([a-z0-9-]+)-albums-and-songs-sales/',open(f,errors='ignore').read()))
# 2) our own artist list (guessed slugs; a 404 just means ChartMasters has no page under that name)
OURS="taylor-swift ariana-grande billie-eilish olivia-rodrigo sabrina-carpenter dua-lipa lady-gaga rihanna beyonce adele katy-perry miley-cyrus selena-gomez demi-lovato nicki-minaj doja-cat sza tate-mcrae gracie-abrams chappell-roan charli-xcx halsey lana-del-rey lorde camila-cabello shakira britney-spears madonna mariah-carey jennifer-lopez alicia-keys kesha sia ellie-goulding zara-larsson anitta rosalia cardi-b megan-thee-stallion kehlani summer-walker whitney-houston janet-jackson christina-aguilera latto little-mix fifth-harmony destinys-child melanie-martinez ne-yo chris-brown usher harry-styles one-direction bad-bunny karol-g blackpink jennie lisa rose jisoo celine-dion aretha-franklin barbra-streisand cher diana-ross donna-summer tina-turner amy-winehouse michael-jackson bruno-mars bts newjeans seventeen stray-kids twice aespa ive le-sserafim jhene-aiko doechii madison-beer phoebe-bridgers rita-ora tini maria-becerra natti-natasha becky-g gwen-stefani avril-lavigne jessie-j laufey h-e-r mitski kali-uchis raye alessia-cara anne-marie shania-twain pink sade alanis-morissette drake the-weeknd ed-sheeran justin-bieber post-malone eminem".split()
slugs|=set(OURS)
rep=[];ok=miss=0
todo=sorted(slugs);print(len(todo),'pages to try')
for i,s in enumerate(todo,1):
    fn=os.path.join(OUT,s+'.html')
    if os.path.exists(fn):continue
    url=f'https://chartmasters.org/{s}-albums-and-songs-sales/'
    try:
        t=get(url)
        if len(t)<20000:raise Exception('page too small')
        open(fn,'w').write(t);ok+=1;m=f'OK   [{i}/{len(todo)}] {s}  {len(t)//1000}KB'
    except urllib.error.HTTPError as e:miss+=1;m=f'MISS [{i}/{len(todo)}] {s}  HTTP {e.code}'
    except Exception as e:miss+=1;m=f'FAIL [{i}/{len(todo)}] {s}  {e}'
    print(m,flush=True);rep.append(m);time.sleep(4)
open(os.path.join(OUT,'_report.txt'),'w').write('\n'.join(rep))
print(f'Done. saved {ok}, missing {miss} ->sources/chartmasters_artists/   (paste me the last ~15 lines)')
