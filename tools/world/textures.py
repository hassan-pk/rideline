"""Builds our texture set in public/textures/world from CC0 sources (Poly Haven) and from painting.

  python3 -I tools/world/textures.py <folder for downloads>

Every tile gets the same treatment: large light and dark patches are taken out (they would show the
repetition), the colour is pulled to our palette, height goes into the blue channel of the normal map.
"""
import math, os, random, sys, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DL = sys.argv[1]
ONLY = set(sys.argv[2:])
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/textures/world')
os.makedirs(DL, exist_ok=True); os.makedirs(OUT, exist_ok=True)

def fetch(name, kind):
    f = os.path.join(DL, f'{name}_{kind}_1k.jpg')
    if not os.path.exists(f):
        u = f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{name}/{name}_{kind}_1k.jpg'
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}))
        open(f, 'wb').write(r.read())
    return np.asarray(Image.open(f).convert('RGB').resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255

def blur(a, r):
    """Gaussian that wraps round, so tiles stay tiles."""
    n = a.shape[0]; f = np.fft.fftfreq(n) * n
    g = np.exp(-2 * (math.pi * r / n) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    if a.ndim == 2: return np.fft.ifft2(np.fft.fft2(a) * g).real
    return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)

def save(a, name, q=78, size=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size: im = im.resize((size, size), Image.LANCZOS)
    p = os.path.join(OUT, name + '.webp'); im.save(p, quality=q, method=6)
    print(name, im.size, os.path.getsize(p) // 1024, 'KB')

def noise(n, cells, seed, octaves=4):
    """Tiling value noise, 0..1."""
    r = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); amp = 1.0; tot = 0
    for _ in range(octaves):
        g = r.random((cells, cells)); t = np.arange(n) / n * cells; i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f)
        a = g[i % cells]; b = g[(i + 1) % cells]; j = (i + 1) % cells; i0 = i % cells
        top = a[:, i0] * (1 - f) + a[:, j] * f; bot = b[:, i0] * (1 - f) + b[:, j] * f
        out += amp * (top * (1 - f[:, None]) + bot * f[:, None]); tot += amp; amp *= 0.5; cells *= 2
    return out / tot

def tile(src, name, target, chroma=0.5, contrast=1.0, flat=0.75, nsize=512, bump=1.0, q=74):
    c = fetch(src, 'diff'); n = fetch(src, 'nor_gl'); h = fetch(src, 'disp')[..., 0]
    low = blur(c, 90); c = c - flat * (low - low.mean((0, 1)))
    mean = c.mean((0, 1)); lum = c @ np.array([0.3, 0.59, 0.11], np.float32); m = lum.mean()
    t = np.array(target, np.float32) / 255
    tint = (c - lum[..., None]) - (mean - m)
    out = t * (1 + contrast * (lum - m) / m)[..., None] + chroma * tint
    save(out, name + '_c', q)
    h = h - 0.7 * (blur(h, 70) - h.mean()); lo, hi = np.percentile(h, [1, 99]); h = np.clip((h - lo) / (hi - lo), 0, 1)
    v = (n * 2 - 1); v[..., :2] = (v[..., :2] - v[..., :2].mean((0, 1))) * bump
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    save(np.stack([v[..., 0] * 0.5 + 0.5, v[..., 1] * 0.5 + 0.5, h], -1), name + '_n', 82, nsize)

def tiles():
    tile('withered_grass', 'grass', (160, 145, 111), 0.7, 1.35)
    tile('gravelly_sand', 'dirt', (146, 126, 101), 0.6, 1.2)
    tile('rocky_trail', 'scree', (141, 133, 122), 0.5, 1.0)
    tile('rock_face_03', 'rock', (131, 121, 109), 0.6, 1.25, 0.6)
    tile('rock_ground_02', 'gravel', (143, 136, 125), 0.35, 1.1)
    tile('asphalt_04', 'asphalt', (116, 114, 110), 0.15, 1.35, 1.0)
    tile('stacked_stone_wall', 'wall', (134, 126, 115), 0.4, 0.85, 0.5)
    tile('pine_bark', 'bark', (104, 84, 68), 0.5, 1.0, nsize=256, q=60)

def road():
    """One stretch of road: x across (6.5 m), y along (26 m). R paint, G dark (tar, tyres, patches), B cracks."""
    S = 2; W, H = 512 * S, 1024 * S; mx = W / 6.5; my = H / 26
    rnd = random.Random(5)
    def layer(draw, soft=0.6):
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        for dy in (-H, 0, H): draw(d, dy)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(soft * S))).astype(np.float32) / 255
    # Lines: a broken centre line (3 m, gap 3.5 m) and two edge lines.
    def lines(d, dy):
        for i in range(4): d.rectangle([W / 2 - 0.06 * mx, i * 6.5 * my + dy, W / 2 + 0.06 * mx, (i * 6.5 + 3) * my + dy], fill=255)
        for x in (0.28, 6.22): d.rectangle([(x - 0.055) * mx, dy, (x + 0.055) * mx, H + dy], fill=255)
    paint = layer(lines, 0.5)
    big = np.asarray(Image.fromarray((noise(1024, 16, 3, 5) * 255).astype(np.uint8)).resize((W, H))).astype(np.float32) / 255
    fine = np.asarray(Image.fromarray((noise(1024, 160, 4, 3) * 255).astype(np.uint8)).resize((W, H))).astype(np.float32) / 255
    wear = np.clip((big * 0.65 + fine * 0.6 - 0.40) * 5, 0, 1)
    paint = paint * (0.30 + 0.70 * wear)
    # Patches of newer asphalt and tar bands.
    patches = [(0.45, 7.2, 1.5, 2.6), (4.1, 14.6, 1.9, 1.2), (3.55, 21.8, 1.3, 3.0)]
    def patch(d, dy):
        for x, y, w, h in patches:
            p = [(x, y), (x + w, y + rnd.uniform(-.06, .06)), (x + w + .04, y + h), (x - .05, y + h + .05)]
            d.polygon([(a * mx, b * my + dy) for a, b in p], fill=120)
    rnd2 = rnd.getstate(); dark = layer(patch, 0.8)
    def wander(d, dy, x, y, length, ang, width, seed, fork=0.12, depth=0):
        r = random.Random(seed); 
        while length > 0:
            s = 0.05; ang += r.gauss(0, 0.22) + (0 if depth else 0.0); nx = x + math.sin(ang) * s; ny = y + math.cos(ang) * s
            w = max(1, width * S * r.uniform(0.6, 1.3))
            d.line([x * mx, y * my + dy, nx * mx, ny * my + dy], fill=int(r.uniform(150, 255)), width=int(round(w)))
            x, y = nx, ny; length -= s
            if depth < 2 and r.random() < fork * s * 6: wander(d, dy, x, y, length * r.uniform(0.1, 0.4), ang + r.choice([-1, 1]) * r.uniform(0.6, 1.3), width * 0.7, r.random(), fork, depth + 1)
    def cracks(d, dy):
        for i, (x, y, l, a) in enumerate([(1.0, 2, 7, 0.0), (5.3, 9, 9, 0.05), (3.3, 15, 6, -.05), (0.6, 18, 5, .1), (5.8, 21, 4, -.1), (0.2, 6.5, 3.2, 1.5), (3.1, 12.4, 3.4, 1.6), (0.3, 23, 6.0, 1.52), (4.2, 4, 2.3, 1.3)]):
            wander(d, dy, x, y, l, a, 0.9, 100 + i)
        r = random.Random(9)   # crazed areas where wheels run
        for cx, cy in ((5.2, 13.5), (1.3, 8.5)):
            for k in range(26):
                wander(d, dy, cx + r.gauss(0, .35), cy + r.gauss(0, .9), r.uniform(.2, .8), r.uniform(0, 6.3), 0.6, k * 7 + int(cx * 100), 0.5, 1)
    crack = np.clip(layer(cracks, 0.5) * 2.2, 0, 1)
    def seals(d, dy):  # tar poured into two old cracks
        r = random.Random(31)
        for x, y, l in ((4.6, 1, 6), (1.9, 17, 5)):
            px = x
            for k in range(int(l / .1)):
                nx = px + r.gauss(0, .035); d.line([px * mx, (y + k * .1) * my + dy, nx * mx, (y + k * .1 + .1) * my + dy], fill=230, width=int(5 * S * r.uniform(.7, 1.2))); px = nx
    seal = layer(seals, 0.7)
    x = (np.arange(W) + .5) / mx
    tracks = sum(np.exp(-((x - c) / .33) ** 2) for c in (0.95, 2.45, 4.05, 5.55))[None, :]
    stains = np.clip((big - 0.45) * 2.2, 0, 1)
    g = np.clip(0.75 * dark + 0.85 * seal + 0.20 * tracks * (0.6 + 0.8 * big) + 0.22 * stains, 0, 1)
    paint = paint * (1 - 0.95 * np.clip(dark * 2.4, 0, 1)) * (1 - seal)
    a = np.stack([paint, g, crack * (1 - 0.7 * dark)], -1)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((512, 1024), Image.LANCZOS)
    p = os.path.join(OUT, 'road.webp'); im.save(p, quality=88, method=6); print('road', os.path.getsize(p) // 1024, 'KB')

def bleed(rgb, alpha):
    """Colour under transparent pixels, so that small mip levels get no dark rim."""
    im = Image.fromarray((np.dstack([rgb, alpha]) * 255).astype(np.uint8), 'RGBA'); base = np.zeros_like(rgb); have = np.zeros(alpha.shape)
    for r in (1, 3, 8, 24, 80):
        a = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
        c = np.stack([np.asarray(Image.fromarray((rgb[..., i] * alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 for i in range(3)], -1)
        w = np.clip(a * 20, 0, 1) * (1 - have); base += np.where(a[..., None] > 0.004, c / np.maximum(a, .004)[..., None], 0) * w[..., None]; have += w
    k = np.clip(alpha * 1.5, 0, 1)[..., None]
    return rgb * k + np.clip(base, 0, 1) * (1 - k)

def sprite(im, name, size):
    im = im.resize(size, Image.LANCZOS); a = np.asarray(im).astype(np.float32) / 255
    c = bleed(a[..., :3], a[..., 3])
    out = Image.fromarray((np.dstack([np.clip(c, 0, 1), a[..., 3]]) * 255).astype(np.uint8), 'RGBA')
    p = os.path.join(OUT, name + '.webp'); out.save(p, quality=82, method=6, exact=True); print(name, size, os.path.getsize(p) // 1024, 'KB')

def pine():
    """A pine branch seen from above: stem at the bottom centre, needles in brushes."""
    S = 3; N = 512 * S; r = random.Random(11); im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    twigs = []
    def grow(x, y, a, l, w, depth):
        n = max(3, int(l / (13 * S)))
        for i in range(n):
            nx = x + math.sin(a) * l / n; ny = y - math.cos(a) * l / n
            twigs.append((x, y, nx, ny, w * (1 - .6 * i / n), a, depth, i / n)); x, y = nx, ny; a += r.gauss(0, .05) + (0.03 if a < 0 else -0.03) * (depth > 0)
            if depth < 2 and i > 0:
                for sd in (-1, 1):
                    if r.random() < (.62 if depth == 0 else .26): grow(x, y, a + sd * r.uniform(.75, 1.05), l * (.60 if depth == 0 else .34) * (1 - .66 * i / n) * r.uniform(.7, 1.1), w * .55, depth + 1)
    grow(N / 2, N * .995, 0, N * .84, 6 * S, 0)
    for x, y, nx, ny, w, a, dep, f in twigs: d.line([x, y, nx, ny], fill=(82, 64, 48, 255), width=max(1, int(w)))
    order = []
    for x, y, nx, ny, w, a, dep, f in twigs:
        if dep == 0 and f < .3: continue
        for k in range(17 if dep else 14):
            t = r.random(); order.append((x + (nx - x) * t, y + (ny - y) * t, a + r.choice([-1, 1]) * r.uniform(.25, 1.05), r.uniform(10, 19) * S, dep))
    r.shuffle(order)
    for q, (x, y, a, l, dep) in enumerate(order):
        lit = .42 + .72 * q / len(order) + r.uniform(-.12, .12); base = (80, 92, 58) if r.random() > .12 else (120, 108, 66)
        if r.random() < .25: base = (98, 112, 70)
        c = tuple(int(min(255, v * lit)) for v in base) + (255,)
        mxx = x + math.sin(a) * l * .5 + r.gauss(0, S); my_ = y - math.cos(a) * l * .5 + r.gauss(0, S)
        d.line([x, y, mxx, my_, x + math.sin(a) * l, y - math.cos(a) * l + 1.5 * S], fill=c, width=int(round(1.15 * S)), joint='curve')
    sprite(im, 'pine', (512, 512))

def grass():
    """Four dry tufts side by side."""
    S = 3; W, H = 1024 * S, 256 * S; r = random.Random(4); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [(186, 164, 108), (164, 146, 92), (142, 134, 78), (204, 184, 132), (118, 118, 66)]
    for t in range(4):
        cx = (t + .5) * W / 4; n = (95, 70, 120, 55)[t]; tall = (.9, .7, .55, .95)[t]
        for k in range(n):
            bx = cx + r.gauss(0, W * .022); lean = r.gauss(0, .38) + (bx - cx) / (W * .10); L = H * tall * r.uniform(.45, 1.03) * math.cos(min(1.2, abs(lean)) * .7)
            c = cols[min(4, int(abs(r.gauss(0, 1.6))))]; lit = .62 + .55 * k / n; pts = []
            for i in range(9):
                f = i / 8; pts.append((bx + math.sin(lean) * L * f * (.35 + .75 * f), H - L * (f - .16 * abs(lean) * f * f)))
            for i in range(8):
                f = i / 8; sh = lit * (.55 + .5 * f); w = max(1, (3.6 * (1 - f) + .7) * S * .8)
                d.line([pts[i], pts[i + 1]], fill=tuple(int(min(255, v * sh)) for v in c) + (255,), width=int(round(w)))
            if t == 3 and r.random() < .5:  # seed heads
                x, y = pts[-1]; d.ellipse([x - 2.2 * S, y - 7 * S, x + 2.2 * S, y + 6 * S], fill=(196, 172, 120, 255))
    sprite(im, 'grass', (1024, 256))

def signs():
    """Four plates side by side: bend left, bend right, chevron left, chevron right. No letters."""
    S = 4; T = 128 * S; im = Image.new('RGB', (4 * T, T), (120, 122, 124)); d = ImageDraw.Draw(im)
    for i in (0, 1):
        m = lambda x, y: ((i * T + (x if i == 0 else 1 - x) * T), y * T)
        d.polygon([m(.5, .03), m(.97, .5), m(.5, .97), m(.03, .5)], fill=(24, 24, 26))
        d.polygon([m(.5, .07), m(.93, .5), m(.5, .93), m(.07, .5)], fill=(232, 176, 40))
        d.line([m(.57, .76), m(.57, .50), m(.54, .44), m(.40, .40)], fill=(24, 24, 26), width=int(.075 * T), joint='curve')
        d.polygon([m(.26, .385), m(.43, .28), m(.42, .50)], fill=(24, 24, 26))
    for i in (2, 3):
        d.rectangle([i * T, 0, (i + 1) * T, T], fill=(232, 176, 40)); m = lambda x, y: (i * T + (x if i == 2 else 1 - x) * T, y * T)
        d.polygon([m(.16, .5), m(.58, .06), m(.86, .06), m(.44, .5), m(.86, .94), m(.58, .94)], fill=(26, 26, 28))
    a = np.asarray(im).astype(np.float32) / 255; a = a * (0.86 + 0.2 * np.asarray(Image.fromarray((noise(512, 12, 8) * 255).astype(np.uint8)).resize((4 * T, T))).astype(np.float32)[..., None] / 255)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((512, 128), Image.LANCZOS)
    p = os.path.join(OUT, 'signs.webp'); im.save(p, quality=86, method=6); print('signs', os.path.getsize(p) // 1024, 'KB')

def clouds():
    """Only the clouds of a photographed sky; the blue and the sun are painted by the sky shader. R how much cloud, G how bright."""
    f = os.path.join(DL, 'sky.hdr')
    if not os.path.exists(f):
        r = urllib.request.urlopen(urllib.request.Request('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloofendal_48d_partly_cloudy_puresky_2k.hdr', headers={'User-Agent': 'Mozilla/5.0'}))
        open(f, 'wb').write(r.read())
    b = open(f, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); h, w = int(b[i:j].split()[1]), int(b[i:j].split()[3]); p = j + 1
    raw = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        p += 4
        for ch in range(4):
            x = 0
            while x < w:
                n = b[p]; p += 1
                if n > 128: raw[y, x:x + n - 128, ch] = b[p]; p += 1; x += n - 128
                else: raw[y, x:x + n, ch] = np.frombuffer(b, np.uint8, n, p); p += n; x += n
    c = raw[..., :3].astype(np.float32) * np.exp2(raw[..., 3:].astype(np.float32) - 136); c = c[:h // 2]
    lum = c @ np.array([.21, .72, .07]); sat = c[..., 2] / np.maximum(c[..., 0], 1e-4)
    np.save(os.path.join(DL, 'sky.npy'), c); print('blue/red', np.percentile(sat, [2, 10, 30, 50, 70, 90]), 'lum', np.percentile(lum, [5, 50, 90, 99]))
    cover = np.clip((2.35 - sat) / 1.25, 0, 1); bright = np.clip(lum / np.percentile(lum[cover > .5], 93), 0, 1) ** .6
    # The shaded middle of a cloud is as blue as the sky: close such holes.
    big = Image.fromarray((np.pad(cover, 40, mode='wrap') * 255).astype(np.uint8)).resize((w // 4 + 20, h // 8 + 20), Image.BILINEAR)
    shut = big.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.MinFilter(21)).filter(ImageFilter.GaussianBlur(1.5)).resize((w + 80, h // 2 + 80), Image.BICUBIC)
    cover = np.maximum(cover, np.asarray(shut)[40:-40, 40:-40] / 255.0)
    a = np.stack([cover, bright, np.zeros_like(bright)], -1)
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((1024, 512), Image.LANCZOS); q = os.path.join(OUT, 'clouds.webp'); im.save(q, quality=84, method=6); print('clouds', os.path.getsize(q) // 1024, 'KB')

for f in (tiles, road, pine, grass, signs, clouds):
    if not ONLY or f.__name__ in ONLY: f()
