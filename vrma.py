"""Write VRM Animation (.vrma) files from Project Motion BVH. python3 -I vrma.py folder_or_file out

A .vrma is a small binary glTF with a T-pose skeleton, one animation and a table that names the human bones.
Specification: https://github.com/vrm-c/vrm-specification (VRMC_vrm_animation 1.0)
"""
import json,struct,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bvh

HUMAN={'Hips':'hips','Spine':'spine','Chest':'chest','Neck':'neck','Head':'head'}
for s,k in (('Left','left'),('Right','right')):
    HUMAN.update({s+b:k+b for b in ('Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes')})


def quaternion(m):
    """Rotation matrices to unit x y z w, with neighbors on the same side."""
    t=np.stack([1+m[:,0,0]-m[:,1,1]-m[:,2,2],1-m[:,0,0]+m[:,1,1]-m[:,2,2],
                1-m[:,0,0]-m[:,1,1]+m[:,2,2],1+m[:,0,0]+m[:,1,1]+m[:,2,2]],1)
    a,b,c=m[:,2,1]-m[:,1,2],m[:,0,2]-m[:,2,0],m[:,1,0]-m[:,0,1]
    d,e,f=m[:,0,1]+m[:,1,0],m[:,0,2]+m[:,2,0],m[:,1,2]+m[:,2,1]
    options=np.stack([np.stack(v,1) for v in [(t[:,0],d,e,a),(d,t[:,1],f,b),(e,f,t[:,2],c),(a,b,c,t[:,3])]],1)
    q=options[np.arange(len(m)),t.argmax(1)]
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    flip=np.cumprod(np.r_[1,np.where((q[1:]*q[:-1]).sum(1)<0,-1,1)])
    return q*flip[:,None]


def convert(source,out,credit=''):
    """Every frame of the source is kept, so a frame number means the same in all formats."""
    with source.open(encoding='utf-8') as stream:
        m=bvh.read(stream)
    names=list(m.parent)
    children={k:[names.index(c) for c in names if m.parent[c]==k] for k in names}
    blob,views,accessors=bytearray(),[],[]

    def store(data,kind,bounds=False):
        data=np.asarray(data,'<f4')
        views.append(dict(buffer=0,byteOffset=len(blob),byteLength=data.nbytes))
        a=dict(bufferView=len(views)-1,componentType=5126,count=len(data),type=kind)
        if bounds:
            a.update(min=[float(data.min())],max=[float(data.max())])
        blob.extend(data.tobytes())
        accessors.append(a)
        return len(accessors)-1

    count=len(m.position['Hips'])
    clock=store(np.arange(count)*m.dt,'SCALAR',True)
    # The T-pose stands with its feet on the floor.
    def rest(k):
        return m.offset[k]*(m.parent[k] is not None)+(rest(m.parent[k]) if m.parent[k] else 0)
    ground=-min((rest(k)+m.end.get(k,0))[1] for k in names)
    nodes=[]
    for k in names:
        at=m.offset[k] if m.parent[k] else np.array([0,ground,0])
        node=dict(name=k,translation=[float(x) for x in at],rotation=[0,0,0,1])
        if children[k]:
            node['children']=children[k]
        nodes.append(node)
    samplers,channels=[],[]
    for i,k in enumerate(names):
        world=m.rotation[k]
        up=m.parent[k]
        local=m.rotation[up].transpose(0,2,1)@world if up else world
        tracks=[('rotation',store(quaternion(local),'VEC4'))]
        if not up:
            tracks.append(('translation',store(m.position[k],'VEC3')))
        for path,index in tracks:
            samplers.append(dict(input=clock,output=index,interpolation='LINEAR'))
            channels.append(dict(sampler=len(samplers)-1,target=dict(node=i,path=path)))
    doc=dict(asset=dict(version='2.0',generator='Project Motion vrma.py',**({'copyright':credit} if credit else {})),
             extensionsUsed=['VRMC_vrm_animation'],scene=0,scenes=[dict(nodes=[names.index('Hips')])],nodes=nodes,
             animations=[dict(name=source.stem,samplers=samplers,channels=channels)],
             accessors=accessors,bufferViews=views,buffers=[dict(byteLength=len(blob))],
             extensions=dict(VRMC_vrm_animation=dict(specVersion='1.0',humanoid=dict(humanBones={HUMAN[k]:dict(node=i) for i,k in enumerate(names)}))))
    text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    text+=b' '*(-len(text)%4)
    size=12+8+len(text)+8+len(blob)
    out.write_bytes(struct.pack('<4sII',b'glTF',2,size)+struct.pack('<I4s',len(text),b'JSON')+text+
                    struct.pack('<I4s',len(blob),b'BIN\0')+blob)


if __name__=='__main__':
    source,out=map(Path,sys.argv[1:3])
    out.mkdir(parents=True,exist_ok=True)
    files=[source] if source.is_file() else sorted(source.glob('*.bvh'))
    for path in files:
        convert(path,out/(path.stem+'.vrma'))
    print(len(files),'files')
