"""Compose scientific FEM views with a shared labeled color scale and source metrics."""
from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw
from render_iterations import font,encoder
ROOT=Path.cwd();src=ROOT/'outputs/verification_fem/renders';out=ROOT/'website/assets/verification/fem';meta=json.loads((out/'data.json').read_text())
INK='#243642';MUTED='#53616d'
def text(draw,xy,s,size=24,bold=False,fill=INK,**kw):draw.text(xy,s,font=font(size,bold),fill=fill,**kw)
def bar(im,x,y,w=900,h=20):
 rgb=np.round(np.array(meta['palette'])*255).astype(np.uint8);ramp=Image.fromarray(rgb[np.newaxis]).resize((w,h));im.paste(ramp,(x,y));d=ImageDraw.Draw(im)
 for val,label in [(.1,'≤0.1'),(1,'1'),(10,'10'),(30,'30')]:
  xx=x+np.log(val/.1)/np.log(300)*w;d.line((xx,y+h,xx,y+h+7),fill=MUTED,width=2);text(d,(xx,y+h+12),label,20,anchor='mt')
 text(d,(x+w/2,y-35),'von Mises stress · MPa · logarithmic scale',23,anchor='mt')
for case in ['task','jam']:
 for suffix in ['', '-detail']:
  Image.open(src/f'{case}{suffix}.png').save(out/f'{case}{suffix}.webp',quality=95)
Image.open(src/'assembly.png').save(out/'assembly.webp',quality=93)
fig=Image.new('RGB',(2400,1360),'white');d=ImageDraw.Draw(fig)
text(d,(50,35),'Finite-element analysis',42,True);text(d,(2350,45),'Card-pickup carriage · PLA',28,anchor='ra',fill=MUTED)
for j,case in enumerate(['task','jam']):
 fig.paste(Image.open(src/f'{case}.png'),(j*1200,130));d=ImageDraw.Draw(fig);result=meta['cases'][j]
 text(d,(50+j*1200,104),['Task load','Jam load'][j],28,True,fill='#286b99')
 text(d,(50+j*1200,995),f"Averaged peak  {result['peaks_MPa']['von_mises']:.2f} MPa",28,True)
 text(d,(50+j*1200,1040),f"Maximum displacement  {result['deflection_mm']['max']:.3f} mm",24,fill=MUTED)
bar(fig,750,1150,900)
d=ImageDraw.Draw(fig);text(d,(50,1265),'Undeformed geometry. Surface nodal stress shown; peak values use a 0.3 mm averaging radius.',25,fill=MUTED)
text(d,(50,1307),'Selected component and load cases recomputed from CAD and recorded loads; not a full-design strength gate.',23,fill=MUTED)
for ext in ['png','webp','pdf']:fig.save(out/f'comparison.{ext}',**({'quality':95} if ext=='webp' else {'resolution':180} if ext=='pdf' else {}))
# Independent hotspot figure keeps the pin-bore detail readable at full resolution.
detail=Image.new('RGB',(1200,1120),'white');detail.paste(Image.open(src/'jam-detail.png'),(0,70));d=ImageDraw.Draw(detail)
text(d,(32,20),'Stress concentration at the pin bore',29,True);bar(detail,200,960,800)
text(d,(32,1080),'Jam load · undeformed geometry · same stress scale',22,fill=MUTED)
detail.save(out/'detail.png');detail.save(out/'detail.pdf',resolution=180)
proc=encoder(out/'fem.pending.mp4',1200,1160)
for k in range(300):
 im=Image.new('RGB',(1200,1160),'white');im.paste(Image.open(src/f'{k:04d}.png'),(0,72));d=ImageDraw.Draw(im)
 label='Task load' if k<100 else 'Jam load' if k<200 else 'Jam load · exaggerated deformation'
 text(d,(30,22),label,27,True)
 if k>=200:
  scale=200*np.sin((k-200)/99*np.pi)**2;text(d,(1170,25),f'Displacement ×{scale:.0f}',23,fill='#286b99',anchor='ra')
 bar(im,260,958,680,16)
 if k>=200:text(d,(600,1040),'Full-load stress held fixed; deformation scale varies for illustration.',19,fill=MUTED,anchor='mt')
 proc.stdin.write(np.asarray(im,dtype=np.uint8).tobytes())
proc.stdin.close();assert proc.wait()==0;(out/'fem.pending.mp4').replace(out/'fem.mp4')
print('FEM figures and 12-second video composed')
