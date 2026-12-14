"""Compose the three CAD stages as a figure and a clearly labeled storyboard."""
from pathlib import Path
import textwrap
from PIL import Image, ImageDraw
import numpy as np
from render_iterations import OUT, font, txt, save_poster, encoder, BLUE, INK, MUTED, LINE

stages = [
    ('scissor_reach', 'scissor-reach', '1  Scissor only', 'Extend toward the object',
     'The initial mechanism supplies reach. There is no grasp-retention latch.', 'CAD construction illustration'),
    ('scissor_retract', 'scissor-retract', '2  Retention requirement', 'Keep the grasp closed while retracting',
     'Opening the carriages folds the scissor. The object must remain held through this reversal.', 'CAD construction illustration'),
    ('scissor_latched', 'scissor-latched', '3  Add the latch', 'Retain the cube as the scissor folds',
     'The slot and over-center spring preserve the closed grasp during retraction.', 'Complete CAD at a recorded lift pose'),
]
shots = []
for case, name, *_ in stages:
    im = Image.open(Path('outputs/iteration_renders') / case / 'cad-scene/preview-0.png').convert('RGB')
    im.save(OUT / f'{name}.png')
    im.save(OUT / f'{name}.webp', quality=94)
    shots.append(im.resize((590,656), Image.Resampling.LANCZOS))


def compose(active=None):
    im = Image.new('RGB', (1920,1080), 'white')
    dr = ImageDraw.Draw(im)
    txt(dr,(32,24),'Water retrieval: from reach to grasp retention',38,bold=True)
    txt(dr,(32,80),'Mechanism development · scissor-only stages are design illustrations, without trial scores',23,MUTED)
    for i, (stage, shot) in enumerate(zip(stages, shots)):
        _,_,title,subtitle,caption,source = stage
        x = 32 + i*624
        dr.rectangle((x,126,x+590,131), fill=BLUE if active is None or active==i else LINE)
        txt(dr,(x,147),title,27,bold=True)
        txt(dr,(x,190),subtitle,22,BLUE)
        im.paste(shot,(x,233))
        dr = ImageDraw.Draw(im)
        for n, line in enumerate(textwrap.wrap(caption,width=47)):
            txt(dr,(x,907+29*n),line,23,INK)
        txt(dr,(x,1002),source,19,MUTED)
    txt(dr,(32,1050),'No-latch CAD: mounts, links, pivot pins and tip guide. Final assembly: latch, spring, jaws and all hardware.',19,MUTED)
    return im

save_poster(compose(), 'scissor-progression')
proc = encoder(OUT / 'scissor-progression.mp4')
for i in range(3):
    frame = np.asarray(compose(i),dtype=np.uint8).tobytes()
    for _ in range(100):
        proc.stdin.write(frame)
proc.stdin.close()
assert proc.wait()==0
print('Saved progression figure, individual renders, and 12-second storyboard.')
