# Plants, trees, dead wood, stones

`public/assets/veg/`: the 80 plants of the film as real triangles with colours in the vertices, in three to five levels of detail, and pictures (impostors) of everything that is taller than a knee. Trunks, thicker branches, moss, stones, fallen leaves and the coarsest level of the trees are still plain triangles.

**Leaves are photographs since December 2026** (`pipeline/photo`): `twig_base.avif` and `twig_nrm.avif` hold 4 x 8 pictures of twigs, fronds and tufts, put together from single photographed leaves (Poly Haven, CC0). `cards.py` takes the old leaf triangles of `veg.pack`, gathers them into clouds and puts a card in the place of each: parts with `mat: "card"`, drawn by `card_vertex` / `card_fragment`. Place, colour, sky visibility and translucency come from the old leaves, so seasons and countries work as before; the picture is a factor to that colour (mean 1, neutral grey). Order of the steps:

```
node pipeline/photo/unpack.mjs OLD_VEG.pack WORK          (the pack before the cards, git show 208255a:public/assets/veg/veg.pack; the old imp_*.avif go to WORK/old_base.avif, old_nrm.avif, old_ao.avif)
g++ -O3 -march=native -o WORK/shoot pipeline/photo/shoot.cpp
python pipeline/photo/twigs.py SOURCES TWIGS
python pipeline/photo/cards.py TWIGS WORK
node pipeline/lib/squeeze.mjs WORK/veg.raw public/assets/veg/veg.pack      then copy WORK/imp_*.avif and TWIGS/twig_*.avif
```

Grass is drawn blade by blade into the pictures (`Twig.blade`, `tuft`): thin, bent, old ones between new ones, some with flower heads. What used to be cushions of moss (`moss_*`) are low mats of old grass, fallen leaves (`leaves_*`, `leaf_*`) are single photographed leaves, more than half of them brown (`fallen`).

Bracken (`Twig: bracken`) is feathered twice: small fronds put together from the photographed fern stand left and right of a stalk, the longest ones low down; light shows between them, and the whole leaf hangs over in an arch. `gorse_*`, `bramble_*` and `brake_*` of the roads made by `pipeline/tracks` are heather, blueberry and bracken of the film, larger and in other colours (`birch.py`).

The ground between the tufts is closed by a layer of old blades lying on each other: `pipeline/photo/thatch.py` draws it (2 x 2 m, no seam) into the layer "turf" of `stage/tex/tile_c.avif` and `tile_n.avif`, `land.wgsl` lays it over turf and moss up to the gravel. All roads that use the tiles of the stage get it.

Three things keep cards from looking like cards (`card_fragment`): one that is seen from its edge disappears, the foot of a tuft lies in the shade (`foot`), and every plant has its own brightness. `worn` puts scars and lichen on trunks near the camera. Frost lies on what is low; needles stay green until there is real snow (`snowed`).

Colours were measured in photographs of road sides: sunlit grass about 111,130,77 to 151,151,87 of 255 (saturation .40 to .43), half shade .52 to .55. Fresh green looks right in the editor and wrong beside a photograph.

What follows describes the plants before that step.

## Reading `veg.pack`
Format as in ASSETS.md, plus:
* `variants[n].lods`: small plants, sticks, stones, logs, stumps have **5 levels** (`until` = 6 / 13 / 28 / 55 m, the last one 1 ... 24 triangles for everything beyond) and no impostor; single leaves and root plates 3 levels. Trees, shrubs, saplings, boulders have 3 levels: near, middle (up to 45 m) and a very simple one for shadows, mirror and cube; in the main view the impostor follows directly after the middle level. Boulders show all three (12 / 30 / 60 m) before their impostor. The distances hold for 1920 px and 66 degrees; for a longer lens multiply them with tan(half opening) / tan(33 deg).
* `variants[n].impostor` = index into `impostors[]` or null. `impostorPages` pages of 2048 x 2048 are stacked in the `imp_*.avif` files.
* `variants[n].far` = metres at which the plant is about two pixels high; `thin` > 0: from this distance on only the share `thin / d` of the instances is needed, the others 1.07 x sqrt(d / thin) larger (keeps the covered area).
* `variants[n].vary` = `{tint0, tint1, bright}`: colour of an instance = vertex colour x mix(tint0, tint1, r1) x mix(bright[0], bright[1], r2), r1 and r2 random 0..1 per instance (the film shifts its colour ramps per instance). The tints also hold the measured tone of the forest, see below.
* Vertices of `bark`, `rock`, `wood`: the vertex colour is a **factor**: base colour = texture x colour (linear) x `barkGain` (2). Byte 11 holds the texture layer (low 3 bits) and the weight of a second layer (high 5 bits / 31): `barkSecond[layer]`, read at uv x (tile of the first / tile of the second layer). So birch trunks turn black at the foot, logs and stones carry moss.
* `bark_nrm.avif`: RGB = normal in the direction of the stored uv, A = height 0..1.

## Light: what the numbers in the pack are fitted to
Everything that happens inside one plant is in the pack: own sky visibility, strength and colour of the light through leaves, light that is scattered several times. A shader multiplies nothing on top of it. E(n) = irradiance / pi of the surroundings (`ambient_eval`), S(n) its soft form (`soft_eval`), v = direction to the viewer, x, y = `env_brdf`:
* leaf: `d = dot(N, v); w = clamp(.5 + 2.5 d, 0, 1); near = mix(E(-N), E(N), w); far = mix(E(N), E(-N), w)`, colour = `(base * ((1 - trans) * near + trans * (1.45, 1.38, .80) * far) + E(reflect(-v, N)) * (.034 x + y) * .85) * vis`. The two sides of a leaf are never flipped or bent to the viewer, else the wet gloss gets 2.6 times too strong.
* bark, wood, stone: `(base * S(n) + S(normalize(mix(reflect(-v, n), n, rough^2))) * (.028 x + y) * .80) * vis`
* impostor: `(base * ((1 - trans) * S(n) + trans * tint * S(-n)) + S(reflect(-v, n)) * (.034 x + y) * .80) * vis`. Alpha is the true coverage: with temporal anti-aliasing discard with `alpha < noise`; for a plain test use `impostors[i].cut[mip level]`, thresholds that keep the covered area.

Two corrections in `build.py` come from the frames of the film itself, not from the single plant: `AMONG` (neighbours take light away and colour the rest, film / game per kind) goes into `vary`, `MIDST` (the game reads the light of a tree at its trunk, the darkest place of its crown) into the visibility of some levels.

## How it is made
`pipeline/veg/` runs the plant generators of the film scene in plain Python (`film.py`; nothing is copied, plant tables, colour ramps and gains are read from the film's files) and takes their elements: leaves, needles, blades, twigs, trunks. The target is **the plant as the cockpit shot of the film shows it** (`film.shown`: the level `mid`, or `far` where there is no `mid`), not the finest level of the film.

1. `trace.py` (Blender): sky visibility on both sides of every leaf of this plant, alone on open ground.
2. `truth.py` (Blender): Cycles pictures of the same plant under the film's closed sky, orthographic from nine sides and in perspective at the distances where the levels change. They are the truth for size, colour and light.
3. `plants.py`: which elements a level gets, how many, in which shape. Level 0 = the shown plant piece by piece. Levels 1 and 2 keep a part of the same elements (each level a part of the one before, chosen by what can be seen, evenly spread), enlarge them until the level covers as much as the film's plant in every height band, and give each of them the mean colour of the elements it stands for. Levels 3 and 4 = **cards**: the visible points of the plant are gathered into clusters, each becomes one triangle with the length, breadth, area and corner colours of its cluster.
4. `build.py`: number of triangles by size on the screen (one for 8 covered pixels at the near end of levels 1 and 2, for 5 in level 3 and for heather and tall grass, 8 ... 20 triangles in level 4). Then colour, light and gloss of each level are fitted per height band and kind of surface to the Cycles pictures with exactly the formulas above; one last factor makes the mean light of the whole plant right.
5. `solids.py`: trunks, logs, stumps, stones, moss beds with textures (`bark.py`).
6. `impostor.py`: eight pictures per plant from the shown plant, fitted in the same way.

```
export FILM_DIR=... BUILD_DIR=...          # film project, folder for intermediate files; needs numpy, scipy, pillow
python pipeline/veg/bark.py
blender -b --python pipeline/veg/trace.py -- part=0/1
python pipeline/veg/truth.py views; blender -b --python pipeline/veg/truth.py -- render; python pipeline/veg/truth.py collect
python pipeline/veg/impostor.py make && python pipeline/veg/impostor.py pack
python pipeline/veg/build.py make && python pipeline/veg/build.py pack      # VEG_OUT=folder: write somewhere else first
```
One plant takes 5 ... 60 s on one core. `make` takes names or kinds: `build.py make fern_a birch`.

## Proof
* `look.py out.png birch_a fern_b`: film (Cycles) and levels side by side with the formulas of the shader, same camera, at the distances where the levels change, with the ratios of covered area and light. `look.py out.png field heather d=55 lod=3,4`: a field of plants with two levels, difference of the mean picture.
* `test/veg.html`: the same with the game's own renderer, an open place under the closed sky (`?set=trees&lod=all`, `?proof=fern_a`; the Cycles pictures for it: `truth.py export`). Measured there for short grass, fern, birch, shrub at every distance: covered area .94 ... 1.12 of the film, light .94 ... 1.17; boulders .81 ... 1.09, as impostors 1.10 ... 1.47 (too bright).
* Known: from 6 m on short grass has visibly broader blades than the film when it stands alone; heather is closer to the film when levels 1 and 2 are cards too (`far[0]` in `floor_recipe`).
* `node tools/plants.mjs "/?film=270"`: triangles per level in a frame of the game.

## Trees of the south

`pipeline/photo/trees.py` grows umbrella pine (`pinea_*`), olive (`olive_*`), umbrella thorn (`acacia_*`) and rain forest (`jungle_*`), five of each, into `public/assets/veg/trees.pack`. Pines, olives and thorns wear the plates of the photographed pine bark (layer 4 of `bark_base.avif`), forest giants the grey one with lichen (layer 2): the factor in `KINDS` turns it into the colour of the tree, 1 at most. Their twigs are rows 9 and 10 of the page (`pipeline/photo/cards.py`: `ROWS`, the same number stands in `scatter_shade.wgsl`). They have three levels, up to 16, 36 and 80 m; beyond that they are pictures like the other trees, all twenty on one page of their own (`south_base.avif`, `south_nrm.avif`, `south_ao.avif`), which the game puts behind the pages of `imp_*.avif`. `trees.py` makes the page too, with `pipeline/photo/shoot.cpp`.

**Broad-leaved trees are grown.** `pipeline/photo/broad.py` makes all birches, rowans, bushes and saplings of `veg.pack` and all oaks (`olive_c`), holm oaks (`olive_a`, `olive_e`), olives (`olive_b`, `olive_d`), umbrella thorns, forest giants and alders (`alder_*`, also the chestnuts of Liguria) of `trees.pack`; of `trees.py` only the umbrella pines are left. A crown is a cloud of places that want light, in heaps with air between them; branches grow towards them (space colonisation), every branch is as thick as what it carries, and shoots drawn by `pipeline/photo/shoots.py` sit where the thin wood ends. `SHAPES` holds the numbers of a species. How much sky a shoot sees is measured through all the others, and its normal is the way out of the leaves, not its own: in `scatter_shade.wgsl` (`broad`) the crown turns to the light as a whole, and `shoot.cpp` (layer 101) does the same for the pictures of the distance, so that near and far trees have the same light. Names, heights, breadths and mean colours of the old plants stayed: roads, baked shadows and tints need no new run, and a road takes an alder for a birch just with another `of`.

    python pipeline/photo/shoots.py SOURCES TWIGS OUT       # twigs.npz, twig_base.avif, twig_nrm.avif
    node pipeline/tracks/unpack.mjs veg.pack WORK/veg.raw0  # and trees.pack; copy imp_*.avif to WORK/old_*.avif, bark.bin (cards.py) and shoot into WORK
    python pipeline/photo/broad.py OUT WORK                 # 2 minutes, then squeeze.mjs for veg.raw and trees.raw

Learnt from three rounds of judges: leaves in rows along a twig melt into fingers and the tree looks like a fern, so `shoot()` puts them on stalks (`loose`) and leaves some out (`miss`); some heaps stay behind the outline (`ragged`), else the crown is an egg; the lower trunk of a birch is kept free (`clear`) and goes on to the top, brown where it is thin. Bare trees (`pipeline/tracks/birch.py`, into finished roads with `rebare.py`) have lines for twigs, which `leaf_vertex` turns to the viewer and never draws thinner than a pixel; a cover under one half does not survive the smoothing over time. A new name for a tree belongs into `GROWS` of `scatter.ts`: without it the picture of the distance is taken for a rock and turns grey.

`Land.trees` in `src/world/lands.ts` says which of them a country has; `Scatter.trees()` then puts them where the film has spruces and pines, and birches. Their size follows a slow wave over the land, so old and young ones stand in groups; bushes become young trees of the same kind (beside umbrella pines young olives, as in the maquis), stumps and logs become stones, because the car can hit them. They are loaded on the road of the film only; a road of its own names the variants in its `scatter.pack` and has to load the file as well.

**Edge of the wood.** A rain forest and the maquis are closed down to the ground beside a road. `Scatter.trees()` turns about four of five plants 4.6 to 9.5 m from the middle of the road, and half of them up to 13 m, into young crowns sunk into the ground (`hedge`; they make room for people, see `trample`). `wood_dark` (`ambient.wgsl`) then takes light away behind that edge, where the wood of the film is too open.

**No trunk is upright.** `Scatter.lean()` tilts every tree with a trunk while loading, on all roads. The amounts were read off a photograph of a planted wood in Ireland (Poly Haven, barnaslingan_02, 36 trunks): six of seven within 1.5 degrees, the seventh four to six. Beside the road they lean towards the light, on a slope a little downhill, broad-leaved trees 1.7 times as much. The four bits per axis hold the root of the angle for these (a negative step in `Variant.misc.w`). The foot stays, so a car hits a tree where it stands: at the height of the bumper even the most crooked one is less than 10 cm aside. The baked shadows are those of upright trees.

Open country (`Land.open`) ends at real mountains: `sky/horizon.avif`, a photograph all around (`pipeline/photo/horizon.py`, two panoramas of Poly Haven, CC0), put into the pass `sky` (`passes.wgsl`) and turned so that its sun stands at the sun of the stage. One picture of 8192 x 512, 4 MB on the graphics card, one read per pixel of the sky below 11 degrees. Before that the sky showed under the last trees. Clear skies have fair weather clouds (`clouds`), other ones in every country; the light does not know of them. Beyond the last tufts the ground keeps their pattern (`land.wgsl`).

Packs of the roads hold copies of plants (`*_dead`) with places on the page of twigs. When the page changes, every road with such copies has to be made again (`pipeline/tracks/all.sh`); `birch.py` now unpacks `veg.pack` anew when it is newer than its copy.

Speed: broad-leaved crowns (`BROAD` in src/render/scatter.ts) change to the next level of detail at 75 % of the distance written in the pack, and the reflections in the car (`cube` in probes.ts) take the picture of a tree instead of its simplest shape. Without that the grown trees cost a fifth more time per frame than the ones before them.

`pipeline/photo/stubs.py` gives the trunks of spruces and pines dead branches and stubs (usage at its head). It changes `spruce_*` and `pine_*` only and can follow any other change of `veg.pack`; start from a pack without stubs.
