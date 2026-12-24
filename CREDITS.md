# Credits

**WRC 1988 - Lancia Delta Integrale vs. Audi Coupe** is directed by [Michal Madej](https://x.com/MichalMadej) and made with Claude, the AI model of Anthropic.

It is based on **[Trollvei 84 (RallyBench)](https://github.com/matthewthedude/rallybench)** by [@matthewabides](https://x.com/matthewabides): code under the MIT licence, everything else under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed since: cars, roads, championship, spectators, colours, interface and name. The author of Trollvei 84 has no part in this version and has not approved it.
The game shows makers, drivers and rallies of 1988 by their real names, and the Lancias the names of their sponsors. It is a free fan work, made without permission of or any connection to the World Rally Championship, its organisers or the makers; the names belong to their owners.

## Scans and sky: Poly Haven

From [Poly Haven](https://polyhaven.com), public domain ([CC0](https://polyhaven.com/license)). Every page names the people who made the scan. Thank you! The mountains around open country come from the panoramas `kiara_5_noon` and `drakensberg_solitary_mountain`. Scrub, stones and cliffs on the mountains around the roads made from maps come from the aerial photographs `aerial_rocks_02` and `aerial_rocks_04`.

| In the game | Scans |
| --- | --- |
| Sky (`public/assets/sky`) | [mud_road_puresky](https://polyhaven.com/a/mud_road_puresky) |
| Verge, ditch and forest floor (`public/assets/stage/tex`) | [leaves_forest_ground](https://polyhaven.com/a/leaves_forest_ground), [forrest_ground_01](https://polyhaven.com/a/forrest_ground_01), [forest_leaves_02](https://polyhaven.com/a/forest_leaves_02), [brown_mud_rocks_01](https://polyhaven.com/a/brown_mud_rocks_01), [rocky_gravel](https://polyhaven.com/a/rocky_gravel) |
| Gravel of the roads (layer "stones" of `public/assets/stage/tex/tile_*.avif`) | [rock_ground](https://polyhaven.com/a/rock_ground) by Rob Tuytel |
| Bark, timber, stones (`public/assets/veg`) | [pine_bark](https://polyhaven.com/a/pine_bark), [knotted_pine_bark](https://polyhaven.com/a/knotted_pine_bark), [bark_brown_02](https://polyhaven.com/a/bark_brown_02), [mossy_rock](https://polyhaven.com/a/mossy_rock) |
| Leaves, needles, ferns and grass (`public/assets/veg/twig_*.avif`) | [shrub_03](https://polyhaven.com/a/shrub_03), [shrub_04](https://polyhaven.com/a/shrub_04), [fir_tree_01](https://polyhaven.com/a/fir_tree_01), [pine_tree_01](https://polyhaven.com/a/pine_tree_01), [fern_02](https://polyhaven.com/a/fern_02), [grass_medium_01](https://polyhaven.com/a/grass_medium_01), [jacaranda_tree](https://polyhaven.com/a/jacaranda_tree) (leaves of the umbrella thorn), [shrub_02](https://polyhaven.com/a/shrub_02) (leaves of the olive), [island_tree_01](https://polyhaven.com/a/island_tree_01) (rain forest, oak and holm oak), [shrub_01](https://polyhaven.com/a/shrub_01) (birch, alder, bushes) by Rob Tuytel and Rico Cilliers |

They were cropped, mixed, tinted and packed anew. The tarmac, the paint, the mud on the car, the cloth of the suit and everything else were computed.

## Car bodies

* Lancia Delta (`public/assets/car/delta`, `public/assets/car/hf4wd`, `pipeline/cars80/models/delta.npz`): from [Lancia Delta HF Integrale Evo 2](https://sketchfab.com/3d-models/free-lancia-delta-hf-integrale-evo-2-85614131e0dc4613a948472aaa935fc7) by TARANTULA ([@begemot.988888](https://sketchfab.com/begemot.988888)), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We changed the road car of 1993 into the rally car of 1988: other grille, lamps, bonnet, wheels and ride height, no roof wing, new paint and light, fewer triangles.
* Audi quattro and Audi Coupe Quattro (`public/assets/car/quattro`, `public/assets/car/coupe`, `pipeline/cars80/models/quattro.npz`): from [1980 Audi Ur Quattro](https://sketchfab.com/3d-models/1980-audi-ur-quattro-b9ccdd8ddc154ee99ab153794042fd07) by Robert Doman ([@RDoman](https://sketchfab.com/RDoman)), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We made rally cars of it: other lamps, wheels, ride height, roll cage, paint and light, no extra lamps, fewer triangles; for the Coupe also slimmer wings, one wide lamp a side and black bumpers.
* BMW M3 (`public/assets/car/m3`, `pipeline/cars80/models/m3.npz`): from [[FREE] BMW M3 E30](https://sketchfab.com/3d-models/free-bmw-m3-e30-ac3c7013434e403e8faff87948caf422) by Martin Trafas, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We made the rally car of 1988 of it: tyres, ride height, roll cage, roof vent, paint and light, no seats, fewer triangles.

## Maps

The roads of the RAC Rally (`public/assets/rac`, `pipeline/tracks/cropton.py`), of the Rallye Sanremo (`public/assets/sanremo`, `pipeline/tracks/langan.py`), of the Rallye Monte-Carlo (`public/assets/monte`, `pipeline/tracks/turini.py`), of the Tour de Corse (`public/assets/corse`, `pipeline/tracks/evisa.py`), of the Acropolis Rally (`public/assets/hellas`, `pipeline/tracks/tarzan.py`), of the Rally Argentina (`public/assets/pampa`, `pipeline/tracks/condor.py`), of the 1000 Lakes Rally (`public/assets/suomi`, `pipeline/tracks/leustu.py`), of the Rallye de Portugal (`public/assets/fafe`, `pipeline/tracks/fafe.py`), of the Swedish Rally (`public/assets/varmland`, `pipeline/tracks/finntorp.py`), of the Olympus Rally (`public/assets/capitol`, `pipeline/tracks/wedekind.py`), of the Rally of New Zealand (`public/assets/aotearoa`, `pipeline/tracks/motu.py`), of the gravel of the Rallye Sanremo (`public/assets/toscana`, `pipeline/tracks/radicofani.py`), of the tarmac of the Rallye de Portugal (`public/assets/sintra`, `pipeline/tracks/lagoa.py`), of the Safari Rally (`public/assets/suswa`, `pipeline/tracks/suswa.py`) and of the Rallye Côte d'Ivoire (`public/assets/befiat`, `pipeline/tracks/befiat.py`) follow real ones. We smoothed and shortened them.

* Course of the roads: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/), by way of the [Overture Maps Foundation](https://overturemaps.org).
* Heights: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS; in England from data © Environment Agency copyright and/or database right 2015. All rights reserved; in Italy, France, Greece, Portugal, Sweden and around them produced using Copernicus data and information funded by the European Union - EU-DEM layers, and global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; in Washington United States 3DEP (formerly NED) and global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; in New Zealand sourced from the LINZ Data Service, [CC BY 3.0 NZ](https://creativecommons.org/licenses/by/3.0/nz/); in Argentina, Kenya and the Ivory Coast global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey; in Finland ArcticDEM terrain data, DEM(s) were created from DigitalGlobe, Inc., imagery and funded under National Science Foundation awards 1043681, 1559691, and 1542736.
* Wood and open ground at the Colla di Langan: © [ESA WorldCover](https://esa-worldcover.org) project 2020, contains modified Copernicus Sentinel data (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), by way of the Overture Maps Foundation.

## People

Bodies, faces, clothes and movements of the people beside the road come from the **[Microsoft Rocketbox Avatar Library](https://github.com/microsoft/Microsoft-Rocketbox)**, Copyright (c) 2020 Microsoft, MIT, changed: other combinations of heads and bodies, clothes of 1988, woollen hats and scarves, fewer triangles (`pipeline/people`). The notice is in `public/assets/people/LICENSE-Rocketbox.txt` and in `public/licences.txt`.

## Letters

* Menu, instruments and signs use cuts of **[Archivo](https://github.com/Omnibus-Type/Archivo)** and **[Doto](https://github.com/oliverlalan/Doto)**, SIL Open Font License 1.1 (`src/ui/build/fonts.py`). The licence travels with every build: `public/licences.txt`.
* The Ford badges on the cars are drawn with **[Playball](https://github.com/googlefonts/play-ball)**, SIL Open Font License 1.1 (`pipeline/cars80/fonts`).
* The number plates and some names on the cars of 1988 are drawn with **D-DIN**, copyright 2017 Datto Inc., SIL Open Font License 1.1 (`pipeline/cars80/fonts`).
* The display on the steering wheel is a text of the Blender scene. Its 54 characters (`src/ui/dashfont.ts`) have the outlines of the font that Blender gives to every new text object; it is part of Blender and carries no licence text of its own.
* Lettering on car, suit and cabin came into the textures as pictures, set with typefaces of macOS. No typeface file is included.
* The X logo beside the invitation belongs to X Corp. and is not part of our licence.

## Code

| | Licence | |
| --- | --- | --- |
| [meshoptimizer](https://github.com/zeux/meshoptimizer), Arseny Kapoulkine | MIT | unpacks triangles and vertices; the only foreign code inside of the game |
| [Vite](https://vite.dev), [TypeScript](https://www.typescriptlang.org), [@webgpu/types](https://github.com/gpuweb/types), [puppeteer-core](https://pptr.dev) | MIT, Apache 2.0, BSD 3-Clause, Apache 2.0 | only to build and to test |
| [Blender](https://www.blender.org) with Cycles, [Python](https://www.python.org), [NumPy](https://numpy.org), [SciPy](https://scipy.org), [Pillow](https://python-pillow.org) | GPL 3, and others | only to make the assets; not included |

The notices of Trollvei 84 and of meshoptimizer travel with every build: `public/licences.txt`.

## Methods

Written for this game, but not invented for it: GGX reflection, ambient cubes, precomputed light transport, temporal anti-aliasing, billboards seen from eight sides, XPBD cloth (in the film), a grip curve over the combined slip, impulse responses. Thanks to everybody who has written about them in the open.

## Licence

Code (`src`, `pipeline`, `test`, `tools`, `functions`): MIT, see [LICENSE](LICENSE). Scripts that use Blender's Python interface (`bpy`) may also be used under the [GNU GPL](https://www.gnu.org/licenses/gpl-3.0.html), version 3 or later.
Everything in `public/assets`, the pictures in `docs/` and the film: [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Whoever passes it on has to name "Trollvei 84 by @matthewabides", link to <https://github.com/matthewthedude/rallybench> and say that it was changed.

Voice of the co-driver: spoken by [Chatterbox](https://github.com/resemble-ai/chatterbox), Copyright (c) 2025 Resemble AI, MIT. A computer voice, no real person is imitated.
