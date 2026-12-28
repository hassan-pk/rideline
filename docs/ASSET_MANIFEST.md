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
