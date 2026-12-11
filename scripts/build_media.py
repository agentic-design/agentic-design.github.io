#!/usr/bin/env python3
"""Package recorded research media for the website. Requires ffmpeg, Pillow, PyMuPDF.

python scripts/build_media.py --source /path/to/dexdesigner-dev --paper /path/to/paper.pdf
No simulation states are generated or modified by this script.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image
import pymupdf

SITE = Path(__file__).resolve().parents[1]
TASKS = ('advil_cap', 'padlock_key', 'card_pickup', 'force_amplifier', 'rj45_unplug', 'scissor_latch')


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--paper', type=Path, required=True)
    args = parser.parse_args()
    root = args.source.resolve()
    videos = SITE / 'assets/videos'
    posters = SITE / 'assets/posters'
    images = SITE / 'assets/images'
    for p in (videos, posters, images, SITE / 'assets/paper'):
        p.mkdir(parents=True, exist_ok=True)
    manifest = []

    def video(src, name, kind, note='', at=1.5):
        dst = videos / f'{name}.mp4'
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        stamp = dst.with_suffix('.sha256')
        if not dst.exists() or not stamp.exists() or stamp.read_text() != digest:
            run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src,
                '-an', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1',
                '-c:v', 'libx264', '-threads', '2', '-preset', 'slow', '-crf', '25',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', dst)
            stamp.write_text(digest)
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', at,
            '-i', dst, '-frames:v', '1', '-vf', 'scale=640:-1',
            '-c:v', 'libwebp', '-quality', '82', posters / f'{name}.webp')
        metadata = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_entries',
            'format=duration:stream=width,height,codec_name,pix_fmt', '-of', 'json', str(dst)]))
        manifest.append(dict(id=name, type=kind, source=str(src.relative_to(root)),
                             source_sha256=digest, file=f'assets/videos/{name}.mp4',
                             poster=f'assets/posters/{name}.webp', bytes=dst.stat().st_size,
                             note=note, **metadata))
        print(f'Prepared {name}', flush=True)

    talk = root / 'outputs/talk/videos'
    for task in TASKS:
        note = ('Recorded simulation; speed labels retained. '
                'Nut shell separation and released cable fall are illustrative render elements.'
                if task in ('force_amplifier', 'rj45_unplug') else
                'Recorded simulation; speed labels retained.')
        video(talk / f'{task}.mp4', task, 'simulation', note)
        video(talk / 'see' / f'{task}.mp4', task + '-detail', 'cutaway',
              note + ' Surrounding geometry is translucent for visibility.')
    for task in ('padlock_key', 'force_amplifier'):
        video(talk / 'see' / f'{task}_below.mp4', task + '-below', 'cutaway',
              'Illustrative underside view of recorded simulation. Surroundings made translucent.')
    video(talk / 'tank_real_full.mp4', 'hardware', 'physical',
          'Physical prototype on a dry tabletop, shown at 2x speed. Not an underwater trial.')
    video(talk / 'tank_build.mp4', 'assembly', 'assembly',
          'Illustrated component assembly sequence, not a robot assembly experiment.', at=7)
    video(talk / 'tasks_grid.mp4', 'overview', 'simulation',
          'Six recorded task rollouts. Original per-task speed labels retained.')
    for src in sorted((root / 'outputs/talk/existing_videos/mechanisms').glob('*.gif')):
        video(src, 'library-' + src.stem, 'mechanism',
              'Annotated mechanism-library simulation converted from the source GIF.', at=0)

    for task in TASKS:
        im = Image.open(root / f'outputs/talk/stills/hero_{task}.png').convert('RGB')
        im.thumbnail((1000, 800))
        im.save(images / f'{task}.webp', quality=88)
    paper = pymupdf.open(args.paper)
    # Exact figure regions from the supplied December 11 manuscript, version (16).
    for name, page, box, scale in [
        ('overview', 0, (53, 163, 554, 436), 3),
        ('controller', 3, (49, 55, 300, 271), 4),
        ('throughput', 4, (328, 53, 554, 199), 5),
        ('stress', 4, (328, 204, 554, 346), 5),
    ]:
        pix = paper[page].get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=pymupdf.Rect(box), alpha=False)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        im.save(images / f'{name}.webp', quality=94)
    shutil.copy2(args.paper, SITE / 'assets/paper/agccd.pdf')
    (SITE / 'assets/media-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'{len(manifest)} videos; {sum(m["bytes"] for m in manifest) / 1e6:.1f} MB total')


if __name__ == '__main__':
    main()
