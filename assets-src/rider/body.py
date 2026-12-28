"""The gear itself: volumes, panels, small relief and colours. q is always the place on the undisturbed T-pose shape."""
import numpy as np
from sdf import Loft, smin, smax, sstep, ellipsoid, capsule, box, rect2, Noise

FOLD = dict(jacket=dict(twist=.5, seed=5), trousers=dict(twist=.4, seed=8))
FULL = dict(jacket=4950, trousers=3300, boots=1650, buckles=170, gloves=2250, helmet=3500, visor=380, neck=110)
LOD = dict(jacket=860, trousers=560, boots=250, gloves=290, helmet=640, visor=80, neck=40)
LOD_CUTS = ('shoulder', 'elbow', 'side', 'collar')

N1, N2, N3 = Noise(1), Noise(2), Noise(3)
c3 = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
JACKET = c3('9c8160')


def split(p):
    return np.abs(p[..., 0]), p[..., 1], p[..., 2]


# --- jacket ---------------------------------------------------------------------------------------------------------
TORSO = Loft([
    (.83, 0, 0, .190, .190, .110, .134), (.86, 0, 0, .193, .193, .114, .135), (.92, 0, 0, .192, .192, .119, .133), (1.00, 0, 0, .179, .179, .122, .117),
    (1.08, 0, 0, .168, .168, .124, .105), (1.16, 0, 0, .171, .171, .131, .113), (1.25, 0, 0, .185, .185, .139, .130),
    (1.33, 0, 0, .195, .195, .136, .141), (1.40, 0, 0, .186, .186, .115, .134), (1.445, 0, -.004, .156, .156, .092, .113),
    (1.48, 0, -.007, .112, .112, .080, .092), (1.51, 0, -.004, .087, .087, .080, .083), (1.56, 0, 0, .084, .084, .083, .081)], 2.35)
ARM = Loft([
    (.06, 1.402, -.010, .062, .070, .080, .085), (.180, 1.410, -.011, .072, .080, .081, .084), (.25, 1.418, -.014, .068, .070, .071, .073),
    (.33, 1.42, -.017, .061, .063, .063, .064), (.42, 1.42, -.02, .057, .059, .059, .062), (.47, 1.42, -.02, .057, .058, .056, .066),
    (.54, 1.42, -.018, .055, .056, .057, .057), (.62, 1.42, -.013, .047, .048, .048, .048), (.70, 1.42, -.012, .040, .040, .043, .043)], 2.1)


def hem(z):
    """Lower edge: long at the back, short in front, where the thighs come up on the bike."""
    return .862 + .083 * sstep(z, -.04, .10)


def jacket_base(p):
    x, y, z = split(p)
    t = smax(TORSO(y, p[..., 0], z), hem(z) - y, .008)
    t = smax(t, y - 1.545 + .12 * z, .012)
    a = np.maximum(ARM(x, y, z), x - .702)
    d = smin(t, a, .055)
    # shoulder blades and the chest give the big soft planes of the torso
    d -= .007 * np.exp(-((x - .085) / .05) ** 2 - ((y - 1.33) / .07) ** 2) * (z < 0)
    d += .006 * np.exp(-(x / .022) ** 2) * sstep(y, 1.0, 1.1) * (1 - sstep(y, 1.38, 1.45)) * (z < 0)
    return d


def f_shoulder(q):
    x, y, z = split(q)
    return ellipsoid(np.stack([x, y, z], -1), (.218, 1.487, -.012), (.082, .080, .074), 2.6)


def f_elbow(q):
    x, y, z = split(q)
    return ellipsoid(np.stack([x, y, z], -1), (.475, 1.408, -.088), (.090, .060, .056), 2.6)


def f_side(q):
    x, y, z = split(q)
    return np.maximum(np.maximum(np.abs(z + .004) - .040 - .10 * (1.30 - y), y - 1.305), .10 - x)


def f_collar(q):
    x, y, z = split(q)
    return np.maximum(1.487 - .10 * z + .0 * x - y, x - .115)


def f_yoke(q):
    """Distance to the line across the shoulder blades and the chest."""
    x, y, z = split(q)
    return y - 1.335 - .035 * sstep(-z, -.02, .10) * sstep(.20 - x, 0, .16) + .015 * sstep(z, 0, .10)


def f_backpad(q):
    x, y, z = split(q)
    return np.where(z < 0, rect2(x, y - 1.205, .088 + .12 * (y - 1.205), .120, .035), .1)


def f_pocket(q):
    x, y, z = split(q)
    return np.where(z > 0, rect2(x - .102, y - 1.040, .050, .052, .012), .1)


def f_backpocket(q):
    x, y, z = split(q)
    return np.where(z < 0, rect2(x, y - .985, .115, .048, .012), .1)


def jacket_raise(q):
    """Thickness of what is sewn on, added along the surface."""
    h = .0085 * sstep(-f_shoulder(q), 0, .016) + .0075 * sstep(-f_elbow(q), 0, .014)
    h += .0075 * sstep(-f_backpad(q), 0, .014) + .0075 * sstep(-f_pocket(q), 0, .008) + .005 * sstep(-f_backpocket(q), 0, .008)
    return h


def groove(f, w):
    return np.exp(-(f / w) ** 2)


def stitch(f, q, off, d=(1, 1, 1)):
    """A row of stitches beside a seam."""
    s = np.sin((q @ np.array(d)) * 2 * np.pi / .007)
    return np.exp(-((f - off) / .0011) ** 2) * (.5 + .5 * s)


def weave(q, k=1.0):
    return k * (N1(q * 420) * .55 + N2(q * 210) * .45)


def zipper(x, y):
    t = np.exp(-(x / .0045) ** 2)
    return t * (.6 + .4 * np.sign(np.sin(y * 2 * np.pi / .007)))


def strap(a, half, soft=.0015):
    return sstep(half - np.abs(a), -soft, soft)


def jacket_h(q):
    """Fine relief in metres, for the normal map only."""
    x, y, z = split(q)
    X = q[..., 0]
    h = .00030 * weave(q)
    for f in (f_shoulder(q), f_elbow(q), f_side(q), f_collar(q), f_backpocket(q), f_pocket(q)):
        h = h - .0020 * groove(f, .0022) + .0006 * stitch(f, q, .006) + .0006 * stitch(f, q, -.006)
    b = f_backpad(q)
    h = h - .0016 * groove(b, .0022)
    # segments of the back protector
    seg = np.abs(((y - 1.10 + .25 * x) / .040) % 1 - .5) * .040
    h = h - .0020 * groove(seg - .020, .003) * sstep(-b, .010, .016)
    # ribs on the elbow and shoulder cups
    for f, u in ((f_elbow(q), x), (f_shoulder(q), x)):
        r = np.abs((u / .016) % 1 - .5) * .016
        h = h - .0012 * groove(r - .008, .0018) * sstep(-f, .016, .022)
    # zip with its flap, pocket flaps, straps at the upper arm, forearm and waist
    fr = z > 0
    h = h + (.0012 * zipper(X, y) - .0016 * groove(np.abs(X) - .011, .0018)) * fr * (y < 1.56)
    h = h + .0018 * strap(y - 1.076, .010) * strap(x - .102, .052) * fr - .0015 * groove(y - 1.064, .002) * strap(x - .102, .05) * fr
    h = h - .0018 * groove(y - 1.012, .0018) * strap(x, .105) * ~fr
    h = h + .0020 * strap(x - .315, .0085) * (z > -.03) + .0020 * strap(x - .585, .0085) * (z < .02)
    h = h + .0020 * strap(y - 1.105 - .02 * sstep(z, -.1, .1), .010) * (f_side(q) < .010)
    h = h - .0016 * groove(y - hem(z) - .012, .0018)
    # seam along the back of the arm and round the armhole
    h = h - .0015 * groove(y - 1.452, .0018) * (z < 0) * (x > .28) * (x < .40)
    return h


def jacket_col(q, mat):
    """Colour, roughness, metal. The main cloth stays pale grey: the material's colour tints it."""
    x, y, z = split(q)
    dirt = N3(q * 9) * .5 + N2(q * 31) * .3
    # worn a little: paler on top, greyer towards the hem and the cuffs
    wear = .10 * (1 - sstep(y, .87, 1.02)) + .10 * sstep(x, .52, .64)
    main = .92 + .11 * dirt + .05 * weave(q) - wear * (.7 + .8 * dirt)
    col = np.repeat(main[..., None], 3, -1)
    dark = c3('35322f') * (1 + .12 * dirt + .20 * weave(q))[..., None]
    # the face decides, not the place: next to a curved line the two differ by a hair
    k = mat == 1
    col = np.where(k[..., None], dark, col)
    # a dark thread along the panel lines; it also keeps the pale cloth from bleeding into the dark faces
    line = np.minimum.reduce([np.abs(f) for f in (f_shoulder(q), f_elbow(q), f_side(q), f_collar(q))])
    col = np.where(((line < .0026) & ~k)[..., None], dark * .8, col)
    cup = k[..., None] * np.maximum(sstep(-f_elbow(q), .015, .018), sstep(-f_shoulder(q), .015, .018))[..., None]
    col = col * (1 - .28 * cup)
    # the turned-in edge of the hem
    col = np.where((y < hem(z) + .010)[..., None], dark * .4, col)
    zp = ((np.abs(q[..., 0]) < .009) & (z > 0) & (y < 1.55))[..., None]
    col = np.where(zp, c3('2a2826') * (1 + .8 * zipper(q[..., 0], y))[..., None], col)
    st = (strap(x - .315, .0085) * (z > -.03) + strap(x - .585, .0085) * (z < .02) + strap(y - 1.105 - .02 * sstep(z, -.1, .1), .010) * (f_side(q) < .010)) > .5
    col = np.where(st[..., None], c3('2c2a28') * (1 + .25 * weave(q))[..., None], col)
    rough = .84 + .06 * weave(q) - .18 * cup[..., 0]
    return col, rough, np.zeros_like(rough)


def jacket_extra(q):
    """How much spare length the cloth has: at the elbow, under the arm, over the belt."""
    x, y, z = split(q)
    arm = sstep(x, .20, .27)
    e = arm * (.06 + .20 * np.exp(-((x - .455) / .07) ** 2) * sstep(z, -.05, .02) + .13 * np.exp(-((x - .60) / .05) ** 2) + .09 * np.exp(-((x - .27) / .05) ** 2))
    t = (1 - arm) * (.035 + .15 * np.exp(-((y - 1.075) / .06) ** 2) + .06 * np.exp(-((y - 1.24) / .06) ** 2))
    return e + t


def jacket_pin(q):
    x, y, z = split(q)
    p = np.maximum.reduce([sstep(x, .605, .640), 1 - sstep(y, .89, .93), sstep(y, 1.45, 1.49) * (x < .13)])
    for f in (f_shoulder(q), f_elbow(q), f_backpad(q)):
        p = np.maximum(p, .93 * sstep(-f, .0, .014))
    return p


# --- trousers -------------------------------------------------------------------------------------------------------
PELVIS = Loft([(.80, 0, -.005, .165, .165, .075, .098), (.88, 0, -.004, .171, .171, .094, .117), (.95, 0, 0, .165, .165, .097, .106), (1.06, 0, 0, .145, .145, .095, .085)], 2.4)
LEG = Loft([
    (.31, .104, -.010, .050, .048, .048, .056), (.355, .103, -.010, .056, .054, .054, .062), (.385, .102, -.008, .068, .065, .064, .074), (.43, .101, -.003, .069, .066, .068, .074),
    (.505, .100, .006, .070, .067, .080, .066), (.60, .098, .004, .075, .070, .080, .074), (.70, .095, .001, .082, .077, .086, .086),
    (.82, .092, 0, .087, .082, .092, .101), (.93, .086, 0, .080, .080, .086, .095), (1.0, .080, 0, .070, .070, .070, .070)], 2.15)


def trousers_base(p):
    x, y, z = split(p)
    leg = np.maximum(LEG(y, x, z), np.maximum(.312 - y, y - .99))
    pel = smax(PELVIS(y, x, z), np.maximum(.815 - y, y - 1.05), .03)
    return smin(leg, pel, .035)


def f_knee(q):
    x, y, z = split(q)
    return np.where(z > 0, rect2(x - .100, y - .507 + .0 * x, .050 - .10 * (.507 - y), .092, .030), .1)


def f_thighpocket(q):
    x, y, z = split(q)
    return np.where(x > .13, rect2(z - .0, y - .70, .050, .070, .012), .1)


def f_seat(q):
    x, y, z = split(q)
    return np.where(z < 0, rect2(x, y - .87, .145, .085, .05), .1)


def trousers_raise(q):
    return .0125 * sstep(-f_knee(q), 0, .020) + .006 * sstep(-f_thighpocket(q), 0, .008)


def trousers_h(q):
    x, y, z = split(q)
    h = .00030 * weave(q)
    for f in (f_knee(q), f_thighpocket(q), f_seat(q)):
        h = h - .0020 * groove(f, .0022) + .0006 * stitch(f, q, .006) + .0006 * stitch(f, q, -.006)
    k = f_knee(q)
    r = np.abs(((y + .15 * np.abs(x - .1)) / .030) % 1 - .5) * .030
    h = h - .0020 * groove(r - .015, .0024) * sstep(-k, .016, .022)
    h = h - .0015 * groove(z + .004, .0018) * (x > .10) * ~(f_thighpocket(q) < .004)
    h = h + .0016 * strap(y - .748, .012) * strap(z, .05) * (x > .13) - .0015 * groove(y - .734, .002) * strap(z, .048) * (x > .13)
    return h


def trousers_col(q):
    x, y, z = split(q)
    dirt = N3(q * 8) * .5 + N2(q * 27) * .3
    w = weave(q)
    col = c3('4a453e') * (1 + .10 * dirt + .18 * w)[..., None]
    k = f_knee(q)
    col = np.where((np.minimum(k, f_seat(q)) < 0)[..., None], c3('34312e') * (1 + .10 * dirt + .15 * w)[..., None], col)
    cup = sstep(-k, .016, .019)
    col = col * (1 - .2 * cup[..., None])
    low = 1 - sstep(y, .35, .75)
    col = col + (c3('7a684e') - col) * (.16 * low * (.6 + .5 * dirt))[..., None]
    return col, .86 + .05 * w - .2 * cup, np.zeros_like(k)


def trousers_extra(q):
    x, y, z = split(q)
    back = 1 - sstep(z, -.03, .04)
    e = .05 + .20 * np.exp(-((y - .50) / .06) ** 2) * back + .20 * np.exp(-((y - .41) / .035) ** 2) + .09 * np.exp(-((y - .62) / .05) ** 2)
    return e + .11 * np.exp(-((y - .86) / .05) ** 2) * sstep(z, 0, .05)


def trousers_pin(q):
    x, y, z = split(q)
    p = np.maximum(1 - sstep(y, .345, .37), sstep(y, .83, .90))
    return np.maximum(p, .95 * sstep(-f_knee(q), 0, .016))


# --- boots ----------------------------------------------------------------------------------------------------------
SHAFT = Loft([
    (.06, .105, -.016, .041, .039, .066, .043), (.11, .105, -.020, .042, .040, .058, .046), (.16, .105, -.022, .044, .042, .054, .047), (.23, .1045, -.020, .053, .051, .056, .059),
    (.30, .104, -.014, .061, .059, .059, .067), (.365, .103, -.010, .068, .066, .066, .073)], 2.25)
FOOT = Loft([
    (-.078, .105, .035, .018, .018, .030, .012), (-.066, .105, .035, .031, .031, .055, .014), (-.03, .105, .035, .038, .038, .070, .014), (.04, .107, .035, .041, .042, .068, .014), (.08, .111, .035, .047, .046, .055, .014),
    (.12, .115, .035, .051, .049, .047, .014), (.16, .116, .035, .051, .047, .043, .014), (.19, .115, .035, .044, .041, .038, .014), (.213, .113, .035, .027, .026, .026, .012)], 2.5)


def boot_out(x, z):
    s = FOOT.f(np.clip(z, -.078, .213))
    dx = x - s[..., 0]
    w = np.where(dx > 0, s[..., 2], s[..., 3])
    return np.maximum(np.abs(dx) - w, np.maximum(-.080 - z, z - .215))


def boots_base(p):
    x, y, z = split(p)
    foot = np.maximum(FOOT(z, x, y), np.maximum(-.078 - z, z - .213))
    d = smin(foot, np.maximum(SHAFT(y, x, z), np.maximum(.05 - y, y - .368)), .035)
    # shin plate, toe cap, heel cup, ankle disc
    d -= .0045 * sstep(-f_shin(x, y, z), 0, .010)
    d -= .0025 * sstep(z, .140, .150) + .003 * sstep(-(np.hypot(z + .012, y - .125) - .027), 0, .008) * (np.abs(x - .105) > .02)
    d -= .003 * sstep(-.040 - z, 0, .012) * (1 - sstep(y, .085, .100))
    for (yy, sl) in BUCKLES:
        s = y - yy - sl * (z + .01)
        d -= .0035 * strap(s, .0125, .003) * sstep(z, -.055, -.040)
    # sole: a welt, a heel block and a step in front of it
    sole = smax(boot_out(x, z) - .0045, np.maximum(-y, y - .029), .004)
    sole = smax(sole, -np.maximum(np.maximum(y - .011, -.006 - z), z - .040), .004)
    return smin(d, sole, .004)


def buckles_h(q):
    return 0 * q[..., 0]


def buckles_col(q):
    o = np.ones(q.shape[:-1])
    return c3('77726b') * o[..., None], .38 * o, .75 * o


BUCKLES = ((.150, -.45), (.235, -.12), (.318, -.05))


def f_shin(x, y, z):
    return np.where(z > 0, rect2(x - .105, y - .262, .036, .085, .022), .05)


def buckles(p):
    """Separate small parts on the outer side."""
    x, y, z = split(p)
    q = np.stack([x, y, z], -1)
    d = np.full(x.shape, .1)
    for (yy, sl), xo in zip(BUCKLES, (.1535, .1615, .1725)):
        zc = -.004
        s = np.array([[1, 0, 0], [0, 1, -sl], [0, sl, 1]], float); s /= np.linalg.norm(s, axis=0)
        lean = np.array([xo, yy + sl * (zc + .01), zc])
        d = np.minimum(d, smax(box(q, lean, (.0040, .0100, .017), .0025, s), -box(q, lean + np.array([.0035, 0, .008]), (.003, .006, .004), .001, s), .001))
    return d


def boots_h(q):
    x, y, z = split(q)
    up = y > .030
    h = .00022 * (N1(q * 260) + .7 * N2(q * 130)) * up
    h = h - .0016 * groove(f_shin(x, y, z), .0018) * up - .0016 * groove(z - .143, .0016) * up
    # creases where the foot bends
    h = h + .0014 * np.sin((z - .10 + .1 * (y - .05)) * 2 * np.pi / .013 + 1.5 * N3(q * 25)) * np.exp(-((z - .095) / .022) ** 2) * sstep(y, .05, .07)
    h = h + .0018 * np.sin((y - .12 - .5 * z) * 2 * np.pi / .019 + 1.5 * N3(q * 20)) * np.exp(-((y - .185) / .022) ** 2) * (f_shin(x, y, z) > 0)
    tread = np.abs((z / .018) % 1 - .5) * .018
    h = h - .003 * groove(tread - .009, .0025) * (y < .020)
    return h - .0015 * groove(y - .0295, .0013)


def boots_col(q):
    x, y, z = split(q)
    dirt = N3(q * 14) * .5 + N2(q * 45) * .4
    col = c3('3b2f27') * (1 + .16 * dirt + .10 * N1(q * 200))[..., None]
    pl = (f_shin(x, y, z) < 0) | ((z > .143) & (y > .03)) | ((z < -.042) & (y < .092))
    col = np.where(pl[..., None], c3('26221f') * (1 + .15 * dirt)[..., None], col)
    st = np.zeros(x.shape, bool)
    for (yy, sl) in BUCKLES:
        st |= (np.abs(y - yy - sl * (z + .01)) < .0125) & (z > -.048)
    col = np.where(st[..., None], c3('211e1c') * (1 + .15 * dirt)[..., None], col)
    sole = y < .0295
    col = np.where(sole[..., None], c3('1d1b1a') * (1 + .2 * dirt)[..., None], col)
    dust = (1 - sstep(y, .02, .16)) * (.55 + .6 * dirt)
    col = col + (c3('8a7558') - col) * np.clip(.34 * dust, 0, 1)[..., None]
    return col, np.where(sole, .9, np.where(pl, .48, .60)) + .10 * dirt + .2 * np.clip(dust, 0, 1), np.zeros_like(y)


# --- gloves ---------------------------------------------------------------------------------------------------------
CUFF = Loft([(.628, 1.42, -.013, .058, .058, .060, .060), (.66, 1.42, -.013, .053, .053, .056, .056), (.70, 1.42, -.012, .041, .040, .045, .045), (.722, 1.42, -.012, .032, .029, .037, .036), (.75, 1.419, -.012, .026, .026, .042, .040)], 2.2)
PALM = Loft([(.70, 1.42, -.012, .028, .026, .034, .034), (.73, 1.418, -.012, .022, .025, .041, .039), (.76, 1.419, -.012, .019, .024, .045, .044), (.79, 1.421, -.012, .0165, .020, .046, .045), (.812, 1.419, -.012, .013, .014, .044, .043)], 2.7)
GRIP = (.800, 1.3845)


def finger(p, zc, r, R, tip, splay):
    """One finger lying round the grip: three bones on an arc."""
    def at(deg, rad):
        a = np.radians(deg)
        return (GRIP[0] + rad * np.cos(a), GRIP[1] + rad * np.sin(a))
    k = [at(88, R + .005), at(22, R + .004), at(-38, R + .001), at(tip, R - .001)]
    zz = [zc, zc + splay, zc + splay * 1.2, zc + splay * 1.1]
    pts = [(a[0], a[1], z) for a, z in zip(k, zz)]
    d = capsule(p, pts[0], pts[1], r * 1.08, r * 1.02)
    d = smin(d, capsule(p, pts[1], pts[2], r * 1.03, r * .97), .004)
    d = smin(d, capsule(p, pts[2], pts[3], r * .98, r * .88), .004)
    # little armoured pads on the first bones
    a, b = np.array(pts[0]), np.array(pts[1])
    m = a * .42 + b * .58 + np.array([.0062, .0062, 0])
    return smin(d, ellipsoid(p, m, (.0125, .0125, r * .80), 2.4), .003)


FINGERS = ((.0245, .0112, .0300, -92, .0025), (.0005, .0117, .0310, -98, .0008), (-.0235, .0112, .0302, -92, -.0008), (-.0465, .0099, .0282, -80, -.0025))


def gloves_base(p):
    x, y, z = split(p)
    q = np.stack([x, y, z], -1)
    d = np.maximum(PALM(x, y, z), np.maximum(.70 - x, x - .812))
    f = np.full(x.shape, .1)
    for a in FINGERS:
        f = smin(f, finger(q, *a), .0022)
    d = smin(d, f, .008)
    # thumb with its ball, going under the grip from the inside
    t = smin(capsule(q, (.732, 1.411, .012), (.768, 1.392, .042), .0185, .0135), capsule(q, (.768, 1.392, .042), (.792, 1.3655, .047), .0132, .0118), .006)
    t = smin(t, capsule(q, (.792, 1.3655, .047), (.809, 1.352, .040), .0118, .0100), .005)
    d = smin(d, t, .012)
    # knuckle guard
    d = smin(d, ellipsoid(q, (.793, 1.4355, -.011), (.021, .0090, .042), 2.8), .003)
    c = np.maximum(CUFF(x, y, z), np.maximum(.632 - x, x - .745))
    c -= .0030 * strap(x - .7165, .0085, .002) + .0025 * (1 - sstep(x, .637, .643))
    return smin(d, c, .010)


def gloves_h(q):
    x, y, z = split(q)
    h = .00016 * (N1(q * 330) + .7 * N2(q * 160))
    top = sstep(y, 1.412, 1.420)
    # seams on the back of the hand and cuff
    for zz in (.010, -.012, -.034):
        h = h - .0011 * groove(z - zz, .0013) * top * (x > .728) * (x < .775)
    h = h - .0012 * groove(np.abs(y - 1.42) , .0013) * (x < .71)
    cr = np.exp(-((x - .728) / .010) ** 2) * (1 - strap(x - .7165, .0095))
    h = h + .0010 * np.sin(x * 2 * np.pi / .008 + 2 * N3(q * 40)) * cr
    ang = np.degrees(np.arctan2(y - GRIP[1], x - GRIP[0]))
    out = np.hypot(x - GRIP[0], y - GRIP[1])
    for a in (24, 16, -36, -43):
        h = h - .0010 * groove(np.radians(ang - a) * out, .0011) * (x > GRIP[0]) * (z < .036)
    kn = rect2(x - .793, z + .011, .015, .037, .008)
    h = h - .0012 * groove(kn, .0012) * (y > 1.432)
    h = h - .0010 * groove(np.abs(((z + .011) / .0225) % 1 - .5) * .0225 - .01125, .0014) * (kn < 0) * (y > 1.432)
    return h


def gloves_col(q):
    x, y, z = split(q)
    dirt = N3(q * 22) * .5 + N2(q * 60) * .4
    col = c3('2b2826') * (1 + .14 * dirt + .12 * N1(q * 300))[..., None]
    tan = ((y > 1.419) & (x > .727) & (x < .776)) | ((x < .705) & (x > .643) & (y > 1.42))
    col = np.where(tan[..., None], c3('8a6a45') * (1 + .16 * dirt + .08 * N1(q * 300))[..., None], col)
    kn = (rect2(x - .793, z + .011, .015, .037, .008) < 0) & (y > 1.430)
    col = np.where(kn[..., None], c3('1c1b1b') * (1 + .1 * dirt)[..., None], col)
    return col, np.where(kn, .38, np.where(tan, .74, .66)) + .06 * dirt, np.zeros_like(y)


# --- helmet ---------------------------------------------------------------------------------------------------------
HY = .026  # the helmet is drawn a little higher than it sits


def hsplit(p):
    return np.abs(p[..., 0]), p[..., 1] + HY, p[..., 2]


def shell(p):
    x, y, z = hsplit(p)
    q = np.stack([x, y, z], -1)
    d = ellipsoid(q, (0, 1.692, -.004), (.127, .134, .150), 2.25)
    d = smin(d, ellipsoid(q, (0, 1.628, -.010), (.116, .085, .138), 2.6), .04)
    chin = ellipsoid(q, (0, 1.614, .082), (.088, .056, .146), 2.4)
    d = smin(d, chin, .045)
    d = smax(d, 1.560 + .10 * np.clip(-z - .02, 0, 1) - y, .010)
    return d


def window(p):
    """Eye port, seen from the front; the lower edge drops towards the sides."""
    x, y, z = hsplit(p)
    top = 1.733 - .9 * x * x
    low = 1.641 - .5 * x * x
    f = smax(y - top, low - y, .02)
    return smax(f, .046 + .25 * np.abs(y - 1.688) - z, .025)


def peak(p):
    x, y, z = hsplit(p)
    yp = 1.806 + .035 * (z - .09) - 2.0 * x * x - 1.6 * np.clip(z - .19, 0, 1) ** 2 + .004 * np.exp(-((x - .038) / .009) ** 2)
    wp = .106 - .22 * np.clip(z - .10, 0, 1) - 3.2 * np.clip(z - .20, 0, 1) ** 2
    blade = smax(smax(np.abs(y - yp) - .0036, x - wp, .003), np.maximum(.045 + 1.2 * x * x - z, z - .284 + 1.9 * x * x), .003)
    q = np.stack([x, y, z], -1)
    arm = smax(shell(p) - .0065, np.minimum(capsule(q, (.112, 1.795, .085), (.130, 1.722, .012), .026, .017), capsule(q, (0, 1.82, .075), (.112, 1.795, .085), .020, .026)), .003)
    return smin(blade, arm, .010)


def helmet_base(p):
    x, y, z = hsplit(p)
    q = np.stack([x, y, z], -1)
    s = shell(p)
    # crest lines and the spoiler at the back
    d = s - .0045 * sstep(.052 - .10 * np.abs(z), -.004, .004) * sstep(y, 1.70, 1.74) * 0
    d -= .0055 * sstep(-rect2(x, y - 1.742, .070 - .25 * (1.742 - y), .030, .014), 0, .008) * (z < -.03)
    d -= .0045 * sstep(-rect2(x, y - 1.600, .040, .020, .010), 0, .006) * (z > .10)
    d = smax(d, -smax(window(p), -(s + .019), .003), .003)
    # vents: chin, sides of the chin, two exhausts at the back, two on top
    v = np.maximum(rect2(x, y - 1.600, .028, .0075, .004), .10 - z)
    v = np.minimum(v, np.maximum(rect2(x - .058, y - 1.603 - .2 * (x - .058), .011, .006, .003), .10 - z))
    v = np.minimum(v, np.maximum(np.minimum(rect2(x, y - 1.7475, .040, .0040, .003), rect2(x, y - 1.7330, .034, .0040, .003)), z + .03))
    d = smax(d, -np.maximum(v, -(s + .010)), .0025)
    # opening for the neck
    d = smax(d, -np.maximum(ellipsoid(q, (0, 1.60, -.005), (.090, .10, .108), 2.3), y - 1.68), .006)
    return smin(d, peak(p), .0015)


def helmet_solid(p):
    """The same helmet without an inside, for the simple level: thin walls do not survive with few triangles."""
    x, y, z = hsplit(p)
    s = shell(p)
    d = s - .0055 * sstep(-rect2(x, y - 1.742, .070 - .25 * (1.742 - y), .030, .014), 0, .008) * (z < -.03)
    d = smax(d, -smax(window(p), -(s + .012), .003), .003)
    return smin(d, peak(p) - .002, .003)


def visor_base(p):
    s = shell(p)
    v = window(p)
    return smax(smax(s + .0045, v + .0005, .002), -(s + .011), .001)


def helmet_h(q):
    x, y, z = hsplit(q)
    s = shell(q)
    on = np.abs(s) < .009
    h = -.0012 * groove(y - 1.583 - .10 * np.clip(-z - .02, 0, 1), .0014) * on
    return h - .0008 * groove(np.hypot(y - 1.722, z - .012) - .010, .0012) * (x > .10)


def helmet_col(q):
    x, y, z = hsplit(q)
    s = shell(q)
    dirt = N3(q * 12) * .5 + N2(q * 50) * .3
    white = c3('d9d3c6') * (1 + .025 * dirt)[..., None]
    col = white
    dark, rust = c3('25272a'), c3('a8482a')
    # painted bands sweep from the temples to the back
    b = y - 1.700 - .42 * (z + .02) - .05 * np.sin(z * 14)
    side = x > .012
    col = np.where((np.abs(b + .012) < .024)[..., None], dark, col)
    col = np.where((np.abs(b + .043) < .0045)[..., None], rust, col)
    col = np.where((np.abs(b - .020) < .0030)[..., None], rust, col)
    col = np.where(((x < .026) & (y > 1.70) & (z < .10))[..., None], dark, col)
    col = np.where(((np.abs(x - .031) < .0022) & (y > 1.70) & (z < .10))[..., None], rust, col)
    rim = y < 1.583 + .10 * np.clip(-z - .02, 0, 1)
    pk = peak(q) < .0035
    deep = s < -.0035
    flat = rim | pk | deep | ((rect2(x, y - 1.600, .040, .020, .010) < 0) & (z > .10)) | ((rect2(x, y - 1.742, .070 - .25 * (1.742 - y), .030, .014) < .001) & (z < -.03))
    col = np.where(flat[..., None], c3('2b2a29') * (1 + .06 * dirt)[..., None], col)
    return col, np.where(deep, .9, np.where(flat, .55, .27)) + .04 * dirt, np.zeros_like(y)


def neck_base(p):
    x, y, z = split(p)
    return np.maximum(np.hypot(x, z - .10 * (y - 1.5)) - .066, np.maximum(1.49 - y, y - 1.62))


# --- which material a face gets (jacket only: a cut in the mesh, so that the line is sharp) ---------------------------
PIPE = .0046


def jacket_cuts(q):
    """Fields whose zero line must be an edge of the mesh. The bands need both of their edges."""
    x, y, z = split(q)
    y0 = f_yoke(q)
    c = dict(shoulder=f_shoulder(q), elbow=f_elbow(q), side=f_side(q), collar=f_collar(q))
    c |= dict(band0=np.maximum(y0 - PIPE, x - .212), band1=np.maximum(y0 + PIPE, x - .212), ring0=x - .352 + PIPE, ring1=x - .352 - PIPE)
    c['gap'] = np.maximum(np.maximum(x - .015, np.abs(y0) - .012), -z)
    return c


def jacket_mat(q):
    c = jacket_cuts(q)
    m = np.zeros(q.shape[0], int)
    dark = np.minimum.reduce([c['shoulder'], c['elbow'], c['side'], c['collar']]) < 0
    m[dark] = 1
    band = (c['band0'] < 0) & (c['band1'] > 0) & (np.abs(q[:, 0]) < .212) & (c['gap'] > 0)
    ring = (c['ring0'] > 0) & (c['ring1'] < 0)
    m[(band | ring) & ~dark] = 2
    return m


TRIM = c3('aeaea8')
