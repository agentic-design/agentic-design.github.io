"""Cache current CAD for the verification renders; remove a case cache to refresh it."""

from pathlib import Path
import importlib, pickle, dataclasses, numpy as np
from dexdesigner.usecases import cadparts

out = Path("outputs/verification_visuals")
out.mkdir(parents=True, exist_ok=True)
classes = {
    "advil_cap": "AdvilCapTurret",
    "padlock_key": "KeyTurner",
    "card_pickup": "CardPickup",
    "rj45_unplug": "RJ45Unplug",
}
for case, cls in classes.items():
    path = out / f"{case}.pkl"
    if path.exists():
        continue
    mod = importlib.import_module(f"dexdesigner.usecases.{case}.design")
    cad = importlib.import_module(f"dexdesigner.usecases.{case}.cad")
    rec = cad.build_record(getattr(mod, cls)())
    parts = {}
    for n, p in rec.parts.items():
        m = cadparts.to_trimesh(p.solid, tolerance=0.06)
        parts[n] = dict(v=np.asarray(m.vertices), f=np.asarray(m.faces), body=p.body, kind=p.kind, spec=p.spec)
    raw = dict(
        parts=parts,
        joints=[dataclasses.asdict(j) for j in rec.joints],
        bonds=[dataclasses.asdict(b) for b in rec.bonds],
    )
    with path.open("wb") as f:
        pickle.dump(raw, f)
    print(case, len(parts), "parts cached", flush=True)
