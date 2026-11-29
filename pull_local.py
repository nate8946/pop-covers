import json, os, sys, time, urllib.parse, urllib.request, difflib, unicodedata

N = int(sys.argv[sys.argv.index('--n')+1]) if '--n' in sys.argv else 3
OUT = 'local_new'

ARTISTS = [
 # Indonesia
 ('tulus','Tulus'),('raisa','Raisa'),('isyana-sarasvati','Isyana Sarasvati'),('pamungkas','Pamungkas'),
 ('hindia','Hindia'),('nadin-amizah','Nadin Amizah'),('juicy-luicy','Juicy Luicy'),('mahalini','Mahalini'),
 ('tiara-andini','Tiara Andini'),('lyodra','Lyodra'),('rizky-febian','Rizky Febian'),('afgan','Afgan'),
 ('sheila-on-7','Sheila On 7'),('dewa-19','Dewa 19'),('rich-brian','Rich Brian'),('niki','NIKI'),
 # India
 ('arijit-singh','Arijit Singh'),('a-r-rahman','A.R. Rahman'),('pritam','Pritam'),('diljit-dosanjh','Diljit Dosanjh'),
 ('ap-dhillon','AP Dhillon'),('karan-aujla','Karan Aujla'),('shreya-ghoshal','Shreya Ghoshal'),
 ('anirudh-ravichander','Anirudh Ravichander'),('badshah','Badshah'),('jubin-nautiyal','Jubin Nautiyal'),
 ('sidhu-moose-wala','Sidhu Moose Wala'),('neha-kakkar','Neha Kakkar'),('atif-aslam','Atif Aslam'),
 # Philippines
 ('sb19','SB19'),('bini','BINI'),('moira-dela-torre','Moira Dela Torre'),('ben-and-ben','Ben&Ben'),
 ('arthur-nery','Arthur Nery'),('zack-tabudlo','Zack Tabudlo'),('cup-of-joe','Cup of Joe'),('adie','Adie'),
 # Thailand
 ('bambam','BamBam'),('billkin','Billkin'),('three-man-down','Three Man Down'),('bodyslam','Bodyslam'),
 ('nont-tanont','Nont Tanont'),('jeff-satur','Jeff Satur'),
 # Brazil
 ('marilia-mendonca','Marília Mendonça'),('henrique-juliano','Henrique & Juliano'),('gusttavo-lima','Gusttavo Lima'),
 ('jorge-mateus','Jorge & Mateus'),('pabllo-vittar','Pabllo Vittar'),('ludmilla','Ludmilla'),
 ('simone-mendes','Simone Mendes'),('ana-castela','Ana Castela'),('matue','Matuê'),('veigh','Veigh'),
]

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(r, timeout=20).read()

def norm(s):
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
        try: data = get(pic)
        except Exception: continue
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
