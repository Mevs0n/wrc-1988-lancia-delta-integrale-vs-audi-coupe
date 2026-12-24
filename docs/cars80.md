# The cars of the eighties

Besides the VARG R4 of the film there are cars after real ones: fourteen cars of the rallies of 1988 and the Audi quattro of 1983. *Settings → Car* chooses, `?drive=<id>` does it for one visit; in the championship every team gets the car it really had in that rally. The page loads again after a change, because bodywork, seat, sound and physics belong to the start.

| id | Car | Engine | Power | Mass | Drive front : rear | Gears |
|---|---|---|---|---|---|---|
| `delta` | Lancia Delta HF Integrale | 2.0 l, 4 cyl., turbo | 290 hp | 1120 kg | 47 : 53 | 6 |
| `hf4wd` | Lancia Delta HF 4WD (Monte Carlo, Sweden) | 2.0 l, 4 cyl., turbo | 265 hp | 1130 kg | 56 : 44 | 5 |
| `coupe` | Audi Coupé Quattro | 2.2 l, 5 cyl. | 200 hp | 1138 kg | 50 : 50 | 5 |
| `sierra` | Ford Sierra RS Cosworth | 2.0 l, 4 cyl., turbo | 300 hp | 1180 kg | rear | 5 |
| `xr4x4` | Ford Sierra XR4x4 (Sweden, New Zealand) | 2.8 l, V6 | 220 hp | 1200 kg | 34 : 66 | 5 |
| `m3` | BMW M3 | 2.3 l, 4 cyl. | 285 hp | 1060 kg | rear | 5 |
| `mazda` | Mazda 323 4WD | 1.6 l, 4 cyl., turbo | 250 hp | 1100 kg | 50 : 50 | 5 |
| `celica` | Toyota Celica GT-Four | 2.0 l, 4 cyl., turbo | 295 hp | 1100 kg | 50 : 50 | 6 |
| `supra` | Toyota Supra Turbo (until Corsica) | 3.0 l, 6 cyl., turbo | 295 hp | 1350 kg | rear | 5 |
| `golf` | Volkswagen Golf GTI 16V | 1.8 l, 4 cyl. | 185 hp | 930 kg | front | 5 |
| `kadett` | Opel Kadett GSI 16V | 2.0 l, 4 cyl. | 205 hp | 960 kg | front | 5 |
| `renault` | Renault 11 Turbo | 1.4 l, 4 cyl., turbo | 185 hp | 930 kg | front | 5 |
| `nissan` | Nissan 200SX | 3.0 l, V6 | 230 hp | 1170 kg | rear | 5 |
| `subaru` | Subaru RX Turbo | 1.8 l, flat 4, turbo | 200 hp | 1130 kg | 50 : 50 | 5 |
| `quattro` | Audi quattro, 1983 | 2.1 l, 5 cyl., turbo | 340 hp | 1128 kg | 50 : 50 | 5 |

**From sources:** displacement, power and mass of the [Delta](https://www.ultimatecarpage.com/spec/7315/Lancia-Delta-HF-Integrale-Group-A.html), the [M3](https://www.ultimatecarpage.com/spec/3281/BMW-M3-Group-A.html) (300 bhp at best, here 285, 960 kg without crew, five gears) and the [quattro](https://www.ultimatecarpage.com/car/6015/Audi-Quattro-A2-Group-B.html); drive split of the [Celica](https://supercarnostalgia.com/blog/toyota-celica-st165-gt-four), its [power, torque and six gears](https://juwra.com/toyota_celica_st165.html); power and mass of the [Sierra](https://juwra.com/ford_sierra_cosworth.html) (300 hp, 1175 kg) and mass of the [Supra](https://juwra.com/toyota_supra.html) (1350 kg; that page gives the engine without turbo, 290 hp, the lists of 1988 say Supra Turbo); [XR4x4](https://passionford.com/forum/ford-xr-range/276174-sierra-xr4x4-rallycar-info-here-please.html) (220 hp, 276 N m, 1200 kg, from a forum) and [where it drove](https://www.juwra.com/sweden_1988_results.html); drive split of the [Mazda](https://www.motorsportmagazine.com/archive/article/april-1989/37/model-323-turbo-4x4); who drove what where: [season of 1988](https://en.wikipedia.org/wiki/1988_World_Rally_Championship).
**Estimates:** power and mass of the others in rally trim, every torque curve, gear ratio, spring, moment of inertia, and the drive split of both Lancias. The masses are without crew, except the estimate for the M3 (960 kg in the source). The long gears of the Golf follow the close box that was [homologated later for the Golf GTI 16V](https://historicdb.fia.com/sites/default/files/car_attachment/1601049001/homologation_form_number_5483_group_a.pdf) (1.238 in fifth), shortened for this road.

## What else belongs to a car

- **Gear lever.** Period cars have no paddles: the driver lifts, the right hand goes to the lever, a change up takes about 0.25 s without drive (`change` in `src/physics/params.ts`; the VARG 78 ms). `src/render/reach.ts` moves arm and lever.
- **Seat** (`public/assets/car/period`): a wheel without buttons and shift lights, plain helmet and suit without the invented brands; colours of the team in `public/assets/car/suits` (`suits.py`, `suitOf` in `src/render/car.ts`; guessed from the paint of the cars). Cabins with round instruments: [car_inside.md](car_inside.md).
- **Co-driver** (`mate.pack`): on the right seat with the book of notes. Seen from outside and from the cabin.
- **Sound**: orders of four, five or six cylinders, turbo and blow-off valve only where there is one, no ignition cut at the change, the burble of the flat four in the Subaru (`Kind` in `src/audio/engine.ts`).

- **Start number**: door and roof are painted without one; the game writes it on the picture at load time and again before every stage of the championship (`Car.number`, `Course.number`). `start` in the pack says where.

## Files

`public/assets/car/<id>/exterior*` has the format of `car/exterior*` ([ASSETS.md](ASSETS.md)). `pipeline/cars80/`: `real.py` = the Lancias, from a finished model with a free licence ([CREDITS.md](../CREDITS.md)): takes the parts out of the author's file, leaves out what is later than 1988, builds grille and wheels; `field.py` = both Audis and the M3 in the same way (`glb.mjs` opens the files), with cage, dashboard, lamp bowls and a sheet on the doors for the start number; `drawn.py` = the ten others, drawn from numbers on the smooth skin of `skin.py`, `shape.py` = wheels, mirrors and small parts for all of them, `paint.py` = livery, gaps and mud, `build.py` = atlas, light and pack, `cabin.py` = the seat, `dash.py` = toggle switches in place of the keys with pictures, and the triangles of the driver that are left out (helmet straps, neck brace; `cut.pack`), `mate.py` = the co-driver, `unpack.ts` = makes packs readable for Python. It needs Python with `bpy`, numpy, scipy and Pillow, no film project:

```sh
python pipeline/cars80/build.py delta out/delta size=4096 prt=1024 spp=20              # light=0 paints again and keeps the light; about 7 minutes on one core
python pipeline/cars80/hero.py raw out/delta/exterior.raw.pack      # closes the bonnet as seen from the seats, the wheel houses and the slots; raw/<inside>/cabin.raw.pack comes from pipeline/lib/unsqueeze.mjs
node pipeline/lib/squeeze.mjs out/delta/exterior.raw.pack out/delta/exterior.pack      # then copy exterior.pack and *.avif to public/assets/car/delta
```

Look at a car: `/test/car_out.html?sets=exterior&dir=/assets/car/delta&cam=34`. Figures and a whole stage with the computer: `node test/cars.test.ts [id …]`.

## Known limits

- The wheelbase is that of the real car, in the physics and in the picture (2.40 to 2.61 m; from sources: [Celica 2525](https://www.carwhere.com/marques/toyota/celica-gt-four), [Audi 2524](https://en.wikipedia.org/wiki/Audi_Quattro), [Sierra 2610, here 2608](https://motor-car.net/ford-eu/item/11083-sierra-rs-cosworth), [E30 2570, M3 here 2562](https://en.wikipedia.org/wiki/BMW_3_Series_(E30)); the others are the usual catalogue figures, not checked again). The Delta keeps the 2.46 m of the VARG (really 2.48), because the times of the rivals are measured with it. The track is the same for all; dust and spray start up to 7 cm from the real wheel.
- Seen from outside, each car except the VARG has dashboard, cage and screen of its own in its pack (`whole`, `inner()` in `src/render/cabin.ts`); `src/render/forms.ts` therefore bends nothing for them. The shared cabin and the raindrops on the screen are only drawn from the seat, where there are three dashboards (`insideOf` in `src/render/car.ts`): Delta, Audi Coupé, one for the rest. The frame of the windscreen and its rain are the same in every car.
- Audi Coupe and quattro share one shell, as the real ones did: for the Coupe `field.py` takes the blisters off the wings, joins the twin lamps to one and makes bumpers and tail spoiler black. The lamp clusters at the back are those of the quattro of 1980 on both.
- Lamps that come up (Celica, Supra, Nissan) are the node `popup`: up in the rain, at dusk and at night, by day under the closed bonnet (`lids` in `src/render/cabin.ts`). The test page shows them shut with `&lids=0`. On all other cars `popup` is a row of four long-range lamps on a bar (`night_lamps` in `shape.py`), which the car carries only on night stages. From memory, like the front number plates.
- `fair()` in `shape.py` lays one smooth sheet through sides and bonnet of the finished models, whose coarse triangles made broken reflections; `soft_normals()` lets creases fade out.
- Every car has a far level of about 20 000 triangles, from 14 m and for the shadow (`far` in `real.py`, `field.py` and `drawn.py`).
- Lamps (`lamp80` in `src/render/wgsl/car.wgsl`): a bowl of the model is a mirror that shows the land in front of the car; on a plain lens the normal map holds the place on the pane (`tilt` in `paint.py`), and the shader follows the look through the ribbed glass into a parabola with a bulb. On a dry bright day the front lamps are off (`LIT` in `src/app/frame.ts`). The normal map of a bowl holds the same place between axis and rim: dark ring round the bulb, bezel.
- Clear coat (`car_shade`): sharp mirror of the cube around the car, stronger at a flat angle, dull where dirt lies, smooth again in the rain. White stays white in the shade (light of the sky made neutral), bent sheet reads the mirror softer so that it does not ripple, black trim hardly shines in the sun, at night the lit road ahead (`NIGHT_ROAD`) lights nose and bonnet. Mud ends at an edge (`dirty()`).
- Tail lamps have rows, small prisms and a dark border between the chambers (`ribbed` in `car.wgsl`); on the drawn cars the joints of the tailgate stop at the lamp and a black frame (`RIM_L`) goes round it. Rain on paint: the wet coat is darker and carries more of the sky, uncoated parts go dark.
- `pipeline/cars80/look.py CAR` draws the view from the driver's eyes and counts dark scraps of the bonnet that stand over the scuttle (limit 260). `hero.py` gives such scraps to the scuttle (vertex flag 200) in their place, because taking them out opens holes. After a change of the shape run it beside `node test/holes.test.ts`.
- `sill()` in `hero.py` hangs a dark strip from the lower edge of the windscreen, the rubber as the driver sees it. It closes the corners, where bonnet and scuttle end in steps. In the middle it leaves .016 (as a slope from the eye) of the bonnet in sight, towards the pillars it climbs.
- Names of the makers (quattro, mazda, SUBARU, NISSAN, TOYOTA, RENAULT, OPEL) are strokes of even width from `names.py`, drawn from memory; everything else on the badges is a font. The Renault lozenge is one line that runs inwards three and a half times.
- Registration plates (`PLATES` in `paint.py`) follow the rules of their land in 1988: form, colours, letters that were allowed. The numbers are invented, only `TO 34758H` stood on a Delta of 1988. That Mazda is Belgian, Nissan and Subaru are Kenyan, Sierra and Renault are French is an assumption.
- The ten cars of which no free model could be found are drawn (`drawn.py` on `skin.py`): outline from the side, from above and across in metres of the road car, joined to one skin with round edges (a distance field). Panes, joints, lamps, grille and bumpers are then cut out of this skin along exact lines, so a pane or lens is a piece of the sheet itself, and the normals come from the field, not from the triangles. A new car is one call of `build()`. Proportions come from the published length, width, height and wheelbase and from knowing the cars, not from measured drawings. The lattice rims of the Sierra and the Nissan are those of the M3 model. `shape.py` keeps wheels, mirrors, lamps that rise and other small parts.
- Badges of the makers (`emblems.py`): raised roundels, ovals, shields and letters on nose, grille and tail, as on the cars of 1988; the Japanese makers had their names there, their signs of today came later. Which badge sits where is in the list `CARS`; places are from memory, not measured. The letters of Ford use Playball, plates and some names D-DIN (both SIL Open Font License, `pipeline/cars80/fonts`).
- Sponsors of the other cars: Panach' on the Sierra (Auriol, 1988) and Bastos and Motul on the M3 (Prodrive, [Motor Sport, June 1988](https://www.motorsportmagazine.com/archive/article/june-1988/61/ford-right-on-corse/)); where the letters stand is a guess. The rest carry the name of the maker only.
- Sponsors of the Lancias stand as plain lettering without their emblems (Martini, Michelin, Magneti Marelli, Weber, Carello, Garrett, Fiat, Sparco, Brembo), laid out after a [photograph of the works car, RAC Rally of November 1987](https://commons.wikimedia.org/wiki/File:Markku_Al%C3%A9n_-_1987_RAC_Rally.jpg): white with an arrow of bands on the rear pillar and a fan over the front wings. The side was laid over the photograph with a solved camera; roof, bonnet, windows, handles and lamps agree within about 1 % of the wheelbase. The band across the tailgate is an assumption, no picture of the tail was at hand. The number plate is invented in the Italian style of the time; the start number and the plate on the door belong to the game. The names are trademarks of their owners. The number of the year is always written in full, 1988.
- The glow of the lamps in the mist and the shade under the car use the length of the VARG.
- The Audi 90 of Argentina is shown as the Coupé. Rare cars of the lists (Corolla, 200 Quattro, Swift, Galant …) are only names in the results.
- Names and shapes belong to their makers. The rule "invented brands only" of this project does not hold here: ask before publishing.
- The Lancias look used: `dirty()` in `paint.py` puts mud behind the wheels, dust deep in the rims, a film on the tail, wiped arcs on the glass and dark joints between the panels. `formB.z` = 1 in `car.wgsl` marks these bodies: lamps with a bowl and a bulb of their own, rain drops on paint and glass, sharper reflections.
- The model behind the Lancias is the car of 1993. `real.py` turns it back: no roof wing, lower bonnet, front wings with a sharp edge that bows over the wheel, grille of 1988; `paint.py` closes the bumper to one black strip. The lower slats of the bumper are still those of the later car.

## Overhangs and lamps of the drawn cars

`overhang(q, front, rear)` in `drawn.py` moves nose and tail to a measured place and leaves everything between the axles alone. Kadett: 755 and 723 mm, from [FIA form 5338](https://historicdb.fia.com/sites/default/files/car_attachment/1601057701/homologation_form_number_5338_group_a.pdf). Celica: length 4365 mm from [FIA form 5363](https://historicdb.fia.com/sites/default/files/car_attachment/1601055601/homologation_form_number_5363_group_a.pdf); its front overhang is only readable as 9.. mm there, 930 is an estimate. Nissan: length 4460 mm from [Nissan](https://www.nissan-global.com/EN/HERITAGE_COLLECTION/silvia_200sx.html). The layout of the tail lamps is drawn from memory, not after photos.

### Bumpers, plate on the doors (patch 18)

- `skirt=True`: the joint of the rear and front bumper runs down to the wheel arch, `bands` gives its face a step; the towing ring hangs on a strap. The Kadett GSi has fine black lines across its tail lamps, a black strip between them and, as a 16V, two exhaust pipes ([ascona-info.de](https://www.ascona-info.de/gsi/Kadett_E_GSi.html)).
- `PLATE` in `drawn.py` is the one place of the sheet under the start number and must equal the place in `field()` and `numbers()` of `paint.py`. When the sheet lay up to 14 cm away, the plate was cut in two (Supra, Nissan, Subaru, XR4x4).
- Film cars at 1920 x 1080 (`w=1920&h=1080`). Half the size, enlarged, gives jagged edges and dotted door joints that the game does not have.

### Wheels, texels, panes (patches 19 and 20)

- Panes limit the mirrored sky to the usual light of that side (`pane_mirror`): sky between trees burnt a flat white patch into the windscreen.
- `ARCH` takes the underside too (`look=-2`): a strip of the body used to stay across every wheel of the drawn cars.
- `build.py` shrinks triangles without width before packing. Four of them had left the Golf a fifth of the texels. The log line `texels` must be near .3 to .4, `number right` above 20,000.
- Lines of the liveries are as soft as a texel is wide (`SOFT` in `paint.py`).

### Edges of bumpers and stripes (patch 21)

- `bumpers` reach the wheel opening whatever third number they are given (`h + r - .03`), and stripes of the kind `belt` end above the wheels: a rest of the stripe looked out from under the Golf's bumper.
- `par["mirrors"]` names the housings of the mirrors. They were kept white by a box in space before, which cut the green stripe of the Celica under the window.
- `par["hood"]` is the outline of the bonnet. Stripes of the bonnet run to it, and the joints round the pop-up lamps end at it (`on_hood`).
- Joints are 6 mm wide, the fuel flap 5.5 mm, and the paint beside them is darker for 3 mm (`edges()` in `drawn.py`, `par["joints"]`): without that a joint seen from the side is narrower than a pixel and falls into dots.
- The colour of the tail (`full=True`) goes up to the rear window. Its border used to follow the slope of the sheet, was ragged and ran through the names. Spoilers stay in the colour of the car.
- Names on the doors lie between the rear joint of the door and the plate; look at them after every change of a text.

### Openings without a view through the car (patch 22)

- A sunken opening (grille, slot in the nose, joint) was only a floor behind a hole in the sheet. Seen at an angle, one looked past the floor, through the empty car and out at the back. `s.part(F, sink, wall=-t)` now draws the side walls too, from the floor up to `t` under the skin. Openings deeper than 20 mm get them; the walls end 13.5 mm below the paint, where the sheet ends, or they show as a jagged line along the edge. Where the opening lies in a separate bumper without an edge of its own (Renault), `walls=.0005` takes them right up to the surface.
- `KERNEL_F` and `KERNEL_R` are black linings inside nose and tail. They leave out panes and their seals: under a rear window the lining would be seen from above.
- Wheel wells were inside out, so they were not drawn from the side one looks from. They go straight down to the sill now.
- `paint.py`: the colour of the tail only applies behind y = -1. Edges of the slots in the nose look back as well and took it.
- `test/holes.test.ts` has 14 close views (`NEAR_CAMS`), seven of the nose and seven of the tail. A view fails with more than 8 connected pixels or 30 in all. The old views stood too far away to see an opening of 2 cm.
- Bakes without the seat step (`hero.py`) always report holes in the seat view and the far views; only the close ones count there.

### Windows and noses after photos (patch 23)

- The seal used to be a flat strip cut out of the skin. Decimation gave it a wavy edge. Now `surround()` sweeps a seal and, on the side windows, a door frame of constant section along the outline of the pane. The glass lies `GLASS_IN` = 9 mm under the skin. The frame covers the edge of the hole (`HOLE` is narrower than the frame), so no gap shows beside it.
- `Glass.side()` draws the front window as on the photos: a straight edge along the windscreen pillar, a corner of 60 mm where it meets the roof, a pointed front with a black triangle (`SAIL`) that carries the mirror (`mirrors()`).
- `weld()` and `flip_needles()` in `skin.py` remove triangles as thin as a hair, up to 1.2 m long, which drew dotted lines over the doors (Nissan: 5,043 before, 64 left). The meshes got smaller by this.
- `build.py`: the dark box that stands for the cabin in the light bake (`INNER`) came through the roof of low cars and left grey patches above the rear side window. Drawn cars have a smaller one.
- Names on the tails are painted (`tail_names()` in `paint.py`), not raised.
- `python pipeline/cars80/touch.py [car ...]` checks that every part of the body touches the car. It found two number plates and a door handle in the air.
- Noses, bumpers, lamps and roof or bonnet vents follow photos of the real cars, which are not part of this repository. The Nissan has the slanted red, white and blue of the 1988 Safari car.
- New kinds in `front=`: `SMOKE` (dark cover over the lamps), `TURN` (clear indicator), `GRILLE` (shallow dark grille).
- `Loft` in `drawn.py` sweeps the blades of the rear wings. Cut from the net of `Skin` they were thinner than its cells and came out lumpy, with a torn edge. The rule that darkens the inside of the roof (`inner` in `paint.py`) leaves spoilers alone.
- `shelf()` closes the car between the bulkhead and the foot of the rear window. One looked over the bulkhead into the empty tail and out of it.
- Front and rear glass have an even net of their own (`put_pane`). The triangles of the skin drew a ragged edge where the glass is seen flat.
- `tow()` puts the towing eyes on the skin of the bumper, beside slots and lamps. `touch.py` allows only 3 mm for what is screwed on.
- `inset()` in `build.py` keeps dark parts (cage, trim, rubber) off the edge of their island in the atlas. Paint bled into the bars of the cage as a dotted light line.
- Fog lamps are a bowl with clear glass 13 mm behind the sheet and a dark rim (`RIM_F`).
- `hero.py` drops skin at the foot of the windscreen only above the seal or outside x = .72. Dropping more tore a thin row of holes. There the seal is low (.3 of its height), or it hides the wipers.
- Turning wheels: `taa.wgsl` keeps no memory of the rims (`rims` in the uniform, filled in `renderer.ts`). The rule that keeps thin gaps of the car whole left splinters of the spokes of earlier pictures between the new ones.
- The game stretches the car to its wheelbase between |y| = .40 and .72, each point by itself. `slice_y()` in `skin.py` cuts every triangle along those planes. Without it the paint slid on triangles that reached over them and the edges of the stripes on the doors came out wavy. `test/car_out.html?plain=1` switches the stretching off and hides such faults.
- `door_joint()` leads the gap of the door below the crest of the wing. On the crest the sheet looks up, the cut from the side misses it and tears the gap.
- The walls of all joints are painted black by their slope against the sheet (`joints` carries the direction of the sheet), not by where they look. Triangles narrower than a texel (`needles`) take no dirt from a joint.
- `tuck()` in `hero.py` keeps the ends of the sheet under the windscreen 3 cm below the wings. Where it came through, a dark triangle lay on the wing and pale bits in the gap of the door. `lip()` stays within |x| = .70 for the same reason: further out lies the door.
- The door window follows the edge of the windscreen at a constant way over the skin (`Glass.bar()`, `PILLAR` = 80 mm from glass to glass), so the pillar is a bar. Before, both panes followed the bend of the sheet and the pillar was 34 to 50 mm wide, 32 of them under seal and frame: it looked pinched below the upper corner. `pillar.py` measures it on a finished car and says NO; run it on all fifteen after every change of a window.
