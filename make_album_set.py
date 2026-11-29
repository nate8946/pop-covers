#!/usr/bin/env python3
"""make_album_set.py - copies the album covers needed for the single-artist album charts into albums_set/
and writes albums_set/manifest.json (label, kworb title, streams, cover file or null).
Run from ~/PopByNumbers/repo :  python3 make_album_set.py"""
import json,os,re,shutil,unicodedata
HERE=os.path.dirname(os.path.abspath(__file__));D=os.path.join(HERE,'albums_data');AL=os.path.join(HERE,'albums');OUT=os.path.join(HERE,'albums_set')
os.makedirs(OUT,exist_ok=True)
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower();return re.sub(r'[^a-z0-9]+','-',s).strip('-')
SEL={
'rihanna':[('Music of the Sun',r'Music Of The Sun'),('A Girl Like Me',r'A Girl Like Me'),('Good Girl Gone Bad',r'Good Girl Gone Bad( \(Deluxe\))?'),('Rated R',r'Rated R'),('Loud',r'Loud'),('Talk That Talk',r'Talk That Talk.*'),('Unapologetic',r'Unapologetic.*'),('ANTI',r'ANTI.*')],
'ariana-grande':[('Yours Truly',r'Yours Truly.*'),('My Everything',r'My Everything.*'),('Dangerous Woman',r'Dangerous Woman.*'),('Sweetener',r'Sweetener'),('thank u, next',r'thank u, next'),('Positions',r'Positions \(Deluxe\)|Positions'),('eternal sunshine',r'eternal sunshine( deluxe: brighter days ahead)?'),('petal',r'petal')],
'madonna':[('Madonna',r'Madonna'),('Like a Virgin',r'Like a Virgin'),('True Blue',r'True Blue.*'),('Like a Prayer',r'Like a Prayer'),('Erotica',r'Erotica.*'),('Bedtime Stories',r'Bedtime Stories'),('Ray of Light',r'Ray of Light'),('Music',r'Music'),('Confessions',r'Confessions on a Dance Floor.*'),('Hard Candy',r'Hard Candy'),('Rebel Heart',r'Rebel Heart.*'),('Madame X',r'Madame X.*')],
'mariah-carey':[('Mariah Carey',r'Mariah Carey'),('Emotions',r'Emotions'),('Music Box',r'Music Box.*'),('Merry Christmas',r'Merry Christmas( \(.*|: 30th.*)?'),('Daydream',r'Daydream.*'),('Butterfly',r'Butterfly.*'),('Rainbow',r'Rainbow.*'),('Glitter',r'Glitter.*'),('Charmbracelet',r'Charmbracelet'),('The Emancipation of Mimi',r'The Emancipation [Oo]f Mimi.*'),('E=MC2',r'E=MC2.*'),('Memoirs of an Imperfect Angel',r'Memoirs of an imperfect Angel'),('Merry Christmas II You',r'Merry Christmas II You'),('Me. I Am Mariah',r'Me\. I Am Mariah.*'),('Caution',r'Caution'),('Here For It All',r'Here For It All'),],
'britney-spears':[('...Baby One More Time',r'\.\.\.Baby One More Time.*'),('Oops!... I Did It Again',r'Oops!\.\.\. I Did It Again.*|Oops!\.\.\.I Did It Again.*'),('In The Zone',r'In The Zone'),('Blackout',r'Blackout'),('Circus',r'Circus \(Deluxe Version\)'),('Femme Fatale',r'Femme Fatale \(Deluxe Version\)'),('Britney Jean',r'Britney Jean.*'),('Glory',r'Glory \(Deluxe\)'),('Britney',r'Britney \(Digital Deluxe Version\)')],
'katy-perry':[('One of the Boys',r'One Of The Boys.*'),('Teenage Dream',r'Teenage Dream.*'),('PRISM',r'PRISM.*'),('Witness',r'Witness.*'),('Smile',r'Smile'),('143',r'143')],
'nicki-minaj':[('Pink Friday',r'Pink Friday \(.*'),('Roman Reloaded',r'Pink Friday \.\.\. Roman Reloaded.*|Pink Friday: Roman Reloaded.*'),('The Pinkprint',r'The Pinkprint.*'),('Queen',r'Queen( \(Deluxe\))?'),('Pink Friday 2',r'Pink Friday 2.*')],
'shakira':[('Pies Descalzos',r'Pies Descalzos'),('Dónde Están los Ladrones',r'Donde Estan Los Ladrones'),('Laundry Service',r'Laundry Service.*|Servicio De Lavander.a'),('Fijación Oral Vol. 1',r'Fijaci.n Oral.*'),('Oral Fixation Vol. 2',r'Oral Fixation, Vol\. 2.*'),('She Wolf',r'She Wolf.*'),('Sale el Sol',r'Sale el Sol'),('El Dorado',r'El Dorado'),('Shakira.',r'Shakira\. \(Expanded Edition\)$'),('Las Mujeres Ya No Lloran',r'Las Mujeres Ya No Lloran')],
'christina-aguilera':[('Christina Aguilera',r'Christina Aguilera.*'),('Mi Reflejo',r'Mi Reflejo'),('Stripped',r'Stripped.*'),('Back to Basics',r'Back To Basics'),('Bionic',r'Bionic.*'),('Lotus',r'Lotus.*'),('Liberation',r'Liberation')],
'janet-jackson':[('Control',r'Control'),('Rhythm Nation 1814',r'Rhythm Nation 1814'),('janet.',r'janet\..*|Janet'),('The Velvet Rope',r'The Velvet Rope.*'),('All for You',r'All For You'),('Damita Jo',r'Damita Jo'),('Discipline',r'Discipline.*'),('Unbreakable',r'Unbreakable')],
'taylor-swift':[('Taylor Swift',r'Taylor Swift'),('Fearless',r"Fearless \(Taylor's Version\)"),('Speak Now',r'Speak Now \(Deluxe Package\)'),('Red',r"Red \(Taylor's Version\)"),('1989',r'1989 \(Deluxe\)'),('reputation',r'reputation'),('Lover',r'Lover'),('folklore',r'folklore: the long pond studio sessions.*'),('evermore',r'evermore \(deluxe version\)'),('Midnights',r'Midnights \(The Til Dawn Edition\)'),('The Tortured Poets Department',r'THE TORTURED POETS DEPARTMENT: THE ANTHOLOGY'),('The Life of a Showgirl',r'The Life of a Showgirl: The Encore')]}

files=set(os.listdir(AL));man=[]
for a,items in SEL.items():
    rows=json.load(open(os.path.join(D,a+'.json')))['rows']
    for i,(lab,rx) in enumerate(items,1):
        c=[r for r in rows if re.fullmatch(rx,r['title'])]
        if not c:man.append({'artist':a,'n':i,'label':lab,'title':None,'streams':None,'file':None});continue
        b=max(c,key=lambda r:r['streams'])
        cands=[slug(b['title']),slug(lab),slug(re.sub(r'\s*[\(\[:].*','',b['title']))]
        cands+=[slug(r['title']) for r in sorted(c,key=lambda r:-r['streams'])]
        f=None
        for n in cands:
            if f'{a}--{n}.jpg' in files:f=f'{a}--{n}.jpg';break
        if not f:  # fuzzy: any cover of this artist whose name starts with the label slug
            L=slug(lab)
            for x in sorted(files):
                if x.startswith(a+'--') and (x[len(a)+2:-4]==L or x[len(a)+2:-4].startswith(L+'-')):f=x;break
        out=None
        if f:
            out=f'{a}--{i:02d}.jpg';shutil.copy(os.path.join(AL,f),os.path.join(OUT,out))
        man.append({'artist':a,'n':i,'label':lab,'title':b['title'],'streams':b['streams'],'file':out,'src':f})
json.dump(man,open(os.path.join(OUT,'manifest.json'),'w'),indent=1,ensure_ascii=False)
miss=[m for m in man if not m['file']]
print(len(man),'albums,',len(miss),'without a cover:')
for m in miss:print('  ',m['artist'],'|',m['label'])
