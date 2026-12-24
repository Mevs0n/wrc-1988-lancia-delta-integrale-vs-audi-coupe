# Interface

The pages (menus, sheets, settings) are papers of a rally of 1988: `src/ui/book.css` lies over `ui.css` and turns the blue panels into a road book with numbered rows and the tables into lists of a rally office. Take its import out of `ui.ts` and the blue look is back. The loading screen and the instruments while driving come from `ui.css` alone.

`src/ui/`: loading screen, menu, entry form, settings, instruments, pause, time card, error pages, the page for phones and the display on the steering wheel. DOM + CSS on top of the canvas, no framework, nothing from the network. 190 kB of source including the typeface, plus `public/assets/ui/still.avif` (95 kB).

## Use

```ts
import { UI, DashDisplay, loadSettings } from './ui';
const ui = new UI(document.body, loadSettings(), { restart, resume, menu, replay, settings, fullscreen, stage }, { test });   // test: nobody plays, see below
ui.setTrack(x, y, z, length);                  // centre line of the stage in metres, any number of samples: all maps are drawn from it
ui.loading(.4, 'Forest', '48 of 190 MB');      // the third argument is optional
ui.ready();                                    // the loading screen goes away with the next update()
// every frame
game.input.enabled = !ui.modal; ui.update(game.hud, game.playRate);
if (dash.draw(car, hud)) upload(dash.canvas);
```

* The pages follow `hud.phase`. `ui.modal` = a page is open: the interface reads keyboard, mouse and gamepad itself, keeps the keys away from the game, and also the release of a key that closed a page.
* After the finish the instruments stand still for 1.6 s, as long as the game shows the car from inside; then the time card comes. Back from the replay it comes at once.
* The second argument of `update()` only names the speed of the replay (`4×`, `Slow motion`, `Held`).
* The button for full screen (`src/ui/screen.ts`) lies in the upper right corner of every page, during the drive in the lower left one and only while the mouse moves. If the browser refuses (a page inside another page may not), it names the key that always works, F11.
* `F` (full screen) and `H` (instruments) are handled here, in every phase.
* `ui.setSettings(s)`: settings that were changed somewhere else. The interface stores its own changes (`localStorage`: `rally1988.settings`, `rally1988.driver`, `rally1988.season`, `rally1988.invite`) and reports them through `settings(s)`.
* `ui.unsupported(reason)`, `ui.deviceLost(reason)`, `ui.fatal(title, text)` end everything with a page. `ui.slowGpu(name)`: menu and pause say how to give the browser the faster graphics card.
* `hud: false` hides all instruments, also the start clock; the time at the finish and the time card still come.
* With `test: true`, or in a browser that is steered by a program, there is no entry form.
* Penalties are explained when `hud.penalties` grows: "Back on the road" below the pace note when the car stands, "Corner cut" below the clock when it drives on.
* `result.time` contains the penalties, `hud.time` and `splits[].time` do not.

## The small game of the loading screen

A page of the road book lies on the loading screen: *Sideways*, a car seen from above that slides through a forest. Left and right (or A and D, a stick, the mouse on the left or right half) are all it takes. A slide fills a chain of points and lets its factor grow up to ×9, twice as fast beside the edge; the chain counts when no slide follows for 0.85 s and is lost in the trees, on a log or with a sheep. Near misses, spectators (they jump aside, or fly; no blood), jumps over crests and logs feed the chain. The best score is kept (`rally1988.sideways`). `recce_run.ts` is the road and the car without any drawing (`node test/recce.test.ts`), `recce.ts` the card, `recce_sound.ts` its sounds, made without files and as loud as the setting *Volume* says.

* It costs nothing as long as nobody plays: a picture is drawn only between the first key and the end of a run.
* While shaders are compiled the page can stand still. A long gap counts as 1/30 s and the car starts slowly after it, so nobody leaves the road because of it.
* `ui.rest()` ends it before the last pictures behind the loading screen, those in full size.
* It takes only left and right. `Enter` and `Space` do nothing in it, so no key is held that would choose something in the menu; a direction that is still held when the menu opens is ignored until it is pressed again.
* The loading never waits for it. When the stage is ready the run ends and counts.

## The first start, and phones

* The first look at the championship opens the entry form: a name for the time card (2 to 16 Latin letters or figures, an empty field takes "Driver 4821"). The first drive asks for nothing else. In front of the second one, and of every tenth after it, stands the invitation to follow the game on X (`invite.ts`), until its link has been opened. "Drive on without following" is always there: the rules of X do not allow a service to give anything in return for a follow, and the game cannot know whether somebody follows, so it never says so.
* After the form a new driver is asked once how much the car should help: *Beginner* sets the steering help to 100 %, *I know rally games* leaves it at 50 %. Who goes back without an answer is asked at the next start. Drivers who were entered before are not asked.
* The link in the menu and the invitation open the confirmation of X in a small window above the game (`follow.ts`). In a frame, and where windows are blocked, it is a new tab. Neither can be reached during a drive, so nothing has to be paused.
* `identity.ts` holds the name of the game, the line of the two cars, the account on X and the credit of the game this one is based on. To rename the game change it there, run `python tools/identity.py` (icons, arrow boards beside the road) and change `index.html`, `public/404.html` and `public/icons/site.webmanifest`. The banner of the fans is written in `src/render/wgsl/people.wgsl` (`INVITE`). No script and no picture comes from X.
* Who made it stands on every screen (`madeBy()`, the last child of `.ui`): in the corner, during the drive above the rev bar, also when H hides the instruments. A new page must leave the corner at the bottom right free, or move `.made`.
* On the form all letters go into the name, none reaches the game. A gamepad turns a wheel of letters: up and down, A next, X delete, B done.
* `index.html` asks `device.ts` first: phones and tablets get `handheld.ts` (30 kB with the letters, 97 kB for the picture) and nothing of the game. Laptops with a touch screen, Chromebooks and Macs get the game; `?pc=1` does it everywhere. Browsers without `navigator.gpu` get `nogpu.ts`: the interface with the page of `ui.unsupported()`, without the game, whose modules cannot even be loaded there.

## Files

| File | Content |
| --- | --- |
| `ui.ts` | class `UI`: pages, keyboard, gamepad, scale |
| `entry.ts`, `letters.ts`, `driver.ts` | entry form, the name field, what is stored about the driver |
| `identity.ts`, `invite.ts` | name, account and origin of the game; the invitation in front of the second drive |
| `handheld.ts`, `handheld.css`, `device.ts` | the page for phones and tablets, and who gets it |
| `nogpu.ts` | the page for browsers without WebGPU |
| `pages.ts`, `widgets.ts` | the pages; lists, rows of settings, key caps |
| `recce.ts`, `recce_run.ts`, `recce_sound.ts` | the small game of the loading screen |
| `hud.ts`, `digits.ts`, `clock.ts` | instruments, rolling figures, start clock |
| `map.ts` | drawing of the stage, finds the corners in the centre line; start, finish and splits come from `src/game/stage.ts` |
| `drawings.ts`, `sign.ts` | arrows of the road book; the leaning slab of what is chosen |
| `dash.ts`, `dashfont.ts` | display on the steering wheel |
| `settings.ts` | what is stored, valid ranges |
| `ui.css`, `type.css`, `type/` | all styles; the letters |
| `build/` | scripts that made the letters and the still (below) |

## Design

* One system: ultramarine panels with a leaning edge and an orange and a white stripe, white slabs for the instruments, signal orange for what is chosen or wrong, printer paper with holes for lists and times. The number 88 never stands alone (it is a code of neo-Nazis): write 1988.
* The picture stays free: instruments sit in the corners and along the upper edge, where the cockpit has its roof. All instruments are flat dark plates of one kind: time, best time or split and the map upper left, speed, gear and revs lower right. From the seat (`hud.inside`) the revs are left to the dials of the car, and speed and gear stand beside the time, so that nothing covers the dashboard. The pace note stands in the upper right corner, 1.9rem wide, and waits until the start clock is gone: arrow and grade, small beside them the corner that follows at once, below them the rest of the note, the metres and a hairline that runs out. Below it a line says what is wrong and which key helps; the game does nothing by itself. Texts on the picture have a tight dark shadow instead of a box, checked on the brightest frames of the film.
* `1rem` = 100 px of a layout of 1920 x 1080, in steps of 1/24, so that lines and figures stay sharp in the usual windows. Classes for other shapes: `short` (low), `tight` (no key bar at the start), `narrow` (upright phone).
* The hints name keys or gamepad buttons, whichever was used last (`data-input` on `.ui`). There are no touch controls.
* `prefers-reduced-motion` switches the animations of the pages off.

## Speed

`update()` writes only what has changed: figures are strips that are moved with `transform`, texts are text nodes. Mean 0.003 ms, at most 0.4 ms. During a drive the browser needs about 0.05 ms per frame for style and layout.

## Dash display

A canvas of 1024 x 518 = the visible opening of the bezel, 88 x 44.5 mm. The renderer uses it as emission: sRGB to linear, times `DASH_EMISSION` (1.3, film units). Positions, sizes, colours and characters come from the film's `steering_wheel.py`; laid over a render of the wheel they coincide.

* While driving it shows what the film shows: gear, water and oil temperature. At the start line the two fields show revs and boost, after a split and at the finish time and difference.
* The car has no thermometers: the temperatures follow load and speed with some delay around the 89 and 103 °C of the film.
* The film has no rev bar, speed or oil pressure on this screen, so neither has the game. Revs are shown by the ten lamps above it, which are part of the car model: `ledColor(i)` and `ledsOn(rpm)` give the film's values.
* `draw()` returns true at most 30 times a second, while driving only when the gear or a temperature changes.

## How the assets are made

```
export FILM_DIR=... BUILD_DIR=...              # film project, folder for intermediate files; needs numpy and pillow with AVIF
blender -b --factory-startup --python src/ui/build/dash_outlines.py                          # characters and layout of the display -> BUILD_DIR/ui/dash_outlines.json
python src/ui/build/dash_font.py $BUILD_DIR/ui/dash_outlines.json src/ui/dashfont.ts
python src/ui/build/fonts.py FOLDER/node_modules/@fontsource-variable src/ui/type            # cuts of Archivo and Doto
```

* Typefaces: Archivo (text 500 and 700, headings wide italic) and Doto (printed figures), both SIL Open Font License 1.1.
* The characters of the dash are outlines of Blender's built-in font (`Bfont Regular`), which the film's scene uses. Blender's list of third-party licences does not name this font separately.

## Test

* `test/ui.html?screen=menu` shows every page with invented data, without the game; the parameters are listed in the file. `&bg=` puts any picture behind it. It keeps its data in the session storage, away from the season of the game.
* `node test/ui_keys.ts [folder for pictures]` goes through all pages with the keyboard only, then with a pretended gamepad and with the mouse, and checks 118 steps, entry form and championship among them. Both need the dev server.
