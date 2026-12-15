"""Export full CAD from the exact historical revision used in each replay.
Fresh interpreter per case, run from the research root. No current CAD substitution.
"""
import os, sys, json, pickle, importlib.util, dataclasses
from pathlib import Path
import numpy as np
ROOT=Path.cwd();spec=importlib.util.spec_from_file_location('iteration_throughput',ROOT/'dexdesigner/throughput.py');T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
task,condition=sys.argv[1:3];out=Path(os.environ.get('CAD_REPLAY_ROOT',ROOT/'outputs/iteration_renders'))/f'{task}_{condition}';meta=json.loads((out/'evidence.json').read_text());ref=meta['study']['commit'];wt=T.use(ref)
import trimesh
from types import SimpleNamespace
def to_trimesh(solid,tolerance=.05):
 v,f=solid.tessellate(tolerance,.2)
 return trimesh.Trimesh(np.array([tuple(x) for x in v]),np.array(f),process=True)
cp=SimpleNamespace(to_trimesh=to_trimesh)
parts={};springs=[]
if task=='tank':
 from dexdesigner.mechanism import cad
 from dexdesigner.mechanism.components import scissor_latch, ToggleStrut
 if (wt/'dexdesigner/mechanism/m25.py').exists():
  from dexdesigner.mechanism.m25 import m25_design,scissor_latch_m25
  design=m25_design('625');composition=scissor_latch_m25()
 else:
  from dexdesigner.mechanism.scissor_latch import ScissorLatch
  design=ScissorLatch();composition=scissor_latch()
 asm=cad.build(design,composition=composition)
 for name,(solid,body,color) in asm.parts.items():
  mesh=cp.to_trimesh(solid,tolerance=.05)
  parts[name]=dict(v=np.asarray(mesh.vertices),f=np.asarray(mesh.faces),body=body,color=color,kind='hardware' if name.startswith(('pin_','screw_','nut_','bearing_','washer_','toggle_spring','strut_anchor')) else 'printed')
 ctx=composition.context(design);component=next(c for c in composition.components if isinstance(c,ToggleStrut));anchor,end=component._geometry(ctx,ctx.s_ref);axis=(end-anchor)/np.linalg.norm(end-anchor)
 springs.append(dict(name='toggle_spring',ends=[(anchor+axis*design.STRUT_SEAT)*1000,(end-axis*design.STRUT_COLLAR)*1000],bodies=['strut_barrel','strut_rod'],wire=design.toggle_spring.wire*1000,diameter=design.toggle_spring.mean_diameter*1000,turns=design.toggle_spring.active_coils+2))
 joints,bonds=asm.joints,asm.bonds
elif task=='card':
 if not (wt/'dexdesigner/usecases/card_pickup/cad.py').exists():raise RuntimeError('This revision has no fabrication CAD. Do not render as a physical assembly.')
 from dexdesigner.usecases.card_pickup import cad
 from dexdesigner.usecases.card_pickup.design import CardPickup
 captured=[];original=cad.spring_tube
 def capture(F,axis_pt,axis,seat_mm,length,spring):
  a=np.asarray(axis_pt)+np.asarray(axis)*seat_mm;b=a+np.asarray(axis)*length
  captured.append(dict(ends=[a,b],wire=spring.wire*1000,diameter=spring.mean_diameter*1000,turns=spring.active_coils+2))
  return original(F,axis_pt,axis,seat_mm,length,spring)
 cad.spring_tube=capture;design=CardPickup();rec=cad.build_record(design)
 for name,part in rec.parts.items():
  mesh=cp.to_trimesh(part.solid,tolerance=.05);parts[name]=dict(v=np.asarray(mesh.vertices),f=np.asarray(mesh.faces),body=part.body,color=part.colour,kind=part.kind)
 for item,sp in zip(captured,rec.springs):
  a,b=item['ends'];seats=list(sp.seats)
  # Assign ends to their actual seat surfaces, rather than following just one body.
  from scipy.spatial import cKDTree
  trees=[cKDTree(parts[n]['v']) for n in seats]
  direct=trees[0].query(a)[0]+trees[1].query(b)[0];reverse=trees[0].query(b)[0]+trees[1].query(a)[0]
  if reverse<direct:seats.reverse()
  springs.append(dict(name=sp.name,bodies=[parts[n]['body'] for n in seats],**item))
 joints=[dataclasses.asdict(j) for j in rec.joints];bonds=[dataclasses.asdict(b) for b in rec.bonds]
elif task=='plug':
 from dexdesigner.usecases.rj45_unplug import cad
 from dexdesigner.usecases.rj45_unplug.design import RJ45Unplug
 design=RJ45Unplug();rec=cad.build_record(design)
 for name,part in rec.parts.items():
  mesh=cp.to_trimesh(part.solid,tolerance=.05);parts[name]=dict(v=np.asarray(mesh.vertices),f=np.asarray(mesh.faces),body=part.body,color=part.colour,kind=part.kind)
 drawn=cad.spring_ends();shift=(design.stroke-design.q_contact)*1000
 for side,sign in cad.SIDES:
  for base,(spring,short,long_,over,inside,seats,duty) in cad.springs(design).items():
   if base not in drawn:continue  # enclosed centring spring has no explicit CAD solid in this revision
   ends=np.array(drawn[base],float);ends[:,1]=sign*(ends[:,1]+shift)
   names=[n+'_'+side for n in seats]
   springs.append(dict(name=base+'_'+side,ends=ends,bodies=[parts[n]['body'] for n in names],wire=spring.wire*1000,diameter=spring.mean_diameter*1000,turns=spring.active_coils+2))
 joints=[dataclasses.asdict(j) for j in rec.joints];bonds=[dataclasses.asdict(b) for b in rec.bonds]
else:raise ValueError(task)
raw=dict(task=task,condition=condition,commit=ref,parts=parts,springs=springs,joints=joints,bonds=bonds)
with (out/'full-cad.pkl').open('wb') as f:pickle.dump(raw,f)
# Topological connectivity is recorded separately from geometric and strength checks.
neighbors={n:set() for n in parts}
for j in joints:
 names=list(j['parts']);pin=j.get('pin')
 if pin:names.append(pin)
 for a in names:
  for b in names:
   if a!=b:neighbors.setdefault(a,set()).add(b)
for bond in bonds:
 names=list(bond['parts'])+list(bond.get('fasteners',[]))
 for a in names:
  for b in names:
   if a!=b:neighbors.setdefault(a,set()).add(b)
for spring in springs:
 for name,part in parts.items():
  if part['body'] in spring['bodies']:
   neighbors[spring['name']].add(name);neighbors[name].add(spring['name'])
seen=set();todo=[n for n in neighbors if n.startswith('stock:')]
# Older tank bond records name the carriage interfaces explicitly.
while todo:
 n=todo.pop()
 if n in seen:continue
 seen.add(n);todo.extend(neighbors.get(n,()))
report=dict(commit=ref,cad_parts=len(parts),springs=len(springs),joints=len(joints),bonds=len(bonds),connection_graph_unreached=sorted(set(parts)-seen),note='CAD inventory and declared connection graph. Not a new physical or full strength validation.')
(out/'cad-inventory.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
