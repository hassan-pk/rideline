"""Downloads the recordings named in sources.json.   python3 -I tools/audio/fetch.py <folder>"""
import json, pathlib, subprocess, sys, urllib.parse
HERE = pathlib.Path(__file__).resolve().parent
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); src = json.loads((HERE / 'sources.json').read_text())
jobs = [(i, src['freesound']['url'].format(part=p, id=i)) for i, p in src['freesound']['clips'].items()]
jobs += [(n, src['archive']['url'].format(path=urllib.parse.quote(p))) for n, p in src['archive']['clips'].items()]
for name, url in jobs:
    f = out / f'{name}.wav'
    if not f.exists(): subprocess.run(['curl', '-sfL', '-m', '100', '-o', str(f), url], check=True)
    print(name, f.stat().st_size)
