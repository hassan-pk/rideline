"""From the dense shapes to textures: every texel looks up the dense surface it belongs to."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
from sdf import normals, edges, umbrella


class Dense:
    def __init__(self, x, q, F):
        self.x, self.q, self.F, self.n = x, q, F, normals(x, F)
        E = edges(F)
        self.h = np.linalg.norm(x[E[:, 0]] - x[E[:, 1]], axis=1).mean()
        s = x
        for _ in range(int(max(4, (.012 / self.h) ** 2 * 2))):
            s = s + .5 * umbrella(s, E)
        self.cav = ((s - x) * self.n).sum(1)  # positive in the valleys
        self.tx, self.tq = cKDTree(x), cKDTree(q)

    def _mix(self, d, i, ref):
        w = np.exp(-(d / (self.h * .9)) ** 2) + 1e-9 / (d + 1e-6)
        if ref is not None:
            w = w * np.clip((self.n[i] * ref[:, None]).sum(-1), .0005, 1)
        return w / w.sum(1, keepdims=True)

    def at(self, p, ref=None):
        """Place on the undisturbed shape, normal, hollow and position for points near the surface."""
        d, i = self.tx.query(p, k=8)
        w = self._mix(d, i, ref)[..., None]
        q = (w * (self.q[i] + p[:, None] - self.x[i])).sum(1)
        n = (w * self.n[i]).sum(1)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        c = (w[..., 0] * self.cav[i]).sum(1)
        off = (w[..., 0] * ((self.x[i] - p[:, None]) * self.n[i]).sum(-1)).sum(1)
        return q, n, c, p + n * off[:, None]

    def from_q(self, q, ref=None):
        d, i = self.tq.query(q, k=8)
        w = self._mix(d, i, ref)[..., None]
        return (w * (self.x[i] + q[:, None] - self.q[i])).sum(1)


def cut(V, T, q, f, dense, tol, locked):
    """Splits triangles along f(q)=0. Vertices close to the line slide onto it, so there are no slivers."""
    d = f(q)
    near = (np.abs(d) < tol) & ~locked
    if near.any():
        a = q[near]; e = 5e-4
        g = np.stack([f(a + e * u) - f(a - e * u) for u in np.eye(3)], 1) / (2 * e)
        step = d[near, None] * g / np.maximum((g * g).sum(1, keepdims=True), .3)
        ln = np.linalg.norm(step, axis=1, keepdims=True)
        q = q.copy(); V = V.copy()
        q[near] = a - step * np.minimum(1, 1.5 * tol / (ln + 1e-12))
        V[near] = dense.from_q(q[near], dense.at(V[near])[1])
        d = f(q); d[near] = 0
    d = np.where(np.abs(d) < 2e-4, 0, d)
    V, q = list(V), list(q); locked = list(locked | (d == 0))
    d = list(d); made = {}
    ref = []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in made:
            t = d[a] / (d[a] - d[b])
            made[k] = len(V)
            V.append(V[a] + t * (V[b] - V[a])); q.append(q[a] + t * (q[b] - q[a])); d.append(0.); locked.append(True)
        return made[k]

    out = []
    for t in T:
        s = [np.sign(d[i]) for i in t]
        if min(s) >= 0 or max(s) <= 0:
            out.append(t); continue
        if 0 in s:
            k = s.index(0); a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            m = mid(b, c); out += [(a, b, m), (a, m, c)]
        else:
            k = [i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3]][0]
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            m, o = mid(a, b), mid(c, a)
            out += [(a, m, o), (m, b, c), (m, c, o)]
    n0 = len(d) - len(made)
    V, q = np.array(V), np.array(q)
    if made:
        qq, _, _, on = dense.at(V[n0:])
        V[n0:] = on
    return V, np.array(out, int), q, np.array(locked)


def raster(uv, size):
    """Which triangle each texel belongs to, with its place inside (a little wider than the triangle)."""
    tri = -np.ones((size, size), int)
    bar = np.zeros((size, size, 3), np.float32)
    best = np.full((size, size), -9.)
    P = uv * size - .5
    for k, (a, b, c) in enumerate(P):
        den = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(den) < 1e-9:
            continue
        lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)) - 1, 0).astype(int)
        hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)) + 1, size - 1).astype(int)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / den
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / den
        w0 = 1 - w1 - w2
        m = np.minimum(np.minimum(w0, w1), w2)
        s = (slice(lo[1], hi[1] + 1), slice(lo[0], hi[0] + 1))
        # reach about one texel over the edge
        ok = (m > -1.0 / np.sqrt(abs(den))) & (np.minimum(m, 0) > best[s])
        best[s] = np.where(ok, np.minimum(m, 0), best[s])
        tri[s] = np.where(ok, k, tri[s])
        bar[s] = np.where(ok[..., None], np.stack([w0, w1, w2], -1), bar[s])
    return tri, bar


def spread(img, mask):
    """Fills the empty texels from their neighbours, so that smaller mip levels do not bleed."""
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def to_tangent(n, N, P, uv):
    """World normal to the tangent space that three.js derives from the UVs."""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    fn = np.cross(e1, e2); A = np.linalg.norm(fn, axis=1, keepdims=True) + 1e-15; fn = fn / A
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
    # gradients of u and v on the face
    c1, c2 = np.cross(e2, fn) / A, np.cross(fn, e1) / A
    T = c1 * d1[:, :1] + c2 * d2[:, :1]
    B = c1 * d1[:, 1:] + c2 * d2[:, 1:]
    T = T - N * (T * N).sum(1, keepdims=True); B = B - N * (B * N).sum(1, keepdims=True)
    k = 1 / np.sqrt(np.maximum((T * T).sum(1), (B * B).sum(1)) + 1e-15)[:, None]
    M = np.stack([T * k, B * k, N], 2)
    M += 1e-6 * np.eye(3)
    t = np.linalg.solve(M, n[..., None])[..., 0]
    t[:, 2] = np.maximum(t[:, 2], .15)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return np.where(np.isfinite(t), t, [0, 0, 1])
