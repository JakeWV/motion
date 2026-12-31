"""Independent paired trials and speed checks. Never print subject labels."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exam import JOINTS, trials, keys, fit, length, c3d
import multiprocessing as mp
import zipfile
import numpy as np


def independent(path):
    def identities(name):
        with archive.open(name) as stream:
            labels=c3d.read(stream.read(131072),labels_only=True)
        return {s.upper().split(':')[0] for s in labels if s.upper().endswith(':LASI')}
    original=trials(path)
    with zipfile.ZipFile(path) as archive:
        used=set().union(*(identities(n) for n in original[:120]))
        result=[]
        for n in archive.namelist():
            if '-E04-' not in n or not n.lower().endswith('.c3d') or '__MACOSX' in n:
                continue
            pair=identities(n)
            if len(pair)==2 and pair.isdisjoint(used) and n.replace('-E04-','-E03-') not in original:
                result.append(n)
    return result


def evaluate(item):
    path,n=item
    with zipfile.ZipFile(path) as z:
        labels,x,h=c3d.read(z.read(n))
    errors,speeds=[],[]
    for who in {s.split(':')[0] for s in labels if s.endswith(':LASI')}:
        allpts={s.split(':')[-1]:v for s,v in zip(labels,x.transpose(1,0,2)) if s.startswith(who+':')}
        raw={k:allpts[k] for k in keys('gait')}
        a=fit(raw,'gait',h)[0]
        for s in ('Left','Right'):
            errors.append([length(a[s+j]-allpts[s[0]+lab])*100 for j,lab in JOINTS.items()])
            for w in (1,round(.012*h)):
                peak=lambda v:np.nanmax(length(v[w:]-v[:-w]))*h/w
                v=peak(raw[s[0]+'TOE'])
                speeds.append([w,v,(peak(a[s+'Toes'])/v-1)*100])
    assert len(errors)==4
    return np.concatenate(errors,1),speeds


if __name__=='__main__':
    path=sys.argv[1]
    with mp.get_context('fork').Pool(4) as pool:
        for names in (independent(path),trials(path)[60:120]):
            results=pool.map(evaluate,[(path,n) for n in names])
            values=np.concatenate([r[0] for r in results],1)
            print(len(names),values.shape[1],np.isnan(values).sum(),np.nanpercentile(values,[50,95,100],axis=1).round(2),flush=True)
            d=np.concatenate([r[1] for r in results])
            for w in sorted(set(d[:,0])):
                for threshold in (0,5):
                    a=d[(d[:,0]==w)&(d[:,1]>=threshold),2]
                    print(w,threshold,len(a),sum(abs(a)<=2),np.percentile(abs(a),[50,95,100]).round(3),sum(a< -2),flush=True)
