"""Find separate strikes and grade candidate windows. Save no source labels."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json, zipfile, multiprocessing as mp, re
import numpy as np
from exam import trials
from c3d2bvh import subjects,fit,grade,c3d
from pairs import nearest,SEGMENTS,adjust_pair,endpoint,standard_pose,floor_pose
from trial import SIDES,HEEL,END,PARENT,length


def events(pp,persons,h,tech,pad=None):
    candidates=[]
    hand=tech==1
    lead=round(.12*h)
    for i,(_,p) in enumerate(pp):
        for side,_ in SIDES:
            key=side+('Hand' if hand else 'Toes')
            tip=p[side[0]+('FIN' if hand else 'TOE')]
            vel=length(np.gradient(tip,axis=0))*h
            n=len(tip)
            peak=np.maximum.reduce([np.roll(vel,j) for j in range(0,lead+1,3)])
            speed=length(tip-np.roll(tip,lead,axis=0))*h/lead
            root=persons[i][0]['Hips']
            if len(pp)==2:
                other=persons[1-i][0]
                gap,seg=nearest(tip,other)
                distance=length(gap)
                closure=length(np.roll(tip,lead,axis=0)-other['Chest'])-length(tip-other['Chest'])
                score=.045*np.minimum(9,speed)+.15*closure+.055*np.minimum(13,peak)-distance
                valid=(distance<(.27 if hand else .40))&(closure>.07)
            elif pad is not None:
                distance=length(tip-pad)
                score=.04*np.minimum(10,speed)+.035*np.minimum(14,peak)-distance
                valid=distance<.45
            else:
                extension=length(tip-root)
                score=extension+.025*speed+.025*np.minimum(13,peak)
                valid=extension>.55
            valid &= (speed>(1.45 if hand else 2.3))&(peak>(2.8 if hand else 4.5))
            if not hand:
                valid &= (tip[:,2]>.34)
            valid[:lead]=False
            valid[-lead:]=False
            for t in np.argsort(-np.where(valid,score,-np.inf)):
                if not valid[t]:break
                if any(abs(t-d['frame'])<.55*h and key==d['tip'] and i==d['actor'] for d in candidates):continue
                d=dict(frame=int(t),actor=i,tip=key,score=float(score[t]),speed=float(peak[t]))
                if len(pp)==2:
                    d.update(recorded=float(distance[t]),segment=SEGMENTS[seg[t]][1])
                candidates.append(d)
    kept=[]
    for d in sorted(candidates,key=lambda d:-d['score']):
        if all(abs(d['frame']-k['frame'])>.70*h for k in kept):
            kept.append(d)
    return sorted(kept,key=lambda d:d['frame'])


def window(poses,d,left,right,h):
    t=d['frame']
    motion=sum(length(np.gradient(endpoint(f,s+k),axis=0))*h
               for f in poses for s,_ in SIDES for k in ('Hand','Toes'))
    def quiet(sign,limit):
        ix=t+sign*np.arange(min(round(.68*h),int(.78*abs(limit-t))),min(round(1.25*h),abs(limit-t))+1)
        return int(ix[np.argmin(motion[ix]+8*abs(abs(ix-t)/h-1))])
    return quiet(-1,left),quiet(1,right)


def slice_poses(poses,sl):
    return [({k:v[sl].copy() for k,v in a.items()},{k:v[sl].copy() for k,v in r.items()},o,log)
            for a,r,o,log in poses]


def evaluate(poses,d,h):
    t=d['frame']
    for pose in poses:
        floor_pose(pose)
    if len(poses)==2:
        adjust_pair(poses,d,h)
    a=poses[d['actor']][0]
    key=d['tip']
    tip=endpoint(poses[d['actor']],key)
    height=tip[t,2]
    d['level']='low' if height<.81 else 'middle' if height<1.23 else 'high'
    d['side']='left' if key.startswith('Left') else 'right'
    d['answer']='none'
    if len(poses)==2:
        b=poses[1-d['actor']][0]
        lift=max(b[s+'Foot'][t,2]-np.percentile(b[s+'Foot'][:,2],10) for s,_ in SIDES)
        axis=(b['Hips'][t]-a['Hips'][t])[:2]
        lean=(b['Head']-b['Hips'])[:,:2]@(axis/max(length(axis),.01))
        if lift>.16:d['answer']='leg lift'
        elif lean[t]-lean[0]>.11:d['answer']='lean back'
        elif d['segment'].endswith(('Hand','Arm')):d['answer']='arm guard'
        else:d['answer']='holds position'
    turn=slip=0
    low=1
    reasons=[]
    for a,r,o,log in poses:
        if grade(log)[0]=='rough':reasons.append('marker fit')
        for k,v in r.items():
            cos=((v[:-1]*v[1:]).sum((1,2))-1)/2
            turn=max(turn,float(np.degrees(np.arccos(np.clip(cos.min(),-1,1)))))
        low=min(low,min(v[:,2].min() for v in a.values()),min((a[k]+r[k]@v)[:,2].min() for k,v in END.items()))
        for s,_ in SIDES:
            for v in (a[s+'Toes'],a[s+'Foot']+r[s+'Foot']@HEEL):
                down=v[:,2]<.006
                slip=max(slip,float(length(np.diff(v,axis=0))[down[:-1]&down[1:]].max(initial=0)))
    if low<-.005:reasons.append('floor')
    if turn>38:reasons.append('abrupt turn')
    if slip>.028:reasons.append('foot slide')
    if d.get('error',0)>.03:reasons.append('gap changed')
    if d.get('recorded',0)>.24:reasons.append('wide gap')
    if min(t,len(tip)-1-t)<.47*h:reasons.append('short recovery')
    if key.endswith('Toes') and max(tip[0,2],tip[-1,2])>.28:reasons.append('foot still raised')
    cost=turn/10+slip*120+d.get('recorded',0)*14+d.get('error',0)*100+abs(len(tip)/h-2)*2
    d.update(quality='rough' if reasons else 'usable',reason=', '.join(sorted(set(reasons))) or 'within cut limits',
             cost=round(float(cost),3),turn=round(turn,2),slide=round(slip*100,2))


def scan(item):
    try:
        return process(item)
    except (KeyError,ValueError) as error:
        return dict(trial=item[2],tech=int(re.search(r'-S(\d+)-E',item[1])[1]),cuts=[],failure=type(error).__name__)


def process(item):
    archive,name,index,cache=item
    tech=int(re.search(r'-S(\d+)-E',name)[1])
    with zipfile.ZipFile(archive) as z:
        labels,x,h=c3d.read(z.read(name))
    pp=subjects(labels,x)
    pad=None
    if '-E02-' in name:
        markers=[v for k,v in zip(labels,x.transpose(1,0,2)) if k.split(':')[-1].lower().startswith('tarcza')]
        if not markers:return dict(trial=index,tech=tech,cuts=[])
        pad=np.mean(markers,axis=0)
    persons=[fit(p,k,h) for k,p in pp]
    std=[standard_pose(f,p,h) for f,(_,p) in zip(persons,pp)]
    cuts=events(pp,persons,h,tech,pad)
    for j,d in enumerate(cuts):
        t=d['frame']
        left=(t+cuts[j-1]['absolute'])//2 if j else 0
        right=(t+cuts[j+1]['frame'])//2 if j+1<len(cuts) else len(x)-1
        start,end=window(persons,d,left,right,h)
        d.update(trial=index,tech=tech,hz=h,start=start,end=end,absolute=t,frame=t-start)
        poses=slice_poses(std,slice(start,end+1))
        evaluate(poses,d,h)
        if pad is not None:
            track=pad[start:end+1]
            if not np.isfinite(track).all():
                d.update(quality='rough',reason='missing pad markers')
            else:
                site=endpoint(poses[0],d['tip'])[t-start]
                raw=pp[0][1][d['tip'][0]+'TOE'][t]
                gap=float(length(site-pad[t]))
                delta=float(length(site-raw))
                d.update(pad_gap=gap,pad_delta=delta,cost=d['cost']+gap*15+delta*20)
                if gap>.38 or delta>.19:d.update(quality='rough',reason='pad reach')
            if d['quality']=='usable':
                np.save(cache/f"{index}-{j}-pad.npy",track,allow_pickle=False)
        if d['quality']=='usable':
            # Only fixed adult poses are cached. No source labels or marker tracks.
            np.save(cache/f"{index}-{j}.npy",np.array([np.column_stack([a['Hips']]+[r[k].reshape(len(a[k]),9) for k in PARENT]) for a,r,_,_ in poses]),allow_pickle=False)
        d['cut']=j
    return dict(trial=index,tech=tech,cuts=cuts)


if __name__=='__main__':
    path,mode,folder=sys.argv[1:]
    cache=Path(folder)
    cache.mkdir(exist_ok=True)
    if mode=='03':
        names=trials(path)
    else:
        with zipfile.ZipFile(path) as z:
            names=sorted(n for n in z.namelist() if re.search(r'-S0[2-5]-E'+mode+r'-T\d+\.c3d$',n,re.I) and '__MACOSX' not in n)
    with mp.get_context('fork').Pool(4) as pool, (cache/'index').open('w',encoding='utf-8') as out:
        for row in pool.imap(scan,[(path,n,i,cache) for i,n in enumerate(names)]):
            print(json.dumps(row),file=out,flush=True)
