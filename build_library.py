"""Build the page for the full library. python3 -I build_library.py full_folder site [base address of the files]"""
import csv,hashlib,json,re,shutil,sys
from pathlib import Path
from collections import OrderedDict
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from find import ALIASES,IGNORE
import body_web


def trail(name):
    """The joint whose path the viewer can show: the foot of a kick, otherwise a hand."""
    low=name.lower().split(', opponent')[0]
    side='Left' if re.search(r'\bleft\b',low) and not re.search(r'\bright\b',low) else 'Right'
    return body_web.NAMES.index(side+('Foot' if re.search(r'(?<!of )\b(side)?kick(s|ing|ed)?\b|\bknee (strike|kick)|\bknees?\b(?! to| on| down)(?=.*(strike|hit))|\broundhouse\b|\bsoccer\b',low) else 'Hand'))


FIRST=['Right high roundhouse kick, opponent answers with arm guard','Run','Back flip','Dance, loop','Overarm throw','Zombie walk forward, loop','Jump kick','Salsa dance','Sprint, loop','Sword regular combo','Jog to flip','Carry a heavy box',
       'Basketball - dribble, shoot','Roll','Old Man Walk','Climb ladder','High Five','Bow shoot','Strong push to the left, regaining balance','Lift a heavy box together','Moonwalk','Pick up kneeling','Right high spinning back kick in the air','Drunk Walk']


def slug(text):
    return re.sub('[^a-z0-9]+','-',text.lower()).strip('-')[:70].strip('-')


def build(full,out,base='full/'):
    previews=json.loads((full/'previews.json').read_text(encoding='utf-8'))
    with (full/'catalog.csv').open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    have={r['id'] for r in rows}
    credits,groups=[],OrderedDict()
    for r in rows:
        if r['id'].endswith('_b') and r['partner']:
            continue
        name=re.sub(r' · take \d+$','',r['name'])
        credit=[r['source'],r['license'],r['credit'],r['method']]
        if credit not in credits:
            credits.append(credit)
        group=groups.setdefault((name,credits.index(credit)),dict(words=set(),takes=[],kind=r['kind']))
        group['words'].update(re.findall('[a-z0-9]+',(r['keywords']+' '+r['original_file']).lower()))
        n,hit,start=previews[r['id']]
        group['takes'].append([r['path'][:-4],float(r['seconds']),n,hit,start,2 if r['partner'] else 1,float(r['fps']),
                               float(r['hit_seconds']) if r['hit_seconds'] else None,float(r['travel_m']),int(r['loops']=='yes'),float(r['reach_m'])])
        group.setdefault('note',r['instruction'])
    used=set()
    for (name,c),g in groups.items():
        page=slug(name)
        if page in used:
            page+='-'+slug(credits[c][0])
        n=2
        while page in used:
            page=slug(name)+f'-{n}'
            n+=1
        used.add(page)
        g['page']=page+'-animation'
    named={}
    for (name,c),g in groups.items():
        named.setdefault(name.lower(),g['page'])
    featured=[named[n.lower()] for n in FIRST if n.lower() in named]
    print('first screen',len(featured),'of',len(FIRST),[n for n in FIRST if n.lower() not in named])
    # Movement and pictures keep their names when they change, so their address carries a version.
    made=hashlib.md5()
    for r in rows:
        if not (r['partner'] and r['id'].endswith('_b')):
            key=r['id'].removesuffix('_a')
            for p in (full/'poses'/(key+'.bin'),full/'thumbs'/(key+'.webp')):
                made.update(p.read_bytes())
    data=dict(v=made.hexdigest()[:8],featured=featured,base=base,credits=credits,aliases=ALIASES,ignore=sorted(IGNORE),
              groups=[[name,g['kind'],c,' '.join(sorted(g['words']-set(re.findall('[a-z0-9]+',name.lower())))),g['takes'],g['page'],g['note'],trail(name)]
                      for (name,c),g in groups.items()])
    (out/'library.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False),encoding='utf-8')
    (out/'poses').mkdir(exist_ok=True)
    for r in rows:
        if not (r['partner'] and r['id'].endswith('_b')):
            name=r['id'].removesuffix('_a')+'.bin'
            shutil.copyfile(full/'poses'/name,out/'poses'/name)
    for f in ('catalog.csv','catalog.json'):
        shutil.copyfile(full/f,out/('full-'+f))
    kinds=OrderedDict()
    for g in data['groups']:
        kinds[g[1]]=kinds.get(g[1],0)+len(g[4])
    moves=sum(kinds.values())
    seconds=sum(float(r['seconds']) for r in rows)
    options=''.join(f'<option value="{k}">{k.capitalize()} ({n:,})</option>' for k,n in sorted(kinds.items(),key=lambda x:-x[1]) if k!='other')+f'<option value="other">Other ({kinds.get("other",0):,})</option>'
    sources=''.join(f'<option value="{i}">{c[0]} · {c[1].split(":")[0]}</option>' for i,c in enumerate(credits))
    html=(root/'web/library.html').read_text(encoding='utf-8')
    for k,v in dict(MOVES=f'{moves:,}',FILES=f'{len(rows):,}',HOURS=f'{seconds/3600:.0f}',KINDS=options,SOURCES=sources).items():
        html=html.replace('{'+k+'}',v)
    (out/'library-body.html').write_text(html,encoding='utf-8')
    print(len(data['groups']),'cards,',moves,'moves,',(out/'library.json').stat().st_size//1024,'KB index')
    return html

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]),*(sys.argv[3:4]))
