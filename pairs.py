"""Pair alignment and impact measurement in the Z-up capture space."""
import numpy as np
from trial import END, OFFSET, SIDES, HEEL, TOE, length

SEGMENTS=[('Hips','Chest'),('Chest','Neck'),('Neck','Head'),
          ('LeftUpperArm','RightUpperArm'),('LeftUpperLeg','RightUpperLeg')]
for side,_ in SIDES:
    SEGMENTS.extend((side+a,side+b) for a,b in [
        ('UpperArm','LowerArm'),('LowerArm','Hand'),('UpperLeg','LowerLeg'),
        ('LowerLeg','Foot'),('Foot','Toes')])


def nearest(tip,body,t=slice(None)):
    vectors=[]
    for start,end in SEGMENTS:
        ray=body[end][t]-body[start][t]
        d=tip-body[start][t]
        u=(d*ray).sum(-1)/np.maximum((ray*ray).sum(-1),1e-9)
        vectors.append(d-ray*np.clip(u,0,1)[...,None])
    v=np.stack(vectors)
    j=length(v).argmin(0)
    return v[j,np.arange(len(tip))],j


def endpoint(pose,key):
    a,r=pose[:2]
    return a[key]+r[key]@END[key] if key.endswith('Hand') else a[key]


def detect(people,person,hz):
    best=None
    for i,(_,p) in enumerate(people):
        other=person[1-i][0]
        for side,_ in SIDES:
            for joint,label in [('Hand','FIN'),('Toes','TOE')]:
                if side[0]+label not in p:
                    continue
                tip=p[side[0]+label]
                gap,seg=nearest(tip,other)
                lead=max(1,round(.12*hz))
                speed=length(tip-np.roll(tip,lead,axis=0))*hz/lead
                closure=length(np.roll(tip,lead,axis=0)-other['Chest'])-length(tip-other['Chest'])
                # A quick blocking hand can be closer than the attacking foot.
                velocity=length(np.gradient(tip,axis=0))*hz
                peak=np.maximum.reduce([np.roll(velocity,j) for j in range(0,lead+1,3)])
                score=length(gap)-.045*np.minimum(9,speed)-.15*closure-.055*np.minimum(13,peak)
                score[:lead]=np.inf
                score[(speed<1.5)|~np.isfinite(score)]=np.inf
                t=score.argmin()
                if np.isfinite(score[t]) and (best is None or score[t]<best[0]):
                    best=(score[t],dict(frame=int(t),actor=i,tip=side+joint,
                        segment=SEGMENTS[seg[t]][1],recorded=float(length(gap[t]))))
    return best[1] if best else None


def adjust_pair(poses,hit,hz):
    from c3d2bvh import reach,unit
    t,i,key=hit['frame'],hit['actor'],hit['tip']
    a,r=poses[i][:2]
    other=poses[1-i][0]
    axis=unit(((other['Hips'][t]-a['Hips'][t])*[1,1,0])[None])[0]
    tip=endpoint(poses[i],key)
    shifts=np.linspace(-.22,.22,221)
    gaps,_=nearest(tip[t]+shifts[:,None]*axis,other,t)
    target=hit['recorded']
    hit['before']=float(length(gaps[110]))
    # A single change of spacing over the entire take preserves every plant.
    j=np.argmin(abs(length(gaps)-target)+.09*abs(shifts))
    for index,sign in [(i,1),(1-i,-1)]:
        for v in poses[index][0].values():
            v+=sign*axis*shifts[j]*.5
    side='Left' if key.startswith('Left') else 'Right'
    hand=key.endswith('Hand')
    chain=[side+x for x in (('UpperArm','LowerArm','Hand','Tip') if hand else
                            ('UpperLeg','LowerLeg','Foot','Toes'))]
    if hand:
        a[chain[-1]]=endpoint(poses[i],key)
        r[chain[-1]]=r[key].copy()
    v=gaps[j]
    delta=unit(v[None])[0]*np.clip(target-length(v),-.055,.055)
    weight=np.exp(-.5*((np.arange(len(tip))-t)/(.075*hz))**2)
    if not hand:
        heel=a[side+'Foot']+r[side+'Foot']@HEEL
        clearance=np.minimum(a[key][:,2],heel[:,2])
        weight*=np.clip((clearance-.035)/.08,0,1)
    reach(a,r,chain,a[chain[-1]]+weight[:,None]*delta,weight>.001)
    if hand:
        del a[chain[-1]],r[chain[-1]]
    v,j=nearest(endpoint(poses[i],key)[t:t+1],other,t)
    hit.update(standard=float(length(v[0])),nearest=SEGMENTS[j[0]][1])
    hit['error']=abs(hit['standard']-target)


def brief(x,hz,seconds=.25):
    """Remove what lasts shorter than this from a curve that is never below zero, and round the rest.

    A hold that touches the first or last frame counts as going on outside the clip. Many walks begin or end in
    the middle of a step: cutting their hold short lifted the feet by up to 13 cm (539 clips compared, January 2027)."""
    k=max(1,round(hz*seconds)); pad=np.pad(x,k,mode='edge')
    view=np.lib.stride_tricks.sliding_window_view
    low=view(pad,k).min(1)
    kept=view(low,k).max(1)[:len(x)+2]
    kept=kept[(len(kept)-len(x))//2:][:len(x)]
    w=np.hanning(max(3,round(hz*.1)|1)+2)[1:-1]
    h=len(w)//2
    return np.convolve(np.pad(kept,h,mode='edge'),w/w.sum(),'valid')


def standard_pose(person,markers,hz=None):
    """Carry measured rotation onto adult offsets, then solve legs to the floor."""
    from c3d2bvh import unit,basis,swing
    from trial import PARENT
    p,rot,_,log=person
    r={k:v.copy() for k,v in rot.items()}
    a={'Hips':p['Hips'].copy()}
    for k,parent in PARENT.items():
        if parent:
            a[k]=a[parent]+r[parent]@OFFSET[k]
    feet={}
    lifts=[]
    for side,_ in SIDES:
        k=side[0]
        foot=side+'Foot'
        toes=side+'Toes'
        toe=markers.get(k+'TOE',p[toes])
        heel=markers.get(k+'HEE',p[foot]+rot[foot]@HEEL)
        toe=np.where(np.isfinite(toe),toe,p[toes])
        heel=np.where(np.isfinite(heel),heel,p[foot]+rot[foot]@HEEL)
        # Subtract marker height and preserve the lower pivot during toe-off.
        fore=toe.copy()
        rear=heel.copy()
        for v in (fore,rear):
            v[:,2]=np.maximum(0,v[:,2]-np.percentile(v[:,2],5)-.008)
        forward=unit(fore-rear)
        left=unit(np.cross([0,0,1],forward))
        sole=np.stack([left,np.cross(forward,left),forward],2)
        weight=np.clip(1-np.minimum(fore[:,2],rear[:,2])/.16,0,1)[:,None]
        weight=weight**2*(3-2*weight)
        # Blend to the original orientation in flight.
        front=unit(weight*forward+(1-weight)*r[foot][:,:,2])
        lateral=weight*left+(1-weight)*r[foot][:,:,0]
        sole=basis(lateral,np.cross(front,lateral))
        r[foot]=sole
        r[toes]=sole.copy()
        offset=np.clip(.5+(rear[:,2]-fore[:,2])/.04,0,1)[:,None]
        goal=offset*(fore-sole@TOE)+(1-offset)*(rear-sole@HEEL)
        goal[:,2]=-np.minimum((sole@TOE)[:,2],(sole@HEEL)[:,2])
        hip=a[side+'UpperLeg']
        lifts.append(np.where(weight[:,0]>.8,goal[:,2]-a[foot][:,2],-np.inf))
        feet[side]=(weight,goal)
    lift=np.max(lifts,0)
    lift=np.where(np.isfinite(lift),lift,0)
    lift=np.convolve(np.pad(lift,12,mode='edge'),np.ones(25)/25,'valid')
    # Keep planted goals within reach even in a wide stance.
    hold=np.zeros(len(lift))
    for side,_ in SIDES:
        weight,goal=feet[side]
        hip=a[side+'UpperLeg']
        horizontal=length((goal-hip)[:,:2])
        cap=goal[:,2]+np.sqrt(np.maximum(.01,.874**2-horizontal**2))-hip[:,2]
        hold=np.maximum(hold,np.clip(weight[:,0]*2,0,1)*np.maximum(0,lift-cap))
    # At take-off the toe may leave the floor a little early. The body must never be held down and then let go.
    lift=lift-(hold if hz is None else brief(hold,hz))
    for v in a.values():
        v[:,2]+=lift
    for side,_ in SIDES:
        weight,goal=feet[side]
        thigh,shin,foot,toes=[side+k for k in ('UpperLeg','LowerLeg','Foot','Toes')]
        hip,knee,ankle=a[thigh],a[shin],a[foot]
        ray=weight*(goal-ankle)+ankle-hip
        d=np.clip(length(ray),.12,.8749)[:,None]
        direction=unit(ray)
        along=(.44**2-.435**2+d*d)/(2*d)
        # Use the captured bend plane even when the new ankle crosses it.
        pole=basis(direction,np.einsum('nij,nj->ni',swing(ankle-hip,direction),knee-hip))[:,:,1]
        new=hip+direction*along+pole*np.sqrt(np.maximum(0,.44**2-along**2))
        end=hip+direction*d
        r[thigh]=swing(knee-hip,new-hip)@r[thigh]
        r[shin]=swing(ankle-knee,end-new)@r[shin]
        a[shin],a[foot],a[toes]=new,end,end+r[foot]@TOE
    return a,r,OFFSET,log.copy()


def hit_window(person,hit,hz):
    """Find quiet boundaries near one second either side of impact."""
    motion=sum(length(np.gradient(endpoint(f,s+k),axis=0))*hz
               for f in person for s,_ in SIDES for k in ('Hand','Toes'))
    t=hit['frame']
    def quiet(sign):
        ix=t+sign*np.arange(int(.72*hz),int(1.26*hz))
        ix=ix[(ix>=0)&(ix<len(motion))]
        if not len(ix):
            return 0 if sign<0 else len(motion)-1
        return int(ix[np.argmin(motion[ix]+8*abs(abs(ix-t)/hz-1))])
    return slice(quiet(-1),quiet(1)+1)


def floor_pose(pose,up=2,regularize=True):
    """Lift a buried sole by bending the knee, then flex the toe end site."""
    from c3d2bvh import swing,unit,basis
    a,r=pose[:2]
    for side,_ in SIDES:
        thigh,shin,foot,toes=[side+k for k in ('UpperLeg','LowerLeg','Foot','Toes')]
        hip,knee,ankle=a[thigh],a[shin],a[foot]
        bottom=np.minimum.reduce([ankle[:,up],a[toes][:,up],(ankle+r[foot]@HEEL)[:,up]])
        mask=bottom<0
        if mask.any():
            goal=ankle.copy()
            goal[:,up]-=np.minimum(bottom,0)
            ray=goal-hip
            d=np.clip(length(ray),.12,.874999)[:,None]
            direction=unit(ray)
            along=(.44**2-.435**2+d*d)/(2*d)
            pole=basis(direction,knee-hip)[:,:,1]
            new=hip+direction*along+pole*np.sqrt(np.maximum(0,.44**2-along**2))
            end=hip+direction*d
            r[thigh][mask]=(swing(knee-hip,new-hip)@r[thigh])[mask]
            r[shin][mask]=(swing(ankle-knee,end-new)@r[shin])[mask]
            a[shin][mask]=new[mask]
            a[foot][mask]=end[mask]
            a[toes][mask]=(end+r[foot]@TOE)[mask]
        ray=r[toes]@END[toes]
        low=(a[toes]+ray)[:,up]<0
        # Bend about the local lateral axis so the end stops at the floor.
        if low.any():
            from bvh import turn
            y,z=r[toes][:,up,1],r[toes][:,up,2]
            phase=np.arctan2(z,y)
            phase=np.where(phase>np.pi/2,phase-2*np.pi,phase)
            limit=np.arcsin(np.clip(-a[toes][:,up]/(.055*np.maximum(np.hypot(y,z),1e-8)),-1,1))
            angle=np.where(phase>=-np.pi/2,phase-limit,phase+np.pi+limit)
            r[toes][low]=r[toes][low]@turn('X',np.degrees(angle[low]))
    if regularize:stabilize(pose,up)


def second_difference(pose):
    a,r=pose[:2]
    sites=list(a.values())+[a[k]+r[k]@v for k,v in END.items()]
    return max(float(length(np.diff(x,2,axis=0)).max(initial=0)) for x in sites)


def stabilize(pose,up=2):
    """Regularize singular knee planes, reach caps and toe-off after floor IK."""
    from c3d2bvh import swing,unit
    a,r=pose[:2]

    def relax(x):
        y=x.copy()
        for _ in range(10):
            d=np.diff(y,2,axis=0)
            mask=length(d)>.013
            if not mask.any():break
            y[1:-1][mask]+=.3*d[mask]
        return y

    for _ in range(5):
        if second_difference(pose)<.024:break
        shift=relax(a['Hips'])-a['Hips']
        for k in a:
            if not k.endswith(('LowerLeg','Foot','Toes')):a[k]+=shift
        for side,_ in SIDES:
            chain=[side+s for s in ('UpperLeg','LowerLeg','Foot','Toes')]
            for i,k in enumerate(chain):
                offset=END[k] if i==3 else OFFSET[chain[i+1]]
                ray=r[k]@offset
                old=a[k]+ray if i==3 else a[chain[i+1]]
                target=relax(old)
                delta=target-a[k]
                mask=length(delta-ray)>1e-7
                if not mask.any():continue
                if i>=2:
                    # Limit downward pitch before the toe or ball crosses the floor.
                    down=unit(delta)[:,up]
                    bound=-a[k][:,up]/length(offset)
                    clipped=down<bound
                    delta[clipped,up]=0
                    delta[clipped]=unit(delta[clipped])*np.sqrt(np.maximum(0,1-bound[clipped]**2))[:,None]
                    delta[clipped,up]=bound[clipped]
                r[k][mask]=swing(ray[mask],delta[mask])@r[k][mask]
                if i!=3:old[mask]=a[k][mask]+r[k][mask]@offset
    # Restore sole clearance where straightening the knee lowered the ankle.
    depth=np.maximum(0,-np.minimum.reduce([(a[s+'Foot']+r[s+'Foot']@HEEL)[:,up]
                                            for s,_ in SIDES]))
    lift=np.zeros_like(depth)
    for j in np.flatnonzero(depth>.003):
        lo,hi=max(0,j-8),min(len(depth),j+9)
        lift[lo:hi]=np.maximum(lift[lo:hi],depth[j]*np.cos((np.arange(lo,hi)-j)*np.pi/16)**2)
    for v in a.values():
        v[:,up]+=lift
