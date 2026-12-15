"""Re-record a named historical held-out episode without changing its parameters.

Run in a fresh interpreter from the research repository root:
  .venv/bin/python website/scripts/record_iterations.py card stock 0
The saved rollout is a new replay, compared explicitly with the historical log.
"""
import os
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
spec = importlib.util.spec_from_file_location('iteration_throughput', ROOT/'dexdesigner/throughput.py')
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
task, condition, placement = sys.argv[1], sys.argv[2], int(sys.argv[3])
summary = json.loads((ROOT/'docs/ablation_data/throughput.json').read_text())['tasks'][task][condition]
ref, world = summary['commit'], summary['world']
source = ROOT/f'outputs/paper/throughput_no_effort/{task}/{condition}_{ref}_in_{world}'
rows = [json.loads(line) for line in (source/'episodes.jsonl').read_text().splitlines()]
original = next(r for r in rows if r['split']=='test' and r['placement']==placement)
calibration = next(r for r in rows if r['split']=='calibrate')
info = json.loads((source/'info.json').read_text())
info['hang'] = calibration.get('hang')
worktree = T.use(world)
import mujoco

out = Path(os.environ.get('CAD_REPLAY_ROOT', ROOT/'outputs/iteration_renders'))/f'{task}_{condition}'
out.mkdir(parents=True,exist_ok=True)
# Historical MJCFs may reference a temporary checkout that no longer exists.
# Resolve only file locations; retain all geometry and physical parameters.
if task == 'card' and condition == 'coopt':
    from dexdesigner.usecases.card_pickup import sim_meshes
    sim_meshes()  # rebuild visual meshes from the historical commit in its worktree
original_asset = Path(info['asset'])
xml = ET.parse(original_asset)
relocations = []
for element in xml.getroot().iter():
    name = element.get('file')
    if not name:
        continue
    path = Path(name)
    if not path.is_absolute():
        path = original_asset.parent / path
    if not path.exists():
        for marker in ('third-party/', 'outputs/', 'examples/'):
            if marker in str(path):
                tail = str(path).rsplit(marker, 1)[1]
                candidates = [worktree / marker / tail, ROOT / marker / tail]
                candidate = next((p for p in candidates if p.exists()), None)
                if candidate is not None:
                    path = candidate
                    break
    if not path.exists():
        raise FileNotFoundError(path)
    element.set('file', str(path.resolve()))
    relocations.append({'original':name,'resolved':str(path.resolve())})
xml.write(out/'robot.xml')
info['asset'] = str(out/'robot.xml')
qpos, times, phases, actions = [], [], [], []
step = T.Robot.step
saved = False
count = 0

def record(robot, cmd=None):
    global saved, count
    if not saved:
        mujoco.mj_saveModel(robot.m, str(out/'model.mjb'), None)
        saved = True
    try:
        return step(robot,cmd)
    finally:
        count += 1
        if count % 2 == 0:
            qpos.append(robot.d.qpos.copy())
            times.append(count*T.DT)
            phases.append(robot.phase)
            actions.append(getattr(robot,'render_action','Move'))

T.Robot.step = record
for name, label in [('plan','Move arm'),('move','Move arm'),('line','Move tool'),('ramp','Actuate gripper'),('wait','Observe / settle')]:
    original_method = getattr(T.Robot,name)
    def wrapped(self,*args,_fn=original_method,_label=label,**kwargs):
        self.render_action = _label
        return _fn(self,*args,**kwargs)
    setattr(T.Robot,name,wrapped)
result = T.episode(task,info,original['error_mm_deg'],original['params'],out/'run')
np.savez_compressed(out/'record.npz',qpos=qpos,time=times,phase=phases,action=actions)
meta = dict(task=task,condition=condition,placement=placement,original=original,replay=result,study=summary,
            source=str(source.relative_to(ROOT)),selection='First held-out placement where initial failed and evaluated revision succeeded.',
            asset_relocations=relocations,success_agrees=bool(qpos and not result.get('tool_error') and result.get('success')==original['success']))
(out/'evidence.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'task':task,'condition':condition,'frames':len(qpos),'original_success':original['success'],'replay':result,'success_agrees':meta['success_agrees']}),flush=True)
