from pathlib import Path
import json,pickle,numpy as np
from dexdesigner.usecases.force_amplifier import design,cad,task
from dexdesigner.usecases import buildcheck,explainer,cadparts
out=Path('outputs/website_model_revisions/nut_tip').resolve();out.mkdir(parents=True,exist_ok=True)
design.CAD_DIR=out/'cad'
d=design.ToggleCracker()
cad.export(d,design.CAD_DIR)
rec=cad.build_record(d)
parts={}
for name,p in rec.parts.items():
 m=cadparts.to_trimesh(p.solid,tolerance=.05)
 parts[name]=dict(v=np.asarray(m.vertices),f=np.asarray(m.faces),body=p.body,kind=p.kind,spec=p.spec)
with (out/'force_amplifier.pkl').open('wb') as f:pickle.dump(parts,f)
r=explainer.Recorder(every=1);snaps=[];cracked=False

def capture(sim,probe,phase,step,row):
 global cracked
 r.capture(sim,phase,step,{**row,'cracked':probe.cracked})
 if phase in ('placed','close','hold','open'):
  first=probe.cracked and not cracked
  if step%5==0 or first:
   name='crack' if first else phase
   snaps.append(buildcheck.snapshot_from_mujoco(probe.m,probe.d,d,label=f'task {name} step {step}'))
  cracked=probe.cracked
result=task.evaluate(d,capture=capture,out_dir=out/'run')
trace=result.pop('trace',None)
(out/'results.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
r.save(out/'force_amplifier_record.npz',meta={'nominal_run':result,'revision':'narrow steel contact tip'})
buildcheck.save_snapshots(out/'force_amplifier.npz',snaps)
print('RESULT',json.dumps(result,default=str),flush=True)
print('SAVED',out,len(snaps),'poses',flush=True)
