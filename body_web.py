"""The mannequin and its skeleton for the website's player, and moves as turns of its joints."""
import base64,json
import numpy as np
from trial import PARENT,OFFSET,END,HEEL
from vrma import quaternion
NAMES=list(PARENT)
STRIDE=3+4*len(NAMES)      # signed 16 bit numbers for one person in one picture: place in millimeters, then turns


def track(m):
    """One person: hips and the turn of every joint in the world, one row a frame."""
    place=m.position['Hips']*1000
    turns=[quaternion(m.rotation[k])*32767 for k in NAMES]
    return np.concatenate([place,*turns],1)


def packed(tracks,index,shift=(0,0,0)):
    """Rows of all people side by side, as little endian bytes."""
    rows=[]
    for t in tracks:
        t=t[index].copy()
        t[:,:3]-=np.array(shift)*1000
        rows.append(t)
    return np.clip(np.rint(np.concatenate(rows,1)),-32767,32767).astype('<i2').tobytes()


def mesh(path):
    from body_glb import load_body
    b=load_body(path)
    text=lambda a,kind:base64.b64encode(np.ascontiguousarray(a,kind).tobytes()).decode()
    where=np.array([NAMES.index(k) for k in b['names']])
    faces=np.concatenate(b['parts'])
    weight=np.rint(b['w']*255)
    rest={}
    for k in NAMES:
        rest[k]=np.zeros(3) if PARENT[k] is None else rest[PARENT[k]]+OFFSET[k]
    return json.dumps(dict(parent=[-1 if PARENT[k] is None else NAMES.index(PARENT[k]) for k in NAMES],
                           offset=[(OFFSET[k] if PARENT[k] else np.zeros(3)).round(5).tolist() for k in NAMES],rest=[rest[k].round(5).tolist() for k in NAMES],
                           ends=[[NAMES.index(k),np.round(v,5).tolist()] for k,v in END.items()]+[[NAMES.index(s+'Foot'),np.round(HEEL,5).tolist()] for s in ('Left','Right')],
                           place=text(np.rint(b['p']*10000),'<i2'),normal=text(np.rint(b['n']*127),'i1'),joint=text(where[b['order']],'u1'),weight=text(weight,'u1'),
                           face=text(faces,'<u2'),first=int(len(b['parts'][0])*3)),separators=(',',':'))
