"""A first fit of a standing motion on one complete optical marker track."""
from pathlib import Path
import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bvh import read, turn, write
from trial import HERE, PARENT, OFFSET, END, HEEL, TOE, Y, frame, length, unit, fit


def smooth(a, radius=5):
    # Symmetric binomial weights. No phase shift or decimation.
    w = np.ones(1)
    for _ in range(2*radius):
        w = np.convolve(w, [.5, .5])
    data = np.pad(a, ((radius, radius), (0, 0)), mode='edge')
    return np.stack([np.convolve(x, w, 'valid') for x in data.T], 1)


def prepare(path):
    with np.load(path, allow_pickle=False) as src:
        fps = float(src['hz'])
        names = src['names'].tolist()
        raw = src['p']
        valid = src['valid']
    if not np.all(valid) or not np.isfinite(raw).all() or len(set(names)) != len(names):
        raise ValueError('Requires unique labels and complete tracks')
    source = {name: raw[:, i] for i, name in enumerate(names) if name not in ('P1','P2','P3')}
    p = {k: smooth(v) for k, v in source.items()}
    mid = lambda a, b: (p[a]+p[b])*.5
    q = {'Head': (mid('LFHD','LBHD')+mid('RFHD','RBHD'))/2}
    # The waist belt gives orientation. Hip centers are estimated below
    # the belt, not treated as measured articular centers.
    for side, k in (('Left','L'), ('Right','R')):
        q[side+'Hip'] = mid(k+'FWT', k+'BWT') - .085*Y
        q[side+'Shoulder'] = p[k+'SHO'] - .035*Y
        q[side+'Elbow'] = mid(k+'HUM', k+'RAD')
        q[side+'Wrist'] = mid(k+'WRA', k+'WRB')
        q[side+'Knee'] = mid(k+'KNE', k+'KNI')
        q[side+'Ankle'] = mid(k+'ANE', k+'ANI')
        q[side+'Toe'] = p[k+'TOE']
        q[side+'Heel'] = p[k+'HEE']
    q['Hips'] = (q['LeftHip']+q['RightHip'])*.5
    origin = q['Hips'][0]*[1,0,1]
    for collection in (q, source):
        for key in collection:
            collection[key] = collection[key]-origin
    return q, source, fps


def sole(q, side, fps):
    toe, heel = q[side+'Toe'].copy(), q[side+'Heel'].copy()
    for marker in (toe, heel):
        marker[:, 1] -= np.median(marker[:int(.4*fps), 1])
    heading = toe-heel
    yaw = np.arctan2(heading[:, 0], heading[:, 2])
    pitch = np.arctan2(heading[:, 1], length(heading[:, [0,2]]))
    # Use either low marker as a pivot. Suppress noise on the floor.
    pitch = np.sign(pitch)*np.maximum(0, np.abs(pitch)-.022)
    height = np.maximum(0, np.minimum(toe[:, 1], heel[:, 1])-.008)
    rot = turn('Y', np.degrees(yaw)) @ turn('X', -np.degrees(pitch))
    center = (heel+toe)*.5
    pos = center - rot @ ((TOE+HEEL)/2)
    pos[:, 1] = height - np.minimum((rot @ TOE)[:, 1], (rot @ HEEL)[:, 1])
    return pos, rot


def errors(delta):
    v = length(delta)*100
    return {'rms_cm': float(np.sqrt(np.mean(v*v))), 'p95_cm': float(np.percentile(v, 95)),
            'max_cm': float(v.max())}


def assess(markers, q, hz, file):
    # Estimate rigid marker offsets on an initial standing window only.
    # Evaluate them on the rest of the sequence, including the push.
    with file.open(encoding='utf-8') as f:
        motion = read(f)
    p, rot = motion.position, motion.rotation
    rest = int(.5*hz)
    attach = {k:'Head' for k in ('LFHD','LBHD','RFHD','RBHD')}
    attach.update({k:'Chest' for k in ('C7','T10','CLAV','STRN')})
    proxies = {}
    for side in ('Left','Right'):
        for bone, codes in [('Hips','FWT BWT'), ('UpperArm','SHO HUM RAD'),
                            ('LowerArm','WRA WRB'), ('Hand','CAR'),
                            ('UpperLeg','KNE KNI'), ('LowerLeg','ANE ANI'),
                            ('Foot','HEE TOE TARI TAR')]:
            for code in codes.split():
                attach[side[0]+code] = bone if bone=='Hips' else side+bone
        for joint, cue in [('UpperArm','Shoulder'),('LowerArm','Elbow'),('Hand','Wrist'),
                           ('LowerLeg','Knee'),('Foot','Ankle')]:
            proxies[side+joint] = p[side+joint]-q[side+cue]
    if attach.keys() != markers.keys():
        raise ValueError('Check marker layout before reusing this fit')
    residuals = {}
    for marker, bone in attach.items():
        R = rot[bone]
        diff = markers[marker]-p[bone]
        local = np.einsum('fji,fj->fi', R[:rest], diff[:rest]).mean(0)
        residuals[marker] = (R @ local-diff)[rest:]
    return {'markers':len(attach), 'fps':hz, 'calibration_frames':rest,
            'rigid_markers_after_calibration':errors(np.stack(list(residuals.values()))),
            'joint_proxy_all_frames':errors(np.stack(list(proxies.values()))),
            'by_joint':{k:errors(x) for k,x in proxies.items()},
            'by_marker':{k:errors(x) for k,x in residuals.items()}}


def solve(path):
    q, markers, fps = prepare(path)
    fitted = {side: sole(q, side, fps) for side in ('Left', 'Right')}
    # Place the fixed-length target at the rest leg height, preserving
    # measured excursions subject to a two-link reach bound.
    q0 = {k:v.copy() for k,v in q.items()}
    height = np.median(q['Hips'][:int(.4*fps), 1])
    for v in q.values():
        v[:,1] += .969-height
    pos, rot = fit(q, True, fitted)
    return pos, rot, markers, q0, fps


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument('track', type=Path)
    path = parser.parse_args().track
    pos, rot, markers, q, fps = solve(path)
    file = HERE/'clips'/'push.bvh'
    write(file, PARENT, OFFSET, END, pos['Hips'], rot, fps=fps)
    report = assess(markers, q, fps, file)
    (HERE/'marker-errors.json').write_text(json.dumps(report, indent=2)+'\n',encoding='utf-8')
    print(report['rigid_markers_after_calibration'], report['joint_proxy_all_frames'])
