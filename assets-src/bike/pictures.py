"""Paint and seat pictures of the power cruiser."""
import numpy as np
from PIL import Image
from textures import noise, normal_map, save

# The paint is projected from the side, (z0, z1, y0, y1); the seat from above, (z0, z1, x0, x1).
PAINT_BOX = (0.40, 1.24, 0.60, 1.02)
SEAT_BOX = (-0.25, 0.55, -0.27, 0.27)
PAINT_ROUGH = 0.14
PAINT_METAL = 0.0
GLASS_ALPHA = 0.62       # a dark flyscreen
LAMP = (0.9, 0.93, 1.0)  # the ring of light is on by day


def paint(out):
    """Plain white: the body is one colour, its lines come from the metal parts on it."""
    save(Image.new('L', (16, 8), 255), f'{out}/paint_base.jpg', 90)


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
    edge = np.where(Z > 0.05, 0.122 - np.clip((Z - 0.34) / 0.2, 0, 1) * 0.070, 0.088)
    field = (ax < edge) & (np.abs(Z - 0.095) > 0.055)
    v = ((Z + 0.10 * ax ** 2 / 0.1) % 0.036) / 0.036
    roll = np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1))
    hgt = np.where(field, hgt + roll * 9.0, hgt)
    base = np.where(field, base * (0.45 + 0.55 * roll ** 0.6), base)
    for dist in (np.abs(ax - edge),):
        groove = np.exp(-(dist / 0.0016) ** 2) * (np.abs(Z - 0.095) > 0.055)
        hgt -= groove * 2.6
        base = base * (1 - 0.6 * groove)
    thread = np.exp(-((ax - edge - 0.006) / 0.0010) ** 2) * ((Z % 0.007) < 0.0048) * (np.abs(Z - 0.095) > 0.055)
    hgt += thread * 1.2
    base = base + thread * 1.6
    tone = np.clip(base[..., None] * np.array([0.120, 0.116, 0.114]) * 1.05, 0, 1)  # black leather
    save(tone * 255, f'{out}/seat_base.jpg', 88)
    save(normal_map(hgt, 0.8), f'{out}/seat_normal.jpg', 76)
