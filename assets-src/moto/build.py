"""Builds the raw GLB files of one bike with Blender: python build.py <bike folder> <out folder> [--fast]
finish.mjs then packs them into public/models. Run everything with ./build.sh <bike>"""
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path[:0] = [os.path.abspath(sys.argv[1]), os.path.dirname(os.path.abspath(__file__))]
import pictures
import textures
from kit import V, corner_normals, to_blender, unit
from model import AXLE_F, AXLE_R, PAINT, PIVOT, RAKE, STEER, build
from pictures import PAINT_BOX
from textures import BANDS

OUT = sys.argv[2]
FAST = '--fast' in sys.argv
TEX = os.path.join(OUT, 'tex')
IDENT = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
TILT = (V(1, 0, 0), V(0, math.cos(RAKE), -math.sin(RAKE)), V(0, math.sin(RAKE), math.cos(RAKE)))


def matrix(axes, origin):
    """Blender matrix of a node, from its axes and origin in the game's space.
    Blender's local Z becomes glTF's local Y, and Blender's local -Y becomes glTF's local Z."""
    x, y, z = (to_blender(a) for a in axes)
    m = Matrix((x, -z, y)).transposed().to_4x4()
    m.translation = Vector(to_blender(origin))
    return m


def material(name, base=None, color=(1, 1, 1), metal=0.0, rough=0.5, orm=None, normal=None, normal_scale=1.0, alpha=1.0, emit=None, emit_tex=None, double=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Alpha'].default_value = alpha

    def img(path, data):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.join(TEX, path), check_existing=True)
        n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        return n
    if base:
        mat['factor'] = list(color)  # the exporter drops a colour behind a picture: finish.mjs puts it back
        nt.links.new(img(base, False).outputs[0], b.inputs['Base Color'])
    if orm:
        s = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(img(orm, True).outputs[0], s.inputs[0])
        nt.links.new(s.outputs['Green'], b.inputs['Roughness'])
        nt.links.new(s.outputs['Blue'], b.inputs['Metallic'])
    if normal:
        n = nt.nodes.new('ShaderNodeNormalMap')
        n.inputs['Strength'].default_value = normal_scale
        nt.links.new(img(normal, True).outputs[0], n.inputs['Color'])
        nt.links.new(n.outputs[0], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = 1
    if emit_tex:
        nt.links.new(img(emit_tex, False).outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1
    if alpha < 1:
        mat.surface_render_method = 'BLENDED'
    mat.use_backface_culling = not double
    return mat


def materials(lod):
    s = '_lod' if lod else ''
    return {
        'paint': material('paint', base=f'paint_base{s}.jpg', color=PAINT, rough=getattr(pictures, 'PAINT_ROUGH', 0.27), metal=getattr(pictures, 'PAINT_METAL', 0.0)),
        'parts': material('parts', base=None if lod else 'parts_base.jpg', orm=f'parts_orm{s}.jpg', normal=None if lod else 'parts_normal.jpg', normal_scale=0.6),
        'seat': material('seat', base=f'seat_base{s}.jpg', rough=0.72, normal=None if lod else 'seat_normal.jpg'),
        'glass': material('glass', color=(0.045, 0.055, 0.06), rough=0.05, alpha=getattr(pictures, 'GLASS_ALPHA', 0.30), double=True),
        'mirror': material('mirror', color=(0.88, 0.90, 0.92), metal=1.0, rough=0.03),
        'headlight': material('headlight', color=(0.62, 0.65, 0.68), rough=0.08, emit=getattr(pictures, 'LAMP', (0.10, 0.105, 0.11))),
        'taillight': material('taillight', color=(0.42, 0.012, 0.010), rough=0.16, emit=(0.10, 0.002, 0.002)),
        'indicator_l': material('indicator_l', color=(0.75, 0.22, 0.02), rough=0.16),
        'indicator_r': material('indicator_r', color=(0.75, 0.22, 0.02), rough=0.16),
        'dash_screen': material('dash_screen', color=(0.01, 0.01, 0.012), rough=0.18, emit_tex=f'dash{s}.jpg'),
    }


def box_uv(p, normals, surf, seed):
    """Lays each side of a part into its band of the atlas (see textures.py)."""
    a, b, *_ = BANDS[surf]
    v1, v0 = 1 - (a + 3) / 1024, 1 - (b - 3) / 1024
    if surf in ('polish', 'gloss'):
        mid = (0.5, (v0 + v1) / 2)
        return [[mid] * len(f) for f in p.f]
    scale = 4.0  # one tile is 25 cm
    band = v1 - v0
    side = [int(np.argmax(np.abs(np.sum(n, axis=0)))) for n in normals]
    pick = {0: (2, 1), 1: (2, 0), 2: (0, 1)}
    out = []
    for f, s in zip(p.f, side):
        q = p.v[list(f)][:, pick[s]]
        # The band repeats up the part: each face goes into the repeat it starts in, pushed down if it would stick out.
        size = q[:, 1].max() - q[:, 1].min()
        k = min(scale, band / max(size, 1e-6) * 0.999)
        y0 = q[:, 1].min() * k
        base = min(y0 % band, band - size * k)
        out.append([((x - p.v[0][pick[s][0]]) * k + seed * 0.137 % 1, v0 + base + y * k - y0) for x, y in q])
    return out


def paint_uv(p):
    z0, z1, y0, y1 = PAINT_BOX
    # Outside the picture its plain edge goes on.
    c = lambda q: min(0.998, max(0.002, q))
    return [[(c((p.v[i][2] - z0) / (z1 - z0)), c((p.v[i][1] - y0) / (y1 - y0))) for i in f] for f in p.f]


def bake_ao(groups, rays=28, reach=0.22):
    """Soft shadow of the parts on each other, kept in the vertex colours. Wheels turn, so they only see themselves."""
    rng = np.random.default_rng(1)
    k = np.arange(rays) + 0.5
    r, t = np.sqrt(k / rays), k * math.pi * (3 - math.sqrt(5))
    local = np.stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - r * r)], 1)

    def tree(gs):
        vs, fs, n = [], [], 0
        for g in gs:
            for it in g:
                if it['mat'] == 'glass':
                    continue
                vs += [tuple(q) for q in it['part'].v]
                fs += [tuple(i + n for i in f) for f in it['part'].f]
                n += len(it['part'].v)
        return BVHTree.FromPolygons(vs, fs)
    wheels = ('wheel_front', 'wheel_rear')
    body = tree([g for n, g in groups.items() if n not in wheels])
    for node, g in groups.items():
        bvh = tree([g]) if node in wheels else body
        for it in g:
            p, cache, out = it['part'], {}, []
            for f, ns in zip(p.f, it['normals']):
                row = []
                for i, n in zip(f, ns):
                    key = (i, round(n[0], 1), round(n[1], 1), round(n[2], 1))
                    if key not in cache:
                        a = unit(np.cross(n, (0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0)))
                        b = np.cross(n, a)
                        o = Vector(p.v[i] + n * 0.0015)
                        s = 0.0
                        for d in local @ np.stack([a, b, n]):
                            h = bvh.ray_cast(o, Vector(d), reach)
                            if h[0] is not None:
                                s += 1 - (h[3] / reach) ** 0.7
                        cache[key] = 0.30 + 0.70 * (1 - s / rays)
                    row.append(cache[key])
                out.append(row)
            it['ao'] = out


def mesh_object(name, items, axes, origin, mat, parent):
    vs, fs, nn, uv, col, n = [], [], [], [], [], 0
    R = np.stack(axes)  # rows: the node's axes, so R @ (p - origin) is the local point
    for it in items:
        p = it['part']
        vs.append((p.v - origin) @ R.T)
        fs += [tuple(i + n for i in f) for f in p.f]
        n += len(p.v)
        for fi, f in enumerate(p.f):
            for ci, i in enumerate(f):
                nn.append(R @ it['normals'][fi][ci])
                uv.append(it['uvs'][fi][ci])
                t = it['tint'](p.v[i]) if callable(it['tint']) else it['tint']
                if it['mat'] != 'parts':
                    t = (1, 1, 1)
                a = it['ao'][fi][ci] if 'ao' in it else 1
                col.append((t[0] * a, t[1] * a, t[2] * a, 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in to_blender(np.concatenate(vs))], [], fs)
    me.uv_layers.new(name='uv').data.foreach_set('uv', np.array(uv, 'f').ravel())
    if mat.name.split('.')[0] in ('paint', 'parts', 'seat'):
        c = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER')
        c.data.foreach_set('color', np.array(col, 'f').ravel())
        me.color_attributes.active_color = c
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    me.normals_split_custom_set([tuple(q) for q in to_blender(np.array(nn))])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    return ob


LOD_BUDGET = 5600


def shrink(ratio):
    """Collapses edges of the distant model until it fits the budget; the wheels' outlines keep more."""
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) > 60]
    for o in obs:
        d = o.modifiers.new('d', 'DECIMATE')
        d.ratio = min(1, ratio * (1.25 if 'wheel' in o.name else 0.9))
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = me


def make(lod):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = build(lod)
    mats = materials(lod)
    groups = {}
    for k, it in enumerate(m.items):
        it['normals'] = corner_normals(it['part'])
        p = it['part']
        if it['mat'] == 'paint':
            it['uvs'] = paint_uv(p)
        elif it['uv']:
            it['uvs'] = [[it['uv'](p.v[i]) for i in f] for f in p.f]
            if it['surf'] == 'fins':  # given inside the band: 0..1 becomes the band's rows
                a, b, *_ = BANDS['fins']
                it['uvs'] = [[(u, 1 - (b - (b - a) * v) / 1024) for u, v in q] for q in it['uvs']]
        elif p.uv is not None:
            it['uvs'] = p.uv
        else:
            it['uvs'] = box_uv(p, it['normals'], it['surf'], k)
        groups.setdefault(it['node'], []).append(it)
    if not FAST:
        bake_ao(groups, 16 if lod else 28)

    lp = m.lever_pivot
    nodes = [  # name, parent, origin, axes
        ('bike', None, V(0, 0, 0), IDENT), ('frame', 'bike', V(0, 0, 0), IDENT), ('steer', 'frame', STEER, TILT),
        ('fork_lower', 'steer', AXLE_F, TILT), ('wheel_front', 'fork_lower', AXLE_F, TILT),
        ('swingarm', 'frame', PIVOT, IDENT), ('wheel_rear', 'swingarm', AXLE_R, IDENT),
        ('lever_clutch', 'steer', lp, TILT), ('lever_brake', 'steer', lp * V(-1, 1, 1), TILT)]
    nodes += [(n, p, o, ax) for n, (p, o, ax) in m.empties.items()]
    made, world = {}, {}
    for name, parent, o, ax in nodes:
        e = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(e)
        world[name] = matrix(ax, o)
        if parent:
            e.parent = made[parent]
            e.matrix_local = world[parent].inverted() @ world[name]
        made[name] = e
    where = {n: (ax, o) for n, _, o, ax in nodes}
    total, used = 0, set()
    for node, g in groups.items():
        for mt in dict.fromkeys(i['mat'] for i in g):
            items = [i for i in g if i['mat'] == mt]
            # The first mesh of a changeable material carries its plain name.
            name = f'{node}_{mt}' if mt in ('parts', 'seat') or mt in used else mt
            used.add(mt)
            ob = mesh_object(name, items, *where[node], mats[mt], made[node])
            t = sum(i['part'].tris() for i in items)
            total += t
            print(f'  {name:22s}{t:7d}')
    if lod and total > LOD_BUDGET:
        shrink(LOD_BUDGET / total)
    print('LOD' if lod else 'full', 'triangles', sum(len(o.data.loop_triangles) for o in bpy.data.objects if o.type == 'MESH' and not o.data.calc_loop_triangles()))
    path = os.path.join(OUT, 'lod.glb' if lod else 'full.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=False, export_animations=False,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='AUTO', export_extras=True)


# Three processes, two of them side by side, are faster: --only=pictures, --only=full, --only=lod
only = next((a[7:] for a in sys.argv if a.startswith('--only=')), None)
if only in (None, 'pictures'):
    textures.make(TEX, pictures)
if only in (None, 'full'):
    make(False)
if only in (None, 'lod'):
    make(True)
