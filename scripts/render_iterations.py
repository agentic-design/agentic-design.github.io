"""Render matched historical replays and an archived controller recovery storyboard.
Run from the research repository root, after record_iterations.py.
Display changes affect colors, cameras and visibility only, not dynamics.
"""
import os
os.environ['MUJOCO_GL']='egl'
import mujoco,numpy as np
from pathlib import Path
from PIL import Image

def setup(case,w=640,h=720):
 p=Path('outputs/iteration_renders')/case;m=mujoco.MjModel.from_binary_path(str(p/'model.mjb'));d=mujoco.MjData(m);z=np.load(p/'record.npz');m.geom_matid[:]=-1
 for i in range(m.ngeom):
  n=m.geom(i).name;b=m.body(m.geom_bodyid[i]).name
  color=[.72,.76,.8,1]
  if '/left_base' in n:color=[0,0,0,0]
  elif n.startswith('table'):color=[.82,.84,.86,1]
  elif n.startswith('ground'):color=[.9,.92,.94,1]
  elif n.startswith('mat'):color=[.23,.31,.38,1]
  elif n.startswith('stand'):color=[.5,.59,.64,1]
  elif n.startswith('card') or n.startswith('cube'):color=[.93,.52,.12,1]
  elif n.startswith('tank_'):
   color=[.56,.78,.87,.16] if any(k in n for k in ['_xp','_xn','_yp','_yn']) else [.55,.69,.75,1]
  elif n.startswith('tray'):color=[.64,.72,.76,1]
  elif 'right_gripper' in n:
   color=[.2,.27,.32,1]
   if any(k in b for k in ['adapter','link_P','link_N','half_']):color=[.76,.81,.83,1]
   if any(k in n for k in ['finger','_pad_','_tip_nose','spatula','wedge','ramp','roller','shoe']):color=[.16,.44,.65,1]
  m.geom_rgba[i]=color
 m.vis.global_.offwidth=w;m.vis.global_.offheight=h;m.vis.headlight.diffuse[:]=.75;m.vis.headlight.ambient[:]=.45;m.vis.headlight.specular[:]=.18;m.vis.quality.shadowsize=2048
 cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=[.55,-.215,.81] if case.startswith('card') else [.2,-.63,.42];cam.distance=.42 if case.startswith('card') else 1.32;cam.azimuth=145 if case.startswith('card') else 320;cam.elevation=-26 if case.startswith('card') else -9
 r=mujoco.Renderer(m,h,w);opt=mujoco.MjvOption();opt.geomgroup[3]=1
 return m,d,z,cam,r,opt

def frame(ctx,idx):
 m,d,z,cam,r,opt=ctx;d.qpos[:]=z['qpos'][idx];mujoco.mj_forward(m,d);r.update_scene(d,camera=cam,scene_option=opt);s=r.scene;s.flags[mujoco.mjtRndFlag.mjRND_SHADOW]=True;s.flags[mujoco.mjtRndFlag.mjRND_FOG]=False
 c=s.camera[0];f=np.array(c.forward);u=np.array(c.up);rt=np.cross(f,u);mat=np.column_stack([rt,u,-f]);pos=np.array(c.pos)+f*8
 mujoco.mjv_initGeom(s.geoms[s.ngeom],mujoco.mjtGeom.mjGEOM_BOX,np.array([10,10,.01]),pos,mat.flatten(),np.array([.93,.95,.97,1],np.float32));s.geoms[s.ngeom].emission=.7;s.ngeom+=1
 return Image.fromarray(r.render())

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
 'tank':['Stock parallel fingers','Initial reach-extension mechanism','Revised linkage and motion parameters']}
OUTCOMES={'card':['Card remains on mat','Card not retained','Card seated in holder'], 'tank':['Approach pose unreachable','Cube remains in tank','Cube delivered to tray']}
PHASE={'pick':'Pick up card','place':'Place in holder','enter':'Approach tank','catch':'Reach and latch','lift':'Raise and check','deliver':'Lift and deliver','retry':'Shift and retry','end':'Trial ended'}

def comparison(task):
 conditions=['stock','initial','coopt'];ctxs=[setup(f'{task}_{c}',608,684) for c in conditions]
 metas=[json.loads((Path('outputs/iteration_renders')/f'{task}_{c}'/'evidence.json').read_text()) for c in conditions]
 assert all(m['success_agrees'] for m in metas)
 duration=max(float(c[2]['time'][-1]) for c in ctxs)
 def compose(t):
  im=Image.new('RGB',(1920,1080),'white');dr=ImageDraw.Draw(im)
  txt(dr,(32,22),TITLES[task],40,bold=True)
  txt(dr,(32,78),'Matched held-out placement · simulation replay · 2× playback',23,MUTED)
  txt(dr,(1888,36),f't = {min(t,duration):04.1f} s',28,BLUE,anchor='ra')
  for j,(c,meta) in enumerate(zip(ctxs,metas)):
   x=32+j*624;study=meta['study'];z=c[2];idx=min(len(z['qpos'])-1,max(0,int(np.searchsorted(z['time'],t,side='right'))-1))
   im.paste(frame(c,idx),(x,234));dr=ImageDraw.Draw(im)
   txt(dr,(x,128),['Stock fingers','Initial design','Evaluated revision'][j],28,bold=True)
   txt(dr,(x,170),f"{study['successes']}/40 successful trials",24,BLUE if j else MUTED)
   txt(dr,(x,204),f"{study['per_hour']:.1f} successful tasks/hour",19,MUTED)
   ended=t>=float(meta['replay']['seconds']);phase=PHASE.get(str(z['phase'][idx]),str(z['phase'][idx]))
   txt(dr,(x,935),NOTES[task][j],20,bold=True)
   label=OUTCOMES[task][j] if ended else phase
   txt(dr,(x,969),label,23,(GREEN if meta['replay']['success'] else GOLD) if ended else BLUE)
   if ended:txt(dr,(x+608,973),'HELD',16,MUTED,anchor='ra')
  dr.line((32,1020,1888,1020),fill=LINE,width=2)
  txt(dr,(32,1036),'Simulation geometry shown. Rates use all 40 test placements; throughput includes a 10 s reset.',20,MUTED)
  return im
 proc=encoder(OUT/f'{task}-comparison.mp4')
 for n in range(math.ceil((duration/2+2)*25)):
  proc.stdin.write(np.asarray(compose(min(n/25*2,duration)),dtype=np.uint8).tobytes())
 proc.stdin.close();assert proc.wait()==0
 save_poster(compose(duration),f'{task}-comparison')
 for ctx in ctxs:ctx[4].close()
 sources=[];evidence=[]
 for c,m in zip(conditions,metas):
  p=Path('outputs/iteration_renders')/f'{task}_{c}'
  e={k:m[k] for k in ['task','condition','placement','original','replay','study','selection','success_agrees','source']}
  e['record_sha256']=sha(p/'record.npz');e['model_sha256']=sha(p/'model.mjb')
  for file in ['episodes.jsonl','policy.json','info.json']:
   source=Path(m['source'])/file;sources.append({'path':str(source),'sha256':sha(source)})
  rows=[json.loads(l) for l in (Path(m['source'])/'episodes.jsonl').read_text().splitlines()]
  e['held_out_episodes']=[r for r in rows if r.get('split')=='test'];evidence.append(e)
 (OUT/f'{task}-comparison.json').write_text(json.dumps({'task':task,'sources':sources,'conditions':evidence,'render':{'fps':25,'speed':2,'geometry':'Historical MuJoCo simulation geometry, including collision proxies; not full fabrication CAD.','display_changes':'Part colors, transparent tank walls, static backdrop, camera, and inactive-arm visibility only.','timing':'Shared elapsed simulation time; completed trials held. Two seconds of final hold.','selection':'First held-out placement for which initial fails and evaluated revision succeeds. Chosen to illustrate recovery, not a random trial.','metrics':'All 40 held-out trials; throughput includes 10 s reset. Every condition uses the same world and 100-episode policy search budget.','controller':'Parametric throughput programs; distinct from the archived graph execution in recovery.json.'}},indent=2)+'\n')
 print('Rendered',task,flush=True)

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
