"""Soft volumes as distance fields, and the way from a field to an even quad mesh.

All coordinates are the game's: metres, Y up, +Z forward, +X the rider's left.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates


def smin(a, b, k):
    """Union with a soft transition of about k metres."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Loft:
    """A body with an egg-shaped section that changes along one axis.

    Rows: position along the axis, centre v, centre w, then the four radii (v+, v-, w+, w-).
    """

    def __init__(self, rows, n=2.2):
        r = np.array(sorted(rows), float)
        self.u0, self.u1, self.n = r[0, 0], r[-1, 0], n
        self.f = PchipInterpolator(r[:, 0], r[:, 1:], axis=0)

    def __call__(self, u, v, w):
        s = self.f(np.clip(u, self.u0, self.u1))
        dv, dw = v - s[..., 0], w - s[..., 1]
        rv = np.where(dv > 0, s[..., 2], s[..., 3])
        rw = np.where(dw > 0, s[..., 4], s[..., 5])
        rho = (np.abs(dv / rv) ** self.n + np.abs(dw / rw) ** self.n) ** (1 / self.n) + 1e-9
        R = np.sqrt(dv * dv + dw * dw) + 1e-9
        return np.maximum(R * (1 - 1 / rho), -np.minimum(rv, rw))


def ellipsoid(p, c, r, n=2.0):
    d = [np.abs(p[..., i] - c[i]) / r[i] for i in range(3)]
    rho = (d[0] ** n + d[1] ** n + d[2] ** n) ** (1 / n) + 1e-9
    R = np.sqrt(sum((p[..., i] - c[i]) ** 2 for i in range(3))) + 1e-9
    return np.maximum(R * (1 - 1 / rho), -min(r))


def capsule(p, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float)
    rb = ra if rb is None else rb
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def box(p, c, half, r, rot=None):
    """Rounded box; rot is a 3x3 matrix whose columns are the box's axes."""
    q = p - np.array(c, float)
    if rot is not None:
        q = q @ rot
    q = np.abs(q) - (np.array(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def rect2(a, b, ha, hb, r):
    """Rounded rectangle in two coordinates (for pockets, straps, windows)."""
    x, y = np.abs(a) - (ha - r), np.abs(b) - (hb - r)
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r


class Grid:
    """A field sampled on a regular grid, for quick look-ups."""

    def __init__(self, fn, lo, hi, h):
        self.lo, self.h = np.array(lo, float), h
        n = np.ceil((np.array(hi) - self.lo) / h).astype(int) + 1
        ax = [self.lo[i] + h * np.arange(n[i]) for i in range(3)]
        out = np.empty(n)
        for i in range(0, n[0], 24):
            X = np.meshgrid(ax[0][i:i + 24], ax[1], ax[2], indexing='ij')
            out[i:i + 24] = fn(np.stack(X, -1))
        self.d = out

    def at(self, p):
        return map_coordinates(self.d, ((p - self.lo) / self.h).T, order=1, mode='nearest')

    def grad(self, p):
        e = self.h
        g = np.stack([self.at(p + e * a) - self.at(p - e * a) for a in np.eye(3)], -1)
        return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-12)


def surface_nets(g, relax=6):
    """Even quads on the zero surface: one vertex per crossed cell, then relaxed along the surface."""
    d = g.d
    s = d < 0
    c = np.zeros(tuple(n - 1 for n in d.shape), int)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += s[i:d.shape[0] - 1 + i, j:d.shape[1] - 1 + j, k:d.shape[2] - 1 + k]
    cells = np.argwhere((c > 0) & (c < 8))
    idx = -np.ones(c.shape, int)
    idx[tuple(cells.T)] = np.arange(len(cells))
    acc, cnt = np.zeros((len(cells), 3)), np.zeros(len(cells))
    quads = []
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        lo = [slice(None)] * 3; hi = [slice(None)] * 3
        lo[a], hi[a] = slice(0, -1), slice(1, None)
        x = np.argwhere(s[tuple(lo)] != s[tuple(hi)])
        o = np.zeros(3, int); o[a] = 1
        d0, d1 = d[tuple(x.T)], d[tuple((x + o).T)]
        p = x.astype(float); p[:, a] += d0 / (d0 - d1)
        q = []
        for (jb, je) in ((0, 0), (1, 0), (1, 1), (0, 1)):
            y = x.copy(); y[:, b] -= jb; y[:, e] -= je
            ok = np.all((y >= 0) & (y < np.array(c.shape)), axis=1)
            vi = np.where(ok, idx[tuple(np.clip(y, 0, np.array(c.shape) - 1).T)], -1)
            np.add.at(acc, vi[vi >= 0], p[vi >= 0]); np.add.at(cnt, vi[vi >= 0], 1)
            q.append(vi)
        q = np.stack(q, 1)
        flip = d0 > 0
        q[flip] = q[flip][:, ::-1]
        quads.append(q[(q >= 0).all(1)])
    V = g.lo + g.h * acc / cnt[:, None]
    F = np.concatenate(quads)
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    if (n * g.grad(V[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    E = edges(F)
    for _ in range(relax):
        L = umbrella(V, E)
        N = g.grad(V)
        V = V + 0.5 * (L - (L * N).sum(1, keepdims=True) * N)
        V = V - g.at(V)[:, None] * N * 0.9
    return V, F


def edges(F):
    k = F.shape[1]
    e = np.sort(np.concatenate([F[:, [i, (i + 1) % k]] for i in range(k)]), 1)
    return np.unique(e, axis=0)


def scatter(n, i, v):
    return np.stack([np.bincount(i, v[:, a], n) for a in range(v.shape[1])], 1)


def umbrella(V, E):
    n = len(V)
    s = scatter(n, E[:, 0], V[E[:, 1]]) + scatter(n, E[:, 1], V[E[:, 0]])
    c = np.bincount(E.ravel(), minlength=n)[:, None]
    return s / np.maximum(c, 1) - V


def normals(V, F):
    if F.shape[1] == 4:
        fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    else:
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n = sum(scatter(len(V), F[:, i], fn) for i in range(F.shape[1]))
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)


class Noise:
    """Smooth value noise, always the same for the same seed."""

    def __init__(self, seed):
        self.t = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32))

    def __call__(self, p):
        return map_coordinates(self.t, np.moveaxis(p, -1, 0) % 32, order=1, mode='grid-wrap')
