"""Render complete CAD scene packets using Cycles, keeping geometry resident across frames.
Run with the project's bpy Python: CASE [preview|frames] [samples].
"""
import os,sys,json,math,time
from pathlib import Path
import bpy,numpy as np
import _cycles
_cycles.set_device_override("CUDA")
from mathutils import Vector,Matrix
ROOT=Path.cwd();case=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'preview';samples=int(sys.argv[3]) if len(sys.argv)>3 else 48
folder=Path(os.environ.get('CAD_REPLAY_ROOT',ROOT/'outputs/iteration_renders'))/case/'cad-scene';job=json.loads((folder/'scene.json').read_text());data=np.load(folder/'scene.npz');task=job['task'];condition=job['condition']
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='CUDA'
sc.cycles.device='GPU';sc.cycles.samples=samples;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=True;sc.cycles.transparent_max_bounces=24;sc.cycles.max_bounces=6;sc.render.use_persistent_data=True
sc.view_settings.view_transform='Standard';sc.render.resolution_x=920 if task=='card' else 608;sc.render.resolution_y=684;sc.render.resolution_percentage=100
sc.render.resolution_x,sc.render.resolution_y=job.get('resolution',[sc.render.resolution_x,sc.render.resolution_y])
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.film_transparent=False
world=bpy.data.worlds.new('Studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.82,.87,.94,1);world.node_tree.nodes['Background'].inputs[1].default_value=.62;sc.world=world
palette={'polymer':('#b7c5cc',.48,0),'mount':('#788b98',.42,0),'steel':('#aab4be',.27,.75),'output':('#326e9e',.4,0),'housing':('#242d34',.4,.2),'arm':('#e7e9e9',.38,.05),'fixture':('#81939c',.6,0),'table':('#c3b59d',.7,0),'floor':('#e5e7e9',.8,0),'mat':('#364c5a',.68,0),'object':('#e4a238',.43,0),'tankbase':('#a3bbc6',.5,0),'tray':('#ad9272',.6,0),'glass':('#93bccc',.4,0),'water':('#5c9cbe',.4,0)}
def rgb(h):
 c=np.array([int(h[k:k+2],16)/255 for k in [1,3,5]]);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
mats={}
for key,(color,rough,metal) in palette.items():
 mat=bpy.data.materials.new(key);mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb(color),1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if key in ['glass','water']:
  out=nt.nodes.get('Material Output');mix=nt.nodes.new('ShaderNodeMixShader');trans=nt.nodes.new('ShaderNodeBsdfTransparent');mix.inputs[0].default_value=.035 if key=='glass' else .08;nt.links.new(trans.outputs[0],mix.inputs[1]);nt.links.new(bs.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
 mats[key]=mat
if job.get('clean_background'):
 nt=mats['floor'].node_tree;em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(*rgb('#f5f7f8'),1);em.inputs['Strength'].default_value=1;nt.links.new(em.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
objects=[]
for i,desc in enumerate(job['objects']):
 mesh=bpy.data.meshes.new(desc['name']);mesh.from_pydata(data[f'v{i}'].tolist(),[],data[f'f{i}'].tolist());mesh.update();mesh.shade_smooth();mesh.set_sharp_from_angle(angle=math.radians(32));mesh.materials.append(mats[desc['mat']]);obj=bpy.data.objects.new(desc['name'],mesh);sc.collection.objects.link(obj);objects.append(obj)
 if job.get('hide_robot_arm') and (desc['name'].startswith('right_link') or desc['name'].startswith('right_base')):obj.hide_render=True
 if job.get('hide_task_background') and desc['name'].startswith(('table','ground')):obj.hide_render=True
finish_update = None
if task == 'plug' and job.get('ethernet_finish'):
 from ethernet_render_finish import setup_ethernet_finish
 finish_update = setup_ethernet_finish(sc, job, data, objects, mats, rgb)
# Coils retain wire diameter; only pitch changes between the recorded seats.
springobjects=[]
for s in job['springs']:
 curve=bpy.data.curves.new(s['name'],'CURVE');curve.dimensions='3D';curve.resolution_u=1;curve.bevel_depth=s['wire']/2;curve.bevel_resolution=3;sp=curve.splines.new('POLY');n=int(math.ceil(s['turns']*32));sp.points.add(n-1);obj=bpy.data.objects.new(s['name'],curve);sc.collection.objects.link(obj);curve.materials.append(mats['steel']);springobjects.append((obj,sp,n))
cam=bpy.data.cameras.new('Camera');cam.type='ORTHO';co=bpy.data.objects.new('Camera',cam);sc.collection.objects.link(co);sc.camera=co
center=np.array([.55,-.22,.825]) if task=='card' else np.array([.2,-.64,.44]);az=320 if task=='card' else 196;el=28 if task=='card' else 10
cam.ortho_scale=.44 if task=='card' else 1.05
if 'camera' in job:
 center=np.array(job['camera']['center']);az=job['camera']['az'];el=job['camera']['el'];cam.ortho_scale=job['camera']['scale']
if 'CAM_AZ' in os.environ:az=float(os.environ['CAM_AZ'])
if 'CAM_EL' in os.environ:el=float(os.environ['CAM_EL'])
if 'CAM_SCALE' in os.environ:cam.ortho_scale=float(os.environ['CAM_SCALE'])
a,e=np.radians([az,el]);V=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]);R=np.cross([0,0,1],V);R/=np.linalg.norm(R);U=np.cross(V,R);pos=center+V*3
co.location=pos;co.rotation_euler=(Vector(center)-co.location).to_track_quat('-Z','Y').to_euler();cam.clip_start=.01;cam.clip_end=30
# Broad soft sources and a neutral background keep the hardware legible.
def light(name,position,power,size):
 li=bpy.data.lights.new(name,'AREA');li.shape='DISK';li.energy=power;li.size=size;ob=bpy.data.objects.new(name,li);sc.collection.objects.link(ob);ob.location=position;ob.rotation_euler=(Vector(center)-ob.location).to_track_quat('-Z','Y').to_euler()
light('Key',center-1.0*R+1.5*U+1.5*V,13.5,.9);light('Fill',center+1.4*R+.7*U+V,3,1.6);light('Rim',center+.5*R+1.1*U-V,5,.8)
# A matte background beyond the real task fixtures; no mechanisms are hidden.
mesh=bpy.data.meshes.new('Backdrop');p=center-V*2;vv=[p-4*R-4*U,p+4*R-4*U,p+4*R+4*U,p-4*R+4*U];mesh.from_pydata(vv,[],[(0,1,2,3)]);mesh.materials.append(mats['floor']);ob=bpy.data.objects.new('Backdrop',mesh);sc.collection.objects.link(ob)
def setframe(k):
 poses=data['body_poses'][k];gposes=data['geom_poses'][k]
 for i,(obj,desc) in enumerate(zip(objects,job['objects'])):
  if 'visible' in data:obj.hide_render=not bool(data['visible'][k,i])
  if desc['body'] is not None:obj.matrix_world=Matrix(poses[desc['body']].tolist())
  elif desc['geom'] is not None:obj.matrix_world=Matrix(gposes[desc['geom']].tolist())
  if desc.get('flex'):
   P=poses[desc['body']];pad=poses[desc['flex']['pad']][:3,3];localpad=(pad-P[:3,3])@P[:3,:3];delta=localpad-np.array(desc['flex']['refpad']);v=data[f'v{i}']+data[f'flex{i}'][:,None]*delta
   obj.data.vertices.foreach_set('co',v.astype(np.float32).ravel());obj.data.update()
 for s,(obj,sp,n) in zip(job['springs'],springobjects):
  aa,bb=[poses[b][:3,:3]@pt+poses[b][:3,3] for b,pt in zip(s['bodies'],s['ends'])];axis=bb-aa;length=np.linalg.norm(axis);axis/=length;x=poses[s['bodies'][0]][:3,0].copy();x-=axis*np.dot(x,axis);x/=np.linalg.norm(x);y=np.cross(axis,x)
  t=np.linspace(0,1,n);phase=t*2*np.pi*s['turns'];v=aa+t[:,None]*(bb-aa)+s['diameter']/2*(np.cos(phase)[:,None]*x+np.sin(phase)[:,None]*y)
  sp.points.foreach_set('co',np.c_[v,np.ones(n)].astype(np.float32).ravel())
 if finish_update:finish_update(k)
frames=folder/'frames';frames.mkdir(exist_ok=True)
print('DEVICE',sc.cycles.device,prefs.compute_device_type,[(d.type,d.use) for d in prefs.devices],flush=True)
indices=[int(len(data['time'])*.5)] if mode=='preview' else list(range(job.get('start_frame',0),len(data['time']),job.get('frame_step',2)))
if mode.startswith('at:'):indices=[min(len(data['time'])-1,int(mode.split(':')[1]))]
start=time.monotonic()
for j,k in enumerate(indices):
 target=folder/f'preview-{k}.png' if mode!='frames' else frames/f'{k:04d}.png'
 if mode=='frames' and target.exists():continue
 setframe(k);pending=folder/'in-progress.png';sc.render.filepath=str(pending);bpy.ops.render.render(write_still=True);pending.replace(target)
 print(f'FRAME {case} {k} elapsed={time.monotonic()-start:.1f}s',flush=True)
