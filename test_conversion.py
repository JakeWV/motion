"""Synthetic checks for gaps, swap reports, layout selection and FK."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from c3d2bvh import *

t=np.arange(100)/200
a=np.stack([t,t*t,1+t],1)
b=a+[.3,0,0]
p={'LTOE':a.copy(),'LHEE':b}
p['LTOE'][10:14]=np.nan
p['LTOE'][40:70]=np.nan
cleaned,obs,log=clean(p,'gait',200)
assert log['filled']==4 and log['missing']>=30
np.testing.assert_allclose(a[10:14],cleaned['LTOE'][10:14])
assert np.isnan(cleaned['LTOE'][40:70]).all()
assert not obs['LTOE'][11]
a1,b1=a.copy(),b.copy()
a1[50:],b1[50:]=b[50:],a[50:]
assert clean({'LTOE':a1,'LHEE':b1},'gait',200)[2]['swaps']==1
for layout in PARTS:
    names=keys(layout)
    assert subjects(names,np.zeros((3,len(names),3)))[0][0]==layout
try:
    subjects(['unknown'],a[:,None])
    raise AssertionError
except ValueError:
    pass
for offset in list(OFFSET.values())[1:]:
    rotation=aim(a,offset,b)
    np.testing.assert_allclose(rotation@offset,unit(a)*length(offset),atol=1e-10)
    np.testing.assert_allclose(np.linalg.det(rotation),1)

# Recover the last known bend through an internal gap. The second good
# observation after the gap must not leak into the carried pose.
hip=np.zeros((100,3))
ankle=hip+[0,0,-.8]
knee=hip+[.01,.1,-.4]
tracks={'LKNE':knee.copy(),'LTHI':knee+[.06,0,.2]}
tracks['LKNE'][25:60]=np.nan
knee[25:]=[.03,.07,-.4]
carried=knee_prior(tracks,'L',hip,ankle,knee,hip+[1,0,0])
np.testing.assert_allclose(carried[50],knee[24])
np.testing.assert_allclose(carried[60],knee[60])
assert grade(dict(long_gap=True,missing=20,swaps=0,jumps=0,marker95=1,
                  joint95=1,loss=.1,filled=0))[0]=='rough'

from pairs import nearest
body={k:hip.copy() for k in PARENT}
body['Head'][:,2]=1
v,_=nearest(hip+[0,.2,.5],body)
np.testing.assert_allclose(length(v),.2)


def test_brief():
    """A short hold is taken out, a long one stays, and one that touches an end of the clip counts as going on."""
    from pairs import brief
    x=np.zeros(100);x[48:53]=.1
    assert brief(x,100).max()<1e-9
    x=np.zeros(200);x[60:140]=.1
    assert abs(brief(x,100)[100]-.1)<1e-9
    for end in (slice(0,5),slice(95,100)):
        x=np.zeros(100);x[end]=.1
        assert brief(x,100)[0 if end.start==0 else -1]>.09
    for n in (1,2,3,10):
        for hz in (10,250,2000):
            assert brief(np.zeros(n),hz).shape==(n,)


def test_unknown_markers():
    """A file with names we do not know must list them whole, so that a visitor can map them."""
    import json,web_convert
    data=(Path(__file__).resolve().parent/'web/sample.c3d').read_bytes().replace(b'LFHD',b'QFHD').replace(b'LASI',b'QASI')
    report=json.loads(web_convert.run(data,'x')[0])
    names=report.get('labels',[])
    assert report['ok'] or ('QFHD' in names and all(len(n)>1 for n in names)),names[:5]


test_brief()
test_unknown_markers()
