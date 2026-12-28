# Contract between the parts (Milestone 1)

Everybody builds against this page. If something here cannot work, say so; do not quietly change it.

## Look
Realistic light, materials and proportions; clean, slightly simplified shapes ("a very good studio model", not a scan, not a toy). Original design:
no real brands, no logos, no copied fairings, no readable real-world names. No downloaded bike, rider or vehicle models. Textures may be made from CC0 sources
(Poly Haven, ambientCG) or painted by script; note every source in `docs/ASSET_MANIFEST.md` (name, author, licence, link, what was changed).

## Space
Metres. **Y up, +Z is forward, +X is the rider's left** (right-handed). glTF files need no extra rotation in three.js. In Blender (Z up) model with the bike facing **-Y**: the exporter then gives +Z forward.
Origin of the bike: on the ground, straight below the **rear axle**. The bike stands upright, suspension at rest (rider on it), steering straight.

## The bike: `public/models/bike.glb`
**Changed again on 28 December: the first motorcycle is a modern black POWER CRUISER** (what the owner calls a chopper; the red classic chopper made before stays as `public/models/chopper.glb` for later). Direction shown by the owner: the V-twin cruisers with a liquid-cooled look sold today, muscular and dark. Our own design: nothing copied line by line, no brand, no logo, no lettering.
Character: a block of metal between two fat wheels. Alloy wheels with ten or so machined spokes, fat round tyres, two big front discs, thick black fork, headlight with a bright ring in a small cowl with a short dark flyscreen, wide flat-ish handlebar with round mirrors, muscular wide tank with a brushed metal side panel, big radiator with sculpted side shrouds in front of the engine, polished V-twin cases with black finned barrels, massive swingarm, belt or chain with cover, low split saddle on a short tail with a brushed metal side plate, hugging rear fender carried by the swingarm, two short fat exhausts on the right.
Measures: rear axle (0, 0.33, 0), tyre 0.22 wide; front axle (0, 0.33, 1.62), tyre 0.14 wide; **rake 31 degrees**; seat height 0.74; handlebar width 0.88; overall length about 2.3; weight 230 kg.
Points that fit the rider: `seat` (0, 0.75, 0.30), `grip_l/r` (+-0.40, 1.05, 0.88), `peg_l/r` (+-0.25, 0.34, 0.80), `eye` (0, 1.56, 0.44).
An existing model from the internet may be the base **only if** its licence clearly allows commercial use and changes (CC0 or CC-BY; no "editorial", no "personal use", no ripped game models), it shows no brand or a famous make's protected design, and it is reworked substantially to our design (Playgama rule 4.3.3 refuses stock models used as they are). Otherwise build it. Write source, author and licence into the manifest.

Node tree (names exact, transforms applied, every pivot where it turns):

| Node | Parent | What |
|---|---|---|
| `bike` | - | root, at the origin |
| `frame` | bike | all sprung parts: engine, tank, seat, tail, screen, lights, exhaust |
| `steer` | frame | origin on the steering axis at the upper clamp; its **local Y axis is the steering axis** (tilted back by the rake); bars, mirrors, dash, upper fork, headlight if it turns with the bars |
| `fork_lower` | steer | slides along its local Y (same direction as the steering axis); sliders, front mudguard, calipers |
| `wheel_front` | fork_lower | origin at the axle; turns about local X |
| `swingarm` | frame | origin at the pivot; turns about local X |
| `wheel_rear` | swingarm | origin at the axle; turns about local X |
| `lever_clutch`, `lever_brake` | steer | origin at their pivots |
| `grip_l`, `grip_r` | steer | empties: centre of the palm, local X along the grip pointing outwards |
| `peg_l`, `peg_r` | frame | empties: ball of the boot on the peg |
| `seat` | frame | empty: where the hips' centre sits (on the seat surface) |
| `eye` | frame | empty: the rider's eyes, for the first-person camera |
| `light_front` | steer or frame | empty: where the headlight beam starts, local +Z along the beam |
| `exhaust_end` | frame | empty |

Separate meshes with their own materials (names exact) for what code changes: `paint` (body colour, may be recoloured), `glass`, `mirror`, `headlight`, `taillight`, `indicator_l`, `indicator_r`, `dash_screen` (a flat mesh, UV 0..1 upright; the game draws the speed there). Other materials as you like (`metal`, `black`, `rubber`, `chrome`, `disc`, `seat`), as few as possible.
Budget: at most 60,000 triangles, at most 12 materials, file under 3 MB with meshopt or without, textures 1024 at most. Also `public/models/bike_lod.glb`: the same node names for frame, steer, wheels, at most 6,000 triangles.

## The rider: `public/models/rider.glb`
A human in full gear, 1.76 m, sex not obvious: classic round full-face helmet without a peak, dark visor (no face visible), leather riding jacket, gloves, sturdy jeans or riding trousers, boots (see the change below). Colours that fit a warm mountain landscape; jacket main colour in a material named `jacket` so it can be changed.
One skinned mesh (several materials allowed), one skeleton, **bind pose = T-pose**, standing on the origin, facing +Z. Bones (names exact, Y along the bone, no scale):
`hips, spine, chest, neck, head, shoulder_l, upper_arm_l, forearm_l, hand_l, fingers_l, thigh_l, shin_l, foot_l, toe_l`, the same with `_r`. (`fingers` = all four as one, `thumb_l/_r` optional.) Hands modelled half closed so that they can hold a grip.
The game poses the rider with inverse kinematics at run time: it must look good **sitting on the bike**: **on the power cruiser** (changed on 28 December): hips low, back leaning about 10 degrees forward, arms reaching to a wide bar with slightly bent elbows, feet a little ahead of the knees, knees bent about 75 to 85 degrees. Later bikes will need knees at 95 and a back leaning 15 degrees forward, so check that too. Check exactly this pose, and leaned over, not just the T-pose. No tearing at shoulders, hips and knees.
Budget: at most 22,000 triangles, 6 materials, textures 1024 at most, file under 2.5 MB. Also `public/models/rider_lod.glb`, at most 3,500 triangles, same bones.

## The world: `src/world/`
```ts
export type Surface = 'asphalt' | 'wet' | 'gravel' | 'dirt' | 'grass' | 'rock';
export interface GroundHit { y: number; nx: number; ny: number; nz: number; surface: Surface }
export interface Ground {
  /** Height, normal and surface at a point. Pure mathematics, no meshes: it is called about a thousand times a second, and in Node tests. Must not allocate: it fills `out`. */
  sample(x: number, z: number, out: GroundHit): GroundHit;
}
export interface Obstacle { kind: 'capsule' | 'box'; x: number; y: number; z: number; /** capsule */ r?: number; h?: number; /** box: half sizes and turn about Y */ hx?: number; hy?: number; hz?: number; yaw?: number; what: 'tree' | 'rock' | 'rail' | 'post' | 'wall' }
```
The physics use `Ground`, never the meshes. The drawn road and terrain must agree with it to about 1 cm on the road and 4 cm beside it.

## Sound: `public/audio/`
Recordings only (Playgama rule 3.3.2), CC0 or public domain, no sound made in code. mp3, mono, loops without a click.

## Speed
Milestone 1 scene on a mid-range phone: at most 180 draw calls, 450,000 triangles, one shadow map; no post-processing needed for the look.

## Sound of the first bike (changed on 28 December)
A big air-cooled V-twin with its uneven beat: loops at about 900 (idle), 1500, 2300, 3200, 4300 and 5300 rpm.
