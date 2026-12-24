# The championship of 1988

`Championship` in the menu is the World Rally Championship of 1988: 13 rallies with three stages each, the ten crews who really were at the finish of that rally and some that did not get there, and the tables of drivers and makes.

| File | What it does |
|---|---|
| `src/season/data.ts` | calendar, stages, field of every rally, teams, points, base times, levels |
| `src/season/season.ts` | pure logic: times of the rivals, results, tables, what is kept in the browser |
| `src/ui/season.ts` | the sheets: calendar and tables, one rally, choice of the seat |
| `src/world/laid.ts` | the road of the film as another stage: driven the other way round, with another ground |
| `src/game/game.ts` | `setCourse(course)` before `start()`; `toMenu()` goes back to the stage of the film |

## What is real and what is not

Real: dates, finishers one to ten with number, co-driver, entrant, car, group and gap, two to seven known crews per rally that did not finish with the reason (juwra.com, Wikipedia), names of the stages, the points. The weather follows the reports of *Motor Sport* 1988/89 where there is one (Monte Carlo, Sweden, Portugal, Safari, Corsica, 1000 Lakes, Ivory Coast, Sanremo, RAC). `test/season.test.ts` puts the real results through the same code and gets the real tables: Biasion 115, Alén 86, Fiorio 76; Lancia 140, Ford 79, Audi 71.

Ground and weather, stage by stage: `Stage.told` in `src/season/data.ts` says what a report of 1988 backs (`g` ground, `w` weather), the sheet of a rally shows it as *Reported*, *Partly* or *Estimated*. The reports speak of days and regions, seldom of a single stage. From *Motor Sport*: [Monte-Carlo](https://www.motorsportmagazine.com/archive/article/march-1988/16/rally-review-34-march-1988) (dry, snow only on high ground in the last night; [Turini 2 at 2:24, Sisteron at 11:10](https://www.rally-maps.com/Rallye-Monte-Carlo-1988)), [Sweden](https://www.motorsportmagazine.com/archive/article/march-1988/18/rally-review-86-march-1988/) (thin ice worn through to the gravel, dark clouds), [Portugal](https://www.motorsportmagazine.com/archive/article/april-1988/12/no-more-stage-fright/) (dry, dust, ice at Arganil), [Safari](https://www.motorsportmagazine.com/archive/article/may-1988/50/the-magic-of-africa/) (dry first leg, torrential rain towards Nanyuki, dust near Suswa), [Corsica](https://www.motorsportmagazine.com/archive/article/june-1988/61/ford-right-on-corse/) (fine), [1000 Lakes](https://www.motorsportmagazine.com/archive/article/october-1988/44/delta-meets-its-match-october-1988/) (good conditions), [Ivory Coast](https://www.motorsportmagazine.com/archive/article/november-1988/34/end-of-the-road-november-1988) (mostly dry, one thunderstorm), [Sanremo](https://www.motorsportmagazine.com/archive/article/december-1988/34/the-all-italian-job-december-1988/) (wet roads in the first leg, where Auriol and Loubet went off, dry tarmac in the last), [RAC](https://www.motorsportmagazine.com/archive/article/january-1989/17/lombard-rac-rally/) (snow, frozen slush, sheet ice, low sun). [Greece](https://www.motorsportmagazine.com/archive/article/july-1988/58/groomed-for-the-garlands/) (rough, rocky tracks; the second day, that of Gardiki 1, was hot). No report with weather was found for the Olympus Rally, New Zealand and Argentina.

`Stage.real` is the stage of 1988 itself: number, length and day from the itineraries of [juwra.com](https://www.juwra.com/argentina_1988_itinerary.html), those of the Olympus Rally and the RAC from [rally-maps.com](https://www.rally-maps.com/Olympus-Rally-1988). The Safari had no stages.

Not real: every country has one road of 1.5 km, two where tarmac and gravel meet (Sanremo, Portugal), each made from the map of a place where the rally of 1988 was or may have been ([tracks.md](tracks.md)). The three stages of a rally run on it one way or the other, on another ground or at night, so only one or two of them stand where their name says: Sisteron, for example, is driven on the road of the Col de Turini, Taita Hills on that of Mount Suswa. The light of a road is baked for one weather; at night, in rain, in fog and under clouds nothing is baked again: without the sun a road that was baked under a clear sky gets grey clouds and brighter, less blue shade from the shaders (`overcast()`, `grey_sky()` in `ambient.wgsl`), one baked under clouds (`closed` in `roads.ts`) keeps its light. Where no report speaks, ground and weather were chosen to fit the rally; grip and the effect of tyres are estimates. The Safari was run on open roads (4,205 km, 82 controls, two special stages of 33 km together); its three stages here are named after places on the route. The two African rallies counted only penalties at the time controls (Biasion 2:54:04, Ambrosino 3:34:51), and the tenth had about 3.3 and 3.5 times the penalties of the winner. The real result stands on the sheet `1988` of a rally that is over; for the stage times a rule of the game takes the gaps as a share of 40 and 50 hours, about the time at the wheel.

## Points

Drivers: 20 15 12 10 8 6 4 3 2 1, the best 8 results count. Makes: 12 10 8 7 6 5 4 3 2 1 for the place among all plus 8 … 1 for the place in the group (A or N), only the best car and only inside the first ten, the best 7 results count. New Zealand and the Ivory Coast give no points to makes. Equal points: the better single results decide, then who had them first ([juwra.com](https://www.juwra.com/about_tiebreaking_rules.html), which does not say whether 1988 had exactly this rule). Only a driver with a start outside Europe can be champion, and a make also needs eight rallies (`Season.champion`).

## Times of the rivals

`BASE` is the time of the computer driver on that ground (`node test/season.times.ts`), `people` what simulated people need more, `LEVELS` the choice of the player. On top comes the real gap of the crew and a little luck of the rally and of the stage. Who retired in 1988 retires here, in the same third of the rally; how fast such a crew was before is an estimate (`field`, the share in %). Nobody else stops. All results are in whole seconds like the clocks of 1988; between equal times the first stage that differs decides (assumed, no rule book was found). The luck comes from one number that is kept with the season, so results never change afterwards. The Delta and the quattro are within 1 % of the VARG here. `Rally.firm` makes the roads of a country quicker or slower for everybody, for the grip of the player as for the times of the rivals (time ~ grip^-0.44, measured). It follows the [average speeds of the real stages](https://juwra.com/season_1988_event_stats.html): Finland 108 km/h, Sweden 97, Olympus 92, Portugal 87, Argentina 82, New Zealand 80, Acropolis 75. The factor stays within .95 and 1.1, because more would give the ice of Sweden the grip of dry gravel; so the quick rallies are slower here than they were. The roads of the game have more corners for their length, so the differences are smaller here and all speeds lower. **When a car changes, run `test/season.times.ts` and write the new times into `BASE`.**

## Cars

`Season.model(r)` is the car on the stage: `MODELS` has the model for the car that the crew really had in that rally (Lancia the HF 4WD in Monte Carlo and Sweden, Toyota the Supra until Corsica), `TEAMS[].drive` is the usual one. The cars differ: with rear drive (Sierra, M3, Supra) the computer needs 1 to 5 % more than with the Delta, most on mud and snow, and the times of the rivals do not wait for that. The player takes the seat of one driver (`TEAMS[].seat`) with the number and the co-driver; where that driver was not entered, the player replaces another crew of the make, first of all one that did not finish, with its number, co-driver and entrant; the sheet of the rally says in whose place. Only where the make was missing is the player one more crew, with number 201 (`EXTRA`), an entry that only the game has. Ford drives the Sierra XR4x4 in Sweden and New Zealand, as the Ford crews there did. The car has the name of the one the team brought to that rally: the Delta HF 4WD in Monte Carlo and Sweden, the Supra until the Celica GT-Four came in Corsica (Toyota was not at the first three rallies, the Supra there is assumed). Another car needs other data, so the page loads once more and opens the rally again.

## People

`Rally.people` is the number and the clothes of the spectators ([people.md](people.md)), an estimate for every rally.

## Service

In front of the second and third stage of a rally comes the service park (`service` in `src/ui/season.ts`): three kinds of tyres (`TYRES`; the wrong ones cost up to a fifth of the grip, an estimate), the work of the mechanics, who stopped on the last stage and a drawing (`src/ui/park.ts`). The tyres that were chosen are kept with the season until the rally is over.

## No pace notes

`Rally.notes: false` (RAC): the game shows no notes and no map, only an arrow at corners of grade 1 to 3 from 70 m on.

## Night

`night` is a sky like the others (`Sky`, `SKIES` in `src/game/stage.ts`): no sun, the sky at .02 of the day (far more than moonlight, so that the wood does not sink into black), stars (`stars()` in `ambient.wgsl`). `F.sky` below .2 tells the shaders that it is dark: `dark()` in `outside_light.wgsl` lets the lamps reach 160 m instead of 80 and gives the road a little light back at flat angles, `dark_lamps()` lights people, boards, trunks and the pictures of distant trees, which the lamps leave alone by day. The lamps count for five (`BY_NIGHT` in `src/app/frame.ts`), as if the car carried its row of big ones, and the lens opens further (`DARK`, `DARK_IN`). They also throw a wide carpet, so that one sees into the hairpins; the light that the cabin adds for the shade under the trees is almost off. The lamps throw no shadows. It works on every road, also on those with a baked light; the Col de Turini 2 of the Monte-Carlo uses it.

## Ground

`ice` is frozen gravel (Arganil), `frost` the same with old snow (RAC), `thin` ice that is worn through to the gravel (Sweden 1988: *Motor Sport*, March 1988), `patches` tarmac with old snow (Turini): the puddles of the film are sheets of ice there, for the tyres (`SurfacePoint.ice`) and in the picture (`road.wgsl`, `Frame.soil`). `mud` keeps the puddles and has little grip, `stones` (Acropolis) has stones of up to 16 mm height in the road that shake the car. `Rally.red` colours the earth of Kenya and the Ivory Coast. `Laid` changes grip, loose dirt and water for the physics. The picture gets `Frame.cover` (gravel on the road, snow on the road, snow on the land, dryness); all zeros is the road of the film, unchanged. Physics, records and the world table of the original stage stay what they were (same fingerprint), and stages of the championship are never sent there.

`Rally.leaves` is the country and the time of the year on the plants, a row of `LANDS` in `src/world/lands.ts` (`Frame.land`, `wood` and `leaf`): `autumn` as in the film (Sanremo), `green` (Finland, Olympus), `bare` (Monte, Sweden, RAC), `spring` (Portugal in March: half of the birches bare), `maquis` (Corsica), `south` (New Zealand in July), `tropic` (Ivory Coast), and three open countries: `savanna` (Safari), `dry` (Acropolis), `pampa` (Argentina). In open country three quarters of the trees are missing, in the picture (`scatter_cull.wgsl`), in the physics (`laid.ts`) and in the shadows (`pipeline/sun/high.py`), and the others are low and broad. Everything is made of the plants of the film, so there is no real acacia, olive or palm. The numbers are chosen by eye.

A stage with the sky `clear` has a blue sky and one sun all the way: 9° above the horizon for winter rallies, 38° in the woods, 55° in open country (`SKY_SUNS`), see [light.md](light.md).

The sheet `Rules` of the calendar tells the player what is real, assumed or a rule of the game.

## Tests

`node test/season.test.ts` (rules), `node test/season.drive.ts` (the computer drives all 39 stages through the game), `node test/ui_keys.ts` (pages with the keyboard), `test/ui.html?screen=season|rally|seat|stagecard&driven=10&tab=1` (pictures).
