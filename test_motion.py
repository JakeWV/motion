"""motion.py against a small made-up library on this computer. No internet, standard library only."""
import http.server
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import threading

ROOT=Path(__file__).resolve().parent
work=Path(tempfile.mkdtemp()).resolve()
site=work/'site'
game=work/'game'
(site/'files/bvh/set').mkdir(parents=True)
(site/'files/glb-body/set').mkdir(parents=True)
(site/'pictures').mkdir()
game.mkdir()
seen=[]
busy=[]


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**k):
        super().__init__(*a,directory=str(site),**k)

    def log_message(self,*a):
        pass

    def do_GET(self):
        seen.append((self.path,self.headers.get('Authorization')))
        if busy and self.path.endswith('.bvh'):
            busy.pop()
            self.send_response(503)
            self.send_header('Retry-After','Fri, 01 Jan 2027 20:00:00 GMT')
            self.end_headers()
            return
        if 'short' in self.path:      # says more than it sends
            self.send_response(200)
            self.send_header('Content-Length','9999')
            self.end_headers()
            self.wfile.write(b'HIERARCHY cut')
            return
        super().do_GET()


server=http.server.ThreadingHTTPServer(('localhost',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
address=f'http://localhost:{server.server_port}/'
take=lambda path,people=1,loop=0,seconds=2.:[path,seconds,10,0,0.,people,60.,None,1.,loop,1.]
credit=[['Lab','CC0','Recorded by Ana Żółć, CC0.','recorded with markers']]
groups=[['Zombie walk','walk',0,'undead horror',[take('set/z-1',loop=1)],'zombie',"",16],
        ['Zombie walk, slow and long','walk',0,'undead',[take('set/z-2',seconds=90.)],'zombie-2',"",16],
        ['High kick, opponent blocks','strike',0,'fight karate',[take('set/p-1_a',2),take('set/p-2_a',2)],'kick',"",19],
        ['Broken','other',0,'broken',[take('set/short')],'broken',"",16],
        ['Not a motion','other',0,'page',[take('set/page')],'page',"",16]]
(site/'library.json').write_text(json.dumps(dict(v='abc',base=address+'files/',aliases={'kicks':'kick'},ignore=['a','the'],credits=credit,featured=[],groups=groups)),encoding='utf-8')
for n in ('z-1','z-2','p-1_a','p-1_b'):
    (site/f'files/bvh/set/{n}.bvh').write_text('HIERARCHY '+n)
(site/'files/bvh/set/page.bvh').write_text('<html>sign in</html>')


def glb(people):
    """A GLB with one tiny body per person. Everything of person B has other numbers than that of person A."""
    j=dict(asset=dict(version='2.0',copyright='Made up'),scene=0,scenes=[dict(nodes=[2+3*k for k in range(people)])],nodes=[],meshes=[],skins=[],materials=[],accessors=[],bufferViews=[],animations=[dict(name='p-1',channels=[],samplers=[])])
    body=b''
    for k in range(people):
        first=len(j['accessors'])
        for n in range(5):
            part=bytes([10*k+n])*(3+4*n)
            j['bufferViews'].append(dict(buffer=0,byteOffset=len(body),byteLength=len(part)))
            j['accessors'].append(dict(bufferView=len(j['accessors']),componentType=5121,count=len(part),type='SCALAR'))
            body+=part+bytes(-len(part)%4)
        j['nodes']+=[dict(name='Hips',translation=[k,1,0]),dict(name='Body',mesh=k,skin=k),dict(name='Person_'+'AB'[k],children=[3*k,3*k+1])]
        j['meshes'].append(dict(primitives=[dict(attributes=dict(POSITION=first),indices=first+1,material=k)]))
        j['skins'].append(dict(joints=[3*k],inverseBindMatrices=first+2))
        j['materials'].append(dict(name='Skin_'+'AB'[k]))
        j['animations'][0]['channels'].append(dict(sampler=k,target=dict(node=3*k,path='rotation')))
        j['animations'][0]['samplers'].append(dict(input=first+3,output=first+4))
    j['buffers']=[dict(byteLength=len(body))]
    text=json.dumps(j).encode()
    text+=b' '*(-len(text)%4)
    return b'glTF'+struct.pack('<III',2,28+len(text)+len(body),len(text))+b'JSON'+text+struct.pack('<I',len(body))+b'BIN\0'+body


def unpack(path):
    data=path.read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    assert struct.unpack_from('<I',data,8)[0]==len(data)
    return json.loads(data[20:20+n].decode()),data[28+n:]


(site/'files/glb-body/set/p-1.glb').write_bytes(glb(2))
(site/'files/glb-body/set/z-1.glb').write_bytes(glb(1))
(site/'pictures/z-1.webp').write_bytes(b'RIFF picture')
env=dict(os.environ,MOTION_SITE=address,MOTION_CACHE=str(work/'cache'),HF_TOKEN='secret-token')
env.pop('MOTION_FOLDER',None)


def run(*a,ok=True):
    r=subprocess.run([sys.executable,'-I',str(ROOT/'motion.py'),*a],cwd=str(game),env=env,capture_output=True,text=True,encoding='utf-8')
    assert (r.returncode==0)==ok,(a,r.stdout,r.stderr)
    assert 'Traceback' not in r.stderr and 'secret-token' not in r.stdout+r.stderr,r.stderr
    return r.stdout+r.stderr


# Search: the short loop first, words in any form, filters, and nothing invented.
assert [x['id'] for x in json.loads(run('find','zombie walking','--json'))]==['z-1','z-2']
assert json.loads(run('find','kicks','--people','2','--json'))[0]['takes_like_this']==2
assert 'Nothing fits' in run('find','submarine')
# Fetch: two people are two files without a body, one file with.
run('get','p-1','--for','bvh')
assert {p.name for p in (game/'motions').glob('*.bvh')}=={'p-1_a.bvh','p-1_b.bvh'}
run('get','p-1_a','--for','blender')
text=(game/'motions/MOTION-CREDITS.txt').read_text(encoding='utf-8')
assert 'Ana Żółć' in text and 'Mannequin' in text and (game/'motions/p-1.glb').exists()
# A second fetch comes from the cache. A different file of the same name is never overwritten.
before=len(seen)
run('get','p-1','--for','bvh')
assert len(seen)==before
(game/'motions/z-1.bvh').write_text('my own work')
assert 'something else' in run('get','z-1','--for','bvh',ok=False)
assert (game/'motions/z-1.bvh').read_text()=='my own work'
# Defold reads one person from a file: two people become two files, each with everything of its own and nothing of the other.
run('get','p-1','z-1','--for','defold','--to','defold')
assert sorted(f.name for f in (game/'defold').glob('*.glb'))==['p-1_a.glb','p-1_b.glb','z-1.glb']
assert (game/'defold/z-1.glb').read_bytes()==glb(1)
for k,f in enumerate(('p-1_a.glb','p-1_b.glb')):
    j,body=unpack(game/'defold'/f)
    nodes=j['nodes']
    top=nodes[j['scenes'][0]['nodes'][0]]
    mesh=[nodes[c] for c in top['children'] if 'mesh' in nodes[c]][0]
    hips=j['skins'][mesh['skin']]['joints'][0]
    move=j['animations'][0]
    first=j['meshes'][mesh['mesh']]['primitives'][0]
    used=[first['attributes']['POSITION'],first['indices'],j['skins'][0]['inverseBindMatrices'],move['samplers'][0]['input'],move['samplers'][0]['output']]
    views=[j['bufferViews'][j['accessors'][i]['bufferView']] for i in used]
    assert [body[v['byteOffset']:v['byteOffset']+v['byteLength']] for v in views]==[bytes([10*k+n])*(3+4*n) for n in range(5)]
    assert len(nodes)==3 and top['name']=='Person_'+'AB'[k] and nodes[hips]['translation']==[k,1,0] and move['name']=='p-1' and move['channels'][0]['target']['node']==hips
    assert [m['name'] for m in j['materials']]==['Skin_'+'AB'[k]] and j['asset']['copyright']=='Made up'
assert 'p-1_b.glb' in (game/'defold/MOTION-CREDITS.txt').read_text(encoding='utf-8')
# A project's own credits file is left alone. So is a file with our name that somebody else wrote, and then nothing is added.
mine=game/'credits';mine.mkdir()
(mine/'CREDITS.txt').write_text('Music by Me')
run('get','z-1','--for','bvh','--to','credits')
assert (mine/'CREDITS.txt').read_text()=='Music by Me' and (mine/'MOTION-CREDITS.txt').exists()
for name,text in (('MOTION-CREDITS.txt','Music by Me'),('motion-credits.json','{"mine": 1}'),('motion-credits.json','not json')):
    other=game/('foreign-'+str(abs(hash(text))));other.mkdir()
    (other/name).write_text(text)
    assert 'not written by this tool' in run('get','z-1','--for','bvh','--to',str(other),ok=False)
    assert [f.name for f in other.iterdir()]==[name] and (other/name).read_text()==text
# Half a file and a sign-in page are not motions, and leave nothing behind.
for bad in ('short','page'):
    run('get',bad,'--for','bvh','--to','bad',ok=False)
assert not list((work/'cache').rglob('*.part')) and not (game/'bad').exists()
# The key goes to its own server only.
assert all(a is None for _,a in seen)

# The agent's side.
with subprocess.Popen([sys.executable,'-I',str(ROOT/'motion.py'),'mcp'],cwd=str(game),env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as client:
    def say(method,id=1,**params):
        client.stdin.write(json.dumps(dict(jsonrpc='2.0',id=id,method=method,params=params),ensure_ascii=False).encode()+b'\n')
        client.stdin.flush()
        return json.loads(client.stdout.readline())

    def tool(name,**a):
        return say('tools/call',name=name,arguments=a)['result']
    assert say('initialize',protocolVersion='2025-06-18')['result']['serverInfo']['name']=='Project Motion'
    assert {t['name'] for t in say('tools/list')['result']['tools']}=={'find_motions','show_motions','list_takes','fetch_motion'}
    assert json.loads(tool('find_motions',query='zombie',loop=True)['content'][0]['text'])[0]['id']=='z-1'
    assert tool('show_motions',ids=['z-1'])['content'][1]['type']=='image'
    assert json.loads(tool('list_takes',id='p-1')['content'][0]['text'])['total']==2
    got=json.loads(tool('fetch_motion',id='z-2',format='bvh',folder='assets/moves')['content'][0]['text'])
    assert Path(got['files'][0])==game/'assets/moves/z-2.bvh' and 'Żółć' in got['credit']
    for folder in ('../outside','/etc',str(work)):
        assert tool('fetch_motion',id='z-2',format='bvh',folder=folder)['isError']
    for a in (dict(),dict(query=5),dict(query='x',limit=True),dict(query='x',other=1)):
        assert tool('find_motions',**a)['isError']
    assert tool('no_such_tool')['isError'] and tool('fetch_motion',id='../../etc/passwd')['isError']
    client.stdin.write(b'\xff\xfe not json\n')
    client.stdin.flush()
    assert json.loads(client.stdout.readline())['error']['code']==-32700
    assert say('ping')['result']=={}
    client.stdin.close()
assert not (work/'outside').exists()
# Names from the web that would leave the cache, and lists with other tricks, are refused.
good=(site/'library.json').read_text(encoding='utf-8')
for old,new in (('"abc"','"../../up"'),('set/z-1"','../../../z-1"'),('set/z-1"','/etc/z-1"'),('"abc"','".."')):
    assert old in good
    (site/'library.json').write_text(good.replace(old,new,1),encoding='utf-8')
    env['MOTION_CACHE']=str(work/'tricks');shutil.rmtree(str(work/'tricks'),ignore_errors=True)
    assert 'does not accept' in run('find','zombie',ok=False)
(site/'library.json').write_text(good.replace(address+'files/','file://localhost/etc/'),encoding='utf-8')
shutil.rmtree(str(work/'tricks'),ignore_errors=True)
assert 'not https' in run('get','z-1','--for','bvh','--to','tricks',ok=False)
(site/'library.json').write_text(good,encoding='utf-8')
# Clearing the cache takes our folder and nothing beside it.
env['MOTION_CACHE']=str(work/'shared')
(work/'shared').mkdir();(work/'shared/holiday.jpg').write_bytes(b'photo')
run('get','z-1','--for','bvh','--to','again')
run('cache','--clear')
assert [f.name for f in (work/'shared').iterdir()]==['holiday.jpg']
env['MOTION_CACHE']=str(work/'cache')
# A server that is busy and answers with a date is waited for, not crashed on.
busy.append(1)
env['MOTION_CACHE']=str(work/'busy-cache')
run('get','z-1','--for','bvh','--to','busy')
env['MOTION_CACHE']=str(work/'cache')
server.shutdown()
# With the server gone, the kept list and the kept moves still work.
run('get','z-2','--for','bvh','--to','offline')
print('motion.py: search, fetch, cache, credits, agent, limits: good')
