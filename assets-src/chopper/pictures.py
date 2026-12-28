"""Paint and seat pictures of the chopper."""
import numpy as np
from PIL import Image, ImageDraw
from textures import noise, normal_map, save

# The paint is projected from the side, (z0, z1, y0, y1), and only the tank lies inside; the seat from above, (z0, z1, x0, x1).
PAINT_BOX = (0.40, 1.24, 0.60, 1.02)
SEAT_BOX = (-0.05, 0.65, -0.24, 0.24)
PAINT_ROUGH = 0.20
PAINT_METAL = 0.30


def paint(out):
    """White is the body colour; the graphics are only darker, so that any colour works."""
    W, H, k = 1024, 512, 2
    im = Image.new('L', (W * k, H * k), 255)
    d = ImageDraw.Draw(im)
    z0, z1, y0, y1 = PAINT_BOX

    def P(z, y):
        return ((z - z0) / (z1 - z0) * W * k, (y1 - y) / (y1 - y0) * H * k)

    def bez(a, b, c, e, n=40):
        t = np.linspace(0, 1, n)[:, None]
        a, b, c, e = map(np.array, (a, b, c, e))
        return [P(*q) for q in a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + e * t ** 3]
    # A long dark spear along the flank, with a fine line round it.
    top = bez((1.150, 0.862), (1.02, 0.925), (0.82, 0.880), (0.545, 0.748))
    low = bez((0.545, 0.748), (0.74, 0.800), (0.96, 0.775), (1.150, 0.862))
    d.polygon(top + low, fill=30)
    top = bez((1.172, 0.866), (1.03, 0.944), (0.81, 0.898), (0.505, 0.742))
    low = bez((0.505, 0.742), (0.75, 0.782), (0.98, 0.757), (1.172, 0.866))
    d.line(top + low, fill=70, width=9, joint='curve')
    save(im.resize((W, H), Image.LANCZOS), f'{out}/paint_base.jpg', 90)


def seat(out):
    W, H = 1024, 512
    rng = np.random.default_rng(3)
    z0, z1, x0, x1 = SEAT_BOX
    Z, X = np.meshgrid(z0 + (np.arange(W) + 0.5) / W * (z1 - z0), x0 + (np.arange(H) + 0.5) / H * (x1 - x0))
    ax = np.abs(X)
    grain = np.abs(noise(H, W, 4, rng) * 0.5 + noise(H, W, 8, rng) * 0.5 - 0.5) * 2
    base = 0.9 + 0.1 * noise(H, W, 60, rng)
    hgt = grain * 0.5
    # Padded rolls across the seat inside a stitched border.
    edge = 0.108 - np.clip((Z - 0.36) / 0.2, 0, 1) * 0.066
    field = (ax < edge) & (Z > 0.115)
    v = ((Z + 0.10 * ax ** 2 / 0.1) % 0.036) / 0.036
    roll = np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1))
    hgt = np.where(field, hgt + roll * 9.0, hgt)
    base = np.where(field, base * (0.45 + 0.55 * roll ** 0.6), base)
    for dist in (np.abs(ax - edge),):
        groove = np.exp(-(dist / 0.0016) ** 2) * (Z > 0.115)
        hgt -= groove * 2.6
        base = base * (1 - 0.6 * groove)
    thread = np.exp(-((ax - edge - 0.006) / 0.0010) ** 2) * ((Z % 0.007) < 0.0048) * (Z > 0.115)
    hgt += thread * 1.2
    base = base + thread * 1.6
    tone = np.clip(base[..., None] * np.array([0.205, 0.150, 0.120]) * 1.05, 0, 1)  # dark brown leather
    save(tone * 255, f'{out}/seat_base.jpg', 88)
    save(normal_map(hgt, 0.8), f'{out}/seat_normal.jpg', 76)
