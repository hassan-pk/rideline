"""Paint and seat pictures of the adventure bike."""
import numpy as np
from PIL import Image, ImageDraw
from textures import noise, normal_map, save

# The paint and seat pictures are projected from the side and from above: (z0, z1, y0, y1) and (z0, z1, x0, x1).
PAINT_BOX = (-0.45, 1.80, 0.25, 1.375)
SEAT_BOX = (-0.25, 0.75, -0.27, 0.27)


def paint(out):
    """White is the body colour; the graphics are only darker, so that any colour works."""
    W, H = 1024, 512
    k = 2
    im = Image.new('L', (W * k, H * k), 255)
    d = ImageDraw.Draw(im)
    z0, z1, y0, y1 = PAINT_BOX

    def P(z, y):
        return ((z - z0) / (z1 - z0) * W * k, (y1 - y) / (y1 - y0) * H * k)
    # A slanted dark field on the lower half of the shroud, with a thin line running ahead of it.
    d.polygon([P(1.026, 0.66), P(1.165, 0.862), P(1.40, 0.905), P(1.40, 0.893), P(1.20, 0.835), P(1.27, 0.66)], fill=26)
    d.polygon([P(1.125, 0.862), P(1.140, 0.862), P(1.001, 0.66), P(0.986, 0.66)], fill=26)
    d.polygon([P(1.100, 0.862), P(1.106, 0.862), P(0.967, 0.66), P(0.961, 0.66)], fill=26)
    # Tail: the same slant again.
    d.polygon([P(0.044, 0.66), P(0.124, 0.66), P(0.22, 0.90), P(0.14, 0.90)], fill=26)
    d.polygon([P(0.004, 0.66), P(0.019, 0.66), P(0.115, 0.90), P(0.10, 0.90)], fill=26)
    im = im.resize((W, H), Image.LANCZOS)
    save(im, f'{out}/paint_base.jpg', 88)


def seat(out):
    W, H = 1024, 512
    rng = np.random.default_rng(3)
    z0, z1, x0, x1 = SEAT_BOX
    z = z0 + (np.arange(W) + 0.5) / W * (z1 - z0)
    x = x0 + (np.arange(H) + 0.5) / H * (x1 - x0)
    Z, X = np.meshgrid(z, x)
    grain = noise(H, W, 4, rng) * 0.5 + noise(H, W, 7, rng) * 0.5
    grain = np.abs(grain - 0.5) * 2
    base = np.full((H, W), 1.0) * (0.9 + 0.1 * noise(H, W, 60, rng))
    hgt = grain * 0.55
    ax = np.abs(X)
    # Ribbed centre field; the edge of the field is a stitched seam.
    edge = 0.098 - np.clip((Z - 0.42) / 0.3, 0, 1) * 0.045 - np.clip((0.0 - Z) / 0.25, 0, 1) * 0.03
    field = ax < edge
    v = (Z + ax * 0.55) % 0.030
    rib = np.clip(np.abs(v - 0.015) / 0.0018, 0, 1)
    hgt = np.where(field, hgt * 0.5 + rib * 1.6, hgt)
    base = np.where(field, base * (0.55 + 0.45 * rib) * 1.12, base * 0.92)
    seam = np.abs(ax - edge)
    hgt -= np.exp(-(seam / 0.0016) ** 2) * 2.6
    base *= 1 - 0.6 * np.exp(-(seam / 0.0016) ** 2)
    st = np.abs(ax - edge - 0.006)
    thread = np.exp(-(st / 0.0010) ** 2) * ((Z % 0.007) < 0.0048)
    hgt += thread * 1.2
    base = base + thread * 2.2  # light thread
    save(np.repeat(np.clip(base * 0.33, 0, 1)[..., None], 3, 2) * 255, f'{out}/seat_base.jpg', 88)
    save(normal_map(hgt, 0.9), f'{out}/seat_normal.jpg', 86)
