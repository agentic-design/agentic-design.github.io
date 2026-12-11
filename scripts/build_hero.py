#!/usr/bin/env python3
"""Make a silent background montage from existing task rollouts; preserve speed badges."""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ('advil_cap', 'padlock_key', 'card_pickup', 'force_amplifier', 'rj45_unplug', 'scissor_latch')


def main():
    sources = []
    with tempfile.TemporaryDirectory(prefix='agccd-hero-') as temp:
        temp = Path(temp)
        clips = []
        for i, task in enumerate(TASKS):
            src = ROOT / f'assets/videos/{task}.mp4'
            dst = temp / f'{i}.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '2', '-i', str(src), '-t', '4', '-an',
                            '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=0xa4b5c2,setsar=1,fps=25',
                            '-c:v', 'libx264', '-crf', '23', '-preset', 'slow', '-threads', '2', '-pix_fmt', 'yuv420p', str(dst)], check=True)
            clips.append(f"file '{dst}'")
            sources.append(dict(file=f'assets/videos/{task}.mp4', start_seconds=2, duration_seconds=4))
        listing = temp / 'clips.txt'
        listing.write_text('\n'.join(clips))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing),
                        '-c', 'copy', '-movflags', '+faststart', str(ROOT / 'assets/videos/hero.mp4')], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.5', '-i', str(ROOT / 'assets/videos/hero.mp4'),
                    '-frames:v', '1', '-c:v', 'libwebp', '-quality', '85', str(ROOT / 'assets/posters/hero.webp')], check=True)
    (ROOT / 'assets/hero-manifest.json').write_text(json.dumps(dict(
        file='assets/videos/hero.mp4', clips=sources,
        note='Background montage of recorded simulations; original source playback speeds retained. Not a continuous trial.'), indent=2) + '\n')


if __name__ == '__main__':
    main()
