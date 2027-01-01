"""Point-only C3D reader. Positions in meters, missing samples as NaN."""
import math
import struct
import numpy as np


def require(ok):
    if not ok:
        raise ValueError("Invalid or unsupported C3D data")


def read(data, labels_only=False):
    require(1024 <= len(data) <= 256 << 20 and data[1] == 80)
    start = (data[0]-1)*512
    require(512 <= start <= len(data)-4)
    cpu = data[start+3]
    require(cpu in (84, 85, 86))
    endian = '>' if cpu == 86 else '<'

    def floats(raw):
        if cpu == 85:  # VAX F has swapped words and a two-step exponent bias
            bits = np.frombuffer(raw, '<u4')
            bits = (bits << 16) | (bits >> 16)
            return bits.view('<f4').astype(float)*.25
        return np.frombuffer(raw, endian+'f4')

    n, analog, first, last = struct.unpack_from(endian+'4H', data, 2)
    scale = float(floats(data[12:16])[0])
    rate = float(floats(data[20:24])[0])
    stop = (struct.unpack_from(endian+'H', data, 16)[0]-1)*512
    require(10 <= rate <= 2000 and 0 < abs(scale) < 1e6 and n and start+4 < stop < len(data))
    groups, params = {}, {}
    i = start+4
    while i+2 <= stop:
        size, group = struct.unpack_from('bb', data, i)
        if not size or not group:
            break
        j = i+2+abs(size)
        require(j+2 <= stop)
        name = data[i+2:j].decode('latin1').upper()
        step = struct.unpack_from(endian+'H', data, j)[0]
        i = j+step if step else stop
        require(j+2 <= i <= stop)
        if group < 0:
            groups[-group] = name
        else:
            require(j+4 <= i)
            typ, dim = struct.unpack_from('bB', data, j+2)
            k = j+4+dim
            require(k <= i and typ in (-1, 1, 2, 4))
            shape = data[j+4:k]
            end = k + math.prod(shape)*abs(typ)
            require(end <= i)
            params[group, name] = shape, data[k:end]
    point = {key:v for (g,key),v in params.items() if groups.get(g)=='POINT'}
    labels = []
    for index in range(1, n+1):
        key = 'LABELS'+(str(index) if index>1 else '')
        if key not in point:
            break
        dims, raw = point[key]
        require(len(dims)==2 and dims[0] and len(raw)==math.prod(dims))
        labels.extend(raw[j:j+dims[0]].decode('latin1').strip(' \0')
                      for j in range(0,len(raw),dims[0]))
    require(len(labels)>=n)
    if labels_only:
        return labels[:n]
    units = point.get('UNITS', (None,b''))[1].strip(b' \0').lower()
    factor = {b'mm':.001,b'cm':.01,b'm':1.,b'in':.0254,b'ft':.3048}.get(bytes(units))
    if factor is None:
        raise ValueError("Unknown point units")
    count = last-first+1
    trial = {key:v for (g,key),v in params.items() if groups.get(g)=='TRIAL'}
    if 'ACTUAL_START_FIELD' in trial and 'ACTUAL_END_FIELD' in trial:
        def field(s):
            raw = trial['ACTUAL_'+s+'_FIELD'][1]
            require(len(raw)==4)
            lo,hi = struct.unpack(endian+'HH',raw)
            return hi*65536+lo
        count = field('END')-field('START')+1
    stride = n*4+analog
    end = stop+count*stride*(4 if scale<0 else 2)
    require(0<count and end<=len(data) and count*n<=12000000)
    raw = memoryview(data)[stop:end]
    values = floats(raw) if scale<0 else np.frombuffer(raw,endian+'i2')
    x = values.reshape(count,stride)[:,:4*n].reshape(count,n,4)
    p = x[:,:,:3].astype(float)*(factor*(scale if scale>0 else 1))
    p[~(x[:,:,3]>=0) | ~np.isfinite(p).all(2)] = np.nan
    return labels[:n], p, rate
