"""Build a portable folder. Pass an approved public base URL only at deployment."""
import csv,sys,json,base64,shutil,zipfile,hashlib,re
from pathlib import Path
from html import escape as esc
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import bvh
import body_web
from trial import PARENT,END,HEEL
from sources import SOURCES
from find import MOVES,NOTES,get_motion,ALIASES,IGNORE

import os
out=Path(os.environ.get('MOTION_OUTPUT',root/'site'))
clips=root/'clips'
for part in ['files','studied','packs']:
    (out/part).mkdir(exist_ok=True,parents=True)
base=sys.argv[1].rstrip('/')+'/' if len(sys.argv)>1 else ''
moves={}
for key,row in MOVES.items():
    if row['quality']=='rough':
        continue
    move=get_motion(key)
    move.update(path=f'files/{key}.bvh',credit_path=f'files/{key}.credits.txt',
                page=key+'.html',metadata=key+'.json')
    move['similar']=['files/'+Path(f).name for f in move['similar']]
    move.pop('notes')
    note=NOTES.get(key.split('_')[0],{})
    if 'pad' in note:
        move['pad']=dict(note['pad'],file='files/'+Path(note['pad']['file']).name)
    moves[key]=move
groups=list(dict.fromkeys(k.split('_')[0] for k in moves))
names=list(PARENT)+list(END)+['LeftHeel','RightHeel']
def packed(group):
    note=NOTES.get(group,{})
    ids=note.get('files',[group])
    tracks=[]
    for key in ids:
        m=bvh.read((clips/(key+'.bvh')).open(encoding='utf-8'))
        tracks.append(body_web.track(m))
    count=min(map(len,tracks))
    pad=np.loadtxt(root/note['pad']['file'],delimiter=',',skiprows=1)[:,1:] if 'pad' in note else None
    if group=='cross':
        note={'poster':int(m.position['RightHand'][:,2].argmax())}
    # Signed 16 bit numbers, little endian: place and turns, no runtime BVH parser.
    for small in [True,False]:
        ix=np.rint(np.linspace(0,count-1,min(count,36))).astype(int) if small else np.arange(count)
        hit=note.get('timeline',{}).get('hit',note.get('poster',int(count*.45)))
        if small:
            index=int(np.argmin(abs(ix-hit)))
            ix[index]=hit
            hit=index
        obj=dict(n=len(ix),people=len(ids),rate=1/m.dt,tip=names.index(note.get('tip','RightHand')),hit=hit,
                 pad=base64.b64encode(np.rint(pad[ix]*1000).astype('<i2').tobytes()).decode() if pad is not None else False,
                 data=base64.b64encode(body_web.packed(tracks,ix)).decode())
        key=group+('-small' if small else '')
        (out/'studied'/(key+'.js')).write_text('loadPose('+json.dumps(key)+','+json.dumps(obj,separators=(',',':'))+');',encoding='utf-8')
    files=[k+s for k in ids for s in ('.bvh','.credits.txt')]
    if 'pad' in note:files.append(Path(note['pad']['file']).name)
    for f in files:shutil.copyfile(clips/f,out/'files'/f)
    if len(ids)==2 or 'pad' in note:
        with zipfile.ZipFile(out/'packs'/(group+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
            for f in files:z.write(clips/f,f)
    return files

HIDE_GUIDE='<meta name="robots" content="noindex,nofollow">' if os.environ.get('MOTION_DRAFT') else ''
if __name__=='__main__':
    files=[]
    for g in groups:files.extend(packed(g))
    with zipfile.ZipFile(out/'packs/all.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(clips/f,f)
    starter=(root/'starter.txt').read_text(encoding='utf-8').split()
    if len(set(starter))!=30 or len(starter)!=30:
        raise ValueError('Choose exactly 30 different starter clips')
    (out/'guide.html').write_text((root/'web/guide.html').read_text(encoding='utf-8').replace('WHICH',(root/'web/which.html').read_text(encoding='utf-8')).replace('<title>',HIDE_GUIDE+'<title>',1).replace('\n'+re.search(r'<div class="poses">.*?</div>',(root/'web/guide.html').read_text(encoding='utf-8'))[0],''),encoding='utf-8')
    with zipfile.ZipFile(out/'packs/starter.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'guide.html','guide.html')
        for key in starter:
            if moves[key]['partner'] and moves[key]['partner'] not in starter:
                raise ValueError('Missing starter partner for '+key)
            for ext in ('.bvh','.credits.txt'):
                z.write(clips/(key+ext),key+ext)
    print(len(groups),'moves,',len(moves),'clips')


def meta(k):
    m=moves[k]
    return {'@context':'https://schema.org','@type':'Dataset','@id':base+k+'.html#clip',
            'name':m['name'],'description':m['descriptions'][0],'keywords':m['keywords'],
            'license':'https://creativecommons.org/'+('publicdomain/zero/1.0/' if m['license']=='CC0' else 'licenses/by/'+m['license'][-3:]+'/'),
            'creditText':m['credit'],'distribution':{'@type':'DataDownload','contentUrl':base+'files/'+k+'.bvh','encodingFormat':'application/octet-stream'}}


# Hugging Face shows a file in the browser unless it is asked for as a download.
GET='?download=true' if os.environ.get('MOTION_PACKS','').startswith('http') else ''
CATALOG='<h2>Data files</h2><p>These are for programs and researchers, and open as raw text.</p><ul class="plain">'+('<li><a href="full-catalog.csv" download>Full catalog, CSV</a>: every clip with its name, facts, license and credit. Also as <a href="full-catalog.json" download>JSON</a>.</li>' if os.environ.get('MOTION_FULL') else '')+'<li><a href="catalog.json" download>Studied clips, JSON</a>: 218 clips with descriptions and timings.</li><li><a href="croissant.json" download>Croissant file</a>: describes the dataset to machine learning tools.</li><li><a href="llms.txt">Text index</a>: a plain list of pages for AI assistants.</li></ul>'
FOOTLINKS=''.join(f'<a href="{h}">{t}</a>' for h,t in ([('about.html','About'),('guide.html','Import guide'),('all-moves.html','All moves'),('convert.html','Convert C3D'),('downloads.html','Downloads'),('credits.html','Credits and licenses'),('ai.html','AI agents and developers'),('https://github.com/JakeWV/motion','GitHub')] if os.environ.get('MOTION_FULL') else [('guide.html','Import guide'),('convert.html','Convert C3D'),('ai.html','AI agents and developers'),('https://github.com/JakeWV/motion','GitHub')]))
DOWNLOADS='downloads.html' if os.environ.get('MOTION_FULL') else 'packs/all.zip'


# A draft asks search engines to stay away and says that its downloads are not connected.
DRAFT=bool(os.environ.get('MOTION_DRAFT'))
HIDE='<meta name="robots" content="noindex,nofollow">' if DRAFT else ''
BANNER='<aside class="draft" aria-label="Draft">Draft for review. The download buttons are not connected yet.</aside>' if DRAFT else ''


def fit(text,most):
    """Shorten at a sentence or a word, so that a search result does not cut it off."""
    if len(text)<=most:
        return text
    whole=text[:most+1].rsplit('. ',1)[0]
    if len(whole)>=most*.6:
        return whole.rstrip('.')+'.'
    return text[:most].rsplit(' ',1)[0].rstrip(' ,.:;')+'…'


def page(key,title,html,schema,about='',heading='',picture=''):
    text=about or 'Free motion capture and animation on one skeleton, as BVH, FBX, GLB and VRMA. Free for commercial use with credit.'
    text=fit(text,158)
    full=heading or title+' · Project Motion'
    if len(full)>65:
        full=title+' · Project Motion'
    if len(full)>65:
        full=title
    head=f'<meta name="description" content="{esc(text)}"><meta property="og:type" content="website"><meta property="og:site_name" content="Project Motion"><meta property="og:title" content="{esc(full)}"><meta property="og:description" content="{esc(text)}">{share(picture,title)}'
    if base:
        address=base+('' if key=='index' else key+'.html')
        head+=f'<link rel="canonical" href="{address}"><meta property="og:url" content="{address}">'
    (out/(key+'.html')).write_text((f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(full)}</title>{HIDE}{head}
<noscript><style>.stage,.cards canvas,.search,#copy,[data-copy],.saved,#sort,#chips,#more,.study button,.study input,#drop,#sample{{display:none!important}}</style></noscript><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 -4 40 40'%3E%3Cpath d='M3 26L15 6M14 26L26 6M25 26L37 6' stroke='%23da5229' stroke-width='6'/%3E%3C/svg%3E"><link rel="stylesheet" href="{LOOK}"><script type="application/ld+json">{json.dumps(schema)}</script>
<link rel="preload" href="body.json?v={version('body.npz')}" as="fetch" crossorigin><script defer src="{PLAY}"></script></head><body><a class="skip" href="#content">Skip to content</a>{BANNER}
{top(key)}
<main id="content" tabindex="-1">{html}</main>
<footer{FOOT}><h2>Project Motion</h2><p>A free library of human motion on one skeleton, for games, films and research. Made by Jake Vallens with AI agents, from recordings that labs and artists chose to share. Keep each move’s credit.</p>
<nav aria-label="More">FOOTLINKS</nav></footer></body></html>''').replace('FOOTLINKS',FOOTLINKS).replace('CATALOG',CATALOG),encoding='utf-8')


def player(group,hero=False):
    n=NOTES.get(group,{})
    tools=[('slow','0.5×'),('turn','Orbit'),('grid','Grid'),('trail','Trail')]
    if len(n.get('files',[]))==2 or group in ('result','big'):tools.append(('people','Both'))
    buttons=''.join(f'<button data-tool="{k}" aria-label="{v}" aria-pressed="{str(k in ("turn","grid")).lower()}">{v}</button>' for k,v in tools)
    label='<a class="feature" href="pair-07_a.html"><small>FEATURED PAIR</small>High kick &amp; block ↗</a>' if hero else ''
    return icons(f'''<section class="stage" aria-label="Preview">{label}<canvas data-key="{group}" aria-label="3D preview. Drag or use the left and right arrow keys to rotate" tabindex="0"></canvas>
<div class="controls"><button class="play" data-tool="play" aria-label="Pause">ICON:pause</button><button data-tool="back" aria-label="Previous frame">‹</button><button data-tool="next" aria-label="Next frame">›</button>
<input type="range" aria-label="Frame" min="0" max="1" value="0"><output class="time">0.00 s</output>{buttons}</div></section>''')


def build_convert():
    """The C3D page. It runs c3d2bvh.py itself in the visitor's browser."""
    engine=root/'web/engine'
    wheel=next(engine.glob('numpy-*.whl'),None)
    if wheel is None:
        raise SystemExit('Run python3 -I web/fetch_engine.py first')
    shutil.copytree(engine,out/'engine',dirs_exist_ok=True)
    shutil.copyfile(root/'web/sample.c3d',out/'engine/sample.c3d')
    with zipfile.ZipFile(out/'engine/converter.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in ['web_convert.py','c3d2bvh.py','c3d.py','pairs.py','trial.py','bvh.py','body_web.py','vrma.py','LICENSE']:
            z.write(root/f,f)
    shutil.copyfile(root/'web/convert.js',out/'convert.js')
    shutil.copyfile(root/'tools/draw_over.py',out/'draw_over.py')
    for k in (1,2,3):
        shutil.copyfile(root/f'web/draw-{k}.webp',out/f'draw-{k}.webp')
    (out/'convert-worker.js').write_text((root/'web/convert-worker.js').read_text(encoding='utf-8').replace('ENGINE_NUMPY',wheel.name),encoding='utf-8')
    page('convert','Convert C3D to BVH',(root/'web/convert.html').read_text(encoding='utf-8').replace('PLAYER',player('result')),
         {'@context':'https://schema.org','@type':'WebApplication','name':'C3D to BVH converter','applicationCategory':'MultimediaApplication',
          'operatingSystem':'Any modern browser','description':'Turns C3D motion capture markers into a BVH skeleton in the browser. Files are not uploaded.',
          'offers':{'@type':'Offer','price':0,'priceCurrency':'USD'},'creator':{'@type':'Person','name':'Jake Vallens'}})


def build_full():
    """The page for the full library, when its folder is at hand (MOTION_FULL)."""
    full=os.environ.get('MOTION_FULL')
    if not full:
        return
    import build_library
    html=build_library.build(Path(full),out,os.environ.get('MOTION_FILES','full/'))
    total=sum(len(g[4]) for g in json.loads((out/'library.json').read_text(encoding='utf-8'))['groups'])
    (out/'library-body.html').unlink()
    build_downloads(Path(full))
    build_credits(Path(full))
    if (root/'release.json').exists():
        shutil.copyfile(root/'release.json',out/'release.json')
    build_about(Path(full))
    build_guide()
    build_missing()
    shutil.copytree(Path(full)/'character',out/'character',dirs_exist_ok=True)
    (out/'character/CREDITS.txt').write_text('Mannequin: body by Quaternius (https://quaternius.com), CC0, reshaped to fit the Project Motion skeleton by Jake Vallens.\nWalk: Universal Animation Library by Quaternius, CC0.\nKick: Kyokushin karate motion capture by Agnieszka Szczęsna, Monika Błaszczyszyn and Magdalena Pawlyta, CC0, https://doi.org/10.6084/m9.figshare.c.4981073.\n',encoding='utf-8')
    shutil.copyfile(root/'web/cover.jpg',out/'cover.jpg')
    import body_web as bw
    sprint=bw.track(bvh.read((Path(full)/'anim/anim-sprint.bvh').open(encoding='utf-8')))
    (out/'hero.bin').write_bytes(bw.packed([sprint],np.arange(len(sprint)),(sprint[0,0]/1000,0,sprint[0,2]/1000)))
    shutil.copyfile(root/'web/hero.webp',out/'hero.webp')
    stamp=hashlib.md5((out/'library.json').read_bytes()).hexdigest()[:8]
    sprint_stamp=hashlib.md5((out/'hero.bin').read_bytes()).hexdigest()[:8]
    code=(root/'web/library.js').read_text(encoding='utf-8').replace("'library.json'",f"'library.json?v={stamp}'").replace("'hero.bin'",f"'hero.bin?v={sprint_stamp}'")
    (out/'library.js').write_text(code,encoding='utf-8')
    html=html.replace('src="library.js"',f'src="library.js?v={hashlib.md5(code.encode()).hexdigest()[:8]}"')
    links=build_topics()
    page('index','Free motion library',icons(html.replace('CARDS',static_cards()).replace('TOPICS',links).replace('HERO','hero.webp?v='+version('hero.webp'))),
         {'@context':'https://schema.org','@type':'Dataset','name':'Project Motion full library','alternateName':'Project Motion','url':base or 'index.html',
          'description':f'{total:,} human motion clips on a shared 21-joint skeleton: motion capture and hand animation from ten free sources, with a mannequin included, as GLB, FBX, BVH and VRMA. Every clip has a name, search words, license and credit.',
          'keywords':['motion capture','mocap','animation','human motion','BVH','FBX','GLB','VRMA','game development','text-to-motion'],'isAccessibleForFree':True,
          'license':(base or '')+'credits.html','creator':{'@type':'Person','name':'Jake Vallens','url':'https://jakevallens.com/'},**({'sameAs':[v for k,v in json.loads((root/'release.json').read_text(encoding='utf-8'))['links'].items() if v and k!='website']} if (root/'release.json').exists() else {}),
          'distribution':[{'@type':'DataDownload','contentUrl':base+'full-catalog.csv','encodingFormat':'text/csv'}]},
         f'{total:,} free motion capture and game animations: fights for two people, zombies, dance, walks and more. FBX, BVH, GLB and VRMA, free for commercial use with credit.',
         f'{total:,} free motion capture and game animations · Project Motion')


def share(picture,title):
    """The picture a link shows when somebody posts it."""
    if picture:
        return f'<meta property="og:image" content="{base}{picture}"><meta property="og:image:width" content="572"><meta property="og:image:height" content="400"><meta property="og:image:alt" content="{esc(title)}"><meta name="twitter:card" content="summary">'
    return f'<meta property="og:image" content="{base}{COVER}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="One mannequin kicks high, the other blocks with both arms"><meta name="twitter:card" content="summary_large_image">'


# The full site has an About page. Only the small one still jumps to its footer.
FOOT='' if os.environ.get('MOTION_FULL') else ' id="about"'
# A new picture gets a new address, so that nobody is shown an old stored one.
COVER='cover.jpg?v='+hashlib.md5((root/'web/cover.jpg').read_bytes()).hexdigest()[:8]
ICONS=json.loads((root/'web/icons.json').read_text(encoding='utf-8'))


def icons(text):
    return re.sub(r'ICON:([a-z]+)',lambda m:f'<svg aria-hidden="true" viewBox="0 0 24 24">{ICONS[m[1]]}</svg>',text)


MENU=[('index.html#library','Library','index'),('guide.html','Import guide','guide'),('credits.html','Licenses','credits'),('convert.html','Convert C3D','convert'),('ai.html','AI agents','ai'),('about.html','About','about')]


def top(key):
    """Name, menu, saved moves and downloads. On a phone the menu folds."""
    full=os.environ.get('MOTION_FULL')
    items=MENU if full else [('index.html#library','Library','index'),('guide.html','Import guide','guide'),('convert.html','Convert C3D','convert'),('#about','About','-')]
    here=lambda k:' aria-current="page"' if k==key else ''
    links=''.join(f'<a href="{h}"{here(k)}>{t}</a>' for h,t,k in items)
    saved='<a class="saved" href="index.html?saved=1#library">ICON:bookmark<span>Saved</span></a>' if full else ''
    return icons(f'''<header><div class="row"><a class="logo" href="index.html"><svg viewBox="0 0 40 32" aria-hidden="true"><path d="M3 26L15 6M14 26L26 6M25 26L37 6"/></svg>Project Motion</a>
<nav aria-label="Main">{links}</nav><div class="right">{saved}<a class="dark" href="{DOWNLOADS}">ICON:download Downloads</a><details class="menu"><summary aria-label="Menu">ICON:menu</summary><div>{links}<a href="{DOWNLOADS}">Downloads</a></div></details></div></div></header>''')


def version(*names):
    return hashlib.md5(b''.join((root/'web'/n).read_bytes() for n in names)+str(os.environ.get('MOTION_STAMP','')).encode()).hexdigest()[:8]


def media():
    """The version of the movement files and the pictures, written by build_library."""
    return '?v='+json.loads((out/'library.json').read_text(encoding='utf-8'))['v']


LOOK='library.css?v='+version('library.css')
PLAY='player.js?v='+version('player.js','body.npz')
ABSENT=set()


def weight(path):
    sent=Path(os.environ['MOTION_FULL'])/'zenodo.json' if 'MOTION_FULL' in os.environ else Path('none')
    known=json.loads(sent.read_text(encoding='utf-8')).get('size',{}) if sent.exists() else {}
    if not path.exists() and path.name not in known:
        ABSENT.add(path.name)
        return '?'
    size=(path.stat().st_size if path.exists() else known[path.name])/1e6
    return f'{size/1000:.1f} GB' if size>=1000 else f'{max(1,size):.0f} MB'


FORMATS=[('glb-body','GLB with body'),('fbx','FBX'),('bvh','BVH'),('glb','GLB'),('vrma','VRMA')]


def pack_links(full,pack):
    from packs import formats
    address=os.environ.get('MOTION_PACKS','packs-full/')
    return ''.join(f'<a{" class=primary" if f=="glb-body" else ""} href="{address}motion-{pack}-{f}.zip{GET}" download>{label} <small>{weight(full/f"packs/motion-{pack}-{f}.zip")}</small></a>' for f,label in FORMATS if f in formats(pack))


FIRST=['walk-animations','punch-animations','run-animations','kick-animations','dance-animations','zombie-animations']


def card(g,lazy=True):
    """A move as a picture with its name. It needs no script."""
    name,kind,c,_,takes,key=g[:6]
    t=takes[0]
    source=json.loads((out/'library.json').read_text(encoding='utf-8'))['credits'][c][0] if c not in NAMES_OF else NAMES_OF[c]
    NAMES_OF[c]=source
    picture='pictures/'+re.sub('_a$','',t[0].split('/')[-1])+'.webp'
    first=Path(os.environ['MOTION_FULL'])/picture.replace('pictures/','thumbs/')
    if first.exists() and not (out/picture).exists():
        (out/'pictures').mkdir(exist_ok=True)
        shutil.copyfile(first,out/picture)
    pair=icons('<span class="pair">ICON:users 2</span>') if t[5]==2 else ''
    return f'''<article class="card"><a class="main" href="{key}.html"><span class="thumb"><img src="{picture}{media()}" width="572" height="400" alt=""{' loading="lazy"' if lazy else ''}>{pair}<span class="tag">{f"{len(takes)} takes" if len(takes)>1 else f"{t[1]:.1f} s"}</span></span><strong>{esc(name)}</strong><span class="cardmeta"><span>{kind.capitalize()}</span><i></i><span>{esc(source)}</span><span>{t[6]:g} fps</span></span></a></article>'''


NAMES_OF={}


def static_cards():
    index=json.loads((out/'library.json').read_text(encoding='utf-8'))
    by={g[5]:g for g in index['groups']}
    return ''.join(card(by[k],n>7) for n,k in enumerate(index['featured']))


def topic_bar(done):
    link=lambda d:f'<a href="{d[0]}.html">{d[1].replace(" animations","")} <small>{d[2]:,}</small></a>'
    first=sorted((d for d in done if d[0] in FIRST),key=lambda d:FIRST.index(d[0]))
    rest=[d for d in done if d[0] not in FIRST]
    return '<section class="topics"><h2>Browse by subject</h2><p>'+' '.join(map(link,first))+'</p><details><summary>More subjects</summary><p>'+' '.join(map(link,rest))+'</p></details></section>'


def build_topics():
    """Subject pages with real text, so that a search engine can read what the library holds."""
    from topics import PAGES,select
    from packs import plan
    full=Path(os.environ['MOTION_FULL'])
    with (full/'catalog.csv').open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    packs,pages=plan(rows)
    index=json.loads((out/'library.json').read_text(encoding='utf-8'))
    where={t[0].split('/')[-1]:g for g in index['groups'] for t in g[4]}
    chosen={key:select(rows,key,pattern) for key,_,_,pattern,_ in PAGES}
    done=[(key,title,sum(m[2] for m in chosen[key])) for key,title,_,_,_ in PAGES]
    bar=topic_bar(done)
    def group(r):
        return where.get(r['id']) or where[r['partner']]
    for key,title,text,pattern,_ in PAGES:
        moves,count=chosen[key],sum(m[2] for m in chosen[key])
        # The pack behind the buttons must hold every move of this page.
        missing={i for m in moves for i in m[3]}-set(packs[pages[key]][2])
        if missing:
            raise SystemExit(f'{key}: {len(missing)} moves are not in its pack')
        cards=''
        for r,name,n,_ in moves[:12]:
            g=group(r)
            cards+=card(g,len(cards)>6000)
        more=''.join(f'<li><a href="{group(r)[5]}.html">{esc(name)}</a>{f" · {n} takes" if n>1 else ""}</li>' for r,name,n,_ in moves[12:])
        credits=dict.fromkeys((r['source'],r['license'].split(':')[0]) for r,_,_,_ in moves)
        wide=pages[key]!=key.replace('-animations','')
        pack=packs[pages[key]]
        named=pack[0] if wide else title
        note=f'A bigger pack, {len(pack[2]):,} clips. It holds every move of this page and related ones.' if wide else f'Exactly the moves of this page, {len(pack[2]):,} clips.'
        head=title[0].lower()+title[1:]
        about=f'{count:,} free {head} with a body included, as FBX, BVH, GLB and VRMA for Unity, Unreal, Godot and Blender. {text}'
        page(key,title,f'''<article class="packs"><div class="pack-intro"><div><h1>Free {head}</h1>
<p>{text} <b>{count:,} moves</b> on one skeleton, with a body or without.</p><p class="note">Free for commercial use. Each move shows the credit it needs.</p></div>
<section><h2>Pack: {named}</h2><p class="note">{note}</p><div class="downloads">{pack_links(full,pages[key])}</div><p class="note"><a href="guide.html">Which file do I need?</a></p></section></div>
<div class="cards">{cards}</div>{f'<h2>More</h2><ul class="names">{more}</ul>' if more else ''}
<p>Sources and licenses here: {", ".join(f"{a} ({b})" for a,b in credits)}. Each move shows its full credit.</p></article>{bar}''',
             {'@context':'https://schema.org','@type':'CollectionPage','name':'Free '+title.lower(),'description':about,'isPartOf':{'@type':'Dataset','name':'Project Motion full library'},'creator':{'@type':'Person','name':'Jake Vallens'}},
             about,f'Free {head}: FBX, BVH, GLB · Project Motion')
    topics={}
    for key,title,_ in done:
        for m in chosen[key]:
            topics.setdefault(group(m[0])[5],{})[key]=title
    build_moves(index,topics,{r['id']:r for r in rows})
    build_all(index)
    return bar


def small(g):
    """A card's canvas, drawn from the move's preview."""
    t=g[4][0]
    return f'<canvas data-key="{g[5]}-small" data-bin="poses/{re.sub("_a$","",t[0].split("/")[-1])}.bin{media()}" data-meta="{t[2]},{t[3]},{t[5]},{g[7]}" aria-hidden="true"></canvas>'


def takes_named(v):
    """1, 2, 3, 5 becomes 1 to 3, 5."""
    runs=[]
    for k in v:
        if runs and runs[-1][1]==k-1:
            runs[-1][1]=k
        else:
            runs.append([k,k])
    return ', '.join(f'{a}' if a==b else f'{a}, {b}' if b==a+1 else f'{a} to {b}' for a,b in runs)


def build_moves(index,topics,by):
    """One page for each kind of move, with all its takes."""
    at=index['base']
    import collections
    twice=collections.Counter(g[0] for g in index['groups'])
    for name,kind,c,tags,takes,key,note,tip in index['groups']:
        source,license,credit,method=index['credits'][c]
        two=takes[0][5]==2
        spans=[t[1] for t in takes]
        span=f'{min(spans):.1f} to {max(spans):.1f} s' if max(spans)-min(spans)>.05 else f'{spans[0]:.1f} s'
        rates='/'.join(f'{x:g}' for x in dict.fromkeys(t[6] for t in takes))
        rows=''
        timed=any(t[7] is not None for t in takes)
        for k,t in enumerate(takes):
            stem=re.sub('_a$','',t[0]) if two else t[0]
            files=[('GLB with body',f'glb-body/{stem}.glb'),('FBX with body',f'fbx-body/{stem}.fbx')]
            for f in ('fbx','bvh','glb','vrma'):
                files+=[(f.upper()+(' '+w.upper() if two else ''),f'{f}/{stem}{"_"+w if two else ""}.{f}') for w in (('a','b') if two else ('',))]
            links=' '.join(f'<a href="{at}{f}{GET}" download>{label}</a>' for label,f in files)
            hit=f'{t[7]:.2f} s' if t[7] is not None else ''
            rows+=f'<tr id="{t[0].split("/")[-1]}"><th scope="row"><a href="index.html#{t[0].split("/")[-1]}" aria-label="Preview take {k+1}">{k+1} ▶</a></th><td>{t[1]:.1f} s</td><td>{"yes" if t[9] else "no"}</td><td>{f"{t[8]:.1f} m" if t[8]>=.3 else "in place" if t[10]<.3 else "returns"}</td>{f"<td>{hit}</td>" if timed else ""}<td>{links}</td></tr>'
        first=takes[0]
        said=f'<p>What the performer was asked to do: {esc(note)}</p>' if note else ''
        notes={}
        for k,t in enumerate(takes):
            notes.setdefault(by[t[0].split('/')[-1]]['changes'],[]).append(k+1)
        if len(notes)==1:
            changes=esc(next(iter(notes)))
        else:
            changes='</p><ul class="notes">'+''.join(f'<li><b>{"Take" if len(v)==1 else "Takes"} {takes_named(v)}:</b> {esc(c)}</li>' for c,v in notes.items())+'</ul><p>'
        see=' · '.join(f'<a href="{k}.html">{esc(t)}</a>' for k,t in topics.get(key,{}).items())
        people='two people, recorded together' if two else 'one person'
        about=f'{name}: free {"two-person " if two else ""}animation with a body included, {len(takes)} {"take" if len(takes)==1 else "takes"}, {span}. {method[0].upper()+method[1:]}. FBX, BVH, GLB and VRMA for Unity, Unreal, Godot and Blender.'
        picture='pictures/'+re.sub('_a$','',first[0].split('/')[-1])+'.webp'
        source_picture=Path(os.environ['MOTION_FULL'])/picture.replace('pictures/','thumbs/')
        if source_picture.exists():
            (out/'pictures').mkdir(exist_ok=True)
            shutil.copyfile(source_picture,out/picture)
            picture+=media()
        else:
            picture=''
        stage=player('big').replace('data-key="big"',f'data-key="{key}" data-bin="poses/{re.sub("_a$","",first[0].split("/")[-1])}.bin{media()}" data-meta="{first[2]},{first[3]},{first[5]},{tip}"')
        if not two:
            stage=re.sub(r'<button data-tool="people".*?</button>','',stage)
        trail=topics.get(key,{})
        page(key,f'{name} ({source})' if twice[name]>1 else name,f'''<article class="one"><a href="index.html#library">← Library</a><div class="take-head"><h1>{esc(name)}</h1><a class="primary" href="#downloads">{f"See {len(takes)} takes" if len(takes)>1 else "Download"} ↓</a></div>{stage}
{f'<p class="note">Preview of take 1: 6 seconds, starting at {first[4]:.1f} s. Downloads hold the full take.</p>' if first[1]>6.5 else ''}
<dl class="facts-row"><div><dt>Body</dt><dd>Included</dd></div><div><dt>People</dt><dd>{2 if two else 1}</dd></div><div><dt>Takes</dt><dd>{len(takes)}</dd></div><div><dt>Length</dt><dd>{span}</dd></div><div><dt>Frame rate</dt><dd>{rates} fps</dd></div><div><dt>License</dt><dd>{esc(license.split(",")[0])}</dd></div></dl>
<h2 id="downloads" tabindex="-1">Download{" a take" if len(takes)>1 else ""}</h2><p><a href="guide.html">Which file do I need?</a> · <a href="#credit">Get the credit</a> · <a href="#recording">Recording notes</a></p>
<div class="scroll"><table class="takes{" five" if timed else ""}"><thead><tr><th>Take</th><th>Length</th><th><span class="long">Repeats smoothly</span><span class="short">Repeats</span></th><th>Travels</th>{f"<th>{'Closest at' if two else 'Key moment'}</th>" if timed else ""}<th>Files</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="fetch">Or let your <a href="ai.html">AI agent or terminal</a> fetch it: <code>python3 motion.py get {re.sub('_a$','',first[0].split('/')[-1])} --for blender</code></p>
<h2>Credit to paste into your project</h2><p id="credit">{esc(credit)}</p><button id="copy">Copy credit</button>
<h2 id="recording">Recording notes</h2><div class="with-picture">{f'<img src="{picture}" width="572" height="400" loading="lazy" alt="{esc(name)}, shown on the free mannequin">' if picture else ''}<div><p>{method[0].upper()+method[1:]}, {people}. {changes}</p>{said}</div></div>
{f"<h2>More like this</h2><p>{see}</p>" if see else ""}</article>''',
             {'@context':'https://schema.org','@type':'Dataset','name':name+' animation','description':about,'license':SOURCES[source][1],'creditText':credit,**({'image':base+picture} if picture else {}),
              'isPartOf':{'@type':'Dataset','name':'Project Motion full library'},
              'distribution':[{'@type':'DataDownload','contentUrl':at+'glb-body/'+(re.sub('_a$','',first[0]) if two else first[0])+'.glb','encodingFormat':'model/gltf-binary'}]},
             about,(f'{name} animation ({source}), free · Project Motion' if twice[name]>1 else f'{name} animation, free FBX · Project Motion'),picture)


def build_all(index):
    """A plain list of every kind of move. People can read it, and search engines can reach every page."""
    kinds={}
    for g in sorted(index['groups'],key=lambda g:g[0].lower()):
        kinds.setdefault(g[1],[]).append(g)
    order=sorted(kinds,key=lambda k:(k=='other',-len(kinds[k])))
    jump=' '.join(f'<a href="#{k}">{k.capitalize()} <small>{len(kinds[k]):,}</small></a>' for k in order)
    lists=''.join(f'<h2 id="{k}">{k.capitalize()}</h2><ul class="names">'+''.join(f'<li><a href="{g[5]}.html">{esc(g[0])}</a>{f" · {len(g[4])} takes" if len(g[4])>1 else ""}</li>' for g in kinds[k])+'</ul>' for k in order)
    n=len(index['groups'])
    page('all-moves','All moves, by name',f'''<article class="packs all"><h1>All moves, by name</h1><p>{n:,} kinds of move, each with its takes, facts and files. To search, use <a href="index.html#library">the library</a>.</p>
<section class="topics"><p>{jump}</p></section>{lists}</article>''',
         {'@context':'https://schema.org','@type':'CollectionPage','name':'All moves, by name','isPartOf':{'@type':'Dataset','name':'Project Motion full library'}},
         f'Every move in the library by name: {n:,} kinds, from arm guards and back flips to zombie walks. Free FBX, BVH, GLB and VRMA.')


def build_about(full):
    with (full/'catalog.csv').open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    lead=[r for r in rows if not (r['partner'] and r['id'].endswith('_b'))]
    words=dict(zip(range(13),'no one two three four five six seven eight nine ten eleven twelve'.split()))
    n=len({r['source'] for r in rows})
    text=(root/'web/about.html').read_text(encoding='utf-8').replace('BLURB',(root/'web/blurb.txt').read_text(encoding='utf-8')).replace('src="cover.jpg"',f'src="{COVER}"')
    for k,v in dict(MOVES=f'{len(lead):,}',SOURCES=words.get(n,str(n)),PAIRS=f"{sum(bool(r['partner']) for r in lead):,}",HOURS=f"{sum(float(r['seconds']) for r in rows)/3600:.0f}").items():
        text=text.replace('{'+k+'}',v)
    page('about','About',text,{'@context':'https://schema.org','@type':'AboutPage','name':'About Project Motion','creator':{'@type':'Person','name':'Jake Vallens'}},
         f'Why Project Motion exists, how it was made, and what to know before you use its {len(lead):,} free human moves.')


def build_guide():
    text=(root/'web/guide.html').read_text(encoding='utf-8').replace('WHICH',(root/'web/which.html').read_text(encoding='utf-8'))
    body=re.search(r'(?s)</header>(.*)</body>',text)[1]
    page('guide','Import a motion','<article class="guide">'+body+'</article>',
         {'@context':'https://schema.org','@type':'TechArticle','headline':'Import a motion'},
         'How to use the moves in Blender, Godot, Defold, three.js, Unity, Unreal, VRM avatars and Toon Boom, with code to copy.')


def build_missing():
    """Shown when an address does not exist. The server sends it from any folder, so its links start at the site's top."""
    page('404','Page not found','''<article class="setup"><h1>That page is not here</h1>
<p>The address may have changed. Search the library, or pick a subject.</p>
<p><a class="primary" href="index.html#library">Search all moves</a></p>
<p><a href="fight-animations-two-people.html">Fights for two</a> · <a href="zombie-animations.html">Zombies</a> · <a href="walk-animations.html">Walks</a> · <a href="dance-animations.html">Dance</a> · <a href="pick-up-and-carry-animations.html">Carrying</a></p></article>''',
         {'@context':'https://schema.org','@type':'WebPage','name':'Page not found'})
    path=out/'404.html'
    top=os.environ.get('MOTION_TOP','/')
    path.write_text(re.sub(r'(href|src)="(?!https?:|data:|#|/)',lambda m:f'{m[1]}="{top}',path.read_text(encoding='utf-8')),encoding='utf-8')


def build_credits(full):
    """Every source with its license, address, full credit and what was changed."""
    with (full/'catalog.csv').open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    parts=''
    for name in dict.fromkeys(r['source'] for r in rows):
        mine=[r for r in rows if r['source']==name]
        license,address,_,link,method,must=SOURCES[name]
        changes=''.join(f'<li>{esc(c)}</li>' for c in dict.fromkeys(r['changes'] for r in mine))
        where=f' · <a href="{link}">Source ↗</a>' if link else ''
        key='credit-'+re.sub('[^a-z0-9]+','-',name.lower())
        parts+=f'''<section><h2>{esc(name)}</h2><p>{len(mine):,} clips. {method[0].upper()+method[1:]}. <a href="{address}">{esc(license)} ↗</a>{where}</p>
<div class="copy-row"><button data-copy="{key}">Copy credit</button><span class="note">{"Credit required" if must else "Credit is a courtesy"}</span></div>
<details><summary>Full credit and changes</summary><p id="{key}">{esc(mine[0]['credit'])}</p><ul class="plain">{changes}</ul></details></section>'''
    (out/'LICENSE-Apache-2.0.txt').write_bytes((root/'licenses/Apache-2.0.txt').read_bytes())
    page('credits','Credits and licenses',f'''<article class="one credits"><h1>Credits and licenses</h1>
<p>Each recording keeps its own license. Copy the credit of every source you use. The clips from Apache 2.0 sources were all modified, and the <a href="LICENSE-Apache-2.0.txt">license text</a> is here.</p>{parts}
<section><h2>Mannequin</h2><p>Body by Quaternius, <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0 ↗</a>, reshaped to fit the skeleton.</p></section>
<section><h2>Mapping, names and tags</h2><p>Jake Vallens, Project Motion, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0 ↗</a>. The tools are MIT.</p></section>
<section><h2>Converter page</h2><p>Runs on Pyodide (MPL 2.0) with Python (PSF license) and NumPy (BSD 3-Clause). <a href="engine/LICENSES.txt">Details</a></p></section></article>''',
         {'@context':'https://schema.org','@type':'WebPage','name':'Credits and licenses'},'Every source of Project Motion with its license, its full credit and what was changed.')


def build_downloads(full):
    """One table of packs. MOTION_PACKS is the public address of the zip files."""
    from packs import plan,THEMES
    with (full/'catalog.csv').open(encoding='utf-8') as f:
        packs,_=plan(list(csv.DictReader(f)))
    body=''.join(f'<li><div><h2>{title}</h2><p>{line}. {len(packs[key][2]):,} clips.</p></div><div class="downloads">{pack_links(full,key)}</div></li>' for key,title,line,_ in THEMES)
    page('downloads','Download packs',f'''<article class="packs"><h1>Download packs</h1>
<section class="first-pack"><h2>Try it first</h2><p>30 BVH clips and the import guide, in one small ZIP.</p><a class="primary" href="packs/starter.zip" download>Starter pack <small>{weight(out/"packs/starter.zip")}</small> ↓</a></section>
<section class="first-pack"><h2>Only need a few moves?</h2><p>Ask your AI agent, or use one line in a terminal. Just those files land in your project, with the credit.</p><a class="outline" href="ai.html">How it works</a></section>
<details class="help" style="margin:0 0 12px"><summary>Which file do I need?</summary>{(root/'web/which.html').read_text(encoding='utf-8')}</details>
<p>Credits, licenses and a list of the clips are inside each ZIP. A clip can be in more than one pack. Each subject page has its own pack. <a href="full-catalog.csv" download>List of every clip, CSV ↓</a></p>
<ul>{body}</ul>
<h2>Only the body</h2><p>The mannequin on our skeleton, by Quaternius, CC0, reshaped to fit. Load it, then play any clip on it.</p>
<div class="downloads"><a href="character/mannequin.fbx" download>FBX</a><a href="character/mannequin.glb" download>GLB</a></div></article>''',
         {'@context':'https://schema.org','@type':'Dataset','name':'Project Motion packs','description':'Themed ZIP files of motion clips as BVH, FBX, GLB and VRMA, with or without a body.','creator':{'@type':'Person','name':'Jake Vallens'}})


def full_index():
    if not os.environ.get('MOTION_FULL'):
        return ''
    data=json.loads((out/'library.json').read_text(encoding='utf-8'))
    return '## Full library\n\n'+'\n'.join(f'- [{g[0]}]({base}{g[5]}.html): {len(g[4])} {"take" if len(g[4])==1 else "takes"}, {data["credits"][g[2]][1]}' for g in data['groups'])+'\n\n## Studied clips, with timings\n\n'


def build_pages():
    shutil.copyfile(root/'karate.png',out/'karate.png')
    (out/'body.json').write_text(body_web.mesh(root/'web/body.npz'),encoding='utf-8')
    shutil.copyfile(root/'web/library.css',out/'library.css')
    (out/'player.js').write_text((root/'web/player.js').read_text(encoding='utf-8').replace("'body.json'",f"'body.json?v={version('body.npz')}'"),encoding='utf-8')
    data={'@context':'https://schema.org','@type':'Dataset','name':'Project Motion','description':'BVH motion clips on a shared 21-joint skeleton. Meters, Y up, +Z forward.',
          'creator':{'@type':'Person','name':'Jake Vallens'},'hasPart':[{'@id':base+k+'.html#clip'} for k in moves]}
    cards=[]
    first=['pair-07','pair-05','pair-01']
    buckets={}
    for g in groups:
        if g not in first:
            kind=g.split('-')[0]
            if kind=='fight':
                kind=moves[g]['kind']
            buckets.setdefault(kind,[]).append(g)
    while any(buckets.values()):
        for bucket in buckets.values():
            if bucket:first.append(bucket.pop(0))
    for g in first:
        k=NOTES[g]['files'][0] if g in NOTES else g
        m=moves[k]
        kind='Paired' if m['partner'] else 'Pad' if g.startswith('pad') else 'Solo'
        terms=' '.join([g,kind,m['keywords'],m['name'],m['kind'],m['source'],m['license'],m['playback'],*m['descriptions']])
        cards.append(f'''<a href="{k}.html" data-kind="{kind}" data-terms="{esc(terms)}" data-license="{m['license']}">
<canvas data-key="{g}-small" aria-hidden="true"></canvas><small>{kind} &nbsp; / &nbsp; {float(m['seconds']):.2f} s &nbsp; / &nbsp; {m['license']}</small><h3>{esc(m['name'])}</h3></a>''')
    options=json.dumps([ALIASES,sorted(IGNORE)])
    page('studied' if os.environ.get('MOTION_FULL') else 'index','Studied moves','<noscript><img width="100%" alt="Pair 07, from stance through a high kick and recovery" src="karate.png"></noscript>'+player('pair-07',True)+f'''
<section id="library"><h1>Free motion capture and animation on one shared skeleton.</h1>
<p class="facts">{len(groups)} moves · Free for commercial use under each clip’s license. BVH imports into Blender. For Unity, Unreal and Godot, convert first. <a href="guide.html">Import guide ↗</a></p>
<p class="facts"><a href="packs/starter.zip" download>Starter pack · 30 clips and guide ↓</a> · <a href="ai.html">Use it from Claude or Codex ↗</a></p>
<div class="search"><input id="query" type="search" placeholder="Search kicks, blocks, walks…" aria-label="Search moves">
<select id="kind" aria-label="Performers"><option value="">All moves</option><option>Paired</option><option>Solo</option><option>Pad</option></select>
<select id="license" aria-label="License"><option value="">All licenses</option><option>CC0</option><option>CC BY 3.0</option><option>CC BY 4.0</option></select></div>
<div class="bar"><h2>Motion library</h2><output id="count" aria-live="polite">{len(groups)} moves</output></div>
<p hidden id="empty">We couldn't find a move matching those words and filters. Try <a href="pair-07_a.html">a kick and block</a>, <a href="walk.html">a walk</a> or <a href="cross.html">a punch</a>.</p>
<noscript>Use your browser’s Find command to search these titles. Enable scripts for playback.</noscript>
<div class="cards">{''.join(cards)}</div></section><script type="application/json" id="terms">{options}</script>''',data)
    shutil.copyfile(root/'motion.py',out/'motion.py')
    page('ai','Get motions from your AI agent',"""<article class="setup">
<h1>Get one move, not the whole library</h1>
<p>One small program finds a move and puts just that file into your project, with the credit beside it. It is for AI agents and for people. It needs Python 3.9 or later, and nothing else.</p>
<h2>For Claude, Codex and other agents</h2>
<p>Download <a href="motion.py" download>motion.py ↓</a>, then add it once. Use the line for your program.</p>
<pre>curl -fsSLo ~/motion.py https://jakevallens.com/motion/motion.py
claude mcp add --scope user motion -- python3 ~/motion.py mcp
codex mcp add motion -- python3 ~/motion.py mcp</pre>
<p>Then ask for what you need:</p>
<blockquote>“I need a zombie that shambles in a loop, somebody getting knocked down, and a high kick that the other person blocks. Put them into assets/moves for Godot.”</blockquote>
<p>The agent searches, looks at pictures of the moves, fetches the files it chose and tells you which credit to keep. It only writes inside the project it works in.</p>
<h2>In a terminal</h2>
<pre>python3 motion.py find "drunk walk"
python3 motion.py find walk --loop --max-seconds 3
python3 motion.py get cmu-13-13 --for blender
python3 motion.py get "roundhouse kick blocked" --for unity --to Assets/Moves</pre>
<p>Say which program you use: blender, unity, unreal, godot, defold, three or vrm. Or name a format: glb-body, glb-single (one file per person), fbx-body, fbx, bvh, glb, vrma.</p>
<h2>In your own code</h2>
<p>Every file has an address of its own, so a program can load a move when it needs it. <a href="library.json">library.json ↗</a> lists all moves and the address they start from. <a href="full-catalog.csv">The catalog as CSV ↓</a> has every fact about each one.</p>
<h2>Good to know</h2>
<ul><li>Files come straight from Hugging Face, where the library is stored. A very large number of downloads in a short time can be slowed down there. Setting <code>HF_TOKEN</code> to your own free key raises that limit.</li>
<li>Fetched moves stay in a cache on your computer, so they also work offline. <code>python3 motion.py cache</code> shows it, and <code>--clear</code> empties it.</li>
<li><code>MOTION-CREDITS.txt</code> is written beside your files and holds the credit each source asks for. Copy it into your own credits. The tool never changes a file it did not write.</li></ul>
CATALOG</article>""",
         {'@context':'https://schema.org','@type':'TechArticle','headline':'Get single moves from an AI agent, a terminal or your own code'})
    build_convert()
    build_full()
    for k,m in moves.items():
        (out/(k+'.json')).write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
        g=k.split('_')[0]
        n=NOTES.get(g,{})
        opts=f'<a class="primary" download href="files/{k}.bvh">Download BVH ↓</a>'
        opts+=f'<a href="{k}.json">JSON ↗</a>'
        if m['partner']:
            opts+=f'<a download href="packs/{g}.zip">Pair ZIP ↓</a><a href="{m["partner"]}.html">Partner ↗</a>'
        if 'pad' in n:opts+=f'<a href="packs/{g}.zip" download>With pad track ↓</a>'
        marks=''
        for label,v in sorted(m['timeline'].items(),key=lambda x:x[1] if x[1]!=None else -1):
            if v is None:continue
            label={'hit':'Closest approach' if g.startswith('pair') else 'Extension' if not g.startswith('pad') else 'Pad approach',
                   'guard_return':'Recovery'}.get(label,label.replace('_',' ').capitalize())
            marks+=f'<button data-frame="{v}">{label} <b>{v/n["fps"]:.3f} s</b></button>'
        desc=''.join('<p>'+esc(s)+'</p>' for s in m['descriptions'])
        related=''.join(f'<a href="{Path(s).stem}.html">{moves[Path(s).stem]["name"]} ↗</a><br>' for s in m['similar'] if Path(s).stem in moves)
        page(k,m['name'],f'''<article><a href="index.html#library">← Library</a><h1>{esc(m['name'])}</h1>
{player(g)}<div class="marks">{marks}</div><div class="info"><div><h2>Movement</h2>{desc}<p>{m['method']} · {m['frames']} frames · {float(m['fps']):g} fps</p>
<p>{esc(m['grade_reason'])}</p>{related}</div><aside><div class="downloads">{opts}</div><h2>Credit · {m['license']}</h2>
<p id="credit">{esc(m['credit'])} · Project Motion</p><a href="files/{k}.credits.txt">Full credit and source</a> <button id="copy">Copy credit</button><p>{esc(m['changes'])}</p></aside></div></article>''',meta(k),(m['name']+'. '+' '.join(m['descriptions']))+' Free motion capture as BVH, with timings.')
    (out/'catalog.json').write_text(json.dumps(list(moves.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'llms.txt').write_text('# Project Motion\n\n> To find and fetch single motions, use motion.py (one file, Python 3.9, also an MCP server): see ai.html. Turn C3D markers into BVH in the browser (convert.html). Each clip has a matching .json file. Free motion clips. full-catalog.csv lists the whole library, with licenses. Keep individual credits. Start paired clips together.\n\n'+full_index()+
        '\n'.join(f'- [{m["name"]}]({base}{k}.html) — {m["license"]}' for k,m in moves.items()),encoding='utf-8')
    (out/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{esc(base+("" if k=="index" and base else k+".html"))}</loc></url>' for k in ['index','guide','ai','convert',*(['studied','downloads','credits','about','all-moves']+[t[0] for t in __import__('topics').PAGES]+[g[5] for g in json.loads((out/'library.json').read_text(encoding='utf-8'))['groups']] if os.environ.get('MOTION_FULL') else []),*moves])+'</urlset>',encoding='utf-8')
    cr=dict(data)
    cr['@context']={'@vocab':'https://schema.org/','cr':'http://mlcommons.org/croissant/','dct':'http://purl.org/dc/terms/'}
    cr['dct:conformsTo']='http://mlcommons.org/croissant/1.0'
    cr['distribution']=[{'@id':k,'@type':'cr:FileObject','name':k+'.bvh','contentUrl':base+'files/'+k+'.bvh','encodingFormat':'application/octet-stream','license':meta(k)['license'],'sha256':hashlib.sha256((clips/(k+'.bvh')).read_bytes()).hexdigest()} for k in moves]
    fields=list(next(iter(moves.values())))
    fields=[k for k in fields if k not in ('timeline','descriptions','contacts','similar','pad')]
    with (out/'catalog.csv').open('w',encoding='utf-8') as stream:
        table=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
        table.writeheader()
        table.writerows(moves.values())
    cr['distribution'].append({'@id':'catalog','@type':'cr:FileObject','name':'catalog.csv',
        'encodingFormat':'text/csv','contentUrl':base+'catalog.csv',
        'sha256':hashlib.sha256((out/'catalog.csv').read_bytes()).hexdigest()})
    cr['cr:recordSet']=[{'@id':'motions','@type':'cr:RecordSet','name':'motions',
        'cr:field':[{'@id':'motions/'+key,'@type':'cr:Field','name':key,'cr:dataType':{'@id':'https://schema.org/Text'},
        'cr:source':{'cr:fileObject':{'@id':'catalog'},'cr:extract':{'cr:column':key}}} for key in fields]}]
    (out/'croissant.json').write_text(json.dumps(cr,indent=2),encoding='utf-8')


if __name__=='__main__':
    build_pages()
    if ABSENT:
        print('NOT READY TO PUBLISH:',len(ABSENT),'packs are not made yet')
        if os.environ.get('MOTION_RELEASE'):
            raise SystemExit(1)
