"""Run the C3D converter on bytes and return plain data. The browser page calls this, and so can a test."""
import base64,io,json,tempfile,zipfile
from pathlib import Path
import numpy as np
import bvh,c3d,c3d2bvh
from trial import PARENT,END,HEEL

PLAIN={'Invalid or unsupported C3D data':'This file is damaged or is not a C3D marker file.',
       'Unknown layout. Supply a label map for gait, push or overarm.':'The marker names in this file are new to the converter. You can match them up below.'}
NOTE='Converted with Project Motion (Jake Vallens). Keep the credit and license of the original recording.\n'

def aliases(text):
    table={}
    for line in (text or '').splitlines():
        part=line.replace('=',' ').upper().split()
        if len(part)==2:
            table[part[0]]=part[1]
    return table

def preview(files):
    """Signed millimeters for the site player, at most two people and 60 frames a second."""
    tracks=[]
    for text in files[:2]:
        m=bvh.read(io.StringIO(text))
        a,r=m.position,m.rotation
        pts=[a[k] for k in PARENT]+[a[k]+r[k]@v for k,v in END.items()]
        pts+=[a[s+'Foot']+r[s+'Foot']@HEEL for s in ('Left','Right')]
        tracks.append(np.stack(pts,axis=1))
    step=int(np.ceil(1/m.dt/60-1e-6))
    n=min(map(len,tracks))
    whole=np.stack([t[:n:step] for t in tracks],axis=1)
    data=whole[:3600]
    # Kept near the middle, so a long walk never leaves the preview's range. The files are not moved.
    data=data-data[0].mean(axis=(0,1))*[1,0,1]
    data=np.clip(np.rint(data*1000),-32000,32000)
    return dict(n=len(data),people=len(tracks),rate=1/m.dt/step,tip=list(PARENT).index('RightHand'),hit=0,pad=False,cut=3600*m.dt*step if len(whole)>3600 else 0,
                data=base64.b64encode(data.astype('<i2').tobytes()).decode())

def run(data,name='motion',names=''):
    """Return (json text, zip bytes). A failure explains itself and lists the marker names in the file."""
    data=bytes(data)
    stem=''.join(c if c.isalnum() or c in '-_' else '-' for c in Path(name).stem)[:60] or 'motion'
    labels=[]
    try:
        labels=c3d.read(data)[0]
        with tempfile.TemporaryDirectory() as folder:
            rows=c3d2bvh.convert(data,Path(folder)/'out',aliases(names))
            text={r['output']:(Path(folder)/'out'/(r['output']+'.bvh')).read_text() for r in rows}
    except (ValueError,OSError,KeyError,IndexError) as e:
        return json.dumps(dict(ok=False,error=PLAIN.get(str(e),str(e)) or type(e).__name__,
                               labels=sorted({l.rpartition(':')[2] for l in labels})[:300],
                               expected=c3d2bvh.keys('gait'))),b''
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in text.items():
            z.writestr(f'{stem}-{k}.bvh',v)
        z.writestr('README.txt',NOTE+'person: the performer\'s own bone lengths\nstandard: the shared Project Motion skeleton\n'
                   +'\n'.join(f"{r['output']}: {r['quality']}. {r['reason']}"+(f". Head band sat tipped back, head levelled by {r['head_turned']} degrees" if r['head_turned'] else '') for r in rows)+'\n')
    keep=['output','layout','fps','frames','quality','reason','head_turned']
    groups=len({l.rpartition(':')[0] for l in labels if ':' in l}) if any(':' in l for l in labels) else 1
    result=dict(ok=True,name=stem,groups=max(groups,len(rows)//2),rows=[{k:(v.item() if hasattr(v,'item') else v) for k,v in r.items() if k in keep} for r in rows],
                files=text,preview=preview([v for k,v in text.items() if k.startswith('standard')]))
    return json.dumps(result),buffer.getvalue()
