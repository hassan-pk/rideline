# Motorcycle physics
Not a car with a motorcycle on top. Two wheels in a line; what keeps it up is speed, lean and the rider. File: `src/physics/moto.ts`, numbers: `bikes.ts`, tests: `test/moto.test.ts`.

1. **Wish, lean, path.** The player's steering is a wish for a bend. A two-wheeler follows a bend only when it leans: `tan(lean) = v2 / (g R)`. So the wish becomes a target lean, the lean builds up in time (slower at speed: gyroscopic wheels, limited roll rate), and only the lean that is there bends the path. The bar first turns the other way for a moment: counter-steering.
2. **Walking pace.** Below about 8 km/h (fading out at 23) the bar steers directly and the rider balances. Standing, his left boot is on the ground.
3. **Grip is one budget per tyre.** `side2 + length2 <= (grip * load)2`. Sideways comes first (it keeps him up), the rest may brake or drive. Surfaces: asphalt 1, rock 0.72, wet 0.66, dirt 0.6, gravel 0.56, grass 0.44 of the dry grip.
4. **Load moves.** The body is a beam on two spring-damper units. Braking loads the front and dives, driving squats; the loads come out of the springs, not out of a table. The rear gets light under hard braking and the brake eases; under full throttle the front gets light and the throttle eases.
5. **Engine.** Torque curve, slipping clutch when pulling away, gears with a gap while shifting, engine braking, rev limit. Automatic or manual; gears really change force and revs.
6. **Sliding.** Rear beyond its budget: the tail comes round (Space on gravel). Front beyond it: the path widens. Too much for too long: he falls. Assistance (ABS, traction control, cornering-safe braking) is on; off, the front brake in a bend throws him, as in life.
7. **Falls.** Hitting something faster than 5.2 m/s across, landing askew, or losing the front. Then `fall.ts`.

| | Chopper | Adventure bike (prepared) |
|---|---|---|
| Mass with rider, wheelbase | 385 kg, 1.80 m | 300 kg, 1.53 m |
| Torque, red line | 134 Nm at 2800, 5500 | 69 Nm at 6500, 9000 |
| Greatest lean he takes by himself | 35.5 degrees | 44 degrees |
| 0 to 100 km/h, top (measured) | about 5 s, about 170 | about 4.5 s, about 185 |

**Simplified on purpose:** no tyre temperature, no weave or wobble, no rider weight as a separate input, side wind missing, the clutch works by itself.
