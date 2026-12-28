"""The shape of the motorcycle. Pure geometry; build.py turns it into the GLB files.

Our own design: a 650 to 800 cc parallel-twin adventure tourer. Side view, X = rider's left.
"""
import math
import numpy as np
from kit import *  # noqa: F403  the kit is this script's vocabulary
from pictures import SEAT_BOX

PAINT = (0.43, 0.024, 0.014)
RAKE = math.radians(26)
UP = V(0, math.cos(RAKE), -math.sin(RAKE))     # along the steering axis
FWD = V(0, math.sin(RAKE), math.cos(RAKE))     # square to it
AXLE_F = V(0, 0.335, 1.53)
AXLE_R = V(0, 0.32, 0)
OFFSET = 0.040                                  # the axle sits this far ahead of the steering axis
FOOT = AXLE_F - FWD * OFFSET
CLAMP_T = 0.80
STEER = FOOT + UP * CLAMP_T
PIVOT = V(0, 0.40, 0.57)
EYE = V(0, 1.55, 0.58)


def W(x, t, f):
    """Fork space: t metres up the steering axis from the axle's height, f ahead of it."""
    return V(x, 0, 0) + FOOT + UP * t + FWD * f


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


# ---------------------------------------------------------------- wheels

def wheel(m, node, c, R, half, rim_r, rim_half, front):
    drop = 0.047 if front else 0.055
    phi = math.radians(74)

    def tread(s, lift=0.0):
        """Point (x, r) on the tyre's crown; s = -1..1 from shoulder to shoulder."""
        a = s * phi
        x, r = half * math.sin(a) / math.sin(phi), R - drop * (1 - math.cos(a)) / (1 - math.cos(phi))
        n = unit(V(math.sin(a), math.cos(a) + 0.15, 0))
        return x + n[0] * lift, r + n[1] * lift
    G = 0.0065  # depth of the grooves
    prof = [(-rim_half + 0.004, rim_r + 0.002), (-rim_half - 0.002, rim_r + 0.012), (-half * 0.93, rim_r + (R - drop - rim_r) * 0.40), (-half * 1.0, rim_r + (R - drop - rim_r) * 0.72)]
    crown = [tread(s, -G) for s in np.linspace(-1, 1, 5 if m.lod else 7)]
    full = prof + crown + [(-x, r) for x, r in reversed(prof)]
    m.add(node, lathe(c, (1, 0, 0), full, m.sg(72, 20), sharp=60), 'rubber', RUBBER)
    # Block tread: real blocks, because the edge of the tyre against the light gives them away.
    if not m.lod:
        n = 40 if front else 36
        rows = [  # s0, s1, start, length, skew (all angles as parts of one pitch)
            (0.03, 0.30, 0.00, 0.74, 0.20), (-0.30, -0.03, 0.50, 0.74, -0.20),
            (0.36, 0.66, 0.42, 0.72, 0.26), (-0.66, -0.36, 0.92, 0.72, -0.26),
            (0.72, 1.03, 0.80, 0.62, 0.16), (-1.03, -0.72, 0.30, 0.62, -0.16)]
        vs, fs = [], []
        for k in range(n):
            for s0, s1, st, ln, sk in rows:
                o = len(vs)
                cols = [s0, s1]
                for lift, grow in ((-G - 0.0005, 0.0), (0.0, 0.055)):
                    for e in (0, 1):
                        for i, s in enumerate(cols):
                            t = st + e * ln + sk * i + (grow if e == 0 else -grow)
                            ds = grow * 0.12 * (1 if i == 0 else -1)
                            x, r = tread(s + ds, lift)
                            a = (k + t) * 2 * math.pi / n
                            vs.append(c + V(x, r * math.cos(a), r * math.sin(a)))
                # 0, 1 low near, 2, 3 low far, 4..7 the same on top
                q = [(4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
                fs += [tuple(o + i for i in f) for f in q]
        t = Part(vs, fs, None, 40)
        nrm = np.cross(t.v[fs[0][1]] - t.v[fs[0][0]], t.v[fs[0][2]] - t.v[fs[0][0]])
        if nrm @ (t.v[fs[0][0]] - c) < 0:
            t = t.inside_out()
        m.add(node, t, 'rubber', srgb('303031'))
    # Rim: a hollow section with a lip on both sides.
    h, r = rim_half, rim_r
    prof = [(-h, r + 0.008), (-h - 0.003, r + 0.005), (-h - 0.002, r - 0.003), (-h + 0.008, r - 0.007), (-h * 0.45, r - 0.016), (-h * 0.25, r - 0.021),
            (h * 0.25, r - 0.021), (h * 0.45, r - 0.016), (h - 0.008, r - 0.007), (h + 0.002, r - 0.003), (h + 0.003, r + 0.005), (h, r + 0.008)]
    m.add(node, lathe(c, (1, 0, 0), prof, m.sg(72, 20), sharp=50), 'gloss', srgb('26282b'))
    # Hub with a flange on each side.
    fl = 0.040 if front else 0.052
    hub = [(-fl - 0.012, 0), (-fl - 0.012, 0.030), (-fl - 0.006, 0.034), (-fl - 0.005, 0.047), (-fl, 0.049), (-fl + 0.005, 0.047), (-fl + 0.012, 0.030), (0, 0.025),
           (fl - 0.012, 0.030), (fl - 0.005, 0.047), (fl, 0.049), (fl + 0.005, 0.047), (fl + 0.006, 0.034), (fl + 0.012, 0.030), (fl + 0.012, 0)]
    m.add(node, lathe(c, (1, 0, 0), hub, m.sg(28, 8)), 'cast', srgb('66686b'))
    # Crossed spokes: each pair leans the opposite way.
    count = 12 if m.lod else 36
    for i in range(count):
        side = 1 if i % 2 else -1
        lean = 1 if (i // 2) % 2 else -1
        a1 = (i + 0.5) * 2 * math.pi / count
        a0 = a1 + lean * 0.62
        p0 = c + V(side * fl, 0.043 * math.cos(a0), 0.043 * math.sin(a0))
        p1 = c + V(side * h * 0.22, (r - 0.019) * math.cos(a1), (r - 0.019) * math.sin(a1))
        sp = tube([p0, p1], 0.0030 if m.lod else 0.0021, 3 if m.lod else 5, caps=False)
        m.add(node, sp, 'polish', STEEL)
        if not m.lod:
            d = unit(p1 - p0)
            m.add(node, tube([p1 - d * 0.016, p1 + d * 0.002], 0.0034, 5, caps=False), 'brushed', ALU)
    # Valve
    m.add(node, rod(c + V(0.004, 0, r - 0.019), c + V(0.012, 0, r - 0.055), 0.003, 6), 'coat', BLACK, far=False)


def disc(m, node, c, side, r, x, ring, bobbins):
    """Drilled brake disc on a spoked carrier."""
    o = c + V(side * x, 0, 0)
    ax, ay = (0, 1, 0), (0, 0, 1)
    n = m.sg(72, 16)
    inner = r - ring
    holes = [ring2d(inner, n)[::-1]]
    if not m.lod:
        k = 20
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


def front_wheel(m):
    c = AXLE_F
    wheel(m, 'wheel_front', c, 0.335, 0.056, 0.247, 0.034, True)
    for s in (1, -1):
        disc(m, 'wheel_front', c, s, 0.154, 0.066, 0.032, 7)


def rear_wheel(m):
    c = AXLE_R
    wheel(m, 'wheel_rear', c, 0.32, 0.076, 0.224, 0.054, False)
    disc(m, 'wheel_rear', c, -1, 0.125, 0.086, 0.030, 6)
    # Sprocket
    n = 44
    pts = []
    for i in range(n):
        a = i * 2 * math.pi / n
        w = math.pi / n
        if m.lod:
            if i % 3 == 0:
                pts.append((0.104 * math.cos(a), 0.104 * math.sin(a)))
        else:
            for da, r in ((-0.95 * w, 0.099), (-0.30 * w, 0.109), (0.30 * w, 0.109), (0.95 * w, 0.099)):
                pts.append((r * math.cos(a + da), r * math.sin(a + da)))
    holes = [ring2d(0.030, 12)] + [ring2d(0.0165, 10, 0.070 * math.cos(a), 0.070 * math.sin(a)) for a in np.arange(5) * 2 * math.pi / 5 + 0.6]
    m.add('wheel_rear', holed(pts, [] if m.lod else holes, c + V(0.093, 0, 0), (0, 1, 0), (0, 0, 1), 0.0065), 'brushed', srgb('a9a6a0'))
    m.add('wheel_rear', lathe(c, (1, 0, 0), [(0.060, 0.030), (0.064, 0.060), (0.086, 0.062), (0.089, 0.056), (0.089, 0.028)], m.sg(24, 8)), 'cast', srgb('66686b'))
    for i in range(5):
        a = i * 2 * math.pi / 5
        m.add('wheel_rear', bolt(c + V(0.096, 0.050 * math.cos(a), 0.050 * math.sin(a)), (1, 0, 0), 0.006, 0.006), 'polish', STEEL, far=False)


# ---------------------------------------------------------------- fork and cockpit

def fork_lower(m):
    N = 'fork_lower'
    x = 0.105
    # Inner tube (upside-down fork) and the casting that holds the axle.
    m.add(N, tube([W(x, 0.03, 0.026), W(x, 0.52, 0.026)], 0.0215, m.sg(18, 6)), 'polish', CHROME, both=True)
    f = lathe(W(x, -0.045, 0.026), UP, [(0, 0), (0, 0.020), (0.006, 0.026), (0.070, 0.028), (0.105, 0.0275), (0.122, 0.0255), (0.124, 0.0215)], m.sg(20, 6))
    m.add(N, f, 'cast', srgb('8d8f91'), both=True)
    m.add(N, rbox(AXLE_F + V(x - 0.002, 0.0, -0.004), (0.044, 0.056, 0.060), 0.012, 1, UP, FWD), 'cast', srgb('8d8f91'), both=True)
    # Caliper: a chunky two-part body behind the leg, on the disc.
    mid = AXLE_F + UP * 0.070 - FWD * 0.112
    t = unit(UP * 0.85 + FWD * 0.53)
    body = rbox(mid + V(0.069, 0, 0), (0.060, 0.056, 0.112), 0.013, 1, np.cross((1, 0, 0), t), t)
    m.add(N, body, 'gloss', srgb('8f7a4a'), both=True)
    for k in (-1, 1):
        q = mid + t * 0.024 * k
        m.add(N, rod(q + V(0.094, 0, 0), q + V(0.1035, 0, 0), 0.0165, 16, 0.003), 'gloss', srgb('8f7a4a'), both=True, far=False)
        m.add(N, bolt(mid + t * 0.045 * k + V(0.099, 0, 0) + UP * 0.012, (1, 0, 0), 0.005, 0.004), 'polish', STEEL, both=True, far=False)
        m.add(N, rod(mid + t * 0.040 * k + V(0.098, 0, 0) + FWD * 0.012, W(x, 0.09 + 0.05 * k, 0.012), 0.010, 8), 'cast', srgb('8d8f91'), both=True, far=False)
    # Axle ends
    m.add(N, rod(AXLE_F + V(0.05, 0, 0), AXLE_F + V(0.134, 0, 0), 0.012, m.sg(14, 5), 0.002), 'brushed', STEEL, both=True)
    m.add(N, bolt(AXLE_F + V(0.128, 0, 0), (1, 0, 0), 0.0115, 0.010), 'brushed', ALU, both=True, far=False)
    # Mudguard: follows the wheel, with a raised middle and turned-down sides.
    rows = []
    for a, wd in ((-82, 0.86), (-60, 0.96), (-30, 1.0), (0, 1.0), (24, 0.92), (42, 0.70), (52, 0.44)):
        a = math.radians(a)
        d = V(0, math.cos(a), math.sin(a))
        row = []
        for px, dr in ((-0.070, -0.052), (-0.066, -0.026), (-0.045, -0.007), (-0.018, 0.0), (0.0, 0.004), (0.018, 0.0), (0.045, -0.007), (0.066, -0.026), (0.070, -0.052)):
            row.append(AXLE_F + V(px * wd, 0, 0) + d * (0.366 + dr * wd))
        rows.append(row)
    m.add(N, panel(rows, m.sg(30, 7), m.sg(18, 7), 0.004, 0.010, back=not m.lod, towards=(0, 1, 0)), mat='paint')
    # Its brackets, bolted to the inner tubes' castings.
    out = round_poly([(-0.052, 0.0), (0.050, 0.0), (0.030, 0.17), (0.014, 0.245), (-0.014, 0.245), (-0.030, 0.17)], 0.012, 2)
    m.add(N, plate(out, W(0.0805, 0.070, 0.030), FWD, UP, 0.006, 0.0018), 'coat', BLACK, both=True)
    # Brake hose from the caliper up to the mudguard's bracket
    m.add(N, tube([mid + V(0.085, 0, 0) + t * 0.055, W(0.086, 0.20, -0.055), W(0.088, 0.31, -0.012), W(0.074, 0.42, -0.004)], 0.0036, 6, 14), 'coat', srgb('202123'), both=True, far=False)


def steer(m):
    N = 'steer'
    x = 0.105
    # Outer tubes, with steps where the clamps hold them and a dust seal at the lower end.
    prof = [(0, 0.0215), (0, 0.0255), (0.012, 0.0275), (0.014, 0.0305), (0.030, 0.0305), (0.034, 0.0285), (0.30, 0.0285), (0.31, 0.0268), (0.476, 0.0268), (0.480, 0.0240), (0.480, 0)]
    m.add(N, lathe(W(x, 0.355, 0.026), UP, prof, m.sg(24, 7)), 'brushed', GOLD, both=True)
    for r, h, col in ((0.0205, 0.004, DARK), (0.0110, 0.009, ALU)):
        m.add(N, rod(W(x, 0.834, 0.026), W(x, 0.834 + h, 0.026), r, 18, 0.0012), 'brushed', col, both=True, far=False)
    # Lower part of each tube: a black plastic guard for the sliding surface.
    # Clamps ("yokes")
    for t, h in ((0.645, 0.034), (0.800, 0.024)):
        out = [(-0.142, -0.006), (-0.138, 0.046), (-0.118, 0.064), (-0.090, 0.064), (-0.052, 0.046), (0.052, 0.046), (0.090, 0.064), (0.118, 0.064), (0.138, 0.046), (0.142, -0.006), (0.110, -0.016), (0.040, -0.046), (-0.040, -0.046), (-0.110, -0.016)]
        m.add(N, plate(round_poly(out, 0.016, (1 if m.lod else 2)), W(0, t, 0), (1, 0, 0), FWD, h, 0.004, 2), 'cast', srgb('55575a'))
    m.add(N, rod(W(0, 0.60, 0), W(0, 0.815, 0), 0.026, m.sg(16, 6)), 'cast', DARK)
    m.add(N, bolt(W(0, 0.812, 0), UP, 0.015, 0.011), 'brushed', ALU, far=False)
    for sx in (1, -1):
        for t in (0.645, 0.800):
            for d in (-0.007, 0.007):
                if t < 0.7 or d > 0:
                    m.add(N, bolt(W(sx * 0.139, t + d * (0 if t > 0.7 else 1), 0.046), (sx, 0, 0), 0.0035, 0.004), 'polish', STEEL, far=False)
    # Ignition lock, in front of the centre nut
    m.add(N, lathe(W(0, 0.806, 0.052), UP, [(0, 0.0), (0, 0.019), (0.020, 0.018), (0.024, 0.015), (0.024, 0.0)], 18), 'coat', BLACK, far=False)
    m.add(N, rbox(W(0, 0.842, 0.052), (0.004, 0.026, 0.019), 0.0015, 1, UP, FWD), 'coat', srgb('1c1d1f'), far=False)
    # Handlebar: tapered, thick in the middle
    left = [V(0, 1.113, 1.108), V(0.06, 1.113, 1.108), V(0.125, 1.124, 1.105), V(0.205, 1.164, 1.086), V(0.265, 1.176, 1.062), V(0.345, 1.1755, 1.036), V(0.428, 1.171, 1.008)]
    bar = [p * V(-1, 1, 1) for p in reversed(left[1:])] + left
    m.add(N, tube(bar, [0.011, 0.011, 0.0112, 0.012, 0.0142, 0.0143, 0.0143, 0.0143, 0.0142, 0.012, 0.0112, 0.011, 0.011], m.sg(14, 5), m.sg(56, 13)), 'coat', srgb('3b3d40'))
    # Risers and bar clamps
    for sx in (1, -1):
        p = V(sx * 0.045, 1.113, 1.108)
        m.add(N, rod(W(sx * 0.045, 0.808, 0.0) + V(0, 0, -0.006), p - V(0, 0.008, 0), 0.0165, m.sg(18, 6), 0.002), 'cast', srgb('7b7d80'))
        m.add(N, rbox(p + V(0, 0.002, 0), (0.030, 0.042, 0.050), 0.007, 1, (0, 1, 0.1), (0, -0.1, 1)), 'cast', srgb('7b7d80'))
        for d in (-0.018, 0.018):
            m.add(N, rod(p + V(0, 0.022, d), p + V(0, 0.0275, d), 0.0042, 8, 0.0008), 'polish', STEEL, far=False)
    # Grips, bar ends
    g0, g1 = left[5] + (left[4] - left[5]) * 0.55, left[6]
    d = unit(g1 - g0)
    L = np.linalg.norm(g1 - g0)
    prof = [(0, 0.0143), (0, 0.0205), (0.004, 0.0215), (0.008, 0.0205), (0.010, 0.0170)]
    k = 8
    for i in range(k):
        a = 0.012 + (L - 0.022) * i / k
        w = (L - 0.022) / k
        prof += [(a, 0.0166), (a + w * 0.22, 0.0178), (a + w * 0.78, 0.0178)]
    prof += [(L - 0.006, 0.0195), (L - 0.001, 0.0195), (L, 0.0150)]
    if m.lod:
        prof = [(0, 0.0143), (0, 0.0177), (L, 0.0177), (L, 0.0143)]
    m.add(N, lathe(g0, d, prof, m.sg(18, 6), sharp=50), 'rubber', srgb('262728'), both=True)
    m.add(N, lathe(g1, d, [(0, 0.012), (0, 0.0175), (0.004, 0.0185), (0.020, 0.0175), (0.024, 0.014), (0.024, 0.0)], m.sg(16, 5)), 'brushed', srgb('6d6f72'), both=True)
    m.grip = (g0 + g1) / 2 - d * 0.004
    m.grip_dir = d
    # Switch blocks with buttons
    s0 = g0 - d * 0.020
    back = unit(np.cross(d, (0, 1, 0)))  # towards the rider or away, fixed below
    back = back if back[2] < 0 else -back
    for sx in (1, -1):
        def pl(p, surf='coat', tint=BLACK, far=True):
            m.add(N, p if sx > 0 else p.flipped(), surf, tint, far=far)
        pl(rbox(s0 + back * 0.006, (0.046, 0.044, 0.034), 0.008, 1, (0, 1, 0), d), tint=srgb('26282a'))
        pl(rbox(s0 + back * 0.026 + V(0, 0.002, 0), (0.012, 0.032, 0.030), 0.004, 1, (0, 1, 0), d), tint=srgb('1e1f21'))
        fr = s0 + back * 0.032
        if sx > 0:
            pl(rbox(fr + V(0, 0.010, 0), (0.007, 0.006, 0.016), 0.002, 1, (0, 1, 0), d), 'gloss', srgb('8d9094'), False)
            pl(rbox(fr + V(0, -0.003, 0) + back * 0.003, (0.012, 0.0075, 0.013), 0.003, 1, (0, 1, 0), d), 'gloss', srgb('55585c'), False)
            pl(rod(fr + V(0, -0.012, 0), fr + V(0, -0.012, 0) + back * 0.006, 0.0050, 10, 0.001), 'gloss', srgb('b3782a'), False)
        else:
            pl(rbox(fr + V(0, 0.009, 0), (0.009, 0.010, 0.018), 0.003, 1, (0, 1, 0), d), 'gloss', RED, False)
            pl(rod(fr + V(0, -0.009, 0), fr + V(0, -0.009, 0) + back * 0.005, 0.0062, 12, 0.001), 'gloss', srgb('8d9094'), False)
    # Lever perches with their fluid pots
    pv = m.lever_pivot = left[4] + V(-0.018, -0.004, 0.038)
    m.add(N, rbox((pv + left[4] - V(0.018, 0, 0)) / 2, (0.030, 0.026, 0.056), 0.007, 1, (0, 1, 0), (0, 0, 1)), 'coat', srgb('3a3c3e'), both=True)
    m.add(N, tube([left[4] - V(0.030, 0, 0), left[4] - V(0.008, 0, 0)], 0.0195, m.sg(16, 5)), 'coat', srgb('3a3c3e'), both=True)
    # Front brake: master cylinder and reservoir on the right
    mc = pv * V(-1, 1, 1)
    m.add(N, rod(mc + V(0.004, 0.0, 0.004), mc + V(0.060, -0.010, 0.022), 0.0125, 14, 0.002), 'cast', srgb('55575a'), far=False)
    pot = mc + V(0.022, 0.030, 0.012)
    m.add(N, lathe(pot, (0, 1, 0), [(0, 0), (0, 0.019), (0.002, 0.0215), (0.028, 0.0225), (0.0285, 0.0245), (0.037, 0.0245), (0.039, 0.0225), (0.039, 0)], m.sg(22, 6)), 'coat', srgb('2a2c2e'))
    m.add(N, rod(pot - V(0, 0.020, 0), pot, 0.007, 10), 'cast', srgb('55575a'), far=False)
    m.add(N, rod(pot + V(0, 0.010, -0.0205), pot + V(0, 0.010, -0.0235), 0.0055, 10, 0.0008), 'gloss', srgb('9a8c5c'), far=False)
    # Hoses and cables: they draw the eye in the first-person view
    m.add(N, tube([mc + V(0.060, -0.010, 0.022), V(-0.145, 1.140, 1.150), V(-0.075, 1.075, 1.215), W(-0.045, 0.72, 0.075), W(-0.060, 0.56, 0.050), W(-0.074, 0.42, 0.012)], 0.0040, 7, 34), 'coat', srgb('1d1e20'), far=False)
    m.add(N, tube([pv + V(-0.004, 0, 0.006), V(0.150, 1.150, 1.150), V(0.085, 1.080, 1.200), W(0.050, 0.70, 0.050), V(0.070, 0.93, 1.14)], 0.0036, 7, 30), 'coat', srgb('1d1e20'), far=False)
    m.add(N, tube([s0 - d * 0.02 + V(0, -0.016, 0.004), V(0.160, 1.120, 1.120), V(0.095, 1.075, 1.165), W(0.030, 0.71, 0.055)], 0.0052, 7, 26), 'coat', srgb('1d1e20'), both=True, far=False)
    m.add(N, tube([(s0 - d * 0.024) * V(-1, 1, 1) + V(0, -0.012, 0.012), V(-0.170, 1.115, 1.130), V(-0.110, 1.060, 1.150), V(-0.075, 1.000, 1.12)], 0.0030, 6, 24), 'coat', srgb('1d1e20'), far=False)
    # Hand guards: a bent shield on an alloy bar from the bar end to the clamp
    e = g1 + d * 0.012
    m.add(N, tube([e, e + V(0.012, 0, 0.030), V(0.425, 1.170, 1.092), V(0.340, 1.168, 1.130), V(0.255, 1.160, 1.126), V(0.215, 1.158, 1.095)], 0.0065, m.sg(8, 4), m.sg(26, 7), flat=1.5), 'brushed', srgb('6d6f72'), both=True)
    rows = []
    for dy, lean, sc in ((-0.052, -0.010, 0.93), (-0.028, 0.004, 0.99), (0.0, 0.010, 1.0), (0.032, 0.004, 0.98), (0.066, -0.016, 0.90)):
        r = []
        for px, py, pz in ((0.222, 1.158, 1.122), (0.262, 1.163, 1.146), (0.330, 1.167, 1.148), (0.400, 1.169, 1.124), (0.444, 1.170, 1.078), (0.462, 1.170, 1.030)):
            r.append(V(0.34 + (px - 0.34) * sc, py + dy * (1 - 0.30 * abs((px - 0.31) / 0.15) ** 2 * (1.7 if px > 0.31 else 0.9)), pz + lean))
        rows.append(r)
    m.add(N, panel(rows, m.sg(12, 4), m.sg(20, 6), 0.004, 0.008, back=True, towards=(0.2, 0, 1)), 'coat', srgb('232527'), both=True)
    # Mirrors
    mirror(m, N)
    # Dash: a tilted colour screen in a slim housing with a hood
    n = m.dash_n = unit(V(0, 0.42, -0.90))
    c = m.dash_c = V(0, 1.192, 1.196)
    u = np.cross((1, 0, 0), n)
    u = u if u[1] > 0 else -u
    out = round_poly([(-0.100, -0.058), (0.100, -0.058), (0.108, 0.050), (0.096, 0.064), (-0.096, 0.064), (-0.108, 0.050)], 0.012, (1 if m.lod else 3))
    m.add(N, plate(out, c - n * 0.014, np.cross(u, n), u, 0.024, 0.004), 'coat', srgb('242628'))
    m.add(N, plate(round_poly([(-0.090, -0.050), (0.090, -0.050), (0.090, 0.054), (-0.090, 0.054)], 0.006, 2), c - n * 0.0025, np.cross(u, n), u, 0.003, 0.001), 'gloss', srgb('0c0d0e'), far=False)
    q = [c + V(sx * 0.080, 0, 0) + u * (sy * 0.045 + 0.003) + n * 0.0003 for sx, sy in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
    s = Part(q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    fn = np.cross(q[1] - q[0], q[2] - q[0])
    if fn @ n < 0:
        s = Part(q, [(3, 2, 1, 0)], [[(0, 1), (1, 1), (1, 0), (0, 0)]])
    m.add(N, s, mat='dash_screen')
    m.add(N, rbox((c + W(0, 0.80, 0.055)) / 2 - n * 0.018, (0.055, 0.115, 0.012), 0.004, 1, c - W(0, 0.80, 0.055) - n * 0.02, n), 'cast', DARK)


def mirror(m, N):
    c = V(0.405, 1.385, 1.078)
    n = unit(V(-0.30, 0.10, -0.95))
    ax = unit(np.cross((0, 1, 0), n))
    ax = ax if ax[0] > 0 else -ax
    ay = unit(np.cross(n, ax))
    ay = ay if ay[1] > 0 else -ay
    out = round_poly([(-0.084, -0.034), (-0.060, -0.050), (0.070, -0.044), (0.090, -0.012), (0.084, 0.040), (0.050, 0.052), (-0.070, 0.046), (-0.090, 0.014)], 0.026, (1 if m.lod else 3))
    # Housing: rings from the glass's rim to a rounded back
    rings = []
    for depth, sc in ((0.000, 0.94), (0.0, 0.985), (-0.003, 1.0), (-0.012, 0.99), (-0.024, 0.90), (-0.033, 0.70), (-0.038, 0.36)):
        rings.append([c + ax * q[0] * sc + ay * q[1] * sc + n * depth for q in out])
    m.add(N, loft(rings, True, 50), 'coat', srgb('242628'), both=True)
    g = [c + ax * q[0] * 0.93 + ay * q[1] * 0.93 + n * 0.0012 for q in out]
    f = Part(g, [tuple(range(len(g)))])
    if np.cross(g[1] - g[0], g[2] - g[0]) @ n < 0:
        f = f.inside_out()
    m.add(N, f, mat='mirror', both=True)
    m.add(N, tube([V(0.208, 1.166, 1.085), V(0.212, 1.205, 1.086), V(0.250, 1.275, 1.096), V(0.330, 1.345, 1.110), V(0.392, 1.378, 1.108)], [0.0085, 0.0062, 0.0058, 0.0058, 0.0075], m.sg(9, 4), m.sg(20, 5)), 'coat', srgb('2a2c2e'), both=True)
    m.add(N, rod(V(0.209, 1.180, 1.085), V(0.210, 1.194, 1.085), 0.0095, 6), 'brushed', DARK, both=True, far=False)
    m.add(N, tube([V(0.196, 1.160, 1.088), V(0.224, 1.169, 1.078)], 0.0170, m.sg(14, 5)), 'coat', srgb('2a2c2e'), both=True)


def lever(m, node, sx):
    pv = m.lever_pivot
    pts = [pv, pv + V(0.030, -0.003, 0.014), pv + V(0.075, -0.004, 0.006), pv + V(0.125, -0.005, -0.012), pv + V(0.160, -0.004, -0.018), pv + V(0.172, -0.004, -0.018)]
    a = tube(pts, [0.0085, 0.0075, 0.0062, 0.0058, 0.0062, 0.0085], m.sg(10, 4), m.sg(22, 6), flat=1.35, hint=(0, 0, 1))
    b = rod(pv - V(0, 0.011, 0), pv + V(0, 0.011, 0), 0.0085, m.sg(12, 5), 0.0015)
    for p, t in ((a, srgb('9fa1a3')), (b, STEEL)):
        m.add(node, p if sx > 0 else p.flipped(), 'brushed', t)


# ---------------------------------------------------------------- engine

def engine(m):
    N = 'frame'
    lean = math.radians(13)
    L, Lf = V(0, math.cos(lean), math.sin(lean)), V(0, -math.sin(lean), math.cos(lean))
    base = V(0, 0.555, 0.855)

    def E(x, a, b):
        return base + L * a + Lf * b + V(x, 0, 0)
    zy = ((0, 0, 1), (0, 1, 0))
    # Crankcase and gearbox, one outline; ribs along the split line.
    case = [(0.595, 0.385), (0.580, 0.500), (0.625, 0.590), (0.745, 0.610), (0.775, 0.575), (0.950, 0.575), (1.005, 0.520), (1.005, 0.415), (0.945, 0.330), (0.690, 0.312)]
    m.add(N, plate(round_poly(case, 0.030, (1 if m.lod else 2)), (0, 0, 0), *zy, 0.262, 0.010, 2), 'cast', ENGINE)
    m.add(N, plate(round_poly([(0.570, 0.440), (0.572, 0.462), (1.014, 0.474), (1.014, 0.452)], 0.004, 1), (0, 0, 0), *zy, 0.276, 0.003), 'cast', srgb('6a6b6c'))
    for i in range(6):
        z = 0.70 + i * 0.043
        m.add(N, rbox((0, 0.310, z), (0.190, 0.026, 0.006), 0.002, 1), 'cast', ENGINE, far=False)
    # Cylinder block with the ribs of a water jacket, head, cam cover
    m.add(N, rbox(E(0, 0.062, 0), (0.256, 0.135, 0.158), 0.012, 1, L, Lf), 'cast', srgb('a2a4a6'))
    for i in range(5):
        m.add(N, rbox(E(0, 0.018 + i * 0.022, 0), (0.268, 0.0050, 0.170), 0.0020, 1, L, Lf), 'cast', srgb('b4b6b8'), far=False)
    m.add(N, rbox(E(0, 0.128, 0), (0.276, 0.007, 0.178), 0.002, 1, L, Lf), 'brushed', srgb('8b8d8f'))
    m.add(N, rbox(E(0, 0.172, 0), (0.272, 0.080, 0.172), 0.014, 1, L, Lf), 'cast', srgb('a2a4a6'))
    m.add(N, rbox(E(0, 0.240, 0), (0.262, 0.060, 0.150), 0.020, 1, L, Lf, taper=(0.95, 0.86)), 'cast', srgb('5c5e61'))
    for x in (0.115, -0.115, 0.0):
        for b in (-0.066, 0.066):
            m.add(N, bolt(E(x, 0.226, b * 1.12), L, 0.006, 0.010), 'polish', STEEL, far=False)
    # Cam chain tunnel cover on the right, round plugs on the left of the head
    m.add(N, plate(round_poly([(-0.050, 0.0), (0.045, 0.0), (0.052, 0.195), (-0.052, 0.195)], 0.014, 2), E(-0.137, 0.010, 0), Lf, L, 0.012, 0.004), 'cast', srgb('8d8f91'))
    for b in (-0.034, 0.034):
        m.add(N, lathe(E(0.134, 0.205, b), (1, 0, 0), [(0, 0.021), (0.006, 0.021), (0.009, 0.017), (0.009, 0.010), (0.006, 0.008), (0.006, 0)], 16), 'cast', srgb('8d8f91'), far=False)
    # Side covers. Right: clutch (large round) flowing into the gearbox. Left: generator and sprocket cover.
    def cover(sx, pts, thick, tint, rr=0.030):
        p = plate(round_poly(pts, rr, (1 if m.lod else 3) // 2 + 1), (0.131 + thick / 2, 0, 0), *zy, thick, 0.008, 1 if m.lod else 2)
        m.add(N, p if sx > 0 else p.flipped(), 'cast', tint)

    def dome(sx, z, y, r, x0, h, tint, rim=True):
        prof = [(0, r), (h * 0.45, r), (h * 0.72, r * 0.965), (h * 0.90, r * 0.90), (h, r * 0.80), (h, r * 0.62), (h * 0.90, r * 0.58), (h * 0.90, 0)]
        m.add(N, lathe((sx * x0, y, z), (sx, 0, 0), prof, m.sg(36, 10), sharp=40), 'cast', tint)
        if rim and not m.lod:
            for i in range(9):
                a = i * 2 * math.pi / 9 + 0.2
                q = V(sx * x0, y + (r + 0.004) * math.cos(a), z + (r + 0.004) * math.sin(a))
                m.add(N, rod(q, q + V(sx * h * 0.42, 0, 0), 0.0085, 6), 'cast', tint)
                m.add(N, bolt(q + V(sx * h * 0.42, 0, 0), (sx, 0, 0), 0.0042, 0.004), 'polish', STEEL)
    cover(-1, [(0.610, 0.395), (0.612, 0.520), (0.690, 0.575), (0.830, 0.560), (0.965, 0.545), (0.985, 0.440), (0.930, 0.350), (0.700, 0.330)], 0.022, COVER)
    dome(-1, 0.735, 0.450, 0.084, 0.150, 0.036, COVER)
    dome(-1, 0.925, 0.470, 0.043, 0.150, 0.026, COVER)
    cover(1, [(0.780, 0.380), (0.770, 0.520), (0.840, 0.562), (0.960, 0.548), (0.990, 0.450), (0.940, 0.355), (0.830, 0.345)], 0.020, COVER)
    dome(1, 0.880, 0.452, 0.076, 0.148, 0.038, COVER)
    cover(1, [(0.590, 0.360), (0.590, 0.480), (0.640, 0.500), (0.740, 0.485), (0.752, 0.400), (0.700, 0.350)], 0.030, DARK, 0.022)
    # Oil filter, oil cooler lines, starter, water pump and its hoses
    m.add(N, lathe((0.050, 0.400, 0.995), (0, -0.1, 1), [(0, 0.034), (0.052, 0.034), (0.060, 0.030), (0.062, 0.016), (0.062, 0)], m.sg(20, 6)), 'gloss', srgb('1c1d1f'))
    m.add(N, rod((0.075, 0.635, 0.735), (-0.070, 0.635, 0.735), 0.030, m.sg(18, 6), 0.004), 'cast', srgb('4c4e51'))
    m.add(N, tube([(-0.165, 0.500, 0.945), (-0.176, 0.540, 0.985), (-0.170, 0.590, 1.045), (-0.150, 0.600, 1.095)], 0.0135, m.sg(12, 5), m.sg(16, 5)), 'rubber', srgb('232425'))
    m.add(N, tube([E(0.120, 0.190, 0.06), E(0.130, 0.200, 0.12), (0.140, 0.775, 1.050), (0.140, 0.775, 1.100)], 0.0135, m.sg(12, 5), m.sg(14, 5)), 'rubber', srgb('232425'))
    # Throttle bodies and the airbox under the tank
    for x in (0.056, -0.056):
        m.add(N, rod(E(x, 0.175, -0.082), E(x, 0.205, -0.160), 0.027, m.sg(18, 5), 0.003), 'cast', srgb('505255'))
        m.add(N, lathe(E(x, 0.177, -0.088), E(x, 0.205, -0.160) - E(x, 0.175, -0.082), [(0.012, 0.027), (0.012, 0.031), (0.020, 0.031), (0.020, 0.027)], 18), 'polish', STEEL, far=False)
    m.add(N, rbox((0, 0.760, 0.690), (0.170, 0.110, 0.130), 0.016, 1), 'coat', srgb('1f2022'))
    # Front sprocket's hidden, but the gear lever and its linkage show on the left
    m.add(N, tube([(0.176, 0.385, 0.640), (0.186, 0.360, 0.670), (0.196, 0.352, 0.735), (0.200, 0.352, 0.745)], 0.0055, m.sg(8, 4), m.sg(12, 4)), 'brushed', ALU)
    m.add(N, rod((0.196, 0.352, 0.742), (0.236, 0.352, 0.742), 0.0085, m.sg(12, 5), 0.002), 'rubber', RUBBER)
    # Brake pedal on the right
    m.add(N, tube([(-0.172, 0.345, 0.560), (-0.196, 0.332, 0.620), (-0.205, 0.330, 0.700), (-0.212, 0.334, 0.730)], 0.0060, m.sg(8, 4), m.sg(12, 4), flat=1.5), 'brushed', ALU)
    m.add(N, rbox((-0.222, 0.338, 0.738), (0.038, 0.010, 0.026), 0.003, 1), 'brushed', ALU)
    # Skid plate: bent aluminium with a raised middle and slots
    rows = []
    for z, y, w in ((1.075, 0.440, 0.105), (1.055, 0.330, 0.120), (0.995, 0.245, 0.130), (0.900, 0.215, 0.132), (0.780, 0.212, 0.128), (0.650, 0.222, 0.115)):
        n = unit(V(0, -1, max(0, (z - 0.93) * 9)))
        rows.append([V(x * w, y, z) - n * h for x, h in ((-1.16, 0.070), (-1.08, 0.030), (-0.88, 0.004), (-0.35, 0.0), (0, 0.0), (0.35, 0.0), (0.88, 0.004), (1.08, 0.030), (1.16, 0.070))])
    m.add(N, panel(rows, m.sg(18, 6), m.sg(22, 6), 0.003, 0.004, back=True, towards=(0, -1, 0.4), sharp=45), 'brushed', srgb('b4b6b8'))
    # Radiator: core, side tanks, cap, fan ring behind, guard
    c = V(0, 0.665, 1.118)
    n = unit(V(0, -0.10, 1))
    up = unit(V(0, 1, 0.10))
    core = rbox(c, (0.270, 0.225, 0.030), 0, 1, up, n)

    def fins(p):
        return (p[0] * 9.0, 0.12 + 0.76 * ((p - c) @ up / 0.225 + 0.5))
    m.add(N, core, 'fins', srgb('6a6c6e'), uv=fins)
    for sx in (1, -1):
        m.add(N, rbox(c + V(sx * 0.147, 0, 0), (0.030, 0.232, 0.042), 0.008, 1, up, n), 'coat', srgb('2c2e30'))
    for sy in (1, -1):
        m.add(N, rbox(c + up * sy * 0.115, (0.300, 0.012, 0.040), 0.003, 1, up, n), 'coat', srgb('2c2e30'))
    if not m.lod:
        for i in range(7):
            m.add(N, rod(c + n * 0.024 + up * (-0.10 + i * 0.0333) + V(-0.150, 0, 0), c + n * 0.024 + up * (-0.10 + i * 0.0333) + V(0.150, 0, 0), 0.0022, 5), 'coat', srgb('2c2e30'))
        for x in (-0.13, -0.045, 0.045, 0.13):
            m.add(N, rod(c + n * 0.026 + up * -0.112 + V(x, 0, 0), c + n * 0.026 + up * 0.112 + V(x, 0, 0), 0.0026, 5), 'coat', srgb('2c2e30'))
    # Horn
    m.add(N, lathe((0.060, 0.815, 1.205), (0, -0.2, 1), [(-0.018, 0), (-0.018, 0.018), (-0.004, 0.034), (0.004, 0.034), (0.006, 0.028), (0.002, 0.010), (0.004, 0)], 20), 'gloss', srgb('1c1d1f'), far=False)


def exhaust(m):
    N = 'frame'

    def heat(p):
        """Steel that has been hot: straw and blue near the head, plain further down."""
        t = np.clip((p[1] - 0.44) / 0.24, 0, 1)
        return tuple(np.array(srgb('a79f93')) * (1 - t) + np.array(srgb('9a7f63')) * t)
    for sx in (1, -1):
        x = sx * 0.056
        m.add(N, tube([(x, 0.702, 0.962), (x, 0.694, 1.020), (x, 0.640, 1.066), (x, 0.520, 1.074), (x * 0.98, 0.390, 1.058), (x * 0.85, 0.300, 1.000), (x * 0.6 - 0.02, 0.262, 0.920), (-0.050 + x * 0.2, 0.258, 0.830)], 0.0195, m.sg(14, 6), m.sg(38, 9)), 'brushed', heat)
        m.add(N, lathe((x, 0.702, 0.945), (0, -0.12, 1), [(0, 0.030), (0.012, 0.031), (0.014, 0.027), (0.026, 0.0245), (0.028, 0.0195)], 18), 'brushed', STEEL, far=False)
    m.add(N, tube([(-0.052, 0.258, 0.850), (-0.062, 0.256, 0.780), (-0.092, 0.258, 0.700), (-0.128, 0.282, 0.600), (-0.150, 0.350, 0.500), (-0.170, 0.440, 0.400), (-0.182, 0.500, 0.325)],
                  [0.030, 0.034, 0.027, 0.0235, 0.0235, 0.0235, 0.025], m.sg(16, 6), m.sg(30, 8)), 'brushed', srgb('a39c91'))
    # Silencer: a rounded-triangle can that swells and is cut off at a slant
    a, b = V(-0.183, 0.500, 0.330), V(-0.203, 0.722, -0.185)
    d = unit(b - a)
    L = np.linalg.norm(b - a)
    u = unit(np.cross(d, (1, 0, 0)))
    u = u if u[1] > 0 else -u
    w = np.cross(d, u)
    w = w if w[0] < 0 else -w
    k = m.sg(28, 8)

    def ring(t, sc, slant=0.0, sx=1.0):
        out = []
        for i in range(k):
            f = i * 2 * math.pi / k
            r = 1 + 0.07 * math.cos(3 * f + 0.3)
            pu, pw = 0.061 * sc * r * math.cos(f), 0.049 * sc * sx * r * math.sin(f)
            out.append(a + d * (t * L + pu * slant) + u * pu + w * pw)
        return out
    # Skin, end cap and front cone are separate so that the seams are sharp
    m.add(N, loft([ring(0.0, 0.42), ring(0.05, 0.56), ring(0.11, 0.84), ring(0.145, 0.955), ring(0.16, 0.97)], True, 50), 'brushed', srgb('aaa59c'))
    m.add(N, loft([ring(0.155, 0.985), ring(0.157, 1.0), ring(0.30, 1.03), ring(0.60, 1.05), ring(0.875, 1.03, 0.10), ring(0.878, 1.015, 0.10)], True, 50), 'brushed', srgb('8f9193'))
    m.add(N, loft([ring(0.872, 1.035, 0.10), ring(0.875, 1.055, 0.10), ring(0.925, 1.045, 0.16), ring(0.975, 0.96, 0.24), ring(0.995, 0.84, 0.28), ring(0.998, 0.72, 0.28), ring(0.975, 0.66, 0.28)], True, 45), 'coat', srgb('2a2b2d'))
    e0 = a + d * L * 0.93 + u * 0.004
    m.add(N, lathe(e0, d, [(0.0, 0.0), (0.0, 0.0185), (0.050, 0.0185), (0.052, 0.0205), (0.050, 0.0225), (0.020, 0.0225)], m.sg(20, 7)), 'brushed', srgb('8a857c'))
    m.exhaust_end = a + d * (L + 0.01)
    # Strap and hanger, heat shield with slots over the pipe by the rider's boot
    m.add(N, loft([ring(0.60, 1.055), ring(0.60, 1.09), ring(0.64, 1.09), ring(0.64, 1.055)], False, 30), 'polish', STEEL, far=False)
    m.add(N, plate(round_poly([(-0.018, 0), (0.018, 0), (0.012, 0.105), (-0.012, 0.105)], 0.007, 2), a + d * L * 0.62 + u * 0.055 - w * 0.018, V(0, 0, 1), V(0.32, 1, 0.1), 0.006, 0.0015), 'coat', srgb('2c2e30'))
    rows = []
    for t, sc in ((0.20, 0.72), (0.30, 0.95), (0.45, 1.0), (0.62, 0.95), (0.74, 0.66)):
        r = []
        for f in (-1.0, -0.55, 0, 0.55, 1.0):
            f = f * 0.80 * sc
            r.append(a + d * t * L + u * 0.072 * math.sin(f) * 1.02 + w * (0.064 * math.cos(f) + 0.001))
        rows.append(r)
    m.add(N, panel(rows, m.sg(16, 4), m.sg(10, 4), 0.002, 0.006, towards=(-1, 0, 0)), 'coat', srgb('2a2b2d'))
    p0, p1 = V(-0.158, 0.372, 0.480), V(-0.180, 0.470, 0.365)
    dd = unit(p1 - p0)
    uu = unit(np.cross(dd, (1, 0, 0)))
    rows = [[p0 + (p1 - p0) * t + uu * 0.030 * math.sin(f * 1.2) + V(-0.031 * math.cos(f * 1.2), 0, 0) for f in (-1, -0.5, 0, 0.5, 1)] for t in (0, 0.5, 1)]
    m.add(N, panel(rows, 8, 8, 0.002, 0.005, towards=(-1, 0, 0)), 'coat', srgb('2a2b2d'), far=False)


# ---------------------------------------------------------------- frame, swingarm

def bent(pts, r, m):
    """A path of straight pieces with short bends at the corners, like a tube from a bending machine."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        s, e = b + unit(a - b) * r, b + unit(c - b) * r
        n = 2 if m.lod else 4
        out += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in np.linspace(0, 1, n)]
    return out + [pts[-1]]


def chassis(m):
    N = 'frame'
    s = m.sg(12, 4)
    m.add(N, rod(W(0, 0.665, 0), W(0, 0.785, 0), 0.036, m.sg(20, 6), 0.004), 'coat', FRAME)
    up = [V(0.030, 0.955, 1.165), V(0.142, 0.800, 0.950), V(0.156, 0.715, 0.720), V(0.151, 0.540, 0.590)]
    lo = [V(0.030, 0.880, 1.195), V(0.128, 0.742, 1.040), V(0.157, 0.640, 0.880), V(0.151, 0.560, 0.605)]
    m.add(N, tube(bent(up, 0.05, m), 0.0150, s), 'coat', FRAME, both=True)
    m.add(N, tube(bent(lo, 0.05, m), 0.0135, s), 'coat', FRAME, both=True)
    on = lambda path, i, t: path[i] * (1 - t) + path[i + 1] * t
    for a, b in ((on(up, 0, 0.62), on(lo, 1, 0.05)), (on(up, 1, 0.05), on(lo, 1, 0.15)), (on(up, 1, 0.10), on(lo, 1, 0.92)), (on(up, 1, 0.92), on(lo, 2, 0.06))):
        m.add(N, rod(a, b, 0.0095, m.sg(9, 4)), 'coat', FRAME, both=True)
    # Pivot castings, with the peg brackets
    out = [(0.525, 0.610), (0.640, 0.600), (0.645, 0.500), (0.622, 0.400), (0.612, 0.310), (0.545, 0.285), (0.510, 0.330), (0.535, 0.400), (0.522, 0.500)]
    m.add(N, plate(round_poly(out, 0.022, 1 if m.lod else 2), (0.150, 0, 0), (0, 0, 1), (0, 1, 0), 0.020, 0.004), 'cast', srgb('85888b'), both=True)
    if not m.lod:  # raised edge round a pocket
        c = np.array([0.583, 0.480])
        big = round_poly([c + (np.array(q) - c) * (0.93, 0.95) for q in out], 0.020, 2)
        small = round_poly([c + (np.array(q) - c) * (0.66, 0.80) for q in out], 0.016, 2)
        m.add(N, holed(big, [small], (0.162, 0, 0), (0, 0, 1), (0, 1, 0), 0.007), 'cast', srgb('85888b'), both=True)
    m.add(N, lathe(PIVOT + V(0.160, 0, 0), (1, 0, 0), [(0, 0.026), (0.008, 0.026), (0.010, 0.023), (0.010, 0.014), (0.014, 0.013), (0.014, 0)], m.sg(20, 6)), 'brushed', ALU, both=True)
    # Rear subframe
    m.add(N, tube([(0.146, 0.690, 0.690), (0.128, 0.755, 0.520), (0.124, 0.785, 0.250), (0.100, 0.825, 0.0), (0.070, 0.850, -0.225)], 0.0125, s, m.sg(20, 5)), 'coat', FRAME, both=True)
    m.add(N, tube([(0.150, 0.570, 0.570), (0.108, 0.812, 0.030)], 0.0115, s), 'coat', FRAME, both=True)
    m.add(N, rod((0.126, 0.775, 0.330), (0.132, 0.670, 0.345), 0.0095, m.sg(9, 4)), 'coat', FRAME, both=True, far=False)
    # Spring and damper
    a, b = V(0, 0.735, 0.500), V(0, 0.415, 0.455)
    m.add(N, rod(a, b, 0.017, m.sg(14, 5)), 'polish', CHROME)
    m.add(N, rod(a, a + (b - a) * 0.42, 0.026, m.sg(18, 6), 0.003), 'cast', srgb('66686b'))
    m.add(N, rod(a + (b - a) * 0.86, b, 0.034, m.sg(18, 6), 0.004), 'cast', srgb('66686b'))
    if m.lod:
        m.add(N, rod(a + (b - a) * 0.2, a + (b - a) * 0.88, 0.036, 6), 'gloss', srgb('c9a233'))
    else:
        d = b - a
        u, w = basis(d)
        k = 84
        pts = [a + d * (0.17 + 0.70 * i / k) + (u * math.cos(i * 0.52) + w * math.sin(i * 0.52)) * 0.036 for i in range(k + 1)]
        m.add(N, tube(pts, 0.0058, 6), 'gloss', srgb('c9a233'))
    # Foot pegs: toothed steel on a bracket. The passenger's hang from the subframe.
    peg(m, V(0.176, 0.352, 0.560), 0.092, True)
    peg(m, V(0.166, 0.475, 0.235), 0.075, False)
    out = [(0.300, 0.735), (0.250, 0.735), (0.215, 0.500), (0.222, 0.458), (0.248, 0.458), (0.300, 0.560)]
    win = [] if m.lod else [round_poly([(0.284, 0.715), (0.258, 0.715), (0.236, 0.560), (0.262, 0.560)], 0.008, 2)]
    m.add(N, holed(round_poly(out, 0.014, 2), win, (0.150, 0, 0), (0, 0, 1), (0, 1, 0), 0.010), 'cast', srgb('85888b'), both=True)
    # Side stand, folded up on the left
    m.add(N, tube([(0.158, 0.300, 0.580), (0.172, 0.262, 0.500), (0.176, 0.248, 0.330)], 0.0100, m.sg(10, 4), m.sg(8, 3)), 'coat', srgb('2c2e30'))
    m.add(N, rbox((0.178, 0.246, 0.318), (0.040, 0.008, 0.056), 0.003, 1), 'coat', srgb('2c2e30'))
    # Heel plates
    out = [(0.505, 0.375), (0.420, 0.445), (0.390, 0.560), (0.430, 0.590), (0.520, 0.500), (0.535, 0.400)]
    m.add(N, plate(round_poly(out, 0.018, 2), (0.173, 0, 0), (0, 0, 1), (0, 1, 0), 0.004, 0.001), 'coat', srgb('2a2b2d'), both=True, far=False)


def peg(m, p, L, big):
    N = 'frame'
    w = 0.046 if big else 0.030
    m.add(N, rbox(p + V(-0.004, -0.004, 0), (0.030, 0.030, 0.034), 0.006, 1), 'cast', srgb('8d8f91'), both=True)
    c = p + V(L / 2 + 0.006, 0, 0)
    out = round_poly([(-L / 2, -w * 0.36), (-L / 2 + 0.014, -w / 2), (L / 2, -w / 2), (L / 2, w / 2), (-L / 2 + 0.014, w / 2), (-L / 2, w * 0.36)], 0.007, 2)
    if m.lod:
        m.add(N, rbox(c, (L, 0.014, w), 0, 1), 'brushed', srgb('8b8d8f'), both=True)
        return
    m.add(N, plate(out, c, (1, 0, 0), (0, 0, 1), 0.012, 0.002), 'brushed', srgb('85878a'), both=True)
    if big:
        k = 7
        for i in range(k):
            for z in (-1, 1):
                q = c + V(-L / 2 + 0.016 + i * (L - 0.024) / (k - 1), 0.006, z * (w / 2 - 0.004))
                m.add(N, rod(q, q + V(0, 0.006, 0), 0.0034, 4, r2=0.0012), 'brushed', srgb('85878a'), both=True)
        m.add(N, rbox(c + V(0.004, 0.007, 0), (L * 0.78, 0.008, w * 0.52), 0.003, 1), 'rubber', RUBBER, both=True)
    else:
        m.add(N, rbox(c + V(0, 0.005, 0), (L * 0.92, 0.008, w * 0.86), 0.003, 1), 'rubber', RUBBER, both=True)


def swingarm(m):
    N = 'swingarm'

    def arm(path, sizes):
        p = curve(path, m.sg(16, 5))
        s = curve([V(a, b, 0) for a, b in sizes], len(p))
        rings = []
        tan = np.gradient(p, axis=0)
        for q, t, (w, h, _) in zip(p, tan, s):
            t = unit(t)
            ax = unit(V(1, 0, 0) - t * t[0])
            ay = np.cross(t, ax)
            sec = round_poly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], min(w, h) * 0.30, (1 if m.lod else 2))
            rings.append([q + ax * c[0] + ay * c[1] for c in sec])
        return loft(rings, True, 50)
    al = srgb('a5a7a9')
    left = arm([(0.105, 0.400, 0.590), (0.112, 0.400, 0.480), (0.124, 0.378, 0.300), (0.126, 0.342, 0.110), (0.126, 0.322, 0.0), (0.126, 0.318, -0.062)], [(0.040, 0.058), (0.036, 0.074), (0.030, 0.072), (0.027, 0.054), (0.026, 0.056), (0.026, 0.040)])
    m.add(N, left, 'brushed', al, both=True)
    m.add(N, rod(PIVOT - V(0.128, 0, 0), PIVOT + V(0.128, 0, 0), 0.030, m.sg(20, 6), 0.004), 'cast', al)
    m.add(N, rbox((0, 0.402, 0.400), (0.220, 0.062, 0.070), 0.014, 1), 'cast', al)
    # Axle, adjuster blocks
    m.add(N, rod(AXLE_R - V(0.150, 0, 0), AXLE_R + V(0.150, 0, 0), 0.0115, m.sg(12, 5), 0.002), 'brushed', STEEL)
    for sx in (1, -1):
        m.add(N, bolt(AXLE_R + V(sx * 0.143, 0, 0), (sx, 0, 0), 0.0165, 0.014), 'brushed', ALU)
        m.add(N, rbox(AXLE_R + V(sx * 0.1405, 0, 0), (0.006, 0.040, 0.062), 0.002, 1), 'brushed', srgb('8b8d8f'))
        m.add(N, rod(V(sx * 0.126, 0.318, -0.060), V(sx * 0.126, 0.317, -0.082), 0.0045, 8), 'polish', STEEL, far=False)
    # Rear caliper on its carrier
    c = AXLE_R + V(-0.086, 0.104, 0.048)
    t = unit(V(0, -0.42, 0.90))
    m.add(N, rbox(c, (0.054, 0.050, 0.088), 0.011, 1, np.cross(t, (1, 0, 0)) * -1, t), 'gloss', srgb('8f7a4a'))
    m.add(N, rod(c + V(-0.027, 0, 0), c + V(-0.034, 0, 0), 0.015, 14, 0.002), 'gloss', srgb('8f7a4a'), far=False)
    m.add(N, plate(round_poly([(-0.024, -0.030), (0.060, -0.024), (0.085, 0.085), (0.020, 0.105)], 0.016, 2), AXLE_R + V(-0.1095, 0, 0), (0, 0, 1), (0, 1, 0), 0.007, 0.002), 'cast', srgb('8d8f91'), far=False)
    m.add(N, tube([c + V(-0.012, 0.018, 0.040), (-0.112, 0.460, 0.150), (-0.128, 0.428, 0.300), (-0.120, 0.445, 0.430)], 0.0036, 6, 16), 'coat', srgb('1d1e20'), far=False)
    # Chain
    x = 0.093
    c0, r0, c1, r1 = V(0, 0.32, 0), 0.1045, V(0, 0.418, 0.655), 0.038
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
    # Chain guard
    rows = []
    for z, y in ((0.470, 0.488), (0.300, 0.474), (0.130, 0.452), (-0.030, 0.436), (-0.100, 0.405)):
        rows.append([V(0.080, y + 0.004, z), V(0.096, y + 0.006, z), V(0.108, y, z), V(0.111, y - 0.016, z), V(0.111, y - 0.034, z)])
    m.add(N, panel(rows, m.sg(14, 4), m.sg(9, 4), 0.002, 0.004, back=True, towards=(0.5, 1, 0)), 'coat', srgb('232527'))
    # Hugger
    rows = []
    for a, wd in ((78, 0.80), (60, 0.95), (35, 1.0), (10, 1.0), (-12, 0.92), (-24, 0.74)):
        a = math.radians(a)
        dd = V(0, math.cos(a), math.sin(a))
        rows.append([AXLE_R + V(px * wd, 0, 0) + dd * (0.342 + dr) for px, dr in ((-0.090, -0.050), (-0.086, -0.022), (-0.060, -0.004), (0, 0.003), (0.060, -0.004), (0.076, -0.016), (0.079, -0.030))])
    m.add(N, panel(rows, m.sg(22, 6), m.sg(14, 5), 0.003, 0.007, back=True, towards=(0, 1, 0)), 'coat', srgb('232527'))


# ---------------------------------------------------------------- bodywork

def bodywork(m):
    N = 'frame'
    # Tank: half sections from the middle of the top to the lower edge, front to back.
    sec = [
        (1.105, [(0, 0.985), (0.060, 0.982), (0.118, 0.962), (0.150, 0.915), (0.158, 0.850), (0.150, 0.790)]),
        (1.050, [(0, 1.028), (0.066, 1.024), (0.134, 0.998), (0.176, 0.938), (0.184, 0.860), (0.170, 0.780)]),
        (0.960, [(0, 1.052), (0.068, 1.047), (0.142, 1.018), (0.194, 0.950), (0.200, 0.860), (0.176, 0.770)]),
        (0.860, [(0, 1.046), (0.066, 1.041), (0.134, 1.012), (0.180, 0.945), (0.180, 0.855), (0.160, 0.765)]),
        (0.770, [(0, 1.008), (0.060, 1.004), (0.114, 0.978), (0.146, 0.920), (0.146, 0.840), (0.142, 0.762)]),
        (0.690, [(0, 0.950), (0.052, 0.947), (0.092, 0.926), (0.115, 0.880), (0.124, 0.820), (0.132, 0.758)]),
        (0.615, [(0, 0.884), (0.046, 0.882), (0.080, 0.866), (0.104, 0.838), (0.120, 0.798), (0.130, 0.755)]),
    ]
    rows = [[V(-x, y, z) for x, y in reversed(s[1:])] + [V(x, y, z) for x, y in s] for z, s in sec]
    m.add(N, panel(rows, m.sg(30, 8), m.sg(37, 11), 0.004, 0.014, towards=(0, 1, 0), sharp=60), mat='paint')
    # Black centre strip over the tank, with the filler cap
    strip = []
    for z, w, y in ((1.100, 0.044, 0.992), (1.040, 0.058, 1.0375), (0.950, 0.062, 1.0580), (0.850, 0.052, 1.0480), (0.750, 0.040, 0.9985), (0.660, 0.030, 0.9285)):
        strip.append([V(x * w, y - 0.0065 * x * x - (0.004 if abs(x) == 1 else 0), z) for x in (-1, -0.8, 0, 0.8, 1)])
    m.add(N, panel(strip, m.sg(22, 6), m.sg(12, 4), 0.002, 0.008, towards=(0, 1, 0)), 'coat', srgb('202224'))
    cz = 0.935
    cn = unit(V(0, 1, -0.02))
    cc = V(0, 1.0545, cz)
    m.add(N, lathe(cc, cn, [(0, 0.046), (0.005, 0.0455), (0.0065, 0.043), (0.0065, 0.038), (0.004, 0.037), (0.004, 0.034), (0.008, 0.032), (0.0095, 0.028), (0.0095, 0)], m.sg(32, 10)), 'brushed', srgb('77797c'))
    m.add(N, rbox(cc + cn * 0.0105 - V(0, 0, 0.012), (0.018, 0.004, 0.030), 0.002, 1), 'polish', STEEL, far=False)
    if not m.lod:
        for i in range(6):
            a = i * math.pi / 3 + 0.5
            m.add(N, rod(cc + V(0.0405 * math.cos(a), 0.006, 0.0405 * math.sin(a)), cc + V(0.0405 * math.cos(a), 0.0085, 0.0405 * math.sin(a)), 0.0030, 7), 'polish', STEEL)
    # Knee pads, laid onto the tank where it narrows
    g = surface(rows, 41, 61)
    gn = grid_normals(g)
    if gn[20, 30, 1] < 0:
        gn = -gn
    pad = []
    for i, j0, j1 in ((17, 49, 56), (22, 47, 58), (28, 46.5, 59), (34, 47, 59), (38, 49, 58)):
        r = []
        for j in np.linspace(j0, j1, 5):
            a, b = int(j), min(int(j) + 1, 60)
            r.append(g[i, a] * (1 - j + a) + g[i, b] * (j - a) + gn[i, a] * 0.0035)
        pad.append(r)
    m.add(N, panel(pad, m.sg(14, 4), m.sg(10, 3), 0.001, 0.006, towards=(1, 0, 0)), 'rubber', srgb('26272a'), both=True, far=False)

    # Shroud: from the tank's flank forward and down past the radiator
    sh = [
        [(.150, .985, .855), (.168, 1.000, .960), (.182, 1.004, 1.090), (.188, 1.001, 1.215), (.186, .996, 1.320), (.178, .986, 1.400)],
        [(.188, .952, .842), (.216, .966, .960), (.232, .973, 1.092), (.232, .974, 1.215), (.216, .974, 1.322), (.194, .970, 1.404)],
        [(.208, .902, .835), (.246, .915, .960), (.267, .923, 1.095), (.263, .930, 1.215), (.237, .939, 1.325), (.205, .944, 1.405)],
        [(.196, .862, .866), (.229, .862, .983), (.247, .860, 1.105), (.244, .868, 1.212), (.224, .886, 1.305), (.201, .905, 1.372)],
        [(.186, .802, .925), (.217, .787, 1.020), (.234, .770, 1.112), (.233, .774, 1.200), (.220, .813, 1.274), (.203, .850, 1.330)],
        [(.176, .757, .968), (.203, .722, 1.042), (.220, .690, 1.112), (.220, .688, 1.172), (.213, .740, 1.236), (.200, .800, 1.288)],
    ]
    m.add(N, panel(sh, m.sg(20, 6), m.sg(24, 7), 0.004, 0.014, towards=(1, 0, 0), sharp=24, crease=2), mat='paint', both=True)
    # Black inner skin: closes the gap to the radiator and shows below the paint
    inn = [
        [(.168, .930, .900), (.200, .940, 1.090), (.196, .940, 1.250), (.178, .940, 1.360)],
        [(.172, .800, .930), (.212, .800, 1.090), (.208, .820, 1.230), (.186, .850, 1.320)],
        [(.166, .715, .985), (.200, .680, 1.100), (.200, .700, 1.190), (.182, .770, 1.265)],
        [(.164, .672, 1.030), (.182, .625, 1.085), (.184, .622, 1.145), (.174, .690, 1.200)],
    ]
    m.add(N, panel(inn, m.sg(12, 4), m.sg(14, 4), 0.004, 0.012, back=True, towards=(1, 0, 0)), 'coat', srgb('26282a'), both=True)
    for k in range(3):  # three outlet louvres behind the shroud's lower edge
        o = V(0.186, 0.735 - k * 0.030, 0.975 + k * 0.024)
        m.add(N, rbox(o, (0.010, 0.005, 0.060), 0.002, 1, (0.4, 1, 0), (0.25, 0.1, 1)), 'coat', srgb('1c1d1f'), both=True, far=False)

    # Beak: one long piece from under the headlight, flowing back into the shrouds
    bk = [
        (1.712, 0.040, 0.893, 0.010), (1.670, 0.068, 0.909, 0.018), (1.600, 0.096, 0.932, 0.032), (1.520, 0.126, 0.955, 0.044), (1.440, 0.166, 0.972, 0.048), (1.370, 0.196, 0.984, 0.040)]
    rows = []
    for z, w, y, dr in bk:
        rows.append([V(x * w, y - dr * abs(x) ** 2.2 + (0.007 * (1 - abs(x) / 0.35) if abs(x) < 0.35 else 0), z - max(0, z - 1.6) * 0.30 * x * x) for x in (-1, -0.9, -0.62, -0.30, 0, 0.30, 0.62, 0.9, 1)])
    m.add(N, panel(rows, m.sg(22, 6), m.sg(25, 7), 0.003, 0.010, towards=(0, 1, 0), sharp=60), mat='paint')
    rows = []
    for z, w, y in ((1.690, 0.018, 0.868), (1.640, 0.056, 0.876), (1.560, 0.088, 0.886), (1.460, 0.130, 0.898), (1.360, 0.172, 0.900), (1.300, 0.186, 0.880)):
        rows.append([V(x * w, y + 0.008 * abs(x) ** 2, z) for x in (-1, -0.6, 0, 0.6, 1)])
    m.add(N, panel(rows, m.sg(12, 5), m.sg(12, 4), 0.003, 0.004, back=True, towards=(0, -1, 0)), 'coat', srgb('222426'))

    face(m)
    seat_and_tail(m)


def face_surface():
    """The front of the head: lamps and their black surround lie on it."""
    rows = [
        [(-.186, .972, 1.345), (-.156, .966, 1.432), (-.084, .962, 1.500), (0, .960, 1.522), (.084, .962, 1.500), (.156, .966, 1.432), (.186, .972, 1.345)],
        [(-.183, 1.020, 1.338), (-.153, 1.018, 1.424), (-.082, 1.016, 1.490), (0, 1.016, 1.512), (.082, 1.016, 1.490), (.153, 1.018, 1.424), (.183, 1.020, 1.338)],
        [(-.175, 1.070, 1.325), (-.146, 1.072, 1.404), (-.078, 1.074, 1.466), (0, 1.076, 1.486), (.078, 1.074, 1.466), (.146, 1.072, 1.404), (.175, 1.070, 1.325)],
        [(-.166, 1.118, 1.306), (-.137, 1.124, 1.378), (-.073, 1.128, 1.434), (0, 1.130, 1.452), (.073, 1.128, 1.434), (.137, 1.124, 1.378), (.166, 1.118, 1.306)],
    ]
    return surface(rows, 49, 97)


def face(m):
    N = 'frame'
    F = face_surface()
    nF = grid_normals(F)
    if nF[24, 48, 2] < 0:
        nF = -nF

    def on(s, t, lift=0.0):
        """s: -1..1 across, t: 0..1 up."""
        j, i = (s + 1) / 2 * 96, t * 48
        j0, i0 = min(int(j), 95), min(int(i), 47)
        a, b = j - j0, i - i0
        bl = lambda g: (g[i0, j0] * (1 - a) + g[i0, j0 + 1] * a) * (1 - b) + (g[i0 + 1, j0] * (1 - a) + g[i0 + 1, j0 + 1] * a) * b
        return bl(F) + unit(bl(nF)) * lift
    m.add(N, panel(F[::(12 if m.lod else 4), ::(12 if m.lod else 4)], raw=True, thick=0.003, roll=0.008, towards=(0, 0, 1)), 'gloss', srgb('17181a'))

    def quad(c, nu, nv, lift, bow=0.0):
        """Four-cornered patch on the face; c = corners (s, t): inner low, outer low, outer high, inner high."""
        c = [np.array(q, float) for q in c]
        g = []
        for i in range(nu):
            b = i / (nu - 1)
            r = []
            for j in range(nv):
                a = j / (nv - 1)
                q = (c[0] * (1 - a) + c[1] * a) * (1 - b) + (c[3] * (1 - a) + c[2] * a) * b
                r.append(on(q[0], q[1], lift + bow * math.sin(math.pi * a) * math.sin(math.pi * b)))
            g.append(r)
        return np.array(g)
    lo = m.lod
    for sx in (1, -1):
        def C(*c):
            q = [(s * sx, t) for s, t in c]
            return q
        # A dark bowl, rising outwards; the running light is its upper edge, two square lenses sit below
        bowl = ((0.055, 0.24), (0.60, 0.40), (0.68, 0.86), (0.075, 0.55))
        m.add(N, panel(quad(C(*bowl), 4 if lo else 6, 4 if lo else 10, 0.0030), raw=True, thick=0.002, roll=0.004, towards=(0, 0, 1)), 'polish', srgb('4b4f54'))

        def part(a0, a1, b0, b1):
            """A piece of the bowl: a along it, b up it, both 0..1."""
            q = [np.array(p) for p in bowl]
            at = lambda a, b: (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[3] * (1 - a) + q[2] * a) * b
            return C(at(a0, b0), at(a1, b0), at(a1, b1), at(a0, b1))
        m.add(N, panel(quad(part(0.03, 0.98, 0.83, 0.97), 3, 4 if lo else 10, 0.0068), raw=True, thick=0.002, roll=0.004, towards=(0, 0, 1)), mat='headlight')
        for a0, a1 in ((0.10, 0.44), (0.53, 0.84)):
            m.add(N, panel(quad(part(a0 - 0.025, a1 + 0.025, 0.09, 0.73), 3, 4, 0.0055), raw=True, thick=0.002, roll=0.003, towards=(0, 0, 1)), 'polish', srgb('a9adb2'), far=False)
            m.add(N, panel(quad(part(a0, a1, 0.15, 0.67), 3 if lo else 5, 3 if lo else 6, 0.0075, 0.006), raw=True, thick=0.002, roll=0.003, towards=(0, 0, 1), sharp=60), mat='headlight')
    m.light = on(0, 0.4, 0.01)
    # Painted cheeks on both sides of the lamps, running back
    ck = [
        [(.150, .966, 1.446), (.182, .972, 1.372), (.203, .982, 1.290), (.208, .986, 1.205)],
        [(.152, 1.020, 1.436), (.184, 1.026, 1.358), (.203, 1.030, 1.275), (.207, 1.018, 1.200)],
        [(.147, 1.075, 1.415), (.178, 1.082, 1.338), (.196, 1.075, 1.262), (.203, 1.045, 1.200)],
        [(.136, 1.128, 1.385), (.166, 1.132, 1.312), (.185, 1.112, 1.248), (.198, 1.066, 1.200)],
    ]
    m.add(N, panel(ck, m.sg(12, 4), m.sg(16, 5), 0.004, 0.012, back=True, towards=(1, 0, 0), sharp=60), mat='paint', both=True)
    # Cockpit shelf behind the screen: closes the view down into the front from the rider's eye
    sf = [
        [(-.140, 1.122, 1.360), (-.080, 1.136, 1.425), (0, 1.138, 1.444), (.080, 1.136, 1.425), (.140, 1.122, 1.360)],
        [(-.160, 1.110, 1.315), (-.090, 1.120, 1.370), (0, 1.120, 1.385), (.090, 1.120, 1.370), (.160, 1.110, 1.315)],
        [(-.176, 1.084, 1.262), (-.105, 1.080, 1.300), (0, 1.075, 1.312), (.105, 1.080, 1.300), (.176, 1.084, 1.262)],
        [(-.188, 1.040, 1.215), (-.118, 1.000, 1.262), (0, 0.990, 1.275), (.118, 1.000, 1.262), (.188, 1.040, 1.215)],
    ]
    m.add(N, panel(sf, m.sg(12, 4), m.sg(18, 5), 0.003, 0.004, back=True, towards=(0, 1, -0.4)), 'coat', srgb('202224'))
    # Screen
    sc = [
        [(-.158, 1.112, 1.352), (-.142, 1.112, 1.392), (-.078, 1.114, 1.446), (0, 1.115, 1.466), (.078, 1.114, 1.446), (.142, 1.112, 1.392), (.158, 1.112, 1.352)],
        [(-.182, 1.200, 1.292), (-.160, 1.204, 1.336), (-.088, 1.208, 1.388), (0, 1.210, 1.406), (.088, 1.208, 1.388), (.160, 1.204, 1.336), (.182, 1.200, 1.292)],
        [(-.182, 1.300, 1.226), (-.158, 1.306, 1.268), (-.086, 1.312, 1.314), (0, 1.314, 1.330), (.086, 1.312, 1.314), (.158, 1.306, 1.268), (.182, 1.300, 1.226)],
        [(-.156, 1.385, 1.176), (-.134, 1.400, 1.206), (-.074, 1.418, 1.240), (0, 1.424, 1.252), (.074, 1.418, 1.240), (.134, 1.400, 1.206), (.156, 1.385, 1.176)],
    ]
    m.add(N, panel(sc, m.sg(18, 5), m.sg(24, 7), 0.003, 0.004, back=False, towards=(0, 0.3, 1), sharp=60), mat='glass')
    m.screen = surface(sc, 40, 41)
    # Frame of the screen: two arms and a cross bar with screws
    S = m.screen
    for sx in (1, -1):
        j = 20 + sx * 11
        pts = [S[2, j] + V(0, -0.002, -0.010), S[10, j] + V(0, 0, -0.012), S[19, j] + V(0, 0, -0.012)]
        m.add(N, tube([V(sx * 0.090, 1.085, 1.330)] + pts, 0.0065, m.sg(8, 4), m.sg(12, 4), flat=1.5, hint=(1, 0, 0)), 'coat', srgb('232527'))
        for i in (5, 17):
            q = S[i, j]
            nn = unit(V(sx * 0.35, 0.45, 0.85))
            m.add(N, lathe(q + nn * 0.001, nn, [(-0.012, 0.007), (0.001, 0.0085), (0.004, 0.0070), (0.005, 0.0040), (0.005, 0)], 12), 'coat', srgb('1d1e20'), far=False)
    m.add(N, tube([S[17, 20 - 11] + V(0, 0, -0.016), S[17, 20] + V(0, 0, -0.030), S[17, 31] + V(0, 0, -0.016)], 0.0050, m.sg(8, 4), m.sg(14, 4)), 'coat', srgb('232527'))
    # Power socket on the shelf
    m.add(N, lathe((0.130, 1.098, 1.290), (-0.2, 0.9, -0.5), [(-0.004, 0.014), (0.006, 0.014), (0.008, 0.012), (0.008, 0)], 16), 'coat', srgb('17181a'), far=False)
    # Front indicators on short stalks
    indicator(m, V(0.190, 0.945, 1.400), V(0.262, 0.945, 1.392), 1)


def indicator(m, a, b, facing):
    N = 'frame'
    m.add(N, tube([a, b], 0.0070, m.sg(8, 4)), 'rubber', srgb('232425'), both=True)
    d = unit(b - a)
    fw = V(0, 0, facing)
    c = b + d * 0.030

    def body(depths):
        rings = []
        for z, sc in depths:
            o = round_poly([(-0.036, -0.012), (0.030, -0.015), (0.038, 0.0), (0.030, 0.015), (-0.036, 0.012)], 0.008, (1 if m.lod else 2))
            rings.append([c + d * q[0] * sc + V(0, 1, 0) * q[1] * sc + fw * z for q in o])
        return loft(rings, True, 50)
    m.add(N, body([(-0.022, 0.45), (-0.018, 0.72), (-0.008, 0.95), (0.004, 1.0), (0.006, 0.97)]), 'coat', srgb('232527'), both=True)
    lens = body([(0.004, 0.93), (0.010, 0.92), (0.014, 0.82), (0.0155, 0.5)])
    m.add(N, lens, mat='indicator_l')
    m.add(N, lens.flipped(), mat='indicator_r')


def seat_and_tail(m):
    N = 'frame'
    st = [  # z, half width, height of the middle, how far the sides fall
        (0.735, 0.058, 0.952, 0.040), (0.690, 0.076, 0.915, 0.052), (0.630, 0.096, 0.872, 0.066), (0.560, 0.116, 0.847, 0.076), (0.470, 0.140, 0.838, 0.084), (0.380, 0.158, 0.838, 0.086), (0.290, 0.166, 0.848, 0.084),
        (0.225, 0.166, 0.876, 0.092), (0.180, 0.163, 0.908, 0.098), (0.120, 0.160, 0.922, 0.094), (0.020, 0.152, 0.926, 0.084), (-0.080, 0.136, 0.926, 0.074), (-0.150, 0.114, 0.922, 0.064), (-0.190, 0.092, 0.908, 0.050)]
    shape = ((0, 0.0), (0.42, 0.012), (0.74, 0.085), (0.93, 0.32), (1.0, 0.66), (0.985, 1.0))
    rows = []
    for z, w, y, d in st:
        half = [V(a * w, y - b * d, z) for a, b in shape]
        rows.append([p * V(-1, 1, 1) for p in reversed(half[1:])] + half)
    z0, z1, x0, x1 = SEAT_BOX

    zs, ys = np.array([(s[0], s[2]) for s in reversed(st)]).T

    def uv(p):
        side = abs(p[0]) + max(0.0, np.interp(p[2], zs, ys) - p[1] - 0.01) * 0.85
        return ((p[2] - z0) / (z1 - z0), 1 - (math.copysign(side, p[0]) - x0) / (x1 - x0))
    m.add(N, panel(rows, m.sg(46, 10), m.sg(27, 9), 0.004, 0.016, towards=(0, 1, 0), sharp=70), mat='seat', uv=uv)
    # Tail and side cover: painted, rising towards the back
    tp = [
        [(.118, .800, .668), (.146, .776, .530), (.166, .764, .370), (.170, .780, .230), (.160, .826, .080), (.140, .852, -.060), (.108, .868, -.180), (.074, .876, -.265)],
        [(.128, .786, .668), (.161, .748, .528), (.183, .734, .372), (.186, .755, .230), (.174, .803, .078), (.151, .834, -.066), (.118, .856, -.190), (.080, .867, -.278)],
        [(.127, .772, .664), (.157, .716, .522), (.176, .702, .375), (.179, .727, .230), (.167, .780, .072), (.145, .815, -.072), (.112, .842, -.198), (.076, .856, -.285)],
        [(.118, .758, .658), (.144, .690, .515), (.162, .676, .378), (.166, .703, .230), (.155, .759, .066), (.134, .798, -.078), (.103, .829, -.203), (.070, .846, -.288)],
    ]
    m.add(N, panel(tp, m.sg(12, 5), m.sg(28, 7), 0.004, 0.012, back=False, towards=(1, 0, 0), sharp=24, crease=1), mat='paint', both=True)
    # Dark filler behind it, so that no daylight shows through
    m.add(N, rbox((0, 0.800, 0.330), (0.240, 0.050, 0.560), 0.012, 1), 'coat', srgb('1c1d1f'))
    m.add(N, rbox((0, 0.690, 0.350), (0.110, 0.180, 0.200), 0.014, 1), 'coat', srgb('1f2022'))
    # Under-tail tray
    rows = []
    for z, w, y in ((0.160, 0.130, 0.770), (0.040, 0.125, 0.792), (-0.100, 0.108, 0.812), (-0.210, 0.086, 0.832), (-0.290, 0.066, 0.848)):
        rows.append([V(x * w, y + 0.012 * x * x, z) for x in (-1, -0.5, 0, 0.5, 1)])
    m.add(N, panel(rows, m.sg(10, 4), m.sg(8, 3), 0.003, 0.004, back=True, towards=(0, -1, 0)), 'coat', srgb('202224'))
    # Tail lamp between the tail panels
    tl = [[V(x * 0.078, y, z - 0.030 * (1 - x * x) + 0.0) for x in (-1, -0.7, 0, 0.7, 1)] for y, z in ((0.852, -0.284), (0.866, -0.290), (0.880, -0.284), (0.888, -0.268))]
    m.add(N, panel(tl, m.sg(8, 3), m.sg(16, 5), 0.002, 0.006, towards=(0, 0, -1)), mat='taillight')
    # Rack: a cast plate with slots on posts, handles at its sides
    out = round_poly([(-0.088, 0.010), (-0.106, -0.060), (-0.104, -0.200), (-0.076, -0.275), (0.076, -0.275), (0.104, -0.200), (0.106, -0.060), (0.088, 0.010)], 0.022, (1 if m.lod else 3))
    holes = []
    if not m.lod:
        for x in (-0.062, 0.062):
            holes.append(round_poly([(x - 0.017, -0.050), (x - 0.017, -0.215), (x + 0.015, -0.215), (x + 0.017, -0.050)], 0.013, 3))
        for z in (-0.060, -0.115, -0.170, -0.225):
            holes.append(round_poly([(-0.030, z - 0.015), (0.030, z - 0.015), (0.030, z + 0.015), (-0.030, z + 0.015)], 0.013, 3))
    o = V(0, 0.962, -0.075)
    m.add(N, holed(out, holes, o, (1, 0, 0), (0, 0, 1), 0.010), 'coat', srgb('313335'))
    for x in (0.074,):
        for z in (-0.130, -0.310):
            m.add(N, rod((x, 0.870, z + 0.03), (x, 0.960, z), 0.0095, m.sg(10, 4), 0.001), 'coat', srgb('313335'), both=True)
            m.add(N, bolt((x, 0.967, z), (0, 1, 0), 0.0055, 0.004), 'polish', STEEL, both=True, far=False)
    m.add(N, tube([(0.100, 0.962, -0.290), (0.146, 0.962, -0.230), (0.166, 0.952, -0.110), (0.172, 0.925, 0.020), (0.150, 0.870, 0.080)], 0.0105, m.sg(10, 4), m.sg(22, 6)), 'coat', srgb('313335'), both=True)
    # Plate holder, plate (blank), lamp above it, reflector, rear indicators
    a, b = V(0, 0.835, -0.250), V(0, 0.610, -0.385)
    d = unit(b - a)
    m.add(N, loft([[a + (b - a) * t + V(x * w, 0, 0) + np.cross((1, 0, 0), d) * h for x, h in ((-1, -0.010), (1, -0.010), (1, 0.010), (-1, 0.010))] for t, w in ((0, 0.050), (0.35, 0.032), (0.7, 0.030), (1.0, 0.045))], True, 30), 'coat', srgb('232527'))
    pn = unit(V(0, 0.34, -1))
    pu = unit(V(0, 1, 0.34))
    pc = V(0, 0.655, -0.385)
    m.add(N, plate(round_poly([(-0.092, -0.068), (0.092, -0.068), (0.092, 0.068), (-0.092, 0.068)], 0.010, 3), pc + pn * 0.004, np.cross(pu, pn), pu, 0.008, 0.002), 'coat', srgb('232527'))
    m.add(N, plate(round_poly([(-0.088, -0.064), (0.088, -0.064), (0.088, 0.064), (-0.088, 0.064)], 0.008, 3), pc + pn * 0.0092, np.cross(pu, pn), pu, 0.0024, 0.0008), 'gloss', srgb('d8d9d6'))
    m.add(N, rbox(pc + pu * 0.082 + pn * 0.018, (0.056, 0.016, 0.030), 0.005, 1, pu, pn), 'coat', srgb('232527'), far=False)
    m.add(N, rbox(pc - pu * 0.085 + pn * 0.006, (0.064, 0.022, 0.008), 0.003, 1, pu, pn), 'gloss', srgb('8e1512'), far=False)
    indicator(m, V(0.020, 0.752, -0.318), V(0.090, 0.752, -0.322), -1)


def build(lod=False):
    m = Model(lod)
    front_wheel(m)
    rear_wheel(m)
    fork_lower(m)
    steer(m)
    lever(m, 'lever_clutch', 1)
    lever(m, 'lever_brake', -1)
    engine(m)
    exhaust(m)
    chassis(m)
    swingarm(m)
    bodywork(m)
    # Empties: position and local axes (columns X, Y, Z) in the bike's space
    g, d = m.grip, m.grip_dir
    fl = V(-1, 1, 1)
    z = unit(np.cross(d, (0, 1, 0)))
    gl = (d, np.cross(z, d), z)
    dr = d * fl
    zr = unit(np.cross(dr, (0, 1, 0)))
    I = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
    m.empties = {
        'grip_l': ('steer', g, gl), 'grip_r': ('steer', g * fl, (dr, np.cross(zr, dr), zr)),
        'peg_l': ('frame', V(0.232, 0.366, 0.560), I), 'peg_r': ('frame', V(-0.232, 0.366, 0.560), I),
        'seat': ('frame', V(0, 0.838, 0.400), I), 'eye': ('frame', EYE, I),
        'light_front': ('frame', m.light, I), 'exhaust_end': ('frame', m.exhaust_end, I)}
    return m
