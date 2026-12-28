"""The arithmetic behind build.py: reading, filters, finding the engine cycle, straightening it, loops."""
import subprocess
import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, sosfiltfilt
SR = 44100

def load(path, a=0.0, b=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)[int(a * SR):None if b is None else int(b * SR)]
    return x - x.mean()

def low(x, hz, order=2): return sosfiltfilt(butter(order, hz, fs=SR, output='sos'), x)
def high(x, hz, order=2): return sosfiltfilt(butter(order, hz, 'high', fs=SR, output='sos'), x)

def loudness(x, loop=False):
    """LUFS after ITU-R BS.1770 (one channel). A short loop is repeated, so that the gate has enough to measure."""
    if loop or len(x) < SR: x = np.tile(x, int(np.ceil(3 * SR / len(x)))) if loop else np.pad(x, (0, SR // 2))
    # the two filters of the standard, computed for 44.1 kHz
    def shelf(f0, g, q):
        k = np.tan(np.pi * f0 / SR); vh = 10 ** (g / 20); vb = vh ** 0.4996667741545416; d = 1 + k / q + k * k
        return [(vh + vb * k / q + k * k) / d, 2 * (k * k - vh) / d, (vh - vb * k / q + k * k) / d], [1, 2 * (k * k - 1) / d, (1 - k / q + k * k) / d]
    b, a = shelf(1681.974450955533, 3.999843853973347, 0.7071752369554196); y = lfilter(b, a, x)
    k = np.tan(np.pi * 38.13547087602444 / SR); q = 0.5003270373238773; d = 1 + k / q + k * k
    y = lfilter([1, -2, 1], [1, 2 * (k * k - 1) / d, (1 - k / q + k * k) / d], y)
    n = int(.4 * SR); h = n // 4; c = np.concatenate([[0], np.cumsum(y * y)]); p = np.array([(c[i + n] - c[i]) / n for i in range(0, len(y) - n + 1, h)])
    l = -0.691 + 10 * np.log10(p + 1e-12); keep = l > -70
    if not keep.any(): return -70.0
    gate = -0.691 + 10 * np.log10(p[keep].mean()) - 10; keep &= l > gate; return -0.691 + 10 * np.log10(p[keep].mean())

def find_cycle(x, t0, anchors, tol=.1, win=.35, hop=.04, band=(35, 650)):
    """Frequency of the full engine cycle (two crank turns) over time, near the rough (time, rpm) anchors.
    Score of a frequency f: level on its harmonics k*f less the level half way between. Half the true value has empty lines, twice the value has lines
    between its own, so only the full cycle wins. Then the smoothest good path through the scores."""
    n = int(win * SR); N = 1 << 18; w = np.hanning(n); df = SR / N; xp = np.pad(x, n // 2); T = np.arange(0, len(x) / SR, hop); at, rpm = zip(*anchors)
    G = np.exp(np.arange(-tol, tol + 1e-9, .0025)); S = np.zeros((len(T), len(G)))
    for i, t in enumerate(T):
        s = xp[int(t * SR):int(t * SR) + n]; s = np.pad(s, (0, n - len(s)))
        L = np.log(np.abs(np.fft.rfft(s * w, N)[:int(800 / df)]) + 1e-9); L -= uniform_filter1d(L, int(60 / df), mode='nearest')
        f0 = np.interp(t + t0, at, rpm) / 120
        for j, g in enumerate(G):
            f = f0 * g; k = np.arange(np.ceil(band[0] / f), np.floor(band[1] / f))[:30]
            S[i, j] = (L[(k * f / df).round().astype(int)] - L[((k + .5) * f / df).round().astype(int)]).mean()
    J = np.arange(len(G)); P = -np.abs(J[:, None] - J[None]) * .05; C = S[0].copy(); back = []
    for i in range(1, len(T)): M = C[:, None] + P; back.append(M.argmax(0)); C = M.max(0) + S[i]
    j = C.argmax(); p = [j]
    for b in back[::-1]: j = b[j]; p.append(j)
    return T, uniform_filter1d(np.interp(T + t0, at, rpm) / 120 * G[p[::-1]], 5, mode='nearest')

def warp(x, phase, P):
    """Resample so that the phase (counted in cycles) runs evenly, P samples for each cycle (windowed sinc)."""
    n = int((phase[-1] - phase[0]) * P); at = np.interp(phase[0] + np.arange(n) / P, phase, np.arange(len(x))); i = np.floor(at).astype(int); fr = at - i
    H = 12; xp = np.pad(x, H + 1); c = min(1, 1 / np.diff(at).max()); y = np.zeros(n)
    for k in range(-H + 1, H + 1): d = k - fr; y += xp[i + k + H + 1] * np.sinc(d * c) * c * np.cos(np.pi * d / (2 * H)) ** 2
    return y

def straighten(x, t0, anchors, rpm, tol=.1, passes=4):
    """Constant revs. First by the tracked cycle, then each cycle is laid on the mean of its neighbours. Returns sound, samples per cycle, rpm it had."""
    T, f = find_cycle(x, t0, anchors, tol); phase = np.concatenate([[0], np.cumsum(np.interp(np.arange(len(x) - 1) / SR, T, f)) / SR]); P = round(SR * 120 / rpm)
    sos = butter(3, [45, 900], 'band', fs=SR, output='sos')
    for it in range(passes):
        y = sosfiltfilt(sos, warp(x, phase, P)); n = len(y) // P; C = y[:n * P].reshape(n, P); L = int(P * (.12 if it == 0 else .05)); lag = np.zeros(n)
        for i in range(n):
            m = C[[j for j in range(i - 5, i + 6) if 0 <= j < n and j != i]].mean(0); lag[i] = -L + 2 * np.argmax([np.dot(np.roll(C[i], -l), m) for l in range(-L, L + 1, 2)])
        lag = np.convolve(np.pad(lag, 2, mode='edge'), np.ones(5) / 5, 'valid') / P
        phase = np.maximum.accumulate(phase - np.interp(phase, np.arange(n) + .5, lag))
    return warp(x, phase, P), P, (f.min() * 120, f.max() * 120)

def engine_band(x): return sosfiltfilt(butter(3, [45, 900], 'band', fs=SR, output='sos'), x)
def likeness(x, lag, done=False):
    """Autocorrelation of the engine band at one lag, -1..1. done: x is already filtered."""
    y = x if done else engine_band(x); d = int(round(lag)); return float(np.dot(y[d:], y[:-d]) / np.sqrt((y[d:] ** 2).sum() * (y[:-d] ** 2).sum()))

def flatten(x, seconds):
    """Even out slow changes of level."""
    n = 64; m = len(x) // n; p = (x[:m * n] ** 2).reshape(m, n).mean(1); e = np.sqrt(gaussian_filter1d(p, seconds * SR / n, mode='nearest') + 1e-12)
    e = np.interp(np.arange(len(x)), (np.arange(m) + .5) * n, e); return x * e.mean() / e

def even(x, seconds):
    """Even out level and tone colour: a passing bike is dull far away and bright close by. Four bands, each flattened by itself; before that they add up to exactly the sound."""
    parts = []; rest = x
    for hz in 4000, 1500, 400: l = low(rest, hz); parts.append(rest - l); rest = l
    return sum(flatten(p, seconds) for p in [*parts, rest])

def close_loop(x, n, fade):
    """n samples that repeat without a seam: the sound after the end melts into the start. The curve allows for how alike the two are, so the level stays."""
    a, b = x[:fade], x[n:n + fade]; r = np.clip(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b)), 0, 1); t = np.linspace(0, np.pi / 2, fade); u, v = np.sin(t), np.cos(t)
    y = x[:n].copy(); y[:fade] = (a * u + b * v) / np.sqrt(1 + 2 * r * u * v); return y

def lengthen(x, P, cycles, part=9, fade=3):
    """A short straightened stretch, played on in pieces of a few whole cycles in changing order: the ear does not catch a one-second pattern. Returns one closed loop."""
    n = len(x) // P; rng = np.random.default_rng(5); out = None; last = -99; spots = np.arange(0, n - part - fade + 1)
    def melt(a, b):
        r = np.clip(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b)), 0, 1); t = np.linspace(0, np.pi / 2, len(a)); u, v = np.cos(t), np.sin(t); return (a * u + b * v) / np.sqrt(1 + 2 * r * u * v)
    f = fade * P; first = None
    while out is None or len(out) < (cycles + fade) * P:
        far = [s for s in spots if abs(s - last) >= max(2, len(spots) // 4)]; s = last = int(rng.choice(far)); g = x[s * P:(s + part + fade) * P]
        out = g.copy() if out is None else np.concatenate([out[:-f], melt(out[-f:], g[:f]), g[f:]])
    n = len(out) - f; y = out[:n].copy(); y[:f] = melt(out[n:], out[:f]); return y

BANDS = 40 * 2 ** (np.arange(0, 25) / 3)
def tone(x):
    """Level in dB for each third of an octave from 40 Hz to 10 kHz; x is a loop."""
    p = np.abs(np.fft.rfft(np.tile(x, max(1, int(2 * SR / len(x)))))) ** 2; f = np.fft.rfftfreq(max(1, int(2 * SR / len(x))) * len(x), 1 / SR)
    return np.array([10 * np.log10(p[(f > c / 2 ** .33) & (f <= c * 2 ** .33)].mean() + 1e-12) for c in BANDS])
def shape(x, gain_db):
    """Give a loop another tone colour (it stays a loop: the filter works round the circle)."""
    f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x) * 10 ** (np.interp(np.log(np.maximum(f, 1)), np.log(BANDS), gain_db) / 20), len(x))

def fades(x, a, b):
    x = x.copy(); n = max(2, int(a * SR)); m = max(2, int(b * SR)); x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2; x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2; return x
def speed(x, k):
    """k < 1: slower and lower."""
    at = np.arange(int((len(x) - 1) / k)) * k; return np.interp(at, np.arange(len(x)), low(x, SR / 2 / k * .9, 6) if k > 1 else x)
def soften(x, top):
    """Round peaks above 70 % of top, so that nothing clips."""
    k = .7 * top; p = np.abs(x); o = p > k; y = x.copy(); y[o] = np.sign(x[o]) * (k + (top - k) * np.tanh((p[o] - k) / (top - k))); return y
