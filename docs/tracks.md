# Roads made from a map

The film has one Norwegian road. `pipeline/tracks` makes others out of open data and formulas, without Blender: the course of a real road, the real hillside around it, a wood, boards, light and shadows. There are six, all for rallies of 1988: **Cropton** in North Yorkshire for the RAC Rally, the **Colla di Langan** in Liguria for the Rallye Sanremo, the **Col de Turini** in the Alpes-Maritimes for the Rallye Monte-Carlo, **Ota – Evisa** in Corsica for the Tour de Corse, **Tarzan** in central Greece for the Acropolis Rally and the old road to **El Cóndor** in the Sierras Grandes for the Rally Argentina.

## In the game

`src/world/roads.ts` is the list. One page drives one road: `ROAD` is known before the first shader is built, from `?road=cropton` or from what the menu left (`wish`). A stage of the championship names its road (`Stage.road` in `src/season/data.ts`, missing = that of the film); when it is another one the page loads again, like for another car. `pathOn` turns `stage/road.pack` into `rac/road.pack` for the files that differ, everything else is shared, and only the files of the road in question are downloaded.

All roads have the length of the first one, 1604 m, with the same start, splits and finish, so clock, replay, maps and cameras need no change. What differs is the mirror behind the finish (`Road.finish`, also in `ends.wgsl`), one fixed weather (`Road.light`) and the place behind the menu. The light of the sun and the sky is baked: the hour of a stage cannot be changed without `light.py`. There is no `run.pack`; whatever needs the drive of the film is left out. Best times and the table of the world belong to the road of the film only.

`ice` and `frost` (docs/season.md) put sheets of ice where `track.pack` and `road.pack` have water, `frost` also patches of old snow. `Rally.leaves` does nothing on such a road (`Frame.land` stays 0): its plants are made for one day of the year. In the shaders `CLEAR_SKY` is true for a road with a light of its own; `FROZEN` (ice in ditches and puddles) and `FADED` (colour of what grows on the ground) come from `Road.light` too, and so does the season of the bushes and the grass (`scrub`, `herbs`: a hue and a share). `mossy` spreads moss and dead needles under a plantation. Without them they keep the yellow and red of the film's autumn.

## Making one

    python3 pipeline/tracks/fetch.py roads -.87 54.30 -.81 54.34 roads.parquet      # choose a road
    python3 pipeline/tracks/fetch.py dem 54.32 -.84 dem.npz                         # the heights around it
    STAGE=cropton DEM=dem.npz BUILD_DIR=/tmp/stage OUT=$PWD/public/assets/rac sh pipeline/tracks/all.sh

The last line takes about two minutes on four cores. It needs Python with numpy, scipy and pillow (with AVIF), Node and g++.

| | |
| --- | --- |
| `cropton.py` | everything that belongs to this stage: points of the road, cross-section, compartments of the forest, arrows, sun |
| `core.py` | the stage as functions: `xy(s, d)`, `sd(P)`, `ground(P)`; smooth centre line and profile, ditch, cutting and bank, the hillside, the mirrors |
| `ground.py` | `track.pack` (physics), `road.pack`, `land.pack` |
| `plants.py`, `birch.py`, `props.py` | the wood in rows, bare birches, brown bracken and straw grass, heather, stones, stumps; boards, tape, arrows, stacks of timber |
| `relie.py` | leans the low plants of a finished road back with its slopes (`plants.lie`, already part of `plants.py`); every plant stays where it stands, so light and solids stay valid. For roads made with older plants, where a second run of `plants.py` would throw other dice |
| `settle.py` | the last step of `all.sh`, also for finished roads: seats every tuft, log and stick on the ground that is really there (height, tilt, size), or the ground cuts the tufts at the edge of the road into wedges and logs hang in the air. What is seated already stays as it is. `test/seated.test.ts` fails while a road has loose plants |
| `south.py` | instead of the plantation (`WOOD = "south"`): beeches, pines and bushes, which are shapes of the film in other colours (`of` and `vary` in `litter.pack`, so they cost no space), hay, fallen leaves, dry stone walls |
| `view.py` | the mountains around, seen from one place of the road and painted into the sky (`VIEW`, heights from `fetch.py view`); with `SNOW` the nearest hillsides become a winter wood, tree by tree (`near_wood`); `FAR_WOOD` covers the hillside behind a plantation with trees (`far_wood`) |
| `far.py` | the same mountains once more, four times as sharp: a band around the horizon, `sky/horizon.avif`, 8192 pixels wide. The slopes get their scrub, stones and cliffs from two aerial photographs. `Road.light.far` = from … to … degrees, `FAR_TOP` where a mountain is higher than 29°. The light of the stage still comes from `sky.pack`. Run it alone, it needs 3 GB for four processes (`JOBS`) and half a minute. The stage must have an `EYE`: with another place than that of the older sky two ranges stand behind each other. `STONY` = how much bare stone the hills of a country show. White clouds in a clear sky are `Road.light.clouds` |
| `wooded.py` | part of `far.py`: sets the far pictures of the game's own trees, bushes and boulders one by one on the slopes of the horizon (`WOODS` by `WOOD`). When those pictures change, run `far.py` again. Judge the result in the game: there it is brighter and yellower than in the band |
| `light.py`, `bake.cpp` | sky, soft light, light on the ground, openness, sun and shadows: rays through the wood as a density of leaves with solid trunks |

For another stage write a file like `cropton.py`, run the line with its name and folder, and add it to `ROADS` (`finish` is in the meta of `track.pack`, the azimuth in that of `sun.pack`).

Settings that Cropton does not need: `PAVED` (tarmac with puddles and a shallow gutter), `FIT` and `EVEN` (coarse heights: the hillside follows the profile of the road, the steps of the survey are blurred), `GRID` (steep land), `OPEN` (no walls there).

`EDGE` = the wall of plants beside a British forest road (`plants.py: edge`): `verge` metres of open ground, then bramble and straw, then bracken and gorse up to the height of a man; `trees` = distance of the first trunks, `skirts` = share of them with branches down to the ground, `thick` = density, `summer` = green bracken and saplings, `middle` = grass between the wheel tracks. `WASH` = strength of the waves across the road, `DRY` = no water in the ditches. The numbers were found with `glen.py`: a place built after one photograph (Poly Haven, barnaslingan_02) and compared with it from the same height, with the same lens and light. That is the way to do every further country: photograph first, place second, road last. Outside of summer (`summer` missing) the bracken has gone down in patches: stalks of any height lean every way, straw and bramble stand in the gaps.

`Road.light.shade` in `src/world/roads.ts` is the colour of the shade against the traced one. A traced clear sky makes it bluer than any photograph shows it, because a camera balances half of that away. Under a thicket `light.py` lets the light go down to about a twentieth, never to black.

Where people, arrow boards and the cameras of the replay stand the plants are trodden down when the rally is loaded (`Scatter.trample`, called by `People.set`).

`TIERS` is for a road with hairpins, which lies above itself on the same slope. The heights of the map are too coarse there and contradict the road, so `_climb` looks for a profile near the map that keeps to `CLIMB` (flattest and steepest) and leaves a slope that can stand between two legs. `R.legs` are the pieces from hairpin to hairpin; `shape` lets the ground of one leg go over into that of the next (up to 9 m wide), and a place counted from one leg but lying at the other has the height that is there, so mesh, physics, plants and light agree. `WIDE` lets the inside of a hairpin grow wider.

`WOOD = "winter"`: the plants of `south.py` in January: Scots pines, bare grey oaks (the bare birches with another bark), a few that keep their brown leaves, box, straw, rock on the steep banks, and mortared parapets instead of dry stone walls. `SNOW` = height of the snow line on the mountains in the sky.

Arrow boards (`ARROWS`: s, d, way, 1 = for the other direction) stand on the outside of a bend. `roadside` shows the set of the direction that is driven, from the list in the meta of `track.pack`. `node test/arrows.test.ts` compares every board with the road, its side and its face; without pace notes every corner of grade 1 and 2 must have one.

## Cropton: what is real

* The course of the forest road above Spiers House and the heights of the valley side: 60 m up from start to finish, 14 % at the steepest. The direction of the sun on 24 November at 10:11, when the first car started there (stage 49, 13.07 km).
* Changed: 1604 m instead of 13 km; which part of the forest the stage used is a guess; the junction in the middle is rounded to a hairpin of 23 m; two gentle bends of 5 m lie in the last straight.
* Estimates, not checked with photos: 4.7 m of gravel between ditches, ruts of 4.5 cm, what grows in which compartment, how much snow lay there. Trees and plants are those of the film, except the bare birches; bracken and grass are the same shapes in the colours of November.
* The other two stages of this RAC, Dyfi and Redesdale, use the same road the other way round, Dyfi without snow. They lie in Wales and Northumberland and looked different.

The computer driver needs 67 s there and 65 s back on `frost`, 65 and 64 s on `ice` (80 to 84 km/h), without leaving the road.

## Colla di Langan: what is real

* The course of the provincial road from the side of Molini over the pass at about 1100 m, with its hairpin; what is wood and what is open ground (10 m cells of 2020); the mountains around with their heights, the sea where it is in sight; the direction of the sun on 14 October at 10:27, when the first car started there for the second time (stage 40, 19.55 km).
* Changed: 1604 m instead of 19.55 km, and which part is a guess. The heights are known only every 30 m here, so the profile of the road is smoothed over 80 m. A road that joins in the hairpin is left out.
* Estimates, not checked with photos: 5.3 m of tarmac, where stone walls stand, which trees grow where, how wet it was. The colours of the far mountains come from height, slope and noise.
* Monte Bignone is driven on the same road the other way round and dry. It lies 9 km further south and looked different. Radicofani, gravel in Tuscany, has a road of its own, see below.

The computer driver needs 75 s there and 76 s back in the wet, 72 and 73 s in the dry (77 to 80 km/h), without leaving the road.

## Col de Turini: what is real

* The course of the Route du Col de Turini with four hairpins above La Bollène-Vésubie, on a slope that looks south, wood everywhere (10 m cells of 2020), the mountains around with their heights. It belongs to stages 19 and 23 of the Rallye Monte-Carlo 1988, 22 km each, the slowest of the whole rally with 67.75 km/h on the second run ([rally-maps.com](https://www.rally-maps.com/Rallye-Monte-Carlo-1988), [juwra.com](https://www.juwra.com/monte_carlo_1988.html)).
* Taken from the order of the stages of that day (Col de la Madone before, La Couillole after) and not found in writing: the direction from Moulinet over the pass down to La Bollène. So the stage is driven downhill, `back` in the game.
* Changed: 1604 m instead of 22 km. The hairpins are drawn up to 5 m wider than on the map, where the legs nearly touch. The climb is 104 m, the coarse map says about 140 m; between the legs it would have needed walls ten metres high.
* The light is that of 21 January at 11:10, when Sisteron was driven: the sun 22 degrees high in the south-south-east. The Col de Turini itself was driven at 16:39 and at 2:24 at night.
* Estimates, not checked with photos: 6 m of tarmac, where parapets stand, which trees grow where, how much snow lay on which bank, the snow line of the mountains.
* Sisteron is driven on the same road uphill and dry. It lies about 110 km further west and looked different. St Bonnet le Froid, 150 km further north-west again, too.

The computer driver needs 105 s up and 102 s down in the dry, 120 and 117 s on patches of snow (48 to 57 km/h), without leaving the road. Simulated good drivers go off about twice up and four or five times down, against once at the Colla di Langan: it is the hardest road of the game.

## Ota – Evisa: what is real

* The course of the D 84 above the gorge of the Spelunca, 21 bends in 1.6 km, the tightest with a radius of about 17 m, the slope down to the gorge and the mountains up to 27 degrees above the horizon with their heights. It climbs from about 380 to 480 m. Ota – Evisa was a stage of the Tour de Corse 1988, 3 to 6 May; it was dry, on rough tarmac with grit and pine needles ([juwra.com](https://juwra.com/corsica_1988.html), [Motor Sport, June 1988](https://www.motorsportmagazine.com/archive/article/june-1988/61/ford-right-on-corse/)).
* The heights are known every 30 m only, so the profile of the road is evened out between 2 and 9 %. The hour of the stage is not known: the sun stands as on an afternoon in May. Which way it was driven is taken from its name.
* Estimates: 5.4 m of tarmac, the stone parapets, where trees, scrub (maquis) and red granite stand, the colours. Nothing was compared with photographs of 1988. Holm oaks are the olives of `veg/trees.pack` in darker green (`Road.trees` loads that file), the scrub is made of the shrubs of the film (`WARM` in `south.py`).
* Petreto – Aullène is driven on the same road downhill; in truth it lies about 50 km further south. Moltifao – Pioggiola too, about 30 km further north-east.

The computer driver needs 89 s up and 85 s down in the dry. New settings: `WOOD = "maquis"`, `ROCK` (colour of the rock in the painted mountains) and `EYE` (from where on the road they are seen, and how near they begin). `python3 ground.py slim` makes the `road.pack` of an older road a third smaller.

## Tarzan: what is real

* The course of 1.6 km of the mountain road between Zacharaki and Palaia Giannitsou, north of Mount Tymfristos, 1060 to 1110 m high, the forest (land cover of 2020) and the mountains around. The stage is named after a hermit whose hut stood beside the road; the rally has come here since 1975 ([protothema.gr](https://en.protothema.gr/2024/09/06/off-roading-in-the-special-stages-of-tarzan-and-eleftherochori-at-the-eko-acropolis-rally/)). That article gives the two ends of the stage, not its course: that it used this road is concluded from the map.
* The heights are known every 30 m only. The hour of the stage is not known: the sun stands as on an afternoon at the end of May.
* Estimates: 6 m of earth and stones, the mixture of firs, oaks and pines, boulders, straw, colours. Nothing was compared with photographs of 1988. The firs are the spruces of the film, the oaks the olives of `veg/trees.pack`.
* Outside the bends and behind them trees and rocks keep 4 to 8 m away from the road (`room` in `south.py`). Without that, simulated good drivers had to be put back on the road about three times per stage, now 1.4 times up and 2.2 times down.
* Gardiki is driven on the same road downhill; Stiri too, at night.

The computer driver needs 97 s both ways on stones. New settings: `WOOD = "firs"`, and `Road.light.parched`: how far the moss on stones and trunks has dried up. `DRY = 1` keeps water out of the ditches.

## El Cóndor: what is real

* The course of 1.6 km of the old road over the Sierras Grandes between Copina and El Cóndor, 1860 to 1900 m high, with one hairpin, the bare land (shrub, grass and rock in the land cover of 2020, no forest) and the mountains around with their heights. The road was built from 1915 to 1918, planned five or six metres wide, and belonged to the Rally Argentina for years ([Wikipedia](https://en.wikipedia.org/wiki/Hanging_Bridges_Trail)). In 1988 a stage "El Condor – Bifurcacion Ruta" was the longest of the rally with 29.57 km ([juwra.com](https://www.juwra.com/argentina_1988.html)).
* That this stage came down this road is concluded from its name and from the map, so it is driven downhill, `back` in the game. The suspension bridges for which the road is known are left out.
* The heights are known every 30 m only. The hour and the weather of the stage are not known: the sun stands in the north as late on a clear morning in August. Before this road the stage had fog, which a road of its own cannot show yet.
* Estimates: 5.4 m of crushed granite, the tussocks of pale grass, where granite lies, the few low trees, all colours. Nothing was compared with photographs of 1988.
* Cuchilla Nevada is driven on the same road uphill; the real one started at Los Mataderos, its course was not found out. Ascochinga is driven on it too, on gravel.

The computer driver needs 95 s up and 91 s down on stones. New settings: `WOOD = "pampa"` (planted by `pampa` in `south.py`) and `HILLS`, the two colours of grass on the painted mountains.

## Leustu: what is real

* The course of 1.6 km of the gravel road Leustuntie west of Korpilahti, forest and then fields (land cover of 2020), the heights. Leustu was stage 14 of the 1000 Lakes Rally 1988, 23.22 km, won by Markku Alén with 100.2 km/h ([juwra.com](https://juwra.com/finland_1988_stage_winners.html)). That the stage used this road is concluded from the name; a stage Leustu is driven to this day.
* North of 60 degrees the open heights are those of the tree tops. `python fetch.py bare` takes the trees away, a metre on average and up to about ten beside the road, so crests and dips are where they are on the map, but how sharp they are is an estimate. The road rises and falls by at most 11 %.
* The direction and the hour are not known: it is driven northwards, in the sun of an afternoon at the end of August.
* Estimates: 5.8 m of fine gravel, the mixture of spruces, pines and birches, what grows on the verge, all colours. Nothing was compared with photographs of 1988.
* Surkee is driven on the same road southwards; the real stage lay elsewhere. Konivuori too.

The computer driver needs 60 s both ways (96 km/h). New settings: `WOOD = "taiga"` (planted by `taiga` in `south.py`) and `CRESTS` (smaller numbers keep sharper crests, `core.py`).

## Fafe, Lameirinha: what is real

* The course of 1.6 km of a gravel track in the hills north-east of Fafe, 630 to 740 m high, the bare land with scrub on both sides (land cover of 2020), the mountains around with their heights.
* Not found out: whether the stage of 1988 used just this track, and the exact place of its famous jump. So there is no jump that is not in the map.
* The heights are known every 30 m only. The hour of the stage is not known: the sun stands as on a morning at the beginning of March.
* Estimates: 5.8 m of sandy gravel, where gorse, heather, bracken and granite stand, the few pines, all colours. Nothing was compared with photographs of 1988.
* Arganil is driven on the same road uphill, on frozen gravel; it lies about 150 km further south, in higher and more wooded mountains. Estoril has a road of its own, see Lagoa Azul.

The computer driver needs 85 s up and 80 s down on gravel, 94 and 88 s on frozen gravel. New setting: `WOOD = "mato"` (planted by `mato` in `south.py`).

## Finntorp: what is real

* The course of 1.6 km of a gravel road south of Finntorp in western Värmland, forest on both sides all the way (land cover of 2020), the heights between 149 and 174 m.
* Not found out: which of the places called Finntorp in Värmland the stage was named after. This one is a choice, and so are the direction and the hour: southwards, at the beginning of February.
* The winter had little snow, and the ice was so thin that the studs went through to the gravel ([Motor Sport, March 1988](https://www.motorsportmagazine.com/archive/article/march-1988/18/rally-review-86-march-1988/)), which also speaks of dark clouds. So the snow in the wood has holes and the wheel tracks are worn.
* The heights are known every 30 m only. Estimates: 5.6 m of road, the mixture of spruces, pines and bare birches, all colours. Nothing was compared with photographs of 1988.
* Sågfallet is driven on the same road northwards; the real stage lay elsewhere. Mangen is driven on it at night.

The computer driver needs 67 s both ways on thin ice. An earlier choice, 640 m further south, had three bends of 40 m on a bank where every simulated driver went off. New setting: `WOOD = "vinter"` (`taiga` in `south.py` without leaves and berries) and `GREY` (closed clouds instead of the clear sky, `light.py`; the sun then has next to no `power`).

## Wedekind: what is real

* The course of 1.6 km of the C-Line, the gravel road along the ridge of Capitol State Forest west of Olympia, close to the place called Wedekind, 580 to 650 m high, and the forest on both sides all the way (land cover of 2020). The heights come from the survey of the United States and are finer than those of the other roads abroad.
* Larch Mountain (SS4 and SS12, 18.57 km) and Wedekind (SS8 and SS10, 18.78 km) were stages of the Olympus Rally 1988 ([juwra.com](https://juwra.com/olympus_rally_1988_itinerary.html)). That they lay in this forest follows from the names; whether they used this very piece, and which way, is not known.
* No report about the weather was found: closed clouds are an estimate. So are 6.2 m of crushed basalt, tall firs with alders, ferns and stumps from the first felling, all colours. Nothing was compared with photographs of 1988.
* Spider Lake is driven on the same road at night; the real one lay further north, near Shelton.

New setting: `WOOD = "douglas"` (planted by `douglas` in `south.py`).

## Motu Road: what is real

* The course of 1.6 km of the lower part of Motu Road in the bush of the East Cape, about 60 m above the sea, and the forest on both sides (land cover of 2020). The stage Motu Road of the Rally of New Zealand 1988 has its name; whether it used this very piece is not known.
* A piece 2 km further up, with 35 bends, was tried first: simulated people left the road two to four times there.
* Estimates: closed clouds in July, 5.4 m of grey gravel, tall evergreen trees over tree ferns, all colours. Rotoehu Forest and Mahoe Road are driven on the same road; the real ones lay elsewhere.
* The tree ferns are a trunk made by `birch.py` with a photographed fern on it (`ponga`, `crown`). New setting: `WOOD = "bush"`.

## Radicofani: what is real

* The course of 1.6 km of a white road west of Radicofani, from the ridge down towards the Via Cassia, 680 to 545 m, the heights every 30 m, and where oak wood, scrub and fields lie (land cover of 2020). Radicofani was stage 26 and 33 of the Rallye Sanremo 1988, 9.57 km ([rally-maps.com](https://www.rally-maps.com/Rallye-Sanremo-1988)); whether it used this very road is not known.
* Estimates: a clear afternoon in October, 5.4 m of pale gravel, the plants, all colours. New setting: `WOOD = "crete"`.

## Lagoa Azul: what is real

* The course of 1.6 km of the Estrada da Lagoa Azul in the hills of Sintra above Estoril, 135 to 210 m, the heights, the forest on both sides (land cover of 2020). It is the road of the tarmac stage Estoril here; whether the Rallye de Portugal of 1988 used it is not known.
* Estimates: a clear morning in March, 5.8 m of rough tarmac, walls, plants, all colours. New setting: `WOOD = "sintra"`, the scrub of Corsica in greener colours and with ferns.

## Suswa: what is real

* The course of 1.6 km of the Mt. Suswa Road in the Rift Valley, about 1580 m high, the heights and mountains, scrub and bare ground around (land cover of 2020). Which roads the Safari of 1988 took near Suswa is not known.
* Estimates: a clear morning in April, 6 m of murram, grass, thorn trees, all colours. Taita Hills (300 km further south-east) and Nanyuki (north of Nairobi, below Mount Kenya) are driven on the same road, Nanyuki in rain as *Motor Sport* reported. New setting: `WOOD = "savanna"`.

## Aké-Béfiat: what is real

* The course of 1.6 km of a laterite road 5 km south of Aké-Béfiat, north-west of Abidjan, 25 to 40 m above the sea, and the forest and plantations on both sides (land cover of 2020). The stage Aka Befiat has the name of the village; whether it used this very road is not known.
* Estimates: a hazy morning in September, 5.6 m of road, all plants and colours. La Dijibi and Soungassi (there is a village of that name 120 km further north) are driven on the same road. New setting: `WOOD = "selva"`, the bush of New Zealand without tree ferns and with tall grass.
