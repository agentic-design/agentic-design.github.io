"""Compose complete CAD replay frames and the archived controller recovery storyboard.
Run after prepare_iteration_cad.py, export_iteration_scene.py, check_iteration_cad.py
and render_iteration_cad_bpy.py. Collision proxies are never used as assembly visuals.
"""
from pathlib import Path
from PIL import Image
import numpy as np

import hashlib, json, subprocess, shutil, math
from PIL import ImageDraw, ImageFont
OUT=Path('website/assets/iterations');OUT.mkdir(parents=True,exist_ok=True)
INK='#202b36';MUTED='#53616d';BLUE='#17618c';GOLD='#92620e';GREEN='#26705a';LINE='#dce1e6'
def font(size,bold=False):
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
def txt(draw,xy,s,size=24,fill=INK,bold=False,**kw):draw.text(xy,s,font=font(size,bold),fill=fill,**kw)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def encoder(path,w=1920,h=1080):
 return subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','25','-i','-','-an','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
def save_poster(im,name):
 im.save(OUT/f'{name}.png');im.save(OUT/f'{name}.webp',quality=90);im.save(OUT/f'{name}.pdf',resolution=150)

TITLES={'card':'Card pickup and placement','tank':'Water retrieval'}
NOTES={
 'card':['Stock parallel fingers','Slider-crank fingernail mechanism','Revised mechanism and motion parameters'],
 'tank':['Stock parallel fingers','Early scissor-latch mechanism','Revised linkage and motion parameters']}
OUTCOMES={'card':['Card remains on mat','Card not retained','Card seated in holder'], 'tank':['Approach pose unreachable','Cube remains in tank','Cube delivered to tray']}
PHASE={'pick':'Pick up card','place':'Place in holder','enter':'Approach tank','catch':'Reach and latch','lift':'Raise and check','deliver':'Lift and deliver','retry':'Shift and retry','end':'Trial ended'}

def comparison(task):
 # The initial card commit is simulation-only: never substitute a later CAD shape.
 conditions=['stock','coopt'] if task=='card' else ['stock','initial','coopt']
 all_conditions=['stock','initial','coopt']
 folders=[Path('outputs/iteration_renders')/f'{task}_{c}' for c in conditions]
 records=[np.load(p/'record.npz') for p in folders]
 metas=[json.loads((p/'evidence.json').read_text()) for p in folders]
 audits=[json.loads((p/'cad-scene/audit.json').read_text()) for p in folders]
 for p,audit in zip(folders,audits):
  assert audit['housing_present'] and not audit['unmapped_parts']
  assert audit['rendered_cad_parts']+audit['animated_springs']==audit['cad_parts']
  assert all((p/'cad-scene/frames'/f'{i:04d}.png').exists() for i in range(0,len(np.load(p/'record.npz')['time']),2)),p
 assert all(m['success_agrees'] for m in metas)
 duration=max(float(z['time'][-1]) for z in records)
 width=920 if task=='card' else 608;spacing=936 if task=='card' else 624
 def compose(t):
  im=Image.new('RGB',(1920,1080),'white');dr=ImageDraw.Draw(im)
  txt(dr,(32,22),TITLES[task],40,bold=True)
  txt(dr,(32,78),'Full CAD assemblies · matched placement · 2× playback',23,MUTED)
  txt(dr,(1888,36),f't = {min(t,duration):04.1f} s',28,BLUE,anchor='ra')
  for j,(p,z,meta,condition,audit) in enumerate(zip(folders,records,metas,conditions,audits)):
   x=32+j*spacing;study=meta['study'];idx=min(len(z['qpos'])-1,max(0,int(np.searchsorted(z['time'],t,side='right'))-1));idx-=idx%2
   shot=Image.open(p/'cad-scene/frames'/f'{idx:04d}.png').convert('RGB');assert shot.size==(width,684);im.paste(shot,(x,234));dr=ImageDraw.Draw(im)
   label={'stock':'Stock fingers','initial':'Early latched design' if task=='tank' else 'Initial design','coopt':'Revised latched design' if task=='tank' else 'Evaluated revision'}[condition]
   txt(dr,(x,128),label,28,bold=True)
   txt(dr,(x,170),f"{study['successes']}/40 successful trials",24,BLUE if condition!='stock' else MUTED)
   txt(dr,(x,204),f"{study['per_hour']:.1f} successful tasks/hour",19,MUTED)
   ended=t>=float(meta['replay']['seconds']);phase=PHASE.get(str(z['phase'][idx]),str(z['phase'][idx]));n=all_conditions.index(condition)
   txt(dr,(x,935),NOTES[task][n],20,bold=True)
   label=OUTCOMES[task][n] if ended else phase
   txt(dr,(x,969),label,23,(GREEN if meta['replay']['success'] else GOLD) if ended else BLUE)
   if ended:txt(dr,(x+width,973),'HELD',16,MUTED,anchor='ra')
  dr.line((32,1020,1888,1020),fill=LINE,width=2)
  note='Initial card design: 20/40; fabrication CAD was not available at that revision.' if task=='card' else 'Both task-specific designs include a latch. Rates: 40 test placements per condition; 10 s reset.'
  txt(dr,(32,1036),note,20,MUTED)
  return im
 proc=encoder(OUT/f'{task}-cad-comparison.mp4')
 for n in range(math.ceil((duration/2+2)*25)):
  proc.stdin.write(np.asarray(compose(min(n/25*2,duration)),dtype=np.uint8).tobytes())
 proc.stdin.close();assert proc.wait()==0
 save_poster(compose(duration),f'{task}-cad-comparison')
 # Preserve the complete three-condition dataset and make the rendering omission explicit.
 evidence=[];sources=[]
 for condition in all_conditions:
  p=Path('outputs/iteration_renders')/f'{task}_{condition}';m=json.loads((p/'evidence.json').read_text())
  e={k:m[k] for k in ['task','condition','placement','original','replay','study','selection','success_agrees','source']}
  e['record_sha256']=sha(p/'record.npz');e['model_sha256']=sha(p/'model.mjb')
  for file in ['episodes.jsonl','policy.json','info.json']:
   source=Path(m['source'])/file;sources.append({'path':str(source),'sha256':sha(source)})
  rows=[json.loads(l) for l in (Path(m['source'])/'episodes.jsonl').read_text().splitlines()];e['held_out_episodes']=[r for r in rows if r.get('split')=='test']
  if condition in conditions:
   e['render_inventory']=json.loads((p/'cad-scene/audit.json').read_text())
   if condition!='stock':
    e['attachment_checks']=json.loads((p/'cad-scene/attachment-checks.json').read_text())
    sources.append({'path':str(p/'full-cad.pkl'),'sha256':sha(p/'full-cad.pkl')})
  else:e['not_rendered']='The historical initial card revision predates fabrication CAD. No later geometry is substituted.'
  evidence.append(e)
 result={'task':task,'sources':sources,'conditions':evidence,'render':{'revision':3,'fps':25,'speed':2,'engine':'Blender 4.5.3 Cycles, 48 samples, CUDA; source meshes from the exact historical CAD revision.','geometry':'Complete historical mechanism CAD and original robot visual meshes, including gripper housing, carriages and stock fingers.','display_changes':'Materials, transparent tank walls, water-level guide, lighting and cameras only. Full mechanism geometry follows the recorded body poses. Coils track both seats; flexible finger geometry follows simulated pad motion. The card stand pedestal is the display-only support from the paper scene illustration.','timing':'Shared elapsed simulation time; completed trials held. Two seconds of final hold.','selection':'First held-out placement for which initial fails and evaluated revision succeeds. Selected to illustrate the difference.','metrics':'All 40 held-out trials, same world and 100-episode search budget; throughput includes 10 s reset.','limits':'Rendering completeness and recorded pivot checks do not certify manufacturability, strength or physical success. The early card design has no fabrication CAD and is not rendered.','design_history':'The tank initial condition already includes a latch. It is not the scissor-only design stage.','controller':'Parametric throughput programs; distinct from the archived graph execution in recovery.json.'}}
 (OUT/f'{task}-cad-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
 print('Rendered complete CAD comparison',task,flush=True)

STEPS=[('enter','Lower into tank','Approach the cube with the mechanism extended.'),('catch','First grasp misses','The jaws close beside the cube.'),('raise','Check: cube did not rise','The empty result selects the retry branch.'),('retry','Open and shift 25 mm','Reposition laterally before another grasp.'),('catch','Second grasp latches','The jaws now close around the cube.'),('raise','Check: cube rises','The caught result selects delivery.'),('deliver','Lift, carry and release','Place the cube in the receiving tray.')]
POSITIONS={'enter':(900,300),'catch':(1190,300),'raise':(1480,300),'retry':(1190,500),'deliver':(1480,700)}

def arrow(dr,points,color=LINE,width=4):
 dr.line(points,fill=color,width=width,joint='curve');x,y=points[-1];a,b=points[-2];angle=math.atan2(y-b,x-a);l=13
 dr.polygon([(x,y),(x-l*math.cos(angle-.5),y-l*math.sin(angle-.5)),(x-l*math.cos(angle+.5),y-l*math.sin(angle+.5))],fill=color)

def recovery():
 frozen=Path('outputs/figures_work/frozen');record=frozen/'scissor_latch_policy_record.npz';z=np.load(record);indices=[405,505,640,768,888,1003,1554]
 poses=[];sources=[{'path':str(record),'sha256':sha(record)}]
 for j,(node,title,description) in enumerate(STEPS):
  path=Path(f'outputs/figures_work/jobs/recovery_{j+1}/clean.png');sources.append({'path':str(path),'sha256':sha(path)})
  im=Image.open(path).convert('RGB');im.save(OUT/f'recovery-{j+1}.webp',quality=90);im.save(OUT/f'recovery-{j+1}.png')
  i=indices[j];poses.append(dict(node=node,title=title,description=description,index=i,time_s=round(float(z['step'][i]*z['dt']),2),cube_raised_mm=round(float(z['r_cube_raised_mm'][i]),2)+0.0,image=f'recovery-{j+1}.webp'))
 def compose(j):
  im=Image.new('RGB',(1920,1080),'white');dr=ImageDraw.Draw(im);pose=poses[j]
  txt(dr,(32,22),'Controller recovery after a missed grasp',40,bold=True)
  txt(dr,(32,78),'Archived graph execution · seven recorded configurations · rendered storyboard',23,MUTED)
  shot=Image.open(OUT/f'recovery-{j+1}.png').resize((568,880),Image.Resampling.LANCZOS);im.paste(shot,(32,140))
  txt(dr,(650,144),f'{j+1:02d}   {pose["title"]}',32,bold=True)
  txt(dr,(650,198),pose['description'],25,MUTED)
  arrow(dr,[(1080,337),(1190,337)],BLUE);arrow(dr,[(1370,337),(1480,337)],BLUE)
  arrow(dr,[(1570,375),(1570,700)],BLUE if j in [5,6] else LINE)
  arrow(dr,[(1480,337),(1440,337),(1440,537),(1370,537)],GOLD if j in [2,3] else LINE)
  arrow(dr,[(1280,500),(1280,375)],GOLD if j in [3,4] else LINE)
  txt(dr,(1375,435),'empty',22,GOLD);txt(dr,(1595,615),'caught',22,BLUE)
  for node,(x,y) in POSITIONS.items():
   active=node==pose['node'];color=GOLD if node=='retry' else BLUE
   dr.rounded_rectangle((x,y,x+180,y+75),radius=8,fill=color if active else '#f0f4f6',outline=color,width=2)
   txt(dr,(x+90,y+38),node,25,'white' if active else INK,bold=active,anchor='mm')
  txt(dr,(650,840),f'Recorded time  {pose["time_s"]:.2f} s',25,MUTED)
  txt(dr,(650,884),f'Cube rise  {pose["cube_raised_mm"]:.1f} mm',28,BLUE,bold=True)
  txt(dr,(650,935),'Height check: 30 mm · simulator-state camera stub',22,MUTED)
  txt(dr,(650,979),'Task path shown; error and abort branches omitted.',20,MUTED)
  for n in range(7):dr.rectangle((650+n*174,1040,810+n*174,1046),fill=BLUE if n<=j else LINE)
  return im
 proc=encoder(OUT/'controller-recovery.mp4')
 for j in range(7):
  data=np.asarray(compose(j),dtype=np.uint8).tobytes()
  for _ in range(75):proc.stdin.write(data)
 proc.stdin.close();assert proc.wait()==0
 save_poster(compose(3),'controller-recovery')
 shutil.copyfile(frozen/'scissor_latch_graph.json',OUT/'controller-graph.json')
 sources.append({'path':str(frozen/'scissor_latch_graph.json'),'sha256':sha(frozen/'scissor_latch_graph.json')})
 result={'steps':poses,'sources':sources,'note':'Actual CAD renders of archived recorded configurations, held for 3 seconds each, not continuous motion. This is a separate graph experiment from the matched throughput comparisons. Camera check is a simulator-state stub using a 30 mm cube-rise threshold. Displayed task path omits error, give-up and abort branches; full graph is included.'}
 (OUT/'recovery.json').write_text(json.dumps(result,indent=2)+'\n')
 import csv
 with (OUT/'recovery-trace.csv').open('w') as f:
  writer=csv.writer(f,lineterminator="\n");writer.writerow(['time_s','cube_raised_mm','phase'])
  writer.writerows(zip(np.round(z['step']*z['dt'],3),np.round(z['r_cube_raised_mm'],3),z['phase']))
 print('Rendered recovery',flush=True)

if __name__=='__main__':
 import sys
 task=sys.argv[1] if len(sys.argv)>1 else 'all'
 if task in ['card','all']:comparison('card')
 if task in ['tank','all']:comparison('tank')
 if task in ['recovery','all']:recovery()
