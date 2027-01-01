#!/usr/bin/env python3
"""Project Motion: find a human move and fetch just that file.

  python3 motion.py find "zombie walk"                 search by plain words
  python3 motion.py find "two people fight" --people 2 --loop
  python3 motion.py get cmu-13-13 --for blender        fetch one move by its ID
  python3 motion.py get "drunk walk" --for unity       or the best match for some words
  python3 motion.py mcp                                the same for an AI agent, over stdio

One file, Python 3.9 or later, nothing to install. Moves come one at a time from the library's public storage and
stay in a small cache. Every fetch writes the credit you need into MOTION-CREDITS.txt beside the files.
"""
import argparse
import base64
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION='1.0.0'
SITE=os.environ.get('MOTION_SITE','https://jakevallens.com/motion/').rstrip('/')+'/'
CACHE=Path(os.environ.get('MOTION_CACHE') or Path.home()/'.cache')/'motion-library'   # always a folder of its own, because --clear deletes it
FORMATS={'glb-body':'GLB with a body','glb-single':'GLB with a body, one file for each person','fbx-body':'FBX with a body','fbx':'FBX, bones only','bvh':'BVH, bones only',
         'glb':'GLB, bones only','vrma':'VRMA for VRM avatars'}
PROGRAMS={'blender':'glb-body','godot':'glb-body','defold':'glb-single','three':'glb-body','three.js':'glb-body','web':'glb-body','unity':'fbx-body',
          'unreal':'fbx-body','maya':'fbx-body','motionbuilder':'fbx','toonboom':'fbx-body','vrm':'vrma','vrchat':'fbx','python':'bvh'}
START={'bvh':b'HIERARCHY','fbx':b'Kaydara FBX Binary','glb':b'glTF','vrma':b'glTF'}
DAY=24*3600


class Problem(Exception):
    """Something the user can act on. Shown without a traceback."""


# --- reading from the web, with a small cache

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        request(newurl)   # the same rule for where we are sent
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def request(url):
    parts=urllib.parse.urlsplit(url)
    if parts.scheme!='https' and not (parts.scheme=='http' and parts.hostname=='localhost'):
        raise Problem('Refusing an address that is not https: '+url)
    r=urllib.request.Request(url,headers={'User-Agent':'motion-library/'+VERSION})
    token=os.environ.get('HF_TOKEN')
    if token and parts.hostname=='huggingface.co':
        r.add_unredirected_header('Authorization','Bearer '+token)   # never handed on to another server
    return r


WEB=urllib.request.build_opener(Redirect)


def download(url,to,start=b''):
    """Write the file whole or not at all."""
    to.parent.mkdir(parents=True,exist_ok=True)
    handle,part=tempfile.mkstemp(dir=str(to.parent),suffix='.part')
    try:
        with os.fdopen(handle,'wb') as out:
            for attempt in range(4):
                try:
                    with WEB.open(request(url),timeout=60) as r:
                        out.seek(0);out.truncate()
                        shutil.copyfileobj(r,out)
                        size=r.headers.get('Content-Length')
                    if size and int(size)!=out.tell():
                        raise OSError('the download was cut off')
                    break
                except urllib.error.HTTPError as e:
                    if e.code in (401,403,404):
                        raise Problem(f'Not there ({e.code}): {url}')
                    if attempt==3:
                        raise Problem(f'The server answers {e.code}. Try again in a few minutes.')
                    wait=str(e.headers.get('Retry-After') or '')
                    time.sleep(min(30,int(wait) if wait.isdigit() else 2**attempt*2))
                except OSError as e:
                    if attempt==3:
                        raise Problem(f'No connection: {e}')
                    time.sleep(2**attempt)
        if start:
            with open(part,'rb') as f:
                if not f.read(len(start))==start:
                    raise Problem('That is not a motion file: '+url)
        os.chmod(part,0o644)
        os.replace(part,str(to))
    finally:
        if os.path.exists(part):
            os.unlink(part)
    return to


def plain(name):
    """Names from the web become names on this computer, so only plain ones are taken."""
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][\w-]*(/[A-Za-z0-9][\w-]*)*',name,re.ASCII):
        raise Problem('The library list holds a name this tool does not accept.')
    return name


class Library:
    def __init__(self):
        path=CACHE/(re.sub(r'\W+','-',SITE).strip('-')+'.json')
        fresh=path.exists() and time.time()-path.stat().st_mtime<DAY
        if not fresh:
            try:
                download(SITE+'library.json',path,b'{')
            except Problem:
                if not path.exists():
                    raise
                # No connection: yesterday's list still works, and so does every move already fetched.
        data=json.loads(path.read_text(encoding='utf-8'))
        self.version,self.base,self.aliases,self.ignore=plain(data['v']),data['base'],data['aliases'],set(data['ignore'])
        self.moves,self.groups={},[]
        for name,kind,credit,tags,takes,page,note,_ in data['groups']:
            source,license,text,method=data['credits'][credit]
            group=dict(name=name,kind=kind,source=source,license=license,credit=text,method=method,page=SITE+page+'.html',
                       note=note,title=self.words(name),tags=set(self.words(tags+' '+kind+' '+source+' '+license)),takes=[])
            for k,(path_,seconds,_,_,_,people,fps,moment,travel,loop,reach) in enumerate(takes):
                one=re.sub('_a$','',plain(path_))
                take=dict(id=one.split('/')[-1],path=one,take=k+1,seconds=seconds,people=people,fps=fps,moment=moment,
                          loops=bool(loop),travels_m=travel if travel>=.3 else 0.,group=group)
                group['takes'].append(take)
                self.moves[take['id']]=take
            self.groups.append(group)

    def words(self,text):
        return [self.aliases.get(w,w) for w in re.findall('[a-z0-9]+',text.lower())]

    def find(self,query,people=None,loop=False,longest=None,limit=10):
        """Best matches first, one take for each kind of move."""
        asked=[w for w in dict.fromkeys(self.words(query)) if w not in self.ignore]
        if 'loop' in asked:
            loop=True
            asked.remove('loop')

        def fits(w,known):
            stems={w,re.sub('(ing|ed|es|s)$','',w),re.sub(r'([a-z])\1(ing|ed)$',r'\1',w)}
            return w in known or any(k.startswith(s) for s in stems if len(s)>2 for k in known)
        result=[]
        for g in self.groups:
            takes=[t for t in g['takes'] if (not people or t['people']==people) and (not loop or t['loops']) and (not longest or t['seconds']<=longest)]
            if not takes:
                continue
            title=sum(fits(w,g['title']) for w in asked)
            whole=sum(fits(w,g['title']) or fits(w,g['tags']) for w in asked)
            if whole==len(asked):
                # Among equals, a short clip that repeats is the one a game can use at once.
                ready=.3*takes[0]['loops']+.2*(takes[0]['seconds']<=20)
                result.append((title*3+whole+ready-.05*len(g['title']),takes[0],len(takes)))
        result.sort(key=lambda x:-x[0])
        return [(t,n) for _,t,n in result[:limit]]

    def one(self,key):
        move=self.moves.get(re.sub('_[ab]$','',key.strip().split('/')[-1]))
        if not move:
            raise Problem(f'No move has the ID "{key}". Search first.')
        return move


def describe(t,others=1):
    g=t['group']
    d=dict(id=t['id'],name=g['name'],kind=g['kind'],people=t['people'],seconds=t['seconds'],fps=t['fps'],loops=t['loops'],
           travels_m=t['travels_m'],source=g['source'],license=g['license'],method=g['method'],page=g['page']+'#'+t['id'])
    if t['moment'] is not None:
        d['closest_at_s' if t['people']==2 else 'key_moment_s']=t['moment']
    if g['note']:
        d['performer_was_asked_to']=g['note']
    if others>1:
        d['takes_like_this']=others
    return d


def format_named(text):
    text=(text or 'glb-body').lower().strip()
    text=PROGRAMS.get(text,text)
    if text not in FORMATS:
        raise Problem(f'Unknown format "{text}". Use one of: {", ".join(FORMATS)}, or a program: {", ".join(PROGRAMS)}.')
    return text


def files_of(t,fmt):
    """Two people share one file when it has bodies. Otherwise each has a file, to be started on the same frame."""
    end=fmt.split('-')[0]
    fmt={'glb-single':'glb-body'}.get(fmt,fmt)   # made here from the shared file
    names=[t['path']] if t['people']==1 or fmt.endswith('-body') else [t['path']+'_a',t['path']+'_b']
    return [f'{fmt}/{n}.{end}' for n in names]


def one_person(data,which):
    """One of the two people in a GLB, as a GLB of its own. Defold and others read only one skeleton from a file."""
    n=struct.unpack_from('<I',data,12)[0]
    old,body=json.loads(data[20:20+n].decode('utf-8')),data[28+n:]
    nodes=[old['scenes'][0]['nodes'][which]]
    for k in nodes:
        nodes.extend(old['nodes'][k].get('children',[]))
    new={k:v for k,v in old.items() if k not in ('nodes','meshes','skins','materials','accessors','bufferViews','buffers','animations','scenes','scene')}
    place={k:[] for k in ('meshes','skins','materials','accessors','bufferViews')}

    def at(kind,k):
        if k not in place[kind]:
            place[kind].append(k)
        return place[kind].index(k)

    def part(x,**changes):
        return dict(x,**{k:v for k,v in changes.items() if k in x})

    at_node=nodes.index
    new['nodes']=[part(x,children=[at_node(c) for c in x.get('children',[])],mesh='mesh' in x and at('meshes',x['mesh']),skin='skin' in x and at('skins',x['skin'])) for x in (old['nodes'][k] for k in nodes)]
    new['meshes']=[dict(old['meshes'][k],primitives=[part(q,attributes={a:at('accessors',v) for a,v in q['attributes'].items()},indices='indices' in q and at('accessors',q['indices']),
                                                         material='material' in q and at('materials',q['material'])) for q in old['meshes'][k]['primitives']]) for k in place['meshes']]
    new['skins']=[part(x,joints=[at_node(k) for k in x['joints']],skeleton=x.get('skeleton') in nodes and at_node(x['skeleton']),inverseBindMatrices=at('accessors',x['inverseBindMatrices'])) for x in (old['skins'][k] for k in place['skins'])]
    new['materials']=[old['materials'][k] for k in place['materials']]
    new['animations']=[]
    for a in old['animations']:
        channels=[c for c in a['channels'] if c['target']['node'] in nodes]
        new['animations'].append(dict(a,channels=[dict(c,sampler=k,target=dict(c['target'],node=at_node(c['target']['node']))) for k,c in enumerate(channels)],
                                      samplers=[dict(q,input=at('accessors',q['input']),output=at('accessors',q['output'])) for q in (a['samplers'][c['sampler']] for c in channels)]))
    new['accessors']=[part(x,bufferView=at('bufferViews',x['bufferView'])) for x in (old['accessors'][k] for k in place['accessors'])]
    parts,views=b'',[]
    for v in (old['bufferViews'][k] for k in place['bufferViews']):
        start=v.get('byteOffset',0)
        views.append(dict(v,byteOffset=len(parts)))
        parts+=body[start:start+v['byteLength']]
        parts+=bytes(-len(parts)%4)
    new.update(bufferViews=views,buffers=[dict(byteLength=len(parts))],scenes=[dict(old['scenes'][0],nodes=[0])],scene=0)
    text=json.dumps(new,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    text+=b' '*(-len(text)%4)
    return b'glTF'+struct.pack('<III',2,28+len(text)+len(parts),len(text))+b'JSON'+text+struct.pack('<I',len(parts))+b'BIN\0'+parts


def fetch(library,t,fmt,folder):
    folder=Path(folder)
    have=our_list(folder)   # before anything is written
    saved=[]
    for name in files_of(t,fmt):
        kept=CACHE/library.version/name
        if not kept.exists():
            download(library.base+name,kept,START[name.rsplit('.',1)[-1]])
        new={kept.name:kept.read_bytes()}
        if fmt=='glb-single' and t['people']==2:
            new={f'{kept.stem}_{"ab"[k]}.glb':one_person(new[kept.name],k) for k in (0,1)}
        folder.mkdir(parents=True,exist_ok=True)
        for to,data in new.items():
            to=folder/to
            if to.exists() and to.read_bytes()!=data:
                raise Problem(f'{to} exists and is something else. Move it, or choose another folder.')
            to.write_bytes(data)
            saved.append(to)
    write_credits(folder,have,t,saved,fmt in ('glb-body','glb-single','fbx-body'))
    return saved


CREDITS='MOTION-CREDITS.txt'
LIST='motion-credits.json'
OURS='Motions from Project Motion by Jake Vallens'


def our_list(folder):
    """What we wrote here before. A file of the same name that somebody else wrote is never touched."""
    text,path=folder/CREDITS,folder/LIST
    if text.exists() and not text.read_text(encoding='utf-8',errors='replace').startswith(OURS):
        raise Problem(f'{text} was not written by this tool. Choose another folder, so that it stays as it is.')
    if not path.exists():
        return {}
    try:
        have=json.loads(path.read_text(encoding='utf-8'))
        if have['made_by']!=OURS or not isinstance(have['files'],dict):
            raise ValueError
        return have['files']
    except (OSError,ValueError,KeyError,TypeError):
        raise Problem(f'{path} was not written by this tool. Choose another folder, so that it stays as it is.')


def write_credits(folder,have,t,saved,body_in):
    """A list for programs and a text for people, both made new from what is in the folder."""
    g=t['group']
    for f in saved:
        have[f.name]=dict(id=t['id'],name=g['name'],source=g['source'],license=g['license'],credit=g['credit'],page=g['page']+'#'+t['id'],body=body_in)
    have={k:v for k,v in sorted(have.items()) if (folder/k).exists()}
    body=any(v.get('body') for v in have.values())
    (folder/LIST).write_text(json.dumps(dict(made_by=OURS,files=have),indent=1,ensure_ascii=False)+'\n',encoding='utf-8')
    by={}
    for k,v in have.items():
        by.setdefault(v['credit'],[]).append(k)
    (folder/CREDITS).write_text(OURS+', https://jakevallens.com/motion\nCopy the credit of every source into your own credits.\n\n'
                                +'\n\n'.join(c+'\nFiles: '+', '.join(v) for c,v in by.items())
                                +('\n\nMannequin in the GLB and FBX files with a body: Quaternius, CC0, https://quaternius.com, reshaped to fit.' if body else '')+'\n',encoding='utf-8')


# --- for an AI agent: the Model Context Protocol over stdio, one JSON message a line

TEXT={'type':'string'}
TOOLS=[
    dict(name='find_motions',description='Search 8,000+ free human motions (walks, fights for two people, dance, zombies, sport, work, falls, idles) by plain words. Returns IDs, length, people, loop, license. One result for each kind of move.',
         inputSchema=dict(type='object',properties=dict(query=dict(TEXT,description='Plain words, such as "drunk walk" or "roundhouse kick blocked"'),
             people=dict(type='integer',enum=[1,2],description='One person, or two people recorded together'),loop=dict(type='boolean',description='Only moves that repeat without a jump'),
             max_seconds=dict(type='number',description='Longest length'),limit=dict(type='integer',minimum=1,maximum=30)),required=['query'],additionalProperties=False)),
    dict(name='show_motions',description='Look at up to 6 motions before choosing: returns a picture of the key moment of each.',
         inputSchema=dict(type='object',properties=dict(ids=dict(type='array',items=TEXT,minItems=1,maxItems=6)),required=['ids'],additionalProperties=False)),
    dict(name='list_takes',description='All recordings of the same kind of move, with length, loop and travel, to pick the best fitting one.',
         inputSchema=dict(type='object',properties=dict(id=TEXT),required=['id'],additionalProperties=False)),
    dict(name='fetch_motion',description='Download one motion into the project and write its credit to MOTION-CREDITS.txt beside it. Name the program (blender, unity, unreal, godot, defold, three, vrm) or a format ('+', '.join(FORMATS)+'). Two people share one file when the format has a body, except for defold. Otherwise there are two files: same place, same starting frame. Meters, Y up, facing +Z.',
         inputSchema=dict(type='object',properties=dict(id=TEXT,format=dict(TEXT,description='Program or format. Default glb-body.'),folder=dict(TEXT,description='Folder inside the project. Default "motions".')),required=['id'],additionalProperties=False)),
]
ABOUT=('Free human motion for games, films and research. Search with find_motions, look with show_motions, then fetch_motion only what is needed. '
       'Every fetch writes MOTION-CREDITS.txt: tell the user that the credit belongs in their own credits. CMU recordings may be used in products but not resold by themselves.')


def inside(folder):
    """An agent writes only below the folder it works in, or the one the user named in MOTION_FOLDER."""
    here=Path.cwd().resolve()
    root=Path(os.environ['MOTION_FOLDER']).expanduser().resolve() if os.environ.get('MOTION_FOLDER') else Path.home().resolve()/'Motions' if here==Path(here.anchor) or here==Path.home().resolve() else here
    to=(root/(folder or ('' if root!=here else 'motions'))).resolve()
    if to!=root and root not in to.parents:
        raise Problem(f'The folder must be inside {root}. The user can allow another one with MOTION_FOLDER.')
    return to


def call(library,name,a):
    say=lambda x:[dict(type='text',text=x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,indent=1))]
    if name=='find_motions':
        found=library.find(a['query'],a.get('people'),a.get('loop',False),a.get('max_seconds'),max(1,min(30,a.get('limit',10))))
        return say([describe(t,n) for t,n in found] or 'Nothing fits. Try fewer or plainer words.')
    if name=='show_motions':
        out=[]
        for key in a['ids'][:6]:
            t=library.one(key)
            picture=CACHE/library.version/'pictures'/(t['id']+'.webp')
            if not picture.exists():
                download(SITE+'pictures/'+t['id']+'.webp?v='+library.version,picture,b'RIFF')
            out+=say(f"{t['id']}: {t['group']['name']}, {t['seconds']} s")+[dict(type='image',mimeType='image/webp',data=base64.b64encode(picture.read_bytes()).decode())]
        return out
    if name=='list_takes':
        g=library.one(a['id'])['group']
        return say(dict(name=g['name'],takes=[dict(id=t['id'],seconds=t['seconds'],loops=t['loops'],travels_m=t['travels_m']) for t in g['takes'][:200]],total=len(g['takes'])))
    if name=='fetch_motion':
        t,fmt=library.one(a['id']),format_named(a.get('format'))
        saved=fetch(library,t,fmt,inside(a.get('folder')))
        return say(dict(files=[str(p) for p in saved],format=FORMATS[fmt],**describe(t),credit=t['group']['credit'],credits_file=str(saved[0].parent/CREDITS)))
    raise Problem('Unknown tool: '+str(name))


def check(name,a):
    """The client's arguments against the schema, as far as we use it."""
    tool=next((t for t in TOOLS if t['name']==name),None)
    if not tool or not isinstance(a,dict):
        raise Problem('Unknown tool: '+str(name))
    schema=tool['inputSchema']
    for k in schema['required']:
        if k not in a:
            raise Problem(f'{name} needs "{k}"')
    kinds=dict(string=str,integer=int,number=(int,float),boolean=bool,array=list)
    for k,v in a.items():
        want=schema['properties'].get(k)
        if want is None:
            raise Problem(f'{name} has no "{k}"')
        if not isinstance(v,kinds[want['type']]) or isinstance(v,bool)!=(want['type']=='boolean') or want['type']=='array' and not all(isinstance(x,str) for x in v):
            raise Problem(f'"{k}" must be {want["type"]}')


def serve():
    library=None
    out=sys.stdout.buffer
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        try:
            m=json.loads(line.decode('utf-8'))
            if not isinstance(m,dict):
                raise ValueError
        except ValueError:
            out.write(b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}\n')
            out.flush()
            continue
        if 'id' not in m:
            continue
        reply=dict(jsonrpc='2.0',id=m['id'])
        method,p=m.get('method'),m.get('params') if isinstance(m.get('params'),dict) else {}
        if method=='initialize':
            version=p.get('protocolVersion')
            reply['result']=dict(protocolVersion=version if version in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-06-18',
                                 capabilities=dict(tools={}),serverInfo=dict(name='Project Motion',version=VERSION),instructions=ABOUT)
        elif method=='ping':
            reply['result']={}
        elif method=='tools/list':
            reply['result']=dict(tools=TOOLS)
        elif method=='tools/call':
            try:
                check(p.get('name'),p.get('arguments') or {})
                library=library or Library()
                reply['result']=dict(content=call(library,p['name'],p.get('arguments') or {}))
            except Problem as e:
                reply['result']=dict(isError=True,content=[dict(type='text',text=str(e))])
            except Exception as e:
                reply['result']=dict(isError=True,content=[dict(type='text',text=f'Something went wrong: {type(e).__name__}')])
        else:
            reply['error']=dict(code=-32601,message='Method not found')
        out.write(json.dumps(reply).encode()+b'\n')
        out.flush()


# --- for people

def line(t,n=1):
    bits=[f"{t['seconds']:.1f} s",'two people' if t['people']==2 else '','loops' if t['loops'] else '',f"{t['travels_m']} m" if t['travels_m'] else '',t['group']['source']+', '+t['group']['license'],f'{n} takes' if n>1 else '']
    return f"{t['id']:<30} {t['group']['name']}\n{'':<30} {' · '.join(b for b in bits if b)}"


def main(argv=None):
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf-8',errors='replace')
    p=argparse.ArgumentParser(prog='motion',description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    s=p.add_subparsers(dest='do',required=True,metavar='find | get | takes | cache | mcp')
    for name,text in (('find','search by plain words'),('get','fetch moves by ID, or the best match for some words')):
        q=s.add_parser(name,help=text)
        q.add_argument('what',nargs='+')
        q.add_argument('--people',type=int,choices=(1,2))
        q.add_argument('--loop',action='store_true',help='only moves that repeat without a jump')
        q.add_argument('--max-seconds',type=float)
        if name=='find':
            q.add_argument('--limit',type=int,default=10)
            q.add_argument('--json',action='store_true')
        else:
            q.add_argument('--for',dest='format',default='glb-body',metavar='PROGRAM',help='blender, unity, unreal, godot, defold, three, vrm, or a format: '+', '.join(FORMATS))
            q.add_argument('--to',default='motions',metavar='FOLDER')
    s.add_parser('takes',help='all recordings of the same kind of move').add_argument('id')
    s.add_parser('cache',help='show what is kept on this computer').add_argument('--clear',action='store_true')
    s.add_parser('mcp',help='serve an AI agent over stdio')
    a=p.parse_args(argv)
    try:
        if a.do=='mcp':
            serve()
        elif a.do=='cache':
            files=[f for f in CACHE.rglob('*') if f.is_file()] if CACHE.exists() else []
            print(f'{len(files)} files, {sum(f.stat().st_size for f in files)/1e6:.1f} MB in {CACHE}')
            if a.clear and CACHE.exists():
                shutil.rmtree(str(CACHE))
                print('Cleared.')
        else:
            library=Library()
            if a.do=='takes':
                for t in library.one(a.id)['group']['takes']:
                    print(line(t))
            elif a.do=='find':
                found=library.find(' '.join(a.what),a.people,a.loop,a.max_seconds,a.limit)
                print(json.dumps([describe(t,n) for t,n in found],ensure_ascii=False,indent=1) if a.json else '\n'.join(line(t,n) for t,n in found) or 'Nothing fits. Try fewer or plainer words.')
            else:
                fmt=format_named(a.format)
                ids=[w for w in a.what if re.sub('_[ab]$','',w) in library.moves]
                moves=[library.one(w) for w in ids] if len(ids)==len(a.what) else [t for t,_ in library.find(' '.join(a.what),a.people,a.loop,a.max_seconds,1)]
                if not moves:
                    raise Problem('Nothing fits. Try fewer or plainer words.')
                for t in moves:
                    for f in fetch(library,t,fmt,a.to):
                        print(f"{f}   {t['group']['name']}")
                print('Credit: '+str(Path(a.to)/CREDITS))
    except Problem as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        sys.exit(130)


if __name__=='__main__':
    main()
