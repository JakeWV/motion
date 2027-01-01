"""Offline optical marker conversion. Lab Z up, BVH Y up."""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bvh
import c3d
from trial import SIDES, OFFSET, PARENT, END, Y, length

PARTS = {
    'gait': ['C7 T10 CLAV STRN RBAK','ASI PSI','SHO UPA ELB','FRM WRA WRB FIN',
             'THI KNE','TIB ANK','HEE TOE'],
    'push': ['C7 T10 CLAV STRN','FWT BWT','SHO HUM RAD','WRA WRB CAR',
             'KNE KNI','ANE ANI','HEE TOE TAR TARI'],
    'overarm': ['C7 T8 STRN','ASI PSI ILC GT','STS SAA SAI SHO UP1 UP2 UP3 UP4',
                'FR1 FR2 FR3 FR4 5MC 3MC','THI1 THI2 THI3 THI4',
                'SK1 SK2 SK3 SK4','HEL FM2 FM5']
}


def groups(layout):
    torso, waist, *parts = PARTS[layout]
    yield 'Head', 'LFHD RFHD LBHD RBHD'.split()
    yield 'Chest', torso.split()
    yield 'Hips', [s+k for s in 'LR' for k in waist.split()]
    for side,_ in SIDES:
        for joint,keys in zip(['UpperArm','LowerArm','UpperLeg','LowerLeg','Foot'],parts):
            yield side+joint,[side[0]+k for k in keys.split()]


def keys(layout):
    return [k for _,ks in groups(layout) for k in ks]


def subjects(labels,data,aliases=None):
    people={}
    for label,v in zip(labels,data.transpose(1,0,2)):
        who,_,key=label.upper().rpartition(':')
        key=(aliases or {}).get(key,key).replace('LTH1','LTHI1')
        people.setdefault(who,{})[key]=v
    result=[]
    for p in people.values():
        score,layout=max((len(set(keys(k)) & p.keys())/len(keys(k)),k) for k in PARTS)
        if score>=.8:
            result.append((layout,{k:p[k] for k in keys(layout) if k in p}))
    if not result:
        raise ValueError('Unknown layout. Supply a label map for gait, push or overarm.')
    return result


def unit(x):
    return x/np.maximum(length(x)[:,None],1e-10)


def basis(x,y):
    x=unit(x)
    x[length(x)<.5]=[1,0,0]
    z=np.cross(x,y)
    bad=length(z)<1e-8
    if bad.any():
        z[bad]=np.cross(x[bad],np.eye(3)[np.argmin(abs(x[bad]),axis=1)])
    z=unit(z)
    return np.stack([x,np.cross(z,x),z],axis=2)


def apply(r,v):
    return np.einsum('nij,nj->ni',r,v)


def clean(raw,layout,hz):
    p={}
    log=dict(jumps=0,swaps=0,filled=0,missing=0)
    n=len(next(iter(raw.values())))
    if n<3:
        raise ValueError('Too few frames')
    events={}
    for k,v in raw.items():
        a=v.copy()
        a[(a==0).all(1)]=np.nan
        jump=np.flatnonzero(length(np.diff(a,axis=0))>max(.075,24/hz))+1
        for t in jump:
            events.setdefault(t,[]).append(k)
        p[k]=a
    for t,ks in events.items():
        for i,k in enumerate(ks):
            for j in ks[:i]:
                if max(length(p[k][t]-p[j][t-1]),length(p[j][t]-p[k][t-1]))<.03:
                    log['swaps']+=1
            log['jumps']+=1
            if t+1<n and length(p[k][t+1]-p[k][t-1])<.06:
                p[k][t]=np.nan
    obs={}
    for bone,part in groups(layout):
        for k in part:
            if k not in p:
                log['missing']+=n
                continue
            a=p[k]
            good=np.isfinite(a[:,0])
            obs[k]=good
            if good.all():
                continue
            for i,j in np.flatnonzero(np.diff(np.r_[True,good,True])).reshape(-1,2):
                if i and j<n and j-i<=.06*hz:
                    for other in part:
                        if other!=k and other in p and np.isfinite(p[other][i-1:j+1]).all():
                            b=p[other]
                            a[i:j]=b[i:j]+np.linspace(a[i-1]-b[i-1],a[j]-b[j],j-i+2)[1:-1]
                            break
            log['filled']+=int(np.isfinite(a[:,0]).sum()-good.sum())
            log['missing']+=int(np.isnan(a[:,0]).sum())
    return p,obs,log


def knee_prior(p,side,hip,ankle,knee,left):
    """Carry the last observed knee in a moving hip-to-ankle frame."""
    n=len(hip)
    valid=np.ones(n,bool)
    for label in ('KNE','THI'):
        key=side+label
        if key not in p:
            valid[:]=False
        else:
            valid &= np.isfinite(p[key]).all(1)
    if valid.all():
        return knee
    axis=unit(ankle-hip)
    # A wand gives a bend cue even if the lateral joint marker never appears.
    mid=(hip+ankle)*.5
    cues=[]
    for k,w in [('THI',.25),('TIB',.75)]:
        if side+k in p:
            cues.append(p[side+k]-hip-w*(ankle-hip))
    residual=sum(cues)/len(cues) if cues else left*.05
    lateral=left if side=='L' else -left
    bend=residual-.065*lateral
    bend=np.where(np.isfinite(bend),bend,0)
    frame=basis(axis,bend)
    bend-=axis*(bend*axis).sum(1)[:,None]
    fallback=mid+bend*np.minimum(1.6,.29/np.maximum(length(bend),1e-6))[:,None]
    if not valid.any():
        return fallback
    last=np.maximum.accumulate(np.where(valid,np.arange(n),-1))
    local=apply(frame.transpose(0,2,1),knee-mid)
    carried=mid+apply(frame,local[last])
    return np.where(valid[:,None],knee,np.where((last>=0)[:,None],carried,fallback))


def estimate(p,layout):
    # Unobserved joints need a prior for FK. Never count priors as observations.
    def get(k,prior):
        if k not in p:
            return prior
        a=p[k]
        return np.where(np.isfinite(a[:,:1]),a,prior)

    def mean(names,prior=None):
        a=[p[k] for k in names if k in p]
        if not a:
            if prior is None:
                raise ValueError('Missing body segment')
            return prior
        count=sum(np.isfinite(x[:,:1]).astype(int) for x in a)
        m=sum(np.where(np.isfinite(x),x,0) for x in a)/np.maximum(count,1)
        if prior is None and (count==0).any():
            raise ValueError('No torso observations')
        return m if prior is None else np.where(count,m,prior)

    f,b=('FWT','BWT') if layout=='push' else ('ASI','PSI')
    mid=mean([s+k for s in 'LR' for k in (f,b)])
    front=mean(['L'+f,'R'+f],mid)
    back=mean(['L'+b,'R'+b],mid)
    up=np.broadcast_to([0.,0.,1.],mid.shape)
    left=unit(np.cross(up,front-back))
    # A single missing waist marker can be inferred by parallelogram closure.
    def width(k,other):
        return get('L'+k,get('R'+k,mid)+other)-get('R'+k,get('L'+k,mid)-other)
    w=width(f,width(b,left*.22))
    rear=width(b,w)
    front=(get('L'+f,front+w/2)+get('R'+f,front-w/2))/2
    back=(get('L'+b,back+rear/2)+get('R'+b,back-rear/2))/2
    # With one marker the surviving point was itself the mean.
    for s,sign in zip('LR',[1,-1]):
        for name,v,d in [(f,front,w),(b,back,rear)]:
            valid=lambda k: np.isfinite(p[k][:,0]) if k in p else np.zeros(len(mid),bool)
            mask=~valid(s+name)&valid(('L' if s=='R' else 'R')+name)
            v[mask]+=sign*d[mask]/4
    if layout=='gait':
        # No depth cue when a whole row of waist markers is absent.
        for row,opposite,sign in [(f,back,1),(b,front,-1)]:
            absent=~(valid('L'+row)|valid('R'+row))
            estimate=opposite+sign*.16*unit(np.cross(w,up))
            (front if sign==1 else back)[absent]=estimate[absent]
    pelvis=basis(w,front-back)
    x,z,down=pelvis.transpose(2,0,1)
    c7=get('C7',mid+.53*up)
    clav=get('CLAV',get('STRN',c7+.15*z)+.10*up)
    vertical=unit(c7+clav-get('T10',get('T8',c7-.24*up))-get('STRN',clav-.15*up))
    chest=basis(mean(['LSHO'],c7+.18*x)-mean(['RSHO'],c7-.18*x),vertical)
    # Davis et al. (1991), leg length estimated from standing reach.
    reach=np.median(length(front-mean([s+k for s in 'LR' for k in ('ANK','ANE','HEL','HEE')],front-.9*up)))
    leg=np.clip(reach,.65,1.15)
    C=.115*leg-.0153
    # Effective skin offsets from pooled development trials, in meters.
    gait=layout=="gait"
    d=.1288*leg-.04856+(.032 if gait else .007)
    depth=-d*np.cos(.5)+C*np.cos(.314)*np.sin(.5)
    drop=d*np.sin(.5)+C*np.cos(.314)*np.cos(.5)
    span=np.clip(np.median(length(w))/2-C*np.sin(.314),.055,.125)
    if gait:
        # Shrink uncertain surface measurements toward pooled center estimates.
        span=.6*(span-.020)+.4*.081
        drop=.6*(drop-.018)+.4*.09
        depth=.7*depth-.3*.042
    root=front+depth*z+drop*down
    if layout=="push":
        root=mid+.09*down
    neck=(c7+clav)/2
    head=mean('LFHD RFHD LBHD RBHD'.split(),neck+.18*vertical)
    q={'Hips':root,'Neck':neck,'Head':head-.09*vertical}
    q['Spine']=root+.14*(-down)
    q['Chest']=neck-.145*vertical
    rot={'Hips':np.stack([x,-down,z],2),'Chest':chest,
         'Head':basis(mean(['LFHD','LBHD'],head+.08*x)-mean(['RFHD','RBHD'],head-.08*x),
                      mean(['LBHD','RBHD'],head-.1*z)-mean(['LFHD','RFHD'],head+.1*z))}
    # Head x cross backward gives up. Convert to the BVH basis.
    h=rot['Head']
    rot['Head']=np.stack([h[:,:,0],h[:,:,2],-h[:,:,1]],2)
    for side,s in SIDES:
        k=side[0]
        g=lambda name,prior:get(k+name,prior)
        m=lambda names,prior:mean([k+t for t in names.split()],prior)
        hip=root+s*span*x
        sho=g('SHO',neck+s*.18*chest[:,:,0])
        shoulder=sho-.064*vertical-.028*s*chest[:,:,0]
        if layout=="gait":
            axes=basis(clav-sho,vertical)
            shoulder=sho+.030*axes[:,:,0]-.063*axes[:,:,1]-.006*s*axes[:,:,2]
        toe=g('TOE',g('FM2',hip-.84*up+.14*z))
        heel=g('HEE',g('HEL',toe-.20*z))
        if layout=="push":
            knee=m('KNE KNI',(hip+heel)/2)
            ankle=m('ANE ANI',heel+.06*z+.05*up)
            elbow=m('HUM RAD',shoulder-.30*up)
            wrist=m('WRA WRB',elbow-.26*up)
        elif layout=='overarm':
            def cluster(prefix,prior):
                return m(' '.join(prefix+str(i) for i in range(1,5)),prior)
            thigh=cluster('THI',hip-.2*up)
            shin=cluster('SK',heel+.25*up)
            knee=(thigh+shin)*.5-.05*s*x
            ankle=heel+.32*(toe-heel)+.05*up
            arm=cluster('UP',shoulder-.16*up)
            fore=cluster('FR',arm-.23*up)
            elbow=arm+.14*unit(arm-shoulder)
            hand=m('3MC 5MC',fore-.16*up)
            wrist=hand+.09*unit(fore-hand)
        else:
            def chord(origin,marker,wand,radius):
                plane=basis(origin-marker,wand-marker)
                u=np.minimum(.95,radius/np.maximum(length(origin-marker),.001))[:,None]
                return marker+radius*(u*plane[:,:,0]-np.sqrt(1-u*u)*plane[:,:,1])
            ankle_prior=heel+.33*(toe-heel)+.04*up
            kn=g('KNE',(hip+ankle_prior)/2+.06*s*x+.08*z)
            knee=chord(hip,kn,g('THI',kn+.15*up+.05*s*x),.056)
            an=g('ANK',ankle_prior+.04*s*x)
            ankle=chord(knee,an,g('TIB',an+.15*up+.04*s*x),.040)
            el=g('ELB',g('UPA',shoulder-.15*up)*2-shoulder)
            hand=m('WRA WRB',g('FIN',g('FRM',el-.2*up)))
            axis=unit(np.cross(shoulder-el,hand-el))*s
            elbow=el-.036*axis+.005*unit(shoulder-el)
            wrist=hand+.033*s*unit(np.cross(g('WRA',hand)-hand,elbow-hand))
            if k+'WRA' not in p or k+'WRB' not in p:
                wrist=.55*hand+.45*(elbow+.26*unit(g('FIN',hand)-elbow))
            knee=knee_prior(p,k,hip,ankle,knee,x)
            if k+'TOE' not in p:
                toe=heel+.21*unit(ankle-heel+.05*unit(ankle-knee))
        q.update({side+'UpperLeg':hip,side+'LowerLeg':knee,side+'Foot':ankle,
                  side+'Toes':toe,side+'UpperArm':shoulder,side+'LowerArm':elbow,
                  side+'Hand':wrist,side+'Shoulder':q['Chest']+chest@OFFSET[side+'Shoulder']})
        rot[side+'Foot']=basis(np.cross(ankle-heel,toe-heel),np.cross(toe-heel,np.cross(ankle-heel,toe-heel)))
        rot[side+'Hand']=basis(s*(m('FIN CAR 3MC',wrist+.1*unit(wrist-elbow))-wrist),elbow-wrist)
    return q,rot


def aim(vector,reference,hint):
    """Map a rest offset to a measured ray, keeping a second axis near hint."""
    axis=np.eye(3)[np.argmin(abs(reference))]
    rest=basis(reference[None],axis[None])[0]
    return basis(vector,hint)@rest.T


def pose(q,seed,offset):
    r=seed.copy()
    a={'Hips':q['Hips']}
    def place(child,hint=None):
        parent=PARENT[child]
        if hint is not None:
            r[parent]=aim(q[child]-a[parent],offset[child],hint)
        a[child]=a[parent]+r[parent]@offset[child]
    place('Spine')
    place('Chest',r['Chest'][:,:,0])
    place('Neck')
    place('Head',r['Head'][:,:,0])
    for side,s in SIDES:
        place(side+'Shoulder')
        place(side+'UpperArm',r['Chest'][:,:,1])
        place(side+'LowerArm',r['Chest'][:,:,1])
        place(side+'Hand',r[side+'Hand'][:,:,1])
        place(side+'UpperLeg')
        place(side+'LowerLeg',r['Hips'][:,:,0])
        place(side+'Foot',r[side+'Foot'][:,:,0])
        place(side+'Toes',r[side+'Foot'][:,:,0])
        r[side+'Toes']=r[side+'Foot'].copy()
    return a,r


def swing(old,new):
    """Shortest rotation between rays, for small IK corrections."""
    x,y,z=np.cross(unit(old),unit(new)).T
    zero=np.zeros_like(x)
    k=np.stack([zero,-z,y,z,zero,-x,-y,x,zero],1).reshape(-1,3,3)
    cosine=(unit(old)*unit(new)).sum(1)
    return np.eye(3)+k+(k@k)/np.maximum(1+cosine,.001)[:,None,None]


def reach(a,r,chain,goal,mask):
    """Bend a three-link chain without changing lengths or adding roll."""
    if not mask.any():
        return
    old=[a[k][mask] for k in chain]
    rays=np.diff(old,axis=0)
    sizes=length(rays)[...,None]
    p=old.copy()
    for _ in range(8):
        p[-1]=goal[mask]
        for i in (2,1):
            p[i]=p[i+1]+sizes[i]*unit(p[i]-p[i+1])
        for i in range(3):
            p[i+1]=p[i]+sizes[i]*unit(p[i+1]-p[i])
    for i,k in enumerate(chain[:-1]):
        rotation=swing(rays[i],p[i+1]-p[i])
        r[k][mask]=rotation@r[k][mask]
        a[chain[i+1]][mask]=p[i+1]
    r[chain[-1]][mask]=rotation@r[chain[-1]][mask]


def follow_fast_toes(a,r,q,hz):
    for side,_ in SIDES:
        chain=[side+k for k in ('UpperLeg','LowerLeg','Foot','Toes')]
        toe=chain[-1]
        v=length(np.gradient(q[toe],axis=0))*hz
        weight=np.clip((v-1)/3,0,1)
        weight=weight**2*(3-2*weight)
        delta=q[toe]-a[toe]
        weight*=np.minimum(1,.035/np.maximum(length(delta),1e-6))
        reach(a,r,chain,a[toe]+delta*weight[:,None],weight>0)


def level_head(r):
    """A head band often sits tipped back, and the head with it. People look ahead on average, so take out a constant backward tilt.

    Only a tilt of more than 8 degrees in upright moments counts. Returns the degrees turned."""
    upright=r['Chest'][:,2,1]>.94
    if upright.sum()<10:
        return 0
    tilt=float(np.degrees(np.median(np.arcsin(np.clip(r['Head'][upright,2,2],-1,1)))))
    if tilt<8:
        return 0
    turn=min(tilt+2,35)
    c,s=np.cos(np.radians(turn)),np.sin(np.radians(turn))
    r['Head']=r['Head']@np.array([[1,0,0],[0,c,-s],[0,s,c]])
    return round(turn)


def fit(raw,layout,hz,standard=False):
    p,obs,log=clean(raw,layout,hz)
    if layout=='gait':
        n=len(next(iter(raw.values())))
        longest=0
        for k in keys(layout):
            missing=np.isnan(p[k][:,0]) if k in p else np.ones(n,bool)
            gaps=np.flatnonzero(np.diff(np.r_[False,missing,False])).reshape(-1,2)
            if len(gaps):
                longest=max(longest,int(np.max(gaps[:,1]-gaps[:,0])))
        log['long_gap']=longest>hz*.06
    q,seed=estimate(p,layout)
    offsets=OFFSET.copy()
    if not standard:
        for k,parent in PARENT.items():
            if parent and not k.endswith('Shoulder'):
                size=np.median(length(q[k]-q[parent]))
                offsets[k]=OFFSET[k]*np.clip(size/length(OFFSET[k]),.55,1.5)
    a,r=pose(q,seed,offsets)
    # Whole-trial local marker coordinates. One damped least-squares translation
    # per segment with joint priors, followed by projection to fixed lengths.
    err=[]
    target=q.copy()
    for bone,part in groups(layout):
        residual=0
        weight=0
        for k in part:
            if k not in p or not obs[k].any():
                continue
            local=apply(r[bone].transpose(0,2,1),p[k]-a[bone])
            center=np.median(local[obs[k]],axis=0)
            delta=local-center
            residual=residual+np.where(obs[k][:,None],delta,0)
            weight=weight+obs[k][:,None].astype(float)
            err.append(length(delta[obs[k]]))
        if isinstance(weight,np.ndarray):
            target[bone]=q[bone]+apply(r[bone],residual/(weight+8))
    for side,_ in SIDES:
        foot=side+'Foot'
        toe=side+'Toes'
        low=q[toe][:,2]<np.percentile(q[toe][:,2],10)+.015
        slow=length(np.gradient(q[toe],axis=0))*hz<.15
        target[foot][1:]+=.12*(low&slow)[1:,None]*(q[toe][:-1]-q[toe][1:])
        for start,middle,end,limit in [('UpperLeg','LowerLeg','Foot',155),('UpperArm','LowerArm','Hand',165)]:
            u,v,w=[target[side+k] for k in (start,middle,end)]
            # Bound maximum flexion in the observed bend plane.
            direction=unit(v-u)
            ray=unit(w-v)
            mask=(direction*ray).sum(1)<np.cos(np.radians(limit))
            if mask.any():
                angle=np.radians(limit)
                ortho=basis(direction,ray)[:,:,1]
                w[mask]=(v+length(w-v)[:,None]*(np.cos(angle)*direction+np.sin(angle)*ortho))[mask]
    a,r=pose(target,seed,offsets)
    if layout=='gait' and not standard:
        follow_fast_toes(a,r,q,hz)
    log['head_turned']=level_head(r)
    log['marker95']=round(float(np.percentile(np.concatenate(err),95)*100),2)
    log['joint95']=round(float(np.percentile([length(a[k]-q[k]) for k in q],95)*100),2)
    log['loss']=round(100*log['missing']/(len(a['Hips'])*len(keys(layout))),3)
    return a,r,offsets,log


def grade(log):
    issues=[]
    if log['missing']:
        issues.append(f"{log['missing']} unresolved samples")
    if log['swaps'] or log['jumps']:
        issues.append(f"{log['jumps']} jumps, {log['swaps']} possible swaps")
    for key,label,threshold in [('marker95','marker fit',3),('joint95','joint fit',2)]:
        if log[key]>threshold:
            issues.append(f"{label} exceeds {threshold} cm at p95")
    if log.get('long_gap'):
        issues.append('A marker estimate lasts over 60 ms')
    rough=(log.get('long_gap') or log['loss']>.5 or log['swaps'] or log['jumps']>3 or
           log['marker95']>6 or log['joint95']>5)
    if log['filled']:
        issues.append(f"{log['filled']} short gaps in samples repaired")
    return ('rough' if rough else 'usable' if issues else 'checked',
            '. '.join(issues) or 'Complete tracks and low fit errors')


def alignment(p,layout):
    f='FWT' if layout=='push' else 'ASI'
    for k in (f,'SHO','FHD','BHD','PSI'):
        if 'L'+k in p and 'R'+k in p:
            diff=p['L'+k]-p['R'+k]
            diff=diff[np.isfinite(diff).all(1)]
            if len(diff):
                left=np.median(diff[:10],axis=0)
                left[2]=0
                if length(left)>.04:
                    left/=length(left)
                    up=np.array([0.,0.,1.])
                    return np.stack([left,up,np.cross(left,up)])
    raise ValueError('Cannot establish heading')


def paired(people,person,hz,details=None):
    from pairs import detect,adjust_pair,standard_pose,floor_pose
    standard=[standard_pose(f,p,hz) for f,(_,p) in zip(person,people)]
    for pose in standard:
        floor_pose(pose)
    hit=detect(people,person,hz)
    if hit is None:
        return standard,'No fast approach found'
    adjust_pair(standard,hit,hz)
    if details is not None:
        details.update(hit)
    return standard,(f"Frame {hit['frame']}, actor {hit['actor']+1}, {hit['tip']}, "
                     f"nearest segment gap {100*hit['recorded']:.2f} cm recorded, "
                     f"{100*hit['standard']:.2f} cm standard")


def convert(data,out,aliases=None,cut=False):
    labels,x,hz=c3d.read(data)
    people=subjects(labels,x,aliases)
    mat=alignment(people[0][1],people[0][0])
    rows=[]
    person=[fit(p,k,hz) for k,p in people]
    pair=''
    hit={}
    window=slice(0,len(x))
    if len(people)==2 and all(k=='gait' for k,_ in people):
        standard,pair=paired(people,person,hz,hit)
    else:
        # Bone lengths differ from the performer's, so carry the pose and grade the performer's own fit.
        from pairs import standard_pose,floor_pose
        standard=[standard_pose(f,p,hz) for f,(_,p) in zip(person,people)]
        for pose in standard:
            floor_pose(pose)
    if cut:
        if not hit:
            raise ValueError('No paired strike detected')
        from pairs import hit_window
        window=hit_window(person,hit,hz)
    for mode,poses in [('person',person),('standard',standard)]:
        for i,(a,r,o,log) in enumerate(poses):
            quality,reason=grade(log)
            if hit and hit['error']>.03:
                quality='rough'
                reason+='. Contact gap changed by over 3 cm'
            name=mode+('_a' if i==hit.get('actor') else '_b') if cut else f'{mode}-{i+1}'
            out.mkdir(exist_ok=True,parents=True)
            bvh.write(out/(name+'.bvh'),PARENT,o,END,a['Hips'][window]@mat.T,
                      {k:mat@v[window] for k,v in r.items()},fps=hz)
            rows.append(dict(output=name,layout=people[i][0],fps=hz,frames=window.stop-window.start,
                             hit_frame=hit['frame']-window.start if hit else '',
                             quality=quality,reason=reason,**log,approach=pair))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--hit',action='store_true',help='Cut one paired approach with the striker first')
    parser.add_argument('--map',type=Path)
    args=parser.parse_args()
    aliases={}
    if args.map:
        for line in args.map.read_text(encoding='utf-8').splitlines():
            if line.strip():
                a,b=line.upper().split()
                aliases[a]=b
    files=sorted(p for p in args.input.rglob('*') if p.suffix.lower()=='.c3d') if args.input.is_dir() else [args.input]
    if not files:
        parser.error('No C3D input')
    args.out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for i,path in enumerate(files,1):
        try:
            with path.open('rb') as stream:
                result=convert(stream.read((256<<20)+1),args.out/str(i),aliases,args.hit)
        except (ValueError,OSError) as e:
            result=[dict(quality='rough',reason=str(e) if isinstance(e,ValueError) else 'File error')]
        for row in result:
            rows.append(dict(trial=i,**row))
            print(i,row['quality'],row['reason'])
    with (args.out/'catalog.csv').open('w',encoding='utf-8') as f:
        table=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        table.writeheader()
        table.writerows(rows)


if __name__=='__main__':
    main()
