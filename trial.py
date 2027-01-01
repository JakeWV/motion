"""Two examples of retargeting onto one fixed-length adult rig. Requires NumPy."""
import argparse
import hashlib
import io
from pathlib import Path
import zipfile

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bvh

HERE = Path(__file__).resolve().parent
SIDES = [('Left', 1), ('Right', -1)]
Y = np.array([0., 1., 0.])
HEEL = np.array([0., -.10, -.045])
TOE = np.array([0., -.10, .19])
PARENT, OFFSET, END = {}, {}, {}


def add(name, parent, offset, end=None):
    PARENT[name] = parent
    OFFSET[name] = np.array(offset, float)
    if end is not None:
        END[name] = np.array(end, float)


add('Hips', None, [0, 0, 0])
add('Spine', 'Hips', [0, .14, 0])
add('Chest', 'Spine', [0, .22, 0])
add('Neck', 'Chest', [0, .145, 0])
add('Head', 'Neck', [0, .095, 0], [0, .175, .01])
for side, sign in SIDES:
    add(side+'Shoulder', 'Chest', [.04*sign, .085, 0])
    add(side+'UpperArm', side+'Shoulder', [.15*sign, 0, 0])
    add(side+'LowerArm', side+'UpperArm', [.31*sign, 0, 0])
    add(side+'Hand', side+'LowerArm', [.26*sign, 0, 0], [.095*sign, 0, 0])
    add(side+'UpperLeg', 'Hips', [.10*sign, 0, 0])
    add(side+'LowerLeg', side+'UpperLeg', [0, -.44, 0])
    add(side+'Foot', side+'LowerLeg', [0, -.435, 0])
    add(side+'Toes', side+'Foot', TOE, [0, 0, .055])


def length(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    n = length(v)
    if (n < 1e-9).any():
        raise ValueError('Degenerate direction')
    return v/n[..., None]


def frame(x, y, lead_y=False):
    x, y = np.broadcast_arrays(x, y)
    z = unit(np.cross(x, y))
    if lead_y:
        x = np.cross(y, z)
    else:
        y = np.cross(z, x)
    return np.stack([unit(x), unit(y), z], axis=-1)


def walk(path):
    with zipfile.ZipFile(path) as archive:
        raw = archive.read('100STYLE/Neutral/Neutral_FW.bvh')
    if hashlib.sha256(raw).hexdigest() != '2f28800baa299547c42c257d1c926172542a1e69b46a3d3e6aa0aded0e9b40f6':
        raise ValueError('Unexpected walk source. Recheck the frame window before use.')
    source = bvh.read(io.StringIO(raw.decode('ascii'))).position
    # Keep every source sample, including the matching loop endpoint.
    phase = np.arange(1168, 1252)
    delta = source['Hips'][1251] - source['Hips'][1168]
    yaw = -np.degrees(np.arctan2(delta[0], delta[2]))
    orient = bvh.turn('Y', yaw)
    origin = source['Hips'][1168] * [1, 0, 1]
    points = {}
    for name, data in source.items():
        seq = np.stack([np.interp(phase, np.arange(len(col)), col) for col in data.T], 1)
        points[name] = (seq - origin) @ orient.T / 100
    travel = points['Hips'][-1] - points['Hips'][0]
    travel[1] = 0
    blend = np.clip((phase - 1240) / 11, 0, 1)[:, None]
    for p in points.values():
        p += blend**2 * (3 - 2*blend) * (p[0] + travel - p[-1])
    return points


def cross():
    names = ['Hips', 'Chest4', 'Head']
    for side, _ in SIDES:
        names += [side+k for k in ('Shoulder', 'Elbow', 'Wrist', 'Hip', 'Knee', 'Ankle', 'Toe', 'Heel')]
    with np.load(HERE/'source'/'cross.npz', allow_pickle=False) as data:
        if not np.allclose(data['time'], np.arange(31)/60):
            raise ValueError('Expected 31 original authored samples')
        # Give the stylized acceleration room on a fixed-length skeleton.
        # Densest sampling is through the turn and extension.
        phases = 2*np.interp(np.arange(49)/2, [0, 4, 7, 11, 13, 18, 24],
                           [0, 2, 3, 4, 5, 9, 15])
        return {k: resample(v, phases) for k, v in zip(names, np.moveaxis(data['positions'], 1, 0))}


def resample(data, phases):
    v = np.stack([np.interp(phases, np.arange(len(d)), d) for d in data.T], 1)
    for _ in range(8):
        v[1:-1] = .25*v[:-2]+.50*v[1:-1]+.25*v[2:]
    return v


def punch_foot(p, side, t):
    # A smaller neutral stance. Plant the pivot toe while the heel rises.
    # The back foot catches the moving root, then the lead foot settles.
    left = side == 'Left'
    travel = p['Hips'][-1]-p['Hips'][0]
    start = np.array([.17, 0, .35] if left else [-.17, 0, -.055])
    target = start + travel
    def ease(first, last):
        t0 = np.clip((t-first)/(last-first), 0, 1)[:, None]
        return t0*t0*(3-2*t0)
    tip = start + ease(0, 10)*(target-start) if left else start + ease(10, 19)*travel
    if left:
        resettle = np.array([.105, 0, .08])
        tip += (ease(0, 10) - ease(19, 24))*resettle
    else:
        tip[:, 1] = .048*np.sin(np.pi*ease(10, 19)[:, 0])**2
    v = p[side+'Toe']-p[side+'Heel']
    yaw = np.arctan2(v[:, 0], v[:, 2])
    pitch = np.arctan2(v[:, 1], length(v[:, [0, 2]]))
    if left:
        tip[:, 1] = .063*np.sin(np.pi*ease(0, 10)[:, 0])**2 + .025*np.sin(np.pi*ease(19, 24)[:, 0])**2
        pitch = np.minimum(0, pitch)
        yaw[20:39] = yaw[20:39].mean()
    else:
        pitch -= np.radians(16)*np.sin(np.pi*ease(0, 19)[:, 0])
    rot = bvh.turn('Y', np.degrees(yaw)) @ bvh.turn('X', -np.degrees(pitch))
    return tip-rot @ TOE, rot


def plant(points, first, last, margin):
    """Equalize horizontal plant positions and taper the shift into swing."""
    t = np.arange(len(points))
    w = np.clip(1 - np.maximum(first-t, t-last)/margin, 0, 1)
    center = points[first:last+1].mean(0)
    points += (w*w*(3 - 2*w))[:, None] * (center - points) * [1, 0, 1]


def foot(p, side, walking):
    a, toe = p[side+'Ankle'], p[side+'Toe']
    t = np.arange(len(a))
    if not walking:
        return punch_foot(p, side, t/2)
    # A 42-unit phase grid, independent of the number of frames.
    t = t * (42 / (len(t)-1))
    # Source toe and ankle height include marker clearance. Use the
    # direction of the foot to infer roll, the toe track to infer swing.
    v = toe-a
    pitch = np.arctan2(v[:, 1], length(v[:, [0, 2]])) + np.arctan2(.097, .1915)
    phase = t if side == 'Left' else (t-21) % 42
    lift = np.clip(np.minimum((phase-21)/3, (40-phase)/3), 0, 1)
    clearance = lift*np.maximum(0, np.minimum(toe[:, 1]-.015, a[:, 1]-.105))
    pitch *= np.clip(np.maximum(3-phase, phase-15)/3, 0, 1)
    # An almost vertical marker pair makes heading ill-conditioned.
    # Bridge the swing with headings on either side of toe-off.
    angle = np.arctan2(v[:, 0], v[:, 2])
    valid = (phase <= 19) | (phase >= 34)
    heading = np.interp(phase, phase[valid], angle[valid], period=42)
    first, last = (3, 15) if side == 'Left' else (24, 36)
    weight = np.clip(1 - np.maximum(first-t, t-last)/3, 0, 1)
    flat = (t >= first) & (t <= last)
    heading += weight*(heading[flat].mean()-heading)
    rot = bvh.turn('Y', np.degrees(heading)) @ bvh.turn('X', -np.degrees(pitch))
    sole = np.minimum((rot @ TOE)[:, 1], (rot @ HEEL)[:, 1])
    pos = a.copy()
    pos[:, 1] = clearance-sole
    # Roll about the heel on arrival, then the ball of the foot as it
    # leaves the floor. Match supports across the repeated end sample.
    travel = (p['Hips'][-1] - p['Hips'][0])*[1, 0, 1]
    phase = t % 42 if side == 'Left' else (t-21) % 42
    anchor = pos[flat].mean(0)
    lead = rot[flat][0] @ HEEL - rot @ HEEL
    push = rot[flat][-1] @ TOE - rot @ TOE
    if side == 'Left':
        offset = (t >= 32)[:, None] * travel
    else:
        offset = -(t < 11).astype(float)[:, None] * travel
    target = anchor + offset + np.where((phase >= 14)[:, None], push, lead)
    target[phase >= 33] = (anchor + offset + lead)[phase >= 33]
    weight = np.clip(np.maximum((28-phase)/4, (phase-35)/5), 0, 1)[:, None]
    pos += (target-pos)*[1, 0, 1]*weight*weight*(3-2*weight)
    return pos, rot


def fit(p, walking, measured=None):
    hips = p['Hips'].copy()
    across = p['LeftHip']-p['RightHip']
    pelvis = frame(across, Y)
    center = (p['LeftShoulder']+p['RightShoulder'])/2
    spine = frame(across, center-hips, lead_y=True)
    chest = frame(p['LeftShoulder']-p['RightShoulder'], center-hips)
    if not walking:
        # Fit the exaggerated shoulder turn to the neutral range of motion.
        def temper(direction, scale):
            heading = np.arctan2(-direction[:, 2], direction[:, 0])*scale
            return bvh.turn('Y', np.degrees(heading))[:, :, 0]
        pelvis = frame(temper(across, .65), Y)
        spine = frame(temper(across, .75), center-hips, lead_y=True)
        chest = frame(temper(p['LeftShoulder']-p['RightShoulder'], .55), center-hips)
    head = frame(across if walking else np.broadcast_to([1, 0, 0], hips.shape),
                 p['Head']-center, lead_y=True)
    r = dict(Hips=pelvis, Spine=spine, Chest=chest, Neck=head, Head=head)
    feet = {}
    if not walking:
        hips[:, 1] = .87 + hips[:, 1] - hips[0, 1]
    elif not measured:
        hips[:, 1] -= .022
    for side, sign in SIDES:
        a, f = measured[side] if measured else foot(p, side, walking)
        feet[side] = a
        r[side+'Foot'] = f
        # The toe end projects forward on the floor, even when the heel lifts.
        r[side+'Toes'] = frame(f[:, :, 0], Y, lead_y=True)
        root = hips + pelvis @ OFFSET[side+'UpperLeg']
        reach = .44 + .435 - .002
        limit = reach**2 - length((a-root)[:, [0, 2]])**2
        if np.any(limit < 0):
            raise ValueError('Foot outside the reachable stance')
        hips[:, 1] = np.minimum(hips[:, 1], a[:, 1] + np.sqrt(limit) - (root[:, 1]-hips[:, 1]))
    if measured:
        # Preserve the amount of flexion despite different segment lengths.
        # The more extended leg limits pelvis height during double support.
        heights = []
        for side in feet:
            thigh = unit(p[side+'Knee']-p[side+'Hip'])
            calf = unit(p[side+'Ankle']-p[side+'Knee'])
            target_length = length(.44*thigh+.435*calf)
            root = hips + pelvis @ OFFSET[side+'UpperLeg']
            dist = length((feet[side]-root)[:, [0, 2]])
            height = np.sqrt(np.maximum(0, target_length**2-dist**2))
            heights.append(feet[side][:, 1]+height-(root-hips)[:, 1])
        hips[:, 1] = np.minimum(hips[:, 1], np.mean(heights, axis=0))
    for side, sign in SIDES:
        collar = side+'Shoulder'
        r[collar] = chest
        upper = sign*(p[side+'Elbow']-p[collar])
        lower = sign*(p[side+'Wrist']-p[side+'Elbow'])
        if not walking:
            # Retain the recorded wrist direction. Fold the guard toward the
            # chest and guide the elbow down as the arm extends.
            start = (pelvis @ OFFSET['Spine'] + spine @ OFFSET['Chest'] +
                     chest @ (OFFSET[collar]+OFFSET[side+'UpperArm']))
            reach = (p[side+'Wrist'] - p['Hips']) * [.48, .62, .47] - start
            reach[:, 1] += .12
            reach[:, 2] += .20
            axis = unit(reach)
            half = np.clip(length(reach), .235, .565)[:, None]
            along = (.31**2 - .26**2 + half**2)/(2*half)
            pole = np.broadcast_to([.68*sign, -1., -.45], reach.shape)
            fold = unit(pole-axis*np.sum(axis*pole, axis=1, keepdims=True))
            upper = sign*(along*axis + np.sqrt(.31**2-along**2)*fold)
            lower = sign*half*axis-upper
            if side == 'Left':
                # Tuck the lead elbow below the shoulder during the windup.
                # As the right arm extends, turn the left guard with the chest.
                face = (pelvis @ OFFSET['Spine'] + spine @ OFFSET['Chest'] +
                        chest @ OFFSET['Neck'] + head @ OFFSET['Head'])
                aim = face + [.145, -.065, .23]-start
                upper = .31*unit(aim + [.04, -.44, .045])
                lower = .26*unit(aim-upper)
        # Transport the arm plane along each segment, without stretching it.
        normal = np.cross(upper, lower)*sign
        r[side+'UpperArm'] = frame(upper, np.cross(normal, upper))
        r[side+'LowerArm'] = frame(lower, np.cross(normal, lower))
        r[side+'Hand'] = r[side+'LowerArm']
        root = hips + pelvis @ OFFSET[side+'UpperLeg']
        to_foot = feet[side]-root
        d = length(to_foot)[:, None]
        axis = unit(to_foot)
        along = (.44**2-.435**2+d*d)/(2*d)
        forward = unit(pelvis[:, :, 2]+r[side+'Foot'][:, :, 2])
        if measured:
            original = p[side+'Knee']-p[side+'Hip']
            pole = original-axis*np.sum(original*axis, axis=1, keepdims=True)
            forward = .030*forward + pole
        bend = unit(forward-axis*np.sum(forward*axis, axis=1, keepdims=True))
        knee = root+along*axis+np.sqrt(np.maximum(0, .44**2-along**2))*bend
        x = np.cross(bend, axis)
        r[side+'UpperLeg'] = frame(x, root-knee, lead_y=True)
        r[side+'LowerLeg'] = frame(x, knee-feet[side], lead_y=True)
    pos = {}
    for name, up in PARENT.items():
        pos[name] = hips if up is None else pos[up] + r[up] @ OFFSET[name]
    for side, _ in SIDES:
        np.testing.assert_allclose(pos[side+'Foot'], feet[side], atol=1e-8)
    return pos, r


def build(name, points, fps):
    pos, rot = fit(points, name == 'walk')
    path = HERE/'clips'/f'{name}.bvh'
    bvh.write(path, PARENT, OFFSET, END, pos['Hips'], rot, fps=fps)
    with path.open(encoding='utf-8') as f:
        check = bvh.read(f)
    err = np.stack([length(check.position[k]-pos[k]) for k in pos])*100
    print(name, 'frames', len(pos['Hips']), 'max cm', err.max(), 'rms cm', np.sqrt(np.mean(err**2)))
    if err.max() > .0001:
        raise ValueError('Round trip failed')


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('archive', type=Path, help='Path to the original 100STYLE.zip')
    archive = args.parse_args().archive
    build('cross', cross(), 60)
    build('walk', walk(archive), 1/.016667)
