"""Builds public/models/rider.glb and rider_lod.glb.   python build.py [--draft] [--full | --lod] [--touring]

1. volumes as distance fields -> dense meshes, cloth simulated (cached in .cache, one process per part)
2. low meshes: decimated, cut along the panel lines, unwrapped
3. normal, colour, roughness and occlusion baked, skeleton and weights added, exported
"""
import hashlib, os, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
# a process started from inside Blender inherits its script folders, which hide the real module
sys.path[:] = [HERE] + [p for p in sys.path if os.sep + 'scripts' + os.sep not in p]
import body, cruiser, bake, cloth, rig
from sdf import Grid, surface_nets, sstep, normals

# the outfit: cruiser is the rider of the game, touring stays for later bikes
GEAR = 'touring' if '--touring' in sys.argv else 'cruiser'
B = body if GEAR == 'touring' else cruiser
CACHE = os.path.join(HERE, '.cache')
OUT = os.path.join(HERE, '..', '..', 'public', 'models')
DRAFT = '--draft' in sys.argv
ONLY = next((a[2:] for a in sys.argv if a in ('--full', '--lod')), '')
T0 = time.time()
log = lambda *a: print(f'[{time.time() - T0:5.1f}s]', *a, flush=True)

# part: field, box, cell size
PARTS = {
    'jacket': (B.jacket_base, (-.75, .84, -.20), (.75, 1.60, .20), .0085),
    'trousers': (B.trousers_base, (-.23, .29, -.17), (.23, 1.08, .16), .0078),
    'boots': (B.boots_base, (.02, -.01, -.11), (.20, .39, .24), .0028),
    'buckles': (B.buckles, (.13, .10, -.05), (.20, .35, .05), .0013),
    'gloves': (B.gloves_base, (.61, 1.32, -.09), (.87, 1.50, .08), .0018),
    'helmet': (B.helmet_base, (-.16, 1.505, -.18), (.16, 1.85, .33), .0026),
    'helmet_lod': (B.helmet_solid, (-.16, 1.505, -.18), (.16, 1.85, .33), .0036),
    'visor': (B.visor_base, (-.15, 1.555, .0), (.15, 1.755, .24), .0024),
    'neck': (B.neck_base, (-.09, 1.47, -.09), (.09, 1.66, .10), .008),
}
for _p, (_lo, _hi) in getattr(B, 'BOXES', {}).items():
    PARTS[_p] = (PARTS[_p][0], _lo, _hi, PARTS[_p][3])
FULL, LOD = B.FULL, B.LOD
MIRRORED = ('boots', 'buckles', 'gloves')
ATLAS = dict(jacket=0, trousers=0, neck=0, boots=1, buckles=1, gloves=1, helmet=1)
DETAIL = dict(jacket=1.0, trousers=.88, neck=.3, boots=.95, buckles=.8, gloves=1.5, helmet=1.0)
MATS = ['jacket', 'textile', 'trim', 'leather', 'helmet', 'visor']


def subdivide(V, F, *more):
    import bpy
    res = []
    for P in (V, *more):
        me = bpy.data.meshes.new('t'); me.from_pydata(P.tolist(), [], F.tolist())
        o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        x = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', x)
        f = np.empty(len(e.loops), int); e.loops.foreach_get('vertex_index', f)
        res.append(x.reshape(-1, 3)); F2 = f.reshape(-1, 4)
        bpy.data.objects.remove(o)
    return F2, res


def dense(part):
    """Dense mesh of one part: x is the final place, q the place on the plain shape."""
    fn, lo, hi, h = PARTS[part]
    src = b''.join(open(os.path.join(HERE, f), 'rb').read() for f in ('sdf.py', 'cloth.py'))
    text = open(B.__file__).read()
    # only this part's section of body.py decides if it must be computed again
    sect = dict(jacket='jacket', trousers='trousers', boots='boots', buckles='boots', gloves='gloves', helmet='helmet', helmet_lod='helmet', visor='helmet', neck='helmet')[part]
    keep = [s for s in text.split('\n# --- ') if s.startswith(sect)]
    sig = hashlib.sha1(src + ''.join(keep).encode() + repr((GEAR, lo, hi, h)).encode() + open(__file__, 'rb').read().split(b'def dense')[1].split(b'\ndef ')[0]).hexdigest()[:12]
    path = os.path.join(CACHE, f'{GEAR}-{part}-{sig}.npz')
    if os.path.exists(path):
        return path
    V, F = surface_nets(Grid(fn, lo, hi, h))
    if part in ('jacket', 'trousers'):
        ax = np.zeros_like(V)
        if part == 'jacket':
            a = sstep(np.abs(V[:, 0]), .17, .24)
            ax[:, 0], ax[:, 1] = a * np.sign(V[:, 0]), 1 - a
            ax /= np.linalg.norm(ax, axis=1)[:, None]
            X = cloth.fold(V, F, Grid(fn, lo, hi, .006), B.jacket_extra(V), ax, B.jacket_pin(V), **B.FOLD['jacket'])
        else:
            ax[:, 1] = 1
            X = cloth.fold(V, F, Grid(fn, lo, hi, .006), B.trousers_extra(V), ax, B.trousers_pin(V), **B.FOLD['trousers'])
        F, (x, q) = subdivide(X, F, V)
        x = x + normals(x, F) * (B.jacket_raise if part == 'jacket' else B.trousers_raise)(q)[:, None]
    else:
        x = q = V
    os.makedirs(CACHE, exist_ok=True)
    np.savez(path, x=x, q=q, F=F)
    return path


def hidden(part, q, n):
    """Faces nobody can see; they are removed before the triangles are shared out."""
    if hasattr(B, 'hidden'):
        return B.hidden(part, q, n)
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    if part == 'jacket':
        return (x > .672) | ((n[:, 1] < -.6) & (y < .97) & (y < .90) & (x < .165)) | ((y > 1.52) & (n[:, 1] > .8) & (np.hypot(x, z) < .058))
    if part == 'trousers':
        return (y > 1.03) | (y < .335)
    if part == 'helmet':
        s = B.shell(q)
        return (s < -.0125) & (y > 1.585 - B.HY)
    if part == 'visor':
        return n[:, 2] * 1 + 0 * x < -.05
    if part == 'neck':
        return np.abs(n[:, 1]) > .8
    if part == 'boots':
        return (y > .362) & (n[:, 1] > .8) & (np.hypot(x - .103, z + .01) < .050)
    if part == 'gloves':
        return (x < .634) & (n[:, 0] * np.sign(q[:, 0]) < -.8) & (np.hypot(y - 1.42, z + .013) < .046)
    return np.zeros(len(q), bool)


def bl(P):
    """Game axes to Blender axes."""
    return np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)


def low_mesh(part, D, target, tol, full):
    import bpy
    keep = ~hidden(part, D.q[D.F].mean(1), normals_f(D.x, D.F))
    F = D.F[keep]
    used, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 4)
    me = bpy.data.meshes.new(part); me.from_pydata(D.x[used].tolist(), [], F.tolist())
    o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = target / (2 * len(F)); m.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    e.calc_loop_triangles()
    T = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    bpy.data.objects.remove(o)
    q = D.at(V, normals(V, T))[0]
    mat = np.full(len(T), dict(trousers=1, neck=1, boots=3, gloves=3, buckles=3, helmet=4, visor=5).get(part, 0))
    if part == 'jacket':
        locked = np.zeros(len(V), bool)
        for k in B.jacket_cuts(q[:1]) if full else B.LOD_CUTS:
            V, T, q, locked = bake.cut(V, T, q, lambda a, k=k: B.jacket_cuts(a)[k], D, 3e-4 if k[:4] in ('band', 'ring') else tol, locked)
        a = V[T]
        T = T[np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-9]
        mat = B.jacket_mat(q[T].mean(1))
        if not full:
            mat[mat == 2] = 0
    n = D.at(V, normals(V, T))[1]
    if part == 'visor':  # one even curve, for quiet reflections
        n = np.stack([V[:, 0] / .0161, (V[:, 1] - 1.686 + B.HY) / .040, (V[:, 2] + .02) / .040], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
    return dict(part=part, V=V, T=T, q=q, n=n, mat=mat)


def normals_f(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)


def grow(L, dirs, group):
    """Large, quiet charts: every face takes the direction it looks to, but listens to its neighbours."""
    T, V = L['T'], L['V']
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ar = np.linalg.norm(n, axis=1); n /= ar[:, None] + 1e-15
    dirs = np.array(dirs, float); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    e = np.sort(np.concatenate([T[:, [i, (i + 1) % 3]] for i in range(3)]), 1); f = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]
    m = np.all(e[1:] == e[:-1], axis=1); A, B_ = f[:-1][m], f[1:][m]
    same = group[A] == group[B_]; A, B_ = A[same], B_[same]
    own = n @ dirs.T; lab = own.argmax(1); k = len(dirs)
    for it in range(40):
        votes = np.zeros((len(T), k))
        np.add.at(votes, (A, lab[B_]), 1); np.add.at(votes, (B_, lab[A]), 1)
        lab = (own + (.35 + .02 * it) * votes).argmax(1)
    # pieces of a few faces join the neighbour they share most edges with
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for _ in range(6):
        s = lab[A] == lab[B_]
        c = connected_components(coo_matrix((np.ones(s.sum()), (A[s], B_[s])), shape=(len(T),) * 2), directed=False)[1]
        small = np.bincount(c)[c] < 14
        votes = np.zeros((len(T), k))
        for x, y in ((A, B_), (B_, A)):
            ok = small[x] & (c[x] != c[y]); np.add.at(votes, (x[ok], lab[y[ok]]), 1)
        tot = np.zeros((c.max() + 1, k)); np.add.at(tot, c, votes)
        go = small & (tot[c].sum(1) > 0); lab = np.where(go, tot[c].argmax(1), lab)
    return lab + group * k


def charts(L):
    """Pieces the skin is cut into, along the lines where real gear has its seams."""
    q = L['q'][L['T']].mean(1); X, y, z = q.T; x = np.abs(X)
    if L['part'] == 'jacket':
        arm = (x + .25 * (y - 1.42) > .205) & (y > 1.28)
        return np.where(arm, 2 + (X > 0) * 2 + (z < -.015), z < -.0)
    if L['part'] == 'trousers':
        return (X > 0) * 2 + (z < 0)
    if L['part'] == 'boots':
        V = L['V'][L['T']]; n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
        return np.where((n[:, 1] < -.5) & (y < .03), 2, x > .106)
    if L['part'] == 'helmet' and len(q) < 1000:
        return None
    if L['part'] == 'helmet':
        pk = B.peak(q) < .0012
        return grow(L, [(1, .1, .2), (-1, .1, .2), (0, .2, -1), (0, 1, .2), (0, -1, 0), (0, 0, 1)], np.where(pk, 1, np.where(B.shell(q) < -.006, 2, 0)))
    if L['part'] == 'gloves':
        return grow(L, [(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (.3, 0, 1), (.3, 0, -1)], (x < .70).astype(int))
    return None


def lost(uv, P):
    """Share of the surface that got (nearly) no room in the texture: now and then a method gives up on a piece."""
    A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    k = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / (A + 1e-15)
    return A[k < .1 * np.median(k)].sum() / A.sum()


def doubled(uv, size=700):
    """Share of the texture that is used twice."""
    n = np.zeros((size, size), int)
    for a, b, c in uv * size:
        den = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(den) < 1e-9:
            continue
        lo = np.maximum(np.minimum(np.minimum(a, b), c), 0).astype(int); hi = np.minimum(np.maximum(np.maximum(a, b), c), size - 1).astype(int)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1) + .5, np.arange(lo[1], hi[1] + 1) + .5)
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / den
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / den
        n[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] += (w1 > 1e-6) & (w2 > 1e-6) & (w1 + w2 < 1 - 1e-6)
    return (n > 1).sum() / max(1, (n > 0).sum())


def unwrap(Ls, quick):
    """One atlas: unwrap every part, equal scale times its share of detail, pack."""
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = []
    for L in Ls:
        me = bpy.data.meshes.new('u'); me.from_pydata(bl(L['V']).tolist(), [], L['T'].tolist()); me.uv_layers.new(name='uv')
        o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        lab = charts(L)
        if lab is not None:
            bm = bmesh.new(); bm.from_mesh(me)
            for e in bm.edges:
                f = e.link_faces
                e.seam = bool(len(f) != 2 or lab[f[0].index] != lab[f[1].index])
            bm.to_mesh(me); bm.free()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        # some shapes fold over themselves with one method and not with another: take the cleanest
        found = []
        for how in ('smart',) if lab is None else ('MINIMUM_STRETCH', 'ANGLE_BASED', 'CONFORMAL', 'smart'):
            if how == 'smart':
                bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=.004)
            else:
                bpy.ops.uv.unwrap(method=how, margin=.006)
            bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=False, margin=.006, shape_method='AABB')
            bpy.ops.object.mode_set(mode='OBJECT')
            uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2)
            found.append((doubled(uv) + lost(uv, L['V'][L['T']]), how, uv))
            bpy.ops.object.mode_set(mode='EDIT')
            if found[-1][0] < .004:
                break
        bpy.ops.object.mode_set(mode='OBJECT')
        over, how, uv = min(found, key=lambda f: f[0]); log(L['part'], how, f'faults {over:.4f}')
        P = L['V'][L['T']]
        A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum()
        a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        uv *= np.sqrt(A / np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()) * DETAIL[L['part']]
        me.uv_layers[0].data.foreach_set('uv', uv.ravel()); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=.004, margin_method='FRACTION', shape_method='AABB' if quick else 'CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    fill = 0
    for L, o in zip(Ls, obs):
        uv = np.empty(len(L['T']) * 6); o.data.uv_layers[0].data.foreach_get('uv', uv); L['uv'] = uv.reshape(-1, 3, 2)
        a, b = L['uv'][:, 1] - L['uv'][:, 0], L['uv'][:, 2] - L['uv'][:, 0]
        fill += np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2
        bpy.data.objects.remove(o)
    log('atlas', [L['part'] for L in Ls], f'fill {fill:.2f}')
    return [L['uv'] for L in Ls]


def occlusion(Ls, size):
    """Ambient occlusion of the whole rider in T-pose, by Cycles, one image per atlas."""
    import bpy
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12 if DRAFT else 48; sc.cycles.device = 'CPU'
    w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = .30
    ims, obs = [bpy.data.images.new(f'ao{i}', size, size, float_buffer=True) for i in (0, 1)], []
    for L in Ls:
        for m in ((1, -1) if L['part'] in MIRRORED else (1,)):
            me = bpy.data.meshes.new('a'); T = L['T'] if m == 1 else L['T'][:, ::-1]
            me.from_pydata(bl(L['V'] * [m, 1, 1]).tolist(), [], T.tolist()); me.shade_smooth()
            o = bpy.data.objects.new('a', me); sc.collection.objects.link(o)
            if m == 1 and 'uv' in L:
                me.uv_layers.new(name='uv').data.foreach_set('uv', L['uv'].ravel())
                mt = bpy.data.materials.new('a'); mt.use_nodes = True
                nd = mt.node_tree.nodes.new('ShaderNodeTexImage'); nd.image = ims[ATLAS[L['part']]]; mt.node_tree.nodes.active = nd
                me.materials.append(mt)
            obs.append((o, m == 1 and 'uv' in L))
    bpy.ops.object.select_all(action='DESELECT')
    for o, s in obs:
        o.select_set(s)
    bpy.context.view_layer.objects.active = [o for o, s in obs if s][0]
    bpy.ops.object.bake(type='AO', margin=4, use_clear=True)
    out = []
    for im in ims:
        a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); out.append(a.reshape(size, size, 4)[..., 0])
    for o, _ in obs:
        bpy.data.objects.remove(o)
    return out


def textures(Ls, D, ao, size, name):
    """Colour, normal and occlusion/roughness/metal for one atlas."""
    from PIL import Image
    final, size = size, size * (1 if DRAFT else 2)
    ao = np.kron(ao, np.ones((size // final,) * 2))
    uv = np.concatenate([L['uv'] for L in Ls])
    tri, bar = bake.raster(uv, size)
    mask = tri >= 0
    col, orm, nor = np.ones((size, size, 3)), np.ones((size, size, 3)), np.zeros((size, size, 3)) + [.5, .5, 1]
    base = 0
    for L in Ls:
        n = len(L['T']); m = (tri >= base) & (tri < base + n)
        t, b = tri[m] - base, bar[m][..., None]
        P, N = L['V'][L['T'][t]], L['n'][L['T'][t]]
        p = (P * b).sum(1)
        N = (N * b).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        q, ns, cav, _ = D[L['part']].at(p, N)
        for nm, a in dict(p=p, N=N, q=q, ns=ns, cav=cav, ao=ao[m]).items():
            if not np.isfinite(a).all(): log('NaN', L['part'], nm, (~np.isfinite(a)).sum())
        part = L['part']
        if part == 'neck':
            c = np.repeat(B.c3('1f1e1d')[None], len(q), 0); r = np.full(len(q), .95); me = r * 0
        else:
            hf, cf = getattr(B, part + '_h'), getattr(B, part + '_col')
            # slope of the fine relief along two directions on the surface
            a = np.where(np.abs(ns[:, 1:2]) < .8, [[0., 1, 0]], [[1., 0, 0]])
            t1 = np.cross(a, ns); t1 /= np.linalg.norm(t1, axis=1, keepdims=True); t2 = np.cross(ns, t1)
            e = .0007 * 1024 / final; h0 = hf(q)
            g1, g2 = (hf(q + e * t1) - hf(q - e * t1)) / (2 * e), (hf(q + e * t2) - hf(q - e * t2)) / (2 * e)
            lim = 1.1 / np.maximum(1.1, np.hypot(g1, g2)); g1, g2 = g1 * lim, g2 * lim
            ns = ns - g1[:, None] * t1 - g2[:, None] * t2; ns /= np.linalg.norm(ns, axis=1, keepdims=True)
            c, r, me = cf(q, L['mat'][t]) if part == 'jacket' else cf(q)
            near = np.clip(-(h0 + .0002) / .0018, 0, 1)
            c = c * (1 - .45 * near)[:, None]
        v = np.clip(cav / .006, -1, 1)
        if hasattr(B, 'wear'):
            c = B.wear(part, v, c)
        c = c * (1 - .38 * np.clip(v, 0, 1) + .14 * np.clip(-v, 0, 1))[:, None]
        o = np.clip(ao[m], 0, 1) * (1 - .35 * np.clip(v, 0, 1))
        c = c * (.62 + .38 * o)[:, None]
        col[m], orm[m] = np.clip(c, 0, 1), np.stack([o, np.clip(r, .05, 1), me], 1)
        nor[m] = bake.to_tangent(ns, N, P, L['uv'][t]) * .5 + .5
        base += n
    paths = []
    for k, im in (('color', col), ('orm', orm), ('normal', nor)):
        im = bake.spread(im, mask)
        im = im.reshape(final, size // final, final, size // final, 3).mean((1, 3))[::-1]  # two by two, for clean edges
        f = os.path.join(CACHE, f'{name}_{k}.jpg')
        Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(f, quality=dict(color=88, orm=80, normal=90)[k], subsampling=0 if k == 'normal' else 2)
        paths.append(f)
    return paths


def material(name, tex, factor=None, rough=.5, metal=0., normal=1.0):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; lin = lambda c: [*(np.where(np.array(c) < .04045, np.array(c) / 12.92, ((np.array(c) + .055) / 1.055) ** 2.4)), 1]
    m.use_backface_culling = True
    if not tex:
        b.inputs['Base Color'].default_value = lin(factor); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        return m
    im = []
    for f, cs in zip(tex, ('sRGB', 'Non-Color', 'Non-Color')):
        i = bpy.data.images.load(f, check_existing=True); i.colorspace_settings.name = cs
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; im.append(n)
    if factor is None:
        nt.links.new(im[0].outputs[0], b.inputs['Base Color'])
    else:
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
        nt.links.new(im[0].outputs[0], x.inputs[6]); x.inputs[7].default_value = lin(factor); nt.links.new(x.outputs[2], b.inputs['Base Color'])
    s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im[1].outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    g = bpy.data.node_groups.get('glTF Material Output')
    if not g:
        g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); g.nodes.new('NodeGroupInput')
    o = nt.nodes.new('ShaderNodeGroup'); o.node_tree = g; nt.links.new(s.outputs[0], o.inputs[0])
    n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = normal
    nt.links.new(im[2].outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    return m


def assemble(Ls, tex, path):
    import bpy
    from mathutils import Vector
    for c in (bpy.data.objects, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.meshes):
        for o in list(c):
            c.remove(o)
    sc = bpy.context.scene
    V, T, N, UV, M, W = [], [], [], [], [], []
    base = 0
    for L in Ls:
        for s in ((1, -1) if L['part'] in MIRRORED else (1,)):
            k = [s, 1, 1]; t = L['T'] if s == 1 else L['T'][:, ::-1]
            uv = L.get('uv', np.zeros((len(t), 3, 2))); uv = uv if s == 1 else uv[:, ::-1]
            V.append(L['V'] * k); N.append(L['n'] * k); T.append(t + base); UV.append(uv); M.append(L['mat'])
            W.append(rig.weights(L['q'] * k, 'boots' if L['part'] == 'buckles' else L['part'])); base += len(L['V'])
    V, T, N, UV, M, W = map(np.concatenate, (V, T, N, UV, M, W))
    me = bpy.data.meshes.new('rider'); me.from_pydata(bl(V).tolist(), [], T.tolist())
    me.uv_layers.new(name='uv').data.foreach_set('uv', UV.ravel())
    mats = [material('jacket', tex[0], B.JACKET), material('textile', tex[0]), material('trim', None, B.TRIM, .32, .25),
            material('leather', tex[1]), material('helmet', tex[1]), material('visor', None, B.c3('0d1014'), .06, 0)]
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', M); me.shade_smooth()
    me.normals_split_custom_set_from_vertices(bl(N).tolist())
    ob = bpy.data.objects.new('rider', me); sc.collection.objects.link(ob)
    ar = bpy.data.armatures.new('skeleton'); ao = bpy.data.objects.new('skeleton', ar); sc.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    c = lambda p: Vector((p[0], -p[2], p[1]))
    for n, (par, h, t, zd) in rig.BONES.items():
        e = ar.edit_bones.new(n); e.head, e.tail = c(h), c(t); e.align_roll(c(zd)); e.parent = ar.edit_bones[par] if par else None
    bpy.ops.object.mode_set(mode='OBJECT')
    for i, n in enumerate(rig.NAMES):
        g = ob.vertex_groups.new(name=n)
        for j in np.nonzero(W[:, i])[0]:
            g.add([int(j)], float(W[j, i]), 'REPLACE')
    ob.parent = ao; ob.modifiers.new('a', 'ARMATURE').object = ao
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_animations=False, export_skins=True, export_all_influences=False,
                              export_influence_nb=4, export_normals=True, export_tangents=False, export_image_format='AUTO', export_def_bones=False, export_extras=False)
    log(os.path.basename(path), len(T), 'triangles', os.path.getsize(path) // 1024, 'KB')


def level(files, which):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    full = which == 'full'
    budget, size, path = (FULL, 1024, 'rider.glb') if full else (LOD, 512, 'rider_lod.glb')
    D = {}
    files = dict(files); solid = files.pop('helmet_lod')
    if not full:
        files['helmet'] = solid
    for p, f in files.items():
        d = np.load(f); D[p] = bake.Dense(d['x'], d['q'], d['F'])
    log('dense', {p: len(d.x) for p, d in D.items()})
    Ls = [low_mesh(p, D[p], t, .0028 if full else .012, full) for p, t in budget.items()]
    log('low', {L['part']: len(L['T']) for L in Ls})
    groups = [[L for L in Ls if ATLAS.get(L['part']) == i] for i in (0, 1)]
    with ProcessPoolExecutor(2, mp_context=mp.get_context('spawn')) as ex:
        for g, uvs in zip(groups, ex.map(unwrap, groups, [DRAFT or not full] * 2)):
            for L, uv in zip(g, uvs):
                L['uv'] = uv
    ao = occlusion(Ls, size); log('occlusion')
    with ThreadPoolExecutor(2) as ex:
        tex = list(ex.map(lambda i: textures(groups[i], D, ao[i], size, f'{which}{i}'), (0, 1)))
    log('textures')
    assemble(Ls, tex, os.path.join(OUT, path))


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    order = ['jacket', 'trousers', 'helmet', 'helmet_lod', 'gloves', 'boots', 'visor', 'buckles', 'neck']
    with ProcessPoolExecutor(4, mp_context=mp.get_context('spawn')) as ex:
        files = dict(zip(order, ex.map(dense, order)))
    # the two levels of detail do not depend on each other
    with ProcessPoolExecutor(2, mp_context=mp.get_context('spawn')) as ex:
        jobs = [ex.submit(level, files, k) for k in ('full', 'lod') if not ONLY or k == ONLY]
        for j in jobs:
            j.result()
