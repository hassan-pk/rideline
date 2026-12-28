"""Folds that come from cloth, not from noise.

The garment gets more fabric than the body needs (longer rest lengths along the limb) and has to find room for it
between an inner and an outer limit. It buckles into folds like a real sleeve does. Position based dynamics, Jacobi style.
"""
import numpy as np
from sdf import edges, scatter, normals


def fold(V, F, grid, extra, axis, pin, stiff=0.16, inner=-0.009, outer=0.018, steps=900, seed=3, twist=0.0):
    """extra: how much longer the fabric is along `axis` at each vertex; pin: 0 free .. 1 fixed."""
    n = len(V)
    E = np.concatenate([edges(F), F[:, [0, 2]], F[:, [1, 3]]])
    ring = edges(F)
    i, j = E.T
    e = V[j] - V[i]
    ax = axis[i]
    along = (e * ax).sum(1, keepdims=True)
    x = (extra[i] + extra[j])[:, None] / 2
    nrm = normals(V, F)
    side = np.cross(nrm[i], ax)
    # a little shear makes the folds run at an angle, as they do round an arm
    rest = np.linalg.norm(e + ax * along * x + side * along * twist * x, axis=1)
    deg = np.bincount(E.ravel(), minlength=n)[:, None]
    rd = np.bincount(ring.ravel(), minlength=n)[:, None]

    def lap(P):
        return (scatter(n, ring[:, 0], P[ring[:, 1]]) + scatter(n, ring[:, 1], P[ring[:, 0]])) / rd - P

    L0 = lap(V)
    B0 = lap(L0)
    rng = np.random.default_rng(seed)
    r = rng.normal(size=n)
    for _ in range(12):
        r += lap(r[:, None])[:, 0] * 0.6
    P = V + nrm * (r / r.std() * 0.002 * (1 - pin))[:, None]
    vel = np.zeros_like(P)
    free = (1 - pin)[:, None]
    for s in range(steps):
        Q = P + vel * 0.9
        for _ in range(2):
            d = Q[j] - Q[i]
            l = np.linalg.norm(d, axis=1) + 1e-9
            c = d * ((l - rest) / l * 0.5)[:, None]
            Q = Q + 1.5 * (scatter(n, i, c) - scatter(n, j, c)) / deg * free
            # bending: the shape of the neighbourhood wants to stay as it was cut
            b = lap(lap(Q)) - B0
            Q = Q - stiff * b * free * 0.5
        if s % 3 == 0:
            f = grid.at(Q)
            g = grid.grad(Q)
            Q = Q - g * (np.minimum(f - inner, 0) + np.maximum(f - outer, 0))[:, None] * free
        vel = Q - P
        m = np.linalg.norm(vel, axis=1, keepdims=True)
        vel *= np.minimum(1, 0.002 / (m + 1e-12))
        P = Q
    return P
