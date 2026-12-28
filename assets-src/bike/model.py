"""The shape of the first motorcycle, a black power cruiser. Pure geometry; ../moto/build.py turns it into the GLB files.

Our own design: a block of metal between two fat wheels. X = rider's left, Y up, Z forward.
"""
import math
import numpy as np
from common import *  # noqa: F403  colours, wheels and the kit are this script's vocabulary
from pictures import SEAT_BOX

PAINT = (0.011, 0.011, 0.012)
RAKE = math.radians(31)
UP = V(0, math.cos(RAKE), -math.sin(RAKE))      # along the steering axis
FWD = V(0, math.sin(RAKE), math.cos(RAKE))      # square to it
AXLE_F = V(0, 0.33, 1.62)
AXLE_R = V(0, 0.33, 0)
OFFSET = 0.045                                   # the axle sits this far ahead of the steering axis
FOOT = AXLE_F - FWD * OFFSET
T_LOW, T_TOP = 0.510, 0.710                      # heights of the two yokes along the axis
STEER = FOOT + UP * T_TOP
PIVOT = V(0, 0.390, 0.400)
EYE = V(0, 1.56, 0.44)
CRANK = V(0, 0.395, 0.745)
FORK_X = 0.130

GLOSS = srgb('17181a')
SATIN = srgb('26282a')
CASE = srgb('d6d8da')
COPPER = srgb('a8683f')
HOSE = srgb('1a1b1d')
ZY = ((0, 0, 1), (0, 1, 0))
IDENT = (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))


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
    look = dict(tread_kind='road', rim_look=('gloss', srgb('1d1e20')), alloy=5)
    wheel(m, 'wheel_front', AXLE_F, 0.33, 0.070, 0.234, 0.050, True, drop=0.058, **look)
    for s in (1, -1):
        disc(m, 'wheel_front', AXLE_F, s, 0.156, 0.080, 0.034, 6)
    wheel(m, 'wheel_rear', AXLE_R, 0.33, 0.110, 0.218, 0.084, False, drop=0.070, **look)
    disc(m, 'wheel_rear', AXLE_R, -1, 0.130, 0.122, 0.034, 6)
    # Belt pulley: a toothed rim on a dark dish with bright windows
    m.add('wheel_rear', lathe(AXLE_R, (1, 0, 0), [(0.112, 0.090), (0.112, 0.101), (0.114, 0.103), (0.130, 0.103), (0.132, 0.101), (0.132, 0.090)], m.sg(56, 14)), 'brushed', srgb('8d8f91'))
    holes = [ring2d(0.030, 12)] + ([] if m.lod else [ring2d(0.018, 9, 0.064 * math.cos(a), 0.064 * math.sin(a)) for a in np.arange(5) * 2 * math.pi / 5])
    m.add('wheel_rear', holed(ring2d(0.092, m.sg(34, 10)), holes, AXLE_R + V(0.124, 0, 0), (0, 1, 0), (0, 0, 1), 0.008), 'gloss', GLOSS)
    m.add('wheel_rear', lathe(AXLE_R, (1, 0, 0), [(0.060, 0.046), (0.112, 0.044), (0.130, 0.036), (0.130, 0.012)], m.sg(24, 7)), 'gloss', GLOSS)


# ---------------------------------------------------------------- front end

def fork_lower(m):
    N, x, f = 'fork_lower', FORK_X, OFFSET
    m.add(N, tube([W(x, 0.03, f), W(x, 0.42, f)], 0.0225, m.sg(20, 7)), 'polish', srgb('9a9ca0'), both=True)
    m.add(N, lathe(W(x, -0.050, f), UP, [(0, 0), (0, 0.024), (0.008, 0.032), (0.090, 0.034), (0.130, 0.0325), (0.140, 0.029), (0.142, 0.0225)], m.sg(24, 7)), 'gloss', GLOSS, both=True)
    m.add(N, rbox(AXLE_F + V(x - 0.004, 0, 0), (0.056, 0.070, 0.078), 0.016, 2, UP, FWD), 'gloss', GLOSS, both=True)
    m.add(N, rod(AXLE_F - V(x + 0.036, 0, 0), AXLE_F + V(x + 0.036, 0, 0), 0.0150, m.sg(14, 5), 0.002), 'brushed', STEEL)
    m.add(N, lathe(AXLE_F + V(x + 0.024, 0, 0), (1, 0, 0), [(0, 0.024), (0.010, 0.0235), (0.014, 0.020), (0.010, 0.014), (0.010, 0)], m.sg(20, 6)), 'polish', ALU, both=True, far=False)
    # Calipers behind the legs, bolted on at both ends
    mid = AXLE_F + UP * 0.078 - FWD * 0.114
    t = unit(UP * 0.85 + FWD * 0.53)
    m.add(N, rbox(mid + V(0.084, 0, 0), (0.070, 0.062, 0.128), 0.015, 2, np.cross((1, 0, 0), t), t), 'gloss', srgb('242527'), both=True)
    for k in (-1, 1):
        q = mid + t * 0.029 * k
        m.add(N, rod(q + V(0.117, 0, 0), q + V(0.1235, 0, 0), 0.0190, 16, 0.003), 'brushed', srgb('8d8f91'), both=True, far=False)
        m.add(N, rod(mid + t * 0.042 * k + V(0.112, 0, 0) + FWD * 0.012, W(x, 0.09 + 0.05 * k, f - 0.014), 0.0125, 8), 'gloss', GLOSS, both=True, far=False)
    m.add(N, tube([mid + V(0.100, 0, 0) + t * 0.062, W(0.104, 0.21, -0.030), W(0.106, 0.30, 0.004), W(0.098, 0.40, 0.012)], 0.0042, 6, 14), 'coat', HOSE, both=True, far=False)
    # Mudguard: short and thick-lipped, on two forged arms
    rows = []
    for a, wd in ((-66, 0.70), (-56, 0.90), (-34, 1.0), (-8, 1.0), (14, 0.94), (27, 0.76), (34, 0.52)):
        a = math.radians(a)
        d = V(0, math.cos(a), math.sin(a))
        rows.append([AXLE_F + V(px * wd, 0, 0) + d * (0.350 + dr * wd) for px, dr in ((-0.086, -0.058), (-0.084, -0.030), (-0.066, -0.006), (-0.026, 0.004), (0, 0.007), (0.026, 0.004), (0.066, -0.006), (0.084, -0.030), (0.086, -0.058))])
    m.add(N, panel(rows, m.sg(24, 7), m.sg(18, 6), 0.004, 0.010, back=not m.lod, towards=(0, 1, 0), sharp=60), mat='paint')
    out = round_poly([(-0.040, 0.06), (0.030, 0.06), (0.020, 0.20), (0.050, 0.335), (-0.085, 0.300), (-0.030, 0.19)], 0.016, 2)
    m.add(N, plate(out, W(0.094, 0, 0.028), FWD, UP, 0.010, 0.003), 'gloss', GLOSS, both=True)


def steer(m):
    N, x, f = 'steer', FORK_X, OFFSET
    prof = [(0, 0.0225), (0, 0.0290), (0.010, 0.0335), (0.030, 0.0345), (0.036, 0.0320), (0.200, 0.0320), (0.206, 0.0300), (0.465, 0.0300), (0.472, 0.0270), (0.474, 0)]
    m.add(N, lathe(W(x, 0.262, f), UP, prof, m.sg(28, 8)), 'gloss', GLOSS, both=True)
    m.add(N, lathe(W(x, 0.734, f), UP, [(0, 0.0230), (0.005, 0.0225), (0.008, 0.0170), (0.004, 0.0130), (0.004, 0)], m.sg(20, 6)), 'brushed', ALU, both=True, far=False)
    m.add(N, lathe(W(x, 0.296, f), UP, [(0, 0.0348), (0.001, 0.0356), (0.005, 0.0356), (0.006, 0.0348)], m.sg(28, 8)), 'polish', ALU, both=True, far=False)
    for t, h in ((T_LOW, 0.044), (T_TOP, 0.030)):
        out = [(-0.176, 0.030), (-0.166, 0.078), (-0.136, 0.092), (-0.096, 0.080), (-0.055, 0.050), (0.055, 0.050), (0.096, 0.080), (0.136, 0.092), (0.166, 0.078), (0.176, 0.030), (0.140, 0.000), (0.048, -0.044), (-0.048, -0.044), (-0.140, 0.000)]
        m.add(N, plate(round_poly(out, 0.022, m.sg(3, 1)), W(0, t, 0), (1, 0, 0), FWD, h, 0.006, 1), 'coat', SATIN)
        for sx in (1, -1):
            m.add(N, bolt(W(sx * 0.168, t, 0.050), (sx, 0, 0), 0.0050, 0.005), 'polish', STEEL, far=False)
    m.add(N, lathe(W(0, T_TOP + 0.014, 0), UP, [(0, 0.024), (0.006, 0.024), (0.011, 0.018), (0.012, 0)], m.sg(20, 6)), 'brushed', ALU)
    # Wide, rather flat bar on two solid blocks
    bc = W(0, T_TOP + 0.070, 0.0)
    gc = m.grip = V(0.400, 1.050, 0.880)
    d = m.grip_dir = unit(V(0.800, -0.070, -0.600))
    g0, g1 = gc - d * 0.068, gc + d * 0.064
    left = [bc, bc + V(0.070, 0, 0), V(0.130, 0.995, 1.160), V(0.215, 1.052, 1.080), V(0.285, 1.066, 0.990), g0 - d * 0.024, g0, g1]
    r = [0.0160, 0.0160, 0.0160, 0.0158, 0.0145, 0.0125, 0.0125, 0.0125]
    bar = [p * V(-1, 1, 1) for p in reversed(left[1:])] + left
    m.add(N, tube(bar, r[:0:-1] + r, m.sg(17, 6), m.sg(52, 17)), 'coat', SATIN)
    for sx in (1, -1):
        b = bc + V(sx * 0.050, 0, 0)
        m.add(N, rbox(b - UP * 0.032, (0.042, 0.066, 0.050), 0.009, 1, UP, FWD), 'coat', SATIN)
        m.add(N, rbox(b + UP * 0.013, (0.044, 0.018, 0.054), 0.006, 1, UP, FWD), 'brushed', srgb('8d8f91'))
        for k in (-0.018, 0.018):
            m.add(N, rod(b + UP * 0.020 + FWD * k, b + UP * 0.0265 + FWD * k, 0.0045, 7), 'polish', STEEL, far=False)
    # Thick grips with bright ends
    L = np.linalg.norm(g1 - g0)
    prof = [(0, 0.0125), (0, 0.0225), (0.005, 0.0230), (0.009, 0.0190)]
    k = 7
    for i in range(k):
        a, w = 0.010 + (L - 0.012) * i / k, (L - 0.012) / k
        prof += [(a, 0.0186), (a + w * 0.2, 0.0202), (a + w * 0.8, 0.0202)]
    prof += [(L, 0.0186), (L, 0.012)]
    if m.lod:
        prof = [(0, 0.0125), (0, 0.020), (L, 0.020), (L, 0.0125)]
    m.add(N, lathe(g0, d, prof, m.sg(17, 6), sharp=50), 'rubber', srgb('1f2021'), both=True)
    m.add(N, lathe(g1, d, [(0, 0.012), (0, 0.0205), (0.004, 0.0215), (0.018, 0.0205), (0.024, 0.0150), (0.024, 0)], m.sg(20, 6)), 'brushed', srgb('a9abad'), both=True)
    out = unit(np.cross((0, 1, 0), d))
    out = out if out[2] > 0 else -out         # away from the rider: where the levers are
    s0 = g0 - d * 0.022
    for sx in (1, -1):
        def pl(p, surf='coat', tint=SATIN, far=True):
            m.add(N, p if sx > 0 else p.flipped(), surf, tint, far=far)
        pl(rbox(s0, (0.050, 0.050, 0.034), 0.011, 2, (0, 1, 0), d))
        fr = s0 - out * 0.026 + V(0, 0.004, 0)
        pl(rbox(fr, (0.008, 0.032, 0.026), 0.003, 1, (0, 1, 0), d), 'gloss', GLOSS, False)
        for q, dy in enumerate((0.010, -0.001, -0.011)):
            pl(rbox(fr - out * 0.005 + V(0, dy, 0), (0.006, 0.007, 0.017), 0.002, 1, (0, 1, 0), d), 'gloss', RED if sx < 0 and q == 0 else srgb('6d7074'), False)
    p0 = g0 - d * 0.052
    pv = m.lever_pivot = p0 + out * 0.042 + d * 0.016
    m.lever_dir, m.lever_out = d, out
    m.add(N, tube([p0 - d * 0.013, p0 + d * 0.013], 0.0225, m.sg(16, 6)), 'coat', SATIN, both=True)
    m.add(N, rbox((p0 + pv) / 2 + out * 0.003, (0.042, 0.026, 0.028), 0.007, 1, (0, 1, 0), d), 'coat', SATIN, both=True)
    fl = V(-1, 1, 1)
    pot = p0 + out * 0.040 - d * 0.022 + V(0, 0.012, 0)
    m.add(N, rbox(pot, (0.046, 0.034, 0.068), 0.009, 2, (0, 1, 0), d).flipped(), 'coat', SATIN)
    m.add(N, rbox(pot + V(0, 0.021, 0), (0.049, 0.008, 0.072), 0.003, 1, (0, 1, 0), d).flipped(), 'brushed', srgb('8d8f91'))
    m.add(N, tube([q * fl for q in (pot - d * 0.034, V(0.225, 1.060, 1.120), W(0.120, 0.72, 0.110), W(0.085, 0.60, 0.090))] + [W(0.050, 0.50, 0.075), W(0.090, 0.40, 0.012)], 0.0046, 6, 26), 'coat', HOSE, far=False)
    for q in (1, -1):
        m.add(N, tube([p * V(q, 1, 1) for p in (s0 + V(0, -0.022, 0.010), V(0.235, 1.030, 1.090), V(0.140, 0.975, 1.190), W(0.050, 0.62, 0.030), W(0.012, 0.56, 0))], 0.0050, 6, 20), 'coat', HOSE, far=False)
    # Round mirrors on stout stems
    c = V(0.430, 1.205, 0.985)
    n = unit(V(-0.34, 0.16, -0.92))
    k = m.sg(34, 10)
    m.add(N, lathe(c, n, [(0.003, 0.0535), (0.004, 0.0575), (0.000, 0.0600), (-0.008, 0.0600), (-0.020, 0.0520), (-0.028, 0.0330), (-0.030, 0)], k), 'gloss', GLOSS, both=True)
    m.add(N, lathe(c, n, [(0.0030, 0.0540), (0.0031, 0)], k), mat='mirror', both=True)
    m.add(N, tube([p0 + V(0, 0.018, 0), p0 + V(0.006, 0.070, 0.020), V(0.408, 1.150, 1.008), c - n * 0.026], [0.0100, 0.0080, 0.0075, 0.0100], m.sg(12, 4), m.sg(16, 5)), 'coat', SATIN, both=True)
    lamp(m, N)
    # Round instrument above the bar, black with a thin bright ring
    n = m.dash_n = unit(V(0, 0.52, -0.854))
    c = m.dash_c = bc + V(0, 0.058, 0.050)
    m.add(N, lathe(c, n, [(-0.040, 0), (-0.038, 0.030), (-0.022, 0.0540), (0.004, 0.0600), (0.010, 0.0600)], m.sg(34, 10)), 'coat', SATIN)
    m.add(N, lathe(c, n, [(0.009, 0.0602), (0.014, 0.0595), (0.015, 0.0560), (0.006, 0.0545)], m.sg(34, 10)), 'polish', ALU)
    m.add(N, lathe(c, n, [(0.006, 0.0550), (0.0062, 0)], m.sg(34, 10)), 'gloss', srgb('0e0f10'))
    u = np.cross((1, 0, 0), n)
    u = u if u[1] > 0 else -u
    q = [c + V(sx * 0.0450, 0, 0) + u * sy * 0.0253 + n * 0.0070 for sx, sy in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
    s = Part(q, [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    if np.cross(q[1] - q[0], q[2] - q[0]) @ n < 0:
        s = Part(q, [(3, 2, 1, 0)], [[(0, 1), (1, 1), (1, 0), (0, 0)]])
    m.add(N, s, mat='dash_screen')
    m.add(N, tube([c - n * 0.030, W(0, T_TOP + 0.040, 0.050), W(0, T_TOP, 0.040)], 0.0130, m.sg(10, 4), m.sg(6, 3)), 'coat', SATIN)


def lamp(m, N):
    """Large round lamp with a ring of light, close to the clamps, in a small cowl with a short dark screen."""
    c = W(0, 0.600, 0.175)
    ax = unit(V(0, -0.03, 1))
    R = 0.096
    m.add(N, lathe(c, ax, [(-0.115, 0), (-0.112, 0.030), (-0.095, 0.062), (-0.060, 0.088), (-0.010, 0.101), (0.016, R + 0.001)], m.sg(44, 12)), 'gloss', GLOSS)
    m.add(N, lathe(c, ax, [(0.014, R), (0.018, R + 0.006), (0.032, R + 0.005), (0.038, R - 0.001), (0.036, R - 0.006)], m.sg(44, 12)), 'polish', CHROME)
    m.add(N, lathe(c, ax, [(0.034, R - 0.005), (0.036, R - 0.010), (0.033, R - 0.020), (0.024, R - 0.022)], m.sg(44, 12), sharp=80), mat='headlight')
    m.add(N, lathe(c, ax, [(0.026, R - 0.021), (0.004, 0.060), (-0.006, 0.040), (-0.006, 0)], m.sg(34, 10), sharp=60).inside_out(), 'polish', srgb('4a4d51'))
    m.add(N, lathe(c, ax, [(-0.006, 0.0440), (0.014, 0.0440), (0.016, 0.0410), (0.012, 0.0370)], m.sg(30, 8)), 'polish', ALU, far=False)
    m.add(N, lathe(c, ax, [(0.004, 0.0375), (0.015, 0.0280), (0.020, 0.0150), (0.021, 0)], m.sg(28, 8), sharp=80), mat='headlight')
    if not m.lod:
        for sy in (1, -1):  # a bar across the bowl divides high and low beam
            m.add(N, rbox(c + V(sy * 0.0590, 0, 0.014), (0.030, 0.007, 0.010), 0.002, 1), 'gloss', GLOSS)
    m.light = c + ax * 0.05
    # Cowl: a black hood that grips the lamp from above and runs back to the clamps
    rows = []
    for z, r, spread, dy in ((0.022, 0.1040, 98, 0.0), (-0.004, 0.1080, 104, 0.002), (-0.060, 0.1120, 100, 0.010), (-0.120, 0.1150, 86, 0.020)):
        rows.append([c + V(r * 1.05 * math.sin(a), r * math.cos(a) + dy, z) for a in np.radians(np.linspace(-spread, spread, 9))])
    m.add(N, panel(rows, m.sg(12, 4), m.sg(30, 9), 0.004, 0.010, back=not m.lod, towards=(0, 1, 0), sharp=60), mat='paint')
    for sx in (1, -1):
        m.add(N, rbox(c + V(sx * 0.114, -0.004, -0.055), (0.016, 0.034, 0.086), 0.005, 1), 'coat', SATIN)
    # Flyscreen: short, dark, bowed
    rows = []
    for h, w, z in ((0.108, 0.098, 0.004), (0.150, 0.118, -0.030), (0.200, 0.118, -0.072), (0.246, 0.096, -0.114), (0.264, 0.070, -0.132)):
        rows.append([c + V(x * w, h - 0.022 * x * x * (1 if h < 0.2 else 0.7), z - 0.055 * x * x) for x in (-1, -0.8, -0.4, 0, 0.4, 0.8, 1)])
    m.add(N, panel(rows, m.sg(16, 5), m.sg(20, 7), 0.0035, 0.004, towards=(0, 0.3, 1), sharp=60), mat='glass')
    for sx in (1, -1):
        for h, z in ((0.128, -0.036), (0.176, -0.074)):
            m.add(N, lathe(c + V(sx * 0.080, h, z), (sx * 0.4, 0.5, 0.8), [(-0.014, 0.006), (0.006, 0.008), (0.010, 0.006), (0.011, 0)], 10), 'polish', ALU, far=False)
        m.add(N, tube([W(sx * 0.080, T_TOP, 0.060), c + V(sx * 0.080, 0.180, -0.082)], 0.0080, m.sg(8, 4)), 'coat', SATIN, far=False)
    bullet(m, N, W(0.160, T_LOW + 0.070, 0.050), V(0.215, 0, 0) + W(0, T_LOW + 0.070, 0.060), 1)


def bullet(m, node, a, b, facing):
    """Indicator: a small turned body on a stub, lens at its end. On both sides."""
    m.add(node, tube([a, b], 0.0080, m.sg(9, 4)), 'coat', SATIN, both=True)
    c, fw = b + unit(b - a) * 0.012, V(0, 0, facing)
    m.add(node, lathe(c, fw, [(-0.042, 0), (-0.040, 0.009), (-0.028, 0.0190), (-0.008, 0.0235), (0.012, 0.0250), (0.016, 0.0240), (0.015, 0.0215)], m.sg(20, 6)), 'gloss', GLOSS, both=True)
    lens = lathe(c, fw, [(0.014, 0.0218), (0.022, 0.0180), (0.027, 0.0100), (0.028, 0)], m.sg(18, 6), sharp=80)
    m.add(node, lens, mat='indicator_l')
    m.add(node, lens.flipped(), mat='indicator_r')


def lever(m, node, sx):
    pv, d, o = m.lever_pivot, m.lever_dir, m.lever_out
    pts = [pv, pv + d * 0.030 + o * 0.012, pv + d * 0.080 + o * 0.010, pv + d * 0.130 + o * 0.002, pv + d * 0.162 - o * 0.004, pv + d * 0.174 - o * 0.004]
    a = tube(pts, [0.0100, 0.0088, 0.0074, 0.0070, 0.0076, 0.0100], m.sg(12, 4), m.sg(24, 6), flat=1.5, hint=o)
    b = rod(pv - V(0, 0.014, 0), pv + V(0, 0.014, 0), 0.0095, m.sg(12, 5), 0.0015)
    for p, look in ((a, ('gloss', srgb('242527'))), (b, ('brushed', STEEL))):
        m.add(node, p if sx > 0 else p.flipped(), *look)


# ---------------------------------------------------------------- the V-twin

def cylinder(m, way):
    """way = 1: the front cylinder, -1: the rear one."""
    N = 'frame'
    lean = math.radians(29) * way
    L, Lf = V(0, math.cos(lean), math.sin(lean)), V(0, -math.sin(lean), math.cos(lean))

    def E(x, a, b):
        """x across; a up the bore from the crank; b square to it, towards the outside of the V."""
        return CRANK + L * a + Lf * b * way + V(x, 0, 0)
    seg = m.sg(38, 10)
    square = lambda t: 1 + 0.055 * math.cos(4 * t + math.pi)
    black = srgb('232426')
    m.add(N, rbox(E(0, 0.150, 0), (0.176, 0.026, 0.176), 0.007, 1, L, Lf), 'brushed', CASE)
    a0, pitch, fins = 0.164, 0.0160, 7
    ro, ri, th = 0.0960, 0.0720, 0.0058
    if m.lod:
        m.add(N, lathe(E(0, a0, 0), L, [(0, 0), (0, 0.090), (pitch * fins, 0.090), (pitch * fins, 0)], 10), 'coat', black)
    else:
        prof = [(0, ri)]
        for i in range(fins):
            a = i * pitch + 0.005
            prof += [(a, ri), (a + 0.0008, ro), (a + th, ro), (a + th + 0.0008, ri)]
        prof += [(fins * pitch, ri)]
        p = lathe(E(0, a0, 0), L, prof, seg, hint=(1, 0, 0), sharp=30, wobble=square)
        tip = lambda k: k // seg % 4 == 2  # the outer face of every fin is machined
        m.add(N, Part(p.v, [f for k, f in enumerate(p.f) if not tip(k)], None, 30), 'gloss', black)
        m.add(N, Part(p.v, [f for k, f in enumerate(p.f) if tip(k)], None, 30), 'brushed', srgb('5c5e61'))
    h0 = a0 + fins * pitch
    m.add(N, rbox(E(0, h0 + 0.032, 0), (0.168, 0.066, 0.150), 0.012, 1, L, Lf), 'coat', black)
    if not m.lod:
        for i in range(3):
            wx, wz = 0.1010, 0.0940
            out = round_poly([(-wx, -wz), (wx, -wz), (wx, wz), (-wx, wz)], 0.030, 2)
            q = E(0, h0 + 0.012 + i * 0.0180, 0)
            m.add(N, plate(out, q, (1, 0, 0), Lf, 0.0066, 0), 'gloss', black)
            ring = [q + V(p[0], 0, 0) * 1.006 + Lf * p[1] * 1.006 for p in out]
            m.add(N, loft([[p - L * 0.003 for p in ring], [p + L * 0.003 for p in ring]], False, 60), 'brushed', srgb('85888b'))
    # Wide rocker cover: black, two machined ribs along it
    r0 = h0 + 0.064
    rings = []
    for a, wx, wz, r in ((0.0, 0.1000, 0.0830, 0.025), (0.003, 0.1010, 0.0840, 0.026), (0.022, 0.1000, 0.0820, 0.028), (0.036, 0.0910, 0.0720, 0.030), (0.044, 0.0740, 0.0560, 0.028), (0.046, 0.0500, 0.0360, 0.020)):
        rings.append([E(p[0], r0 + a, 0) + Lf * p[1] for p in round_poly([(-wx, -wz), (wx, -wz), (wx, wz), (-wx, wz)], r, m.sg(5, 1))])
    m.add(N, loft(rings, True, 34), 'gloss', GLOSS)
    for b in (-0.026, 0.026):
        m.add(N, rbox(E(0, r0 + 0.043, b), (0.150, 0.010, 0.010), 0.003, 1, L, Lf), 'brushed', ALU, far=False)
    for x in (-0.084, 0.084):
        for b in (-0.062, 0.062):
            m.add(N, bolt(E(x, r0 + 0.036, b), L, 0.0058, 0.008), 'polish', STEEL, far=False)
    # Push rod tubes, right side
    for foot_z, b in ((0.044, -0.026), (0.086, 0.044)):
        a, e = CRANK + V(-0.126, 0.134, foot_z * way), E(-0.098, h0 + 0.012, b)
        v = e - a
        LL = np.linalg.norm(v)
        prof = [(0, 0.0180), (0.010, 0.0180), (0.012, 0.0140), (LL * 0.50, 0.0140), (LL * 0.51, 0.0165), (LL * 0.56, 0.0165), (LL * 0.57, 0.0110), (LL, 0.0110)]
        m.add(N, lathe(a, v, prof if not m.lod else [(0, 0.013), (LL, 0.012)], m.sg(16, 5)), 'polish', CHROME)
    m.add(N, rbox(CRANK + V(-0.122, 0.118, 0.064 * way), (0.048, 0.040, 0.084), 0.007, 1), 'brushed', CASE)
    pl = E(0.104, h0 + 0.034, 0.012)
    m.add(N, rod(E(0.080, h0 + 0.030, 0.012), pl, 0.0100, 8), 'gloss', GLOSS, far=False)
    m.add(N, tube([pl, pl + V(0.018, 0.010, -0.01 * way), pl + V(0.010, 0.050, -0.03 * way), V(0.070, 0.745, 0.745 + 0.03 * way)], 0.0055, 6, 14), 'gloss', GLOSS, far=False)
    return E, h0


def engine(m):
    N = 'frame'
    c = CRANK
    n = m.sg(24, 7)
    # Crankcase and gearbox in one long casting between the pegs
    a, b = (c[2], c[1]), (0.500, 0.395)
    m.add(N, plate(capsule(a, 0.150, b, 0.118, n), (0, 0, 0), *ZY, 0.226, 0.014, 1 if m.lod else 2), 'cast', srgb('9b9da0'))
    m.add(N, rbox(c + V(0, 0.122, 0), (0.208, 0.070, 0.260), 0.020, 2, taper=(0.92, 0.72)), 'cast', srgb('9b9da0'))
    m.add(N, rbox((0, 0.520, 0.500), (0.200, 0.060, 0.170), 0.016, 1), 'cast', srgb('6a6c6f'))
    tops = [cylinder(m, w) for w in (1, -1)]

    def cover(sx, x0, za, ra, zb, rb, y, steps, surf='brushed', tint=CASE):
        rings = [[V(sx * (x0 + h), q[1], q[0]) for q in capsule((za, y), ra - i, (zb, y), rb - i, n)] for h, i in steps]
        m.add(N, loft(rings, True, 32), surf, tint)

    def dome(sx, x0, z, y, prof, surf, tint):
        m.add(N, lathe((sx * x0, y, z), (sx, 0, 0), prof, m.sg(36, 10)), surf, tint)
    crown = [(0, 0), (0.024, 0.001), (0.035, 0.006), (0.041, 0.017), (0.0405, 0.022), (0.047, 0.025), (0.053, 0.036), (0.057, 0.064)]
    if m.lod:
        crown = [(0, 0), (0.035, 0.006), (0.053, 0.036)]
    # Left: wide primary cover. Right: clutch cover and gearbox cover, all polished cases
    cover(1, 0.108, c[2], 0.134, 0.500, 0.108, 0.390, crown)
    dome(1, 0.160, c[2], 0.390, [(0, 0.088), (0.008, 0.087), (0.018, 0.080), (0.022, 0.066), (0.019, 0.062), (0.019, 0.044), (0.024, 0.040), (0.026, 0)], 'polish', CHROME)
    dome(1, 0.160, 0.505, 0.390, [(0, 0.068), (0.008, 0.067), (0.015, 0.060), (0.016, 0.046), (0.012, 0.042), (0.012, 0)], 'gloss', GLOSS)
    cover(-1, 0.108, 0.560, 0.100, 0.440, 0.074, 0.395, [(0, 0), (0.018, 0.001), (0.028, 0.008), (0.034, 0.026)])
    cover(-1, 0.108, c[2] + 0.010, 0.136, c[2] - 0.050, 0.124, 0.390, [(0, 0), (0.026, 0.001), (0.036, 0.006), (0.042, 0.018)] if not m.lod else [(0, 0), (0.036, 0.008)])
    dome(-1, 0.146, c[2], 0.392, [(0, 0.104), (0.010, 0.103), (0.020, 0.096), (0.024, 0.084), (0.021, 0.080), (0.021, 0.058), (0.027, 0.054), (0.030, 0.034), (0.031, 0)], 'polish', CHROME)
    if not m.lod:
        o = capsule((c[2], 0.390), 0.122, (0.500, 0.390), 0.096, 24)
        for i in range(0, len(o), 4):
            m.add(N, bolt((0.1455, o[i][1], o[i][0]), (1, 0, 0), 0.0055, 0.005), 'polish', STEEL)
        for i in range(6):
            q = i * math.pi / 3 + 0.3
            m.add(N, bolt((-0.1665, 0.392 + 0.069 * math.cos(q), c[2] + 0.069 * math.sin(q)), (-1, 0, 0), 0.0050, 0.004), 'polish', STEEL)
    # Intake and the round air cleaner in the V on the right
    (Ef, h0), (Er, _) = tops
    mid = V(-0.030, 0.655, c[2])
    m.add(N, rbox((0, 0.690, c[2]), (0.120, 0.110, 0.150), 0.020, 1), 'coat', SATIN)
    m.add(N, rod(mid, mid + V(-0.105, 0, 0), 0.0400, m.sg(20, 7), 0.004), 'coat', SATIN)
    ac, X = mid + V(-0.100, 0.0, 0), (-1, 0, 0)
    k = m.sg(52, 12)
    m.add(N, lathe(ac, X, [(0, 0), (0, 0.086), (0.004, 0.0900), (0.012, 0.0900), (0.014, 0.084), (0.014, 0.060)], k), 'gloss', GLOSS)
    if not m.lod:
        pleats = lathe(ac, X, [(0.014, 0.078), (0.044, 0.078)], 60, sharp=10)
        for i in range(1, len(pleats.v), 2):
            pleats.v[i] = ac + (pleats.v[i] - ac) * V(1, 0.93, 0.93)
        m.add(N, pleats, 'coat', srgb('5a3a28'))
    m.add(N, lathe(ac, X, [(0.044, 0.060), (0.044, 0.0880), (0.049, 0.0910), (0.058, 0.0890), (0.064, 0.0820)], k), 'polish', ALU)
    m.add(N, lathe(ac, X, [(0.0635, 0.0825), (0.068, 0.0700), (0.066, 0.0640), (0.066, 0.0480), (0.071, 0.0440), (0.076, 0.0260), (0.077, 0)], k), 'gloss', GLOSS)
    # The same place on the left: a machined cover over the coils
    m.add(N, lathe((0.050, 0.655, c[2]), (1, 0, 0), [(0, 0.070), (0.050, 0.070), (0.058, 0.066), (0.060, 0.054), (0.056, 0.050), (0.056, 0.030), (0.062, 0.026), (0.063, 0)], m.sg(34, 10)), 'gloss', GLOSS)
    m.add(N, lathe((0.108, 0.655, c[2]), (1, 0, 0), [(0, 0.0665), (0.003, 0.0650), (0.003, 0.0560), (0, 0.0545)], m.sg(34, 10)), 'polish', ALU, far=False)
    return tops


def exhaust(m, tops):
    N = 'frame'
    (Ef, h0), (Er, _) = tops
    steel = srgb('8a8178')

    def pipe(port, out, path, end, tilt):
        m.add(N, tube([port - out * 0.030, port] + path, 0.0270, m.sg(18, 6), m.sg(28, 10)), 'brushed', steel)
        m.add(N, lathe(port - out * 0.020, out, [(0, 0.042), (0.012, 0.042), (0.016, 0.036), (0.028, 0.029), (0.028, 0.027)], m.sg(20, 6)), 'brushed', STEEL, far=False)
        a = path[-1] + V(0, 0, 0.02)
        d = unit(end - a)
        L = np.linalg.norm(end - a)
        u = unit(V(0, 1, 0) - d * d[1])
        w = np.cross(d, u)
        k = m.sg(25, 8)

        def ring(s, r, cut=0.0):
            return [a + d * (s - r * math.cos(q) * cut) + u * math.cos(q) * r + w * math.sin(q) * r * 0.94 for q in np.arange(k) * 2 * math.pi / k]
        cut = 0.55
        m.add(N, loft([ring(0, 0.0290), ring(0.030, 0.0380), ring(0.055, 0.0445), ring(0.064, 0.0455), ring(L * 0.5, 0.0480), ring(L - 0.075, 0.0480, cut)], True, 40), 'gloss', GLOSS)
        m.add(N, loft([ring(L - 0.078, 0.0486, cut), ring(L - 0.074, 0.0500, cut), ring(L - 0.004, 0.0500, cut), ring(L, 0.0485, cut), ring(L - 0.002, 0.0415, cut), ring(L - 0.060, 0.0400, cut)], True, 40), 'brushed', ALU)
        m.add(N, Part(ring(L - 0.055, 0.0402, cut), [tuple(range(k))]).inside_out(), 'coat', srgb('0c0c0d'))
        # Slotted shield along the outer side
        r = 0.0525
        rows = [[a + d * L * s + u * math.sin(f) * r - (w if w[0] > 0 else -w) * math.cos(f) * r for f in np.linspace(-0.95, 0.95, 6) * sc] for s, sc in ((0.22, 0.75), (0.32, 1), (0.66, 1), (0.76, 0.75))]
        m.add(N, panel(rows, m.sg(12, 4), m.sg(10, 4), 0.002, 0.005, towards=(-1, 0, 0)), 'brushed', srgb('8d8f91'))
        for s in np.linspace(0.32, 0.66, 6):
            m.add(N, rbox(a + d * L * s - (w if w[0] > 0 else -w) * (r + 0.0006), (0.0020, 0.040, 0.009), 0, 1, u + d * 0.35, d), 'coat', srgb('0c0c0d'), far=False)
        return end
    x = -0.236
    p = Ef(-0.060, h0 + 0.028, 0.092)
    m.exhaust_end = pipe(p, unit(V(-0.35, -0.35, 0.85)), [V(-0.120, 0.570, 1.010), V(-0.160, 0.430, 1.005), V(-0.176, 0.300, 0.955), V(-0.180, 0.232, 0.840), V(-0.195, 0.226, 0.640), V(x, 0.232, 0.430)], V(x - 0.004, 0.262, -0.100), 0)
    p = Er(-0.098, h0 + 0.028, 0.030)
    pipe(p, unit(V(-1, -0.15, -0.25)), [V(-0.166, 0.610, 0.562), V(-0.196, 0.515, 0.530), V(-0.216, 0.405, 0.470), V(x, 0.342, 0.360)], V(x - 0.004, 0.372, -0.100), 0)
    m.add(N, rbox((x + 0.040, 0.320, 0.150), (0.014, 0.140, 0.060), 0.005, 1), 'coat', SATIN)


# ---------------------------------------------------------------- frame, front block, swingarm

def chassis(m):
    N, s = 'frame', m.sg(18, 6)
    m.add(N, rod(W(0, T_LOW + 0.024, 0), W(0, T_TOP - 0.018, 0), 0.042, m.sg(26, 8), 0.006), 'coat', SATIN)
    m.add(N, tube(bent([V(0, 0.855, 1.225), V(0, 0.835, 1.000), V(0, 0.735, 0.560), V(0, 0.690, 0.420)], 0.08, m), 0.0300, s), 'coat', SATIN)
    # Main tubes: from the head, inside the shrouds, under the engine and up to the pivot; a second pair above it
    low = [V(0.045, 0.800, 1.235), V(0.120, 0.560, 1.085), V(0.128, 0.215, 1.020), V(0.128, 0.205, 0.470), V(0.128, 0.390, 0.400), V(0.120, 0.660, 0.440)]
    m.add(N, tube(bent(low, 0.09, m), 0.0220, m.sg(14, 6)), 'gloss', GLOSS, both=True)
    m.add(N, plate(round_poly([(1.090, 0.840), (1.215, 0.880), (1.250, 0.760), (1.150, 0.690)], 0.020, 2), (0.052, 0, 0), *ZY, 0.010, 0.002), 'coat', SATIN, both=True)
    m.add(N, plate(round_poly([(0.330, 0.300), (0.340, 0.460), (0.390, 0.560), (0.470, 0.540), (0.480, 0.400), (0.450, 0.260), (0.380, 0.240)], 0.030, m.sg(4, 1)), (0.139, 0, 0), *ZY, 0.026, 0.006), 'gloss', GLOSS, both=True)
    m.add(N, lathe(PIVOT + V(0.190, 0, 0), (1, 0, 0), [(-0.05, 0.034), (0.006, 0.034), (0.011, 0.029), (0.011, 0.018), (0.016, 0.016), (0.016, 0)], m.sg(24, 8)), 'brushed', ALU, both=True)
    # Dark filler: airbox and electrics between the engine, the tank and the seat; no daylight there
    m.add(N, rbox((0, 0.625, 0.440), (0.210, 0.190, 0.230), 0.020, 1), 'coat', srgb('1c1d1f'))
    m.add(N, rbox((0, 0.520, 1.010), (0.240, 0.540, 0.150), 0.016, 1), 'coat', srgb('1c1d1f'))
    # Radiator, tall, with a slim guard
    c, n = V(0, 0.520, 1.128), unit(V(0, 0.10, 1))
    up = unit(V(0, 1, -0.10))
    m.add(N, rbox(c, (0.280, 0.420, 0.036), 0, 1, up, n), 'fins', srgb('3c3e40'), uv=lambda p: (p[0] * 9.0, 0.06 + 0.88 * ((p - c) @ up / 0.42 + 0.5)))
    if not m.lod:
        for i in range(9):
            q = c + n * 0.027 + up * (-0.19 + i * 0.0475)
            m.add(N, rbox(q, (0.290, 0.006, 0.008), 0, 1, up, n), 'gloss', GLOSS)
        m.add(N, rbox(c + n * 0.029, (0.012, 0.420, 0.008), 0, 1, up, n), 'gloss', GLOSS)
    front_block(m)
    # Feet: peg on a forged arm bolted to the engine, gear lever left, brake pedal right
    p = V(0.250, 0.325, 0.800)
    arm = round_poly([(0.760, 0.250), (0.755, 0.300), (0.785, 0.355), (0.820, 0.355), (0.880, 0.300), (0.875, 0.245)], 0.020, m.sg(4, 1))
    m.add(N, plate(arm, (0.172, 0, 0), *ZY, 0.018, 0.004), 'coat', SATIN, both=True)
    m.add(N, rod(p - V(0.088, 0, 0), p - V(0.050, 0, 0), 0.0160, m.sg(14, 6), 0.002), 'brushed', ALU, both=True)
    m.add(N, rbox(p, (0.104, 0.024, 0.044), 0.007, 2), 'brushed', srgb('6d6f72'), both=True)
    for i in range(4):
        m.add(N, rbox(p + V(-0.036 + i * 0.024, 0.012, 0), (0.014, 0.010, 0.036), 0.003, 1), 'rubber', RUBBER, both=True, far=False)
    m.add(N, tube([(0.186, 0.290, 0.850), (0.196, 0.292, 0.910), (0.204, 0.335, 0.965)], 0.0085, m.sg(10, 4), m.sg(8, 3), flat=1.6), 'coat', SATIN)
    m.add(N, rod((0.200, 0.337, 0.966), (0.262, 0.337, 0.966), 0.0130, m.sg(14, 6), 0.003), 'rubber', RUBBER)
    m.add(N, tube([(-0.186, 0.290, 0.850), (-0.198, 0.284, 0.910), (-0.214, 0.318, 0.960)], 0.0095, m.sg(10, 4), m.sg(8, 3), flat=1.6), 'coat', SATIN)
    m.add(N, rbox((-0.234, 0.326, 0.966), (0.064, 0.014, 0.044), 0.005, 1, (0, 0.9, -0.44), (0, 0.44, 0.9)), 'brushed', srgb('8d8f91'))
    m.add(N, tube([(0.140, 0.205, 0.640), (0.166, 0.190, 0.560), (0.172, 0.180, 0.380)], 0.0110, m.sg(10, 5), m.sg(8, 4)), 'coat', SATIN)


def front_block(m):
    """Shrouds beside the radiator and the chin below: they close the front of the engine."""
    N = 'frame'
    # Broad shoulder under the tank, a waist, then a blade that narrows towards the chin
    sh = [
        [(.172, .812, .905), (.200, .822, 1.010), (.202, .836, 1.120), (.176, .846, 1.214)],
        [(.186, .752, .925), (.220, .758, 1.020), (.222, .770, 1.122), (.192, .778, 1.216)],
        [(.196, .690, .955), (.232, .694, 1.035), (.234, .704, 1.126), (.200, .710, 1.214)],
        [(.180, .590, 1.004), (.206, .588, 1.058), (.210, .590, 1.126), (.188, .592, 1.204)],
        [(.172, .440, 1.030), (.196, .428, 1.070), (.198, .420, 1.122), (.180, .414, 1.186)],
        [(.152, .300, 1.016), (.172, .280, 1.058), (.174, .268, 1.106), (.160, .262, 1.160)],
    ]
    m.add(N, panel(sh, m.sg(24, 7), m.sg(16, 5), 0.004, 0.014, towards=(1, 0, 0), sharp=22, crease=2), mat='paint', both=True)
    # Inner cheeks lead the air from the shroud's front edge to the radiator
    ck = [[a, (np.array(a) * 0.5 + np.array([.145, a[1], 1.150]) * 0.5), (.142, a[1], 1.128)] for a in (np.array(r[-1]) - V(0.004, 0, 0.006) for r in sh)]
    m.add(N, panel(ck, m.sg(12, 4), m.sg(5, 3), 0, 0, towards=(-1, 0, 0.6)), 'coat', SATIN, both=True)
    # A slim machined line under the shoulder's edge, and a black grille in the waist
    G = surface(sh, 61, 41, 2)
    gn = grid_normals(G)
    gn = -gn if gn[30, 20, 0] < 0 else gn

    def q(r, s, lift):
        """Point on the shroud: r down (0..1), s forward (0..1)."""
        i, j = min(int(r * 60), 59), min(int(s * 40), 39)
        a, b = r * 60 - i, s * 40 - j
        g = G + gn * lift
        return (g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a
    m.add(N, panel([[q(r, s, 0.004) for s in np.linspace(0.12, 0.90, 7)] for r in (0.300, 0.3167, 0.3334)], m.sg(5, 3), m.sg(16, 4), 0.0015, 0.004, towards=(1, 0, 0)), 'brushed', ALU, both=True)
    for i in range(4):  # satin slots, laid onto the waist
        r0 = 25 + i * 4
        slot = [[q((r0 + k + (4 - e) * 0.5) / 60, s, 0.0022) for e, s in enumerate((0.26, 0.38, 0.50, 0.62, 0.74))] for k in (0, 2)]
        m.add(N, panel(slot, raw=True, thick=0.0015, roll=0.003, towards=(1, 0, 0)), 'coat', srgb('3a3c3f'), both=True, far=False)

    # Upper bridge between both shrouds, above the radiator
    br = [[V(x * w, y - 0.012 * x * x, z) for x in (-1, -0.5, 0, 0.5, 1)] for z, y, w in ((1.196, 0.755, 0.186), (1.170, 0.795, 0.186), (1.090, 0.820, 0.186))]
    m.add(N, panel(br, m.sg(6, 3), m.sg(12, 4), 0, 0, towards=(0, 1, 0.4)), 'coat', SATIN)
    # Chin and belly pan
    rows = []
    for z, y, w in ((1.178, 0.345, 0.150), (1.165, 0.270, 0.156), (1.120, 0.205, 0.150), (1.000, 0.176, 0.140), (0.800, 0.170, 0.136), (0.600, 0.176, 0.130), (0.470, 0.196, 0.120)):
        up = 0.085 if z < 1.15 else 0.02
        rows.append([V(x * w, y + h * up, z) for x, h in ((-1.10, 1.0), (-1.06, 0.42), (-0.90, 0.06), (-0.4, 0), (0, 0), (0.4, 0), (0.90, 0.06), (1.06, 0.42), (1.10, 1.0))])
    m.add(N, panel(rows, m.sg(22, 7), m.sg(18, 6), 0.004, 0.008, back=not m.lod, towards=(0, -1, 0.3), sharp=60), 'gloss', GLOSS)


def swingarm(m):
    N = 'swingarm'
    path = curve([(0.150, 0.390, 0.430), (0.160, 0.392, 0.330), (0.170, 0.372, 0.200), (0.171, 0.340, 0.060), (0.171, 0.330, -0.070)], m.sg(12, 5))
    size = curve([(0.052, 0.108, 0), (0.050, 0.116, 0), (0.044, 0.104, 0), (0.040, 0.084, 0), (0.036, 0.062, 0)], len(path))
    rings = []
    for q, t, (w, h, _) in zip(path, np.gradient(path, axis=0), size):
        t = unit(t)
        ax = unit(V(1, 0, 0) - t * t[0])
        ay = np.cross(t, ax)
        rings.append([q + ax * a + ay * b for a, b in round_poly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.012, m.sg(3, 1))])
    m.add(N, loft(rings, True, 50), 'coat', srgb('2c2e30'), both=True)
    m.add(N, rod(PIVOT - V(0.170, 0, 0), PIVOT + V(0.170, 0, 0), 0.040, m.sg(22, 7), 0.004), 'coat', SATIN)
    # Machined recess line along the arm
    a, b = V(0.1905, 0.386, 0.290), V(0.1935, 0.345, 0.075)
    m.add(N, rbox((a + b) / 2 - V(0.001, 0, 0), (0.004, 0.022, np.linalg.norm(b - a)), 0.0015, 1, (0, 1, 0), b - a), 'brushed', ALU, both=True, far=False)
    m.add(N, rod(AXLE_R - V(0.186, 0, 0), AXLE_R + V(0.186, 0, 0), 0.0150, m.sg(14, 5), 0.002), 'brushed', STEEL)
    m.add(N, lathe(AXLE_R + V(0.186, 0, 0), (1, 0, 0), [(0, 0.027), (0.008, 0.027), (0.013, 0.022), (0.013, 0.012), (0.009, 0.010), (0.009, 0)], m.sg(22, 7)), 'polish', ALU, both=True)
    # Belt, and its cover on the arm
    x, c1 = 0.123, V(0, 0.395, 0.480)
    d = c1 - AXLE_R
    D, base = np.linalg.norm(d), math.atan2(d[1], d[2])
    r0, r1 = 0.105, 0.046
    k = math.acos((r0 - r1) / D)
    P = lambda c, r, q: c + V(x, r * math.sin(q), r * math.cos(q))
    loop = [P(AXLE_R, r0, q) for q in np.linspace(base + k, base + 2 * math.pi - k, m.sg(30, 8))] + [P(c1, r1, q) for q in np.linspace(base - k, base + k, m.sg(12, 4))]
    mid = np.mean(loop, axis=0)
    rings = []
    for p, q in zip(loop, loop[1:] + loop[:1]):
        cc = AXLE_R + d * np.clip((p - AXLE_R) @ d / D ** 2, 0, 1)
        o = unit(p - cc - V(x, 0, 0))
        rings.append([p + V(-0.008, 0, 0), p + V(0.008, 0, 0), p + V(0.008, 0, 0) + o * 0.005, p + V(-0.008, 0, 0) + o * 0.005])
    m.add(N, loft(rings + rings[:1], False, 50), 'rubber', RUBBER)
    g = [[V(0.108, y + 0.006, z), V(0.124, y + 0.010, z), V(0.142, y + 0.004, z), V(0.150, y - 0.014, z), V(0.150, y - 0.040, z)] for z, y in ((0.330, 0.478), (0.200, 0.476), (0.060, 0.468), (-0.040, 0.446), (-0.100, 0.405))]
    m.add(N, panel(g, m.sg(14, 4), m.sg(8, 3), 0.003, 0.006, back=not m.lod, towards=(0.5, 1, 0)), 'gloss', GLOSS)
    # Rear caliper above the arm on the right
    q = math.radians(30)
    d, t = V(0, math.cos(q), math.sin(q)), V(0, -math.sin(q), math.cos(q))
    m.add(N, rbox(AXLE_R + V(-0.124, 0, 0) + d * 0.112, (0.060, 0.056, 0.104), 0.013, 2, d, t), 'gloss', srgb('242527'))
    # Mudguard that hugs the wheel, carried by forged plates from the arms
    rows = []
    for a, wd in ((74, 0.80), (64, 0.95), (36, 1.0), (4, 1.0), (-28, 1.0), (-52, 0.96), (-66, 0.80), (-72, 0.62)):
        a = math.radians(a)
        dd = V(0, math.cos(a), math.sin(a))
        rows.append([AXLE_R + V(px * wd, 0, 0) + dd * (0.350 + dr) for px, dr in ((-0.134, -0.066), (-0.133, -0.034), (-0.112, -0.004), (-0.064, 0.008), (0, 0.012), (0.064, 0.008), (0.112, -0.004), (0.133, -0.034), (0.134, -0.066))])
    m.add(N, panel(rows, m.sg(36, 9), m.sg(22, 8), 0.004, 0.012, back=True, towards=(0, 1, 0), sharp=60), mat='paint')
    out = round_poly([(0.110, 0.400), (0.060, 0.560), (-0.010, 0.625), (-0.130, 0.590), (-0.215, 0.500), (-0.190, 0.485), (-0.110, 0.540), (-0.020, 0.560), (0.010, 0.500), (0.020, 0.375)], 0.020, 2)
    m.add(N, plate(out, (0.146, 0, 0), *ZY, 0.012, 0.003), 'coat', SATIN, both=True)
    for z, y in ((-0.130, 0.560), (-0.010, 0.592), (0.070, 0.500)):
        m.add(N, bolt((0.152, y, z), (1, 0, 0), 0.0070, 0.006), 'polish', STEEL, both=True, far=False)
    # Number plate (blank) on an arm behind the wheel, with the rear indicators
    e = AXLE_R + V(0, math.cos(-1.02), math.sin(-1.02)) * 0.352
    pn, pu = unit(V(0, 0.36, -1)), unit(V(0, 1, 0.36))
    pc = V(0, 0.465, -0.405)
    X = np.cross(pu, pn)
    m.add(N, tube([e + V(0, 0, 0.03), pc - pn * 0.004 + pu * 0.02], 0.0180, m.sg(10, 4), flat=0.6), 'coat', SATIN)
    m.add(N, plate(round_poly([(-0.094, -0.066), (0.094, -0.066), (0.094, 0.066), (-0.094, 0.066)], 0.010, 2), pc, X, pu, 0.008, 0.002), 'coat', SATIN)
    m.add(N, plate(round_poly([(-0.087, -0.058), (0.087, -0.058), (0.087, 0.058), (-0.087, 0.058)], 0.008, 2), pc + pn * 0.0045, X, pu, 0.0024, 0.0008), 'gloss', srgb('c9cac7'))
    bullet(m, N, pc + pu * 0.082 + V(0.0, 0, 0.012), pc + pu * 0.082 + V(0.112, 0, 0.012), -1)


# ---------------------------------------------------------------- tank, seat, tail

TANK = [  # z, half width, top, lower edge
    (1.172, 0.092, 0.893, 0.800), (1.120, 0.148, 0.935, 0.765), (1.030, 0.186, 0.972, 0.738), (0.920, 0.196, 0.987, 0.724), (0.800, 0.184, 0.976, 0.714),
    (0.690, 0.158, 0.940, 0.708), (0.580, 0.126, 0.880, 0.704), (0.490, 0.098, 0.822, 0.704), (0.440, 0.080, 0.790, 0.706)]


def tank(m):
    N = 'frame'
    rows = []
    for z, w, top, bot in TANK:
        h = top - bot
        half = [(0, 1.0), (0.36, 0.985), (0.68, 0.915), (0.92, 0.735), (1.0, 0.50), (0.965, 0.26), (0.84, 0.05), (0.70, 0.0)]
        pts = [V(a * w, bot + b * h, z) for a, b in half]
        rows.append([p * V(-1, 1, 1) for p in reversed(pts[1:])] + pts)
    m.add(N, panel(rows, m.sg(36, 9), m.sg(38, 13), 0.004, 0.016, towards=(0, 1, 0), sharp=70), mat='paint')
    S = surface(rows, 42, 46)
    c = S[0].mean(axis=0) + V(0, 0, 0.010)
    g = np.array([S[0], S[0] + (c - S[0]) * 0.5 + V(0, 0, 0.012), np.repeat((c + V(0, 0, 0.006))[None], 46, 0)])[:, ::(6 if m.lod else 3)]
    m.add(N, panel(g, raw=True, thick=0, towards=(0, 0, 1), sharp=80), mat='paint')
    # Brushed metal panel on the flank, edged with a fine copper line: both follow the tank's own surface
    G = surface(rows, 81, 141)
    gn = grid_normals(G)
    gn = -gn if gn[40, 70, 1] < 0 else gn

    def on(z, s, lift):
        """A point on the left flank: z along the bike, s = 0 lower edge .. 1 middle of the top."""
        i = int(np.argmin(np.abs(G[:, 70, 2] - z)))
        half = 70 if G[0, 0, 0] < 0 else 0
        j = half + (1 - s) * 70 if half else s * 70
        j0 = min(int(j), 139)
        f = j - j0
        return G[i, j0] * (1 - f) + G[i, j0 + 1] * f + gn[i, j0] * lift

    def blade(grow, lift):
        out = []
        for z, lo, hi in ((1.092, 0.452, 0.470), (1.045, 0.350, 0.545), (0.940, 0.265, 0.585), (0.820, 0.235, 0.560), (0.700, 0.270, 0.490), (0.600, 0.365, 0.400)):
            z2 = 0.84 + (z - 0.84) * (1 + grow * 2.2)
            out.append([on(z2, s, lift) for s in np.linspace(lo - grow, hi + grow, 6)])
        return out
    m.add(N, panel(blade(0.0085, 0.0018), m.sg(20, 6), m.sg(8, 5), 0.001, 0.005, towards=(1, 0, 0)), 'brushed', COPPER, both=True, far=False)
    m.add(N, panel(blade(0.0, 0.0034), m.sg(24, 6), m.sg(11, 5), 0.0015, 0.006, towards=(1, 0, 0)), 'brushed', srgb('c3c5c7'), both=True)
    # Console along the middle, with the filler cap
    top = G[:, 70]
    o = np.argsort(top[:, 2])
    at = lambda z: V(0, np.interp(z, top[o, 2], top[o, 1]), z)
    strip = [[at(z) + V(x * w, 0.0085 - 0.010 * x * x - (0.006 if abs(x) == 1 else 0), 0) for x in (-1, -0.8, 0, 0.8, 1)] for z, w in ((1.130, 0.034), (1.050, 0.052), (0.930, 0.060), (0.800, 0.054), (0.660, 0.040), (0.540, 0.028), (0.470, 0.022))]
    m.add(N, panel(strip, m.sg(24, 7), m.sg(10, 4), 0.002, 0.008, towards=(0, 1, 0)), 'coat', SATIN)
    q = at(0.930) + V(0, 0.008, 0)
    m.add(N, lathe(q, (0, 1, -0.03), [(-0.004, 0.050), (0.006, 0.0495), (0.009, 0.046), (0.009, 0.040), (0.006, 0.039), (0.006, 0.036), (0.011, 0.034), (0.013, 0.029), (0.013, 0)], m.sg(34, 10)), 'brushed', ALU)
    if not m.lod:
        for i in range(6):
            a = i * math.pi / 3 + 0.4
            m.add(N, bolt(q + V(0.043 * math.cos(a), 0.008, 0.043 * math.sin(a)), (0, 1, 0), 0.0035, 0.003), 'polish', STEEL)
        m.add(N, rbox(q + V(0, 0.0145, -0.010), (0.018, 0.005, 0.034), 0.002, 1), 'gloss', GLOSS)


def cushion(m, st, nu, nv):
    """Upholstery over sections (z, half width, height of the middle, fall of the sides); both ends are closed."""
    shape = ((0, 0.0), (0.40, 0.0), (0.72, 0.06), (0.92, 0.30), (1.0, 0.66), (0.98, 1.0))
    rows = []
    for z, w, y, d in st:
        half = [V(a * w, y - b * d, z) for a, b in shape]
        rows.append([p * V(-1, 1, 1) for p in reversed(half[1:])] + half)
    z0, z1, x0, x1 = SEAT_BOX
    zs, ys = np.array([(s[0], s[2]) for s in reversed(st)]).T

    def uv(p):
        side = abs(p[0]) + max(0.0, np.interp(p[2], zs, ys) - p[1] - 0.008) * 0.85
        return ((p[2] - z0) / (z1 - z0), 1 - (math.copysign(side, p[0]) - x0) / (x1 - x0))
    m.add('frame', panel(rows, m.sg(nu, 7), m.sg(nv, 8), 0.004, 0.014, towards=(0, 1, 0), sharp=75), mat='seat', uv=uv)
    for e, k in ((np.array(rows[0]), 1), (np.array(rows[-1]), -1)):
        low = e[0][1]
        end = [[V(p[0] * (1 - 0.05 * t), low + (p[1] - low) * (1 - t), p[2] + k * 0.012 * math.sin(math.pi * min(1, t * 0.75 + 0.05))) for p in e] for t in (0, 0.3, 0.6, 1)]
        m.add('frame', panel(end, m.sg(6, 3), m.sg(nv, 8), 0, 0, towards=(0, 0, k), sharp=75), mat='seat', uv=lambda p: (0.03 + (p[1] - low) * 0.5, 0.5 + p[0] * 1.8))


def seat_and_tail(m):
    N = 'frame'
    cushion(m, [(0.530, 0.070, 0.842, 0.050), (0.490, 0.096, 0.806, 0.060), (0.430, 0.130, 0.768, 0.066), (0.360, 0.160, 0.750, 0.070), (0.280, 0.176, 0.749, 0.072), (0.200, 0.176, 0.762, 0.072),
                (0.145, 0.166, 0.790, 0.080), (0.105, 0.150, 0.822, 0.086), (0.078, 0.132, 0.836, 0.082), (0.058, 0.112, 0.834, 0.070)], 32, 24)
    cushion(m, [(0.046, 0.108, 0.868, 0.044), (0.020, 0.122, 0.880, 0.052), (-0.050, 0.124, 0.886, 0.054), (-0.130, 0.112, 0.886, 0.050), (-0.190, 0.092, 0.880, 0.042), (-0.222, 0.070, 0.868, 0.030)], 20, 24)
    # Tail: rises under the saddle in one move and ends short behind the second pad
    tp = [
        [(.142, .706, .560), (.172, .695, .400), (.176, .700, .250), (.166, .745, .130), (.142, .805, .020), (.128, .838, -.080), (.100, .848, -.180), (.066, .846, -.250)],
        [(.146, .694, .560), (.186, .652, .400), (.190, .660, .250), (.180, .708, .125), (.158, .772, .012), (.140, .808, -.086), (.110, .822, -.190), (.072, .824, -.262)],
        [(.140, .682, .558), (.170, .612, .395), (.174, .620, .245), (.164, .672, .118), (.142, .738, .004), (.124, .778, -.092), (.096, .798, -.195), (.060, .806, -.262)],
    ]
    m.add(N, panel(tp, m.sg(11, 5), m.sg(28, 9), 0.004, 0.012, back=False, towards=(1, 0, 0), sharp=24, crease=1), mat='paint', both=True)
    # Brushed side plate along the tail
    pl = [[(.1785, .690, .340), (.1810, .695, .250), (.1720, .738, .132), (.1500, .797, .020), (.1355, .828, -.075)], [(.1875, .668, .340), (.1895, .676, .250), (.1800, .721, .128), (.1575, .783, .015), (.1415, .816, -.082)]]
    m.add(N, panel([[V(*p) + V(0.0035, 0, 0) for p in r] for r in pl], m.sg(4, 3), m.sg(26, 7), 0.0015, 0.005, towards=(1, 0.3, 0)), 'brushed', srgb('c3c5c7'), both=True)
    for z, y, x in ((0.310, 0.681, 0.1890), (-0.055, 0.812, 0.1450)):
        m.add(N, bolt((x, y, z), (1, 0.4, 0), 0.0055, 0.004), 'gloss', GLOSS, both=True, far=False)
    # Side covers fill the triangle between engine, saddle and swingarm
    sc = [
        [(.140, .700, .530), (.158, .690, .440), (.160, .690, .340), (.140, .705, .220)],
        [(.146, .600, .520), (.170, .595, .440), (.174, .600, .350), (.146, .650, .225)],
        [(.136, .500, .500), (.160, .485, .440), (.162, .495, .380), (.140, .590, .250)]]
    m.add(N, panel(sc, m.sg(14, 5), m.sg(18, 5), 0.004, 0.014, towards=(1, 0, 0), sharp=60), mat='paint', both=True)
    # Tray under the tail, tail lamp as a slim red bar
    rows = [[V(x * w, y + 0.006 * x * x, z) for x in (-1, -0.5, 0, 0.5, 1)] for z, y, w in ((0.500, 0.610, 0.150), (0.300, 0.620, 0.166), (0.120, 0.676, 0.158), (0.000, 0.742, 0.136), (-0.100, 0.782, 0.118), (-0.200, 0.800, 0.090), (-0.262, 0.808, 0.056))]
    m.add(N, panel(rows, m.sg(16, 6), m.sg(9, 4), 0.003, 0.004, towards=(0, -1, 0)), 'coat', SATIN)
    tl = [[V(x * 0.066, y, z - 0.020 * (1 - x * x)) for x in (-1, -0.7, 0, 0.7, 1)] for y, z in ((0.812, -0.258), (0.826, -0.266), (0.842, -0.258))]
    m.add(N, panel(tl, m.sg(6, 3), m.sg(18, 6), 0.002, 0.008, towards=(0, 0, -1)), mat='taillight')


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
    seat_and_tail(m)

    # Empties: position and local axes (columns X, Y, Z) in the bike's space
    def along(d):
        z = unit(np.cross(d, (0, 1, 0)))
        return d, np.cross(z, d), z
    fl = V(-1, 1, 1)
    m.empties = {
        'grip_l': ('steer', m.grip, along(m.grip_dir)), 'grip_r': ('steer', m.grip * fl, along(m.grip_dir * fl)),
        'peg_l': ('frame', V(0.250, 0.343, 0.800), IDENT), 'peg_r': ('frame', V(-0.250, 0.343, 0.800), IDENT),
        'seat': ('frame', V(0, 0.750, 0.300), IDENT), 'eye': ('frame', EYE, IDENT),
        'light_front': ('steer', m.light, IDENT), 'exhaust_end': ('frame', m.exhaust_end, IDENT)}
    return m
