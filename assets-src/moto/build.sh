#!/bin/sh
# ./build.sh bike (the chopper) or ./build.sh adventure: builds public/models/<name>.glb and <name>_lod.glb.
# Needs python3 (3.13) and `npm ci`. `--fast` leaves out the baked shading.
set -e
name=$1
shift
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
work=${BIKE_WORK:-$root/node_modules/.cache/bike}
out="$work/$name"
mkdir -p "$out" "$root/public/models"
if [ ! -x "$work/venv/bin/python" ]; then
  python3 -m venv "$work/venv"
  "$work/venv/bin/pip" install -q bpy pillow numpy
fi
py() { PYTHONDONTWRITEBYTECODE=1 "$work/venv/bin/python" "$here/build.py" "$here/../$name" "$out" "$@"; }
py --only=pictures
py --only=lod "$@" > "$out/lod.log" 2>&1 &
lod=$!
py --only=full "$@"
wait $lod || { cat "$out/lod.log"; exit 1; }
grep triangles "$out/lod.log"
cd "$root"
node "$here/finish.mjs" "$out/full.glb" "public/models/$name.glb"
node "$here/finish.mjs" "$out/lod.glb" "public/models/${name}_lod.glb"
ls -l public/models
node "$here/check.mjs" "$name"
