"""Three focused verification exhibits from actual CAD and saved check reports.

From the research root:
  .venv/bin/python website/scripts/render_verification_highlights.py prepare
  /tmp/agccd-bpy45/bin/python website/scripts/render_iteration_cad_bpy.py verification_motion frames 96
  # Repeat renderer for verification_access and verification_guides.
  .venv/bin/python website/scripts/render_verification_highlights.py compose

Motion uses recorded poses. Access and guide animations illustrate the saved
geometric checks; they are not new physics simulations or strength certificates.
"""
import hashlib, json, pickle, re, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image, ImageDraw
from render_iterations import font, encoder
from task_objects import RecordedObjects

ROOT = Path.cwd()
OUT = ROOT / 'website/assets/verification/highlights'
NUT = ROOT / 'outputs/website_model_revisions/nut_tip'
OUT.mkdir(parents=True, exist_ok=True)
SIZE = (1200, 800)
INK, MUTED, BLUE = '#243642', '#53616d', '#286b99'
SPECS = {
 'motion': dict(title='Motion & clearance', example='Narrow-tip nutcracker', subtitle='Complete mechanism · recorded motion · 2× playback', note='Shell separation illustrates the recorded crack threshold; it is not a fracture simulation.', labels=['Open configuration', 'Compression configuration']),
 'access': dict(title='Assembly access', example='Padlock key-turner', subtitle='Shaft insertion · selected assembly step', note='Actual bench subassembly before the retaining clip and collar are fitted. Insertion is a geometric illustration.', labels=['Front approach · blocked', 'Rear approach · clear']),
 'guides': dict(title='Guide constraints', example='Ethernet gripper', subtitle='Isolated guide subassembly · prescribed travel', note='Actual six-part guide. Motion illustrates the audited limits; it is not a recorded task execution.', labels=['Lower limit · −8 mm', 'Upper limit · +8 mm']),
}

def source(path):
 return dict(path=str(path.relative_to(ROOT)), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def matrix(r=np.eye(3), t=np.zeros(3)):
 m=np.eye(4);m[:3,:3]=r;m[:3,3]=t;return m

def save(case, parts, poses, visible, evidence, az, el):
 folder=ROOT/'outputs/iteration_renders'/f'verification_{case}'/'cad-scene'
 folder.mkdir(parents=True,exist_ok=True)
 arrays={'time':np.arange(len(poses))/25,'body_poses':poses,'geom_poses':np.tile(np.eye(4),(len(poses),1,1,1)),'visible':visible}
 objects=[];points=[]
 for i,(name,v,f,mat) in enumerate(parts):
  arrays[f'v{i}']=np.asarray(v)/1000;arrays[f'f{i}']=f
  objects.append(dict(name=name,mat=mat,body=i,geom=None))
  for k in np.linspace(0,len(poses)-1,12,dtype=int):
   if visible[k,i]:points.append(arrays[f'v{i}']@poses[k,i,:3,:3].T+poses[k,i,:3,3])
 p=np.concatenate(points);center=(p.min(0)+p.max(0))/2
 a,e=np.radians([az,el]);view=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)])
 right=np.cross([0,0,1],view);right/=np.linalg.norm(right);up=np.cross(view,right)
 # Blender landscape orthographic scale denotes horizontal span.
 scale=max(np.ptp(p@right),np.ptp(p@up)*SIZE[0]/SIZE[1])*1.17
 camera=dict(center=center.tolist(),az=az,el=el,scale=float(scale))
 job=dict(task='verification',condition=case,objects=objects,springs=[],resolution=SIZE,camera=camera,clean_background=True,frame_step=1)
 (folder/'scene.json').write_text(json.dumps(job,indent=2)+'\n')
 np.savez_compressed(folder/'scene.npz',**arrays)
 evidence.update(render=dict(parts=[p[0] for p in parts],camera=camera,frames=len(poses),fps=25,engine='Blender Cycles',geometry='Actual CAD meshes; display materials only. No CAD parts are reshaped.'),**SPECS[case])
 (OUT/f'{case}.json').write_text(json.dumps(evidence,indent=2)+'\n')
 print(case,len(parts),'parts',len(poses),'frames',camera,flush=True)

def motion():
 path=NUT/'force_amplifier.pkl';raw=pickle.load(path.open('rb'))
 rec=np.load(NUT/'force_amplifier_record.npz');snap=np.load(NUT/'force_amplifier.npz')
 names=[str(n).split('/')[-1] for n in rec['body_labels']]
 q=rec['body_q'];world=np.tile(np.eye(4),(len(q),len(names),1,1));world[:,:,:3,:3]=Rotation.from_quat(q[:,:,3:].reshape(-1,4)).as_matrix().reshape(len(q),len(names),3,3);world[:,:,:3,3]=q[:,:,:3]
 local=np.linalg.inv(world[:,names.index('right_gripper')])[:,None]@world
 steps=np.arange(130,806,4);parts=[];poses=[];residuals=[]
 for name,p in raw.items():
  b=str(p['body']);bi=list(snap['bodies']).index(b);ri=names.index('right_'+b)
  mapping=np.linalg.inv(local[130,ri])@matrix(snap['R'][0,bi],snap['t'][0,bi])
  # Every saved CAD task pose must agree with this body binding.
  for j,label in enumerate(snap['labels']):
   k=int(re.search(r'step (\d+)',str(label)).group(1))
   residuals.append(float(np.max(np.abs(local[k,ri]@mapping-matrix(snap['R'][j,bi],snap['t'][j,bi])))))
  mat='output' if b in ['ram','lower_left','lower_right','upper_left','upper_right'] else 'steel' if p.get('kind')=='hardware' or name.startswith(('pin','screw','tie','key_')) else 'polymer'
  parts.append((name,p['v'],p['f'],mat));poses.append(local[steps,ri]@mapping)
 assert max(residuals)<5e-5, max(residuals)
 objs=RecordedObjects(ROOT,'force_amplifier',NUT);visibility=[np.ones(len(steps),bool) for _ in parts]
 for obj in objs.objects:
  obj['center']=np.zeros(3);transforms=[]
  for k in steps:
   tr,_=objs.transform(obj,int(k));transforms.append(matrix(Rotation.from_quat(tr[3:]).as_matrix(),np.array(tr[:3])/1000))
  parts.append((obj['name'],obj['mesh'].vertices,obj['mesh'].faces,'object'));poses.append(transforms);visibility.append([objs.visible(obj,int(k)) for k in steps])
 evidence=dict(sources=[source(path),source(NUT/'force_amplifier_record.npz'),source(NUT/'force_amplifier.npz'),source(NUT/'geometry_check.json')],checks=json.loads((NUT/'geometry_check.json').read_text())['stages']['interference'],binding_max_matrix_error=max(residuals),cad_parts=len(raw),recorded_steps=steps.tolist(),poster_frames=[0,int(np.argmin(abs(steps-665)))],video_frames=len(steps),scope='Revised narrow-tip CAD, separate from paper benchmark. Saved collision check: 13 free-sweep and 137 task poses, 8180 pairs, no overlaps above 1 mm³. Not a continuous-motion or strength certificate.')
 save('motion',parts,np.swapaxes(np.array(poses),0,1),np.array(visibility).T,evidence,az=-110,el=55)

def access():
 path=ROOT/'outputs/verification_visuals/padlock_key.pkl';raw=pickle.load(path.open('rb'))['parts']
 names=['carrier','drum','collet_spring_a','collet_spring_b','holder','key_blank','clamp_screw','clamp_nut','axle']
 parts=[(n,raw[n]['v'],raw[n]['f'],'object' if n=='axle' else 'output' if n=='holder' else 'steel' if n in ['key_blank','clamp_screw','clamp_nut','collet_spring_a','collet_spring_b'] else 'polymer') for n in names]
 n=150;poses=np.tile(np.eye(4),(n+1,len(parts),1,1));t=np.clip((np.arange(n)-15)/105,0,1);ease=t*t*(3-2*t)
 poses[:n,-1,1,3]=-.095*(1-ease)
 # Separate figure view: front candidate at the first obstructed key-tip region.
 poses[n,-1,1,3]=.115
 report=ROOT/'examples/usecases/padlock_key/cad/buildcheck.json';plan=ROOT/'examples/usecases/padlock_key/cad/assembly.json'
 evidence=dict(sources=[source(path),source(report),source(plan)],checks=json.loads(report.read_text())['stages']['assembly']['fasteners']['axle'],video_frames=n,poster_frames=[n,0],scope='Shaft insertion in assembly step 2. Rear (−Y) start, +Y travel; front (+Y) start is obstructed. Clip and collar are installed after this step. The animation is prescribed CAD motion, not a new insertion test.')
 save('access',parts,poses,np.ones((n+1,len(parts)),bool),evidence,az=-32,el=48)

def guides():
 path=ROOT/'outputs/verification_visuals/rj45_unplug.pkl';raw=pickle.load(path.open('rb'))['parts']
 names=['adapter_left','float_left','float_rod_a_left','float_rod_b_left','float_collar_a_left','float_collar_b_left']
 parts=[(n,raw[n]['v'],raw[n]['f'],'output' if n=='float_left' else 'polymer' if n=='adapter_left' else 'steel') for n in names]
 n=150;poses=np.tile(np.eye(4),(n,len(parts),1,1));q=-.008*np.cos(np.linspace(0,2*np.pi,n));poses[:,1,1,3]=-q
 report=ROOT/'examples/usecases/rj45_unplug/cad/buildcheck.json';check=json.loads(report.read_text())['stages']['joint_audit']['joints']['float_left']
 evidence=dict(sources=[source(path),source(report)],checks=check,video_frames=n,poster_frames=[0,74],scope='Isolated six-part slide guide, using audited ±8 mm joint limits along (0,−1,0). Other mechanism parts are outside this detail view. Prescribed motion, not a new physics rollout.',coordinate_mm=(q*1000).tolist())
 save('guides',parts,poses,np.ones((n,len(parts)),bool),evidence,az=135,el=-20)

def compose(case):
 info=json.loads((OUT/f'{case}.json').read_text());folder=ROOT/'outputs/iteration_renders'/f'verification_{case}'/'cad-scene/frames';n=info['video_frames']
 def shot(k):
  im=Image.open(folder/f'{k:04d}.png').convert('RGB');assert im.size==SIZE;return im
 def video_frame(k):
  im=Image.new('RGB',(1200,1080),'white');im.paste(shot(k),(0,70));d=ImageDraw.Draw(im)
  d.text((30,22),info['example'],font=font(25,True),fill=INK)
  if case=='motion':label='Recorded motion · 2×'
  elif case=='access':label='Front approach · blocked' if k==n else 'Rear insertion · clear' if k<120 else 'Shaft seated'
  else:label=f"Slide position  {info['coordinate_mm'][k]:+.1f} mm"
  d.text((1170,25),label,font=font(21),fill=BLUE,anchor='ra')
  # Footer leaves native controls clear of the mechanism.
  return im
 proc=encoder(OUT/f'{case}.pending.mp4',1200,1080)
 sequence=([n]*50 if case=='access' else [])+list(range(n))
 for k in sequence:proc.stdin.write(np.asarray(video_frame(k),dtype=np.uint8).tobytes())
 proc.stdin.close();assert proc.wait()==0;(OUT/f'{case}.pending.mp4').replace(OUT/f'{case}.mp4')
 info['encoded_frames']=len(sequence);info['duration_seconds']=len(sequence)/25
 (OUT/f'{case}.json').write_text(json.dumps(info,indent=2)+'\n')
 video_frame(info['poster_frames'][0] if case!='access' else 48).save(OUT/f'{case}-poster.webp',quality=92)
 fig=Image.new('RGB',(2400,1140),'white');d=ImageDraw.Draw(fig)
 d.text((52,36),info['title'],font=font(40,True),fill=INK);d.text((2348,44),info['example'],font=font(28),fill=MUTED,anchor='ra')
 for j,k in enumerate(info['poster_frames']):
  fig.paste(shot(k),(1200*j,120));d.text((52+1200*j,958),info['labels'][j],font=font(30,True),fill=BLUE)
 d.line((52,1020,2348,1020),fill='#dce1e6',width=2)
 note={'motion':'Saved check: 150 poses · 8,180 part-pair tests · no overlaps above 1 mm³.', 'access':'Saved insertion probe: front (+Y) blocked; rear (−Y) clear. Actual assembly-step geometry.', 'guides':'Audited limits: ±8 mm · four constrained transverse sides · zero reported loose degrees of freedom.'}[case]
 d.text((52,1047),note,font=font(25),fill=MUTED)
 fig.save(OUT/f'{case}.png');fig.save(OUT/f'{case}.webp',quality=93);fig.save(OUT/f'{case}.pdf',resolution=180)
 print('Composed',case,flush=True)

if __name__=='__main__':
 if sys.argv[1]=='prepare':motion();access();guides()
 elif sys.argv[1]=='compose':
  for case in SPECS:compose(case)
