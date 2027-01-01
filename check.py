"""Check the delivered clips. Supply the original archive to verify retargeted positions."""
import sys
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bvh
from pairs import second_difference
from trial import HERE, HEEL, OFFSET, END, PARENT, SIDES, fit, length, walk, cross


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_jump(clip,name):
    # Compare accelerations at a common 250 Hz sampling interval.
    delta=second_difference((clip.position,clip.rotation))
    equivalent=delta/(250*clip.dt)**2
    require(equivalent<=.025 and (clip.dt>.00501 or delta<=.025),
            f'{name} jump of {delta*100:.2f} cm')
    return round(delta*100,4)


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
    require(abs(clip.dt-{'walk':.016667,'cross':1/60,'push':.005}[name]) < 1e-10, 'Rate changed')
    step = p['Hips'][-1]-p['Hips'][0]
    expected = [0, 0, 1.1947845] if name == 'walk' else [.28, 0, .24]
    if name == 'push':
        require(length(step) > .3, 'Lost recovery displacement')
    else:
        np.testing.assert_allclose(step, expected, atol=1e-6)
    seam = max(length(v[-1]-v[0]-step) for v in p.values())
    if name != 'push':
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
    # Push is a diagnostic with no plant locks. Report measured slip.
    if name != 'push':
        require(slip < 1e-6, 'Moving planted marker')
    report = dict(max_second_difference_cm=check_jump(clip,name),frames=count, fps=round(1/clip.dt, 8), seconds=(count-1)*clip.dt,
                  travel_m=step.tolist(), seam_cm=None if name == 'push' else float(seam*100),
                  peak_limb_step_degrees=angle, max_floor_error_cm=float(floor*100),
                  max_planted_step_cm=float(slip*100),
                  sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    if source is not None:
        before, world = source if name == 'push' else fit(source, name == 'walk')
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
    parser.add_argument('--push', type=Path)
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
    with (HERE/'catalog.csv').open(encoding='utf8') as stream:
        records = list(csv.DictReader(stream))
    by_id = {row['id']: row for row in records}
    require(len(by_id) == len(records) and {'walk','cross','push'} <= by_id.keys(), 'Missing or duplicate clips')
    result = {}
    notes=json.loads((HERE/'motion-notes.json').read_text(encoding='utf-8'))
    for row in records:
        name = row['id']
        text = (HERE/'clips'/f'{name}.credits.txt').read_text(encoding='utf-8')
        require('Project Motion' in text and row['credit'] in text, 'Inconsistent credit')
        if name not in ('walk','cross','push'):
            if row['partner']:
                partner = by_id[row['partner']]
                require(partner['partner']==name and partner['frames']==row['frames']
                        and row['hit_frame']==partner['hit_frame'], 'Pair timeline mismatch')
            note=notes[name.split('_')[0]]
            require(name in note['files'] and (int(row['hit_frame']) if row['hit_frame'] else None)==note['timeline'].get('hit')
                    and 3<=len(note['descriptions'])<=5, 'Notes mismatch')
            if 'poster' in note:
                require(0<=note['poster']<note['frames'] and note['poster'] in note['timeline'].values(),
                        'Invalid poster for '+name)
            require(all((HERE/p).is_file() for p in note['similar']), 'Missing similar clip')
            with (HERE/'clips'/f'{name}.bvh').open(encoding='utf-8') as stream:
                clip=bvh.read(stream)
            require(clip.parent==PARENT and clip.end.keys()==END.keys(), 'Clip hierarchy')
            for k in PARENT:
                np.testing.assert_allclose(clip.offset[k],OFFSET[k],atol=1e-9)
            for k in END:
                np.testing.assert_allclose(clip.end[k],END[k],atol=1e-9)
            count=len(clip.position['Hips'])
            require(count==int(row['frames']) and abs(clip.dt*float(row['fps'])-1)<1e-6
                    and (not row['hit_frame'] or 0<int(row['hit_frame'])<count)
                    and abs(float(row['seconds'])-(count-1)*clip.dt)<1e-6, 'Clip timing for '+name)
            require(count==note['frames'] and all(v is None or 0<=v<count for v in note['timeline'].values()),'Event outside clip')
            p,r=clip.position,clip.rotation
            low=min([v[:,1].min() for v in p.values()]+
                    [(p[k]+r[k]@end)[:,1].min() for k,end in END.items()]+
                    [(p[s+'Foot']+r[s+'Foot']@HEEL)[:,1].min() for s,_ in SIDES])
            require(low>=-.005,'Floor violation in '+name)
            if 'pad' in note:
                pad=np.loadtxt(HERE/note['pad']['file'],delimiter=',',skiprows=1)
                require(pad.shape==(count,4) and np.isfinite(pad).all(),'Missing pad samples')
                t=note['timeline']['hit']
                toe=p[note['tip']][t]
                gap=length(toe-pad[t,1:])*100
                require(abs(gap-note['pad']['center_distance_cm'])<.01,'Pad distance mismatch')
            result[name]=dict(max_second_difference_cm=check_jump(clip,name),frames=count,fps=1/clip.dt,minimum_y=float(low))
            continue
        source = None
        if name == 'cross':
            source = cross()
        elif name == 'walk' and args.archive:
            source = walk(args.archive)
        elif name == 'push' and args.push:
            from markers import solve
            source = solve(args.push)[:2]
        result[name] = check(name, source)
        for key in ['seconds', 'frames', 'fps']:
            require(abs(float(row[key])-result[name][key]) < 1e-6, 'Catalog mismatch')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
