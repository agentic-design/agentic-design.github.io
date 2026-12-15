"""Export numerical FEM fields and matching CAD context for the web viewer."""
from pathlib import Path
import json,pickle,hashlib
import numpy as np
from matplotlib import colormaps
ROOT=Path.cwd();src=ROOT/'outputs/verification_fem';out=ROOT/'website/assets/verification/fem';out.mkdir(exist_ok=True)
z=np.load(src/'fields.npz');meta=json.loads((src/'analysis.json').read_text());ids,inverse=np.unique(z['triangles'],return_inverse=True)
arrays={};data=bytearray()
def add(key,a,dtype='<f4'):
 a=np.asarray(a,dtype=dtype);arrays[key]={'offset':len(data),'length':a.size,'shape':a.shape,'type':'uint32' if dtype=='<u4' else 'float32'};data.extend(a.tobytes())
add('points',z['points'][ids]);add('triangles',inverse.reshape(-1,3),'<u4')
for case in ['task','jam']:
 for field in ['stress','displacement']:add(case+'_'+field,z[case+'_'+field][ids])
 add(case+'_loads',np.c_[z[case+'_load_points'],z[case+'_load_vectors']])
context=[]
raw=pickle.load((src/'assembly.pkl').open('rb'))
for i,(name,p) in enumerate(raw.items()):
 add(f'context_v{i}',p['v']);add(f'context_f{i}',p['f'],'<u4');context.append({'name':name,'v':f'context_v{i}','f':f'context_f{i}'})
(out/'fields.bin').write_bytes(data)
meta.update(arrays=arrays,context=context,palette=np.round(colormaps['turbo'](np.linspace(0,1,256))[:,:3],6).tolist(),color_scale={'min':.1,'max':30,'mapping':'logarithmic','quantity':'surface nodal von Mises stress (MPa)','below_min':'clamped to the lowest color'},deformation_scale=200,field_sha256=hashlib.sha256((src/'fields.npz').read_bytes()).hexdigest(),binary_sha256=hashlib.sha256(data).hexdigest(),cad_sha256=hashlib.sha256((src/'assembly.pkl').read_bytes()).hexdigest())
(out/'data.json').write_text(json.dumps(meta,indent=2)+'\n');print('FEM web data',len(data),'bytes')
# Downloadable evidence omits binary-buffer layout and display palette.
(out/'sources.json').write_text(json.dumps({k:v for k,v in meta.items() if k not in ['arrays','context','palette']},indent=2)+'\n')
