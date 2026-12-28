"""Measures the finished mp3 files as a player hears them and draws them.    python3 -I tools/audio/measure.py <folder for the pictures>      (numpy, scipy, matplotlib, ffmpeg)"""
import json, pathlib, re, sys
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from dsp import *
from scipy.signal import spectrogram
ROOT = pathlib.Path(__file__).resolve().parents[2]; out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rows = []; where = 'shared'
for line in (ROOT / 'src/audio/table.ts').read_text().splitlines():
    if m := re.match(r'  (\w+): \{$', line): where = m[1]
    if m := re.match(r' +(\w+): \{(.*)\},$', line): rows.append((f'{where}/{m[1]}', m[2]))
sets = sorted({n.split('/')[0] for n, _ in rows} - {'shared'})
def spectrum(x): return np.array([10 * np.log10((np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2)[(f := np.fft.rfftfreq(len(x), 1 / SR)) >= 0][(f > c / 1.41) & (f <= c * 1.41)].mean() + 1e-12) for c in 80 * 2 ** np.arange(0, 7)])
print(f"{'file':21}{'s':>6}{'kB':>5}{'LUFS':>7}{'peak':>6}{'clip':>5} | loop: {'jump':>5}{'colour':>13} | {'rpm':>5}{'found':>7} full half | floor dB")
figs = []
for name, r in rows:
    f = ROOT / f'public/audio/{name}.mp3'; x = load(f); L = re.search(r'loop: \[([\d.]+), ([\d.]+)\]', r); R = re.search(r'rpm: ([\d.]+)', r); s = f'{name:21}'
    if L:
        a, b = (int(round(float(v) * SR)) for v in L.groups()); y = x[a:b]; two = np.concatenate([y, y]); n = len(y); d = np.abs(np.diff(two)); jump = d[n - 1] / np.percentile(d, 99)
        # tone colour 0.1 s before the seam against 0.1 s after it, next to the same thing at 40 other places
        w = int(.1 * SR); diff = lambda i: np.abs(spectrum(two[i - w:i]) - spectrum(two[i:i + w])).mean(); other = [diff(i) for i in np.linspace(w, n - w, 40).astype(int)]
        s += f'{n / SR:6.2f}{f.stat().st_size / 1e3:5.0f}{loudness(y, True):7.1f}{np.abs(y).max():6.2f}{(np.abs(y) > .985).sum():5d} | {jump:11.2f}{diff(n):6.1f}/{np.mean(other):.1f}/{max(other):.1f}'; figs.append((name, two))
        if R:
            rpm = float(R[1]); P = SR * 120 / rpm; z = engine_band(np.tile(y, 3)[:6 * SR]); lags = np.arange(int(P * .8), int(P * 1.25)); c = [likeness(z, l, True) for l in lags]; i = int(np.argmax(c)); s += f' | {rpm:5.0f}{SR * 120 / lags[i]:7.0f} {c[i]:.2f} {likeness(z, P / 2, True):+.2f}'
            S = np.abs(np.fft.rfft(np.tile(y, 2)[:len(y)])) ** 2; q = len(y) / P; k = np.arange(2, int(3000 / (rpm / 120))); on = S[np.round(k * q).astype(int)].mean(); s += f' | {10 * np.log10(S[np.round((k + .5) * q).astype(int)].mean() / on):.0f}'
    else:
        e = np.array([np.sqrt((x[i:i + 441] ** 2).mean()) for i in range(0, len(x) - 441, 441)]); s += f'{len(x) / SR:6.2f}{f.stat().st_size / 1e3:5.0f}{loudness(x):7.1f}{np.abs(x).max():6.2f}{(np.abs(x) > .985).sum():5d} | end {20 * np.log10(e[-3:].mean() + 1e-6):.0f} dB'; figs.append((name, x))
    print(s)
loopy = lambda n: '/pull' in n or '/coast' in n
parts = [(w + tail, (lambda n, w=w: n.startswith(w) and loopy(n)), top) for w in sets for tail, top in (('', 1000), ('_wide', 12000))]
parts += [('loops', lambda n: n.startswith(('shared/tyre', 'shared/slide', 'shared/wind', 'shared/amb')), 12000), ('shots', lambda n: not loopy(n) and not n.startswith(('shared/tyre', 'shared/slide', 'shared/wind', 'shared/amb')), 12000)]
for part, sel, top in parts:
    g = [v for v in figs if sel(v[0])]; r = -(-len(g) // 3); fig, ax = plt.subplots(r, 3, figsize=(17, 3 * r), squeeze=False)
    for a, (n, x) in zip(ax.flat, g):
        N = 8192 if top < 2000 else 1024 if part != 'shots' else 512; F, T, S = spectrogram(np.pad(x, 256), SR, nperseg=N, noverlap=N * 7 // 8 if len(x) < 5 * SR else N // 2); k = F <= top; S = 10 * np.log10(S[k] + 1e-13); m = np.percentile(S, 99.8)
        a.pcolormesh(T, F[k], S, vmin=m - 70, vmax=m, cmap='magma', rasterized=True); a.set_title(f'{n} (loops: twice, seam in the middle)' if part != 'shots' else n, fontsize=8)
    plt.tight_layout(); plt.savefig(out / f'{part}.png', dpi=62); plt.close()
