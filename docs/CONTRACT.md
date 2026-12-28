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
A mid-size **adventure touring** motorcycle (think 650 to 800 cc twin), our own design: high front, beak, tall windscreen, tank with knee dents, one-piece saddle in two levels, luggage rack, spoked or cast wheels with block-pattern road tyres, high exhaust on the right.
Measures: rear axle (0, 0.32, 0), front axle (0, 0.335, 1.53), rake 26 degrees, seat height 0.84, handlebar width 0.86, overall length about 2.2, weight 215 kg.
Node tree (names exact, transforms applied, every pivot where it turns):

| Node | Parent | What |
|---|---|---|
| `bike` | - | root, at the origin |
| `frame` | bike | all sprung parts: engine, tank, seat, tail, screen, lights, exhaust |
| `steer` | frame | origin on the steering axis at the upper clamp; its **local Y axis is the steering axis** (tilted back by 26 degrees); bars, mirrors, dash, upper fork, headlight if it turns with the bars |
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
A human in full gear, 1.76 m, sex not obvious: full-face adventure helmet with peak and dark visor (no face visible), textile riding jacket with protectors, gloves, riding trousers, boots. Colours that fit a warm mountain landscape; jacket main colour in a material named `jacket` so it can be changed.
One skinned mesh (several materials allowed), one skeleton, **bind pose = T-pose**, standing on the origin, facing +Z. Bones (names exact, Y along the bone, no scale):
`hips, spine, chest, neck, head, shoulder_l, upper_arm_l, forearm_l, hand_l, fingers_l, thigh_l, shin_l, foot_l, toe_l`, the same with `_r`. (`fingers` = all four as one, `thumb_l/_r` optional.) Hands modelled half closed so that they can hold a grip.
The game poses the rider with inverse kinematics at run time: it must look good **sitting on the bike**: hips bent about 80 degrees, knees about 95, arms reaching forward, elbows slightly out, back leaning 10 to 15 degrees forward. Check exactly this pose, and leaned over, not just the T-pose. No tearing at shoulders, hips and knees.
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
