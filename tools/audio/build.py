"""Cuts, straightens, closes and packs the recordings.

    python3 -I tools/audio/build.py <folder with the downloads> <folder for wav files to measure>      (numpy, scipy, ffmpeg)

Writes public/audio/*.mp3 and src/audio/table.ts. The recordings and their licences: docs/ASSET_MANIFEST.md.
A loop file holds the loop and a little more of the same on both sides: whatever silence an mp3 decoder adds, the stretch between the two marks in table.ts repeats without a click.
"""
import json, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from dsp import *
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / 'public' / 'audio'; SRC, WAV = map(pathlib.Path, sys.argv[1:3]); WAV.mkdir(parents=True, exist_ok=True)
for old in OUT.rglob('*.mp3'): old.unlink()
PAD = .12; table = {}; notes = {}
cut = lambda name, a, b: load(SRC / f'{name}.wav', a, b)

# ---- one sound set for each bike. An engine loop: name, recording, from, to, rough revs (time, rpm), revs of the loop, cycles for the cross-fade, share of the neighbouring cycles mixed in against wind and tape noise.
# pull: the engine works; coast: closed throttle. Both rows go from low to high revs; a coast row may begin with loops of the pull row.
SETS = {
    # 90 degree V-twin, bangs 270 and 450 crank degrees apart
    'cruiser': dict(idle=1000, redline=7600, tone=1.15, pull=[
        ('pull_1100', '338121', .02, 1.42, [(0, 1140), (1.4, 1140)], 1100, 1, 0),
        ('pull_1700', '412436', 2.0, 9.0, [(0, 1895), (13, 1893)], 1700, 12, .4),
        ('pull_2300', '412437', 5.6, 11.2, [(5.6, 2250), (11.2, 2130)], 2300, 12, 0),
        ('pull_3300', '412432', 8.0, 9.75, [(8, 2950), (9.7, 3750)], 3300, 10, 0),
        ('pull_4400', '412432', 9.6, 11.4, [(9.6, 3700), (11.4, 4750)], 4400, 10, 0),
        ('pull_5700', '412431', 6.25, 7.45, [(6.25, 5400), (7.4, 5850)], 5700, 12, 0),
        ('pull_7000', '412431', 4.2, 5.5, [(4.2, 6300), (5.5, 7470)], 7000, 14, 0),
    ], coast=['pull_1100', 'pull_1700',
        ('coast_2300', '412437', .1, 2.4, [(.1, 2600), (2.4, 2230)], 2300, 8, .4),
        ('coast_3100', '412432', 2.0, 4.65, [(2, 3530), (4.6, 2870)], 3100, 10, 0),
        ('coast_3900', '412432', .2, 2.0, [(.2, 4150), (2, 3570)], 3900, 10, 0),
        ('coast_5600', '412431', 5.58, 6.1, [(5.6, 7000), (6.1, 4690)], 5600, 4, 0),
    ]),
    # 45 degree V-twin, 315 and 405 degrees. Also what is heard when the set of a bike cannot be loaded.
    'chopper': dict(idle=900, redline=5500, tone=1, pull=[
        ('pull_1000', '420464', 9.6, 14.45, [(9.6, 960), (14.4, 960)], 1000, 5, 0),
        ('pull_1450', 'onboard', 111.6, 115.9, [(111, 1530), (116, 1480)], 1450, 8, .35),
        ('pull_2150', 'onboard', 105.2, 108.4, [(104.5, 1950), (107, 2250), (110.4, 1920)], 2150, 10, .3),
        ('pull_3200', 'ride', 11.6, 13.5, [(11.5, 3250), (13, 3650), (13.5, 3640)], 3200, 12, 0),
        ('pull_4300', 'ride', 34.5, 35.9, [(34.5, 3950), (35.9, 4680)], 4300, 12, 0),
        ('pull_5300', 'ride', 36.2, 37.55, [(36.2, 4800), (37.6, 5350)], 5300, 14, 0),
    ], coast=['pull_1000', 'pull_1450',
        ('coast_2150', '420464', 18.55, 20.0, [(18.5, 2950), (20, 2300)], 2150, 7, 0),
        ('coast_3200', '420464', 5.55, 6.3, [(5.6, 3780), (7, 2100)], 3200, 5, 0),
        ('coast_4700', 'ride', 37.7, 38.6, [(37.7, 5000), (38.6, 4300)], 4700, 10, .3),
    ]),
}
def engine_loop(where, name, src, a, b, an, rpm, fade, mix):
    y, P, had = straighten(high(cut(src, a, b), 30), a, an, rpm); y = even(y, 6 * P / SR); n = len(y) // P
    if mix: z = y.copy(); z[P:-P] = (1 - mix) * y[P:-P] + mix * (y[2 * P:] + y[:-2 * P]) / 2; y = z[P:-P]; n -= 2
    # long enough: one stretch closed to a ring; short pulls through the revs: pieces of whole cycles in changing order
    if n * P > 2.5 * SR: z = close_loop(y, (n - fade) * P, fade * P)
    else: z = lengthen(y, P, int((2.6 if n > 13 else 3.5) * SR / P), 9 if n > 18 else 6, min(3, fade))
    notes[f'{where}/{name}'] = dict(had=[round(h) for h in had], cycles=len(z) // P, real=n, half=likeness(z, P / 2), full=likeness(z, P), third=likeness(z, P / 3), oneandhalf=likeness(z, 1.5 * P))
    return z, P
def engine(where, spec):
    """One bike out of several recordings: each loop goes most of the way to the mean tone colour of its row."""
    for row in 'pull', 'coast':
        made = {r[0]: engine_loop(where, *r) for r in spec[row] if not isinstance(r, str)}
        for n, (x, P) in made.items(): made[n] = (x * 10 ** ((-22 - loudness(x, True)) / 20), P)
        t = {n: uniform_filter1d(tone(x), 3, mode='nearest') for n, (x, P) in made.items()}; mean = np.mean(list(t.values()), 0)
        for n, (x, P) in made.items(): write_loop(f'{where}/{n}', shape(x, np.clip(.65 * (mean - t[n]), -9, 12)), 128, rpm=round(SR * 120 / P, 1))

def write(name, x, rate, **row):
    f = WAV / f'{name}.wav'
    for d in f.parent, (OUT / name).parent: d.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', str(f)], input=x.astype(np.float32).tobytes(), check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-map_metadata', '-1', '-id3v2_version', '0', '-codec:a', 'libmp3lame', '-b:a', f'{rate}k', '-compression_level', '0', str(OUT / f'{name}.mp3')], check=True)
    table[name] = row
def write_loop(name, x, rate, lufs=-22, **row):
    for _ in range(3): x = soften(x * 10 ** ((lufs - loudness(x, True)) / 20), .85)
    p = int(PAD * SR); y = np.take(x, np.arange(-p, len(x) + p), mode='wrap'); write(name, y, rate, loop=[PAD, round(PAD + len(x) / SR, 6)], **row)
def write_shot(name, x, rate=96, lufs=-16):
    """lufs: the loudest 0.4 s"""
    for _ in range(4): x = soften(x * 10 ** ((lufs - loudest(x)) / 20), .85)
    write(name, x, rate)
def loudest(x, s=.1): y = np.pad(x, SR // 4); return max(loudness(y[i:i + int(.4 * SR)]) for i in range(0, max(1, min(len(y), 2 * SR) - int(.4 * SR)), int(s * SR)))

for where, spec in SETS.items(): engine(where, spec)

def even_loop(x, fade, smooth): x = flatten(x, smooth); f = int(fade * SR); return close_loop(x, len(x) - f, f)
write_loop('shared/tyre_asphalt', even_loop(high(cut('inside', 34, 44), 90), 1.5, .6), 80)
write_loop('shared/tyre_gravel', even_loop(high(cut('97605', 18.5, 28.5), 160), 1.5, .5), 96)
write_loop('shared/tyre_wet', even_loop(high(cut('396489', 1.5, 13.5), 700), 2, .5), 80)
write_loop('shared/tyre_skid', even_loop(high(cut('skids', 11.6, 15.0), 250), .6, .25), 96)
write_loop('shared/slide_road', even_loop(high(cut('belly', 3.1, 6.15), 80), .6, .3), 96)
write_loop('shared/wind_speed', even_loop(high(cut('prairie', 7, 21), 45), 2.5, .8), 80)
write_loop('shared/amb_stream', even_loop(high(cut('stream', 1, 29), 80), 3, 2), 80)
# mountain: a calm stretch of prairie wind, and over it the few birds of two other recordings (only their band, so their own wind does not come along)
bed = flatten(high(cut('prairie', 36, 70), 60), 4); bed = bed * 10 ** ((-26 - loudness(bed)) / 20)
for at, clip, a, b, hz, peak in ((3, '244296', .8, 3.0, 3200, .035), (11.5, '135447', 5.8, 9.9, 2800, .03), (21, '244296', 6.2, 7.3, 3000, .03), (25.5, '244296', 10.8, 12.6, 3200, .02)):
    v = fades(high(cut(clip, a, b), hz, 4), .15, .3); v *= peak / np.abs(v).max(); i = int(at * SR); bed[i:i + len(v)] += v
write_loop('shared/amb_mountain', close_loop(bed, len(bed) - 3 * SR, 3 * SR), 80, -26)

write_shot('chopper/start', fades(high(cut('onboard', 2.12, 4.9), 35), .01, .9), lufs=-18)
write_shot('chopper/stop', fades(speed(high(cut('202809', 12.62, 13.85), 35), .78), .02, .2), lufs=-18)
# the cruiser: an electric starter turns the engine over; from the first bang on it is the V-twin itself, blipped once
crank = high(cut('119774', .52, 1.5), 60); crank *= .5 / np.abs(crank).max(); fire = high(cut('338121', 1.44, 2.62), 30); fire *= .8 / np.abs(fire).max(); i = int(.93 * SR); m = np.zeros(i + len(fire)); m[:len(crank)] += fades(crank, .005, .12); m[i:] += fades(fire, .02, .45)
write_shot('cruiser/start', m, lufs=-18); write_shot('cruiser/stop', fades(high(cut('338125', 4.55, 5.62), 30), .03, .15), lufs=-18)
write_shot('cruiser/gear', fades(cut('lever', 5.42, 5.7), .002, .1), lufs=-17)
bang = high(cut('385935', .203, .46), 50); write_shot('shared/pop_1', fades(speed(bang, .8), .001, .1)); write_shot('shared/pop_2', fades(speed(low(bang, 3500), .62), .001, .12))
two = np.zeros(int(.6 * SR)); q = speed(bang, .72); two[:len(q)] += .7 * q; r = speed(low(bang, 5000), .9); two[int(.13 * SR):int(.13 * SR) + len(r)] += r; write_shot('shared/pop_3', fades(two, .001, .1))
write_shot('chopper/gear', fades(speed(cut('lever', 5.42, 5.72), .8), .002, .1)); write_shot('shared/chassis_clunk', fades(speed(cut('arrive', 15.43, 15.62), .8), .002, .08))
write_shot('shared/crash_1', fades(cut('foley', .04, 2.0), .002, .4), lufs=-14); write_shot('shared/crash_3', fades(speed(cut('hood', 7.7, 8.7), .85), .002, .3), lufs=-14)
f = cut('fender', 1.15, 2.26); h = speed(cut('hood', 4.75, 5.4), .8); m = np.zeros(max(len(f), len(h))); m[:len(f)] += f; m[:len(h)] += .7 * h; write_shot('shared/crash_2', fades(m, .002, .2), lufs=-14)
write_shot('shared/click_1', fades(low(cut('414763', .155, .24), 7000), .001, .04), 64, -26); write_shot('shared/click_2', fades(high(cut('406618', .183, .26), 150), .001, .04), 64, -26)

row = lambda k, v: f"{k}: {{ {', '.join(f'{a}: {json.dumps(b)}' for a, b in v.items())} }}" if v else f'{k}: {{}}'
part = lambda w: {k.split('/')[1]: v for k, v in sorted(table.items()) if k.startswith(w + '/')}
text = """// Written by tools/audio/build.py. loop: where the repeating stretch lies in the file, in seconds; rpm: the revs it was cut at.
export interface Clip { loop?: [number, number]; rpm?: number }
/** The voice of one bike. pull and coast name its engine loops from low to high revs, for a working engine and for a closed throttle. */
export interface SoundSet { idle: number; redline: number; tone: number; pull: readonly string[]; coast: readonly string[]; clips: Record<string, Clip> }
export const SHARED: Record<string, Clip> = {
"""
text += ''.join(f'  {row(k, v)},\n' for k, v in part('shared').items()) + '};\nexport const SETS = {\n'
for w, spec in SETS.items():
    names = {r: [x if isinstance(x, str) else x[0] for x in spec[r]] for r in ('pull', 'coast')}
    text += f"  {w}: {{\n    idle: {spec['idle']}, redline: {spec['redline']}, tone: {spec['tone']},\n    pull: {json.dumps(names['pull'])},\n    coast: {json.dumps(names['coast'])},\n    clips: {{\n" + ''.join(f'      {row(k, v)},\n' for k, v in part(w).items()) + '    },\n  },\n'
(ROOT / 'src' / 'audio' / 'table.ts').write_text(text + '} satisfies Record<string, SoundSet>;\nexport type SetName = keyof typeof SETS;\n')
(WAV / 'notes.json').write_text(json.dumps(notes, indent=1))
for k, v in notes.items(): print(k, v['had'], v['cycles'], 'cycles from', v['real'], '| likeness at 1/3 1/2 1 3/2 cycle', *(f"{v[q]:.2f}" for q in ('third', 'half', 'full', 'oneandhalf')))
for w in ('shared', *SETS): print(w, sum(f.stat().st_size for f in (OUT / w).glob('*.mp3')) / 1e6, 'MB')
