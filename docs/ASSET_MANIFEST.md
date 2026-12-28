# Where the assets come from

All sources below are CC0 (public domain). None is used as it came: see "Changed".

## World textures (`public/textures/world/`)
Built by `tools/world/textures.py` and `tools/world/mountains.mjs`. Every tile: large light and dark patches removed, colour pulled to our palette, contrast set, height packed into the blue channel of the normal map, stored as webp.

| File | Name of the source | Author | Licence | Link | Changed |
|---|---|---|---|---|---|
| `grass_c`, `grass_n` | Withered Grass | Charlotte Baglioni (Poly Haven) | CC0 | https://polyhaven.com/a/withered_grass | as above |
| `dirt_c`, `dirt_n` | Gravelly Sand | Dario Barresi (Poly Haven) | CC0 | https://polyhaven.com/a/gravelly_sand | as above |
| `scree_c`, `scree_n` | Rocky Trail | Amal Kumar (Poly Haven) | CC0 | https://polyhaven.com/a/rocky_trail | as above |
| `rock_c`, `rock_n` | Rock Face 03 | Dario Barresi, Rico Cilliers (Poly Haven) | CC0 | https://polyhaven.com/a/rock_face_03 | as above |
| `gravel_c`, `gravel_n` | Rock Ground 02 | Rob Tuytel (Poly Haven) | CC0 | https://polyhaven.com/a/rock_ground_02 | as above |
| `asphalt_c`, `asphalt_n` | Asphalt 04 | Jenelle van Heerden, Sergej Majboroda (Poly Haven) | CC0 | https://polyhaven.com/a/asphalt_04 | as above |
| `wall_c`, `wall_n` | Stacked Stone Wall | Dimitrios Savva (Poly Haven) | CC0 | https://polyhaven.com/a/stacked_stone_wall | as above |
| `bark_c`, `bark_n` | Pine Bark | Dimitrios Savva (Poly Haven) | CC0 | https://polyhaven.com/a/pine_bark | as above |
| `clouds` | Kloofendal 48d Partly Cloudy (Pure Sky) | Greg Zaal, Jarod Guest (Poly Haven) | CC0 | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | only the clouds cut out as cover and brightness; blue sky and sun are our shader |
| `road` | painted by script | own | - | - | markings with wear, cracks, patches, tar, tyre tracks |
| `pine`, `grass`, `signs` | painted by script | own | - | - | - |
| `mountains_h`, `mountains_n` | computed from the game's own terrain formula, with erosion | own | - | - | - |

## Sound: `public/audio/`
Recordings only. Every one is **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/): commercial use allowed, no credit needed; given here with thanks. Read at the source on 2026-12-28.
- **Freesound clips**, taken from FSD50K (https://huggingface.co/datasets/Fhrozen/FSD50k, metadata from https://zenodo.org/records/4060432). The licence was read clip by clip in FSD50K's metadata (`dev/eval_clips_info_FSD50K.json`); the Freesound pages themselves were not opened.
- **SSE**: "SSE Library" on archive.org, sound effects of the USC Cinema / Sunset Editorial Collection. The licence stands on the page of each collection: https://archive.org/details/SSE_Library_VEHICLES, `..._METAL`, `..._WIND`, `..._WATER`. Single recordists are not named.
- The names of the recordings are those of their authors and are kept only as the proof of origin; the game does not use them.
- `tools/audio/fetch.py` downloads the recordings, `tools/audio/build.py` makes every file again (exact seconds, filters, revs stand there), `measure.py` checks them.

All: made mono, 44.1 kHz, rumble filtered out, brought to one loudness, mp3. Folders: `shared` (road, wind, falls), one for each bike.

| File | Recording | Author | Source | What was done |
|---|---|---|---|---|
| `cruiser/pull_1100` | Motorcycle Ducati Monster.wav | akoros | https://freesound.org/people/akoros/sounds/338121/ | 0.02 to 1.42 s, idle; put together from pieces of whole cycles, tone |
| `cruiser/pull_1700` | Lenznbua Motorbike single 3.mp3 | lenznbua | https://freesound.org/people/lenznbua/sounds/412436/ | 2 to 9 s; made even, neighbouring cycles mixed against noise, looped, slowed 11 %, tone |
| `cruiser/pull_2300`, `cruiser/coast_2300` | Lenznbua Motorbike single 2.mp3 | lenznbua | https://freesound.org/people/lenznbua/sounds/412437/ | 5.6 to 11.2 and 0.1 to 2.4 s; made even, looped, tone |
| `cruiser/pull_3300`, `cruiser/pull_4400`, `cruiser/coast_3100`, `cruiser/coast_3900` | Lenznbua Motorbike multi 3.mp3 | lenznbua | https://freesound.org/people/lenznbua/sounds/412432/ | 8.0 to 9.75, 9.6 to 11.4, 2.0 to 4.65, 0.2 to 2.0 s; the same |
| `cruiser/pull_5700`, `cruiser/pull_7000`, `cruiser/coast_5600` | Lenznbua Motorbike single 1.mp3 | lenznbua | https://freesound.org/people/lenznbua/sounds/412431/ | 6.25 to 7.45, 4.2 to 5.5, 5.58 to 6.1 s; the same |
| `cruiser/start` | Motorcycle Start Engine.wav; Motorcycle Ducati Monster.wav | spenceomatic; akoros | https://freesound.org/people/spenceomatic/sounds/119774/ ; 338121 | the starter 0.52 to 1.5 s, then the V-twin 1.44 to 2.62 s |
| `cruiser/stop` | Ducati monster 5.wav | akoros | https://freesound.org/people/akoros/sounds/338125/ | 4.55 to 5.62 s |
| `chopper/pull_1000` | VtwinMotorcyclePullUp-Away.wav | CussinSailor | https://freesound.org/people/CussinSailor/sounds/420464/ | 9.6 to 14.45 s, idle; made even, looped, tone |
| `chopper/coast_2150`, `chopper/coast_3200` | the same | CussinSailor | the same | 18.55 to 20.0 s and 5.55 to 6.3 s, closing throttle; made even, put together from pieces of whole cycles, tone |
| `chopper/pull_1450`, `chopper/pull_2150` | VEHMoto_Harley Davidson motorcycle start and away | USC / Sunset Editorial | SSE VEHICLES/MOTORCYCLE | 111.6 to 115.9 s and 105.2 to 108.4 s; made even, neighbouring cycles mixed against wind noise, looped, tone |
| `chopper/start` | the same | USC / Sunset Editorial | the same | 2.12 to 4.9 s, faded out |
| `chopper/pull_3200`, `chopper/pull_4300`, `chopper/pull_5300`, `chopper/coast_4700` | VEHMoto_Motorcycle start and ride away; comes back; | USC / Sunset Editorial | SSE VEHICLES/MOTORCYCLE | 11.6 to 13.5, 34.5 to 35.9, 36.2 to 37.55, 37.7 to 38.6 s; made even, pieces of whole cycles, tone |
| `chopper/stop` | Motorcycle Kickstart and Rev | bone666138 | https://freesound.org/people/bone666138/sounds/202809/ | 12.62 to 13.85 s, slowed to 78 % |
| `chopper/gear`, `cruiser/gear` | VEHMisc_Car gear shift lever | USC / Sunset Editorial | SSE VEHICLES/MISC | 5.42 to 5.72 s, for the chopper slowed to 80 % |
| `chassis_clunk` | VEHMoto_Motorcycle in slow and stop | USC / Sunset Editorial | SSE VEHICLES/MOTORCYCLE | 15.43 to 15.62 s, slowed to 80 % |
| `pop_1`, `pop_2`, `pop_3` | S012_Engine_Backfire_Mono.wav | Pól | https://freesound.org/s/385935/ | one bang, slowed, dulled, `pop_3` twice in a row |
| `tyre_asphalt` | VEHInt_Steady car driving; Could be interior or | USC / Sunset Editorial | SSE VEHICLES/INTERIOR | 34 to 44 s, looped |
| `tyre_gravel` | gravel drive.wav | cognito perceptu | https://freesound.org/s/97605/ | 18.5 to 28.5 s, looped |
| `tyre_wet` | Cars driving on a wet road (2).MP3 | macdaddyno1 | https://freesound.org/people/macdaddyno1/sounds/396489/ | 1.5 to 13.5 s above 700 Hz, looped |
| `tyre_skid` | VEHSkid_Big optical car skids | USC / Sunset Editorial | SSE VEHICLES/SKID | 11.6 to 15.0 s, looped |
| `slide_road` | METLMvmt_Car skids on its belly on cement; foley | USC / Sunset Editorial | SSE METAL/MOVEMENT | 3.1 to 6.15 s, looped |
| `wind_speed` | WIND_Jim Cook's wind; bluster; prairie wind | USC / Sunset Editorial | SSE WIND/GENERAL | 7 to 21 s, looped |
| `amb_mountain` | the same; birds: low winds.wav; Windy Canyon.wav | USC / Sunset Editorial; sherandu; ciccarelli | SSE WIND/GENERAL; https://freesound.org/people/sherandu/sounds/244296/ ; https://freesound.org/people/ciccarelli/sounds/135447/ | 36 to 70 s; four bird calls above 3 kHz laid over it; looped |
| `amb_stream` | WATRFlow_Mountain stream gurgling and splashing | USC / Sunset Editorial | SSE WATER/FLOW | 1 to 29 s, looped |
| `crash_1` | METLCrsh_Two cars crash foley; good metallic bump | USC / Sunset Editorial | SSE METAL/CRASH & DEBRIS | 0.04 to 2.0 s |
| `crash_2` | METLImpt_Car crash sweetener; sideswiping fender + METLImpt_Man falling on car hood; foley | USC / Sunset Editorial | SSE METAL/IMPACT | 1.15 to 2.26 s over 4.75 to 5.4 s |
| `crash_3` | METLImpt_Man falling on car hood; foley | USC / Sunset Editorial | SSE METAL/IMPACT | 7.7 to 8.7 s, slowed to 85 % |
| `click_1` | Click | michorvath | https://freesound.org/people/michorvath/sounds/414763/ | 0.155 to 0.24 s |
| `click_2` | Camera Button_Depress_Near_mono.wav | _stubb | https://freesound.org/people/_stubb/sounds/406618/ | 0.183 to 0.26 s |
# Asset manifest

| File | What | Source | Author | Licence | Changes |
|---|---|---|---|---|---|
| `public/models/bike.glb`, `bike_lod.glb` | Black power cruiser with a V-twin, the first bike | Built by script: `assets-src/bike/`, `assets-src/moto/` | Rideline | our own design | - |
| `public/models/chopper.glb`, `chopper_lod.glb` | Red chopper with an air-cooled V-twin, for later | Built by script: `assets-src/chopper/`, `assets-src/moto/` | Rideline | our own | - |
| `public/models/adventure.glb`, `adventure_lod.glb` | Adventure touring motorcycle, for later | Built by script: `assets-src/adventure/`, `assets-src/moto/` | Rideline | our own | - |
| textures inside these files | metal, rubber, paint, seat, dash | Painted by script: `assets-src/moto/textures.py`, `pictures.py` of each bike | Rideline | our own | - |
# Assets: where they come from

| File | What | Author / source | Licence | Changed |
|---|---|---|---|---|
| `public/models/rider.glb` | Rider in leather jacket, jeans and round helmet, skinned | Own work, built by `assets-src/rider/build.py` (Blender as a Python module) | Project's own | Shapes, folds and textures are all made by the script; no outside sources |
| `public/models/rider_lod.glb` | The same rider, simple level | as above | Project's own | as above |
All sources below are CC0 (public domain). None is used as it came: see "Changed".

## World textures (`public/textures/world/`)
Built by `tools/world/textures.py` and `tools/world/mountains.mjs`. Every tile: large light and dark patches removed, colour pulled to our palette, contrast set, height packed into the blue channel of the normal map, stored as webp.

| File | Name of the source | Author | Licence | Link | Changed |
|---|---|---|---|---|---|
| `grass_c`, `grass_n` | Withered Grass | Charlotte Baglioni (Poly Haven) | CC0 | https://polyhaven.com/a/withered_grass | as above |
| `dirt_c`, `dirt_n` | Gravelly Sand | Dario Barresi (Poly Haven) | CC0 | https://polyhaven.com/a/gravelly_sand | as above |
| `scree_c`, `scree_n` | Rocky Trail | Amal Kumar (Poly Haven) | CC0 | https://polyhaven.com/a/rocky_trail | as above |
| `rock_c`, `rock_n` | Rock Face 03 | Dario Barresi, Rico Cilliers (Poly Haven) | CC0 | https://polyhaven.com/a/rock_face_03 | as above |
| `gravel_c`, `gravel_n` | Rock Ground 02 | Rob Tuytel (Poly Haven) | CC0 | https://polyhaven.com/a/rock_ground_02 | as above |
| `asphalt_c`, `asphalt_n` | Asphalt 04 | Jenelle van Heerden, Sergej Majboroda (Poly Haven) | CC0 | https://polyhaven.com/a/asphalt_04 | as above |
| `wall_c`, `wall_n` | Stacked Stone Wall | Dimitrios Savva (Poly Haven) | CC0 | https://polyhaven.com/a/stacked_stone_wall | as above |
| `bark_c`, `bark_n` | Pine Bark | Dimitrios Savva (Poly Haven) | CC0 | https://polyhaven.com/a/pine_bark | as above |
| `clouds` | Kloofendal 48d Partly Cloudy (Pure Sky) | Greg Zaal, Jarod Guest (Poly Haven) | CC0 | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | only the clouds cut out as cover and brightness; blue sky and sun are our shader |
| `road` | painted by script | own | - | - | markings with wear, cracks, patches, tar, tyre tracks |
| `pine`, `grass`, `signs` | painted by script | own | - | - | - |
| `mountains_h`, `mountains_n` | computed from the game's own terrain formula, with erosion | own | - | - | - |
