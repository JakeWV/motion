import sys
import struct
from pathlib import Path
import random
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import c3d


def sample(cpu,integer):
    order = '>' if cpu==86 else '<'
    def real(v):
        b=struct.pack(order+'f',v*4 if cpu==85 else v)
        return b[2:]+b[:2] if cpu==85 else b
    def record(key,value):
        return bytes([len(key),1])+key+struct.pack(order+'H',len(value)+2)+value
    b=bytearray(1024)
    b[:24]=struct.pack(order+'BB5H',2,80,256,0,1,1,0)+real(1 if integer else -1)+struct.pack(order+'HH',3,0)+real(250)
    p=bytes([1,80,1,cpu,5,255])+b'POINT'+struct.pack(order+'H',3)+b'\0'
    p+=record(b'LABELS',bytes([255,2,1,255])+b'A'*255+b'\0')
    p+=record(b'LABELS2',bytes([255,2,1,1])+b'B\0')
    p+=record(b'UNITS',bytes([255,1,2])+b'cm\0')
    b[512:512+len(p)]=p
    return b+b''.join(struct.pack(order+'h',i) if integer else real(i)
                      for i in [1,2,3,-1]+[1,2,3,0]*255)


if __name__=='__main__':
    rng=random.Random(4)
    for cpu in range(84,87):
        for integer in [True,False]:
            b=sample(cpu,integer)
            l,x,r=c3d.read(b)
            assert l[-1]=='B' and np.isnan(x[0,0]).all() and r==250
            np.testing.assert_allclose(x[0,1],[.01,.02,.03])
            for _ in range(1000):
                raw=b.copy()
                for i in range(4):
                    raw[rng.randrange(1024)]=rng.randrange(256)
                try:
                    c3d.read(raw[:rng.randint(500,len(raw)+1000)])
                except ValueError:
                    pass
