"""Run in background Blender with --python-exit-code 1 --python check_blender.py."""
from pathlib import Path
import sys

import bpy
from bpy_extras.io_utils import axis_conversion
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bvh

scene = bpy.context.scene
scene.render.fps = 60
scene.render.fps_base = 1
to_source = axis_conversion(from_forward='Z', from_up='Y').to_4x4().inverted()

for name in (HERE/'starter.txt').read_text(encoding='utf-8').split()+['push']:
    path = HERE/'clips'/f'{name}.bvh'
    with path.open(encoding='utf-8') as stream:
        data = bvh.read(stream)
    scene.render.fps = round(1/data.dt)
    scene.render.fps_base = scene.render.fps*data.dt
    result = bpy.ops.import_anim.bvh(filepath=str(path), axis_forward='Z', axis_up='Y',
                                     frame_start=1, global_scale=1., use_fps_scale=False)
    if 'FINISHED' not in result:
        raise RuntimeError(f'Import failed for {name}')
    rig = bpy.context.object
    if rig.type != 'ARMATURE' or set(rig.pose.bones.keys()) != set(data.position):
        raise ValueError('Joint hierarchy mismatch')
    errors = []
    for index in range(len(data.position['Hips'])):
        scene.frame_set(index + 1)
        for key, points in data.position.items():
            bone = rig.pose.bones[key]
            if data.parent[key] != (bone.parent.name if bone.parent else None):
                raise ValueError(f'Unexpected parent for {key}')
            point = to_source @ rig.matrix_world @ bone.head
            errors.append(float(np.linalg.norm(np.array(point)-points[index])*100))
    print(f'{name} | {len(errors)} joint positions | max {max(errors):.8f} cm | '
          f'RMS {np.sqrt(np.mean(np.square(errors))):.8f} cm')
    if max(errors) > .01:
        raise ValueError('Blender positions diverged')
    bpy.data.objects.remove(rig, do_unlink=True)
