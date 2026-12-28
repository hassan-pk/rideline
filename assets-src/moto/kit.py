"""Small modelling kit on top of Blender: every function returns a Part.

All numbers are in the game's space (metres, X = rider's left, Y up, Z forward), because that is
what docs/CONTRACT.md uses. Only `to_blender` knows about Blender's own axes.
"""
import math
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def to_blender(p):
    """Game (x, y, z) to Blender (x, -z, y); the glTF exporter turns it back."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


class Part:
    def __init__(self, verts, faces, uv=None, sharp=35.0):
        self.v = np.asarray(verts, float).reshape(-1, 3)
        self.f = [tuple(int(i) for i in f) for f in faces]
        self.uv = uv  # one list of (u, v) per face, or None: projected later from the surface kind
        self.sharp = sharp

    def flipped(self):
        """The same part on the other side of the bike."""
        uv = [list(reversed(q)) for q in self.uv] if self.uv is not None else None
        return Part(self.v * V(-1, 1, 1), [tuple(reversed(f)) for f in self.f], uv, self.sharp)

    def inside_out(self):
        uv = [list(reversed(q)) for q in self.uv] if self.uv is not None else None
        return Part(self.v, [tuple(reversed(f)) for f in self.f], uv, self.sharp)

    def moved(self, d):
        return Part(self.v + np.asarray(d, float), self.f, self.uv, self.sharp)

    def turned(self, centre, axis, angle):
        return Part(rot(self.v - centre, axis, angle) + centre, self.f, self.uv, self.sharp)

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def merge(*parts):
    vs, fs, uvs, n = [], [], [], 0
    keep_uv = all(p.uv is not None for p in parts)
    for p in parts:
        vs.append(p.v)
        fs += [tuple(i + n for i in f) for f in p.f]
        if keep_uv:
            uvs += p.uv
        n += len(p.v)
    return Part(np.concatenate(vs), fs, uvs if keep_uv else None, parts[0].sharp)


def rot(p, axis, angle):
    """Rodrigues, angle in radians."""
    k = unit(axis)
    p = np.asarray(p, float)
    c, s = math.cos(angle), math.sin(angle)
    return p * c + np.cross(k, p) * s + np.outer(p @ k, k).reshape(p.shape) * (1 - c)


def basis(axis, hint=(0, 1, 0)):
    """Two directions square to `axis`; the first is as close to `hint` as possible."""
    a = unit(axis)
    h = np.asarray(hint, float)
    if abs(a @ unit(h)) > 0.98:
        h = V(0, 0, 1) if abs(a[2]) < 0.9 else V(1, 0, 0)
    u = unit(h - a * (h @ a))
    return u, np.cross(a, u)


# ---------- curves ----------

def _cubic(t, y, tq):
    """Natural cubic spline through (t, y) at tq; y may have several columns."""
    n = len(t)
    if n == 2:
        w = ((tq - t[0]) / (t[1] - t[0]))[:, None]
        return y[0] * (1 - w) + y[1] * w
    h = np.diff(t)
    A = np.zeros((n, n))
    b = np.zeros((n, y.shape[1]))
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b)
    k = np.clip(np.searchsorted(t, tq, side='right') - 1, 0, n - 2)
    d = (tq - t[k])[:, None]
    e = (t[k + 1] - tq)[:, None]
    hk = h[k][:, None]
    return (m[k] * e ** 3 + m[k + 1] * d ** 3) / (6 * hk) + (y[k] / hk - m[k] * hk / 6) * e + (y[k + 1] / hk - m[k + 1] * hk / 6) * d


def curve(pts, n, chord=True):
    """n points on a smooth curve through pts."""
    p = np.asarray(pts, float)
    if chord:
        t = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-6) ** 0.75)])
    else:
        t = np.arange(len(p), dtype=float)
    return _cubic(t, p, np.linspace(t[0], t[-1], n))


def surface(grid, nu, nv, crease=None):
    """Smooth surface through a grid of points [row][col]; gives an array [nu][nv][3]."""
    g = np.asarray(grid, float)
    if crease:
        # A sharp character line along one control row: two smooth pieces that meet there.
        d = np.linalg.norm(np.diff(g, axis=0), axis=2).mean(axis=1)
        k = min(max(2, int(round(nu * d[:crease].sum() / d.sum()))), nu - 2)
        return np.concatenate([surface(g[:crease + 1], k + 1, nv)[:-1], surface(g[crease:], nu - k, nv)])
    # Mean chord lengths as the parameter: uneven control rows then make no waves.
    def par(a):
        d = np.linalg.norm(np.diff(a, axis=0), axis=2).mean(axis=1)
        return np.concatenate([[0], np.cumsum(np.maximum(d, 1e-6) ** 0.75)])
    tu, tv = par(g), par(g.transpose(1, 0, 2))
    a = _cubic(tu, g.reshape(len(g), -1), np.linspace(0, tu[-1], nu)).reshape(nu, g.shape[1], 3)
    a = a.transpose(1, 0, 2)
    b = _cubic(tv, a.reshape(len(a), -1), np.linspace(0, tv[-1], nv)).reshape(nv, nu, 3)
    return b.transpose(1, 0, 2)


def grid_normals(g):
    du = np.gradient(g, axis=0)
    dv = np.gradient(g, axis=1)
    n = np.cross(du, dv)
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)


# ---------- solids ----------

def _grid_faces(nu, nv, off=0, close_v=False):
    f = []
    for i in range(nu - 1):
        for j in range(nv if close_v else nv - 1):
            k = (j + 1) % nv
            f.append((off + i * nv + j, off + (i + 1) * nv + j, off + (i + 1) * nv + k, off + i * nv + k))
    return f


def panel(grid, nu=12, nv=10, thick=0.004, roll=0.010, back=False, towards=None, sharp=50, raw=False, crease=None):
    """A body panel: a smooth surface whose edges roll inwards, so that it catches a line of light and
    does not look like paper. `towards` is a direction the outside must face."""
    g = np.asarray(grid, float) if raw else surface(grid, nu, nv, crease)
    nu, nv = g.shape[:2]
    n = grid_normals(g)
    if towards is not None and (n.reshape(-1, 3) @ np.asarray(towards, float)).mean() < 0:
        g = g[::-1]
        n = grid_normals(g)
    verts = [g.reshape(-1, 3)]
    faces = _grid_faces(nu, nv)
    if thick:
        ring = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + \
               [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)]
        m = len(ring)
        prev = [i * nv + j for i, j in ring]
        # Direction out of the panel, in its own plane, at each edge point.
        outs = []
        for i, j in ring:
            o = V(0, 0, 0)
            if i == 0: o += unit(g[0, j] - g[1, j])
            if i == nu - 1: o += unit(g[-1, j] - g[-2, j])
            if j == 0: o += unit(g[i, 0] - g[i, 1])
            if j == nv - 1: o += unit(g[i, -1] - g[i, -2])
            outs.append(unit(o))
        base = nu * nv
        steps = [(thick * 0.45, thick * 0.5), (thick * 0.3, roll)]
        for a, b in steps:
            verts.append(np.array([g[i, j] + o * a - n[i, j] * b for (i, j), o in zip(ring, outs)]))
            cur = list(range(base, base + m))
            for k in range(m):
                l = (k + 1) % m
                faces.append((prev[l], prev[k], cur[k], cur[l]))
            prev, base = cur, base + m
        if back:
            off = base
            # The inside is seldom seen: half the points are enough.
            a, b = sorted({*range(0, nu, 2), nu - 1}), sorted({*range(0, nv, 2), nv - 1})
            verts.append((g - n * roll * 0.8)[np.ix_(a, b)].reshape(-1, 3))
            faces += [tuple(reversed(f)) for f in _grid_faces(len(a), len(b), off)]
    return Part(np.concatenate(verts), faces, None, sharp)


def loft(rings, caps=True, sharp=40):
    """Skin over closed rings of the same number of points."""
    r = np.asarray(rings, float)
    n, m = r.shape[:2]
    f = _grid_faces(n, m, 0, True)
    if caps:
        f.append(tuple(range(m)))
        f.append(tuple((n - 1) * m + i for i in reversed(range(m))))
    p = Part(r.reshape(-1, 3), f, None, sharp)
    return p if volume(p) > 0 else p.inside_out()


def volume(p):
    s = 0
    for f in p.f:
        a = p.v[f[0]]
        for i in range(1, len(f) - 1):
            s += a @ np.cross(p.v[f[i]], p.v[f[i + 1]])
    return s


def tube(path, r, seg=10, n=None, caps=True, flat=1.0, hint=(0, 1, 0), sharp=40, chord=True):
    """A round (or flattened) bar along a smooth path. r: one number, or one per path point."""
    sharp = max(sharp, min(80, 360 / seg + 8))  # few sides must still read as round
    p = np.asarray(path, float)
    rr = np.full(len(p), r, float) if np.isscalar(r) else np.asarray(r, float)
    if n:
        q = np.concatenate([p, rr[:, None]], 1)
        if chord:
            t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** 0.75)])
        else:
            t = np.arange(len(p), dtype=float)
        q = _cubic(t, q, np.linspace(0, t[-1], n))
        p, rr = q[:, :3], q[:, 3]
    tan = np.gradient(p, axis=0)
    u, w = basis(tan[0], hint)
    rings = []
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(len(p)):
        t = unit(tan[i])
        u = unit(u - t * (u @ t))
        w = np.cross(t, u)
        a = np.arange(seg) * 2 * math.pi / seg
        rings.append(p[i] + rr[i] * (np.outer(np.cos(a), u) * flat + np.outer(np.sin(a), w)))
    part = loft(rings, caps, sharp)
    part.length = L[-1]
    return part


def lathe(centre, axis, profile, seg=24, hint=(0, 1, 0), start=0.0, arc=None, sharp=35, wobble=None):
    """Turned part. profile: (distance along the axis, radius) from one end to the other."""
    a = unit(axis)
    u, w = basis(a, hint)
    c = np.asarray(centre, float)
    full = arc is None
    n = seg if full else seg + 1
    ang = start + np.arange(n) * ((2 * math.pi if full else arc) / seg)
    verts, faces, idx = [], [], []
    for d, r in profile:
        if r < 1e-6:
            idx.append([len(verts)] * n)
            verts.append(c + a * d)
        else:
            idx.append(list(range(len(verts), len(verts) + n)))
            for k, t in enumerate(ang):
                rr = r * (wobble(t) if wobble else 1)
                verts.append(c + a * d + (u * math.cos(t) + w * math.sin(t)) * rr)
    for i in range(len(profile) - 1):
        for k in range(seg):
            l = (k + 1) % n if full else k + 1
            q = [idx[i][k], idx[i + 1][k], idx[i + 1][l], idx[i][l]]
            q = [x for m, x in enumerate(q) if x != q[m - 1]]
            if len(q) > 2:
                faces.append(tuple(q))
    p = Part(verts, faces, None, sharp)
    # Seen from its own middle, so that open bowls and shells come out right too.
    mid = c + a * (profile[0][0] + profile[-1][0]) / 2
    if full and volume(p.moved(-mid)) < 0:
        p = p.inside_out()
    return p


def rod(a, b, r, seg=12, bevel=0.0, r2=None):
    """Straight cylinder between two points with small chamfers."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    r2 = r if r2 is None else r2
    if bevel:
        prof = [(0, 0), (0, r - bevel), (bevel, r), (L - bevel, r2), (L, r2 - bevel), (L, 0)]
    else:
        prof = [(0, 0), (0, r), (L, r2), (L, 0)]
    return lathe(a, b - a, prof, seg)


def _from_bm(bm, frame, sharp):
    o, ax, ay, az = frame
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    v = np.array([o + ax * q.co.x + ay * q.co.y + az * q.co.z for q in bm.verts])
    f = [tuple(q.index for q in face.verts) for face in bm.faces]
    bm.free()
    p = Part(v, f, None, sharp)
    return p if volume(p) > 0 else p.inside_out()


def rbox(centre, size, bevel=0.004, segs=2, up=(0, 1, 0), fwd=(0, 0, 1), taper=None):
    """Bevelled block. size = (across, up, along). taper: scale (x, z) of the upper face."""
    az = unit(fwd)
    ay = unit(np.asarray(up, float) - az * (np.asarray(up, float) @ az))
    ax = np.cross(ay, az)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for q in bm.verts:
        tx, tz = taper if taper and q.co.y > 0 else (1, 1)
        q.co = Vector((q.co.x * size[0] * tx, q.co.y * size[1], q.co.z * size[2] * tz))
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    return _from_bm(bm, (np.asarray(centre, float), ax, ay, az), 60)


def round_poly(pts, r, n=3):
    """Round the corners of a 2D outline. r: one number or one per corner."""
    out = []
    m = len(pts)
    p = [np.asarray(q, float)[:2] for q in pts]
    for i in range(m):
        ri = r if np.isscalar(r) else r[i]
        a, b, c = p[i - 1], p[i], p[(i + 1) % m]
        if ri <= 0:
            out.append(b)
            continue
        da, dc = unit(a - b), unit(c - b)
        ri = min(ri, np.linalg.norm(a - b) * 0.48, np.linalg.norm(c - b) * 0.48)
        s, e = b + da * ri, b + dc * ri
        for k in range(n + 1):
            t = k / n
            out.append(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t)
    return np.array(out)


def plate(outline, origin, ax, ay, thick, bevel=0.002, segs=1, sharp=38, centred=True):
    """A flat piece cut from sheet or cast: a 2D outline in the plane (ax, ay), given a thickness."""
    ax, ay = unit(ax), unit(ay)
    az = np.cross(ax, ay)
    bm = bmesh.new()
    vs = [bm.verts.new((q[0], q[1], -thick / 2 if centred else 0)) for q in outline]
    face = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
    for q in top:
        q.co.z += thick
    if bevel:
        edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-7]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return _from_bm(bm, (np.asarray(origin, float), ax, ay, az), sharp)


def holed(outline, holes, origin, ax, ay, thick, hole_walls=True, sharp=30):
    """Flat piece with holes (brake discs, sprockets, rack)."""
    ax, ay = unit(ax), unit(ay)
    az = np.cross(ax, ay)
    loops = [np.asarray(outline)[:, :2]] + [np.asarray(h)[:, :2] for h in holes]
    pts, edges = [], []
    for l in loops:
        o = len(pts)
        pts += [Vector(q) for q in l]
        edges += [(o + i, o + (i + 1) % len(l)) for i in range(len(l))]
    cv, _, cf, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-7)

    def inside(q, poly):
        c = False
        for i in range(len(poly)):
            a, b = poly[i - 1], poly[i]
            if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]:
                c = not c
        return c
    tri = []
    for f in cf:
        m = sum((np.array(cv[i][:]) for i in f), np.zeros(2)) / len(f)
        if inside(m, loops[0]) and not any(inside(m, h) for h in loops[1:]):
            tri.append(tuple(f))
    n = len(cv)
    o = np.asarray(origin, float)
    flat = np.array([o + ax * q[0] + ay * q[1] for q in cv])
    verts = np.concatenate([flat + az * thick / 2, flat - az * thick / 2])
    faces = []
    for f in tri:
        a, b, c = (np.array(cv[i][:]) for i in f[:3])
        if np.cross(np.append(b - a, 0), np.append(c - a, 0))[2] < 0:
            f = tuple(reversed(f))
        faces.append(f)
        faces.append(tuple(i + n for i in reversed(f)))
    # Edges used by only one triangle are the outline and the rims of the holes.
    rims = sum(len(l) for l in loops[:2])  # the outline and the first, large hole always get a wall
    seen = {}
    for f in faces[::2]:
        for i in range(len(f)):
            seen[(f[i], f[(i + 1) % len(f)])] = 1
    for (a, b) in seen:
        if (b, a) not in seen and (hole_walls or max(a, b) < rims):
            faces.append((b, a, a + n, b + n))
    return Part(verts, faces, None, sharp)


def ring2d(r, n, cx=0, cy=0, start=0, wave=0, waves=0):
    a = start + np.arange(n) * 2 * math.pi / n
    rr = r + wave * np.cos(a * waves)
    return np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a)], 1)


def bolt(pos, axis, r=0.005, h=0.004, washer=False):
    """Hexagon head with a flange."""
    prof = [(0, r * 1.45), (h * 0.3, r * 1.4), (h * 0.3, r)] if washer else [(0, r)]
    return lathe(pos, axis, prof + [(h, r * 0.92), (h, 0)], 6)


# ---------- shading ----------

def corner_normals(p):
    """Normals per face corner: large faces win, edges sharper than p.sharp stay sharp."""
    fn, area = [], []
    for f in p.f:
        n = V(0, 0, 0)
        a = p.v[f[0]]
        for i in range(1, len(f) - 1):
            n += np.cross(p.v[f[i]] - a, p.v[f[i + 1]] - a)
        l = np.linalg.norm(n)
        fn.append(n / l if l > 1e-14 else V(0, 1, 0))
        area.append(l + 1e-14)
    fn = np.array(fn)
    area = np.array(area)
    use = [[] for _ in range(len(p.v))]
    for i, f in enumerate(p.f):
        for v in f:
            use[v].append(i)
    lim = math.cos(math.radians(p.sharp))
    out = []
    for i, f in enumerate(p.f):
        row = []
        for v in f:
            js = [j for j in use[v] if fn[j] @ fn[i] >= lim]
            row.append(unit((fn[js] * area[js, None]).sum(0)) if len(js) > 1 else fn[i])
        out.append(row)
    return out
