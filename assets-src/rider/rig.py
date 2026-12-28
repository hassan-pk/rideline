"""The skeleton and how the gear follows it. Coordinates of the game (Y up, +Z forward, +X left)."""
import numpy as np
from sdf import sstep

SH, EL, WR, KN, FT = (.182, 1.42, -.012), (.46, 1.42, -.020), (.715, 1.42, -.012), (.803, 1.424, -.012), (.838, 1.398, -.012)
HP, KE, AN, BA, TO = (.092, .93, 0.), (.100, .505, .012), (.105, .105, -.022), (.115, .042, .112), (.1155, .042, .205)

# name: (parent, head, tail, direction of local Z). Local X is the hinge of the limbs.
BONES = {
    'hips': (None, (0, .97, 0), (0, 1.07, 0), (0, 0, 1)),
    'spine': ('hips', (0, 1.07, 0), (0, 1.23, -.008), (0, 0, 1)),
    'chest': ('spine', (0, 1.23, -.008), (0, 1.475, -.015), (0, 0, 1)),
    'neck': ('chest', (0, 1.475, -.015), (0, 1.560, .005), (0, 0, 1)),
    'head': ('neck', (0, 1.560, .005), (0, 1.78, .005), (0, 0, 1)),
}
for s, m in (('l', 1), ('r', -1)):
    f = lambda p: (p[0] * m, p[1], p[2])
    BONES |= {
        f'shoulder_{s}': ('chest', f((.03, 1.425, .0)), f(SH), (0, 0, 1)),
        f'upper_arm_{s}': (f'shoulder_{s}', f(SH), f(EL), (0, 0, 1)),
        f'forearm_{s}': (f'upper_arm_{s}', f(EL), f(WR), (0, 0, 1)),
        f'hand_{s}': (f'forearm_{s}', f(WR), f(KN), (0, 0, 1)),
        f'fingers_{s}': (f'hand_{s}', f(KN), f(FT), (0, 0, 1)),
        f'thumb_{s}': (f'hand_{s}', f((.737, 1.412, .020)), f((.770, 1.390, .047)), (0, 1, 0)),
        f'thigh_{s}': ('hips', f(HP), f(KE), (0, 0, 1)),
        f'shin_{s}': (f'thigh_{s}', f(KE), f(AN), (0, 0, 1)),
        f'foot_{s}': (f'shin_{s}', f(AN), f(BA), (0, 1, 0)),
        f'toe_{s}': (f'foot_{s}', f(BA), f(TO), (0, 1, 0)),
    }
NAMES = list(BONES)
I = {n: i for i, n in enumerate(NAMES)}


def weights(q, part):
    """Weights as smooth functions of the place on the T-pose, so that both levels of detail bend the same way."""
    n = len(q)
    W = np.zeros((n, len(NAMES)))
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    left = q[:, 0] >= 0

    def put(name, w):
        W[:, I[name + '_l']] += w * left
        W[:, I[name + '_r']] += w * ~left

    if part in ('helmet', 'visor'):
        W[:, I['head']] = 1
    elif part == 'neck':
        t = sstep(y, 1.50, 1.585)
        W[:, I['head']], W[:, I['neck']] = t, 1 - t
    elif part == 'jacket':
        sp = sstep(y, 1.00, 1.15)
        ch = sstep(y, 1.14, 1.32)
        nk = sstep(y, 1.47, 1.55) * .55 * (x < .12)
        # clavicle, then the arm: under the arm the seam sits further out, as in a set-in sleeve
        high = sstep(y, 1.24, 1.39)
        cl = sstep(x, .05, .15) * high
        up = sstep(x + .30 * (y - 1.42), .116, .238) * sstep(y + .25 * (x - .19), 1.26, 1.345)
        # outside of the elbow (behind) bends late and short, the inside long and soft
        w = .036 + .016 * sstep(z, -.05, .02)
        fo = sstep(x, .46 - w, .46 + w)
        base = np.ones(n)
        put('forearm', fo); base -= fo
        put('upper_arm', base * up); base *= 1 - up
        put('shoulder', base * cl * .8); base *= 1 - cl * .8
        W[:, I['neck']] = base * nk; base *= 1 - nk
        W[:, I['chest']] = base * ch; base *= 1 - ch
        W[:, I['spine']] = base * sp; base *= 1 - sp
        # the hem gives way a little to the thighs
        th = .35 * sstep(z, .02, .10) * sstep(x, .02, .08) * (1 - sstep(y, .90, 1.04))
        put('thigh', base * th)
        W[:, I['hips']] = base * (1 - th)
    elif part == 'trousers':
        base = np.ones(n)
        fr = sstep(z, -.05, .06)
        w = .062 - .022 * fr
        c = .505 - .004 * fr
        sh = 1 - sstep(y, c - w, c + w)
        c, w = .860 + .060 * fr, .080 - .015 * fr
        # the cloth between the legs belongs to both of them and a little to the hips
        th = (1 - sstep(y, c - w, c + w)) * np.maximum(.55 + .45 * sstep(x, 0, .07), 1 - sstep(y, .66, .80))
        both = sstep(q[:, 0], -.035, .035) * (y > .74) + left * (y <= .74)
        put('shin', sh); base -= sh
        W[:, I['thigh_l']] = base * th * both
        W[:, I['thigh_r']] = base * th * (1 - both)
        W[:, I['hips']] = base * (1 - th)
    elif part == 'boots':
        s = y - .12 + .25 * (z + .02)
        an = 1 - sstep(s, -.035, .045)
        to = sstep(z, .09, .135)
        put('shin', 1 - an); put('toe', an * to); put('foot', an * (1 - to))
    elif part == 'gloves':
        ha = sstep(x, .695, .738)
        fi = sstep(x - .35 * (y - 1.424), .790, .815)
        a = np.array([.728, 1.414, .016]); b = np.array([.775, 1.384, .050])
        t = ((np.stack([x, y, z], 1) - a) @ (b - a)) / ((b - a) @ (b - a))
        d = np.linalg.norm(np.stack([x, y, z], 1) - a - np.clip(t, 0, 2)[:, None] * (b - a), axis=1)
        tm = sstep(t, .05, .5) * (1 - sstep(d, .017, .026)) * (z > .012)
        fi = fi * (1 - tm)
        put('thumb', tm); put('fingers', fi)
        rest = 1 - tm - fi
        put('hand', rest * ha); put('forearm', rest * (1 - ha))
    W = np.clip(W, 0, None)
    k = np.argsort(-W, 1)[:, 4:]
    np.put_along_axis(W, k, 0, 1)
    W[W < .004] = 0
    return W / W.sum(1, keepdims=True)
