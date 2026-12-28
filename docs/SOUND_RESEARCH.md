# What each bike must sound like

**How to read it.** A four-stroke fires every cylinder once in two crank turns (720 degrees). The sound repeats once in that time, so its lowest tone is **half order** (rpm / 120 Hz) and every overtone is a multiple of it.
Two bangs `a` degrees apart make overtone k (order k/2) as strong as |cos(pi k a / 720)|. Even firing leaves only whole orders (smooth); uneven firing brings in the half orders 0.5, 1.5, 2.5 (the thump, the "potato").
The orders in the table are worked out with this formula; the intervals are from the sources.

| Bike | Engine | Crank | Bangs apart | Strong orders | Missing order | Character |
|---|---|---|---|---|---|---|
| Power cruiser | V-twin, liquid-cooled, 60 degrees | two pins, 30 degrees apart | **270 / 450** [1][2] | 4, 1.5, 2.5, then 1 and 3 | 2 and 6 | uneven but quick and tight; at the red line a hard bark, not a shuffle |
| (other cruisers) | 60 degrees, one pin | one pin | 300 / 420 [2] | 2.5, 3.5, 1 | 3 | between the two |
| Classic chopper | V-twin, air-cooled, 45 degrees | one shared pin | **315 / 405** [2][3] | 3.5, 1, 2.5 | 4 | slow idle, two bangs and a gap; loud valves and primary chain |
| Adventure bike | parallel twin with a 270 degree crank, or 90 degree V-twin | pins 90 degrees apart, or one pin | **270 / 450** [2][4] | as the power cruiser | 2 and 6 | the same rhythm, smaller and higher, more intake |
| Adventure, older kind | parallel twin, 180 degree crank | | 180 / 540 [2] | 2, then all halves | 1, 3, 5 | two quick bangs, long gap; buzzy |
| Later: 350 single | one cylinder, air-cooled | | 720 | all halves alike | none | single beats, "dug dug" |
| Later: four | inline four, flat crank | 180 degrees | 180 each [2] | 2, 4, 6 | all halves, odd ones | smooth howl, climbs to a scream |

**What follows from it**
- **A 90 degree V-twin with one pin, a 60 degree V-twin with pins 30 degrees apart and a 270 degree parallel twin fire at the same intervals** (270 / 450) [2]. A recording of one has the right rhythm and the right orders for the others. Size, exhaust and cooling still colour it. A 45 degree engine does *not* fit the power cruiser.
- **Idle.** Fewer than 10 cycles a second: the ear counts bangs. Cycles differ in strength and length; a loop that repeats one perfect cycle sounds like a machine gun. The mixer lets revs and level wander below about twice the idle.
- **Intake and exhaust.** Open throttle: louder and much brighter. On the modern cruiser engine a forward intake was chosen to keep its noise down and "allow more shouting" from the exhaust [1], so exhaust comes first.
- **Closing the throttle.** Level and brightness fall at once, the rhythm stays, low orders dominate. Fuel left unburned lights in the hot pipe: single pops, more with an open exhaust [5]. So: pops only on closed throttle at high revs, never regular.
- **Drive.** A belt (usual on cruisers) is quieter than a chain [6]; the adventure bike should get a little chain noise, the cruisers none.
- **Gears and starter.** Big twins: a low, heavy clunk. Electric starter: a whine that swells with each compression, then the first bang. (General knowledge, no source; the pulses can be seen in the starter recording we use.)

## What we have
Measured with `tools/audio/firing.py`: while the revs sweep, the strength of each overtone is compared with the formula for every angle.

| Set | Recordings | Best fit | Theory |
|---|---|---|---|
| control: a twin known to have a 270 degree crank | Freesound 432304 (not used in the game) | 265 | 270 |
| `cruiser` | 412431, 4980 to 7290 rpm | 260 | 270 |
| `cruiser` | 412432, 2870 to 4660 rpm | 270 | 270 |
| `chopper` | 420464 | 310 | 315 |
| `chopper` | SSE on-board ride | 300 | 315 |
| `chopper` | SSE ride-away (make unknown) | 300 | 315 |

The method is good to about 15 degrees; it tells 270 from 315 only when the clip is clean. 412436, 412437 (too little change of revs) and 338121 (too short) cannot be proven this way; there the engine type rests on the titles.

- **Power cruiser:** no free recording of a liquid-cooled 60 degree cruiser engine was found (searched: FSD50K, archive.org, OpenGameArt, web; Wikimedia Commons answered "too many requests" and is not fully searched). The set is made of **90 degree V-twins**, which fire alike. They come from other makers and are smaller, the ones at speed air-cooled: rhythm right, colour near.
- **Chopper:** the first set. Below 2200 rpm and off the gas up to 3200 it is surely a 45 degree V-twin.
- **Adventure bike:** found so far: only the idle of a 270 degree twin (432304, CC0) and short revs of a 180 degree twin (353977, 353978, CC-BY 3.0).

## Sources
1. https://ridermagazine.com/engine-eering-a-sidebar-to-the-sportster-s/ (pins 30 degrees apart, "90-degree firing order", exhaust against intake); also https://www.roadracingworld.com/news/inside-harley-davidsons-new-dohc-revolution-max-1250-v-twin/
2. https://en.wikipedia.org/wiki/Big-bang_firing_order (table: cylinder angle, crank pins, firing intervals)
3. https://www.hagerty.com/media/?p=158334 (45 degrees, one pin, why it sounds so)
4. https://en.wikipedia.org/wiki/Straight-twin_engine , https://www.visordown.com/features/guides/what-270-degree-crankshaft-parallel-twin-and-why-are-they-so-popular
5. https://www.revzilla.com/common-tread/decel-pop-vs-backfires-whats-the-difference-and-does-it-matter
6. https://cardosystems.com/blogs/cardo-blog/belt-drive-vs-chain-drive-vs-shaft-drive-motorcycles-understanding-the-types-of-motorcycle-drive-trains/
Read as search summaries except 1 (first link) and 2, which were opened.
