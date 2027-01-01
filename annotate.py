"""Describe selected adult BVHs using zero-based frames."""
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import bvh
from pairs import endpoint
from trial import HEEL,END,SIDES,length

CREDIT='Kyokushin karate motion capture, CC0. DOI 10.6084/m9.figshare.c.4981073. Retargeted by Jake Vallens.'
FAMILY={1:('punch','tsuki'),2:('front kick','mae geri'),3:('roundhouse kick','mawashi geri'),
        4:('roundhouse kick','mawashi geri'),5:('spinning back kick','ushiro geri')}


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)


def contacts(pose):
    a,r=pose
    result={}
    for side,_ in SIDES:
        foot=side+'Foot'
        toe=side+'Toes'
        height=np.minimum.reduce([a[toe][:,1],(a[toe]+r[toe]@END[toe])[:,1],
                                  (a[foot]+r[foot]@HEEL)[:,1]])
        down=height<=.015
        for i,j in runs(~down):
            if i and j<len(down) and j-i<=3:down[i:j]=True
        result[side.lower()]=[[int(i),int(j-1)] for i,j in runs(down) if j-i>=4]
    return result


def onset(signal,t,threshold):
    # Trace the active run back from its last threshold crossing.
    quiet=np.where(signal[:t+1]<threshold)[0]
    return int(quiet[-1]+1) if len(quiet) and quiet[-1]<t else 0


def answer(pose,response,t,h):
    a,r=pose
    side=response.split()[0].capitalize()
    if 'leg lift' in response:
        v=a[side+'Foot'][:,1]
        return 'lifts the '+side.lower()+' leg',onset(v,t,np.percentile(v,10)+.04)
    if 'arm guard' in response:
        v=a[side+'Hand']-a['Chest']
        delta=length(v-v[t])
        far=np.where(delta[:t]>.12)[0]
        return 'holds the '+side.lower()+' arm near the strike',int(far[-1]+1) if len(far) else 0
    if response=='lean back':
        v=a['Head'][:,2]-a['Hips'][:,2]
        return 'leans back',onset(v,t,v[0]+.04)
    if response.startswith('step'):
        v=abs(a['Hips'][:,2]-a['Hips'][0,2])
        return ('moves back' if response=='step back' else 'moves forward'),onset(v,t,.05)
    return 'stays near the starting position',0


used=set()
def unique(options):
    for option in options:
        if option not in used:
            used.add(option)
            return option
    for suffix in (' and reset', ' in a short exchange', ' in sparring practice'):
        for option in options:
            if option+suffix not in used:
                used.add(option+suffix)
                return option+suffix
    raise ValueError(options)


def describe(d):
    name=d['id']
    pair=name.startswith('pair-')
    ids=[name+'_a',name+'_b'] if pair else [name]
    poses=[]
    for ident in ids:
        with open('clips/'+ident+'.bvh',encoding='utf-8') as stream:
            m=bvh.read(stream)
        poses.append((m.position,m.rotation))
    h=d['hz']
    t=d['frame']
    a,r=poses[0]
    n=len(a['Hips'])
    foot=contacts(poses[0])
    side=d['side']
    key=d['tip']
    lift=land=None
    if key.endswith('Toes'):
        lift=max((j+1 for i,j in foot[side] if j<t),default=None)
        land=min((i for i,j in foot[side] if i>t),default=None)
    speed=length(np.gradient(endpoint(poses[0],key),axis=0))*h
    peak=max(0,t-round(.25*h))
    peak+=int(np.argmax(speed[peak:t+1]))
    wind=onset(speed,peak,max(.45,.18*speed[peak]))
    if lift is not None:wind=min(wind,lift)
    # Estimate return by matching hands and feet relative to the pelvis.
    pose_error=sum(length((a[s+k]-a['Hips'])-(a[s+k][0]-a['Hips'][0]))
                   for s,_ in SIDES for k in ('Hand','Foot'))
    first=min(n-1,max(land or 0,t+round(.27*h)))
    guard=first+int(np.argmin((pose_error+.04*speed)[first:]))
    response,when=answer(poses[1],d['answer'],t,h) if pair else ('',None)
    movement,japanese=FAMILY[d['tech']]
    height=endpoint(poses[0],key)[t,1]
    target=('head' if height>=1.35 else 'chest' if height>=1.08 else
            'belly' if height>=.86 else 'thigh' if height>=.55 else 'shin')
    if pair:
        b=poses[1][0]
        if height>=b['Neck'][t,1]:target='head'
        elif height>=b['Chest'][t,1]-.08:target='chest'
        elif height>=b['Hips'][t,1]-.08:target='belly'
        elif height>=min(b[s+'LowerLeg'][t,1] for s,_ in SIDES):target='thigh'
        else:target='shin'
    action=f'{side} {movement}'
    travel=a['Hips'][t,2]-a['Hips'][0,2]
    opening='Steps in' if travel>.22 else 'Shifts back' if travel<-.12 else 'Stays in place'
    fast=speed.max()>(5 if movement=='punch' else 9)
    tempo='quick' if fast else 'measured'
    tags=[movement,japanese,side,target,'karate','martial arts','combat','fight animation','game']
    if target=='head':tags+=['face','high '+movement]
    if target in ('thigh','shin'):tags+=['low kick'] if movement!='punch' else []
    if pair:
        ans=d['answer']
        limb=ans.split()[0]
        if 'arm guard' in ans:
            reply=f'brings the {limb} arm across to block'
            short=f'{limb} arm block'
            tags+=['block','guard','forearm']
        elif 'leg lift' in ans:
            reply=f'lifts the {limb} shin to check the kick' if movement!='punch' else f'raises the {limb} knee'
            short=f'{limb} leg check' if movement!='punch' else 'raised knee'
            if movement!='punch':tags+=['leg check','block','shin']
        else:
            reply,short={'lean back':('leans away from the strike','lean back'),
              'step back':('steps back as the strike comes in','step back'),
              'step forward':('steps toward the strike','step in'),
              'holds position':('holds position as the strike comes in','steady stance')}[ans]
        response=reply
        tags+=['two person','paired animation','synced','hit reaction',short]
        lead=f'{action.capitalize()} toward the {target}'
        title=unique([f'{lead} with a {short}',f'{short.capitalize()} against a {action} toward the {target}',
                      f'{tempo.capitalize()} {action} and {short}',f'{lead} and recovery'])
        partner_title=unique([f'{short.capitalize()} facing a {action} to the {target}',
                              f'{short.capitalize()} as a {action} comes in at {target} height',
                              f'{short.capitalize()} against a {tempo} {action}'])
        strike=f'One fighter throws a {tempo} {action} toward the {target}. The other {reply}.'
        retreat=a['Hips'][-1,2]-a['Hips'][t,2]
        finish='steps back' if retreat<-.18 else 'comes forward' if retreat>.18 else 'settles into stance'
        lead_side='left' if a['LeftFoot'][0,2]>a['RightFoot'][0,2] else 'right'
        first=f'Starts with the {lead_side} foot forward'
        setup=f'{first}, throws a {movement} with the {side} {"hand" if movement=="punch" else "foot"}, then {finish}.'
        if movement!='punch':
            plant='right' if side=='left' else 'left'
            setup=f'{opening}, swings the {side} leg toward the {target} and {finish}.'
            if lift is not None and land is not None and foot[plant] and any(i<=t<=j for i,j in foot[plant]):
                setup=f'{first}, balances on the {plant} foot through the {movement} and {finish}.'
        scene=f'Paired fight animation for a game or film. A {action} meets a {short}.'
        if ans.startswith('step') or ans=='holds position':
            scene=f'Two fighters at close range. One throws a {movement} and the other {reply}.'
        sentences=[strike,setup,scene]
        reply_lead='left' if b['LeftFoot'][0,2]<b['RightFoot'][0,2] else 'right'
        distance=b['Hips'][-1,2]-b['Hips'][0,2]
        exit_move='gives ground' if distance>.16 else 'moves closer' if distance<-.16 else 'finishes near the starting spot'
        timing='early in the wind-up' if when<=wind else 'as the strike begins' if when<peak else 'just before the closest approach'
        partner_text=[f'{reply.capitalize()} against a {action} at {target} height.',
                      f'Starts with the {reply_lead} foot forward and {exit_move} after the {movement}.',
                      f'The partner {reply} {timing}. The striker then {finish}.']
        if name=='pair-07':
            title='High kick blocked by a raised arm'
            sentences=['One fighter throws a fast right roundhouse kick at head height. The other raises the left forearm to block.',
                       'A kick to the head meets a forearm guard. Both fighters pull back into stance.',
                       'A paired kick and block for a game or film, with a step in and a quick retreat.']
            partner_text[0]='Raises the left arm to block a roundhouse kick to the head and returns to guard.'
        if name in ('pair-36','pair-41','pair-57','pair-73','pair-77'):
            for texts in (sentences,partner_text):texts.append('The mark shows closest approach. Contact is uncertain.')
    else:
        pad=name.startswith('pad')
        use='on a training pad' if pad else 'in the air'
        tags+=['pad','shield','target practice'] if pad else ['solo','shadow boxing','air kick']
        title=unique([f'{action.capitalize()} at {target} height {use}',
                      f'{tempo.capitalize()} {action} {use} at {target} height',
                      f'{target.capitalize()}-height {action} {use}',
                      f'{action.capitalize()} {use} with a {target}-height finish',
                      f'{opening} for a {action} {use} at {target} height'])
        sentences=[f'A fighter practices a {tempo} {action} {use}.',
                   f'{opening}, sends the {side} foot up to {target} height and brings it down.',
                   f'Karate {movement} drill with a tracked pad.' if pad else f'Solo {movement} practice without a partner.']
    timeline=dict(wind_up=wind,foot_off=lift,hit=t,foot_down=land,guard_return=guard,response_start=when)
    note=dict(title=title,files=ids,descriptions=sentences,fps=h,frames=n,timeline=timeline,
              contacts={ident:contacts(p) for ident,p in zip(ids,poses)})
    if 'pad' in d:note['pad']=d['pad']
    if pair:note.update(response=response,partner_title=partner_title,partner_descriptions=partner_text)
    note['tip']=key
    rows=[]
    reason='The timing is a guide. Automatic checks passed. Preview the contact before use.' if d['quality']!='rough' else 'The timing is a guide. Check the contact before use.'
    if d.get('nearest')!=d.get('segment'):reason+=' Nearest segment changed.'
    if d.get('slide',d.get('jump',0)*100)>1.2:reason+=' Check foot slide.'
    if d['tech']==1:reason+=' May include a lead hand movement.'
    if d['quality']=='rough':reason+=' Gap changed by over 3 cm at closest approach.'
    for j,ident in enumerate(ids):
        changes='Cut from a marker recording. Fitted to the standard body with foot and toe corrections.'
        if pair:changes+=' Adjusted spacing and reach.'
        props='training pad' if name.startswith('pad') else 'none'
        row=dict(id=ident,name=partner_title if j else title,
            keywords=', '.join(tags),
            kind='reaction' if j else 'strike',people=len(ids),partner=ids[1-j] if pair else '',
            playback='once',seconds=round((n-1)/h,7),frames=n,fps=h,start_pose='stance',end_pose='recovery',
            props=props,feeling='',method='recorded with markers',source='Kyokushin',original_file='',
            library='Project Motion',license='CC0',credit=CREDIT,changes=changes,quality=d['quality'],hit_frame=t,hit_seconds=t/h,
            striker=ids[0],response=response,grade_reason=reason,notes='motion-notes.json#'+name)
        if pair:row.update(recorded_gap_cm=round(d['recorded']*100,2),standard_gap_cm=round(d['standard']*100,2))
        rows.append(row)
        Path('clips/'+ident+'.credits.txt').write_text('Project Motion · Jake Vallens\n'+CREDIT+'\n'+changes+'\n'+
            ('Play with '+ids[1-j]+' from the same origin.\n' if pair else ''),encoding='utf-8')
    return rows,note


def build(selection):
    used.clear()
    with open('catalog.csv',encoding='utf-8') as f:
        records=[r for r in csv.DictReader(f) if r['source']!='Kyokushin']
    notes_path=Path('motion-notes.json')
    previous=json.loads(notes_path.read_text(encoding='utf-8')) if notes_path.exists() else {}
    notes={r['id']:previous[r['id']] for r in records if r['id'] in previous}
    for d in selection:
        rows,note=describe(d)
        records.extend(rows)
        def difference(x):
            return sum(w*(d[k]!=x[k]) for w,k in [(5,'tech'),(2,'side'),(2,'level'),(1,'answer')])
        others=[x for x in selection if x['id']!=d['id'] and x['id'].split('-')[0]==d['id'].split('-')[0]]
        note['similar']=['clips/'+x['id']+('_a' if x['id'].startswith('pair-') else '')+'.bvh' for x in sorted(others,key=difference)[:3]]
        notes[d['id']]=note
    Path('motion-notes.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with open('catalog.csv','w',encoding='utf-8') as f:
        fields=list(dict.fromkeys(k for r in records for k in r))
        table=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        table.writeheader()
        table.writerows(records)


if __name__=='__main__':
    build(sum([json.loads(Path(p).read_text(encoding='utf-8')) for p in sys.argv[1:]],[]))
