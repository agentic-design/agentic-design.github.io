"""Recompute two selected card-carriage FEM cases and retain numerical surface fields.
Run from research root. Does not overwrite research reports or CAD exports.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from dexdesigner.usecases import fem as f
from dexdesigner.usecases import cadparts as cp
OUT=ROOT/'outputs/verification_fem';OUT.mkdir(exist_ok=True)
log=lambda *x:print(*x,flush=True)
log('Building actual card-pickup CAD')
uc=f.usecase('card_pickup');rec=uc['record'];mech=uc['design'].mechanism();part='float_left'
cad=ROOT/'examples/usecases/card_pickup/cad'
loads={s:f.Loads(cad/name) for s,name in [('task','fem_loads.npz'),('stall','fem_loads_stall.npz')]}
old=json.loads((cad/'fem.json').read_text())['parts'][part]
selected=[old['worst_without_artefacts'],max((c for c in old['cases'] if c['case']['source']=='stall' and c['valid']),key=lambda c:c['peaks_MPa']['von_mises'])]
cases=[f.Case(**r['case']) for r in selected]
dirs,orientation=f.build_direction(rec.parts[part].solid,cad/'stl'/f'{part}.stl')
fe,results,conv=f.analyse_part(rec,[part],cases,loads,{k:f.Couplings(rec,mech) for k in loads},mech,f.MATERIALS['PLA'],{part:dirs},max_levels=3,log=log)
assert conv['converged'],conv
arrays={'points':fe.model.mesh.p.T,'triangles':fe.model.mesh.facets[:,fe.model.bf].T}
clean=[]
for name,r in zip(['task','jam'],results):
 assert r['valid'],r.get('invalid_reason')
 fl=r['_fields'];arrays[name+'_displacement']=fl['U'];arrays[name+'_stress']=f.von_mises(fl['S']);arrays[name+'_layer_stress']=f.normal_stress(fl['S'],np.array(r['layer_normal']))
 arrays[name+'_load_points']=np.array([p for p,F,label in fl['arrows']]);arrays[name+'_load_vectors']=np.array([F for p,F,label in fl['arrows']])
 item={k:v for k,v in r.items() if k!='_fields'};item['load_labels']=[label for p,F,label in fl['arrows']];clean.append(item)
 log(name,r['peaks_MPa'],r['deflection_mm'],r['sf'])
np.savez_compressed(OUT/'fields.npz',**arrays)
# Exact assembly context, with the analyzed component highlighted separately.
meshes={}
for name,p in rec.parts.items():
 tm=cp.to_trimesh(p.solid,tolerance=.08);meshes[name]={'v':tm.vertices,'f':tm.faces,'body':p.body}
import pickle
with (OUT/'assembly.pkl').open('wb') as handle:pickle.dump(meshes,handle)
files=[Path(f.__file__),ROOT/'dexdesigner/usecases/card_pickup/cad.py',ROOT/'dexdesigner/usecases/card_pickup/design.py',cad/'fem_loads.npz',cad/'fem_loads_stall.npz',cad/'fem.json',cad/'stl'/f'{part}.stl']
meta=dict(part=part,task='card_pickup',cases=clean,mesh=conv,material=f.MATERIALS['PLA'].__dict__,orientation=orientation,sources=[dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files],scope='Selected component and two saved load cases recomputed for visualization. This is not a full-design strength gate or a replacement for the paper evaluation.')
(OUT/'analysis.json').write_text(json.dumps(meta,indent=2,default=f._json)+'\n')
log('Exported',OUT)
