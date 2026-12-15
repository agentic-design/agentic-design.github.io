"""Record the selection rule and matched placements for three positive comparisons.
Use existing full-CAD exporters with CAD_REPLAY_ROOT=outputs/baseline_showcase.
"""
from pathlib import Path
import json,hashlib
ROOT=Path.cwd();WORK=ROOT/'outputs/baseline_showcase';OUT=ROOT/'website/assets/comparisons';OUT.mkdir(exist_ok=True)
settings=json.loads((ROOT/'docs/ablation_data/throughput.json').read_text());study=settings['tasks']
rules={
 'card':(13,'All stock trials fail. Select the stock trial with the smallest final distance from the slot plane (across_mm); this ranks recorded final alignment, not successful grasping. Pair AGCCD at the identical placement.'),
 'plug':(22,'Select successful stock trials first, then lowest duration, then greatest extraction distance. All nine successful stock trials take 17.84 s; placement 22 has the greatest extraction (95.25 mm). Pair AGCCD at the identical placement.'),
 'tank':(6,'All 40 stock trials are tied at zero cube rise and no retrieval. Placement 6 illustrates that tie alongside a successful AGCCD trial at the same placement; it is not uniquely better than the other stock trials.')}
cameras={'card':dict(center=[.55,-.22,.825],az=320,el=28,scale=.44),'tank':dict(center=[.2,-.64,.44],az=196,el=10,scale=1.05),'plug':dict(center=[.40,-.30,.90],az=225,el=23,scale=.34)}
for task,(placement,rule) in rules.items():
 conditions={};logs={}
 for condition in ['stock','coopt']:
  p=WORK/f'{task}_{condition}';e=json.loads((p/'evidence.json').read_text());assert e['success_agrees'] and e['placement']==placement
  if condition=='coopt':assert e['replay']['success']
  e['selection']=rule;(p/'evidence.json').write_text(json.dumps(e,indent=2)+'\n')
  jobfile=p/'cad-scene/scene.json';j=json.loads(jobfile.read_text());j.update(resolution=([608,684] if task=='tank' else [960,840]),camera=cameras[task],frame_step=2,hide_robot_arm=(task!='tank'));jobfile.write_text(json.dumps(j,indent=2)+'\n')
  source=ROOT/e['source']/'episodes.jsonl';rows=[json.loads(l) for l in source.read_text().splitlines()];logs[condition]=[r for r in rows if r['split']=='test'];assert len(logs[condition])==40
  conditions[condition]=dict(placement=placement,original=e['original'],replay=e['replay'],study=e['study'],record_sha256=hashlib.sha256((p/'record.npz').read_bytes()).hexdigest(),render_inventory=json.loads((p/'cad-scene/audit.json').read_text()),source=dict(path=str(source.relative_to(ROOT)),sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
 assert conditions['stock']['original']['error_mm_deg']==conditions['coopt']['original']['error_mm_deg']
 if task=='card':assert min(logs['stock'],key=lambda r:(not r['success'],r['across_mm']))['placement']==placement
 if task=='plug':assert min(logs['stock'],key=lambda r:(not r['success'],r['seconds'],-r['out_mm']))['placement']==placement
 if task=='tank':assert all(not r['success'] and r['cube_raised_mm']==0 for r in logs['stock'])
 (OUT/f'{task}.json').write_text(json.dumps(dict(task=task,selection=rule,conditions=conditions,all_held_out_trials=logs,settings=settings['settings'],scope='Selected illustrative simulation replays, not additional benchmark trials. Full 40-placement rates are shown alongside. Matching recorded design, task world, policy and placement; exact CAD geometry. All outcomes agree with historical logs.'),indent=2)+'\n')
 print(task,'placement',placement,'matched and outcome checked')
