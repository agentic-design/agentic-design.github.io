#!/usr/bin/env python3
"""Export research CAD and recorded poses, including the revised narrow-tip nutcracker.

Run with the research environment's numpy, scipy, and trimesh:
  python scripts/export_models.py --source /path/to/dexdesigner-dev
Only trusted local research pickle files may be supplied.
"""
import argparse
import hashlib
import json
import pickle
import re
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
from task_objects import RecordedObjects

TASKS = ('advil_cap', 'padlock_key', 'card_pickup', 'force_amplifier', 'rj45_unplug', 'scissor_latch')
OUTPUTS = {
    'advil_cap': {'socket', 'presser0', 'presser1', 'pawl'},
    'padlock_key': {'drum', 'holder', 'collar', 'key_blank'},
    'card_pickup': {'nail', 'shim_nail'},
    'force_amplifier': {'ram', 'jaw_tip'},
    'rj45_unplug': {'blade_left', 'blade_right', 'foot_left', 'foot_right'},
    'scissor_latch': {'jaw_lever_left', 'jaw_lever_right', 'jaw_finger_left', 'jaw_finger_right'},
}
NAMES = {
    'adapter_left': 'Left gripper adapter', 'adapter_right': 'Right gripper adapter',
    'pinion': 'Drive pinion', 'yoke': 'Rack support / yoke', 'pawl': 'Holding pawl',
    'oldham_x': 'Alignment slide X', 'oldham_y': 'Alignment slide Y', 'socket': 'Cap socket',
    'presser0': 'Safety-tab presser 1', 'presser1': 'Safety-tab presser 2',
    'hood': 'Centering hood', 'float': 'Alignment carriage', 'drum': 'Helical drum',
    'holder': 'Key holder', 'key_blank': 'Key', 'ram': 'Output ram', 'nail': 'Lifting wedge',
    'shim_nail': 'Thin pickup shim', 'rocker': 'Rocker linkage', 'rod': 'Connecting rod',
    'jaw_tip': 'Tapered steel contact tip · 2 × 2 mm land', 'frame': 'Support frame', 'frame_bottom': 'Lower support frame',
    'upper_left': 'Upper toggle link · left', 'upper_right': 'Upper toggle link · right',
    'lower_left': 'Lower toggle link · left', 'lower_right': 'Lower toggle link · right',
    'shoe_left': 'Input shoe · left', 'shoe_right': 'Input shoe · right',
}


def tank_poses(raw, record):
    z = np.load(record, allow_pickle=False)
    names = [str(n).split('/')[-1] for n in z['body_labels']]
    # Include phase boundaries along with evenly sampled recorded states.
    indices = sorted(set(np.linspace(150, len(z['phase']) - 1, 100, dtype=int)) |
                     {i for i in range(150, len(z['phase'])) if z['phase'][i] != z['phase'][i - 1]})
    rg, tg = raw['ref']['right_gripper']
    refs = {n: (rg.T @ r, rg.T @ (t - tg)) for n, (r, t) in raw['ref'].items() if n.startswith('right_')}
    poses = []
    for i in indices:
        q = z['body_q'][i].astype(float)
        rs = Rotation.from_quat(q[:, 3:]).as_matrix()
        world = {n: (r, row[:3]) for n, r, row in zip(names, rs, q)}
        rg, tg = world['right_gripper']
        bodies = {}
        for name, (r0, t0) in refs.items():
            if name not in world:
                continue
            r, t = world[name]
            a = (rg.T @ r) @ r0.T
            offset = (rg.T @ (t - tg) - a @ t0) * 1000
            name = {'right_tip_left': 'mount:left', 'right_tip_right': 'mount:right'}.get(name, name[6:])
            bodies[name] = (a, offset)
        poses.append((str(z['phase'][i]), bodies, int(z['step'][i])))
    return poses


def role(task, name, part):
    if name.startswith('adapter_') or name.startswith('shoe_'):
        return 'input'
    if name in OUTPUTS[task]:
        return 'output'
    if name.startswith('frame') or name in ('hood', 'tip_plate_left', 'tip_plate_right', 'tip_spacer'):
        return 'support'
    if part['kind'] == 'printed' or name.startswith(('upper_', 'lower_')):
        return 'transmission'
    return 'hardware'


def spring_binding(parts):
    """Same spring-seat construction as the paper renderer, docs/figures/src/tank.py.

    This coil spans two moving bodies; it must not use the identity transform
    merely because its CAD record has body=None.
    """
    vertices = np.asarray(parts['toggle_spring']['v'])
    c = vertices.mean(axis=0)
    axis = np.linalg.svd(vertices - c, full_matrices=False)[2][0]
    along = (vertices - c) @ axis
    ends = [c + axis * along.min(), c + axis * along.max()]
    barrel = np.asarray(parts['strut_barrel']['v']).mean(axis=0)
    if np.linalg.norm(ends[1] - barrel) < np.linalg.norm(ends[0] - barrel):
        ends.reverse()
    z = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
    x = np.cross(z, [1, 0, 0])
    if np.linalg.norm(x) < .1:
        x = np.cross(z, [0, 1, 0])
    x /= np.linalg.norm(x)
    basis = np.column_stack((x, np.cross(z, x), z))
    return dict(ends=[e.tolist() for e in ends], bodies=['strut_barrel', 'strut_rod'],
                length=float(np.linalg.norm(ends[1] - ends[0])), basis=basis.tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--nut-revision', type=Path, default=Path('outputs/website_model_revisions/nut_tip'))
    args = parser.parse_args()
    source = args.source.resolve()
    frozen = source / 'outputs/figures_work/frozen'
    out = Path(__file__).resolve().parents[1] / 'assets/models'
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for task in TASKS:
        task_source = (source / args.nut_revision).resolve() if task == 'force_amplifier' else frozen
        mesh_source = task_source / f'{task}.pkl'
        with mesh_source.open('rb') as f:
            raw = pickle.load(f)
        parts = raw.get('parts', raw)
        pose_source = task_source / f'{task}.npz'
        if task == 'scissor_latch':
            pose_source = frozen / f'{task}_record.npz'
            poses = tank_poses(raw, pose_source)
        else:
            s = np.load(pose_source, allow_pickle=False)
            poses = []
            for i, label in enumerate(s['labels']):
                if s['sources'][i] != 'task' or 'max' in str(label) or str(label).startswith('task peak'):
                    continue
                match = re.search(r'step (\d+)', str(label))
                if not match:
                    continue
                poses.append((str(label).split()[1],
                              {str(b): (s['R'][i, j], s['t'][i, j] * 1000)
                               for j, b in enumerate(s['bodies']) if s['have'][i, j]},
                              int(match.group(1))))
            poses.sort(key=lambda pose: pose[2])
        scene = trimesh.Scene()
        info = []
        for name, p in parts.items():
            if name.startswith('__'):
                continue
            vertices = np.asarray(p['v'])
            center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
            spring = spring_binding(parts) if task == 'scissor_latch' and name == 'toggle_spring' else None
            if spring:
                center = np.mean(spring['ends'], axis=0)
                local_vertices = (vertices - center) @ np.asarray(spring['basis'])
            else:
                local_vertices = vertices - center
            node = f'part_{len(info):03d}'
            mesh = trimesh.Trimesh(vertices=local_vertices, faces=p['f'], process=False)
            scene.add_geometry(mesh, node_name=node, geom_name=node)
            info.append(dict(node=node, name=name, label=NAMES.get(name, name.replace('_', ' ').capitalize()),
                             body=p['body'], kind=p['kind'], role=role(task, name, p), center=center.tolist(),
                             support=name.startswith(('adapter_', 'frame')) or name == 'hood'))
            if spring:
                info[-1]['spring'] = spring
        frames = []
        for phase, bodies, step in poses:
            transforms = []
            scales = {}
            for p in info:
                if 'spring' in p:
                    spring = p['spring']
                    ends = [bodies[body][0] @ endpoint + bodies[body][1]
                            for body, endpoint in zip(spring['bodies'], spring['ends'])]
                    z = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
                    x = bodies[spring['bodies'][0]][0] @ np.asarray(spring['basis'])[:, 0]
                    x -= z * (x @ z)
                    x /= np.linalg.norm(x)
                    a = np.column_stack((x, np.cross(z, x), z))
                    position = np.mean(ends, axis=0)
                    scales[p['node']] = round(float(np.linalg.norm(ends[1] - ends[0]) / spring['length']), 8)
                    transforms.append(np.round(np.r_[position, Rotation.from_matrix(a).as_quat()], 6).tolist())
                    continue
                a, t = bodies.get(p['body'], (np.eye(3), np.zeros(3)))
                position = a @ p['center'] + t
                transforms.append(np.round(np.r_[position, Rotation.from_matrix(a).as_quat()], 6).tolist())
            frames.append(dict(phase=phase, step=step, transforms=transforms))
            if scales:
                frames[-1]['scales'] = scales
        objects = RecordedObjects(source, task, task_source)
        for obj in objects.objects:
            mesh = obj['mesh'].copy()
            obj['center'] = mesh.bounds.mean(axis=0)
            mesh.vertices -= obj['center']
            node = f'object_{len(info):03d}'
            scene.add_geometry(mesh, node_name=node, geom_name=node)
            info.append(dict(node=node, name=obj['name'], label=obj['name'], body=obj['body'],
                             kind='task object', role='object', taskObject=True, context=obj['context'],
                             color=obj['color'], opacity=obj['opacity'], center=obj['center'].tolist(), support=False))
            if 'state' in obj:
                info[-1]['state'] = obj['state']
            if obj.get('fragment'):
                info[-1]['illustration'] = True
            for frame in frames:
                if 'state' in obj:
                    frame.setdefault('objectVisibility', {})[node] = objects.visible(obj, frame['step'])
                    frame['cracked'] = objects.is_cracked(frame['step'])
                transform, scale = objects.transform(obj, frame['step'])
                frame['transforms'].append(transform)
                if scale != 1:
                    frame.setdefault('objectScales', {})[node] = scale
        data = dict(task=task, units='mm', parts=info, frames=frames,
                    objectNote=('Revised narrow-tip research CAD. The nut splits at the recorded failure threshold; shell separation is illustrative, not simulated fracture. This revision is separate from the paper’s reported evaluation.' if task == 'force_amplifier' else
                                'The cable is a rigid illustration attached to the recorded plug; the port row is translucent.' if task == 'rj45_unplug' else
                                'Task objects use simplified geometry and their own recorded scene poses.'),
                    note=('Revised narrow-tip CAD in newly recorded rigid-body poses. ' if task == 'force_amplifier' else 'Frozen CAD used for paper renders, in recorded rigid-body poses. ') +
                         'The retrieval spring follows its two recorded attachment seats; other springs and flexible jaws are rigid approximations. '
                         'Exploded spacing is a viewing aid, not a simulated configuration.')
        (out / f'{task}.glb').write_bytes(scene.export(file_type='glb'))
        (out / f'{task}.json').write_text(json.dumps(data, separators=(',', ':')) + '\n')
        manifest.append(dict(task=task, parts=len(info), poses=len(frames),
                             sources=[dict(path=str(p.relative_to(source)), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                                      for p in dict.fromkeys((mesh_source, pose_source, objects.path,
                                                             *(source / p for p in objects.geometry_sources)))]))
        print(task, len(info), 'parts,', len(frames), 'recorded poses', flush=True)
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
