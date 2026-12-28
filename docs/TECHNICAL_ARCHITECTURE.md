# Technical architecture
Three.js (picture), TypeScript, Vite, Rapier (falls). No framework, no post-processing.

| Folder | What | Rule |
|---|---|---|
| `src/physics/moto.ts` | The motorcycle, in steps of 1/120 s | Pure: no Three.js, no clock, no randomness. Runs in Node tests |
| `src/physics/bikes.ts`, `surface.ts` | Numbers of each bike and each surface | |
| `src/physics/collide.ts` | Riding bike against rails, trees, stones | Pure |
| `src/physics/fall.ts` | A fall: loose bike and a rider with joints in a Rapier world made for this one fall | Loaded after the game can be played |
| `src/world/` | `ground.ts` (height, normal, surface as mathematics), road, obstacles, everything drawn | The physics know only `Ground` and `Obstacle` |
| `src/game/` | `bike.ts` moves the drawn parts, `rider.ts` (inverse kinematics), `cameras.ts`, `input.ts` | |
| `src/audio/`, `src/ui/` | Recorded sound; instrument, pedals, menu | |
| `src/main.ts` | Joins them and keeps the time | |
| `assets-src/`, `tools/` | Blender scripts, texture and sound builds, checks | |

**Why the wheels do not ask Rapier:** the plan named Rapier for contacts. The road is known as a formula, so asking it directly is exact and smooth (no triangle edges to bump over at 120 km/h), a thousand times cheaper than rays against a mesh, and testable without a browser. Rapier does what it is best at: bodies that tumble.
**Time:** exact steps of 1/120 s; the picture is drawn a fraction of a step ahead, so that 60, 90 and 144 Hz screens are all smooth and ride the same.
**Saving:** for now settings only, in the browser. Before Playgama all saving goes through its Bridge (rule 3.2.1), behind one small file.
