"""Read and write binary FBX as a plain tree. Enough for the files of this library."""
import struct,zlib


class Node:
    __slots__=('name','props','kids')
    def __init__(self,name,props=(),kids=()):
        self.name,self.props,self.kids=name,list(props),list(kids)
    def find(self,name):
        return next((k for k in self.kids if k.name==name),None)
    def all(self,name):
        return [k for k in self.kids if k.name==name]


SIZE={'Y':2,'C':1,'I':4,'F':4,'D':8,'L':8}


def read(path):
    d=open(path,'rb').read()
    version=struct.unpack_from('<I',d,23)[0]
    wide=version>=7500
    head,step=('<QQQB',25) if wide else ('<IIIB',13)
    def node(at):
        end,count,_,size=struct.unpack_from(head,d,at)
        if end==0:
            return None,at+step
        name=d[at+step:at+step+size].decode(); p=at+step+size; props=[]
        for _ in range(count):
            t=chr(d[p]); p+=1
            if t in SIZE:
                props.append((t,d[p:p+SIZE[t]])); p+=SIZE[t]
            elif t in 'SR':
                n=struct.unpack_from('<I',d,p)[0]; props.append((t,d[p+4:p+4+n])); p+=4+n
            else:
                _,_,n=struct.unpack_from('<III',d,p); props.append((t,d[p:p+12+n])); p+=12+n     # arrays stay packed
        kids=[]
        while p<end:
            k,p=node(p)
            if k is None:
                break
            kids.append(k)
        return Node(name,props,kids),end
    at,top=27,[]
    while True:
        n,at=node(at)
        if n is None:
            break
        top.append(n)
    return d[:27],top,d[at:]


def write(path,header,top,foot):
    wide=struct.unpack('<I',header[23:27])[0]>=7500
    head,step=('<QQQB',25) if wide else ('<IIIB',13)
    out=bytearray(header)
    def put(n):
        at=len(out); out.extend(b'\0'*step); out.extend(n.name.encode()); p0=len(out)
        for t,v in n.props:
            out.append(ord(t))
            if t in 'SR':
                out.extend(struct.pack('<I',len(v)))
            out.extend(v)
        p1=len(out)
        for k in n.kids:
            put(k)
        if n.kids or not n.props or n.name in EMPTY:
            out.extend(b'\0'*step)
        struct.pack_into(head,out,at,len(out),len(n.props),p1-p0,len(n.name))
    for n in top:
        put(n)
    out.extend(b'\0'*step)
    # The foot: an id, zeros up to 16, the version, zeros and the closing mark.
    i=foot[:16]; out.extend(i); out.extend(b'\0'*4); out.extend(b'\0'*(16-len(out)%16 or 16)); out.extend(header[23:27]); out.extend(b'\0'*120); out.extend(bytes.fromhex('f85a8c6adef5d97eece90ce3758f290b'))
    open(path,'wb').write(out)


EMPTY={'AnimationStack','AnimationLayer'}


def text(p):
    return p[1].decode('utf8','replace')


def number(p):
    return struct.unpack({'L':'<q','I':'<i','D':'<d','F':'<f','Y':'<h'}[p[0]],p[1])[0]


def array(p):
    n,packed,size=struct.unpack_from('<III',p[1]); raw=p[1][12:12+size]
    return n,zlib.decompress(raw) if packed else raw
