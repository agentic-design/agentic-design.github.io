"""Prepare presentation-only Ethernet scenes, preserving every recorded pose."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path.cwd()
SOURCE = ROOT / 'outputs/baseline_showcase'
DEST = ROOT / 'outputs/ethernet_finish'
provenance = {
    'scope': 'Rendering treatment only; no new simulation or evaluation trial.',
    'cables': 'Five continuous 6 mm cable jackets interpolate the seven recorded segments of each cable. The additional trailing sections curve to fixed resting points on the tabletop; these extensions are illustrative and have no simulated contact or force.',
    'connector_finish': 'Polycarbonate finish on the original connector geometry, eight decorative contact strips per plug, shallow relief ribs within the existing cable envelope, and small edge bevels.',
    'scene_finish': 'Nickel socket surfaces, a powder-coated display fixture, neutral worktop, blue target cable and grey neighbouring cables.',
    'preserved': 'Historical gripper CAD, all mechanism parts, recorded body and connector poses, timing, selected placements, task outcomes, and benchmark rates.',
    'script': 'scripts/ethernet_render_finish.py',
}
metadata = ROOT / 'website/assets/comparisons/plug.json'
document = json.loads(metadata.read_text())
for case in ['plug_stock', 'plug_coopt']:
    source, dest = SOURCE / case, DEST / case
    (dest / 'cad-scene').mkdir(parents=True, exist_ok=True)
    for name in ['record.npz', 'evidence.json']:
        shutil.copy2(source / name, dest / name)
    for name in ['scene.json', 'scene.npz', 'audit.json']:
        shutil.copy2(source / 'cad-scene' / name, dest / 'cad-scene' / name)
    scene = dest / 'cad-scene/scene.json'
    job = json.loads(scene.read_text()); job['ethernet_finish'] = True
    job['render_finish'] = provenance
    scene.write_text(json.dumps(job, indent=2) + '\n')
    for name in ['record.npz', 'cad-scene/scene.npz']:
        assert (source / name).read_bytes() == (dest / name).read_bytes()
    condition = case.split('_')[1]
    document['conditions'][condition]['render_finish'] = dict(
        **provenance,
        scene_packet_sha256=hashlib.sha256((dest / 'cad-scene/scene.npz').read_bytes()).hexdigest(),
    )
document['scope'] = 'Selected illustrative simulation replays, not additional benchmark trials. Full 40-placement rates are shown alongside. Matching recorded design, task world, policy and placement; exact historical gripper CAD. Connector finishes and cable rendering are described in render_finish. All outcomes agree with historical logs.'
metadata.write_text(json.dumps(document, indent=2) + '\n')
print('Ethernet presentation scenes prepared; recorded poses and source files unchanged.')
