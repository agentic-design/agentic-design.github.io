"""Presentation geometry for Ethernet replays; no change to simulation or contact poses.
Smooth jackets follow all seven recorded cable segments. Additional slack beyond the
last recorded segment is a visual extension, not a cable-dynamics result.
"""
import re
import bpy
import numpy as np
from mathutils import Matrix


def setup_ethernet_finish(scene, job, data, objects, mats, rgb):
    def material(name, color, roughness, metallic=0, transmission=0):
        mat = bpy.data.materials.new(name); mat.use_nodes = True
        bs = mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*rgb(color), 1)
        bs.inputs['Roughness'].default_value = roughness
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Transmission Weight'].default_value = transmission
        bs.inputs['IOR'].default_value = 1.49
        return mat

    shell = material('RJ45 polycarbonate', '#d1dce0', .18, transmission=.35)
    socket = material('Socket nickel', '#c2c9ce', .29, .8)
    panel = material('Fixture powder coat', '#35434e', .47, .25)
    gold = material('Contact gold', '#d2a950', .24, .8)
    jacket = material('Target cable blue PVC', '#287cb0', .47)
    neutral = material('Neighbour cable grey PVC', '#65727a', .55)
    rubber = material('Strain relief', '#45535e', .59)
    surface = material('Lab worktop', '#bfc7cc', .7)
    groups = {}; attached = []
    for i, (desc, obj) in enumerate(zip(job['objects'], objects)):
        name = desc['name']
        if name.startswith('table'): obj.data.materials[0] = surface
        if name == 'port_fixture_support': obj.data.materials[0] = panel
        if name.startswith('rj45_'):
            obj.data.materials[0] = shell if ('core_' in name or 'edge' in name or 'tab_' in name) else socket
            if 'contact_pad' in name: obj.data.materials[0] = gold
            match = re.match(r'rj45_(plug|nb\d)_cable(\d)_', name)
            if match:
                group, index = match.groups(); groups.setdefault(group, {})[int(index)] = (i, desc['geom'])
                obj.hide_render = True
            elif 'core_' in name or 'face_' in name or 'wall' in name or name == 'port_fixture_support':
                bevel = obj.modifiers.new('Manufactured edge radius', 'BEVEL'); bevel.width = .00015; bevel.segments = 3
        if name == 'port_fixture_support':
            bevel = obj.modifiers.new('Fixture edge radius', 'BEVEL'); bevel.width = .0007; bevel.segments = 3

    def polyline(name, count, radius, mat):
        curve = bpy.data.curves.new(name, 'CURVE'); curve.dimensions = '3D'
        curve.bevel_depth = radius; curve.bevel_resolution = 4; curve.resolution_u = 1
        sp = curve.splines.new('POLY'); sp.points.add(count - 1)
        obj = bpy.data.objects.new(name, curve); scene.collection.objects.link(obj)
        curve.materials.append(mat)
        return sp

    # Catmull-Rom interpolation removes capsule seams while retaining the saved centers.
    def smooth(points, steps=6):
        p = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
        t = np.linspace(0, 1, steps, endpoint=False)[:, None]
        result = []
        for n in range(1, len(p) - 2):
            a, b, c, d = p[n-1:n+3]
            result.append(.5 * ((2*b) + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t*t*t))
        return np.vstack([*result, points[-1:]])

    cables = []
    for group, pieces in groups.items():
        assert sorted(pieces) == list(range(7)), group
        gids = [pieces[n][1] for n in range(7)]
        first_i = pieces[0][0]; last_i = pieces[6][0]
        # Capsule geometry has a round cap; centerline endpoint is radius inside its bounds.
        half_first = float(data[f'v{first_i}'][:, 2].max()) - .003
        half_last = float(data[f'v{last_i}'][:, 2].max()) - .003
        initial = data['geom_poses'][0, gids]
        end0 = initial[-1, :3, 3] - half_last * initial[-1, :3, 2]
        slot = 2 if group == 'plug' else int(group[-1])
        endpoint = end0 + np.array([.16 + .008 * abs(slot-2), .017 * (slot-2), 0])
        endpoint[2] = .7533
        sp = polyline(group + ' continuous cable jacket', 49 + 48 + 24, .003, jacket if group == 'plug' else neutral)
        cables.append((gids, half_first, half_last, endpoint, sp, slot))
        # Shallow ribs remain within the existing 6 mm cable envelope.
        for rib in range(5):
            curve = bpy.data.curves.new(group + ' relief rib', 'CURVE'); curve.dimensions = '3D'
            curve.bevel_depth = .00016; curve.bevel_resolution = 2
            ring = curve.splines.new('POLY'); ring.points.add(31); ring.use_cyclic_u = True
            angle = np.linspace(0, 2*np.pi, 32, endpoint=False)
            ring.points.foreach_set('co', np.c_[.00285*np.cos(angle), .00285*np.sin(angle), np.full(32, half_first-.001-rib*.0012), np.ones(32)].astype(np.float32).ravel())
            ob = bpy.data.objects.new(group + ' relief rib', curve); scene.collection.objects.link(ob); curve.materials.append(rubber if group != 'plug' else jacket)
            attached.append((ob, gids[0]))

    # Eight contact strips on each original connector, bound to its saved core pose.
    for i, desc in enumerate(job['objects']):
        if not re.match(r'rj45_(plug|nb\d)_core_w_', desc['name']): continue
        for pin in range(8):
            bpy.ops.mesh.primitive_cube_add(size=1)
            ob = bpy.context.object; ob.name = desc['name'] + f' contact {pin+1}'
            ob.scale = (.0045, .00048, .00010); ob.location = (.007, (pin-3.5)*.00102, -.00285)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            local = ob.matrix_world.copy(); ob.data.materials.append(gold)
            attached.append((ob, desc['geom'], local))

    def update(k):
        poses = data['geom_poses'][k]
        for item in attached:
            obj, gid, *local = item
            obj.matrix_world = Matrix(poses[gid].tolist()) @ (local[0] if local else Matrix.Identity(4))
        for gids, half_first, half_last, endpoint, sp, slot in cables:
            p = poses[gids]
            start = p[0, :3, 3] + half_first*p[0, :3, 2]
            end = p[-1, :3, 3] - half_last*p[-1, :3, 2]
            near = smooth(np.vstack([start, p[:, :3, 3], end]))
            tangent = -p[-1, :3, 2]
            # A C1-continuous trailing curve relaxes from the recorded cable tip to
            # a tabletop run. Its resting point is fixed, never attached to the gripper.
            rest = endpoint.copy(); rest[0] -= .045
            a = end; b = a + .035*tangent; c = rest - np.array([.045, .008*(slot-2), 0]); d = rest
            t = np.linspace(0, 1, 49)[1:, None]
            tail = (1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
            tail[:, 2] = np.maximum(tail[:, 2], .7533)
            t = np.linspace(0, 1, 25)[1:, None]
            flat = rest + t*(endpoint-rest)
            points = np.vstack([near, tail, flat])
            assert len(points) == len(sp.points)
            sp.points.foreach_set('co', np.c_[points, np.ones(len(points))].astype(np.float32).ravel())
    return update
