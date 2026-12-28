"""The shape of the chopper. Pure geometry; ../moto/build.py turns it into the GLB files.

Our own design: long, low, a big air-cooled V-twin, raked-out fork. X = rider's left, Y up, Z forward.
"""
import math
import numpy as np
from common import *  # noqa: F403  colours, wheels and the kit are this script's vocabulary
from pictures import SEAT_BOX

PAINT = (0.34, 0.010, 0.010)
RAKE = math.radians(38)
UP = V(0, math.cos(RAKE), -math.sin(RAKE))      # along the steering axis
FWD = V(0, math.sin(RAKE), math.cos(RAKE))      # square to it
AXLE_F = V(0, 0.345, 1.80)
AXLE_R = V(0, 0.325, 0)
OFFSET = 0.060                                   # the axle sits this far ahead of the steering axis
FOOT = AXLE_F - FWD * OFFSET
T_LOW, T_TOP = 0.665, 0.860                      # heights of the two yokes along the axis
STEER = FOOT + UP * T_TOP
PIVOT = V(0, 0.340, 0.440)
EYE = V(0, 1.50, 0.36)
CRANK = V(0, 0.370, 0.790)
FORK_X = 0.112

BLACKG = srgb('1b1c1e')
DARKCAST = srgb('3f4144')
LIGHTCAST = srgb('a7a9ab')
HOSE = srgb('1d1e20')
ZY = ((0, 0, 1), (0, 1, 0))


def W(x, t, f):
    """Fork space: t metres up the steering axis from the axle's height, f ahead of it."""
    return V(x, 0, 0) + FOOT + UP * t + FWD * f


def capsule(a, ra, b, rb, n):
    """Outline round two circles, for covers: a, b = (z, y)."""
    a, b = np.array(a), np.array(b)
    d = b - a
    L = np.linalg.norm(d)
    base = math.atan2(d[1], d[0])
    s = math.acos((ra - rb) / L)
    out = [a + ra * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(base + s, base + 2 * math.pi - s, n)]
    return np.array(out + [b + rb * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(base - s, base + s, n)])


# ---------------------------------------------------------------- wheels

def wheels(m):
    look = dict(tread_kind='road', rim_look=('polish', CHROME), hub_look=('polish', ALU), spoke_look=CHROME)
    wheel(m, 'wheel_front', AXLE_F, 0.345, 0.045, 0.268, 0.027, True, spokes=40, **look)
    disc(m, 'wheel_front', AXLE_F, 1, 0.146, 0.062, 0.034, 6)
    wheel(m, 'wheel_rear', AXLE_R, 0.325, 0.100, 0.216, 0.074, False, spokes=40, **look)
    disc(m, 'wheel_rear', AXLE_R, -1, 0.140, 0.112, 0.034, 6)
    n = 48
    pts = []
    for i in range(n):
        a, w = i * 2 * math.pi / n, math.pi / n
        if m.lod:
            if i % 4 == 0:
                pts.append((0.112 * math.cos(a), 0.112 * math.sin(a)))
        else:
            pts += [(r * math.cos(a + q * w), r * math.sin(a + q * w)) for q, r in ((-0.9, 0.107), (-0.28, 0.117), (0.28, 0.117), (0.9, 0.107))]
    holes = [ring2d(0.034, 12)] + [ring2d(0.017, 9, 0.077 * math.cos(a), 0.077 * math.sin(a)) for a in np.arange(6) * math.pi / 3 + 0.4]
    m.add('wheel_rear', holed(pts, [] if m.lod else holes, AXLE_R + V(0.120, 0, 0), (0, 1, 0), (0, 0, 1), 0.0065, hole_walls=False), 'brushed', ALU)
    m.add('wheel_rear', lathe(AXLE_R, (1, 0, 0), [(0.060, 0.034), (0.064, 0.050), (0.112, 0.056), (0.117, 0.052), (0.117, 0.020)], m.sg(24, 8)), 'polish', ALU)
    m.add('wheel_rear', lathe(AXLE_R, (-1, 0, 0), [(0.060, 0.034), (0.064, 0.044), (0.106, 0.046), (0.114, 0.040), (0.114, 0.020)], m.sg(20, 7)), 'polish', ALU)
    for i in range(6):
        a = i * math.pi / 3
        m.add('wheel_rear', bolt(AXLE_R + V(0.123, 0.050 * math.cos(a), 0.050 * math.sin(a)), (1, 0, 0), 0.0055, 0.005), 'polish', STEEL, far=False)


# ---------------------------------------------------------------- front end

def fork_lower(m):
    N, x, f = 'fork_lower', FORK_X, OFFSET
    prof = [(0, 0), (0, 0.017), (0.006, 0.0225), (0.030, 0.0285), (0.080, 0.0290), (0.100, 0.0270), (0.110, 0.0262), (0.395, 0.0262), (0.400, 0.0290), (0.430, 0.0290), (0.436, 0.0262), (0.438, 0.0205)]
    m.add(N, lathe(W(x, -0.040, f), UP, prof, m.sg(22, 7)), 'polish', srgb('d3d5d7'), both=True)
    m.add(N, rod(AXLE_F - V(x + 0.034, 0, 0), AXLE_F + V(x + 0.034, 0, 0), 0.0105, m.sg(12, 5), 0.002), 'polish', STEEL)
    for sx in (1, -1):
        m.add(N, lathe(AXLE_F + V(sx * (x + 0.026), 0, 0), (sx, 0, 0), [(0, 0.017), (0.012, 0.017), (0.020, 0.012), (0.022, 0)], 14), 'polish', CHROME, far=False)
        m.add(N, bolt(W(sx * (x + 0.010), 0.045, f + 0.024), (sx * 0.4, 0, 1), 0.004, 0.004), 'polish', STEEL, far=False)
    # Caliper on the left, behind the leg
    mid = AXLE_F + UP * 0.070 - FWD * 0.106
    t = unit(UP * 0.83 + FWD * 0.55)
    m.add(N, rbox(mid + V(0.066, 0, 0), (0.058, 0.054, 0.106), 0.013, 2, np.cross((1, 0, 0), t), t), 'polish', srgb('c3c5c7'))
    for k in (-1, 1):
        q = mid + t * 0.024 * k
        m.add(N, rod(q + V(0.092, 0, 0), q + V(0.100, 0, 0), 0.0165, 14, 0.003), 'polish', srgb('c3c5c7'), far=False)
        m.add(N, rod(mid + t * 0.038 * k + V(0.096, 0, 0) + FWD * 0.012, W(x, 0.09 + 0.05 * k, f - 0.012), 0.0095, 8), 'polish', srgb('c3c5c7'), far=False)
    m.add(N, tube([mid + V(0.080, 0, 0) + t * 0.052, W(0.088, 0.20, 0.0), W(0.090, 0.32, 0.024), W(0.080, 0.44, 0.030)], 0.0040, 6, 14), 'polish', srgb('8a8c8e'), far=False)
    # Mudguard: short, hugging the wheel
    rows = []
    for a, wd in ((-78, 0.62), (-66, 0.86), (-40, 1.0), (-10, 1.0), (14, 0.94), (28, 0.76), (36, 0.50)):
        a = math.radians(a)
        d = V(0, math.cos(a), math.sin(a))
        rows.append([AXLE_F + V(px * wd, 0, 0) + d * (0.360 + dr * wd) for px, dr in ((-0.062, -0.040), (-0.060, -0.022), (-0.043, -0.005), (-0.016, 0.003), (0, 0.004), (0.016, 0.003), (0.043, -0.005), (0.060, -0.022), (0.062, -0.040))])
    m.add(N, panel(rows, m.sg(32, 7), m.sg(18, 6), 0.004, 0.008, back=not m.lod, towards=(0, 1, 0), sharp=60), mat='paint')
    for a in (-52, 2):
        a = math.radians(a)
        d = V(0, math.cos(a), math.sin(a))
        e = AXLE_F + d * 0.336 + V(0.0645, 0, 0)
        g = W(x - 0.016, 0.33 if a > -0.5 else 0.12, f - 0.014)
        m.add(N, tube([e, (e + g) / 2 + V(0.006, 0, 0), g], 0.0050, m.sg(7, 4), m.sg(8, 3)), 'polish', CHROME, both=True)
        m.add(N, bolt(e, (1, 0, 0), 0.006, 0.005), 'polish', CHROME, both=True, far=False)


def steer(m):
    N, x, f = 'steer', FORK_X, OFFSET
    m.add(N, tube([W(x, 0.20, f), W(x, T_TOP + 0.010, f)], 0.0205, m.sg(20, 7)), 'polish', CHROME, both=True)
    # Smooth covers between the yokes, caps on top
    m.add(N, lathe(W(x, T_LOW + 0.014, f), UP, [(0, 0.0205), (0, 0.0300), (0.006, 0.0315), (0.162, 0.0290), (0.168, 0.0270), (0.168, 0.0205)], m.sg(22, 7)), 'polish', CHROME, both=True)
    m.add(N, lathe(W(x, T_TOP + 0.010, f), UP, [(0, 0.0235), (0.006, 0.0235), (0.016, 0.0190), (0.020, 0.0100), (0.021, 0)], m.sg(18, 6)), 'polish', CHROME, both=True)
    for t, h, tint in ((T_LOW, 0.036, srgb('d3d5d7')), (T_TOP, 0.024, srgb('d3d5d7'))):
        out = [(-0.148, 0.045), (-0.138, 0.086), (-0.112, 0.098), (-0.078, 0.086), (-0.045, 0.050), (0.045, 0.050), (0.078, 0.086), (0.112, 0.098), (0.138, 0.086), (0.148, 0.045), (0.112, 0.022), (0.040, -0.036), (-0.040, -0.036), (-0.112, 0.022)]
        m.add(N, plate(round_poly(out, 0.020, m.sg(3, 1)), W(0, t, 0), (1, 0, 0), FWD, h, 0.005, 1), 'brushed', tint)
        for sx in (1, -1):
            m.add(N, bolt(W(sx * 0.140, t, 0.068), (sx, 0, 0), 0.0045, 0.004), 'polish', STEEL, far=False)
    m.add(N, lathe(W(0, T_TOP + 0.012, 0), UP, [(0, 0.021), (0.006, 0.021), (0.012, 0.016), (0.013, 0)], m.sg(20, 6)), 'polish', CHROME)
    # Risers and the pullback bar
    bc = W(0, 0.938, 0.012)
    b0 = [bc, bc + V(0.075, 0, 0), bc + V(0.110, 0.006, -0.005)]
    gc = m.grip = V(0.405, 1.100, 0.800)
    d = m.grip_dir = unit(V(0.600, -0.150, -0.785))
    g0, g1 = gc - d * 0.066, gc + d * 0.062
    left = b0 + [V(0.185, 1.128, 1.158), V(0.268, 1.172, 1.080), V(0.330, 1.150, 0.950), g0 - d * 0.045, g0, g1]
    bar = [p * V(-1, 1, 1) for p in reversed(left[1:])] + left
    m.add(N, tube(bar, 0.0125, m.sg(15, 5), m.sg(84, 19)), 'polish', CHROME)
    for sx in (1, -1):
        a, b = W(sx * 0.050, T_TOP + 0.010, 0.012), bc + V(sx * 0.050, 0, 0)
        m.add(N, lathe(a, b - a, [(0, 0.0225), (0.006, 0.0225), (0.010, 0.0185), (0.052, 0.0175), (0.060, 0.0215), (0.072, 0.0235), (0.086, 0.0215), (0.090, 0.016), (0.090, 0)], m.sg(20, 7)), 'polish', srgb('d3d5d7'))
        m.add(N, rbox(b, (0.034, 0.048, 0.042), 0.010, 2, UP, FWD), 'polish', srgb('d3d5d7'))
        for k in (-0.013, 0.013):
            m.add(N, rod(b + UP * 0.020 + FWD * k, b + UP * 0.028 + FWD * k, 0.0042, 7), 'polish', STEEL, far=False)
    # Grips: rubber with polished rings
    L = np.linalg.norm(g1 - g0)
    prof = [(0, 0.0125), (0, 0.0175)]
    k = 7
    for i in range(k):
        a, w = 0.004 + (L - 0.006) * i / k, (L - 0.006) / k
        prof += [(a, 0.0168), (a + w * 0.18, 0.0182), (a + w * 0.80, 0.0182)]
    prof += [(L, 0.0168), (L, 0.012)]
    if m.lod:
        prof = [(0, 0.0125), (0, 0.018), (L, 0.018), (L, 0.0125)]
    m.add(N, lathe(g0, d, prof, m.sg(20, 6), sharp=50), 'rubber', srgb('242526'), both=True)
    m.add(N, lathe(g1, d, [(0, 0.0125), (0, 0.0195), (0.004, 0.0205), (0.012, 0.0195), (0.017, 0.013), (0.018, 0)], m.sg(18, 6)), 'polish', CHROME, both=True)
    m.add(N, lathe(g0, -d, [(0, 0.0125), (0, 0.0205), (0.005, 0.0210), (0.008, 0.0190), (0.008, 0.0125)], m.sg(18, 6)), 'polish', CHROME, both=True, far=False)
    # Switch housings with buttons, facing the rider
    out = unit(np.cross((0, 1, 0), d))
    out = out if out[2] > 0 else -out         # away from the rider: where the levers are
    s0 = g0 - d * 0.024
    for sx in (1, -1):
        def pl(p, surf='polish', tint=CHROME, far=True):
            m.add(N, p if sx > 0 else p.flipped(), surf, tint, far=far)
        pl(rbox(s0, (0.040, 0.042, 0.030), 0.010, 2, (0, 1, 0), d), tint=srgb('d3d5d7'))
        fr = s0 - out * 0.020 + V(0, 0.006, 0)
        pl(rbox(fr, (0.008, 0.026, 0.024), 0.003, 1, (0, 1, 0), d), 'coat', BLACK, False)
        for q, dy in enumerate((0.007, -0.006)):
            pl(rbox(fr - out * 0.005 + V(0, dy, 0), (0.006, 0.008, 0.015), 0.002, 1, (0, 1, 0), d), 'gloss', RED if sx < 0 and q == 0 else srgb('6d7074'), False)
    # Lever perches, clutch clamp left, fluid pot right
    p0 = g0 - d * 0.046
    pv = m.lever_pivot = p0 + out * 0.036 + d * 0.012
    m.lever_dir, m.lever_out = d, out
    m.add(N, tube([p0 - d * 0.011, p0 + d * 0.011], 0.0190, m.sg(16, 6)), 'polish', srgb('d3d5d7'), both=True)
    m.add(N, rbox((p0 + pv) / 2 + out * 0.003, (0.036, 0.022, 0.024), 0.006, 1, (0, 1, 0), d), 'polish', srgb('d3d5d7'), both=True)
    fl = V(-1, 1, 1)
    pot = (p0 + out * 0.036 - d * 0.024) + V(0, 0.006, 0)
    m.add(N, rbox(pot, (0.040, 0.026, 0.066), 0.007, 2, (0, 1, 0), d).flipped(), 'polish', srgb('d3d5d7'))
    m.add(N, rbox(pot + V(0, 0.016, 0), (0.043, 0.008, 0.070), 0.003, 1, (0, 1, 0), d).flipped(), 'polish', CHROME)
    for k in (-0.026, 0.026):
        m.add(N, rod(pot + V(0, 0.019, 0) + d * k, pot + V(0, 0.0225, 0) + d * k, 0.003, 7).flipped(), 'polish', STEEL, far=False)
    # Hoses and cables, sweeping down to the neck
    m.add(N, tube([q * fl for q in (pot - d * 0.034, V(0.312, 1.158, 1.055), V(0.225, 1.120, 1.165), W(0.100, 0.865, 0.105), W(0.072, 0.76, 0.095), W(0.060, 0.64, 0.110))] + [W(0.020, 0.56, 0.070), W(0.080, 0.44, 0.034)], 0.0042, 7, 40), 'coat', HOSE, far=False)
    m.add(N, tube([pv - d * 0.010, V(0.310, 1.195, 1.080), V(0.205, 1.140, 1.210), W(0.105, 0.82, 0.090), W(0.050, 0.76, 0.030), W(0.015, 0.70, 0.000)], 0.0040, 7, 36), 'coat', HOSE, far=False)
    m.add(N, tube([(s0 - V(0, 0.018, 0)) * fl, V(-0.330, 1.110, 0.960), V(-0.250, 1.130, 1.110), V(-0.150, 1.060, 1.175), W(-0.055, 0.78, 0.030), W(-0.015, 0.70, 0.000)], 0.0036, 6, 30), 'coat', HOSE, far=False)
    # Mirrors on slim curved stems
    mirror(m, N, p0)
    # Headlight: a deep polished shell on a stem from the lower yoke
    c = W(0, 0.745, 0.165)
    ax = unit(V(0, -0.02, 1))
    R = 0.088
    shell = [(-0.115, 0), (-0.112, 0.018), (-0.100, 0.040), (-0.075, 0.063), (-0.040, 0.080), (0.0, 0.0865), (0.020, R), (0.022, R + 0.005), (0.032, R + 0.006), (0.038, R + 0.001), (0.038, R - 0.006), (0.030, R - 0.008)]
    m.add(N, lathe(c, ax, shell, m.sg(36, 10)), 'polish', CHROME)
    m.add(N, lathe(c, ax, [(0.030, R - 0.008), (0.012, 0.064), (-0.012, 0.040), (-0.022, 0.018)], m.sg(32, 8), sharp=60).inside_out(), 'brushed', srgb('eceef0'), far=False)
    m.add(N, lathe(c, ax, [(0.0200, 0.0800), (0.0315, 0.0780), (0.0330, 0.0730), (0.0310, 0.0680), (0.0120, 0.0670)], m.sg(36, 8)), mat='headlight', far=False)
    m.add(N, lathe(c, ax, [(-0.024, 0.0), (-0.020, 0.022), (0.004, 0.020), (0.014, 0.012), (0.016, 0)], m.sg(20, 8), sharp=70) if not m.lod else lathe(c, ax, [(0.030, R - 0.008), (0.034, 0)], 10), mat='headlight')
    m.add(N, lathe(c, ax, [(0.032, R - 0.006), (0.040, 0.070), (0.046, 0.040), (0.048, 0)], m.sg(32, 8), sharp=80), mat='glass', far=False)
    m.add(N, tube([W(0, T_LOW + 0.004, 0.060), W(0, T_LOW + 0.020, 0.120), c - ax * 0.040 - V(0, 0.080, 0)], 0.0130, m.sg(12, 5), m.sg(10, 4)), 'polish', CHROME)
    m.light = c + ax * 0.05
    # Front indicators: small bullets beside the lamp
    bullet(m, N, W(0.140, T_LOW + 0.050, 0.085), V(0.205, 0, 0) + W(0, T_LOW + 0.050, 0.085), 1)
    # Round instrument above the bar clamps
    n = m.dash_n = unit(V(0, 0.50, -0.866))
    c = m.dash_c = bc + V(0, 0.075, 0.020)
    hous = [(-0.052, 0), (-0.050, 0.020), (-0.036, 0.044), (-0.010, 0.0555), (0.004, 0.0560), (0.009, 0.0590), (0.014, 0.0580), (0.015, 0.0535), (0.006, 0.0520)]
    m.add(N, lathe(c, n, hous, m.sg(40, 10)), 'polish', CHROME)
    m.add(N, lathe(c, n, [(0.006, 0.0525), (0.0062, 0)], m.sg(40, 10)), 'gloss', srgb('0e0f10'))
    u = np.cross((1, 0, 0), n)
    u = u if u[1] > 0 else -u
    q = [c + V(sx * 0.0430, 0, 0) + u * sy * 0.0242 + n * 0.0070 for sx, sy in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
    s = Part(q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    if np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0:
        s = Part(q, [(3, 2, 1, 0)], [[(0, 1), (1, 1), (1, 0), (0, 0)]])
    m.add(N, s, mat='dash_screen')
    m.add(N, tube([c - n * 0.040, bc + V(0, 0.020, 0.006), bc], 0.0095, m.sg(10, 4), m.sg(6, 3)), 'polish', CHROME)


def mirror(m, N, p0):
    c = V(0.462, 1.290, 0.985)
    n = unit(V(-0.38, 0.14, -0.91))
    ax = unit(np.cross((0, 1, 0), n))
    ax = ax if ax[0] > 0 else -ax
    ay = np.cross(n, ax)
    ay = ay if ay[1] > 0 else -ay
    k = m.sg(34, 10)
    oval = [(0.078 * math.cos(a) * (1 + 0.10 * math.cos(a)), 0.048 * math.sin(a) * (1 + 0.06 * math.cos(a))) for a in np.arange(k) * 2 * math.pi / k]
    rings = [[c + ax * q[0] * sc + ay * q[1] * sc + n * dep for q in oval] for dep, sc in ((-0.001, 0.93), (0.002, 0.965), (0.0, 1.0), (-0.008, 0.99), (-0.018, 0.86), (-0.025, 0.60), (-0.028, 0.28))]
    m.add(N, loft(rings, True, 50), 'polish', CHROME, both=True)
    f = Part([c + ax * q[0] * 0.93 + ay * q[1] * 0.93 + n * 0.0004 for q in oval], [tuple(range(k))])
    if np.cross(f.v[1] - f.v[0], f.v[2] - f.v[0]) @ n < 0:
        f = f.inside_out()
    m.add(N, f, mat='mirror', both=True)
    m.add(N, tube([p0 + V(0, 0.015, 0), p0 + V(0.004, 0.050, 0.020), V(0.405, 1.215, 1.008), c - n * 0.027 - V(0, 0.006, 0)], [0.0080, 0.0056, 0.0052, 0.0070], m.sg(9, 4), m.sg(18, 5)), 'polish', CHROME, both=True)


def bullet(m, node, a, b, facing):
    """Indicator: a small turned body on a stub, lens at its end. On both sides."""
    m.add(node, tube([a, b], 0.0070, m.sg(9, 4)), 'polish', CHROME, both=True)
    c, fw = b + unit(b - a) * 0.012, V(0, 0, facing)
    m.add(node, lathe(c, fw, [(-0.046, 0), (-0.044, 0.008), (-0.030, 0.0185), (-0.010, 0.0235), (0.010, 0.0245), (0.013, 0.0255), (0.017, 0.0245), (0.016, 0.0215)], m.sg(20, 6)), 'polish', CHROME, both=True)
    lens = lathe(c, fw, [(0.015, 0.0218), (0.023, 0.0180), (0.028, 0.0100), (0.029, 0)], m.sg(18, 6), sharp=80)
    m.add(node, lens, mat='indicator_l')
    m.add(node, lens.flipped(), mat='indicator_r')


def lever(m, node, sx):
    pv, d, o = m.lever_pivot, m.lever_dir, m.lever_out
    pts = [pv, pv + d * 0.030 + o * 0.012, pv + d * 0.080 + o * 0.010, pv + d * 0.130 + o * 0.002, pv + d * 0.165 - o * 0.004, pv + d * 0.176 - o * 0.004]
    a = tube(pts, [0.0090, 0.0080, 0.0066, 0.0062, 0.0070, 0.0095], m.sg(12, 4), m.sg(24, 6), flat=1.4, hint=o)
    b = rod(pv - V(0, 0.012, 0), pv + V(0, 0.012, 0), 0.0085, m.sg(12, 5), 0.0015)
    for p in (a, b):
        m.add(node, p if sx > 0 else p.flipped(), 'polish', srgb('d3d5d7'))


# ---------------------------------------------------------------- the V-twin

def cylinder(m, way):
    """way = 1: the front cylinder, -1: the rear one."""
    N = 'frame'
    lean = math.radians(22.5) * way
    L, Lf = V(0, math.cos(lean), math.sin(lean)), V(0, -math.sin(lean), math.cos(lean))

    def E(x, a, b):
        """x across; a up the bore from the crank; b square to it, towards the outside of the V."""
        return CRANK + L * a + Lf * b * way + V(x, 0, 0)
    seg = m.sg(40, 10)
    square = lambda t: 1 + 0.045 * math.cos(4 * t + math.pi)
    m.add(N, rbox(E(0, 0.122, 0), (0.142, 0.018, 0.142), 0.006, 1, L, Lf), 'brushed', ALU)
    # Barrel: black, with the edges of the fins turned bright
    a0, pitch, fins = 0.134, 0.0142, 9
    ro, ri, th = 0.0760, 0.0615, 0.0046
    if m.lod:
        m.add(N, lathe(E(0, a0, 0), L, [(0, 0), (0, 0.072), (pitch * fins, 0.072), (pitch * fins, 0)], 10), 'coat', srgb('4a4c4f'))
    else:
        prof = [(0, ri)]
        for i in range(fins):
            a = i * pitch + 0.004
            prof += [(a, ri), (a + 0.0006, ro), (a + th, ro), (a + th + 0.0006, ri)]
        prof += [(fins * pitch, ri)]
        p = lathe(E(0, a0, 0), L, prof, seg, hint=(1, 0, 0), sharp=30, wobble=square)
        tip = lambda k: k // seg % 4 == 2  # the outer face of every fin
        m.add(N, Part(p.v, [f for k, f in enumerate(p.f) if not tip(k)], None, 30), 'coat', srgb('2f3134'))
        m.add(N, Part(p.v, [f for k, f in enumerate(p.f) if tip(k)], None, 30), 'polish', ALU)
    # Head: deeper fins with cut corners round a black core
    h0 = a0 + fins * pitch
    m.add(N, rbox(E(0, h0 + 0.032, 0), (0.132, 0.068, 0.122), 0.010, 1, L, Lf), 'coat', srgb('2f3134'))
    if not m.lod:
        for i in range(4):
            wx, wz = 0.0835 - 0.001 * i, 0.0800
            out = round_poly([(-wx, -wz), (wx, -wz), (wx, wz), (-wx, wz)], 0.026, 3)
            q = E(0, h0 + 0.010 + i * 0.0150, 0)
            m.add(N, plate(out, q, (1, 0, 0), Lf, 0.0050, 0), 'coat', srgb('2f3134'))
            ring = [q + V(p[0], 0, 0) * 1.008 + Lf * p[1] * 1.008 for p in out]
            m.add(N, loft([[p - L * 0.0023 for p in ring], [p + L * 0.0023 for p in ring]], False, 60), 'polish', ALU)
    # Rocker box: three polished layers, the top one a soft dome with a raised rib
    r0 = h0 + 0.066

    def layer(steps, tint, surf='polish'):
        rings = []
        for a, wx, wz, r in steps:
            o = round_poly([(-wx, -wz), (wx, -wz), (wx, wz), (-wx, wz)], r, m.sg(6, 1))
            rings.append([E(p[0], r0 + a, 0) + Lf * p[1] for p in o])
        m.add(N, loft(rings, True, 32), surf, tint)
    layer([(0.0, 0.0820, 0.0690, 0.024), (0.0015, 0.0835, 0.0705, 0.025), (0.0125, 0.0835, 0.0705, 0.025), (0.014, 0.0820, 0.0690, 0.024)], srgb('d3d5d7'))
    layer([(0.0140, 0.0770, 0.0640, 0.022), (0.0190, 0.0770, 0.0640, 0.022)], srgb('55575a'), 'coat')
    layer([(0.0190, 0.0805, 0.0670, 0.024), (0.0210, 0.0820, 0.0685, 0.025), (0.0330, 0.0800, 0.0650, 0.026), (0.0430, 0.0720, 0.0560, 0.028), (0.0485, 0.0580, 0.0420, 0.026), (0.0505, 0.0380, 0.0240, 0.018)], CHROME)
    m.add(N, rbox(E(0, r0 + 0.050, 0), (0.096, 0.010, 0.020), 0.004, 1, L, Lf), 'polish', srgb('d3d5d7'), far=False)
    if not m.lod:
        for x in (-0.066, 0.066):
            for b in (-0.052, 0.052):
                m.add(N, bolt(E(x, r0 + 0.032, b), L, 0.0052, 0.010), 'polish', STEEL)
    # Spark plug and lead on the left
    pl = E(0.086, h0 + 0.040, 0.012)
    m.add(N, rod(E(0.062, h0 + 0.032, 0.012), pl, 0.0085, 8), 'gloss', srgb('e4e2da'), far=False)
    m.add(N, tube([pl, pl + V(0.022, 0.006, 0), pl + V(0.030, 0.030 if way > 0 else 0.020, -0.03 * way), V(0.060, 0.722, 0.79 + 0.030 * way)], 0.0045, 6, 14), 'gloss', srgb('7d1a14'), far=False)
    # Push rod tubes on the right: a wider lower sleeve, a slim upper tube, collars
    for foot_z, b in ((0.034, -0.022), (0.072, 0.040)):
        a = CRANK + V(-0.102, 0.112, foot_z * way)
        e = E(-0.078, h0 + 0.012, b)
        v = e - a
        LL = np.linalg.norm(v)
        prof = [(0, 0.0150), (0.008, 0.0150), (0.010, 0.0115), (LL * 0.50, 0.0115), (LL * 0.51, 0.0135), (LL * 0.55, 0.0135), (LL * 0.56, 0.0090), (LL, 0.0090)]
        m.add(N, lathe(a, v, prof if not m.lod else [(0, 0.011), (LL, 0.010)], m.sg(16, 5)), 'polish', CHROME)
    m.add(N, rbox(CRANK + V(-0.098, 0.098, 0.053 * way), (0.040, 0.034, 0.070), 0.006, 1, (0, 1, 0), (0, 0, 1)), 'polish', srgb('c3c5c7'))
    return E, h0


def engine(m):
    N = 'frame'
    c = CRANK
    # Crankcase: two half drums with a flange and studs, gearbox behind
    drum = capsule((c[2], c[1]), 0.122, (c[2] - 0.115, c[1] - 0.010), 0.098, m.sg(28, 7))
    m.add(N, plate(drum, (0, 0, 0), *ZY, 0.156, 0.012, 1 if m.lod else 2), 'cast', LIGHTCAST)
    m.add(N, plate(capsule((c[2], c[1]), 0.128, (c[2] - 0.115, c[1] - 0.010), 0.104, m.sg(28, 7)), (0, 0, 0), *ZY, 0.014, 0.003), 'cast', srgb('b9bbbd'), far=False)
    m.add(N, rbox(c + V(0, 0.095, 0), (0.150, 0.060, 0.190), 0.016, 2, taper=(0.92, 0.70)), 'cast', LIGHTCAST)
    m.add(N, rbox((0, 0.378, 0.525), (0.196, 0.190, 0.170), 0.026, 2), 'cast', LIGHTCAST)
    m.add(N, plate(round_poly([(-0.070, -0.074), (0.070, -0.074), (0.070, 0.074), (-0.070, 0.074)], 0.020, 2), (0, 0.476, 0.525), (1, 0, 0), (0, 0, 1), 0.012, 0.003), 'polish', srgb('c3c5c7'))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add(N, bolt((sx * 0.056, 0.482, 0.525 + sz * 0.060), (0, 1, 0), 0.0045, 0.004), 'polish', STEEL, far=False)
    for i in range(5):
        m.add(N, rbox((0, 0.252 - 0.003 * (abs(i - 2)), 0.72 + i * 0.030), (0.120, 0.018, 0.005), 0.0015, 1), 'cast', LIGHTCAST, far=False)
    tops = [cylinder(m, w) for w in (1, -1)]

    # Right side: cam cover, a rounded triangle standing on the crank's circle, with a round cap
    cam = round_poly([(c[2] - 0.108, c[1] + 0.062), (c[2] - 0.092, c[1] - 0.052), (c[2] - 0.030, c[1] - 0.092), (c[2] + 0.040, c[1] - 0.088), (c[2] + 0.094, c[1] - 0.044), (c[2] + 0.108, c[1] + 0.062), (c[2] + 0.060, c[1] + 0.086), (c[2] - 0.060, c[1] + 0.086)], 0.034, m.sg(6, 1))
    m.add(N, plate(cam, (-0.100, 0, 0), *ZY, 0.044, 0.009, 1 if m.lod else 2), 'brushed', srgb('dcdee0'))
    k = np.array([c[2], c[1] + 0.004])
    m.add(N, lathe((-0.120, k[1], k[0]), (-1, 0, 0), [(0, 0.060), (0.006, 0.0600), (0.014, 0.0560), (0.0175, 0.0500), (0.0175, 0.0440), (0.0145, 0.0425), (0.0145, 0.0330), (0.018, 0.0310), (0.0200, 0.0200), (0.0205, 0)], m.sg(40, 10)), 'polish', CHROME)
    if not m.lod:
        for i in range(8):
            q = k + (cam[(i * len(cam)) // 8] - k) * 0.885
            m.add(N, bolt((-0.121, q[1], q[0]), (-1, 0, 0), 0.0045, 0.0045), 'polish', STEEL)
    # Oil pump and lines
    m.add(N, rbox((-0.096, 0.285, 0.690), (0.040, 0.046, 0.050), 0.008, 1), 'polish', srgb('c3c5c7'))
    for z in (0.675, 0.705):
        m.add(N, tube([(-0.108, 0.300, z), (-0.120, 0.330, z - 0.040), (-0.118, 0.400, 0.575), (-0.112, 0.460, 0.480 + (z - 0.675) * 0.6)], 0.0055, 7, 14), 'polish', srgb('9a9c9e'), far=False)
    # Gearbox side cover on the right with the clutch arm's bulge
    m.add(N, plate(round_poly([(0.450, 0.310), (0.600, 0.310), (0.606, 0.440), (0.450, 0.446)], 0.034, m.sg(5, 1)), (-0.104, 0, 0), *ZY, 0.026, 0.007, 1), 'brushed', srgb('d0d2d4'))
    m.add(N, lathe((-0.116, 0.378, 0.528), (-1, 0, 0), [(0, 0.044), (0.010, 0.042), (0.016, 0.034), (0.017, 0)], m.sg(26, 8)), 'polish', CHROME)

    # Left side: the long primary cover from crank to clutch
    o = capsule((0.800, 0.362), 0.108, (0.520, 0.362), 0.094, m.sg(30, 7))
    m.add(N, plate(o, (0.112, 0, 0), *ZY, 0.044, 0.004, 1), 'cast', LIGHTCAST)

    def crowned(x0, steps):
        """Layers of the capsule outline, drawn in by `inset` at each height: a softly domed cover."""
        rings = [[V(x0 + h, y, z) for z, y in capsule((0.800, 0.362), 0.108 - inset, (0.520, 0.362), 0.094 - inset, m.sg(30, 7))] for h, inset in steps]
        m.add(N, loft(rings, True, 32), 'brushed', srgb('dcdee0'))
    crowned(0.134, [(0, 0.0), (0.020, 0.0005), (0.029, 0.005), (0.034, 0.014), (0.0335, 0.019), (0.039, 0.0215), (0.044, 0.030), (0.0475, 0.055)] if not m.lod else [(0, 0), (0.03, 0.004), (0.044, 0.03)])
    m.add(N, lathe((0.174, 0.362, 0.520), (1, 0, 0), [(0, 0.058), (0.008, 0.0575), (0.013, 0.053), (0.0145, 0.045), (0.0125, 0.042), (0.0125, 0.030), (0.015, 0.027), (0.016, 0)], m.sg(36, 9)), 'polish', CHROME)
    m.add(N, lathe((0.174, 0.362, 0.800), (1, 0, 0), [(0, 0.066), (0.006, 0.0655), (0.013, 0.060), (0.017, 0.046), (0.018, 0)], m.sg(36, 9)), 'polish', CHROME)
    m.add(N, plate(capsule((0.692, 0.362), 0.026, (0.640, 0.362), 0.026, 8), (0.180, 0, 0), *ZY, 0.006, 0.002), 'polish', srgb('c3c5c7'), far=False)
    if not m.lod:
        cc = np.array([0.665, 0.362])
        for i in range(12):
            q = o[(i * len(o)) // 12 + 1]
            z, y = q
            near = np.array([min(0.80, max(0.52, z)), 0.362])
            q = q + unit(near - q) * 0.013
            m.add(N, bolt((0.1675, q[1], q[0]), (1, 0, 0), 0.0048, 0.0045), 'polish', STEEL)
        for i in range(5):
            a = i * 2 * math.pi / 5
            m.add(N, bolt((0.187, 0.362 + 0.036 * math.cos(a), 0.520 + 0.036 * math.sin(a)), (1, 0, 0), 0.0040, 0.003), 'polish', STEEL)

    # Intake: a Y pipe between the heads, the throttle body, and the air cleaner on the right
    (Ef, h0), (Er, _) = tops
    mid = V(-0.030, 0.640, 0.790)
    for E in (Ef, Er):
        m.add(N, tube([E(-0.018, h0 + 0.030, -0.058), (E(-0.018, h0 + 0.030, -0.080) + mid) / 2, mid], 0.0210, m.sg(14, 5), m.sg(8, 3)), 'cast', srgb('8d8f91'))
    m.add(N, rod(mid + V(0.010, 0, 0), mid + V(-0.095, 0, 0), 0.0300, m.sg(20, 7), 0.004), 'cast', srgb('8d8f91'))
    ac = mid + V(-0.092, 0.0, 0)
    X = (-1, 0, 0)
    n = m.sg(48, 12)
    egg = lambda t: 1 + 0.10 * math.cos(t) + 0.02 * math.cos(2 * t)
    m.add(N, lathe(ac, X, [(0, 0), (0, 0.074), (0.003, 0.0770), (0.010, 0.0770), (0.012, 0.072), (0.012, 0.050)], n, hint=(0, -0.35, 1), wobble=egg), 'polish', srgb('c3c5c7'))
    if not m.lod:
        pleats = lathe(ac, X, [(0.012, 0.066), (0.036, 0.066)], 72, hint=(0, -0.35, 1), wobble=egg, sharp=10)
        for i in range(len(pleats.v)):
            if i % 2:
                pleats.v[i] = ac + (pleats.v[i] - ac) * V(1, 0.93, 0.93)
        m.add(N, pleats, 'coat', srgb('5a5448'))
    m.add(N, lathe(ac, X, [(0.036, 0.050), (0.036, 0.0760), (0.040, 0.0785), (0.046, 0.0780), (0.056, 0.0700), (0.060, 0.0600), (0.058, 0.0560), (0.058, 0.0430), (0.0615, 0.0400), (0.0660, 0.0260), (0.0670, 0)], n, hint=(0, -0.35, 1), wobble=egg), 'polish', CHROME)
    for i in range(3):
        a = i * 2 * math.pi / 3 + 0.5
        m.add(N, bolt(ac + V(-0.058, 0.050 * math.cos(a), 0.050 * math.sin(a)), X, 0.0045, 0.004), 'polish', STEEL, far=False)
    # Coil and horn cover on the left between the cylinders
    m.add(N, lathe((0.050, 0.640, 0.790), (1, 0, 0), [(0, 0.030), (0.020, 0.034), (0.034, 0.034), (0.042, 0.028), (0.044, 0)], m.sg(22, 7)), 'polish', CHROME)
    # Oil tank under the seat, with cap and bands
    m.add(N, rbox((0, 0.545, 0.432), (0.226, 0.128, 0.116), 0.040, 1 if m.lod else 4), 'polish', srgb('d3d5d7'))
    m.add(N, lathe((-0.072, 0.606, 0.440), (0, 1, 0), [(0, 0.020), (0.010, 0.020), (0.014, 0.016), (0.015, 0)], 16), 'polish', CHROME, far=False)
    return tops


def exhaust(m, tops):
    N = 'frame'
    (Ef, h0), (Er, _) = tops
    t = np.linspace(0, 1, 9)
    straw = np.array(srgb('d6c6a4'))

    def pipe(port, out, path, y_end):
        """Header, then a straight silencer of larger bore with a slant-cut end."""
        def heat(p):
            k = np.clip(1 - np.linalg.norm(p - port) / 0.16, 0, 1)
            return tuple(np.array(CHROME) * (1 - k) + straw * k)
        m.add(N, tube([port - out * 0.030, port] + path, 0.0215, m.sg(18, 6), m.sg(46, 12)), 'polish', heat)
        m.add(N, lathe(port - out * 0.020, out, [(0, 0.032), (0.010, 0.033), (0.013, 0.030), (0.015, 0.0245), (0.024, 0.0235), (0.024, 0.0215)], m.sg(20, 6)), 'polish', CHROME, far=False)
        a, b = path[-1] - V(0, 0, -0.02), V(path[-1][0], y_end, -0.330)
        d = unit(b - a)
        L = np.linalg.norm(b - a)
        u, w = basis(d)
        k = m.sg(24, 8)

        def ring(s, r, cut=0.0):
            return [a + d * (s + r * math.cos(i * 2 * math.pi / k) * -cut) + (u * math.cos(i * 2 * math.pi / k) + w * math.sin(i * 2 * math.pi / k)) * r for i in range(k)]
        m.add(N, loft([ring(0, 0.0225), ring(0.035, 0.031), ring(0.060, 0.0350), ring(0.066, 0.0355), ring(L * 0.6, 0.0370), ring(L - 0.035, 0.0385, 0.9), ring(L - 0.034, 0.0350, 0.9), ring(L - 0.12, 0.0340, 0.9)], True, 40), 'polish', CHROME)
        m.add(N, Part(ring(L - 0.11, 0.0341, 0.9), [tuple(range(k))]).inside_out(), 'coat', srgb('0c0c0d'))
        return b
    x = -0.205
    p = Ef(-0.045, h0 + 0.026, 0.078)
    m.exhaust_end = pipe(p, unit(V(-0.35, -0.25, 0.9)), [V(-0.092, 0.560, 1.040), V(-0.150, 0.460, 1.055), V(-0.190, 0.340, 1.010), V(x, 0.268, 0.910), V(x, 0.250, 0.780), V(x, 0.248, 0.560)], 0.252)
    p = Er(-0.078, h0 + 0.026, 0.030)
    pipe(p, unit(V(-1, -0.12, -0.25)), [V(-0.160, 0.575, 0.628), V(-0.200, 0.500, 0.585), V(-0.212, 0.410, 0.500), V(-0.212, 0.358, 0.400), V(-0.212, 0.345, 0.280)], 0.350)
    # Slotted heat shields where the boots and legs come close, and the carrier between both silencers
    for a, b, r in ((V(x, 0.2485, 0.600), V(x, 0.2500, 0.800), 0.0265),):
        d = unit(b - a)
        rows = [[a + (b - a) * s + V(-math.cos(f) * r, math.sin(f) * r, 0) for f in np.linspace(-1.5, 1.5, 7)] for s in (0, 0.5, 1)]
        m.add(N, panel(rows, m.sg(4, 3), m.sg(14, 4), 0.002, 0.004, towards=X_RIGHT), 'polish', CHROME, far=False)
        for s in np.linspace(0.12, 0.88, 7):
            m.add(N, rbox(a + (b - a) * s + V(-r - 0.0022, 0, 0), (0.0015, 0.018, 0.007), 0, 1, (0, 1, 0), (0, 0, 1)), 'coat', srgb('0c0c0d'), far=False)
    m.add(N, rbox((-0.170, 0.300, 0.230), (0.014, 0.130, 0.036), 0.004, 1), 'polish', srgb('c3c5c7'))
    m.add(N, tube([(-0.108, 0.300, 0.440), (-0.166, 0.300, 0.400), (-0.170, 0.300, 0.236)], 0.0095, m.sg(9, 4), m.sg(8, 3)), 'gloss', BLACKG)


X_RIGHT = (-1, 0, 0)


# ---------------------------------------------------------------- frame and swingarm

def chassis(m):
    N, s = 'frame', m.sg(14, 5)
    m.add(N, lathe(W(0, T_LOW + 0.020, 0), UP, [(0, 0), (0, 0.030), (0.004, 0.034), (0.024, 0.034), (0.028, 0.030), (0.132, 0.030), (0.136, 0.034), (0.156, 0.034), (0.160, 0.030), (0.160, 0)], m.sg(24, 7)), 'gloss', BLACKG)
    m.add(N, tube(bent([V(0, 0.882, 1.265), V(0, 0.800, 0.960), V(0, 0.655, 0.560), V(0, 0.600, 0.480)], 0.06, m), 0.0215, s), 'gloss', BLACKG)
    side = [V(0.026, 0.862, 1.318), V(0.098, 0.480, 1.130), V(0.112, 0.196, 1.000), V(0.112, 0.190, 0.470), V(0.104, 0.440, 0.448), V(0.092, 0.620, 0.440), V(0.030, 0.660, 0.560)]
    m.add(N, tube(bent(side, 0.075, m), 0.0155, s), 'gloss', BLACKG, both=True)
    m.add(N, tube([(-0.112, 0.192, 0.985), (0.112, 0.192, 0.985)], 0.0140, s), 'gloss', BLACKG)
    m.add(N, tube([(-0.112, 0.192, 0.500), (0.112, 0.192, 0.500)], 0.0140, s), 'gloss', BLACKG)
    # Engine mounts
    m.add(N, plate(round_poly([(0.880, 0.262), (1.024, 0.222), (1.036, 0.252), (0.905, 0.318)], 0.012, 2), (0.086, 0, 0), *ZY, 0.010, 0.002), 'brushed', srgb('c3c5c7'), both=True)
    m.add(N, plate(round_poly([(-0.030, -0.045), (0.030, -0.045), (0.022, 0.050), (-0.022, 0.050)], 0.010, 2), (0.040, 0.748, 0.790), *ZY, 0.008, 0.002), 'polish', srgb('c3c5c7'), far=False)
    # Pivot bosses
    m.add(N, lathe(PIVOT + V(0.108, 0, 0), (1, 0, 0), [(0, 0.030), (0.020, 0.030), (0.024, 0.026), (0.024, 0.015), (0.029, 0.013), (0.029, 0)], m.sg(20, 7)), 'polish', srgb('c3c5c7'), both=True)
    # Forward foot controls: bracket, peg, pedal, linkage
    p = V(0.210, 0.344, 1.160)
    A, B = V(0.1035, 0.420, 1.107), V(0.1095, 0.300, 1.050)
    ud = unit(A - B)
    m.add(N, tube([A - ud * 0.040, A - ud * 0.082], 0.0225, m.sg(16, 6)), 'brushed', srgb('d0d2d4'), both=True)
    arm = [(1.070, 0.338), (1.074, 0.398), (1.100, 0.402), (1.130, 0.372), (1.176, 0.362), (1.182, 0.330), (1.150, 0.324), (1.110, 0.322)]
    m.add(N, holed(round_poly(arm, 0.014, m.sg(3, 1)), [] if m.lod else [ring2d(0.0095, 10, 1.096, 0.362), ring2d(0.0065, 8, 1.128, 0.346)], (0.128, 0, 0), *ZY, 0.012), 'brushed', srgb('d0d2d4'), both=True)
    m.add(N, bolt((0.134, 0.386, 1.086), (1, 0, 0), 0.0055, 0.005), 'polish', STEEL, both=True, far=False)
    m.add(N, lathe(p - V(0.082, 0, 0), (1, 0, 0), [(0, 0.012), (0.018, 0.012), (0.022, 0.0165), (0.030, 0.0165), (0.032, 0.013)], m.sg(16, 6)), 'polish', CHROME, both=True)
    prof = [(-0.052, 0.013)]
    for i in range(4):
        a = -0.050 + i * 0.025
        prof += [(a, 0.0145), (a + 0.003, 0.0170), (a + 0.021, 0.0170)]
    prof += [(0.052, 0.0145)]
    m.add(N, lathe(p, (1, 0, 0), prof if not m.lod else [(-0.05, 0.0165), (0.052, 0.0165)], m.sg(20, 6)), 'rubber', srgb('242526'), both=True)
    m.add(N, lathe(p + V(0.052, 0, 0), (1, 0, 0), [(0, 0.0150), (0.0, 0.0185), (0.005, 0.0185), (0.012, 0.0130), (0.013, 0)], m.sg(18, 6)), 'polish', CHROME, both=True)
    # Left: gear lever with a rubber toe peg, and its long rod back to the gearbox
    m.add(N, tube([(0.136, 0.352, 1.120), (0.150, 0.372, 1.180), (0.156, 0.420, 1.262)], 0.0075, m.sg(9, 4), m.sg(8, 3), flat=1.5), 'polish', CHROME)
    m.add(N, rod((0.156, 0.420, 1.262), (0.222, 0.420, 1.262), 0.0125, m.sg(16, 6), 0.003), 'rubber', srgb('242526'))
    m.add(N, tube([(0.140, 0.395, 1.120), (0.146, 0.330, 0.960), (0.150, 0.236, 0.800), (0.150, 0.232, 0.560), (0.130, 0.260, 0.500)], 0.0045, m.sg(7, 4), m.sg(16, 5)), 'polish', CHROME)
    # Right: brake pedal with a broad pad, and its cylinder
    m.add(N, tube([(-0.136, 0.336, 1.120), (-0.152, 0.352, 1.190), (-0.170, 0.400, 1.262)], 0.0085, m.sg(9, 4), m.sg(8, 3), flat=1.6), 'polish', CHROME)
    m.add(N, rbox((-0.196, 0.410, 1.270), (0.074, 0.012, 0.050), 0.005, 1, (0, 0.80, -0.60), (0, 0.60, 0.80)), 'rubber', srgb('242526'))
    m.add(N, rbox((-0.194, 0.405, 1.274), (0.080, 0.008, 0.056), 0.003, 1, (0, 0.80, -0.60), (0, 0.60, 0.80)), 'polish', CHROME)
    m.add(N, rod((-0.142, 0.318, 1.110), (-0.136, 0.300, 1.020), 0.0135, m.sg(14, 5), 0.003), 'polish', srgb('c3c5c7'))
    # Side stand, folded
    m.add(N, tube([(0.128, 0.190, 0.930), (0.146, 0.176, 0.860), (0.150, 0.170, 0.660), (0.162, 0.168, 0.620)], 0.0090, m.sg(9, 4), m.sg(10, 4)), 'polish', CHROME)


def swingarm(m):
    N, s = 'swingarm', m.sg(14, 5)
    low = [V(0.118, 0.340, 0.440), V(0.150, 0.336, 0.330), V(0.152, 0.325, -0.045)]
    top = [V(0.152, 0.338, -0.020), V(0.150, 0.500, 0.215), V(0.108, 0.592, 0.345), V(0.0, 0.596, 0.352)]
    m.add(N, tube(bent(low, 0.06, m), 0.0165, s), 'gloss', BLACKG, both=True)
    m.add(N, tube(bent(top, 0.07, m), 0.0145, s), 'gloss', BLACKG, both=True)
    m.add(N, rod(PIVOT - V(0.120, 0, 0), PIVOT + V(0.120, 0, 0), 0.0240, m.sg(18, 6), 0.003), 'gloss', BLACKG)
    m.add(N, tube([V(0.146, 0.336, 0.330), V(0.120, 0.592, 0.330)], 0.0110, s), 'gloss', BLACKG, both=True)
    out = round_poly([(0.050, 0.352), (-0.030, 0.366), (-0.074, 0.350), (-0.074, 0.300), (0.050, 0.306)], 0.016, m.sg(4, 1))
    m.add(N, plate(out, (0.152, 0, 0), *ZY, 0.016, 0.004), 'polish', srgb('c3c5c7'), both=True)
    m.add(N, rod(AXLE_R - V(0.170, 0, 0), AXLE_R + V(0.170, 0, 0), 0.0125, m.sg(12, 5), 0.002), 'polish', STEEL)
    m.add(N, lathe(AXLE_R + V(0.160, 0, 0), (1, 0, 0), [(0, 0.021), (0.008, 0.021), (0.016, 0.015), (0.018, 0)], m.sg(18, 6)), 'polish', CHROME, both=True)
    # Rear caliper above the arm, on the right
    a = math.radians(38)
    d, t = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a))
    c = AXLE_R + V(-0.112, 0, 0) + d * 0.116
    m.add(N, rbox(c, (0.056, 0.052, 0.104), 0.013, 2, d, t), 'polish', srgb('c3c5c7'))
    m.add(N, plate(round_poly([(-0.030, -0.030), (0.035, -0.030), (0.120, 0.080), (0.040, 0.115)], 0.016, 2), AXLE_R + V(-0.140, 0, 0), (0, 0, 1), (0, 1, 0), 0.007, 0.002), 'polish', srgb('c3c5c7'), far=False)
    chain(m, N, 0.120, AXLE_R, 0.112, V(0, 0.362, 0.505), 0.048)
    # Chain guard: a slim polished strip
    rows = [[V(0.108, y + 0.004, z), V(0.122, y + 0.006, z), V(0.135, y, z), V(0.138, y - 0.020, z)] for z, y in ((0.330, 0.436), (0.180, 0.450), (0.020, 0.456), (-0.080, 0.436), (-0.115, 0.400))]
    m.add(N, panel(rows, m.sg(14, 4), m.sg(8, 3), 0.002, 0.004, back=True, towards=(0.5, 1, 0)), 'polish', CHROME)
    # Rear mudguard: broad and smooth, a little lip at its end; it moves with the wheel, so it can sit close
    rows = []
    for a, wd, lift in ((56, 0.80, 0), (46, 0.94, 0), (24, 1.0, 0), (0, 1.0, 0), (-24, 1.0, 0), (-46, 0.98, 0), (-62, 0.90, 0.002), (-74, 0.76, 0.010), (-80, 0.62, 0.017)):
        a = math.radians(a)
        dd = V(0, math.cos(a), math.sin(a))
        rows.append([AXLE_R + V(px * wd, 0, 0) + dd * (0.352 + lift + dr) for px, dr in ((-0.124, -0.056), (-0.122, -0.030), (-0.104, -0.004), (-0.060, 0.012), (0, 0.017), (0.060, 0.012), (0.104, -0.004), (0.122, -0.030), (0.124, -0.056))])
    m.add(N, panel(rows, m.sg(44, 10), m.sg(28, 9), 0.004, 0.012, back=True, towards=(0, 1, 0), sharp=60), mat='paint')
    # Struts along its sides
    arc = [AXLE_R + V(0.1285, 0, 0) + V(0, math.cos(q), math.sin(q)) * 0.338 for q in np.radians([44, 24, 0, -24, -46])]
    strut = panel([[p + unit(p - AXLE_R - V(p[0], 0, 0)) * h + V(0.004 if abs(h) < 0.01 else 0, 0, 0) for h in (-0.014, -0.006, 0.006, 0.014)] for p in arc], m.sg(24, 6), m.sg(5, 3), 0.002, 0.005, towards=(1, 0, 0))
    m.add(N, strut, 'polish', CHROME, both=True)
    m.add(N, tube([arc[0], V(0.135, 0.545, 0.262)], 0.010, s), 'polish', CHROME, both=True)
    for q in (0.55, -0.1, -0.7):
        m.add(N, lathe(AXLE_R + V(0.130, 0, 0) + V(0, math.cos(q), math.sin(q)) * 0.338, (1, 0, 0), [(0, 0.010), (0.005, 0.0095), (0.008, 0.005), (0.008, 0)], 12), 'polish', CHROME, both=True, far=False)
    # Tail lamp: a small oval on the mudguard; plate below it; indicators on the struts' ends
    a = math.radians(-50)
    d = V(0, math.cos(a), math.sin(a))
    c = AXLE_R + d * 0.366
    n = unit(d + V(0, -0.55, -0.55))
    m.add(N, lathe(c - n * 0.010, n, [(0, 0.030), (0.014, 0.036), (0.030, 0.0365), (0.034, 0.034), (0.034, 0.030)], m.sg(28, 9), hint=(1, 0, 0), wobble=lambda t: 1 + 0.16 * math.cos(2 * t)), 'polish', CHROME)
    m.add(N, lathe(c - n * 0.010, n, [(0.032, 0.0312), (0.040, 0.026), (0.045, 0.014), (0.046, 0)], m.sg(26, 8), hint=(1, 0, 0), sharp=80, wobble=lambda t: 1 + 0.16 * math.cos(2 * t)), mat='taillight')
    pn, pu = unit(V(0, 0.42, -1)), unit(V(0, 1, 0.42))
    pc = V(0, 0.425, -0.392)
    X = np.cross(pu, pn)
    m.add(N, plate(round_poly([(-0.092, -0.062), (0.092, -0.062), (0.092, 0.062), (-0.092, 0.062)], 0.010, 2), pc, X, pu, 0.007, 0.002), 'polish', CHROME)
    m.add(N, plate(round_poly([(-0.086, -0.056), (0.086, -0.056), (0.086, 0.056), (-0.086, 0.056)], 0.008, 2), pc + pn * 0.0040, X, pu, 0.0024, 0.0008), 'gloss', srgb('d8d9d6'))
    m.add(N, rod(pc - pn * 0.002 + pu * 0.02, pc - pn * 0.050 + pu * 0.02, 0.012, m.sg(10, 4)), 'gloss', BLACKG)
    e = AXLE_R + V(0, math.cos(-0.92), math.sin(-0.92)) * 0.335
    bullet(m, N, e + V(0.118, 0, 0), e + V(0.158, 0, 0), -1)


# ---------------------------------------------------------------- tank and seat

def tank(m):
    N = 'frame'
    sec = [  # z, half width, top, bottom, height of the widest place (0 bottom .. 1 top)
        (1.180, 0.046, 0.900, 0.822, 0.45), (1.150, 0.078, 0.921, 0.796, 0.45), (1.090, 0.114, 0.940, 0.760, 0.42), (1.000, 0.137, 0.948, 0.738, 0.40), (0.900, 0.142, 0.935, 0.729, 0.38),
        (0.780, 0.129, 0.899, 0.722, 0.37), (0.660, 0.103, 0.846, 0.710, 0.38), (0.560, 0.072, 0.790, 0.699, 0.40), (0.490, 0.040, 0.747, 0.690, 0.45)]
    rows = []
    for z, w, top, bot, mid in sec:
        h = top - bot
        half = [(0, 1.0), (0.34, 0.965), (0.66, 0.855), (0.90, 0.660), (1.0, mid), (0.94, 0.17), (0.74, 0.02)]
        pts = [V(a * w, bot + b * h, z) for a, b in half]
        rows.append([p * V(-1, 1, 1) for p in reversed(pts[1:])] + pts)
    m.add(N, panel(rows, m.sg(40, 9), m.sg(40, 11), 0.004, 0.016, towards=(0, 1, 0), sharp=70), mat='paint')
    # Close both ends with small domes, so that the drop has no open mouth
    S = surface(rows, 42, 46)
    for ring, k in ((S[0], 0.018), (S[-1], -0.014)):
        c = ring.mean(axis=0) + V(0, 0, k * 0.4)
        r2 = ring + (c - ring) * 0.5 + V(0, 0, k * 0.8)
        g = np.array([ring, r2, np.repeat((c + V(0, 0, k * 0.2))[None], len(ring), 0)])
        g = g[:, ::(6 if m.lod else 3)]
        m.add(N, panel(g, raw=True, thick=0, towards=(0, 0, np.sign(k)), sharp=80), mat='paint')
    under = [[V(x * w * 0.73, bot + 0.007 + 0.022 * (1 - x * x), z) for x in (-1, -0.5, 0, 0.5, 1)] for z, w, top, bot, mid in sec]
    m.add(N, panel(under, m.sg(14, 5), m.sg(9, 4), 0, 0, towards=(0, -1, 0)), 'coat', BLACK)
    # Polished strip along the top with the filler cap
    top = surface(rows, 81, 47)[:, 23]
    at = lambda z: V(0, np.interp(z, top[::-1, 2], top[::-1, 1]), z)
    strip = []
    for z, w in ((1.140, 0.012), (1.080, 0.022), (0.980, 0.030), (0.860, 0.030), (0.740, 0.022), (0.620, 0.012), (0.545, 0.006)):
        q = at(z)
        strip.append([q + V(x * w, 0.0040 - 0.006 * x * x * (w / 0.03) ** 2 - (0.0035 if abs(x) == 1 else 0), 0) for x in (-1, -0.8, 0, 0.8, 1)])
    m.add(N, panel(strip, m.sg(30, 7), m.sg(9, 4), 0.001, 0.005, towards=(0, 1, 0)), 'polish', CHROME)
    for z, r in ((0.985, 0.034), (0.865, 0.0)):
        if not r:
            continue
        q = at(z)
        n = unit(np.cross(at(z - 0.03) - at(z + 0.03), (1, 0, 0)))
        n = n if n[1] > 0 else -n
        m.add(N, lathe(q, n, [(-0.004, 0.044), (0.005, 0.0435), (0.008, 0.040), (0.008, 0.0365), (0.012, 0.036), (0.020, 0.0345), (0.026, 0.028), (0.0285, 0.016), (0.029, 0)], m.sg(36, 9)), 'polish', CHROME)


def seat(m):
    N = 'frame'
    st = [  # z, half width, height of the middle, fall of the sides
        (0.545, 0.034, 0.716, 0.018), (0.510, 0.058, 0.702, 0.030), (0.450, 0.094, 0.682, 0.044), (0.380, 0.132, 0.670, 0.054), (0.300, 0.156, 0.669, 0.060), (0.225, 0.162, 0.684, 0.066),
        (0.170, 0.156, 0.712, 0.076), (0.125, 0.142, 0.744, 0.086), (0.085, 0.122, 0.762, 0.084), (0.050, 0.098, 0.760, 0.066), (0.030, 0.076, 0.744, 0.044)]
    shape = ((0, 0.0), (0.40, 0.0), (0.72, 0.07), (0.92, 0.32), (1.0, 0.68), (0.97, 1.0))
    rows = []
    for z, w, y, d in st:
        half = [V(a * w, y - b * d, z) for a, b in shape]
        rows.append([p * V(-1, 1, 1) for p in reversed(half[1:])] + half)
    z0, z1, x0, x1 = SEAT_BOX
    zs, ys = np.array([(s[0], s[2]) for s in reversed(st)]).T

    def uv(p):
        side = abs(p[0]) + max(0.0, np.interp(p[2], zs, ys) - p[1] - 0.008) * 0.85
        return ((p[2] - z0) / (z1 - z0), 1 - (math.copysign(side, p[0]) - x0) / (x1 - x0))
    m.add(N, panel(rows, m.sg(46, 10), m.sg(30, 9), 0.005, 0.020, towards=(0, 1, 0), sharp=75), mat='seat', uv=uv)
    # Its rear end is upholstered too: a shallow bulge from the last arch down to the pan
    e = np.array(rows[-1])
    low = e[0][1]
    end = [[V(p[0] * (1 - 0.06 * t), low + (p[1] - low) * (1 - t), p[2] - 0.012 * math.sin(math.pi * min(1, t * 0.75 + 0.05))) for p in e] for t in (0, 0.25, 0.55, 1)]
    m.add(N, panel(end, m.sg(8, 3), m.sg(30, 9), 0, 0, towards=(0, 0, -1), sharp=75), mat='seat', uv=lambda p: (0.03 + (p[1] - low) * 0.6, 0.5 + p[0] * 2))
    # Pan under it and the rear support down to the crossbar
    rows = [[V(x * w * 0.93, y - d - 0.010 - 0.010 * (1 - x * x), z) for x in (-1, -0.5, 0, 0.5, 1)] for z, w, y, d in st]
    m.add(N, panel(rows, m.sg(16, 5), m.sg(8, 4), 0.003, 0.004, towards=(0, -1, 0)), 'gloss', BLACKG)
    for x in (1,):
        m.add(N, tube([(0.080, 0.630, 0.440), (0.086, 0.632, 0.320), (0.080, 0.652, 0.150)], 0.0100, m.sg(9, 4), m.sg(8, 3)), 'gloss', BLACKG, both=True)


def build(lod=False):
    m = Model(lod)
    wheels(m)
    fork_lower(m)
    steer(m)
    lever(m, 'lever_clutch', 1)
    lever(m, 'lever_brake', -1)
    exhaust(m, engine(m))
    chassis(m)
    swingarm(m)
    tank(m)
    seat(m)
    # Empties: position and local axes (columns X, Y, Z) in the bike's space
    I = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))

    def along(d):
        z = unit(np.cross(d, (0, 1, 0)))
        return d, np.cross(z, d), z
    fl = V(-1, 1, 1)
    m.empties = {
        'grip_l': ('steer', m.grip, along(m.grip_dir)), 'grip_r': ('steer', m.grip * fl, along(m.grip_dir * fl)),
        'peg_l': ('frame', V(0.210, 0.361, 1.160), I), 'peg_r': ('frame', V(-0.210, 0.361, 1.160), I),
        'seat': ('frame', V(0, 0.670, 0.340), I), 'eye': ('frame', EYE, I),
        'light_front': ('steer', m.light, I), 'exhaust_end': ('frame', m.exhaust_end, I)}
    return m
