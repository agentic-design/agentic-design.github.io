#!/usr/bin/env python3
"""Regression check: both retrieval spring ends must track their recorded seats.

Uses the research Python environment (NumPy, SciPy) and trusted local assets.
python scripts/check_spring.py --source /path/to/dexdesigner-dev
"""
import argparse
import json
import pickle
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
args = parser.parse_args()
frozen = args.source / 'outputs/figures_work/frozen'
with (frozen / 'scissor_latch.pkl').open('rb') as f:
    original = pickle.load(f)
record = np.load(frozen / 'scissor_latch_record.npz', allow_pickle=False)
model = json.loads((Path(__file__).resolve().parents[1] / 'assets/models/scissor_latch.json').read_text())
spring_index, spring = next((i, p) for i, p in enumerate(model['parts']) if p['name'] == 'toggle_spring')
labels = [str(n).split('/')[-1] for n in record['body_labels']]

# Recover the reference end planes from the source CAD, independently of the export.
vertices = np.asarray(original['parts']['toggle_spring']['v'])
mean = vertices.mean(axis=0)
axis = np.linalg.svd(vertices - mean, full_matrices=False)[2][0]
projection = (vertices - mean) @ axis
ends = [mean + projection.min() * axis, mean + projection.max() * axis]
barrel = original['parts']['strut_barrel']['v'].mean(axis=0)
if np.linalg.norm(ends[1] - barrel) < np.linalg.norm(ends[0] - barrel):
    ends.reverse()
length = np.linalg.norm(ends[1] - ends[0])
rg0, tg0 = original['ref']['right_gripper']
worst = 0.0
centers = []
for frame in model['frames']:
    index = int(np.flatnonzero(record['step'] == frame['step'])[0])
    poses = record['body_q'][index].astype(float)
    rotations = Rotation.from_quat(poses[:, 3:]).as_matrix()
    g = labels.index('right_gripper')
    rg, tg = rotations[g], poses[g, :3]
    expected = []
    for body, endpoint in zip(('right_strut_barrel', 'right_strut_rod'), ends):
        b = labels.index(body)
        r0, t0 = original['ref'][body]
        reference_point = (rg0.T @ r0).T @ (endpoint / 1000 - rg0.T @ (t0 - tg0))
        world_point = rotations[b] @ reference_point + poses[b, :3]
        expected.append(rg.T @ (world_point - tg) * 1000)
    t = frame['transforms'][spring_index]
    r = Rotation.from_quat(t[3:]).as_matrix()
    scale = frame['scales'][spring['node']]
    actual = [r @ [0, 0, sign * length * scale / 2] + t[:3] for sign in (-1, 1)]
    error = float(np.max(np.linalg.norm(np.asarray(actual) - expected, axis=1)))
    worst = max(worst, error)
    assert error < 1e-4, (frame['step'], error)
    centers.append(t[:3])
assert np.max(np.ptp(centers, axis=0)) > 100, 'Spring is still fixed while the linkage travels.'
print(f'PASS: both spring ends follow the recorded seats in {len(model["frames"])} poses; max error {worst:.8f} mm.')
