# Sound

The sound of the film, made live: a turbocharged five-cylinder engine heard from inside a stripped cabin, straight-cut gears, water and stones against the floor, rain, wiper, wind, and the same car from outside between wet trees. Nothing is recorded. The film synthesised its sound offline in Python; the game does the same with the same formulas while you drive.

| File | Contents |
|---|---|
| `src/audio/index.ts` | `GameAudio`: loads, starts, gets the state of the car once per picture |
| `src/audio/controls.ts` | page side: car, weather and camera become one row of 57 numbers and a list of events |
| `src/audio/worklet.ts` | audio thread: hands rows to the synthesiser, blocks of 128 samples to the browser |
| `src/audio/synth.ts` | the synthesiser: clock, mix, cabin, recorder, master. Runs in Node too |
| `src/audio/engine.ts` | exhaust, intake, shaking of the block, gears, turbo, shots in the exhaust |
| `src/audio/road.ts` | everything else: tyres, water, stones, suspension, wind, rain, wiper, impacts, forest |
| `src/audio/space.ts` | the car heard from outside: travel time, distance, direction, echo of the wood |
| `src/audio/dsp.ts`, `simd.ts`, `kit.ts` | filters, convolution, noise loops, limiter; fast inner loop in WebAssembly; reading of the data |
| `public/assets/audio/audio.pack` | 1.7 MB: impulse responses, short sounds, spectra of the noises, balance of the film's mix |

## Use

```ts
const audio = new GameAudio(); await audio.load('assets/');   // before the first click; the audio thread prepares itself (0.3 s)
await audio.start();                                          // from a click or a key
audio.update(car, events, weather, view, dt);                 // every picture; no call for 0.35 s, or a car whose clock stands = silence
```

`view`: `Ears.look(mode, cameraMatrix, car, dt, wiperPhase)` makes it. With the matrix every source is heard from its own place on the car; without it `distance`, `pan` and `relativeSpeed` (> 0 = comes closer) are enough. `cockpit` is heard inside, every other mode outside. Volumes are 0 ... 1 and act as squares: half the master volume is 12 dB less; .8 is the loudness of the film.

## How it works

*Engine.* Every firing is an event: order 1-2-4-5-3, small differences from cylinder to cylinder and from cycle to cycle, gas flow through the valve, five runners of unequal length, a pressure wave that gets steeper on its way down the pipe, hiss of the jet. That gives the half orders that make such an engine growl. Unburnt mixture explodes after the ignition cut of a gear change, on the overrun and on the limiter. The film never went below 5300 rpm; below that the gas flow lasts nearly the same time instead of the same angle, otherwise the idle is only a hum.

*Inside.* Each source goes from its place through sheet metal and cabin to a microphone beside the driver (ten places, impulse responses). Then comes the recorder of the film: one small microphone close to its limit. A crash therefore pushes the engine away for a moment instead of getting louder than everything.

*Outside.* Six sources in three bands with a direction each go into delay lines; two ears read them. The travel time alone makes the Doppler shift. Mirror image in the wet road, seven moving trees and two impulse responses (dense wood, clearing) make the echo. The "hand on the fader" is fitted to the eight outside shots of the film.

*Clock.* Pictures come in irregular steps, sound must not. Rows are played back about one picture late on a smooth clock of their own; between two rows all values move on straight lines. At 30 pictures per second with gaps of 20 ms the pitch stays within the engine's own trembling (about 1 %).

*Cuts.* Camera changes blend in 80 ms, each camera with its own fader. Start, pause and a car that was put somewhere else fade in 30 to 70 ms.

*Replay.* The clock of the car (`car.t`) tells how fast the pictures run. In slow motion the finished sound is read like a tape that is held back: engine, wood and echo get slower and deeper together. A replay that is held or winds is silent.

*Cost.* About 3 % of one core (M4 Pro and a fast desktop), the synthesiser allocates nothing while it plays; the page sends one small message per picture. 99.9 % of all blocks take less than .9 ms of the 2.7 ms that are allowed.

## Compared with the film

The drive of the film, rendered by the game's own classes, against the film's sound (`compare.py`):

| | Film | Game |
|---|---|---|
| Cabin, loudness exceeded 90 / 50 / 10 / 2 % of the time, LUFS | -14.6 / -13.3 / -12.3 / -11.9 | -14.6 / -13.3 / -12.4 / -12.0 |
| Cabin, octaves 31.5 Hz to 16 kHz | | within .5 dB |
| Cabin, engine orders 0.5 to 7.5; order 10 | | within .6 dB; -1.2 dB |
| Eight outside shots, median loudness | -18.1 to -12.8 | -1.6 to +1.8 LU |

The film sets the level of every outside shot by hand; the game has one rule for all cameras, hence the larger differences.

What the film does not have was tuned by measured loudness and by looking at spectrograms, not against a model: idle, reverse, soft ground, scrapes, crashes, shift and handbrake lever, signals of the time keeper. The levels are in `OWN` (road.ts) and `NOTES` (synth.ts).

## Running the pipeline

`FILM_DIR` = the film project (assets, sim), `BUILD_DIR` = folder for intermediate files. Plain Python with numpy, scipy and pillow; Node 26.

```sh
python pipeline/audio/bake.py                     # audio.pack, 40 s
python pipeline/audio/film_run.py test/audio_run.json $BUILD_DIR/audio/cams.json    # the drive of the film as states of the car
python pipeline/audio/reference.py                # the film's own sound as WAV, 80 s on a fast desktop
node   pipeline/audio/live.mjs                    # the same scenes live
python pipeline/audio/compare.py pictures=out     # tables and spectrograms
```

## Tests

- `test/audio.html`: sliders for car, road and weather, all events, the drive of the film, the demonstration drive, a running spectrogram. `?check=offline` and `?check=live` test the audio thread and leave the result in `window.__result`.
- `node test/audio_game.ts out.wav from=line seconds=30 auto=1`: the real game drives without a picture, the sound goes into a file. Keys can be pressed (`keys=ArrowUp:5-12,KeyC:8`), a replay can follow (`replay=20`); with `shots=0` nothing explodes in the exhaust, so whatever still crackles is a mistake.
- `node test/audio_render.ts out.wav`: the drive of the film, one part or one camera.

## The co-driver

He speaks English and lives through the stage with the driver: calm on an easy road, pushing in the fast parts, shouting before a corner that comes too fast, after a crash and at the finish.

- `src/game/codriver.ts` decides once per picture what is said (no sound in it, runs in Node). It reads `paceNotes()`: a call is over about 2.4 s before its corner, corners in a quick row are counted in, close ones are linked with "into", long gaps get a distance. When time is short only grade and side are left. Reactions: hit, crash, slide, off the road and back, stuck, pushed, key R, wrong way, splits, finish, a dry remark. On a rally without pace notes (RAC) he only reads the arrows. In a replay he is silent.
- He is one man with one mouth (Michal heard him talk over himself in a crash, 2026-12-23). Only a crash breaks him off, at the end of a word (`meta.breaks` in the pack), `CHOKE` later comes one scream, which nothing interrupts. Everything else waits for the end of the sentence and a breath, or is dropped when it is stale (`soon`). One accident = one scream and one sentence, with silence after each, until the car has driven well again for `CALM` seconds; then the corners ahead are read again. Remarks on splits and irony only on a straight, in peace. The same sentence not twice in two minutes, the same kind not twice in ten seconds.
- "Slow down!" is rare. Build 15 shouted it at a hard driver seven to nine times a minute (Michal: "nearly all the time", and it must not be like a driving school). Now only when the foot has been down for a second, right on the edge from which the corner can just be driven, in a corner that takes away more than 40 % of the speed; never twice in a minute, and more rarely still when the driver got round without listening. The edge: `Game.edge(s)`, the fastest speed that a place of the road bears, measured with `node test/edge.ts`. Corners are read before it (`NOTED`).
- After a crash he is short (Michal: he swears for too long): one scream of at most 1.5 s, and only if the car has rolled one sentence of a second. `SHORT` in `pipeline/codriver/pack.py` cuts the takes. For eight seconds after it no word about knocks, slides or being off the road. `test/codriver.test.ts` measures both, how often he shouts at hard drivers and how long he goes on after a crash.
- `src/audio/voice.ts` plays the clips of `assets/audio/codriver.pack` (Opus, one array per clip, `meta.seconds` = lengths). Engine and road get quieter while he speaks (`DUCK` in `src/app/sound.ts`). Settings > Sound > Co-driver, 0 = silent.
- Making the clips: `node pipeline/codriver/lines.ts lines.json` (all kinds of corners on all roads, and the reactions), `python pipeline/codriver/say.py lines.json takes/` (Chatterbox, MIT; the voice that comes with the model, no real person; a speech recogniser throws out what cannot be understood), `python pipeline/codriver/pack.py takes/ public/assets/audio/codriver.pack` (intercom filter). After a new road: once more, only the missing clips are spoken.
- `node test/codriver.test.ts` lets the computer drive every road both ways and checks that every corner is read, then crashes the car some hundred times and checks what is heard (`faults` in `test/codriver.lib.ts`: overlap, words cut in the middle, no breath, two screams in one accident, repetitions).
- To listen: `node test/codriver_mix.ts out mad=20 jerk=1`, `python pipeline/codriver/mix.py out public/assets/audio/codriver.pack out.mp3`. `python pipeline/codriver/listen.py out out.mp3 takes/` lets a speech recogniser hear the whole drive, engine and all, and compares it with what was to be said. Do this before a new sample or build goes out: checking single clips did not find the fault.
