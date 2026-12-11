"""Lightweight task geometry, animated by the paper's frozen scene recordings.

Geometry is deliberately simplified; dimensions follow the task models / paper
renderer. All dynamic objects use their own recorded body, in the gripper frame.
"""
import os
import re
import sys
import json

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation, Slerp


class RecordedObjects:
    def __init__(self, source, task, record_dir=None):
        self.source, self.task = source, task
        self.path = (record_dir or source / 'outputs/figures_work/frozen') / f'{task}_record.npz'
        self.record = np.load(self.path, allow_pickle=False)
        self.names = [str(n).split('/')[-1] for n in self.record['body_labels']]
        self.steps = self.record['step'].astype(float)
        self.objects = []
        self.geometry_sources = []
        self.build()

    def body(self, name, step):
        if name == 'world':
            return np.eye(3), np.zeros(3)
        q = self.record['body_q'][:, self.names.index(name)]
        j = int(np.clip(np.searchsorted(self.steps, step), 0, len(q) - 1))
        i = max(0, j - 1)
        if j == i or step >= self.steps[j]:
            return Rotation.from_quat(q[j, 3:]).as_matrix(), q[j, :3].astype(float) * 1000
        f = float(np.clip((step - self.steps[i]) / (self.steps[j] - self.steps[i]), 0, 1))
        r = Slerp([0, 1], Rotation.from_quat(q[[i, j], 3:]))([f]).as_matrix()[0]
        return r, ((1 - f) * q[i, :3].astype(float) + f * q[j, :3].astype(float)) * 1000

    def add(self, name, mesh, body, color, context=False, opacity=1):
        self.objects.append(dict(name=name, mesh=mesh, body=body, color=color,
                                 context=context, opacity=opacity))

    @staticmethod
    def box(lo, hi):
        lo, hi = np.array(lo), np.array(hi)
        m = trimesh.creation.box(hi - lo)
        m.apply_translation((lo + hi) / 2)
        return m

    def build(self):
        task = self.task
        if task == 'advil_cap':
            # The paper's close-up geometry, calibrated at the seated/pressed pose.
            # Keep cap and bottle independent so removal does not lift the bottle.
            sys.path.insert(0, str(self.source))
            os.environ['HOW_IT_WORKS_CACHE'] = str(self.path.parent)
            from dexdesigner.usecases import how_it_works as H
            from dexdesigner.usecases.buildcheck import load_snapshots
            H.snapshots = lambda name: load_snapshots(self.path.parent / f'{name}.npz')
            snaps = H.snapshots(task)
            snap = snaps[6]
            step = int(re.search(r'step (\d+)', snap['label']).group(1))
            rg, tg = self.body('right_gripper', step)
            for name, vertices, faces, _, _ in H.advil_spec().objects(snap):
                mesh = trimesh.Trimesh(vertices, faces, process=False)
                pieces = mesh.split(only_watertight=False) if name == 'cap tabs' else [mesh]
                for k, piece in enumerate(pieces):
                    world = np.asarray(piece.vertices) @ rg.T + tg
                    body = 'sq_bottle' if name == 'bottle' else 'sq_cap'
                    if name == 'cap tabs':
                        body = min(('sq_tab0', 'sq_tab1'), key=lambda b: np.linalg.norm(world.mean(0) - self.body(b, step)[1]))
                    rb, tb = self.body(body, step)
                    piece.vertices = (world - tb) @ rb
                    label = {'cap': 'Medicine cap', 'bottle': 'Medicine bottle', 'cap tabs': f'Safety tab {k + 1}'}[name]
                    self.add(label, piece, body, '#b86128' if name == 'bottle' else '#dfc1a1' if name == 'cap tabs' else '#f3ead9')
            self.geometry_sources = ['dexdesigner/usecases/how_it_works.py']
        elif task == 'padlock_key':
            # Lock frame origin: keyway face; +y enters the body. Leave the
            # 8 x 2.4 mm keyway open rather than placing a solid box over the key.
            boxes = [self.box((-20, 0, -10.7), (-4, 33, 10.7)),
                     self.box((4, 0, -10.7), (20, 33, 10.7)),
                     self.box((-4, 0, 1.2), (4, 33, 10.7)),
                     self.box((-4, 0, -10.7), (4, 33, -1.2)),
                     self.box((-4, 25, -1.2), (4, 33, 1.2))]
            self.add('Padlock body', trimesh.util.concatenate(boxes), 'lock_body', '#c79d45')
            # U-shaped shackle, 7 mm diameter, 16 mm internal width.
            parts = []
            for x in (-11.5, 11.5):
                m = trimesh.creation.cylinder(3.5, 18, sections=24)
                m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
                m.apply_translation((x, 35, 0)); parts.append(m)
            bow = trimesh.creation.torus(11.5, 3.5, major_sections=48, minor_sections=12)
            keep = bow.vertices[:, 1] >= -1e-6
            bow.update_faces(keep[bow.faces].all(1)); bow.remove_unreferenced_vertices()
            bow.apply_translation((0, 44, 0)); parts.append(bow)
            self.add('Padlock shackle', trimesh.util.concatenate(parts), 'shackle', '#aebbc4')
            self.geometry_sources = ['dexdesigner/usecases/padlock_key/lock.py']
        elif task == 'card_pickup':
            self.add('Card · 0.76 mm thick', self.box((-27, -42.8, -.38), (27, 42.8, .38)), 'card', '#ca7951')
            sys.path.insert(0, str(self.source))
            from dexdesigner.usecases.card_pickup import task as ct
            setup = ct.Setup()
            stand = []
            for c, half, *extra in ct.stand_parts(setup).values():
                m = self.box(-np.array(half) * 1000, np.array(half) * 1000)
                r = Rotation.from_euler('y', setup.slot_lean_deg + (extra[0] if extra else 0), degrees=True).as_matrix()
                m.vertices = m.vertices @ r.T + np.array(c) * 1000
                stand.append(m)
            self.add('Card holder', trimesh.util.concatenate(stand), 'world', '#948679', context=True, opacity=.5)
            self.add('Pickup mat', self.box((390, -380, 750), (710, -60, 752)), 'world', '#7b8990', context=True, opacity=.14)
            self.geometry_sources = ['dexdesigner/usecases/card_pickup/task.py']
        elif task == 'force_amplifier':
            self.add('Intact hazelnut', trimesh.creation.icosphere(3, 10.5), 'nut', '#a86532')
            self.objects[-1]['state'] = 'intact'
            self.add('Hazelnut kernel', trimesh.creation.icosphere(3, 7), 'nut', '#e1bd82')
            self.objects[-1]['state'] = 'cracked'
            for sign in (-1, 1):
                self.add(f'Broken shell {1 if sign < 0 else 2} · illustration', self.shell_half(sign), 'nut', '#a86532')
                self.objects[-1].update(state='cracked', fragment=sign)
            self.crack_step = float(self.steps[np.flatnonzero(self.record['r_cracked'] > .5)[0]])
            self.geometry_sources = ['dexdesigner/usecases/force_amplifier/task.py']
        elif task == 'rj45_unplug':
            self.add('Target Ethernet plug', self.box((-9, -5.84, -3.3), (13.5, 5.84, 3.3)), 'rj45_plug', '#f1c35f')
            self.add('Connector latch tab', self.box((-16, -1.8, 0), (0, 1.8, .8)), 'rj45_tab', '#c18933')
            cable = trimesh.creation.cylinder(3, 70, sections=24)
            cable.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (0, 1, 0)))
            cable.apply_translation((-43, 0, 0))
            self.add('Target cable · rigid illustration', cable, 'rj45_plug', '#dca638')
            for k in (-2, -1, 1, 2):
                m = self.box((-9, k * 13.97 - 5.84, -3.3), (13.5, k * 13.97 + 5.84, 3.3))
                self.add(f'Neighboring plug {k:+d}', m, 'rj45_neighbours', '#8b9ba7', context=True, opacity=.55)
            # Port frame with open slots, so the target is visible inside the jack.
            bars = [self.box((0, -36, 4.7), (18, 36, 9)), self.box((0, -36, -9), (18, 36, -3.7))]
            for k in (-2.5, -1.5, -.5, .5, 1.5, 2.5):
                bars.append(self.box((0, k * 13.97 - .7, -3.7), (18, k * 13.97 + .7, 4.7)))
            self.add('Port row', trimesh.util.concatenate(bars), 'rj45_port', '#667b8b', context=True, opacity=.3)
            self.geometry_sources = ['dexdesigner/usecases/rj45_unplug/jack.py']
        elif task == 'scissor_latch':
            self.add('Retrieval cube · 36 mm', self.box((-18, -18, -18), (18, 18, 18)), 'cube', '#e4a23c')
            tank_file = self.path.parent / 'scissor_latch_results.json'
            t = json.loads(tank_file.read_text())['tank']
            x, y = t['x'] * 1000, t['y'] * 1000
            hx, hy = t['inner_x'] * 500, t['inner_y'] * 500
            rim = 750 - t['rim_below_table'] * 1000
            floor = rim - t['depth'] * 1000 - 18
            wet = rim - t['water_below_rim'] * 1000
            edges = [self.box((x - hx, y - hy, floor - 2), (x + hx, y + hy, floor))]
            for xx in (x - hx, x + hx):
                for yy in (y - hy, y + hy):
                    edges.append(self.box((xx - .8, yy - .8, floor), (xx + .8, yy + .8, rim)))
            for yy in (y - hy, y + hy):
                edges.append(self.box((x - hx, yy - .8, rim - .8), (x + hx, yy + .8, rim + .8)))
            for xx in (x - hx, x + hx):
                edges.append(self.box((xx - .8, y - hy, rim - .8), (xx + .8, y + hy, rim + .8)))
            self.add('Water tank outline', trimesh.util.concatenate(edges), 'world', '#7ba5bc', context=True, opacity=.24)
            self.add('Water surface', self.box((x - hx, y - hy, wet - .3), (x + hx, y + hy, wet + .3)), 'world', '#5ea5cb', context=True, opacity=.14)
            self.geometry_sources = ['docs/figures/src/tank.py', str(tank_file.relative_to(self.source))]
        for obj in self.objects:
            assert obj['body'] == 'world' or obj['body'] in self.names, obj['body']

    @staticmethod
    def shell_half(sign):
        # Hollow shell, with a matching jagged fracture rim. Separation is an
        # illustration of the recorded threshold, not a fracture simulation.
        rings, sectors = 14, 64
        vertices, faces = [], []
        for radius in (10.5, 8.1):
            for i in range(rings + 1):
                for j in range(sectors):
                    a = 2 * np.pi * j / sectors
                    rim = np.pi / 2 + sign * (.07 * np.sin(11*a) + .035 * np.sin(23*a))
                    t = i / rings * rim
                    vertices.append([radius*np.sin(t)*np.cos(a), sign*radius*np.cos(t), radius*np.sin(t)*np.sin(a)])
        layer = (rings+1)*sectors
        for k in (0, 1):
            for i in range(rings):
                for j in range(sectors):
                    a=k*layer+i*sectors+j; b=k*layer+i*sectors+(j+1)%sectors
                    for tri in ((a,b,b+sectors),(a,b+sectors,a+sectors)):
                        faces.append(tri if k == 0 else tri[::-1])
        for j in range(sectors):
            a=rings*sectors+j; b=rings*sectors+(j+1)%sectors
            faces.extend(((a,a+layer,b+layer),(a,b+layer,b)))
        m=trimesh.Trimesh(vertices,faces,process=True)
        m.fix_normals()
        return m

    def is_cracked(self, step):
        i = int(np.clip(np.searchsorted(self.steps, step, side='right')-1, 0, len(self.steps)-1))
        return bool(self.record['r_cracked'][i] > .5)

    def visible(self, obj, step):
        return 'state' not in obj or self.is_cracked(step) == (obj['state'] == 'cracked')

    def transform(self, obj, step):
        rg, tg = self.body('right_gripper', step)
        rb, tb = self.body(obj['body'], step)
        center = obj['center']
        r = rg.T @ rb
        scale = 1.0
        if obj.get('fragment') and self.is_cracked(step):
            rb, tb = self.body('nut', self.crack_step)
            amount = min(1., .25 + max(0., step-self.crack_step)/25)
            sign = obj['fragment']
            rb = rb @ Rotation.from_euler('x', sign * amount * 70, degrees=True).as_matrix()
            tb = tb + np.array([sign * 14 * amount, sign * 18 * amount, -5 * amount])
            r = rg.T @ rb
        t = rg.T @ (rb @ (center * scale) + tb - tg)
        return np.round(np.r_[t, Rotation.from_matrix(r).as_quat()], 6).tolist(), scale
