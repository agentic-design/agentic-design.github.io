"""Encode independent video players from full CAD frames; no scores baked into imagery."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw
import numpy as np
from render_iterations import encoder, font

ROOT=Path.cwd();BASE=ROOT/'outputs/iteration_renders';OUT=ROOT/'website/assets/iterations'
items=[('tank_nolatch_panel','water-unlatched',149),('tank_final_panel','water-final',520),('card_stock','card-stock',304),('card_coopt','card-final',290)]
for case,name,poster in items:
    if len(sys.argv)>1 and sys.argv[1] not in name:continue
    frames=sorted((BASE/case/'cad-scene/frames').glob('*.png'))
    expected={'tank_nolatch_panel':300,'tank_final_panel':282,'card_stock':153,'card_coopt':193}[case]
    assert len(frames)==expected,(case,len(frames),expected)
    source={'tank_nolatch_panel':'tank_nolatch','tank_final_panel':'tank_coopt'}.get(case,case)
    record=np.load(BASE/source/'record.npz')
    speed=1 if case=='tank_nolatch_panel' else 2
    def annotated(path):
        shot=Image.open(path).convert('RGB');image=Image.new('RGB',(shot.width,shot.height+(120 if name.startswith('water') else 80)),'#f5f7f8');image.paste(shot,(0,0));draw=ImageDraw.Draw(image);k=int(path.stem)
        phase=str(record['phase'][k]);label={'enter':'Approach','catch':'Grasp and retract','lift':'Raise from tank','deliver':'Deliver to tray','end':'Trial complete','pick':'Pick up card','place':'Place in holder'}.get(phase,phase)
        draw.rectangle((12,8,32+draw.textlength(label,font=font(21)),49),fill='#f5f7f8');draw.text((22,18),label,font=font(21),fill='#303b45')
        stamp=f'{speed}×  ·  {float(record["time"][k]):.1f} s';draw.rectangle((image.width-32-draw.textlength(stamp,font=font(18)),8,image.width-12,49),fill='#f5f7f8');draw.text((image.width-22,18),stamp,font=font(18),fill='#53616d',anchor='ra')
        return image
    size=annotated(frames[0]).size
    pending=OUT/f'{name}.pending.mp4'
    proc=encoder(pending,*size)
    for path in frames:
        image=annotated(path);assert image.size==size
        data=np.asarray(image,dtype=np.uint8).tobytes();proc.stdin.write(data)
    # One second to inspect the recorded end state.
    for _ in range(25):proc.stdin.write(data)
    proc.stdin.close();assert proc.wait()==0
    pending.replace(OUT/f'{name}.mp4')
    image=annotated(BASE/case/'cad-scene/frames'/f'{poster:04d}.png')
    image.save(OUT/f'{name}.webp',quality=94)
    print(name,len(frames)/25+1,'seconds',size,flush=True)
