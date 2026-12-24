# People beside the road

Spectators and marshals of the Lombard RAC Rally 1988, a stage in the forest: 175 people, 12 of them marshals, 35 pieces of tape. The other rallies of the season have their own number, clothes (`cold`, `mild`, `hot`) and skin (`Crowd` in `src/season/data.ts`).

| File | What it does |
| --- | --- |
| `src/world/people.ts` | shapes (35 kinds, two levels of detail), who stands where (`placePeople`), running away (`dodge`), whom the car hits (`struck`) |
| `src/world/ragdoll.ts` | the fall of somebody whom the car has hit: 15 joints, ground, the shape of the car |
| `src/render/people.ts` | the part of the world that draws them; `set(crowd, back)` puts other people there, back = the stage is driven the other way round |
| `src/render/wgsl/people.wgsl` | clothes, faces, tape |
| `test/people.test.ts` | places, shapes, running away and falling; `node test/people.test.ts` |

- Groups stand on the inside of bends where the ground is flat enough, never nearer than 4.3 m to the middle of the road and not in front of the cameras of the replay. The places come from a fixed seed.
- Heads follow the car. Whoever sees the car coming at him needs .3 to .8 s, then runs away from the road or along it, never into it; some are too frightened to move. Whoever does not get away is knocked down, falls with bending joints and stays on the ground until the next start. No blood, no wounds. Tape in the way of the car is torn off. The car loses a little speed (not on the stage of the film, whose record is checked by driving it again). In a replay everybody reacts again to the car as it passes, so single falls may differ.
- Beyond 24 m a person has about half as many triangles; beyond 260 m nobody is drawn. In the mirror and in reflections the limit is 60 m.

Pictures: `/test/stage_props.html?view=470:-1:1.6:-55:-3:50&open=0&taa=1&ev=2`; `people=0` leaves them out.

## Real people

What is seen of the people are bodies, heads, clothes and movements of the Microsoft Rocketbox avatars (MIT, notice in `public/assets/people/LICENSE-Rocketbox.txt`). The simple figures of `src/world/people.ts` are drawn only until those are loaded, or when their files are missing.

| File | What it does |
| --- | --- |
| `src/world/folk.ts` | who wears what (`lookOf`: by weather, skin, no doubles next to each other), poses (`stanceOf`: pockets, crossed arms, weight on one leg), which movement (`Act`), matrices of the bones |
| `src/render/folk.ts`, `src/render/wgsl/folk.wgsl` | draws them: three levels of detail (8 m, 26 m), other colours for the cloth, skin, eyes, hair |
| `pipeline/people` | `parts.py` (Blender: geometry), `clips.py` (Blender: movements), `pack_people.py` (pictures, hats, scarves, `public/assets/people`), then `poses.ts` and `shade.py` (shade in the folds, needs `embreex`) |

- A body can carry another head. `OWN` says which head belongs to it, `ANY` which may take its place. `cold`, `mild` and `hot` have their own wardrobe.
- `Crowd.skin = 'dark'`: two black heads, the light ones are darkened where the picture is skin.
- About 17 MB to download. In a group of 23 people 37,000 triangles. Never measured on a real graphics card.
- The panel for real looks gave them 5 to 6.5 out of 10 (the simple figures 2.5): faces too smooth, hair like a helmet, hands do not grip.

## Things of the marshals

`placePeople` also returns `things`: a table with clock and time cards and a fire extinguisher at the start and at the stop, an ambulance near the start and one near the finish, and on the RAC Rally (`Crowd.rac`) the board of the rally and an arrow at every corner of grade 1 to 3, because there are no pace notes; a road with arrows of its own gets none. `Crowd.police` puts policemen beside the larger groups, `Crowd.tape: false` leaves the tape out. The car hits them (`thingSolids`, put into the road by `Game.setCourse`): the ambulance stands fast, the rest tips over. `Crowd.helicopter` lets a helicopter fly ahead of the car. The free drive on the stage of the film has none of these things. Shapes, lettering and the uniform are estimates. Where fans may stand (`crowd` above 0) up to four painted banners with the account of `src/ui/identity.ts` hang between two poles, 5.6 m beside the line: behind the start, in front of two crowded corners and before the finish. Nothing of them can be hit.

## Help for a stuck car

When the car is stuck beside the road, up to five spectators and marshals from within 25 m run to it and push it straight to the road (`helpers` in `src/world/people.ts`, `call` and `shove` in `src/game/game.ts`). The clock runs on, there is no penalty. With fewer than three people near, with something solid in the way or with the car on its side nothing happens until the driver presses R (five seconds). That happens on the stages of the season only. The key R works during pushing.

## Sounds

`src/audio/beside.ts`: a marshal with a whistle blows twice when the car comes near, the helicopter is heard with its blades. Both are synthesised and nobody has compared them with a recording.

## Boards

`roadside` in `src/world/laid.ts` takes the Norwegian signs, arrow boards and marker posts of the film away on every stage of the season (snow poles stay on snow), for the picture and for the car. On stages driven the other way round the boards of start, finish and stop move to the other end. `Props.dress` draws that.

## Known limits

- The dark spot under people and things is a soft disc, not a real shadow; the sun throws real ones. Whoever pushes a car runs in a straight line, also through a bush.
- A board that has moved to the other end of the stage keeps the ambient light of its old place.
- In 1988 countries differed in more than clothes and number: no mechanics beside the road.
- The clothes are an estimate. They have not been compared with photographs of 1986 to 1989.
- The time on a real graphics card has not been measured.

## After the crash

A body that flies goes over the bonnet, slides off to the side and stays behind the car; it knocks down whoever stands in its way, but those knock down nobody else (`bowled` in `src/render/people.ts`). As soon as the car is 30 metres away or slow, up to two people run to everybody who lies still beside the road: one kneels, the other stands and calls (`aidFor`, `aidStep` in `src/world/people.ts`). Nobody goes to those who lie on the road.

In the rain (`F.rain`) shoulders, arms and shins get dark and shine. Threads and wear of the cloth, the colour of the skin and the shade in the eyes are made in `folk.wgsl`.

Caps (`pipeline/people/caps.py`): a flat cap, a cap with a long peak and the cap of the Portuguese police are made from numbers and lie in `geometry.pack` beside the woollen hat; `hatOf` in `src/world/folk.ts` says who wears what in which weather.

### Rain

When it rains (`FrameInput.rain` above .3) about every fifth spectator holds an umbrella: black, green or a large one from the golf course (`BROLLY` in `src/world/folk.ts`, made from numbers in `heldShape`). The stick goes through the right hand and points to a place above the head. Neighbours within 2.4 m do not both have one; marshals and policemen never do.

Hoods (`hood` in `pipeline/people/caps.py`) exist, but nobody wears one: they looked like helmets.

Where somebody stands, grass and other low plants are pressed down (`Scatter.tread`), the head sits a little deeper between the shoulders than in the avatars.

### Police

`Crowd.police` is the colour of the uniform: grey in Portugal, dark blue in Corsica and Finland, with black gloves and boots. That police were there is in Motor Sport of April, June and October 1988; the colours are from memory. On an open road (`tape: false`) there is one ambulance and there are no marshals at the corners. `Crowd.seed` gives two countries different people.

There are no children on purpose: spectators can be hit by the car.
