"""Check both delivered clips. Supply the original archive to verify retargeted positions."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np

import bvh
from trial import HERE, HEEL, OFFSET, END, PARENT, SIDES, fit, length, walk, cross


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(name, source):
    file = HERE/'clips'/f'{name}.bvh'
    with file.open(encoding='ascii') as stream:
        clip = bvh.read(stream)
    p, r = clip.position, clip.rotation
    require(clip.parent == PARENT and clip.end.keys() == END.keys(), 'Unexpected rig')
    for k in PARENT:
        np.testing.assert_allclose(clip.offset[k], OFFSET[k], atol=1e-9)
    for k in END:
        np.testing.assert_allclose(clip.end[k], END[k], atol=1e-9)
    count = len(p['Hips'])
    require(abs(clip.dt*30-1) < 1e-9, 'Expected 30 fps')
    step = p['Hips'][-1]-p['Hips'][0]
    expected = [0, 0, 1.1947845] if name == 'walk' else [.28, 0, .24]
    np.testing.assert_allclose(step, expected, atol=1e-6)
    seam = max(length(v[-1]-v[0]-step) for v in p.values())
    require(seam < 1e-6, 'Unmatched returning pose')
    sole, slip, angle = [], 0., 0.
    for side, _ in SIDES:
        foot = side+'Foot'
        for marker in (p[side+'Toes'], p[foot]+r[foot]@HEEL):
            sole.append(marker[:, 1])
            down = np.abs(marker[:, 1]) < 1e-6
            shared = down[:-1] & down[1:]
            slip = max(slip, length(np.diff(marker, axis=0)[shared]).max(initial=0))
        for suffix in ('Toes', 'Foot', 'LowerLeg', 'UpperLeg', 'UpperArm', 'LowerArm'):
            m = r[side+suffix]
            dt = m[1:]@m[:-1].transpose(0, 2, 1)
            cos = (np.trace(dt, axis1=1, axis2=2)-1)/2
            angle = max(angle, float(np.degrees(np.arccos(cos.clip(-1, 1))).max()))
    floor = np.max(np.abs(np.min(sole, axis=0)))
    require(angle < 45, 'Large one-frame limb turn')
    require(floor < 1e-6, 'Lost the floor')
    require(slip < 1e-6, 'Moving planted marker')
    report = dict(frames=count, fps=30, seconds=(count-1)/30,
                  travel_m=step.tolist(), seam_cm=float(seam*100),
                  peak_limb_step_degrees=angle, max_floor_error_cm=float(floor*100),
                  max_planted_step_cm=float(slip*100),
                  sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    if source is not None:
        before, world = fit(source, name == 'walk')
        errors = np.stack([length(p[k]-before[k])*100 for k in p])
        report['max_readback_cm'] = float(errors.max())
        report['rms_readback_cm'] = float(np.sqrt(np.mean(errors**2)))
        require(errors.max() < 1e-4, 'Readback mismatch')
        for k in r:
            np.testing.assert_allclose(r[k], world[k], atol=1e-7)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path, nargs='?')
    args = parser.parse_args()
    # Independent fixture. The root turns +X into +Y, the child uses a
    # different channel order, and the offsets must remain in parent space.
    fixture = """HIERARCHY ROOT R { OFFSET 0 0 0
    CHANNELS 6 Xposition Yposition Zposition Zrotation Yrotation Xrotation
    JOINT A { OFFSET 1 0 0 CHANNELS 3 Xrotation Yrotation Zrotation
    JOINT B { OFFSET 0 1 0 CHANNELS 3 Xrotation Yrotation Zrotation
    End Site { OFFSET 0 0 1 } } } }
    MOTION
    Frames: 1
Frame Time: 0.033333333333
1 2 3 90 0 0 90 0 0 0 0 0"""
    sample = bvh.read(io.StringIO(fixture))
    np.testing.assert_allclose(sample.position['B'], [[1, 3, 4]], atol=1e-8)
    try:
        bvh.read(io.StringIO(fixture.replace('Frames: 1', 'Frames: 2')))
    except ValueError:
        pass
    else:
        raise ValueError('Truncated clip accepted')
    with (HERE/'catalogue.csv').open(encoding='utf8') as stream:
        records = list(csv.DictReader(stream))
    require(sorted(row['id'] for row in records) == ['cross', 'walk'], 'Expected two clips')
    result = {}
    for row in records:
        name = row['id']
        text = (HERE/'clips'/f'{name}.credits.txt').read_text()
        require(row['credit'] in text, 'Inconsistent credit')
        source = cross() if name == 'cross' else walk(args.archive) if args.archive else None
        result[name] = check(name, source)
        for key in ['seconds', 'frames', 'fps']:
            require(float(row[key]) == result[name][key], 'Catalogue mismatch')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
