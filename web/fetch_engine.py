"""Fetch the browser engine once, check it and place it in web/engine. Run: python3 -I web/fetch_engine.py [folder with the two downloads]"""
import base64,hashlib,io,json,sys,tarfile,urllib.request
from pathlib import Path
VERSION='314.0.8'
WHEEL='numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl'
PACK=f'pyodide-{VERSION}.tgz'
SHA512='74Wq1kXOC+CCEzAfxuRAO701nAcCMLjf8NrwvWpu8S41dVMXwXmLQ05dYB+F4e46AdnGo0oq7YHSVUpHsoarLQ=='
URLS={PACK:'https://registry.npmjs.org/pyodide/-/'+PACK,WHEEL:f'https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/{WHEEL}'}
out=Path(__file__).resolve().parent/'engine'

def get(name):
    if len(sys.argv)>1:
        return (Path(sys.argv[1])/name).read_bytes()
    with urllib.request.urlopen(URLS[name],timeout=300) as r:
        return r.read()

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    pack=get(PACK)
    if base64.b64encode(hashlib.sha512(pack).digest()).decode()!=SHA512:
        raise SystemExit('Pyodide checksum mismatch')
    with tarfile.open(fileobj=io.BytesIO(pack)) as t:
        part=lambda n:t.extractfile('package/'+n).read()
        lock=part('pyodide-lock.json')
        for src,dst in [('pyodide.mjs','pyodide.js'),('pyodide.asm.mjs','pyodide.asm.js')]:
            # Plain .js names, because many web servers send .mjs with a type browsers refuse.
            (out/dst).write_bytes(part(src).replace(b'pyodide.asm.mjs',b'pyodide.asm.js').replace(b'//# sourceMappingURL=pyodide.mjs.map',b''))
        for n in ['pyodide.asm.wasm','python_stdlib.zip']:
            (out/n).write_bytes(part(n))
    (out/'pyodide-lock.json').write_bytes(lock)
    wheel=get(WHEEL)
    if hashlib.sha256(wheel).hexdigest()!=json.loads(lock)['packages']['numpy']['sha256']:
        raise SystemExit('NumPy checksum mismatch')
    (out/WHEEL).write_bytes(wheel)
    (out/'LICENSES.txt').write_text(f'''Pyodide {VERSION}, Mozilla Public License 2.0
Source: https://github.com/pyodide/pyodide  License: https://www.mozilla.org/MPL/2.0/
Changed here: two files renamed from .mjs to .js, and the name inside them. web/fetch_engine.py in this project makes the change.
It includes CPython, Python Software Foundation License: https://docs.python.org/3/license.html

NumPy 2.4.6, BSD 3-Clause. Its license text is inside {WHEEL}, folder numpy-2.4.6.dist-info.

Converter: Project Motion, Jake Vallens. See LICENSE in the project.
Sample: artificial markers on the Project Motion skeleton, moved by a hand-animated kick from Quaternius, CC0. No person was measured.
''',encoding='utf-8')
    print(sorted((f.name,f.stat().st_size) for f in out.iterdir()))
