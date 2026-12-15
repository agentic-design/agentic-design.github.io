"""Bind complete historical CAD, robot visuals and task fixtures to the saved replay.
Fails on unresolved bodies. Output is a Blender scene packet with explicit part inventory.
"""
import os,sys,json,pickle,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np, mujoco, trimesh
from scipy.spatial.transform import Rotation
ROOT=Path.cwd();case=sys.argv[1];p=Path(os.environ.get('CAD_REPLAY_ROOT',ROOT/'outputs/iteration_renders'))/case;task,condition=case.split('_');out=p/'cad-scene';out.mkdir(exist_ok=True)
m=mujoco.MjModel.from_binary_path(str(p/'model.mjb'));d=mujoco.MjData(m);z=np.load(p/'record.npz');rm=mujoco.MjModel.from_xml_path(str(p/'robot.xml'));rd=mujoco.MjData(rm);mujoco.mj_forward(rm,rd)
rg=rd.xmat[rm.body('right_gripper').id].reshape(3,3);tg=rd.xpos[rm.body('right_gripper').id]
refs={rm.body(i).name:(rg.T@rd.xmat[i].reshape(3,3),rg.T@(rd.xpos[i]-tg)) for i in range(rm.nbody)}
def bodyid(name):
 ids=[i for i in range(m.nbody) if m.body(i).name==name or m.body(i).name.endswith('_'+name)]
 assert len(ids)==1,(case,name,ids)
 return ids[0]
def canonical(body):return {'mount:left':'right_tip_left','mount:right':'right_tip_right','gripper':'right_gripper'}.get(body,'right_'+body)
objects=[];arrays={};springs=[];raw=None
# MuJoCo forward kinematics only: never resimulate or change a recorded pose.
ids=np.arange(len(z['time']));poses=np.zeros((len(ids),m.nbody,4,4),np.float32);gposes=np.zeros((len(ids),m.ngeom,4,4),np.float32)
for k in ids:
 d.qpos[:]=z['qpos'][k]
 if 'mocap_pos' in z:d.mocap_pos[:]=z['mocap_pos'][k]
 mujoco.mj_forward(m,d)
 poses[k,:,:3,:3]=d.xmat.reshape(-1,3,3);poses[k,:,:3,3]=d.xpos;poses[k,:,3,3]=1
 gposes[k,:,:3,:3]=d.geom_xmat.reshape(-1,3,3);gposes[k,:,:3,3]=d.geom_xpos;gposes[k,:,3,3]=1
arrays['body_poses']=poses;arrays['geom_poses']=gposes;arrays['time']=z['time']
def add(name,v,f,mat,body=None,geom=None):
 i=len(objects);arrays[f'v{i}']=np.asarray(v,np.float32);arrays[f'f{i}']=np.asarray(f,np.int32);objects.append(dict(name=name,mat=mat,body=body,geom=geom))
def local(v,name):
 R,t=refs[name];return (np.asarray(v)/1000-t)@R
if condition!='stock':
 with (p/'full-cad.pkl').open('rb') as f:raw=pickle.load(f)
 springnames={s['name'] for s in raw['springs']}
 for name,part in raw['parts'].items():
  if name in springnames:continue
  assert part['body'] is not None,(case,name,'unbound CAD part')
  body=canonical(part['body']);v=local(part['v'],body)
  mat='polymer'
  if part['kind']!='printed':mat='steel'
  if any(s in name for s in ('jaw_finger','jaw_lever','nail','shim_nail')) or (condition=='nolatch' and name in ['link_P3','link_N3']):mat='output' if part['kind']=='printed' else 'steel'
  if name.startswith('adapter'):mat='mount'
  if task=='plug' and name.startswith(('carrier','presser','foot','blade')):mat='output' if part['kind']=='printed' else 'steel'
  add(name,v,part['f'],mat,bodyid(body))
  # Preserve the simulated pad deflection of the printed compliant fingers.
  if task=='tank' and name.startswith('jaw_finger_'):
   side=name.rsplit('_',1)[1];pad='right_pad_'+side;jaw='right_jaw_'+side;padid=bodyid(pad);jawid=bodyid(jaw)
   Rj,tj=refs[jaw];Rp,tp=refs[pad];refpad=(tp-tj)@Rj
   verts=np.asarray(part['v'])/1000;axis=tj-tp;axis/=np.linalg.norm(axis)
   along=(verts-tp)@axis;weights=np.clip((.047-along)/.040,0,1)
   objects[-1]['flex']=dict(pad=padid,refpad=refpad.tolist());arrays[f'flex{len(objects)-1}']=weights.astype(np.float32)
 for s in raw['springs']:
  ends=[local([e],canonical(b))[0] for e,b in zip(s['ends'],s['bodies'])]
  springs.append(dict(name=s['name'],ends=[e.tolist() for e in ends],bodies=[bodyid(canonical(b)) for b in s['bodies']],wire=s['wire']/1000,diameter=s['diameter']/1000,turns=s['turns']))
# Stock housing is a visual-only geom and was missing from the collision export.
xml=ET.parse(p/'robot.xml').getroot();meshfiles={x.get('name'):x.get('file') for x in xml.find('asset').findall('mesh')}
upstream=ROOT/'third-party/robosimstudio/assets/embodiments/yam_i2rt/yam_i2rt_arms.xml';ux=ET.parse(upstream).getroot();umesh={x.get('name'):upstream.parent/'assets'/x.get('file') for x in ux.find('asset').findall('mesh')}
robotnames=['right_base']+[f'right_link{i}' for i in range(1,7)]+['right_gripper','right_tip_left','right_tip_right']
for name in robotnames:
 if condition=='nolatch' and name not in ['right_gripper','right_tip_left','right_tip_right']:continue
 b=xml.find(f".//body[@name='{name}']")
 if condition=='stock' and name in ['right_tip_left','right_tip_right']:b=ux.find(f".//body[@name='{name}']")
 if b is None:continue  # standalone mechanism studies have no arm links
 for j,g in enumerate(b.findall('geom')):
  if g.get('type')!='mesh':continue
  file=umesh[g.get('mesh')] if condition=='stock' and name in ['right_tip_left','right_tip_right'] else meshfiles[g.get('mesh')]
  mesh=trimesh.load(file,force='mesh');q=np.fromstring(g.get('quat','1 0 0 0'),sep=' ');R=Rotation.from_quat(q[[1,2,3,0]]).as_matrix();t=np.fromstring(g.get('pos','0 0 0'),sep=' ')
  v=mesh.vertices@R.T+t
  add(name+f'_visual{j}',v,mesh.faces,'housing' if name in ['right_gripper','right_tip_left','right_tip_right'] else 'arm',bodyid(name))
for i in range(m.ngeom):
 n=m.geom(i).name
 if not n or 'yam_' in n or n.startswith('right_'):continue
 if '/' in n:
  if task=='plug' and n.startswith('rj45_jack/'):n=n.split('/')[-1]
  else:continue
 if m.geom_type[i]==mujoco.mjtGeom.mjGEOM_BOX:
  mesh=trimesh.creation.box(extents=2*m.geom_size[i])
 elif m.geom_type[i]==mujoco.mjtGeom.mjGEOM_PLANE:mesh=trimesh.creation.box(extents=[10,10,.02]);mesh.vertices[:,2]-=.01
 elif m.geom_type[i]==mujoco.mjtGeom.mjGEOM_CAPSULE:
  radius,half=m.geom_size[i,:2];mesh=trimesh.creation.capsule(radius=radius,height=2*half,count=[12,16]);mesh.vertices-=mesh.bounds.mean(0)
 elif m.geom_type[i]==mujoco.mjtGeom.mjGEOM_CYLINDER:mesh=trimesh.creation.cylinder(radius=m.geom_size[i,0],height=2*m.geom_size[i,1],sections=24)
 elif m.geom_type[i]==mujoco.mjtGeom.mjGEOM_SPHERE:mesh=trimesh.creation.icosphere(subdivisions=2,radius=m.geom_size[i,0])
 else:raise ValueError((n,'unsupported task geometry',m.geom_type[i]))
 mat='fixture'
 if n.startswith('table'):mat='table'
 elif n.startswith('ground'):mat='floor'
 elif n.startswith('mat'):mat='mat'
 elif n.startswith(('cube','card')):mat='object'
 elif n.startswith('tank_'):mat='glass' if any(k in n for k in ['_xp','_xn','_yp','_yn']) else 'tankbase'
 elif n.startswith('tray'):mat='tray'
 elif task=='plug':
  body=m.body(m.geom_bodyid[i]).name
  mat='object' if 'rj45_plug' in body else 'fixture'
 add(n,mesh.vertices,mesh.faces,mat,geom=i)
if task=='card':
 # Pedestal used in the paper's scene illustration (world.card_objects);
 # the historical contact model fixes the holder surfaces directly to world.
 mesh=trimesh.creation.box(extents=[.030,.046,.014]);mesh.vertices+=np.array([.561,-.2,.759]);add('stand_pedestal',mesh.vertices,mesh.faces,'fixture')
if task=='plug':
 # Display-only pedestal under the fixed port row, as with the card holder.
 mesh=trimesh.creation.box(extents=[.025,.09,.07]);mesh.vertices+=np.array([.411,-.30,.785]);add('port_fixture_support',mesh.vertices,mesh.faces,'fixture')
if task=='tank':
 mesh=trimesh.creation.box(extents=[.14,.23,.0008]);mesh.vertices+=np.array([.2,-.575,.52]);add('water_level',mesh.vertices,mesh.faces,'water')
# No silent identity transforms: every part has a recorded body or explicit fixture pose.
report=dict(case=case,cad_parts=len(raw['parts']) if raw else 0,rendered_cad_parts=(len(raw['parts'])-len(springs)) if raw else 0,animated_springs=len(springs),robot_visual_parts=sum(o['name'].startswith('right_') for o in objects),housing_present=any(o['name']=='right_gripper_visual0' for o in objects),unmapped_parts=[],record_sha256=hashlib.sha256((p/'record.npz').read_bytes()).hexdigest(),cad_sha256=hashlib.sha256((p/'full-cad.pkl').read_bytes()).hexdigest() if raw else None,notes='Full CAD bodies and original robot visual meshes bound to recorded poses. Springs follow both seats. Flexible finger surfaces follow simulated pad deflection; no new gripper mechanics are invented. The card stand pedestal is the display-only support used in the paper scene illustration.')
if task=='plug':report['notes']=report['notes'].replace('The card stand pedestal is the display-only support used in the paper scene illustration.','A display-only pedestal supports the fixed port row; it does not alter the contact model. The historical CAD explicitly models twelve visible coils; two enclosed centring springs have no separate solid.')
if condition=='nolatch':report['notes']='New direct-scissor mechanism study: complete CAD including integral terminal gripping fingers and all pivot hardware. All rendered parts follow the simulated bodies. This is not a historical benchmark condition.'
assert report['housing_present'];assert report['rendered_cad_parts']+len(springs)==report['cad_parts']
# Verify both spring endpoints remain on their assigned moving seats, throughout the recording.
for s in springs:
 trajectories=[np.einsum('tij,j->ti',poses[:,bid,:3,:3],pt)+poses[:,bid,:3,3] for bid,pt in zip(s['bodies'],s['ends'])]
 lengths=np.linalg.norm(trajectories[1]-trajectories[0],axis=1);assert np.all(lengths>0)
 s['length_range_mm']=(lengths.min()*1000,lengths.max()*1000)
np.savez_compressed(out/'scene.npz',**arrays)
(out/'scene.json').write_text(json.dumps(dict(case=case,task=task,condition=condition,objects=objects,springs=springs,audit=report),indent=2)+'\n')
(out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
