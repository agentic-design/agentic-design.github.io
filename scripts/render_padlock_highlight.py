"""Render the front-page padlock study from the same CAD and poses as the viewer.

Run from the site root with Blender's bpy 4.5, NumPy and ffmpeg available.
Coordinates in the source model are millimeters, Z up. The shot retimes
recorded poses for inspection. It doesn't simulate any additional motion.
"""

import json
import subprocess
import tempfile
from bisect import bisect_right
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1] / "assets"
FPS = 30
DURATION = 10
DATA = json.loads((ROOT / "models/padlock_key.json").read_text())
POSES = DATA["frames"]
STEPS = [p["step"] for p in POSES]


def material(name, rgb, metal, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = roughness
    return mat


# The CAD stores cylindrical spring envelopes. For the four visible compression
# springs show helical wire within them and adjust pitch with seat separation.
# Values in mm: local axis, wire diameter, turns, part carrying the opposite seat.
REST = {p["name"]: t for p, t in zip(DATA["parts"], POSES[0]["transforms"], strict=True)}
COILS = {
    "float_spring": (2, 0.5, 15, "float"),
    "carrier_spring": (1, 0.6, 40, "carrier"),
    "hood_spring_p": (1, 0.35, 86, "hood"),
    "hood_spring_n": (1, 0.35, 86, "hood"),
}


def coil(name, extents, mat, updates):
    axis, wire, turns, other = COILS[name]
    path = bpy.data.curves.new(name, "CURVE")
    path.dimensions = "3D"
    path.bevel_depth = wire / 2
    path.bevel_resolution = 2
    path.use_fill_caps = True
    spline = path.splines.new("POLY")
    count = turns * 28 + 1
    spline.points.add(count - 1)
    phase = np.linspace(0, turns * 2 * np.pi, count)
    radius = max(extents[(axis + 1) % 3], extents[(axis + 2) % 3]) - wire / 2
    coords = np.ones((count, 4), dtype=np.float32)
    coords[:, (axis + 1) % 3] = radius * np.cos(phase)
    coords[:, (axis + 2) % 3] = radius * np.sin(phase)
    path.materials.append(mat)
    obj = bpy.data.objects.new(name, path)
    rest = REST[other][axis]
    reference = REST[name][axis]

    def update():
        delta = bpy.data.objects[other].location[axis] - rest
        delta -= obj.location[axis] - reference
        half = extents[axis] - wire / 2
        ends = (-half + delta, half) if axis == 2 else (-half, half + delta)
        coords[:, axis] = np.linspace(*ends, count)
        spline.points.foreach_set("co", coords.ravel())
        path.update_tag()

    updates.append(update)
    return obj


def mechanism():
    updates = []
    # Import directly to retain the viewer's axes and mm units without glTF conversion.
    raw = (ROOT / "models/padlock_key.glb").read_bytes()
    end = int.from_bytes(raw[12:16], "little") + 20
    gltf = json.loads(raw[20:end])

    def accessor(index):
        spec = gltf["accessors"][index]
        view = gltf["bufferViews"][spec["bufferView"]]
        offset = end + 8 + view.get("byteOffset", 0) + spec.get("byteOffset", 0)
        dtype = {5125: "<u4", 5126: "<f4", 5123: "<u2"}[spec["componentType"]]
        count = spec["count"] * (3 if spec["type"] == "VEC3" else 1)
        return np.frombuffer(raw, dtype, count, offset).reshape(-1, 3).tolist()

    steel = material("Steel", (0.44, 0.51, 0.62), 0.94, 0.22)
    graphite = material("Graphite", (0.022, 0.039, 0.073), 0.6, 0.32)
    silver = material("Satin", (0.48, 0.55, 0.67), 0.32, 0.39)
    blue = material("Cobalt", (0.012, 0.105, 0.62), 0.52, 0.26)
    brass = material("Brass", (0.92, 0.43, 0.055), 0.79, 0.34)
    key = material("Key", (0.99, 0.58, 0.12), 0.77, 0.21)
    colors = {
        "adapter_left": graphite,
        "adapter_right": graphite,
        "float": silver,
        "carrier": silver,
        "drum": blue,
        "holder": blue,
        "hood": silver,
        "collar": blue,
        "key_blank": key,
        "clamp_screw": graphite,
        "clamp_nut": graphite,
    }
    colors["Padlock body"] = brass
    for label in ("carrier", "hood", "float"):
        shell = silver.copy()
        shell.name = label
        tree = shell.node_tree
        mix = tree.nodes.new("ShaderNodeMixShader")
        glass = tree.nodes.new("ShaderNodeBsdfTransparent")
        tree.links.new(tree.nodes.get("Principled BSDF").outputs[0], mix.inputs[1])
        tree.links.new(glass.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
        colors[label] = shell
    objects = []
    for part, mesh in zip(DATA["parts"], gltf["meshes"], strict=True):
        assert part["node"] == mesh["name"]
        name = part["name"]
        (prim,) = mesh["primitives"]
        if name in COILS:
            extents = gltf["accessors"][prim["attributes"]["POSITION"]]["max"]
            obj = coil(name, extents, steel, updates)
            bpy.context.collection.objects.link(obj)
            obj.rotation_mode = "QUATERNION"
            objects.append(obj)
            continue
        geo = bpy.data.meshes.new(name)
        geo.from_pydata(accessor(prim["attributes"]["POSITION"]), [], accessor(prim["indices"]))
        geo.update()
        obj = bpy.data.objects.new(name, geo)
        bpy.context.collection.objects.link(obj)
        obj.rotation_mode = "QUATERNION"
        geo.materials.append(colors.get(name, steel))
        geo.shade_smooth()
        geo.set_sharp_from_angle(angle=radians(35))
        bevel = obj.modifiers.new("Edge highlights", "BEVEL")
        bevel.width = 0.33 if part["kind"] == "printed" else 0.09
        bevel.segments = 3
        bevel.harden_normals = True
        objects.append(obj)
    return objects, updates


def studio(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(kind[0] == "OPTIX" for kind in prefs.get_device_types(bpy.context)):
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_use_gpu = scene.cycles.device == "GPU"
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 18
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, width * 2 // 3
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 10
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    nodes = scene.world.node_tree.nodes
    bg = nodes.get("Background")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    rays = nodes.new("ShaderNodeLightPath")
    strength = nodes.new("ShaderNodeMath")
    strength.operation = "MULTIPLY_ADD"
    strength.inputs[2].default_value = 0.27
    strength.inputs[1].default_value = 32
    scene.world.node_tree.links.new(rays.outputs["Is Camera Ray"], strength.inputs[0])
    scene.world.node_tree.links.new(strength.outputs[0], bg.inputs["Strength"])
    for pos, power, size, height, tint in [
        ((160, -140, 220), 600000, 290, 130, (1, 0.95, 0.89)),
        ((-150, 40, 160), 510000, 220, 90, (0.73, 0.84, 1)),
        ((-80, -80, -180), 410000, 290, 130, (0.9, 0.94, 1)),
        ((110, 165, -110), 300000, 250, 55, (1, 0.98, 0.94)),
        ((220, -10, -20), 120000, 180, 56, (0.72, 0.83, 1)),
    ]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size, lamp.size_y = size, height
        lamp.energy, lamp.color = power * 0.58, tint
        light = bpy.data.objects.new("Softbox", lamp)
        bpy.context.collection.objects.link(light)
        light.location = Vector(pos) + Vector((0, -40, -130))
        light.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_end = 2500
    cam.data.lens = 58
    return scene


def place(model, step):
    objects, updates = model
    i = min(len(STEPS) - 2, max(0, bisect_right(STEPS, step) - 1))
    t = (step - STEPS[i]) / (STEPS[i + 1] - STEPS[i])
    for obj, a, b in zip(objects, POSES[i]["transforms"], POSES[i + 1]["transforms"], strict=True):
        obj.location = Vector(a[:3]).lerp(Vector(b[:3]), t)
        obj.rotation_quaternion = Quaternion((a[6], *a[3:6])).slerp(Quaternion((b[6], *b[3:6])), t)

    for update in updates:
        update()


def camera(cam, yaw, pitch, y, z, span):
    a, b = radians(yaw), radians(pitch)
    direction = Vector((cos(a) * cos(b), sin(a) * cos(b), sin(b)))
    cam.location = Vector((0, y, z)) + direction * (span * cam.data.lens / cam.data.sensor_width)
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# Time (s), simulation step, camera azimuth/elevation, focus Y and Z,
# horizontal field width (mm), cutaway amount for hood and cam casing.
SHOTS = [
    (0.0, 246, -39, -36, -40, -120, 240, 0, 0),
    (1.0, 289, -32, -42, -38, -124, 229, 0, 0),
    (2.0, 341, -28, -52, -29, -135, 193, 0.16, 0),
    (2.9, 381, -26, -61, -13, -142, 127, 0.81, 0),
    (3.5, 419, -23, -68, -13, -142, 113, 0.82, 0.05),
    (4.2, 460, -21, -75, -37, -142, 126, 0.62, 0.72),
    (5.1, 488, -18, -73, -55, -142, 111, 0.36, 1),
    (5.8, 511, -14, -64, -58, -142, 111, 0.27, 1),
    (6.5, 534, -8, -60, -18, -142, 154, 0.22, 0.75),
    (6.85, 539, -3, -59, -11, -142, 143, 0.18, 0.65),
    (7.22, 550, 3, -58, -11, -142, 143, 0.12, 0.46),
    (7.95, 589, 14, -50, -27, -128, 193, 0, 0),
    (8.75, 679, 23, -26, -29, -122, 214, 0, 0),
    (9.35, 750, 26, 8, -32, -116, 244, 0, 0),
    (10.0, 835, 5, 25, -34, -115, 254, 0, 0),
]


def shot(t):
    # Cubic Hermite interpolation, with zero slope at local extrema.
    keys = np.array(SHOTS)
    times, values = keys[:, 0], keys[:, 1:]
    slopes = np.diff(values, axis=0) / np.diff(times)[:, None]
    tangents = np.zeros_like(values)
    tangents[0], tangents[-1] = slopes[0], slopes[-1]
    tangents[1:-1] = np.where(slopes[:-1] * slopes[1:] > 0, (slopes[:-1] + slopes[1:]) / 2, 0)
    i = min(len(times) - 2, bisect_right(times, t) - 1)
    dt = times[i + 1] - times[i]
    u = (t - times[i]) / dt
    blend = u * u * (3 - 2 * u)
    return (
        (1 - blend) * values[i]
        + blend * values[i + 1]
        + dt * u * (1 - u) * ((1 - u) * tangents[i] - u * tangents[i + 1])
    )


def draw(scene, model, t, path):
    step, yaw, pitch, y, z, span, hood, cut = shot(t)
    for name, fade in (("hood", hood), ("carrier", cut * 0.98), ("float", cut * 0.73)):
        bpy.data.materials[name].node_tree.nodes["Mix Shader"].inputs[0].default_value = fade
    place(model, step)
    camera(scene.camera, yaw, pitch, y, z, span)
    render(scene, path)


def main():
    scene = studio(1200, 36)
    model = mechanism()
    with tempfile.TemporaryDirectory(prefix="padlock-") as tmp:
        folder = Path(tmp)
        for i in range(FPS * DURATION):
            draw(scene, model, i / FPS, folder / f"{i:04}.png")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(folder / "%04d.png"),
                "-c:v",
                "libx264",
                "-crf",
                "21",
                "-force_key_frames",
                "2,4.2,6.55",
                "-preset",
                "slow",
                "-vf",
                "scale=1080:720:flags=lanczos",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-an",
                str(ROOT / "videos/padlock-highlight.mp4"),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(folder / "0000.png"),
                "-c:v",
                "libwebp",
                "-quality",
                "92",
                str(ROOT / "posters/padlock-highlight.webp"),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
