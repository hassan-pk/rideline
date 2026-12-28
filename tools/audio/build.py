"""Cuts, straightens, closes and packs the recordings.

    python3 -I tools/audio/build.py <folder with the downloads> <folder for wav files to measure>      (numpy, scipy, ffmpeg)

Writes public/audio/*.mp3 and src/audio/table.ts. The recordings and their licences: docs/ASSET_MANIFEST.md.
A loop file holds the loop and a little more of the same on both sides: whatever silence an mp3 decoder adds, the stretch between the two marks in table.ts repeats without a click.
"""
import json, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from dsp import *
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / 'public' / 'audio'; SRC, WAV = map(pathlib.Path, sys.argv[1:3]); WAV.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob('*.mp3'): old.unlink()
PAD = .12; table = {}; notes = {}
cut = lambda name, a, b: load(SRC / f'{name}.wav', a, b)

# ---- engine: file name, recording, from, to, rough revs (time, rpm), revs of the loop, cycles for the cross-fade, how much of the neighbouring cycles is mixed in against wind and tape noise
ENGINE = [
    ('engine_1000', '420464', 9.6, 14.45, [(9.6, 960), (14.4, 960)], 1000, 5, 0),
    ('engine_1450', 'onboard', 111.6, 115.9, [(111, 1530), (116, 1480)], 1450, 8, .35),
    ('engine_2150', 'onboard', 105.2, 108.4, [(104.5, 1950), (107, 2250), (110.4, 1920)], 2150, 10, .3),
    ('engine_3200', 'ride', 11.6, 13.5, [(11.5, 3250), (13, 3650), (13.5, 3640)], 3200, 12, 0),
    ('engine_4300', 'ride', 34.5, 35.9, [(34.5, 3950), (35.9, 4680)], 4300, 12, 0),
    ('engine_5300', 'ride', 36.2, 37.55, [(36.2, 4800), (37.6, 5350)], 5300, 14, 0),
    ('engine_off_2150', '420464', 18.55, 20.0, [(18.5, 2950), (20, 2300)], 2150, 7, 0),
    ('engine_off_3200', '420464', 5.55, 6.3, [(5.6, 3780), (7, 2100)], 3200, 5, 0),
    ('engine_off_4700', 'ride', 37.7, 38.6, [(37.7, 5000), (38.6, 4300)], 4700, 10, .3),
]
loops = {}
for name, src, a, b, an, rpm, fade, mix in ENGINE:
    y, P, had = straighten(high(cut(src, a, b), 30), a, an, rpm); y = flatten(y, 6 * P / SR); n = len(y) // P
    if mix: z = y.copy(); z[P:-P] = (1 - mix) * y[P:-P] + mix * (y[2 * P:] + y[:-2 * P]) / 2; y = z[P:-P]; n -= 2
    # long enough: one stretch closed to a ring; short pulls through the revs: pieces of whole cycles in changing order
    if n * P > 2.5 * SR: z = close_loop(y, (n - fade) * P, fade * P)
    else: z = lengthen(y, P, int(2.6 * SR / P), 9 if n > 18 else 6)
    loops[name] = [z, P, rpm]
    notes[name] = dict(had=[round(h) for h in had], cycles=len(z) // P, real=n, half=likeness(loops[name][0], P / 2), full=likeness(loops[name][0], P), third=likeness(loops[name][0], P / 3), oneandhalf=likeness(loops[name][0], 1.5 * P))
# one bike out of three recordings: each loop goes most of the way to the mean tone colour of its group
for group in ('engine_0', 'engine_1', 'engine_2', 'engine_3', 'engine_4', 'engine_5'), ('engine_off',):
    names = [n for n in loops if n.startswith(group) and ('off' in n) == ('off' in group[0])]
    for n in names: x = loops[n][0]; loops[n][0] = x * 10 ** ((-22 - loudness(x, True)) / 20)
    t = {n: uniform_filter1d(tone(loops[n][0]), 3, mode='nearest') for n in names}; mean = np.mean(list(t.values()), 0)
    for n in names: loops[n][0] = shape(loops[n][0], np.clip(.65 * (mean - t[n]), -9, 12))

def write(name, x, rate, **row):
    f = WAV / f'{name}.wav'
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

for n, (x, P, rpm) in loops.items(): write_loop(n, x, 128, rpm=round(SR * 120 / P, 1))

def even_loop(x, fade, smooth): x = flatten(x, smooth); f = int(fade * SR); return close_loop(x, len(x) - f, f)
write_loop('tyre_asphalt', even_loop(high(cut('inside', 34, 44), 90), 1.5, .6), 80)
write_loop('tyre_gravel', even_loop(high(cut('97605', 18.5, 28.5), 160), 1.5, .5), 96)
write_loop('tyre_wet', even_loop(high(cut('396489', 1.5, 13.5), 700), 2, .5), 80)
write_loop('tyre_skid', even_loop(high(cut('skids', 11.6, 15.0), 250), .6, .25), 96)
write_loop('slide_road', even_loop(high(cut('belly', 3.1, 6.15), 80), .6, .3), 96)
write_loop('wind_speed', even_loop(high(cut('prairie', 7, 21), 45), 2.5, .8), 80)
write_loop('amb_stream', even_loop(high(cut('stream', 1, 29), 80), 3, 2), 80)
# mountain: a calm stretch of prairie wind, and over it the few birds of two other recordings (only their band, so their own wind does not come along)
bed = flatten(high(cut('prairie', 36, 70), 60), 4); bed = bed * 10 ** ((-26 - loudness(bed)) / 20)
for at, clip, a, b, hz, peak in ((3, '244296', .8, 3.0, 3200, .035), (11.5, '135447', 5.8, 9.9, 2800, .03), (21, '244296', 6.2, 7.3, 3000, .03), (25.5, '244296', 10.8, 12.6, 3200, .02)):
    v = fades(high(cut(clip, a, b), hz, 4), .15, .3); v *= peak / np.abs(v).max(); i = int(at * SR); bed[i:i + len(v)] += v
write_loop('amb_mountain', close_loop(bed, len(bed) - 3 * SR, 3 * SR), 80, -26)

write_shot('engine_start', fades(high(cut('onboard', 2.12, 4.9), 35), .01, .9), lufs=-18)
write_shot('engine_stop', fades(speed(high(cut('202809', 12.62, 13.85), 35), .78), .02, .2), lufs=-18)
bang = high(cut('385935', .203, .46), 50); write_shot('pop_1', fades(speed(bang, .8), .001, .1)); write_shot('pop_2', fades(speed(low(bang, 3500), .62), .001, .12))
two = np.zeros(int(.6 * SR)); q = speed(bang, .72); two[:len(q)] += .7 * q; r = speed(low(bang, 5000), .9); two[int(.13 * SR):int(.13 * SR) + len(r)] += r; write_shot('pop_3', fades(two, .001, .1))
write_shot('gear_clunk', fades(speed(cut('lever', 5.42, 5.72), .8), .002, .1)); write_shot('chassis_clunk', fades(speed(cut('arrive', 15.43, 15.62), .8), .002, .08))
write_shot('crash_1', fades(cut('foley', .04, 2.0), .002, .4), lufs=-14); write_shot('crash_3', fades(speed(cut('hood', 7.7, 8.7), .85), .002, .3), lufs=-14)
f = cut('fender', 1.15, 2.26); h = speed(cut('hood', 4.75, 5.4), .8); m = np.zeros(max(len(f), len(h))); m[:len(f)] += f; m[:len(h)] += .7 * h; write_shot('crash_2', fades(m, .002, .2), lufs=-14)
write_shot('click_1', fades(low(cut('414763', .155, .24), 7000), .001, .04), 64, -26); write_shot('click_2', fades(high(cut('406618', .183, .26), 150), .001, .04), 64, -26)

rows = ''.join(f"  {k}: {{ {', '.join(f'{a}: {json.dumps(b)}' for a, b in v.items())} }},\n" if v else f'  {k}: {{}},\n' for k, v in sorted(table.items()))
(ROOT / 'src' / 'audio' / 'table.ts').write_text('// Written by tools/audio/build.py. loop: where the repeating stretch lies in the file, in seconds; rpm: the revs it was cut at.\nexport interface Clip { loop?: [number, number]; rpm?: number }\nexport const CLIPS = {\n' + rows + '} satisfies Record<string, Clip>;\nexport type ClipName = keyof typeof CLIPS;\n')
(WAV / 'notes.json').write_text(json.dumps(notes, indent=1))
for k, v in notes.items(): print(k, v['had'], v['cycles'], 'cycles from', v['real'], '| likeness at 1/3 1/2 1 3/2 cycle', *(f"{v[q]:.2f}" for q in ('third', 'half', 'full', 'oneandhalf')))
print(sum(f.stat().st_size for f in OUT.glob('*.mp3')) / 1e6, 'MB')
