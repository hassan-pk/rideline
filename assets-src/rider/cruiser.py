"""Gear for the power cruiser: worn leather jacket, jeans over heavy boots, plain round helmet, a solid body.

Same parts and function names as body.py (the touring gear), so that build.py can take either.
"""
import numpy as np
import body as T
from body import N1, N2, N3, c3, split, groove, stitch, strap, rect2, sstep, smin, smax, ellipsoid, capsule, box, Loft

BOXES = {'trousers': ((-.24, .04, -.18), (.24, 1.09, .17)), 'boots': ((.02, -.01, -.12), (.20, .27, .25)), 'buckles': ((.13, .02, -.02), (.19, .13, .09))}
FOLD = dict(jacket=dict(stiff=.22, inner=-.012, outer=.019, twist=.7, seed=11), trousers=dict(stiff=.15, inner=-.010, outer=.018, twist=.5, seed=8))
FULL = dict(jacket=6100, trousers=4000, boots=1350, buckles=130, gloves=2500, helmet=2500, visor=420, neck=110)
LOD = dict(jacket=960, trousers=640, boots=210, gloves=310, helmet=470, visor=90, neck=40)
LOD_CUTS = ()
JACKET = c3('8f6446')  # the colour of the worn edges; the cloth texture is darker

# --- jacket ---------------------------------------------------------------------------------------------------------
TORSO = Loft([
    (.86, 0, 0, .193, .193, .128, .137), (.94, 0, 0, .194, .194, .133, .135), (1.00, 0, 0, .190, .190, .139, .127),
    (1.08, 0, 0, .186, .186, .143, .119), (1.16, 0, 0, .190, .190, .146, .125), (1.25, 0, 0, .201, .201, .149, .140),
    (1.33, 0, 0, .209, .209, .143, .150), (1.40, 0, 0, .200, .200, .122, .144), (1.445, 0, -.004, .172, .172, .099, .123),
    (1.48, 0, -.007, .128, .128, .086, .100), (1.51, 0, -.004, .094, .094, .083, .087), (1.56, 0, 0, .087, .087, .084, .083)], 2.4)
ARM = Loft([
    (.06, 1.402, -.010, .068, .076, .086, .092), (.180, 1.412, -.011, .080, .088, .088, .092), (.25, 1.418, -.014, .075, .078, .079, .081),
    (.33, 1.42, -.017, .067, .070, .070, .071), (.42, 1.42, -.02, .062, .065, .064, .068), (.47, 1.42, -.02, .061, .063, .061, .070),
    (.54, 1.42, -.018, .059, .060, .062, .061), (.62, 1.42, -.014, .052, .053, .055, .055), (.70, 1.42, -.012, .043, .043, .047, .047)], 2.15)


def hem(z):
    return .890 + .045 * sstep(z, -.04, .10)


def jacket_base(p):
    x, y, z = split(p)
    t = smax(TORSO(y, p[..., 0], z), hem(z) - y, .008)
    t = smax(t, y - 1.545 + .14 * z, .010)
    d = smin(t, smax(ARM(x, y, z), x - .700, .006), .065)
    # broad back: soft shoulder blades, no hollow spine
    return d - .006 * np.exp(-((x - .10) / .065) ** 2 - ((y - 1.33) / .08) ** 2) * (z < 0)


def f_armhole(q):
    x, y, z = split(q)
    return np.where(y > 1.27, x + .22 * (y - 1.42) - .205, -.1)


def f_yoke(q):
    x, y, z = split(q)
    return np.where(z < 0, y - 1.365 - .10 * x, y - 1.392)


def f_elbow(q):
    x, y, z = split(q)
    return ellipsoid(np.stack([x, y, z], -1), (.480, 1.410, -.092), (.092, .058, .056), 3.)


def f_shoulder(q):
    x, y, z = split(q)
    return ellipsoid(np.stack([x, y, z], -1), (.268, 1.500, -.012), (.058, .070, .066), 3.)


def f_band(q):
    x, y, z = split(q)
    return y - hem(z) - .046


def f_backseam(q):
    """Two long seams from the armhole to the hem, the usual cut of a leather back."""
    x, y, z = split(q)
    return np.where((z < 0) & (y < 1.365), x - .118 - .10 * (y - 1.15) ** 2 * 8, .1)


def jacket_raise(q):
    x, y, z = split(q)
    side = strap(y - hem(z) - .023, .012, .003) * strap(z, .060, .006) * (x > .13)
    return .0045 * sstep(-f_shoulder(q), 0, .014) + .0045 * sstep(-f_elbow(q), 0, .014) + .0030 * side


def leather(q):
    return .00028 * (N1(q * 310) + .8 * N2(q * 150)) + .0005 * N3(q * 60)


def f_pocket(q):
    """Slanted zip pockets on the chest and at the waist."""
    x, y, z = split(q)
    a = np.where(z > 0, rect2(x - .098 - .25 * (y - 1.30), (y - 1.300) - .45 * (x - .098), .040, .0045, .003), .1)
    b = np.where(z > 0, rect2((x - .118) + .45 * (y - 1.075), y - 1.075, .0045, .055, .003), .1)
    return np.minimum(a, b)


def seams(q):
    x, y, z = split(q)
    arm = np.where((x > .24) & (x < .69) & (z < 0), y - 1.448, .1)
    return np.minimum.reduce([np.abs(f) for f in (f_armhole(q), np.where(x < .20, f_yoke(q), .1), f_backseam(q), f_shoulder(q), f_elbow(q), f_band(q),
                                                  np.where(x < .12, y - 1.497 + .10 * z, .1), arm, np.where(x > .5, x - .672, .1))])


def jacket_h(q):
    x, y, z = split(q); X = q[..., 0]
    h = leather(q)
    s = seams(q)
    h = h - .0026 * groove(s, .0022) + .0011 * groove(s - .0060, .0030) + .0007 * stitch(s, q, .0070)
    # quilting on the pads
    for f in (f_elbow(q), f_shoulder(q)):
        r = np.abs((x / .017) % 1 - .5) * .017
        h = h - .0016 * groove(r - .0085, .0020) * sstep(-f, .008, .013)
    pk = f_pocket(q)
    h = h - .0018 * groove(pk - .003, .0018) + .0010 * (pk < 0) * np.sign(np.sin((x + y) * 2 * np.pi / .005))
    fr = z > 0
    h = h + (.0014 * T.zipper(X, y) - .0024 * groove(np.abs(X) - .012, .0020)) * fr
    b = strap(y - hem(z) - .023, .012) * (np.abs(z) < .060) * (x > .13)
    h = h + .0012 * b + .0022 * f_buckle(q)
    return h


def f_buckle(q):
    """Frame of the side buckle."""
    x, y, z = split(q)
    r = rect2(y - hem(z) - .023, z - .012, .017, .014, .004)
    return (x > .13) * strap(r, .0028)


def jacket_col(q, mat):
    x, y, z = split(q)
    blot = N3(q * 7) * .5 + N2(q * 19) * .35
    s = seams(q)
    # rubbed pale beside the seams, on the pads, the elbows, the cuffs and the hem
    rub = .8 * groove(s - .0055, .0050) * (.55 + .7 * N2(q * 47)) + .35 * sstep(-f_elbow(q), .004, .02) + .22 * sstep(-f_shoulder(q), .004, .02)
    rub += .55 * sstep(x, .690, .699) + .50 * (1 - sstep(y - hem(z), .002, .010)) + .45 * sstep(y - 1.545 + .14 * z, -.012, -.002) * (x < .12)
    rub = np.clip(rub * (.75 + .6 * blot), 0, 1)
    v = .46 + .060 * blot + .030 * N1(q * 240) + .24 * rub
    v = v * (1 - .55 * groove(s, .0018))
    col = np.repeat(v[..., None], 3, -1)
    inside = (y < hem(z) + .004) | ((x > .6985) & (y > 1.2))
    col = np.where(inside[..., None], .16, col)
    X = q[..., 0]
    metal = ((np.abs(X) < .0055) & (z > 0) & (y < 1.54)) | (f_pocket(q) < 0) | (f_buckle(q) > .5)
    tape = (np.abs(X) < .011) & (z > 0) & ~metal
    col = np.where(tape[..., None], .22, np.where(metal[..., None], np.array([.86, .92, 1.0]), col))
    return col, np.where(metal, .34, .56 - .10 * rub + .10 * blot + .05 * N1(q * 240)), metal * .85


def wear(part, v, col):
    """Ridges lose their colour, valleys keep it (v: -1 ridge .. 1 valley)."""
    k = dict(jacket=.30, trousers=.30, boots=.25, gloves=.18).get(part, 0)
    return col * (1 + k * np.clip(-v, 0, 1))[:, None]


def jacket_extra(q):
    x, y, z = split(q)
    arm = sstep(x, .22, .29)
    e = arm * (.02 + .26 * np.exp(-((x - .450) / .055) ** 2) * sstep(z, -.05, .02) + .20 * np.exp(-((x - .625) / .040) ** 2) + .10 * np.exp(-((x - .33) / .04) ** 2))
    side = .5 + .5 * sstep(x, .05, .15)
    return e + (1 - arm) * (.012 + .24 * np.exp(-((y - 1.045) / .060) ** 2) * side + .05 * np.exp(-((y - 1.20) / .05) ** 2) * side)


def jacket_pin(q):
    x, y, z = split(q)
    p = np.maximum.reduce([sstep(x, .665, .690), 1 - sstep(y - hem(z), .035, .060), sstep(y, 1.44, 1.48) * (x < .14)])
    # the back stays plain and broad above the waist
    p = np.maximum(p, .75 * sstep(y, 1.16, 1.30) * (x < .20) * (z < 0))
    for f in (f_shoulder(q), f_elbow(q)):
        p = np.maximum(p, .90 * sstep(-f, 0, .014))
    return p


def jacket_cuts(q):
    return {}


def jacket_mat(q):
    return np.zeros(len(q), int)


# --- trousers -------------------------------------------------------------------------------------------------------
PELVIS = Loft([(.80, 0, -.005, .170, .170, .080, .104), (.88, 0, -.004, .179, .179, .104, .124), (.95, 0, 0, .176, .176, .113, .118), (1.06, 0, 0, .160, .160, .112, .097)], 2.4)
LEG = Loft([
    (.05, .105, -.004, .066, .063, .080, .080), (.10, .105, -.006, .065, .062, .077, .077), (.17, .1045, -.012, .063, .061, .066, .068), (.25, .104, -.013, .066, .063, .062, .069),
    (.34, .103, -.010, .070, .067, .065, .075), (.42, .101, -.003, .071, .068, .070, .075), (.505, .100, .006, .074, .070, .078, .070), (.60, .098, .004, .080, .075, .085, .080),
    (.70, .095, .001, .087, .081, .092, .091), (.82, .092, 0, .093, .084, .098, .106), (.93, .086, 0, .084, .080, .092, .100), (1.0, .080, 0, .070, .070, .075, .075)], 2.15)


def cuff(z):
    return .064 + .42 * np.clip(z - .012, 0, 1)


def trousers_base(p):
    x, y, z = split(p)
    leg = np.maximum(smax(LEG(y, x, z), cuff(z) - y, .004), y - .99)
    return smin(leg, smax(PELVIS(y, x, z), np.maximum(.815 - y, y - 1.05), .03), .035)


def f_hip(q):
    x, y, z = split(q)
    return np.where(z < -.03, rect2(x - .088, y - .862, .050 - .10 * (.862 - y) * 0, .052, .010), .1)


def denim_seams(q):
    x, y, z = split(q)
    out = np.where(x > .10, z + .006, .1)
    inn = np.where((x < .10) & (y < .79), z + .004, .1)
    mid = np.where(y > .79, x, .1)
    back = np.where(z < 0, y - .935 + .10 * x, .1)
    knee = np.where(z > 0, np.minimum(np.abs(y - .600 + .10 * (x - .1)), np.abs(y - .425 - .10 * (x - .1))), .1)
    return np.minimum.reduce([np.abs(f) for f in (out, inn, mid, back, knee, f_hip(q))])


def trousers_raise(q):
    return .0022 * sstep(-f_hip(q), 0, .005)


def trousers_h(q):
    x, y, z = split(q)
    w = np.sin((x + y + z) * 2 * np.pi / .0042)
    s = denim_seams(q)
    h = .00016 * w + .00028 * N1(q * 330)
    h = h - .0020 * groove(s, .0018) + .0010 * groove(s - .0055, .0032) + .0006 * stitch(s, q, .0045) + .0006 * stitch(s, q, .0100)
    e = y - cuff(z)
    return h - .0018 * groove(e - .015, .0018) + .0006 * np.sin((x + z) * 500) * strap(e - .008, .006)


def trousers_col(q):
    x, y, z = split(q)
    blot = N3(q * 9) * .5 + N2(q * 24) * .3
    yarn = N1(q * np.array([420, 90, 420]))
    s = denim_seams(q)
    fade = .62 * np.exp(-((y - .70) / .13) ** 2) * sstep(z, .01, .07) + .55 * np.exp(-((y - .50) / .065) ** 2) * sstep(z, .02, .06)
    fade += .38 * np.exp(-((y - .84) / .07) ** 2) * sstep(-z, .04, .10) + .5 * groove(s - .0055, .0035) + .5 * (1 - sstep(y - cuff(z), .001, .006))
    fade = np.clip(fade * (.8 + .6 * blot) + .10 * yarn, 0, 1)[..., None]
    col = c3('252b34') * (1 + .10 * blot + .14 * yarn)[..., None]
    col = col + (c3('5d6872') - col) * fade * .55
    th = (np.clip(stitch(s, q, .0045) + stitch(s, q, .0100), 0, 1))[..., None]
    col = col + (c3('9a6a3c') - col) * th * .7
    dust = (1 - sstep(y, .06, .28))[..., None] * (.5 + .5 * blot)[..., None]
    col = col + (c3('7a684e') - col) * dust * .22
    return col, .86 + .06 * yarn, np.zeros_like(y)


def trousers_extra(q):
    x, y, z = split(q)
    back = 1 - sstep(z, -.03, .04)
    e = .02 + .22 * np.exp(-((y - .495) / .055) ** 2) * back + .24 * np.exp(-((y - .155) / .045) ** 2) + .07 * np.exp(-((y - .27) / .05) ** 2)
    return e + .15 * np.exp(-((y - .845) / .045) ** 2) * sstep(z, -.01, .05)


def trousers_pin(q):
    x, y, z = split(q)
    return np.maximum(np.maximum(1 - sstep(y - cuff(z), .015, .035), sstep(y, .88, .94)), .5 * np.exp(-((y - .51) / .06) ** 2) * sstep(z, .03, .06))


# --- boots ----------------------------------------------------------------------------------------------------------
SHAFT = Loft([(.06, .105, -.018, .043, .041, .068, .046), (.11, .105, -.018, .040, .038, .058, .040), (.16, .105, -.016, .038, .036, .046, .036), (.24, .1045, -.018, .046, .044, .048, .048)], 2.25)
FOOT = Loft([
    (-.082, .105, .040, .020, .020, .034, .012), (-.070, .105, .040, .034, .034, .058, .014), (-.03, .105, .040, .041, .041, .068, .014), (.04, .107, .040, .044, .045, .064, .014), (.08, .111, .040, .050, .049, .055, .014),
    (.12, .115, .040, .055, .052, .049, .014), (.16, .116, .040, .055, .051, .047, .014), (.195, .115, .040, .047, .044, .041, .014), (.220, .113, .040, .029, .028, .027, .012)], 2.5)


def boots_base(p):
    x, y, z = split(p)
    d = smin(np.maximum(FOOT(z, x, y), np.maximum(-.082 - z, z - .220)), np.maximum(SHAFT(y, x, z), np.maximum(.05 - y, y - .235)), .035)
    d -= .0025 * sstep(z, .128, .136) + .0025 * sstep(-.044 - z, 0, .010) * (1 - sstep(y, .088, .100))
    d -= .0035 * strap(f_strap(y, z), .0115, .003)
    s = FOOT.f(np.clip(z, -.082, .220)); dx = x - s[..., 0]
    out = np.maximum(np.abs(dx) - np.where(dx > 0, s[..., 2], s[..., 3]), np.maximum(-.085 - z, z - .222)) - .0055
    sole = smax(out, np.maximum(-y, y - .034), .004)
    sole = smax(sole, -np.maximum(np.maximum(y - .016, -.004 - z), z - .048), .004)
    return smin(d, sole, .004)


def f_strap(y, z):
    """Runs over the instep and down to the heel."""
    return (z - .062 - .75 * (.095 - y)) * .8


def buckles(p):
    """A ring on the outer side of the boot, where the strap turns down."""
    x, y, z = split(p)
    c = np.array([.1600, .066, .083])
    r = np.hypot(y - c[1], z - c[2])
    ring = np.hypot(r - .0135, x - c[0] + .25 * (y - c[1]) * -1) - .0030
    return ring


buckles_h, buckles_col = T.buckles_h, T.buckles_col


def boots_h(q):
    x, y, z = split(q)
    h = .00025 * (N1(q * 260) + .7 * N2(q * 130)) * (y > .035)
    for f in (z - .128, np.where(y < .1, z + .044, .1)):
        h = h - .0016 * groove(f, .0016) * (y > .035) + .0005 * stitch(f, q, .005)
    h = h + .0016 * np.sin((z - .10 + .1 * (y - .05)) * 2 * np.pi / .012 + 1.6 * N3(q * 25)) * np.exp(-((z - .105) / .016) ** 2) * sstep(y, .05, .07)
    t = np.abs((z / .020) % 1 - .5) * .020
    h = h - .003 * groove(t - .010, .0028) * (y < .020) - .0016 * groove(y - .0345, .0014)
    return h + .0006 * strap(f_strap(y, z), .0085)


def boots_col(q):
    x, y, z = split(q)
    blot = N3(q * 14) * .5 + N2(q * 45) * .4
    col = c3('33271f') * (1 + .18 * blot + .10 * N1(q * 200))[..., None]
    rub = np.clip(.75 * sstep(z, .165, .215) * sstep(y, .035, .05) + .5 * groove(z - .133, .004) + .3 * groove(np.abs(f_strap(y, z)) - .011, .003), 0, 1) * np.clip(.6 + blot, 0, 1)
    col = col + (c3('8a6547') - col) * (.6 * rub)[..., None]
    sole = y < .0345
    col = np.where(sole[..., None], c3('1b1918') * (1 + .2 * blot)[..., None], col)
    dust = np.clip((1 - sstep(y, .02, .12)) * (.5 + .6 * blot), 0, 1)
    col = col + (c3('8a7558') - col) * (.28 * dust)[..., None]
    return col, np.where(sole, .9, .50) + .10 * blot + .2 * dust, np.zeros_like(y)


# --- gloves ---------------------------------------------------------------------------------------------------------
WRIST = Loft([(.655, 1.42, -.012, .033, .032, .036, .036), (.70, 1.42, -.012, .034, .032, .038, .037), (.722, 1.42, -.012, .032, .030, .038, .037), (.75, 1.419, -.012, .027, .027, .043, .041)], 2.2)


def gloves_base(p):
    x, y, z = split(p)
    q = np.stack([x, y, z], -1)
    d = np.maximum(T.PALM(x, y, z), np.maximum(.70 - x, x - .812))
    f = np.full(x.shape, .1)
    for a in T.FINGERS:
        f = smin(f, T.finger(q, *a), .0024)
    d = smin(d, f, .008)
    t = smin(capsule(q, (.732, 1.411, .012), (.768, 1.392, .042), .0185, .0137), capsule(q, (.768, 1.392, .042), (.792, 1.3655, .047), .0134, .0120), .006)
    d = smin(d, smin(t, capsule(q, (.792, 1.3655, .047), (.809, 1.352, .040), .0120, .0102), .005), .012)
    # soft padding over the knuckles, no hard shell
    d = smin(d, ellipsoid(q, (.792, 1.4335, -.011), (.019, .0070, .041), 2.6), .005)
    return smin(d, np.maximum(WRIST(x, y, z), np.maximum(.658 - x, x - .745)) - .0024 * strap(x - .7175, .0090, .002), .008)


def gloves_h(q):
    x, y, z = split(q)
    h = .00018 * (N1(q * 330) + .8 * N2(q * 160))
    top = sstep(y, 1.412, 1.420)
    for zz in (.010, -.012, -.034):
        h = h - .0011 * groove(z - zz, .0013) * top * (x > .728) * (x < .775)
    h = h + .0010 * np.sin(x * 2 * np.pi / .008 + 2 * N3(q * 40)) * np.exp(-((x - .732) / .008) ** 2)
    ang = np.arctan2(y - T.GRIP[1], x - T.GRIP[0]); out = np.hypot(x - T.GRIP[0], y - T.GRIP[1])
    for a in (24, 16, -36, -43):
        h = h - .0010 * groove((ang - np.radians(a)) * out, .0011) * (x > T.GRIP[0]) * (z < .036)
    kn = rect2(x - .792, z + .011, .014, .036, .007)
    return h - .0012 * groove(kn, .0012) * (y > 1.430) + .0005 * stitch(kn, q, -.003) * (y > 1.430)


def gloves_col(q):
    x, y, z = split(q)
    blot = N3(q * 22) * .5 + N2(q * 60) * .4
    col = c3('2d2622') * (1 + .16 * blot + .12 * N1(q * 300))[..., None]
    pad = (rect2(x - .792, z + .011, .014, .036, .007) < 0) & (y > 1.428)
    ang = np.degrees(np.arctan2(y - T.GRIP[1], x - T.GRIP[0]))
    rub = .5 * pad + .45 * np.exp(-((ang - 20) / 14) ** 2) * (x > .81) + .35 * np.exp(-((ang + 40) / 12) ** 2) * (x > .81)
    col = col + (c3('7d5b41') - col) * (np.clip(rub * (.7 + .7 * blot), 0, 1) * .55)[..., None]
    return col, .60 + .10 * blot, np.zeros_like(y)


# --- helmet ---------------------------------------------------------------------------------------------------------
HY = .044


def hsplit(p):
    return np.abs(p[..., 0]), p[..., 1] + HY, p[..., 2]


def shell(p):
    x, y, z = hsplit(p)
    q = np.stack([x, y, z], -1)
    d = ellipsoid(q, (0, 1.690, -.004), (.122, .129, .143), 2.15)
    d = smin(d, ellipsoid(q, (0, 1.632, -.008), (.113, .082, .132), 2.5), .04)
    d = smin(d, ellipsoid(q, (0, 1.618, .062), (.092, .060, .128), 2.3), .050)
    return smax(d, 1.560 + .10 * np.clip(-z - .02, 0, 1) - y, .012)


def window(p):
    x, y, z = hsplit(p)
    f = smax(y - 1.732 + 1.0 * x * x, 1.648 - .3 * x * x - y, .024)
    return smax(f, .040 + .25 * np.abs(y - 1.690) - z, .028)


def peak(p):
    """None on this helmet."""
    return np.full(p.shape[:-1], .1)


def f_pivot(q):
    x, y, z = hsplit(q)
    return np.where(x > .08, np.hypot(y - 1.704, z - .020) - .0175, .1)


def f_vent(q):
    x, y, z = hsplit(q)
    return np.where(z > .10, rect2(x, y - 1.606, .024, .0055, .004), .1)


def helmet_solid(p):
    s = shell(p)
    # a rubber lip round the eye port and round the lower edge
    d = s - .0028 * strap(window(p) - .004, .0042, .0015) - .0032 * sstep(-f_pivot(p), 0, .003)
    x, y, z = hsplit(p)
    d = smin(d, s - .0025 + .006 * sstep(y - .10 * np.clip(-z - .02, 0, 1), 1.572, 1.578), .002)
    return smax(d, -smax(window(p), -(s + .024), .003), .003)


def helmet_base(p):
    x, y, z = hsplit(p)
    q = np.stack([x, y, z], -1)
    s = shell(p)
    d = smax(helmet_solid(p), -smax(window(p), -(s + .019), .003), .003)
    d = smax(d, -np.maximum(f_vent(p), -(s + .008)), .002)
    return smax(d, -np.maximum(ellipsoid(q, (0, 1.60, -.005), (.092, .10, .106), 2.3), y - 1.68), .006)


def visor_base(p):
    s = shell(p)
    return smax(smax(s + .0045, window(p) + .0005, .002), -(s + .011), .001)


def helmet_h(q):
    p = f_pivot(q)
    return -.0010 * groove(p + .006, .0010) - .0014 * groove(p - .0008, .0012)


def helmet_col(q):
    x, y, z = hsplit(q)
    s = shell(q)
    dirt = N3(q * 12) * .5 + N2(q * 50) * .3
    col = c3('24221f') * (1 + .08 * dirt)[..., None]
    # one copper line from the visor pivot round the back
    b = y - 1.704 - .30 * np.clip(z - .020, -1, 0) * -0 + .16 * (.020 - z) * (z < .020)
    line = (np.abs(b) < .0026) & (z < .004) & (np.abs(s) < .003)
    lip = (np.abs(window(q) - .004) < .0055) | (y < 1.574 + .10 * np.clip(-z - .02, 0, 1)) | (s < -.004) | (f_vent(q) < .002)
    col = np.where(lip[..., None], c3('171716') * (1 + .06 * dirt)[..., None], col)
    disc = (f_pivot(q) < -.001) & (s > -.002)
    copper = line | disc
    col = np.where(copper[..., None], c3('b8764a') * (1 + .05 * dirt)[..., None], col)
    return col, np.where(copper, .36, np.where(lip, .75, .46)) + .05 * dirt, copper * .85


neck_base = T.neck_base
TRIM = c3('77726b')


def hidden(part, q, n):
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    if part == 'jacket':
        return ((n[:, 1] < -.6) & (y < hem(z) + .012) & (x < .165) & (np.abs(z) < .085)) | ((y > 1.515) & (n[:, 1] > .8) & (np.hypot(x, z) < .058)) | ((x > .690) & (n[:, 0] * np.sign(q[:, 0]) > .8) & (np.hypot(y - 1.42, z + .012) < .026))
    if part == 'trousers':
        return (y > 1.02) | ((n[:, 1] < -.6) & (y < cuff(z) + .004) & (np.hypot(x - .105, z + .012) < .040))
    if part == 'helmet':
        return (shell(q) < -.0125) & (y > 1.585 - HY)
    if part == 'visor':
        return n[:, 2] < -.05
    if part == 'neck':
        return np.abs(n[:, 1]) > .8
    if part == 'boots':
        return y > .135 + .3 * np.clip(z, 0, 1)
    if part == 'gloves':
        return x < .668
    return np.zeros(len(q), bool)
