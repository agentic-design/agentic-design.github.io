"""Encode selected matched baseline replays as independent native-control videos."""
from pathlib import Path
import json,sys,os
import numpy as np
from PIL import Image,ImageDraw
from render_iterations import font,encoder
ROOT=Path.cwd();BASE=Path(os.environ.get('CAD_REPLAY_ROOT', ROOT/'outputs/baseline_showcase'));OUT=ROOT/'website/assets/comparisons'
PHASE={'pick':'Pick up card','place':'Seat card in holder','enter':'Approach tank','catch':'Grasp and retract','lift':'Raise from tank','deliver':'Deliver to tray','approach':'Approach connector','unplug':'Extract connector','release':'Release','end':'Trial complete'}
POSTERS={'card_stock':200,'card_coopt':352,'tank_stock':150,'tank_coopt':520,'plug_stock':320,'plug_coopt':180}
for case,poster in POSTERS.items():
 if len(sys.argv)>1 and sys.argv[1] not in case:continue
 p=BASE/case;z=np.load(p/'record.npz');e=json.loads((p/'evidence.json').read_text());frames=p/'cad-scene/frames'
 indices=list(range(0,len(z['time']),2));assert all((frames/f'{k:04d}.png').exists() for k in indices),case
 def shot(k):
  im=Image.new('RGB',(960,960),'#f5f7f8');raw=Image.open(frames/f'{k:04d}.png').convert('RGB');assert raw.size in [(960,840),(608,684)]
  if raw.size==(608,684):raw=raw.resize((747,840),Image.Resampling.LANCZOS)
  im.paste(raw,((960-raw.width)//2,64));d=ImageDraw.Draw(im)
  label=PHASE.get(str(z['phase'][k]),str(z['phase'][k]));d.text((24,20),label,font=font(23),fill='#243642')
  t=min(float(z['time'][k]),e['replay']['seconds']);d.text((936,22),f'2×  ·  {t:.1f} s',font=font(20),fill='#53616d',anchor='ra');return im
 pending=OUT/f'{case}.pending.mp4';proc=encoder(pending,960,960)
 for k in indices:
  im=shot(k);data=np.asarray(im,dtype=np.uint8).tobytes();proc.stdin.write(data)
 for _ in range(25):proc.stdin.write(data)
 proc.stdin.close();assert proc.wait()==0;pending.replace(OUT/f'{case}.mp4')
 poster=min(poster,indices[-1]);poster-=poster%2;shot(poster).save(OUT/f'{case}.webp',quality=94)
 print(case,'rendered',(len(indices)+25)/25,'s',flush=True)
