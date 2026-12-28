"""Paints the small textures of the bikes with numpy. Nothing is downloaded.

`parts` is one atlas for everything that is not paint, seat, glass or lamp: horizontal bands, each with its own
roughness and metalness, tiling in U. One material for metal, plastic and rubber keeps the draw calls low;
the colour comes from the vertices.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 1024
# name: first row, last row (from the top of the picture), metalness, roughness, bump strength
BANDS = {
    'polish': (0, 64, 1.0, 0.13, 0.0),
    'brushed': (64, 224, 1.0, 0.36, 0.5),
    'cast': (224, 480, 0.85, 0.52, 1.0),
    'coat': (480, 736, 0.0, 0.62, 0.8),
    'gloss': (736, 800, 0.0, 0.26, 0.0),
    'fins': (800, 928, 0.7, 0.50, 1.6),
    'rubber': (928, 1024, 0.0, 0.86, 1.0),
}


def noise(h, w, size, rng, wrap=True):
    """Smooth noise 0..1, tiling."""
    a = rng.random((max(2, h // size), max(2, w // size)))
    im = Image.fromarray((np.tile(a, (3, 3)) * 255).astype('uint8')).resize((w * 3, h * 3), Image.BICUBIC)
    return np.asarray(im, float)[h:2 * h, w:2 * w] / 255


def normal_map(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)  # green up, as glTF wants it
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).round().astype('uint8')


def save(a, path, q=88):
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    im.convert('RGB').save(path, quality=q, subsampling=0)


def parts(out):
    rng = np.random.default_rng(7)
    base = np.full((S, S), 1.0)
    rough = np.zeros((S, S))
    metal = np.zeros((S, S))
    nrm = np.zeros((S, S, 3), 'uint8') + np.array([128, 128, 255], 'uint8')
    for name, (a, b, m, r, k) in BANDS.items():
        h = b - a
        metal[a:b] = m
        rough[a:b] = r
        hgt = np.zeros((h, S))
        if name == 'brushed':
            streak = noise(h, S, 2, rng) * 0.0 + np.repeat(rng.random((h, 8)), S // 8, 1)
            streak = np.asarray(Image.fromarray((streak * 255).astype('uint8')).filter(ImageFilter.BoxBlur(1)), float) / 255
            rough[a:b] += (streak - 0.5) * 0.10
            base[a:b] = 0.975 + streak * 0.025
            hgt = streak
        elif name == 'cast':
            hgt = noise(h, S, 3, rng) * 0.6 + noise(h, S, 2, rng) * 0.4
            rough[a:b] += (noise(h, S, 32, rng) - 0.5) * 0.14
            base[a:b] = 0.95 + noise(h, S, 12, rng) * 0.05
        elif name == 'coat':
            hgt = noise(h, S, 5, rng) * 0.7 + noise(h, S, 2, rng) * 0.3
            rough[a:b] += (noise(h, S, 40, rng) - 0.5) * 0.10
            base[a:b] = 0.96 + noise(h, S, 20, rng) * 0.04
        elif name == 'fins':
            # Radiator: flat tubes across, thin folded fins between them.
            y = np.arange(h)[:, None] % 16
            x = np.arange(S)[None, :] % 8
            tube_ = (y < 4).astype(float) * np.ones((1, S))
            fin = ((x + (y // 4) * 2) % 8 < 3).astype(float)
            hgt = np.maximum(tube_, fin * 0.6)
            base[a:b] = 0.12 + 0.88 * hgt
        elif name == 'rubber':
            hgt = noise(h, S, 3, rng) * 0.5
            base[a:b] = 0.9 + noise(h, S, 16, rng) * 0.1
        nrm[a:b] = normal_map(hgt, {'brushed': 0.0, 'cast': 0.45, 'coat': 0.30, 'fins': 1.4, 'rubber': 0.4}.get(name, 0))
    orm = np.stack([np.full((S, S), 1.0), rough, metal], -1) * 255
    save(np.repeat(base[..., None], 3, 2) * 255, f'{out}/parts_base.jpg', 85)
    save(orm, f'{out}/parts_orm.jpg', 85)
    save(nrm, f'{out}/parts_normal.jpg', 68)


def dash(out):
    """What the screen shows until the game draws on it: a plain instrument face."""
    W, H = 512, 288
    im = Image.new('RGB', (W * 2, H * 2), (8, 11, 15))
    d = ImageDraw.Draw(im)
    c = (232, 238, 242)
    d.arc([60, 60, 60 + 440, 60 + 440], 140, 400, fill=(60, 72, 82), width=26)
    d.arc([60, 60, 60 + 440, 60 + 440], 140, 215, fill=(255, 150, 40), width=26)
    for i in range(14):
        a = np.radians(140 + i * 20)
        d.line([280 + 180 * np.cos(a), 280 + 180 * np.sin(a), 280 + 200 * np.cos(a), 280 + 200 * np.sin(a)], fill=c, width=5)

    def zero(x, y, w, h, t):
        d.rounded_rectangle([x, y, x + w, y + h], 26, outline=c, width=t)
    zero(230, 205, 100, 150, 20)
    zero(640, 90, 60, 96, 13)
    d.rounded_rectangle([600, 260, 950, 280], 8, fill=(60, 72, 82))
    d.rounded_rectangle([600, 260, 840, 280], 8, fill=(90, 200, 120))
    for i in range(3):
        d.rounded_rectangle([600, 330 + i * 60, 950 - i * 70, 350 + i * 60], 8, fill=(50, 60, 70))
    save(im.resize((W, H), Image.LANCZOS), f'{out}/dash.jpg', 88)


def make(out, own):
    """own: the bike's own pictures.py, with its paint and seat."""
    os.makedirs(out, exist_ok=True)
    parts(out)
    own.paint(out)
    own.seat(out)
    dash(out)
    # The distant model gets very small copies.
    for name, size in (('parts_orm', 64), ('paint_base', 256), ('seat_base', 128), ('dash', 64)):
        im = Image.open(f'{out}/{name}.jpg')
        im.resize((size, max(1, size * im.height // im.width)), Image.BOX).save(f'{out}/{name}_lod.jpg', quality=90, subsampling=0)
