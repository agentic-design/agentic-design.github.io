"""Illustrative scissor-driven gripper study, distinct from the paper benchmark.

The terminal scissor links have integral gripping fingers. All pivots, carriage
mounts and jaws are present. There is no latch or independent jaw actuator.
The cube moves through MuJoCo contact and gravity, never an authored trajectory.
"""
from pathlib import Path
from dataclasses import replace
import json, pickle, copy, math, xml.etree.ElementTree as ET
import numpy as np
import mujoco
from dexdesigner.mechanism.components import CarriageAdapters, Scissor, Composition
from dexdesigner.mechanism.scissor_latch import ScissorLatch
from dexdesigner.mechanism.graph import Geom
from dexdesigner.mechanism import cad, yam
from dexdesigner.mechanism.cadkit import MM, BLUE

ROOT=Path.cwd();OUT=ROOT/'outputs/iteration_renders/tank_nolatch';OUT.mkdir(parents=True,exist_ok=True)
P=replace(ScissorLatch(),half_link=.064,cells=4,base_z=-.094,link_width=.012)
Q_GRASP=.014

class ScissorFingers(Scissor):
    """Scissor with integral terminal fingers; no half-links, carrier or latch."""
    name='scissor_driven_jaws'
    provides=('end_effector',)
    def mechanism(self,ctx):
        super().mechanism(ctx)
        for n in list(ctx.m.bodies):
            if n.startswith('half_'): del ctx.m.bodies[n]
        # Orient each finger vertically at the design's grasp aperture. Its
        # angle thereafter follows the terminal scissor link directly.
        h_ref=float(ctx.p.half_cell(ctx.q));h_grasp=float(ctx.p.half_cell(Q_GRASP))
        for name in [f'link_P{ctx.p.cells-1}',f'link_N{ctx.p.cells-1}']:
            b=ctx.m.bodies[name];end=np.array(b.geoms[0].b);sign=np.sign(end[1])
            angle=sign*(math.atan2(ctx.q+ctx.p.pin_offset,h_ref)-math.atan2(Q_GRASP+ctx.p.pin_offset,h_grasp))
            R=np.array([[1,0,0],[0,math.cos(angle),-math.sin(angle)],[0,math.sin(angle),math.cos(angle)]])
            # The finger overlaps the link end by 6 mm; it is a single printed solid.
            center=end+R@np.array([0,-sign*.002,-.017])
            b.geoms.append(Geom('box',size=(.010,.004,.023),pos=tuple(center),quat=(math.cos(angle/2),math.sin(angle/2),0,0),contact=True,friction='1.0 0.005 0.0001',name='gripping_finger'))
            b.mass+=.010
        ctx.ports['end_effector']='direct_scissor_fingers'
    def cad(self,ctx):
        super().cad(ctx)
        for name in [f'link_P{ctx.p.cells-1}',f'link_N{ctx.p.cells-1}']:
            g=ctx.m.bodies[name].geoms[-1];angle=2*math.atan2(g.quat[1],g.quat[0])
            jaw=ctx.bd.Pos(*(np.asarray(g.pos)*MM))*ctx.bd.Rot(math.degrees(angle),0,0)*ctx.bd.Box(*(np.asarray(g.size)*2*MM))
            solid,body,color=ctx.asm.parts[name]
            ctx.asm.parts[name]=(solid+ jaw,body,BLUE)

C=Composition('scissor_gripper_no_latch',[CarriageAdapters(),ScissorFingers()])
checks=C.check()+C.rules(P);assert all(x.ok for x in checks),[x.line() for x in checks if not x.ok]
# Generate complete CAD from the same composition used by the simulation.
asm=cad.build(P,composition=C);parts={}
for n,(solid,body,color) in asm.parts.items():
    assert solid.is_valid,n
    if not n.startswith(('pin_','screw_')):assert len(solid.solids())==1,n
    v,f=solid.tessellate(.05,.2)
    parts[n]=dict(v=np.array([tuple(x) for x in v]),f=np.asarray(f),body=body,color=color,kind='hardware' if n.startswith(('pin_','screw_')) else 'printed')
with (OUT/'full-cad.pkl').open('wb') as f:pickle.dump(dict(task='tank',condition='nolatch',commit=None,parts=parts,springs=[],joints=asm.joints,bonds=asm.bonds),f)
asset=yam.generate(P,OUT/'robot',arms=('right',),composition=C)
root=ET.parse(asset).getroot()
for e in root.iter():
    if e.get('file'):e.set('file',str((asset.parent/e.get('file')).resolve()))
# Preserve a raw reference pose for CAD-to-body binding.
ET.ElementTree(root).write(OUT/'robot.xml')
grip=copy.deepcopy(root.find(".//body[@name='right_gripper']"))
world=root.find('worldbody');world.clear()
# Keep every housing, carriage, mount, scissor link, pivot and finger.
grip.set('quat','1 0 0 0');grip.set('gravcomp','0');ET.SubElement(grip,'freejoint',name='hand_free')
# At nominal grasp aperture the fingers straddle the 36 mm cube, above the floor.
base_z=.030 - (P.base_z-2*P.cells*float(P.half_cell(Q_GRASP))-.017)
grip.set('pos',f'.2 -.575 {base_z}');world.append(grip)
for tag in ['actuator','tendon','equality','contact']:
    el=root.find(tag)
    if el is not None:
        for item in list(el):
            if not all(v.startswith('right_') for key,v in item.attrib.items() if key in ['joint','joint1','joint2','body1','body2']):el.remove(item)
            elif tag=='actuator' and item.get('joint') not in ['right_joint7','right_joint8']:el.remove(item)
target=ET.SubElement(world,'body',name='hand_target',mocap='true',pos=f'.2 -.575 {base_z}')
eq=root.find('equality')
if eq is None:eq=ET.SubElement(root,'equality')
ET.SubElement(eq,'weld',name='arm_support',body1='right_gripper',body2='hand_target',solref='.002 1',solimp='.99 .999 .001')
for e in root.findall('keyframe'):root.remove(e)
option=root.find('option')
if option is None:option=ET.SubElement(root,'option')
option.set('timestep','.0005');option.set('gravity','0 0 -9.81');option.set('iterations','100');option.set('solver','Newton')
# Match the archived example's task fixtures (transparent walls in the render).
old=mujoco.MjModel.from_binary_path(str(ROOT/'outputs/iteration_renders/tank_coopt/model.mjb'));od=mujoco.MjData(old);mujoco.mj_forward(old,od)
for i in range(old.ngeom):
    n=old.geom(i).name
    if n and n.startswith(('tank_','tray')):
        ET.SubElement(world,'geom',name=n,type='box',size=' '.join(map(str,old.geom_size[i])),pos=' '.join(map(str,od.geom_xpos[i])),rgba='.4 .5 .6 .15')
cube=ET.SubElement(world,'body',name='cube',pos='.2 -.575 .03');ET.SubElement(cube,'freejoint',name='cube_free');ET.SubElement(cube,'geom',name='cube',type='box',size='.018 .018 .018',mass='.05',friction='1 .005 .0001',rgba='.9 .6 .2 1')
ET.indent(root);ET.ElementTree(root).write(OUT/'study.xml')
for geom in root.iter('geom'):
    geom.set('solref','.002 1');geom.set('solimp','.95 .99 .001')
ET.ElementTree(root).write(OUT/'study.xml')
m=mujoco.MjModel.from_xml_path(str(OUT/'study.xml'));d=mujoco.MjData(m)
# Fixed arm/housing: isolate carriage reversal, with a 80 mm preparatory lift.
acts=[m.actuator(i).id for i in range(m.nu)]
assert len(acts)==2
mid=m.body('hand_target').mocapid[0];cubeid=m.body('cube').id
qpos=[];times=[];phases=[];heights=[];touch=[];mocap=[]
def smooth(t):return .5-.5*math.cos(math.pi*np.clip(t,0,1))
for step in range(int(12/.0005)):
    t=step*.0005
    if t<1:q=.035;phase='Approach'
    elif t<4:q=.035+(.004-.035)*smooth((t-1)/3);phase='Close and grasp'
    elif t<5:q=.004;phase='Hold grasp'
    elif t<6:q=.004;phase='Lift cube'
    elif t<9:q=.004+(.036-.004)*smooth((t-6)/3);phase='Retract scissor'
    else:q=.036;phase='Cube released'
    d.ctrl[:]=q-P.stroke
    d.mocap_pos[mid]=[.2,-.575,base_z+.080*smooth((t-5)/1)]
    mujoco.mj_step(m,d)
    if step%80==0:
        qpos.append(d.qpos.copy());mocap.append(d.mocap_pos.copy());times.append(t);phases.append(phase);heights.append(d.xpos[cubeid,2]);touch.append(sum(1 for c in d.contact[:d.ncon] if m.geom_bodyid[c.geom1]==cubeid or m.geom_bodyid[c.geom2]==cubeid))
np.savez_compressed(OUT/'record.npz',qpos=qpos,mocap_pos=mocap,time=times,phase=phases,action=phases,cube_z=heights)
mujoco.mj_saveModel(m,str(OUT/'model.mjb'),None)
report=dict(label='Illustrative simulation: direct scissor-driven jaws, no latch',benchmark=False,cad_parts=len(parts),components=[c.name for c in C.components],checks=[c.line() for c in checks],cube_z_min=float(min(heights)),cube_z_max=float(max(heights)),cube_z_final=float(heights[-1]),frames=len(times),geometry='Terminal scissor links and gripping fingers are integral printed parts. No latch, jaw actuator, or authored cube trajectory.',motion='Close, hold, lift housing 80 mm, then reverse carriage motion to retract. Cube motion is determined by contact and gravity.',parameters=dict(half_link_m=P.half_link,cells=P.cells,jaw_friction=1.0),limits='New mechanism illustration, not a historical paper condition or a 40-placement result.')
assert heights[150]>.090, ('cube not lifted before retraction',heights[150])
assert abs(heights[-1]-.03)<.002, ('cube did not return to floor',heights[-1])
(OUT/'study.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
