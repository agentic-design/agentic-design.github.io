"""Check fixed pivot coincidence through each complete CAD replay.
Sliding latch stacks are deliberately excluded from this fixed-pivot check.
This does not test strength or manufacturing tolerances.
"""
import pickle,json,numpy as np,mujoco
from pathlib import Path
for case in ['card_coopt','tank_initial','tank_coopt']:
 p=Path('outputs/iteration_renders')/case;raw=pickle.load(open(p/'full-cad.pkl','rb'));scene=json.loads((p/'cad-scene/scene.json').read_text());z=np.load(p/'cad-scene/scene.npz');poses=z['body_poses'];m=mujoco.MjModel.from_binary_path(str(p/'model.mjb'));r=mujoco.MjModel.from_xml_path(str(p/'robot.xml'));d=mujoco.MjData(r);mujoco.mj_forward(r,d);Rg=d.xmat[r.body('right_gripper').id].reshape(3,3);tg=d.xpos[r.body('right_gripper').id];out=[]
 def name(b):return {'mount:left':'right_tip_left','mount:right':'right_tip_right','gripper':'right_gripper'}.get(b,'right_'+b)
 def bid(n):
  ids=[i for i in range(m.nbody) if m.body(i).name.endswith('_'+n)];assert len(ids)==1;return ids[0]
 for j in raw['joints']:
  point=j.get('point')
  if point is None or j['kind']=='slide' or j.get('name')=='latch':continue
  points=[]
  for b in j['bodies']:
   n=name(b);i=r.body(n).id;R=Rg.T@d.xmat[i].reshape(3,3);t=Rg.T@(d.xpos[i]-tg);local=(np.array(point)-t)@R;P=poses[:,bid(n)];points.append(np.einsum('tij,j->ti',P[:,:3,:3],local)+P[:,:3,3])
  err=max(np.linalg.norm(a-b,axis=1).max()*1000 for a in points for b in points)
  out.append(dict(joint=j.get('name',j.get('sim')),max_anchor_separation_mm=round(float(err),4)))
 assert scene['audit']['housing_present'] and not scene['audit']['unmapped_parts']
 assert max(x['max_anchor_separation_mm'] for x in out)<.25,(case,'pivot attachment mismatch')
 print(case,sorted(out,key=lambda x:x['max_anchor_separation_mm'],reverse=True)[:6]);report=scene['audit'];report['joint_anchor_checks']=out;report['max_joint_anchor_separation_mm']=max(x['max_anchor_separation_mm'] for x in out);report['note']='Fixed-pivot checks only; the latch pin also passes through a sliding slot, so that compound hardware stack is excluded. Distances are simulation closure residuals, not fabricated-part tolerances or a strength certificate.';(p/'cad-scene/attachment-checks.json').write_text(json.dumps(report,indent=2)+'\n')

# Publish one reviewable inventory alongside the videos.
combined={'note':'Full CAD inventory and animation binding checks, not new strength, manufacturability or physical-success tests. The initial card commit has no fabrication CAD and is not rendered.','cases':[]}
for case in ['tank_stock','tank_initial','tank_coopt','card_stock','card_coopt']:
 p=Path('outputs/iteration_renders')/case;item=json.loads((p/'cad-scene/audit.json').read_text())
 if not case.endswith('stock'):
  raw=pickle.load(open(p/'full-cad.pkl','rb'));item['parts']=[dict(name=n,body=v['body'],kind=v['kind']) for n,v in raw['parts'].items()];item['springs']=[dict(name=s['name'],seat_bodies=s['bodies']) for s in raw['springs']];item['pivot_checks']=json.loads((p/'cad-scene/attachment-checks.json').read_text())
 combined['cases'].append(item)
Path('website/assets/iterations/cad-render-audit.json').write_text(json.dumps(combined,indent=2)+'\n')
