"""Run from any directory with python -I make.py. Stop at the first failure."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(script, **options):
    print('Running', script, flush=True)
    subprocess.run([sys.executable, '-I', script], cwd=ROOT, check=True, **options)


def main():
    # Keep incomplete builds out of the library and out of version control.
    scratch = ROOT/'internal'
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=scratch) as folder:
        stage = Path(folder)
        output = stage/'site'
        env = dict(os.environ, MOTION_OUTPUT=str(output))
        run('test_c3d.py')
        run('test_conversion.py')
        with (stage/'checks.json').open('w',encoding='utf-8') as report:
            run('check.py', stdout=report)
        results = json.loads((stage/'checks.json').read_text(encoding='utf-8'))
        with (ROOT/'catalog.csv').open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        if set(results) != {row['id'] for row in rows}:
            raise ValueError('Check results do not cover the catalog')
        (stage/'catalog.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
        run('test_find.py')
        run('build_site.py', env=env)
        run('test_site.py', env=env)
        site = ROOT/'site'
        if site.is_symlink() or (site.exists() and not (site/'index.html').is_file()):
            raise ValueError('Unexpected site directory')
        previous = stage/'previous'
        if site.exists():
            site.rename(previous)
        try:
            output.rename(site)
        except OSError:
            if previous.exists():
                previous.rename(site)
            raise
        for name in ('checks.json','catalog.json'):
            (stage/name).replace(ROOT/name)
        print(len(rows), 'clips checked. Open site/index.html.')


if __name__ == '__main__':
    main()
