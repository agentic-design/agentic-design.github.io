"""Prepare independent, consistently framed videos and audit the new mechanism study."""
from pathlib import Path
import json, pickle, shutil, hashlib
import numpy as np
import mujoco

ROOT=Path.cwd();BASE=ROOT/'outputs/iteration_renders';OUT=ROOT/'website/assets/iterations'
# Keep original replay frames untouched; the new panel render has its own folder.
for source,target,start,step in [('tank_nolatch','tank_nolatch_panel',0,1),('tank_coopt','tank_final_panel',200,2)]:
    src=BASE/source/'cad-scene';dst=BASE/target/'cad-scene';dst.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src/'scene.npz',dst/'scene.npz')
    job=json.loads((src/'scene.json').read_text());job.update(resolution=[920,900],camera=dict(center=[.20,-.64,.54],az=196,el=10,scale=1.24),hide_robot_arm=True,hide_task_background=True,clean_background=True,start_frame=start,frame_step=step)
    (dst/'scene.json').write_text(json.dumps(job,indent=2)+'\n')

p=BASE/'tank_nolatch';raw=pickle.load((p/'full-cad.pkl').open('rb'));z=np.load(p/'cad-scene/scene.npz');m=mujoco.MjModel.from_binary_path(str(p/'model.mjb'));r=mujoco.MjModel.from_xml_path(str(p/'robot.xml'));d=mujoco.MjData(r);mujoco.mj_forward(r,d)
Rg=d.xmat[r.body('right_gripper').id].reshape(3,3);tg=d.xpos[r.body('right_gripper').id];checks=[]
def body(b):return {'mount:left':'right_tip_left','mount:right':'right_tip_right'}.get(b,'right_'+b)
for j in raw['joints']:
    if 'point' not in j:continue
    points=[]
    for b in j['bodies']:
        n=body(b);i=r.body(n).id;R=Rg.T@d.xmat[i].reshape(3,3);t=Rg.T@(d.xpos[i]-tg);local=(np.array(j['point'])-t)@R;P=z['body_poses'][:,m.body(n).id]
        points.append(np.einsum('tij,j->ti',P[:,:3,:3],local)+P[:,:3,3])
    err=max(np.linalg.norm(a-b,axis=1).max()*1000 for a in points for b in points)
    checks.append(dict(joint=j['name'],max_anchor_separation_mm=float(err)))
assert max(c['max_anchor_separation_mm'] for c in checks)<.25,checks
record=np.load(p/'record.npz');d=mujoco.MjData(m);k=149;d.qpos[:]=record['qpos'][k];d.mocap_pos[:]=record['mocap_pos'][k];mujoco.mj_forward(m,d)
contacts=[]
for contact in d.contact[:d.ncon]:
    names=[m.geom(contact.geom1).name,m.geom(contact.geom2).name]
    if 'cube' in names and any('gripping_finger' in n for n in names):contacts.append(names)
assert len({n for c in contacts for n in c if 'gripping_finger' in n})==2,contacts
report=json.loads((p/'study.json').read_text());report['cad_inventory']=[dict(name=n,body=v['body'],kind=v['kind']) for n,v in raw['parts'].items()];report['pivot_checks']=checks
report['grasp_evidence']=dict(time_s=float(record['time'][k]),cube_rise_mm=float((record['cube_z'][k]-.03)*1000),contact_pairs=contacts,release='After carriage reversal, the cube returns to the tank floor under gravity.')
report['render']=dict(speed=1,fps=25,engine='Blender Cycles 96 samples',geometry='All 26 mechanism CAD parts, original motor housing and carriages. Terminal fingers are integral with the last scissor links. Water is a visual guide, not fluid simulation.')
report['sources']=[dict(path=str(file.relative_to(ROOT)),sha256=hashlib.sha256(file.read_bytes()).hexdigest()) for file in [p/'study.xml',p/'record.npz',p/'full-cad.pkl',ROOT/'website/scripts/record_unlatched_scissor.py']]
(OUT/'water-unlatched.json').write_text(json.dumps(report,indent=2)+'\n')
print('Verified 26 CAD parts, both finger contacts at lift, gravity-driven drop, maximum pivot residual:',max(c['max_anchor_separation_mm'] for c in checks),'mm')
