"""What the motorcycles share: colours, the list of parts, wheels, brake discs, bent tubes."""
import math
import numpy as np
from kit import *  # noqa: F403


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


BLACK = srgb('2b2d30')
DARK = srgb('55575a')
ENGINE = srgb('838486')
COVER = srgb('aca69c')
ALU = srgb('c9cacb')
STEEL = srgb('b9bbbd')
CHROME = srgb('e6e8ea')
GOLD = srgb('b98f4e')
FRAME = srgb('45484b')
RUBBER = srgb('2a2a2b')
RED = srgb('b3231b')


class Model:
    def __init__(self, lod=False):
        self.lod = lod
        self.items = []

    def sg(self, n, low=None):
        """Segments: fewer in the distant model."""
        return (low or max(4, int(round(n * 0.36)))) if self.lod else max(min(n, 6), int(round(n * 0.68)))

    def add(self, node, part, surf='coat', tint=BLACK, both=False, far=True, mat='parts', uv=None):
        """far=False: too small to see from a distance, left out of the LOD."""
        if self.lod and not far:
            return
        for p in ([part, part.flipped()] if both else [part]):
            self.items.append(dict(node=node, mat=mat, part=p, surf=surf, tint=tint, uv=uv))


def wheel(m, node, c, R, half, rim_r, rim_half, front, tread_kind='block', spokes=36, rim_look=('gloss', srgb('26282b')), hub_look=('cast', srgb('66686b')), spoke_look=STEEL, drop=None, alloy=0):
    drop = drop or (0.047 if front else 0.055)
    phi = math.radians(74)

    def tread(s, lift=0.0):
        """Point (x, r) on the tyre's crown; s = -1..1 from shoulder to shoulder."""
        a = s * phi
        x, r = half * math.sin(a) / math.sin(phi), R - drop * (1 - math.cos(a)) / (1 - math.cos(phi))
        n = unit(V(math.sin(a), math.cos(a) + 0.15, 0))
        return x + n[0] * lift, r + n[1] * lift
    G = 0.0065 if tread_kind == 'block' else 0.0040  # depth of the grooves
    prof = [(-rim_half + 0.004, rim_r + 0.002), (-rim_half - 0.002, rim_r + 0.012), (-half * 0.93, rim_r + (R - drop - rim_r) * 0.40), (-half * 1.0, rim_r + (R - drop - rim_r) * 0.72)]
    # The carcass is drawn with few points: a little lower, so that its flats stay under the blocks.
    crown = [tread(s, -G if m.lod else -G - 0.0028) for s in np.linspace(-1, 1, 5 if m.lod else 7)]
    full = prof + crown + [(-x, r) for x, r in reversed(prof)]
    m.add(node, lathe(c, (1, 0, 0), full, m.sg(72, 20), sharp=60), 'rubber', RUBBER)
    # Block tread: real blocks, because the edge of the tyre against the light gives them away.
    if not m.lod:
        if tread_kind == 'block':
            n, along = 40 if front else 36, 1
            rows = [  # s0, s1, start, length, skew (all angles as parts of one pitch)
                (0.03, 0.30, 0.00, 0.74, 0.20), (-0.30, -0.03, 0.50, 0.74, -0.20),
                (0.36, 0.66, 0.42, 0.72, 0.26), (-0.66, -0.36, 0.92, 0.72, -0.26),
                (0.72, 1.03, 0.80, 0.62, 0.16), (-1.03, -0.72, 0.30, 0.62, -0.16)]
            grow, side = 0.055, 0.12
        else:
            # Road tyre: long smooth blocks between slanted grooves and two running lines
            n, along = 16 if front else 15, 2
            rows = [(0.015, 0.40, 0.0, 0.90, 0.42), (-0.40, -0.015, 0.5, 0.90, 0.42), (0.45, 1.02, 0.42, 0.86, 0.50), (-1.02, -0.45, 0.92, 0.86, 0.50)]
            grow, side = 0.012, 0.35
        vs, fs = [], []
        for k in range(n):
            for s0, s1, st, ln, sk in rows:
                o = len(vs)
                for lift, g in ((-G - 0.0005, 0.0), (0.0, grow)):
                    for e in range(along + 1):
                        f = e / along
                        for i, s in enumerate((s0, s1)):
                            lead = i if s0 > 0 else 1 - i
                            t = st + f * ln + sk * (lead if tread_kind != 'block' else i) + g * (1 - 2 * f)
                            x, r = tread(s + g * side * (1 - 2 * i), lift)
                            a = (k + t) * 2 * math.pi / n
                            vs.append(c + V(x, r * math.cos(a), r * math.sin(a)))
                q, up = along, (along + 1) * 2
                for e in range(q):
                    b = e * 2
                    fs += [tuple(o + i for i in f) for f in ((up + b, up + b + 2, up + b + 3, up + b + 1), (b, b + 2, up + b + 2, up + b), (b + 1, up + b + 1, up + b + 3, b + 3))]
                e = q * 2
                fs += [tuple(o + i for i in f) for f in ((0, up, up + 1, 1), (e, e + 1, up + e + 1, up + e))]
        t = Part(vs, fs, None, 40)
        nrm = np.cross(t.v[fs[0][1]] - t.v[fs[0][0]], t.v[fs[0][2]] - t.v[fs[0][0]])
        if nrm @ (t.v[fs[0][0]] - c) < 0:
            t = t.inside_out()
        m.add(node, t, 'rubber', srgb('303031'))
    # Rim: a hollow section with a lip on both sides.
    h, r = rim_half, rim_r
    prof = [(-h - 0.003, r + 0.006), (-h - 0.002, r - 0.003), (-h + 0.008, r - 0.007), (-h * 0.45, r - 0.016), (-h * 0.25, r - 0.021),
            (h * 0.25, r - 0.021), (h * 0.45, r - 0.016), (h - 0.008, r - 0.007), (h + 0.002, r - 0.003), (h + 0.003, r + 0.006)]
    # Seen from the hub's side; its outer side is hidden by the tyre.
    m.add(node, lathe(c, (1, 0, 0), prof, m.sg(72, 20), sharp=50).inside_out(), *rim_look)
    if alloy:
        return alloy_spokes(m, node, c, r, h, alloy, front)
    # Hub with a flange on each side.
    fl = 0.040 if front else 0.052
    hub = [(-fl - 0.012, 0), (-fl - 0.012, 0.030), (-fl - 0.006, 0.034), (-fl - 0.005, 0.047), (-fl, 0.049), (-fl + 0.005, 0.047), (-fl + 0.012, 0.030), (0, 0.025),
           (fl - 0.012, 0.030), (fl - 0.005, 0.047), (fl, 0.049), (fl + 0.005, 0.047), (fl + 0.006, 0.034), (fl + 0.012, 0.030), (fl + 0.012, 0)]
    m.add(node, lathe(c, (1, 0, 0), hub, m.sg(28, 8)), *hub_look)
    # Crossed spokes: each pair leans the opposite way.
    count = 12 if m.lod else spokes
    for i in range(count):
        side = 1 if i % 2 else -1
        lean = 1 if (i // 2) % 2 else -1
        a1 = (i + 0.5) * 2 * math.pi / count
        a0 = a1 + lean * 0.62
        p0 = c + V(side * fl, 0.043 * math.cos(a0), 0.043 * math.sin(a0))
        p1 = c + V(side * h * 0.22, (r - 0.019) * math.cos(a1), (r - 0.019) * math.sin(a1))
        sp = tube([p0, p1], 0.0030 if m.lod else 0.0021, 3 if m.lod else 4, caps=False)
        m.add(node, sp, 'polish', spoke_look)
        if not m.lod:
            d = unit(p1 - p0)
            m.add(node, tube([p1 - d * 0.016, p1 + d * 0.002], 0.0034, 4, caps=False), 'brushed', ALU)
    # Valve
    m.add(node, rod(c + V(0.004, 0, r - 0.019), c + V(0.012, 0, r - 0.055), 0.003, 6), 'coat', BLACK, far=False)


def alloy_spokes(m, node, c, r, h, count, front):
    """Cast wheel: dark forked spokes whose outer faces are machined bright, and a bright line on the rim's lip."""
    for sx in (1, -1):
        m.add(node, lathe(c, (sx, 0, 0), [(h + 0.0022, r - 0.0045), (h + 0.0046, r - 0.0035), (h + 0.0046, r + 0.0030), (h + 0.0025, r + 0.0045)], m.sg(72, 20), sharp=60), 'polish', ALU)
    w = 0.040 if front else 0.062      # half width of the hub
    hub = [(-w, 0), (-w, 0.036), (-w + 0.006, 0.044), (-w + 0.018, 0.050), (0, 0.054), (w - 0.018, 0.050), (w - 0.006, 0.044), (w, 0.036), (w, 0)]
    m.add(node, lathe(c, (1, 0, 0), hub, m.sg(28, 9)), 'gloss', srgb('1d1e20'))
    r0, r1, rf = 0.044, r - 0.012, 0.105
    dish = 0.024 if front else 0.030   # half the depth of a spoke at the rim

    def bar(a0, ra, a1, rb, w0, w1, x0, x1):
        """One arm from (angle, radius) to (angle, radius), both faces machined."""
        p0, p1 = (np.array([math.cos(a) * q, math.sin(a) * q]) for a, q in ((a0, ra), (a1, rb)))
        d = unit(p1 - p0)
        n = np.array([-d[1], d[0]])
        rings = []
        for t in (0, 0.5, 1):
            p, wd, x = p0 + (p1 - p0) * t, w0 + (w1 - w0) * t, x0 + (x1 - x0) * t
            sec = [(-1, 0.55), (-0.72, 1), (0.72, 1), (1, 0.55), (1, -0.55), (0.72, -1), (-0.72, -1), (-1, -0.55)]
            rings.append([c + V(b * x, *(p + n * a * wd)) for a, b in sec])
        m.add(node, loft(rings, False, 30), 'gloss', srgb('1d1e20'))
        if not m.lod:
            for s in (1, -1):
                q = [c + V(s * (x + 0.0008), *(p0 + (p1 - p0) * t + n * a * wd * 0.60)) for t, wd, x in ((0.06, w0, x0 + (x1 - x0) * 0.06), (0.97, w1, x0 + (x1 - x0) * 0.97)) for a in (-1, 1)]
                f = Part(q, [(0, 1, 3, 2)])
                if np.cross(q[1] - q[0], q[3] - q[0])[0] * s < 0:
                    f = f.inside_out()
                m.add(node, f, 'brushed', ALU)
    for i in range(count):
        a = (i + 0.5) * 2 * math.pi / count
        bar(a, r0, a, rf, 0.017, 0.0135, w * 0.86, (w + dish) / 2)
        for s in (-1, 1):
            bar(a + s * 0.045, rf - 0.012, a + s * 0.62 * math.pi / count, r1, 0.0095, 0.0085, (w + dish) / 2, dish)


def disc(m, node, c, side, r, x, ring, bobbins):
    """Drilled brake disc on a spoked carrier."""
    o = c + V(side * x, 0, 0)
    ax, ay = (0, 1, 0), (0, 0, 1)
    n = m.sg(72, 16)
    inner = r - ring
    holes = [ring2d(inner, n)[::-1]]
    if not m.lod:
        k = 17
        for i in range(k):
            for q, rr in enumerate((0.30, 0.70)):
                a = (i + q * 0.5) * 2 * math.pi / k
                d = inner + ring * rr
                holes.append(ring2d(0.0042, 5, d * math.cos(a), d * math.sin(a), a))
    m.add(node, holed(ring2d(r, n, wave=0.0 if m.lod else 0.0014, waves=10), holes, o, ax, ay, 0.0048, hole_walls=False), 'brushed', STEEL)
    # Carrier: star with arms to the floating buttons.
    k = bobbins
    pts = []
    for i in range(k):
        a = i * 2 * math.pi / k
        w = math.pi / k
        for da, rr in ((-0.42 * w, inner + 0.004), (0.42 * w, inner + 0.004), (0.62 * w, inner - 0.016), (1.38 * w, inner - 0.016)):
            pts.append((rr * math.cos(a + da), rr * math.sin(a + da)))
    win = []
    if not m.lod:
        for i in range(k):
            a = i * 2 * math.pi / k
            r0, r1 = 0.052, inner - 0.022
            w = math.pi / k * 0.66
            win.append(round_poly([(r0 * math.cos(a - w), r0 * math.sin(a - w)), (r1 * math.cos(a - w * 1.05), r1 * math.sin(a - w * 1.05)), (r1 * math.cos(a + w * 1.05), r1 * math.sin(a + w * 1.05)), (r0 * math.cos(a + w), r0 * math.sin(a + w))], 0.006, 1))
    m.add(node, holed(pts, win, o + V(side * 0.0005, 0, 0), ax, ay, 0.0060), 'coat', srgb('35373a'))
    if not m.lod:
        for i in range(k):
            a = i * 2 * math.pi / k
            q = o + V(0, (inner + 0.001) * math.cos(a), (inner + 0.001) * math.sin(a))
            m.add(node, rod(q - V(0.0048, 0, 0), q + V(0.0048, 0, 0), 0.0066, 6), 'polish', ALU)
        for i in range(5):
            a = i * 2 * math.pi / 5
            m.add(node, bolt(o + V(side * 0.003, 0.040 * math.cos(a), 0.040 * math.sin(a)), (side, 0, 0), 0.0042, 0.004), 'polish', STEEL)


def bent(pts, r, m):
    """A path of straight pieces with short bends at the corners, like a tube from a bending machine."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        s, e = b + unit(a - b) * r, b + unit(c - b) * r
        n = 2 if m.lod else 4
        out += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in np.linspace(0, 1, n)]
    return out + [pts[-1]]

def chain(m, N, x, c0, r0, c1, r1):
    """Chain round two sprockets (centre, radius); the lower run hangs a little."""
    dv = c1 - c0
    D = np.linalg.norm(dv)
    base = math.atan2(dv[1], dv[2])
    al_ = math.asin((r0 - r1) / D)
    P = lambda c, r, a: c + V(x, r * math.sin(a), r * math.cos(a))
    top, bot = base + math.pi / 2 - al_, base - math.pi / 2 + al_
    path = [P(c0, r0, top), P(c1, r1, top)]
    path += [P(c1, r1, top + (bot - top) * i / 12) for i in range(1, 13)]
    sag = (P(c0, r0, bot) + path[-1]) / 2 - V(0, 0.010, 0)
    path += [sag]
    path += [P(c0, r0, bot + (top - 2 * math.pi - bot) * i / 30) for i in range(0, 31)]
    path = np.array(path)
    if m.lod:
        m.add(N, tube(path, 0.0075, 4, caps=False), 'brushed', srgb('6b675f'))
    else:
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        n = int(l[-1] / 0.0159 / 2) * 2
        at = lambda s: np.array([np.interp(s % l[-1], l, path[:, i]) for i in range(3)])
        for i in range(n):
            a, b = at(l[-1] * i / n), at(l[-1] * (i + 1) / n)
            m.add(N, rbox((a + b) / 2, (0.0185 if i % 2 else 0.0125, 0.0125, 0.0200), 0, 1, (0, 1, 0.01), b - a), 'brushed', srgb('8a8375') if i % 2 else srgb('57534c'))
