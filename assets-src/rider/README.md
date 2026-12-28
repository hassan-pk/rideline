# The rider

Everything is made by script, no downloaded models or textures.

```
python3 -m venv .venv && .venv/bin/pip install -r assets-src/rider/requirements.txt   # Python 3.13
.venv/bin/python assets-src/rider/build.py            # both files, about 3 minutes (--draft: 1 minute, rough textures)
node assets-src/rider/check.mjs                       # the contract: bones, axes, budgets
node assets-src/rider/render.mjs <folder> [final|name,name] [--lod]   # pictures in three.js, needs Playwright
```

- `sdf.py` soft volumes and even quad meshes, `body.py` shapes, panels, relief and colours, `cloth.py` the folds, `rig.py` bones and weights, `bake.py` textures.
- `pose.mjs` test poses with two-bone IK. It gives every limb a hinge axis, so the twist is defined; worth copying into the game.

## For the game
- Materials: `jacket` (its colour factor tints a pale cloth, change `material.color`), `textile`, `trim`, `leather`, `helmet`, `visor`.
- First person: hide the meshes with the materials `helmet` and `visor`.
- Height with boots and helmet 1.80 m. Hip centre 0.97, eyes about (0, 1.66, 0.09) in the T-pose.
- The grip runs through (+-0.800, 1.3845, -0.012) in the T-pose, along Z, for a grip of 34 mm; the ball of the foot is the origin of `toe`.
- Local X is the hinge of elbows, knees and fingers; Y runs along the bone. In the T-pose the elbow bends towards +Z, the knee towards -Z.
- Turn `shoulder` about 8 degrees forward when the arms reach for the bars.
