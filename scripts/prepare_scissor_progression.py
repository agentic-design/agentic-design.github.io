"""Design illustration: a complete scissor reach subassembly, then the latched tool.

Run from the research root. The no-latch poses are CAD construction illustrations,
not historical trials. The final pose comes from the archived successful replay.
"""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
import trimesh
from dexdesigner.mechanism import cad
from dexdesigner.mechanism.components import CarriageAdapters, Composition, Scissor, TipCarrier, TipGuide
from dexdesigner.mechanism.scissor_latch import ScissorLatch

ROOT = Path.cwd()
OUT = ROOT / 'outputs/iteration_renders'
PUBLIC = ROOT / 'website/assets/iterations'
composition = Composition('scissor_reach_only', [CarriageAdapters(), Scissor(), TipCarrier(), TipGuide()])
design = ScissorLatch()
checks = composition.check() + composition.rules(design)
assert all(c.ok for c in checks), [c.line() for c in checks if not c.ok]


def packet(case):
    folder = OUT / case / 'cad-scene'
    folder.mkdir(parents=True, exist_ok=True)
    return folder, dict(case=case, task='tank', condition='illustration', objects=[], springs=[],
                       resolution=[900, 1000], camera=dict(center=[0, 0, -.260], az=24, el=12, scale=.70)), dict(
                           time=np.array([0]), body_poses=np.eye(4)[None,None], geom_poses=np.eye(4)[None,None])


def add(job, arrays, name, v, f, mat):
    i = len(job['objects'])
    job['objects'].append(dict(name=name, mat=mat, body=None, geom=None))
    arrays[f'v{i}'] = np.asarray(v, np.float32)
    arrays[f'f{i}'] = np.asarray(f, np.int32)


def save(folder, job, arrays):
    (folder / 'scene.json').write_text(json.dumps(job, indent=2) + '\n')
    np.savez_compressed(folder / 'scene.npz', **arrays)


# Use the robot's real housing and carriage meshes with the design's mounting frame.
source = OUT / 'tank_initial/cad-scene'
stock = json.loads((source / 'scene.json').read_text())
stock_arrays = np.load(source / 'scene.npz')
rm = mujoco.MjModel.from_xml_path(str(OUT / 'tank_initial/robot.xml'))
rd = mujoco.MjData(rm)
mujoco.mj_forward(rm, rd)
g = rm.body('right_gripper').id
Rg, tg = rd.xmat[g].reshape(3,3), rd.xpos[g]
inventory = []
for case, q in [('scissor_reach', .010), ('scissor_retract', .034)]:
    folder, job, arrays = packet(case)
    assembly = cad.build(design, composition=composition, q_ref=q)
    assert len(assembly.parts) == 29
    assert not any(n.startswith(('slider_', 'strut_', 'toggle_', 'jaw_', 'coupler_')) for n in assembly.parts)
    for name, (solid, body, color) in assembly.parts.items():
        assert solid.is_valid, name
        v, f = solid.tessellate(.04, .15)
        mat = 'steel' if name.startswith(('pin_', 'screw_')) else 'mount' if name.startswith('adapter_') else 'polymer'
        add(job, arrays, name, np.array([tuple(x) for x in v]) / 1000, f, mat)
    for i, obj in enumerate(stock['objects']):
        if obj['name'] not in ['right_gripper_visual0', 'right_tip_left_visual0', 'right_tip_right_visual0']:
            continue
        b = rm.body(obj['name'].split('_visual')[0]).id
        R = Rg.T @ rd.xmat[b].reshape(3,3)
        t = Rg.T @ (rd.xpos[b] - tg)
        if 'tip_' in obj['name']:
            t[1] = np.sign(t[1]) * q
        add(job, arrays, obj['name'], stock_arrays[f'v{i}'] @ R.T + t, stock_arrays[f'f{i}'], 'housing')
    # A fixed reference target makes the reach requirement legible. This is not a rollout.
    cz = float(design.tip_z(.010)) - .060
    cube = trimesh.creation.box(extents=[.036]*3)
    add(job, arrays, 'reference_cube_36mm', cube.vertices + [0,0,cz], cube.faces, 'object')
    base = trimesh.creation.box(extents=[.15,.13,.006])
    add(job, arrays, 'reference_support', base.vertices + [0,0,cz-.021], base.faces, 'fixture')
    save(folder, job, arrays)
    inventory.append(dict(case=case, carriage_opening_per_side_mm=q*1000, cad_parts=list(assembly.parts),
                          joints=assembly.joints, bonds=assembly.bonds))
    print(case, len(assembly.parts), 'parts, all composition/rule checks pass', flush=True)

# Complete latched CAD at a recorded lift pose, including the actually retained cube.
source = OUT / 'tank_coopt/cad-scene'
old = json.loads((source / 'scene.json').read_text())
z = np.load(source / 'scene.npz')
k = 595
folder, job, arrays = packet('scissor_latched')
g = next(o['body'] for o in old['objects'] if o['name']=='right_gripper_visual0')
origin = z['body_poses'][k,g]
inv = np.linalg.inv(origin)
arrays['body_poses'] = np.einsum('ij,bjk->bik', inv, z['body_poses'][k])[None]
arrays['geom_poses'] = np.einsum('ij,gjk->gik', inv, z['geom_poses'][k])[None]
for i, obj in enumerate(old['objects']):
    # Retain every CAD part, housing, carriages and the task cube. Omit the arm and fixtures.
    if obj['name'].startswith('right_') and obj['name'] not in ['right_gripper_visual0','right_tip_left_visual0','right_tip_right_visual0']:
        continue
    if obj['geom'] is not None and not obj['name'].startswith('cube_'):
        continue
    if obj['body'] is None and obj['geom'] is None:
        continue
    n = len(job['objects'])
    job['objects'].append(obj)
    arrays[f'v{n}'], arrays[f'f{n}'] = z[f'v{i}'], z[f'f{i}']
    if obj.get('flex'):
        arrays[f'flex{n}'] = z[f'flex{i}']
job['springs'] = old['springs']
assert len(job['objects']) == 98, len(job['objects'])  # 94 CAD meshes + 3 robot visuals + cube; spring is stored separately
save(folder, job, arrays)

sources = ['dexdesigner/mechanism/components.py','dexdesigner/mechanism/cad.py','dexdesigner/mechanism/scissor_latch.py',
           'outputs/iteration_renders/tank_coopt/record.npz','outputs/iteration_renders/tank_coopt/full-cad.pkl']
report = dict(
    purpose='Scissor only → retention requirement during retraction → add latch.',
    no_latch=dict(components=[c.name for c in composition.components], checks=[c.line() for c in checks], poses=inventory,
                  note='CAD construction illustration, not a scored historical rollout. The part named pin_latch is a structural follower/guide pin, not a latch; there is no slider, toggle spring, coupler or jaw.'),
    latched=dict(case='tank_coopt',record_index=k,record_time_s=float(z['time'][k]),cad_parts=95,
                 note='Complete historical CAD at a recorded lift pose. Every part and the spring are retained. The cube pose is recorded.'),
    benchmark_note='The 8/40 tank condition already has a latch and is separate from the scissor-only illustration.',
    sources=[dict(path=p,sha256=hashlib.sha256((ROOT/p).read_bytes()).hexdigest()) for p in sources])
(PUBLIC / 'scissor-progression.json').write_text(json.dumps(report,indent=2,default=lambda x:float(x))+'\n')
print('Prepared complete scissor-only and latched CAD scenes.',flush=True)
