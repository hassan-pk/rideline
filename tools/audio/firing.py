"""Which engine is it? Measures the firing pattern of the recordings and compares it with the theory.    python3 -I tools/audio/firing.py <folder with the downloads>
Two bangs a crank degrees apart in a cycle of 720 make the harmonic k of the cycle as strong as |1 + r exp(-i pi k a / 360)|. Exhaust, air and microphone bend this, but they are
tied to frequency, not to k: while the revs sweep, a smooth curve over frequency takes them out. The angle that then explains the levels best is the firing interval (a or 720 - a)."""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from dsp import *
SRC = pathlib.Path(sys.argv[1]); K = np.arange(1, 17)
CASES = [  # label, theory, stretches with a clear sweep
    ('270 degree twin (idle, control)', 270, [('432304', .5, 10, [(0, 1346), (10, 1346)])]),
    ('cruiser: pull_5700, pull_7000, coast_5600', 270, [('412431', .8, 2.35, [(.8, 4900), (2.35, 7750)]), ('412431', 3.3, 5.4, [(3.3, 5500), (5.4, 7450)]), ('412431', 6.6, 8.3, [(6.6, 5500), (8.3, 6800)])]),
    ('cruiser: pull_3300, pull_4400, coast_3100, coast_3900', 270, [('412432', .2, 4.7, [(.2, 4100), (2, 3500), (4.7, 2800)]), ('412432', 8, 11.4, [(8, 2950), (9.7, 3850), (11.4, 4800)])]),
    ('chopper: idle, coast_2150, coast_3200', 315, [('420464', 23.6, 26.4, [(23.6, 1550), (24.8, 2250), (26.4, 3090)]), ('420464', 16.9, 18.3, [(16.9, 2000), (17.3, 2100), (18.3, 3150)])]),
    ('chopper: pull_1450, pull_2150', 315, [('onboard', 104.5, 110.4, [(104.5, 1950), (107, 2250), (110.4, 1920)]), ('onboard', 20.4, 22.2, [(20.4, 1750), (22.2, 2230)]), ('onboard', 111, 116, [(111, 1530), (116, 1480)])]),
    ('chopper: pull_3200, pull_4300, pull_5300', 315, [('ride', 34, 37.6, [(34, 3650), (35, 4300), (37.6, 5350)]), ('ride', 8, 13, [(8, 1900), (11, 3080), (13, 3650)]), ('ride', 22.5, 27.5, [(22.5, 1800), (25, 2650), (27.5, 3300)])]),
]
def levels(name, a, b, anchors):
    x = load(SRC / f'{name}.wav', a, b); T, f = find_cycle(x, a, anchors, .08); h = int(.125 * SR); w = np.hanning(2 * h); out = []
    for i in range(0, len(T), 2):
        c = int(T[i] * SR)
        if c < h or c + h > len(x): continue
        phase = np.cumsum(np.interp(T[i] + np.arange(-h, h) / SR, T, f)) / SR; s = x[c - h:c + h] * w
        out.append([f[i], *(20 * np.log10(abs((s * np.exp(-2j * np.pi * k * phase)).sum()) / w.sum() + 1e-9) for k in K)])
    return np.array(out)
for label, theory, cuts in CASES:
    rows = np.concatenate([levels(*c) for c in cuts]); f, A = rows[:, :1], rows[:, 1:]; n = len(f); u = np.log(K * f); grid = np.linspace(u.min(), u.max(), 14)
    W = np.maximum(0, 1 - abs(u[..., None] - grid) / (grid[1] - grid[0])).reshape(-1, 14); T = np.repeat(np.eye(n), len(K), 0); ok = ((K * f > 40) & (K * f < 900)).ravel()
    M = np.concatenate([W, T, np.ones((len(W), 1))], 1)[ok]; R = np.zeros((12 + n, M.shape[1])); R[:12, :14] = 1.8 * np.diff(np.eye(14), 2, axis=0); R[12:, 14:14 + n] = .3 * np.eye(n); Q, _ = np.linalg.qr(np.concatenate([M, R])); left = {}
    for angle in range(180, 361, 5):
        for r in .6, .8, 1:
            z = np.concatenate([(A - 20 * np.log10(abs(1 + r * np.exp(-1j * np.pi * K * angle / 360)) + .1)).ravel()[ok], np.zeros(12 + n)]); left[angle] = min(left.get(angle, 99), float(np.std((z - Q @ (Q.T @ z))[:ok.sum()])))
    best = min(left, key=left.get); print(f"{label}: {f.min() * 120:.0f} to {f.max() * 120:.0f} rpm, best {best} / {720 - best} degrees (theory {theory} / {720 - theory}); left over in dB: best {left[best]:.1f}", *(f'{a}: {left[a]:.1f}' for a in (180, 270, 300, 315, 360)))
