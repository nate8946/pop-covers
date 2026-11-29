import json, os, sys, time, urllib.parse, urllib.request, difflib

N = int(sys.argv[sys.argv.index('--n')+1]) if '--n' in sys.argv else 3
OUT = 'latin_new'   # review here, then move good ones into approved/<slug>/

ARTISTS = [
 ('neton-vega','Neton Vega'),('omar-courtz','Omar Courtz'),('ovy-on-the-drums','Ovy On The Drums'),
 ('plan-b','Plan B'),('cris-mj','Cris MJ'),('zion-lennox','Zion & Lennox'),
 ('oscar-maydon','Oscar Maydon'),('blessd','Blessd'),('grupo-firme','Grupo Firme'),
 ('el-alfa','El Alfa'),('jay-wheeler','Jay Wheeler'),('de-la-ghetto','De La Ghetto'),
 ('luis-r-conriquez','Luis R Conriquez'),('kapo','Kapo'),('los-angeles-azules','Los Ángeles Azules'),
 ('jowell-randy','Jowell & Randy'),('dei-v','Dei V'),('joan-sebastian','Joan Sebastian'),
 ('noriel','Noriel'),('cosculluela','Cosculluela'),('calibre-50','Calibre 50'),
 ('alejandro-fernandez','Alejandro Fernández'),('piso-21','Piso 21'),('lyanno','Lyanno'),
 ('los-tigres-del-norte','Los Tigres del Norte'),('gente-de-zona','Gente de Zona'),
 ('alex-rose','Alex Rose'),('morat','Morat'),('vicente-fernandez','Vicente Fernández'),
 ('soda-stereo','Soda Stereo'),('trueno','Trueno'),('natalia-lafourcade','Natalia Lafourcade'),
 ('gerardo-ortiz','Gerardo Ortiz'),('carlos-rivera','Carlos Rivera'),('luis-fonsi','Luis Fonsi'),
 ('marco-antonio-solis','Marco Antonio Solís'),('banda-ms','Banda MS'),('intocable','Intocable'),
 ('pepe-aguilar','Pepe Aguilar'),('tito-el-bambino','Tito El Bambino'),
]

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(r, timeout=20).read()

def norm(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode().lower()
    return ''.join(c for c in s if c.isalnum() or c==' ').strip()

rows = []
for slug, name in ARTISTS:
    d = os.path.join(OUT, slug); os.makedirs(d, exist_ok=True)
    try:
        res = json.loads(get('https://api.deezer.com/search/artist?limit=10&q='+urllib.parse.quote(name)))['data']
    except Exception as e:
        print('FAIL', slug, e); rows.append((slug,name,'search-failed','','')); continue
    scored = sorted(res, key=lambda a: (-difflib.SequenceMatcher(None, norm(a['name']), norm(name)).ratio(), -a.get('nb_fan',0)))
    saved = 0
    for a in scored:
        ratio = difflib.SequenceMatcher(None, norm(a['name']), norm(name)).ratio()
        if ratio < 0.8 or saved >= N: continue
        pic = a.get('picture_xl') or a.get('picture_big')
        if not pic or '/artist//' in pic: continue
        try:
            data = get(pic)
        except Exception as e:
            continue
        saved += 1
        fn = f'{d}/{saved:02d}.jpg'
        open(fn,'wb').write(data)
        rows.append((slug,name,a['name'],a.get('nb_fan',''),fn))
    print(f'{slug:24s} {saved} saved')
    if saved == 0: rows.append((slug,name,'NO MATCH','',''))
    time.sleep(0.4)

with open(OUT+'/report.csv','w') as f:
    f.write('slug,wanted,deezer_name,fans,file\n')
    for r in rows: f.write(','.join('"%s"'%str(x).replace('"','') for x in r)+'\n')
print('\nDone. Review images in', OUT, 'and check', OUT+'/report.csv')
