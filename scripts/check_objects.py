#!/usr/bin/env python3
"""Check exported task-object poses against the frozen world-space recordings."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--source', type=Path, required=True)
p.add_argument('--nut-revision', type=Path, default=Path('outputs/website_model_revisions/nut_tip'))
args = p.parse_args()
models = Path(__file__).resolve().parents[1] / 'assets/models'
for filename in sorted(models.glob('*.json')):
    if filename.name == 'manifest.json':
        continue
    data = json.loads(filename.read_text())
    record_dir = args.source / (args.nut_revision if filename.stem == 'force_amplifier' else Path('outputs/figures_work/frozen'))
    z = np.load(record_dir / f'{filename.stem}_record.npz', allow_pickle=False)
    names = [str(n).split('/')[-1] for n in z['body_labels']]
    times = np.clip([f['step'] for f in data['frames']], z['step'][0], z['step'][-1])
    objects = [(i, part) for i, part in enumerate(data['parts']) if part.get('taskObject')]
    assert objects, filename
    poses = {}
    for name in {'right_gripper', *(part['body'] for _, part in objects)}:
        if name == 'world':
            poses[name] = (np.broadcast_to(np.eye(3), (len(times), 3, 3)), np.zeros((len(times), 3)))
            continue
        q = z['body_q'][:, names.index(name)].astype(float)
        poses[name] = (Slerp(z['step'], Rotation.from_quat(q[:, 3:]))(times).as_matrix(),
                       np.column_stack([np.interp(times, z['step'], q[:, axis]) for axis in range(3)]) * 1000)
    rg, tg = poses['right_gripper']
    worst = 0
    for i, part in objects:
        if part.get('illustration'):
            continue
        rb, tb = poses[part['body']]
        for k, frame in enumerate(data['frames']):
            transform = frame['transforms'][i]
            scale = frame.get('objectScales', {}).get(part['node'], 1)
            actual_world_center = rg[k] @ transform[:3] + tg[k]
            expected_world_center = rb[k] @ (np.asarray(part['center']) * scale) + tb[k]
            error = np.linalg.norm(actual_world_center - expected_world_center)
            assert error < 2e-4, (filename, part['name'], frame['step'], error)
            actual_world_rotation = rg[k] @ Rotation.from_quat(transform[3:]).as_matrix()
            assert np.max(abs(actual_world_rotation - rb[k])) < 3e-6
            worst = max(worst, error)
            if filename.stem == 'force_amplifier':
                index = int(np.argmin(abs(z['step'] - frame['step'])))
                assert scale == 1
                cracked = bool(z['r_cracked'][index] > .5)
                assert frame['cracked'] == cracked
                assert frame['objectVisibility'][part['node']] == (cracked == (part['state'] == 'cracked'))
    print(f'PASS {filename.stem}: {len(objects)} objects × {len(times)} poses; max world-space center error {worst:.8f} mm')
