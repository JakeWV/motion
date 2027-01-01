"""Put the free mannequin into a GLB with one or two people. python3 -I body_glb.py body.npz out.glb a.bvh [b.bvh]"""
import json,struct,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bvh
from vrma import quaternion

COLORS=[[(.62,.60,.56),(.80,.29,.11)],[(.72,.22,.07),(.10,.10,.11)]]


def load_body(path):
    b=np.load(path)
    p=b['P'][:,[0,2,1]]*[1,1,-1]            # Z up to Y up, facing +Z
    names=[str(k) for k in b['K']]
    face=b['F']
    n=np.zeros_like(p)
    cross=np.cross(p[face[:,1]]-p[face[:,0]],p[face[:,2]]-p[face[:,0]])
    for i in range(3):
        np.add.at(n,face[:,i],cross)
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    order=np.argsort(-b['W'],axis=1)[:,:4]
    w=np.take_along_axis(b['W'],order,1)
    return dict(p=p,n=n,names=names,order=order,w=w/w.sum(1,keepdims=True),parts=[face[b['M']==k] for k in range(2)])


def write(out,sources,body,credit=''):
    """Every frame of the source is kept, so a frame number means the same in all formats."""
    motions=[bvh.read(open(s,encoding='utf-8')) for s in sources]
    blob,views,accessors=bytearray(),[],[]

    def store(data,kind,typ,component=5126,target=None,bounds=False):
        data=np.ascontiguousarray(data,typ)
        while len(blob)%4:
            blob.append(0)
        v=dict(buffer=0,byteOffset=len(blob),byteLength=data.nbytes)
        if target:
            v['target']=target
        views.append(v)
        a=dict(bufferView=len(views)-1,componentType=component,count=len(data) if kind!='SCALAR' else data.size,type=kind)
        if bounds:
            f=data.reshape(len(data),-1)
            a.update(min=[float(x) for x in f.min(0)],max=[float(x) for x in f.max(0)])
        blob.extend(data.tobytes())
        accessors.append(a)
        return len(accessors)-1

    joints=list(motions[0].parent)
    where=np.array([joints.index(k) for k in body['names']])
    shared=dict(POSITION=store(body['p'],'VEC3','<f4',target=34962,bounds=True),NORMAL=store(body['n'],'VEC3','<f4',target=34962),
                JOINTS_0=store(where[body['order']].astype('u1'),'VEC4','u1',5121,34962),WEIGHTS_0=store(body['w'],'VEC4','<f4',target=34962))
    index=[store(f.reshape(-1),'SCALAR','<u2',5123,34963) for f in body['parts']]
    m=motions[0]
    if any(len(x.position['Hips'])!=len(m.position['Hips']) or abs(x.dt-m.dt)>1e-6 for x in motions):
        raise ValueError('The two people must have the same length and frame rate')
    rest={}
    for k in joints:
        rest[k]=np.zeros(3) if m.parent[k] is None else rest[m.parent[k]]+m.offset[k]
    bind=np.tile(np.eye(4),(len(joints),1,1))
    bind[:,3,:3]=[-rest[k] for k in joints]      # column-major in the file
    inverse=store(bind.reshape(-1,16),'MAT4','<f4')
    nodes,meshes,materials,skins,samplers,channels,roots=[],[],[],[],[],[],[]
    clock=store(np.arange(len(m.position['Hips']))*m.dt,'SCALAR','<f4',bounds=True)
    accessors[clock].update(min=[0.0],max=[float((accessors[clock]['count']-1)*m.dt)])
    for who,m in enumerate(motions):
        tag='' if len(motions)==1 else '_'+'AB'[who]
        base=len(nodes)
        for k in joints:
            at=m.offset[k] if m.parent[k] else m.position[k][0]
            node=dict(name=k,translation=[float(x) for x in at])
            kids=[base+joints.index(c) for c in joints if m.parent[c]==k]
            if kids:
                node['children']=kids
            nodes.append(node)
            world=m.rotation[k]
            up=m.parent[k]
            turn=m.rotation[up].transpose(0,2,1)@world if up else world
            samplers.append(dict(input=clock,output=store(quaternion(turn),'VEC4','<f4'),interpolation='LINEAR'))
            channels.append(dict(sampler=len(samplers)-1,target=dict(node=base+joints.index(k),path='rotation')))
        samplers.append(dict(input=clock,output=store(m.position['Hips'],'VEC3','<f4'),interpolation='LINEAR'))
        channels.append(dict(sampler=len(samplers)-1,target=dict(node=base,path='translation')))
        mats=[]
        for name,c in zip(('Body','Joints'),COLORS[who]):
            materials.append(dict(name=name+tag,pbrMetallicRoughness=dict(baseColorFactor=[*c,1],metallicFactor=0,roughnessFactor=.6)))
            mats.append(len(materials)-1)
        meshes.append(dict(name='Mannequin'+tag,primitives=[dict(attributes=shared,indices=i,material=k) for i,k in zip(index,mats)]))
        skins.append(dict(joints=list(range(base,base+len(joints))),inverseBindMatrices=inverse,skeleton=base))
        nodes.append(dict(name='Mannequin'+tag,mesh=len(meshes)-1,skin=len(skins)-1))
        nodes.append(dict(name='Armature'+tag,children=[base,len(nodes)-1]))
        roots.append(len(nodes)-1)
    doc=dict(asset=dict(version='2.0',generator='Project Motion body_glb.py',**({'copyright':credit} if credit else {})),scene=0,scenes=[dict(nodes=roots)],
             nodes=nodes,meshes=meshes,materials=materials,skins=skins,animations=[dict(name=Path(out).stem,samplers=samplers,channels=channels)],
             accessors=accessors,bufferViews=views,buffers=[dict(byteLength=len(blob)+(-len(blob)%4))])
    blob.extend(b'\0'*(-len(blob)%4))
    text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    text+=b' '*(-len(text)%4)
    Path(out).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(text)+len(blob))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(blob),b'BIN\0')+blob)


if __name__=='__main__':
    write(sys.argv[2],sys.argv[3:5],load_body(sys.argv[1]))
