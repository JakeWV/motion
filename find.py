"""Offline, standard-library motion search."""
import csv
import functools
import json
import os
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
NOTES=json.loads((ROOT/'motion-notes.json').read_text(encoding='utf-8'))
with (ROOT/'catalog.csv').open(encoding='utf-8') as stream:
    MOVES={r['id']:r for r in csv.DictReader(stream)}

# The whole library, one row a clip. The files themselves live outside this repository.
FULL_FILE=ROOT/'library'/'catalog.csv'
FULL={}
if FULL_FILE.exists():
    with FULL_FILE.open(encoding='utf-8') as stream:
        FULL={r['id']:r for r in csv.DictReader(stream)}
FORMATS=('glb-body','fbx','bvh','glb','vrma')
# The public address of the library's files. Without it, answers give the file's name inside the library.
PUBLIC=os.environ.get('MOTION_ADDRESS','')
# Set MOTION_FILES to the folder of a downloaded copy of the library, and answers also give the path on this computer.
LOCAL=os.environ.get('MOTION_FILES','')


def files(r):
    result={}
    for f in FORMATS:
        stem=r['path'][:-4]
        if f=='glb-body' and r['partner']:
            stem=re.sub('_[ab]$','',stem)
        name=f'{f}/{stem}.{f.split("-")[0]}'
        here=Path(LOCAL).expanduser()/name if LOCAL else None
        found=bool(here and here.is_file())
        result[f]=dict(file=name,**({'download_url':PUBLIC.rstrip('/')+'/'+name} if PUBLIC else {}),available_locally=found,**({'local_path':str(here)} if found else {}))
    return result

EXTRA={
    'walk':['A relaxed forward walk that loops with each stride.','Walk straight ahead at a steady pace.','A traveling walk cycle for a game character.'],
    'cross':['Step in and throw a straight right punch.','A boxing cross with the left hand near the guard.','The fighter shifts forward, extends the right arm and recovers.'],
    'push':['A shove sends a person into a recovery step.','The person catches their balance after a push.','A standing hit reaction with a stagger and a reset.']}
ALIASES={'fighting':'combat','blocks':'block','blocking':'block','blocked':'block','kicking':'kick','kicks':'kick',
         'punching':'punch','punches':'punch','walking':'walk','walks':'walk','looping':'loop',
         'looped':'loop','checking':'check','paired':'pair','partner':'pair','partners':'pair',
         'people':'person','fighters':'fighter','solo':'alone','synchronized':'synced','shove':'push',
         'boxing':'punch','karate':'martial','defense':'block','defence':'block','face':'head',
         'round':'roundhouse','reacts':'reaction','gait':'walk','dodges':'dodge','throws':'throw','throwing':'throw','steps':'step','spins':'spinning'}
IGNORE=set('a an the and to at on in from by with of his her their for this i me show find can you give want need someone somebody person fighter character free commercial use motion motions animation animations animated game games film clip clips bvh file download doing who is does some please my cycle cycles sequence mocap motion-capture'.split())


def words(s):
    return [ALIASES.get(k,k) for k in re.findall('[a-z0-9]+',s.lower())]


def get_motion(key):
    if key not in MOVES and key in FULL:
        r=FULL[key]
        return dict(**r,files=files(r))
    r=MOVES[key]
    note=NOTES.get(key.split('_')[0],{})
    desc=EXTRA[key] if key in EXTRA else note['partner_descriptions' if key.endswith('_b') else 'descriptions']
    return dict(**r,descriptions=desc,timeline=note.get('timeline',{}),contacts=note.get('contacts',{}).get(key,{}),
                path=f'clips/{key}.bvh',similar=[p for p in note.get('similar',[]) if MOVES[Path(p).stem]['quality']!='rough'])


def get_credit(key):
    row=MOVES.get(key) or FULL[key]
    return {k:row[k] for k in ['id','source','license','credit','changes']}


def stems(w):
    options=[w,re.sub('(ing|ed|es|s)$','',w),re.sub(r'([a-z])\1(ing|ed)$',r'\1',w)]
    return [x for x in dict.fromkeys(options) if len(x)>2]


@functools.lru_cache(maxsize=1)
def prepared():
    """The words of every clip, made once."""
    out=[]
    for key,r in FULL.items():
        tags=words(r['keywords']+' '+r['kind']+' '+r['source']+' '+r['license'])+(['pair','two','person'] if r['partner'] else [])
        out.append((key,r['source'],words(re.sub(r' · take \d+$','',r['name'])),tuple(dict.fromkeys(tags))))
    return out


def fits(stem,known):
    return stem[0] in known or any(t.startswith(x) for x in stem for t in known)


def search_full(query,limit):
    """Every word must fit the name or the search words. One result for each kind of move, with its number of takes."""
    tokens=[w for w in dict.fromkeys(words(query)) if w not in IGNORE]
    if not tokens:
        return []
    groups={}
    tokens=[stems(w) or [w] for w in tokens]
    for key,source,name,tags in prepared():
        score=0
        for w in tokens:
            if fits(w,name):score+=4
            elif fits(w,tags):score+=1
            else:break
        else:
            group=groups.setdefault((source,tuple(name)),[score-.05*len(name),key,0])
            group[2]+=1
    return [dict(get_credit(k),name=re.sub(r' · take \d+$','',FULL[k]['name']),takes=n,partner=FULL[k]['partner'],
                 files=get_motion(k)['files']) for _,k,n in sorted(groups.values(),key=lambda x:(-x[0],x[1]))[:limit]]


def search_motions(query,limit=10):
    limit=max(1,min(50,limit))
    # The studied clips first: they carry timings and descriptions. Then the rest of the library.
    first=search_studied(query,limit)
    return first+search_full(query,limit-len(first)) if len(first)<limit else first


def search_studied(query,limit=10):
    tokens=set(words(query))-IGNORE
    result=[]
    for key,r in MOVES.items():
        if r['quality']=='rough':continue
        name=set(words(r['name']))
        tags=set(words(r['keywords']+' '+r['license']+' '+r['kind']+' '+r['playback']+' '+r['source']))
        if r['partner']:tags.update(['pair','two'])
        if r['people']=='1':tags.add('alone')
        if key=='cross':tags.update(['punch','combat'])
        desc=set(words(' '.join(get_motion(key)['descriptions'])))
        if not tokens or not tokens<=(name|tags|desc|{key}):continue
        score=4*len(tokens&name)+2*len(tokens&tags)+len(tokens&desc)
        score+=2*(('block' in tokens or 'reaction' in tokens)==key.endswith('_b'))
        score+=int(key=='cross' and 'punch' in tokens)
        result.append((-score,key))
    return [dict(get_credit(k),name=MOVES[k]['name'],partner=MOVES[k]['partner'],path='clips/'+k+'.bvh',local_path=str(ROOT/'clips'/(k+'.bvh')),available_locally=(ROOT/'clips'/(k+'.bvh')).is_file())
            for _,k in sorted(result)[:max(1,min(50,limit))]]


if __name__=='__main__':
    matches=search_motions(' '.join(sys.argv[1:]))
    print(json.dumps(matches,indent=2,ensure_ascii=False) if matches else 'Nothing fits.')
