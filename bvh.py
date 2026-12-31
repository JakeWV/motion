"""Local BVH interchange. Column vectors, degrees on disk, meters in the trial."""
from dataclasses import dataclass
from pathlib import Path
import numpy as np


@dataclass
class Motion:
    parent: dict
    offset: dict
    end: dict
    dt: float
    position: dict
    rotation: dict  # world-space basis for each joint


def turn(axis, degrees):
    t = np.radians(degrees)
    i = 'XYZ'.index(axis)
    j, k = (i + 1) % 3, (i + 2) % 3
    m = np.zeros(t.shape + (3, 3))
    m[..., i, i] = 1
    m[..., j, j] = m[..., k, k] = np.cos(t)
    m[..., j, k] = -np.sin(t)
    m[..., k, j] = np.sin(t)
    return m


def read(source):
    """Read a text stream. Evaluate all offsets and rotations in declared order."""
    header, data = source.read().split('MOTION', 1)
    words = iter(header.split())
    parent, offset, end, channels = {}, {}, {}, {}

    def expect(word):
        got = next(words, None)
        if got != word:
            raise ValueError(f'Expected {word}, got {got}')

    def vector():
        expect('OFFSET')
        return np.array([float(next(words)) for _ in range(3)])

    def node(up):
        name = next(words)
        if name in parent:
            raise ValueError(f'Duplicate joint {name}')
        parent[name] = up
        expect('{')
        offset[name] = vector()
        expect('CHANNELS')
        channels[name] = [next(words) for _ in range(int(next(words)))]
        for token in words:
            if token == '}':
                return
            if token == 'JOINT':
                node(name)
            elif token == 'End':
                expect('Site')
                expect('{')
                end[name] = vector()
                expect('}')
            else:
                raise ValueError(f'Bad hierarchy token {token}')
        raise ValueError('Missing closing brace')

    expect('HIERARCHY')
    expect('ROOT')
    node(None)
    if next(words, None) is not None:
        raise ValueError('Trailing hierarchy data')
    frames, time, body = data.strip().split('\n', 2)
    if not frames.startswith('Frames:') or not time.startswith('Frame Time:'):
        raise ValueError('Bad motion header')
    count, dt = int(frames.split(':')[1]), float(time.split(':')[1])
    samples = np.loadtxt(body.splitlines(), ndmin=2, comments=None)
    if (count <= 0 or not 0 < dt < np.inf or not np.isfinite(samples).all()
            or samples.shape != (count, sum(map(len, channels.values())))):
        raise ValueError('Invalid frame data')
    positions, rotations = {}, {}
    col = 0
    for name, up in parent.items():
        basis = rotations[up].copy() if up else np.tile(np.eye(3), (count, 1, 1))
        pos = (positions[up] if up else 0) + basis @ offset[name]
        for ch in channels[name]:
            values = samples[:, col]
            col += 1
            if ch[1:] == 'position':
                pos += basis[:, :, 'XYZ'.index(ch[0])] * values[:, None]
            elif ch[1:] == 'rotation':
                basis = basis @ turn(ch[0], values)
            else:
                raise ValueError(ch)
        positions[name], rotations[name] = pos, basis
    return Motion(parent, offset, end, dt, positions, rotations)


def zyx(matrix):
    """Choose equivalent ZYX angles closest to the previous frame."""
    result = []
    for r in matrix:
        h = np.hypot(r[0, 0], r[1, 0])
        y = np.arctan2(-r[2, 0], h)
        if h < 1e-10:
            z, x = np.arctan2(-r[0, 1], r[1, 1]), 0.
        else:
            z = np.arctan2(r[1, 0], r[0, 0])
            x = np.arctan2(r[2, 1], r[2, 2])
        pair = np.array([[z, y, x], [z + np.pi, np.pi - y, x + np.pi]])
        prev = result[-1] if result else np.zeros(3)
        pair += 2 * np.pi * np.rint((prev - pair) / (2 * np.pi))
        result.append(pair[np.argmin(np.linalg.norm(pair - prev, axis=1))])
    return np.degrees(result)


def write(path, parent, offset, end, roots, rotation, fps=30):
    """Write a single translating root and fixed-length, rotating children."""
    if not fps > 0 or not np.isfinite(roots).all() or len(roots) == 0:
        raise ValueError('Invalid rate or root samples')
    header, rows = ['HIERARCHY'], []

    def vector(v):
        return 'OFFSET ' + ' '.join(f'{x:.9f}' for x in v)

    def emit(name, indent=''):
        up = parent[name]
        prefix = 'JOINT ' if up else 'ROOT '
        pad = indent + '  '
        header.extend([indent + prefix + name, indent + '{', pad + vector(offset[name])])
        local = rotation[name]
        if up:
            local = rotation[up].transpose(0, 2, 1) @ local
        else:
            rows.append(roots - offset[name])
        if (local.shape != (len(roots), 3, 3) or not np.allclose(np.linalg.det(local), 1)
                or not np.allclose(local.transpose(0, 2, 1) @ local, np.eye(3), atol=1e-7)):
            raise ValueError(f'Invalid basis for {name}')
        pos = '3 ' if up else '6 Xposition Yposition Zposition '
        header.append(pad + 'CHANNELS ' + pos + 'Zrotation Yrotation Xrotation')
        rows.append(zyx(local))
        children = [n for n in parent if parent[n] == name]
        for child in children:
            emit(child, pad)
        if not children:
            header.extend([pad + 'End Site', pad + '{', pad + '  ' + vector(end[name]), pad + '}'])
        header.append(indent + '}')

    root, = [n for n in parent if parent[n] is None]
    emit(root)
    if len(rows) != len(parent) + 1:
        raise ValueError('Unconnected hierarchy')
    header.extend(['MOTION', f'Frames: {len(roots)}', f'Frame Time: {1/fps:.12f}'])
    with Path(path).open('w', encoding='ascii', newline='\n') as out:
        out.write('\n'.join(header) + '\n')
        np.savetxt(out, np.column_stack(rows), fmt='%.9f')
