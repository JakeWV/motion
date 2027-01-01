"""What goes into each ZIP. The website and the pack maker both read this, so a button and its file cannot disagree."""
import re
from collections import OrderedDict
from topics import PAGES,select


def text(r):
    return (r['name']+' '+r['keywords']).lower()


def has(words):
    return lambda r:bool(re.search(words,text(r)))


WORK={'RoboMoCap'}
# A bare GLB holds the same skeleton as the one with a body, so packs leave it out. Single moves have every format.
# The small subject packs come in the two formats most people use: one upload to the archive may hold 100 files.
ALWAYS=('glb-body','fbx')


def formats(pack):
    return ALWAYS+(('bvh','vrma') if pack in {t[0] for t in THEMES} else ())
# name, title, one line, which clips
THEMES=[
 ('fighting-pairs','Fighting, two people','Strikes with blocks and answers, in step',lambda r:r['source']=='Kyokushin' and bool(r['partner'])),
 ('fighting-solo','Fighting, one person','Punches, kicks, blocks, dodges, sword, bow, pistol, spells',
  lambda r:not r['partner'] and r['source'] not in WORK and (r['kind'] in('strike','defend','stance') or has(r'boxing|sword|\bspell|pistol|\bbow ')(r))),
 ('pushed-and-hurt','Pushed and hurt','Shoves, stumbles, falls, deaths, limps',lambda r:not r['partner'] and (r['kind'] in('reaction','hurt') or has(r'\bdeath|\blimp')(r))),
 ('walk-and-run','Walk and run','100 styles, turns, starts and stops',lambda r:r['kind'] in('walk','run') and not r['partner']),
 ('jump-climb-sneak','Jump, climb, sneak','Also parkour, crawling, rolling and swimming',lambda r:r['source'] not in WORK and (r['kind'] in('jump','climb','sneak','acrobatics') or has('swim|crawl|vault')(r))),
 ('dance-and-sport','Dance and sport','Dance, ball games, throws',lambda r:r['kind'] in('dance','sport','throw','catch')),
 ('carry-and-work','Carry and work','Lifting, carrying and moving real objects, alone and together',lambda r:r['source'] in WORK and r['kind'] not in('walk','run','reaction') or r['kind']=='carry'),
 ('everyday-and-social','Everyday and social','Idle, sit, gesture, chores, two-person scenes',lambda r:r['source'] not in WORK and (r['kind'] in('idle','sit','gesture','everyday','other','character') or bool(r['partner']) and r['source']=='CMU')),
 ('zombies-and-creatures','Zombies and creatures','Zombies and people acting as animals',has('zombie|animal|pantomime|monster'))]


def whole(ids,by):
    """Partners always travel together."""
    ids=dict.fromkeys(ids)
    for i in list(ids):
        if by[i]['partner']:
            ids[by[i]['partner']]=None
    return list(ids)


def plan(rows):
    """(packs, pages): pack name to (title, line, clip ids), and subject page to the name of its pack."""
    by={r['id']:r for r in rows}
    packs=OrderedDict((name,(title,line,whole([r['id'] for r in rows if rule(r)],by))) for name,title,line,rule in THEMES)
    lost=set(by)-{i for _,_,ids in packs.values() for i in ids}
    if lost:
        raise SystemExit(f'{len(lost)} clips are in no pack, such as {sorted(lost)[:4]}')
    pages={}
    for key,title,line,pattern,theme in PAGES:
        ids=whole([i for m in select(rows,key,pattern) for i in m[3]],by)
        if not ids:
            raise SystemExit(key+' has no moves')
        # A large page shares the wider pack when it is a big part of it. That pack then takes in every move of the page.
        wide=packs[theme][2]
        if len(ids)>=400 and len(set(ids)&set(wide))>=.45*len(wide):
            wide.extend(i for i in ids if i not in set(wide))
            pages[key]=theme
        elif set(ids)<=set(wide) and len(ids)>=.6*len(wide):
            pages[key]=theme
        else:
            pages[key]=key.replace('-animations','')
            packs[pages[key]]=(title,line,ids)
    return packs,pages
