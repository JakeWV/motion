"""Check the portable build without a network connection."""
import base64
import csv
import os
import json
import re
import zipfile
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree

source=Path(__file__).resolve().parent
__import__('sys').path.insert(0,str(source))
root=Path(os.environ.get('MOTION_OUTPUT',source/'site'))
catalog=json.loads((root/'catalog.json').read_text(encoding='utf-8'))
with (root/'catalog.csv').open(encoding='utf-8') as f:
    assert [row['id'] for row in csv.DictReader(f)]==[row['id'] for row in catalog]
assert (root/'packs/starter.zip').is_file()
assert (root/'packs/all.zip').is_file()
assert (root/'player.js').read_text(encoding='utf-8').replace(re.search(r'body.json(\?v=\w+)',(root/'player.js').read_text(encoding='utf-8'))[1],'')==(source/'web/player.js').read_text(encoding='utf-8')
pages=list(root.glob('*.html'))
full=json.loads((root/'library.json').read_text(encoding='utf-8'))['groups'] if (root/'library.json').exists() else []
assert len({g[5] for g in full})==len(full)
assert len(pages)==len(catalog)+4+(6+len(__import__('topics').PAGES)+len(full))*(root/'studied.html').exists()
assert len(ElementTree.parse(root/'sitemap.xml').getroot())==len(pages)-(root/'404.html').exists()
assert len(json.loads((root/'croissant.json').read_text(encoding='utf-8'))['distribution'])==len(catalog)+1


class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        attr=dict(attrs)
        for link in ('href','src'):
            if link in attr:
                dest=attr[link].split('#')[0].split('?')[0]
                if tag=='a' and dest.startswith(('http://','https://')) or dest.startswith('data:'):continue
                if dest.startswith(('packs-full/','full/','https://huggingface.co/','https://zenodo.org/records/')):continue
                if dest.startswith('https://') and tag=='link':dest=dest.split('/motion/')[1] or 'index.html'
                if NOT_FOUND:dest=dest.removeprefix(os.environ.get('MOTION_TOP','/'))
                assert not dest.startswith('/') and (root/dest).exists(),dest
        if tag=='canvas' and attr.get('id')=='strip':
            return
        if tag=='canvas' and attr.get('data-bin'):
            assert (root/attr['data-bin'].split('?')[0]).exists(),attr['data-bin']
        elif tag=='canvas' and attr['data-key'] not in ('result','big'):
            assert (root/'studied'/(attr['data-key']+'.js')).exists()


for path in pages:
    text=path.read_text(encoding='utf-8')
    NOT_FOUND=path.stem=='404'
    Check().feed(text)
    if path.stem=='guide' and not (root/'studied.html').exists():continue
    assert json.loads(re.search(r'ld\+json">(.*?)</script>',text)[1])['@type']==({'ai':'TechArticle','credits':'WebPage','404':'WebPage','all-moves':'CollectionPage','about':'AboutPage','guide':'TechArticle','convert':'WebApplication'}|{t[0]:'CollectionPage' for t in __import__('topics').PAGES}).get(path.stem,'Dataset')
for path in (root/'studied').glob('*.js'):
    key,data=json.loads('['+path.read_text(encoding='utf-8')[9:-2]+']')
    assert key==path.stem and 0<=data['hit']<data['n']
    if key.endswith('-small'):
        full=json.loads('['+(root/'studied'/(key[:-6]+'.js')).read_text(encoding='utf-8')[9:-2]+']')[1]
        def poster(obj):
            stride=174*obj['people']
            start=obj['hit']*stride
            return base64.b64decode(obj['data'])[start:start+stride]
        assert poster(full)==poster(data),key
    assert len(base64.b64decode(data['data']))==174*data['n']*data['people']
    assert not data['pad'] or len(base64.b64decode(data['pad']))==6*data['n']
for path in (root/'packs').glob('*.zip'):
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name=='guide.html':
                assert b'Import a motion' in z.read(name) and b'WHICH' not in z.read(name)
                continue
            assert (root/'files'/name).read_bytes()==z.read(name)
        if path.stem=='starter':
            starter=(source/'starter.txt').read_text(encoding='utf-8').split()
            assert len(set(starter))==30
            assert set(z.namelist())=={'guide.html'}|{k+ext for k in starter for ext in ('.credits.txt','.bvh')}
        if path.stem=='all':
            assert {r['id']+'.bvh' for r in catalog}=={n for n in z.namelist() if n.endswith('.bvh')}
assert len({r['name'] for r in catalog})==len(catalog)
for row in catalog:
    assert json.loads((root/(row['id']+'.json')).read_text(encoding='utf-8'))==row
    assert row['quality']!='rough'
    for name in [row['path'],row['credit_path'],row['page'],row['metadata'],*row['similar']]:
        assert (root/name).is_file(),name
    if 'pad' in row:
        assert (root/row['pad']['file']).is_file()
    assert row['credit'] in (root/row['credit_path']).read_text(encoding='utf-8')
print(len(pages),'pages validated')
titles={}
linked=set()
for path in pages:
    text=path.read_text(encoding='utf-8')
    title=re.search('<title>(.*?)</title>',text)[1]
    about=re.search('name="description" content="(.*?)"',text)
    if path.stem not in ('404',) and (root/'studied.html').exists():
        titles.setdefault(title,[]).append(path.name)
        assert about and 50<=len(__import__('html').unescape(about[1]))<=160,(path.name,about and len(about[1]))
        linked|=set(re.findall(r'href="([^"#?:/]+\.html)',text))
twice={k:v for k,v in titles.items() if len(v)>1}
assert not twice,list(twice.items())[:3]
if titles:
    lost={p.name for p in pages}-linked-{'404.html'}
    assert not lost,('no link leads to',sorted(lost)[:5])
if os.environ.get('MOTION_FULL'):
    import tags,find
    rows=list(csv.DictReader(open(Path(os.environ['MOTION_FULL'])/'catalog.csv',encoding='utf-8')))
    find.FULL={r['id']:r for r in rows}
    wrong=tags.problems(rows,lambda q:find.search_full(q,1))
    assert not wrong,'\n'.join(wrong)
    print('names, search words and',len(tags.EXPECT),'everyday searches are good')
