"""Offline, standard-library motion search."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
NOTES=json.loads((ROOT/'motion-notes.json').read_text())
with (ROOT/'catalog.csv').open() as stream:
    MOVES={r['id']:r for r in csv.DictReader(stream)}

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
IGNORE=set('a an the and to at on in from by with of his her their for this i me show find can you give want need someone somebody person fighter character free commercial use motion motions animation animations animated game games film clip clips bvh file download doing who is does some please my'.split())


def words(s):
    return [ALIASES.get(k,k) for k in re.findall('[a-z0-9]+',s.lower())]


def get_motion(key):
    r=MOVES[key]
    note=NOTES.get(key.split('_')[0],{})
    desc=EXTRA[key] if key in EXTRA else note['partner_descriptions' if key.endswith('_b') else 'descriptions']
    return dict(**r,descriptions=desc,timeline=note.get('timeline',{}),contacts=note.get('contacts',{}).get(key,{}),
                path=f'clips/{key}.bvh',similar=[p for p in note.get('similar',[]) if MOVES[Path(p).stem]['quality']!='rough'])


def get_credit(key):
    return {k:MOVES[key][k] for k in ['id','source','license','credit','changes']}


def search_motions(query,limit=10):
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
    return [dict(get_credit(k),name=MOVES[k]['name'],partner=MOVES[k]['partner'],path='clips/'+k+'.bvh')
            for _,k in sorted(result)[:max(1,min(50,limit))]]


if __name__=='__main__':
    matches=search_motions(' '.join(sys.argv[1:]))
    print(json.dumps(matches,indent=2,ensure_ascii=False) if matches else 'Nothing fits.')
