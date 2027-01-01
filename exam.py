"""Fixed split by trial. No reference channels passed to fit."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from c3d2bvh import *
import random, re, zipfile
import multiprocessing as mp

JOINTS=dict(UpperLeg='FEP',LowerLeg='FEO',Foot='TIO',UpperArm='CLO',LowerArm='HUO',Hand='RAO')
NAMES='Hip Knee Ankle Shoulder Elbow Wrist'.split()
pattern=re.compile(r'-S(\d+)-E03-T\d+\.c3d$',re.I)


def trials(path):
    with zipfile.ZipFile(path) as z:
        names=sorted(n for n in z.namelist() if pattern.search(n) and '__MACOSX' not in n)
    random.Random(592).shuffle(names)
    return names


def run(item):
    path,name,index,levels=item
    with zipfile.ZipFile(path) as z:
        labels,x,h=c3d.read(z.read(name))
    results=[]
    people=[]
    fitted=[]
    for who in dict.fromkeys(s.split(':')[0] for s in labels if ':' in s):
        allpts={s.split(':')[-1]:v for s,v in zip(labels,x.transpose(1,0,2)) if s.startswith(who+':')}
        raw={k:allpts[k] for k in keys('gait')}
        order=sorted(raw)
        random.Random(237+index).shuffle(order)
        for count in levels:
            markers={k:v for k,v in raw.items() if k not in order[:count]}
            a,r,o,log=fit(markers,'gait',h)
            errors=np.stack([np.concatenate([length(a[side+joint]-allpts[side[0]+lab])
                               for side,_ in SIDES]) for joint,lab in JOINTS.items()])
            if count==0:
                people.append(('gait',markers))
                fitted.append((a,r,o,log))
                for side,_ in SIDES:
                    w=max(1,round(.012*h))
                    peak=lambda v:np.nanmax(length(v[w:]-v[:-w]))
                    log[side]=abs(peak(a[side+'Toes'])/peak(raw[side[0]+'TOE'])-1)*100
            results.append((count,errors.astype('f')*100,log))
    if len(people)!=2:
        raise ValueError("Expected two marker sets")
    _,description=paired(people,fitted,h)
    approaches=[description]
    return pattern.search(name)[1],results,approaches


def report(data,output):
    rows=[(t,rs) for t,rs,_ in data]
    if output:
        with open(output,'x',encoding='utf-8') as stream:
            table=csv.writer(stream,lineterminator='\n')
            table.writerow(['trial','quality','reason','max_joint_p95_cm','max_speed_change_pct',
                            'nearest_segment','method','source','license'])
            for i,(_,rs,approaches) in enumerate(data,1):
                full=[(v,log) for k,v,log in rs if not k]
                peak=max(log[s] for _,log in full for s,_ in SIDES)
                worst=max(np.nanpercentile(v,95,axis=1).max() for v,_ in full)
                quality,reason=max((grade(log) for _,log in full),
                                   key=lambda pair:['checked','usable','rough'].index(pair[0]))
                if worst>4:
                    quality='rough'
                    reason+='. A joint exceeds 4 cm at p95'
                if peak>2:
                    quality='rough'
                    reason+='. Peak toe speed changed by over 2 percent'
                gaps=[float(x) for x in re.findall(r'(\d+\.\d+) cm',approaches[0])]
                if len(gaps)!=2 or abs(gaps[0]-gaps[1])>3:
                    quality='rough'
                    reason+='. Contact gap outside tolerance or unknown'
                table.writerow([i,quality,reason,round(float(worst),2),round(float(peak),2),
                                *approaches,'recorded with markers','Kyokushin','CC0'])

    speeds=np.array([log[s] for _,rs in rows for k,_,log in rs if not k for s,_ in SIDES])
    print("Peak toe speed change",len(speeds),np.sum(speeds<=2),np.percentile(speeds,[50,95,100]))
    for count in sorted(set(k for _,rs in rows for k,_,_ in rs)):
        for tech in ['all']+sorted(set(t for t,_ in rows)):
            values=np.concatenate([v for t,rs in rows if t==tech or tech=='all' for k,v,_ in rs if k==count],1)
            print(count,tech,values.shape[1],np.isnan(values).sum(),*['/'.join('%.2f'%x for x in v) for v in np.nanpercentile(values,[50,95,100],axis=1).T],flush=True)


if __name__=='__main__':
    path=sys.argv[1]
    names=trials(path)
    exam=sys.argv[2]=='exam'
    chosen=names[60:120] if exam else names[:60][:int(sys.argv[2])]
    levels=[0,1,3,5] if exam or 'drops' in sys.argv else [0]
    with mp.get_context('fork').Pool(4) as pool:
        report(pool.map(run,[(path,n,i,levels) for i,n in enumerate(chosen)]),sys.argv[3] if exam and len(sys.argv)>3 else None)
