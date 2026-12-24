/** The pages that do not need the running game: loading screen, controls, credits, time card, and the page for browsers that cannot show the stage. */
import { small } from './follow';
import type { HudState } from '../types';
import { Flag, Txt, h, markup } from './dom';
import { clock, delta, distance, speed, type Units } from './format';
import { GAME, INVITE, LOGO, ORIGIN, TURN } from './identity';
import type { StageMap } from './map';
import { Recce } from './recce';
import { driveHints } from './hud';
import { keys, pads } from './widgets';

const p = (cls: string, ...t: (string | Node)[]) => h('p', cls, ...t);
const link = (cls: string, to: string, ...t: (string | Node)[]) => { const a = h('a', cls, ...t); a.href = to; a.target = '_blank'; a.rel = 'noopener'; return a; };

/** The name of the game: the word, and the year on a start number. */
/** The name of the game with the line of the two cars below it. */
export function heading(): HTMLElement { const [a, b] = GAME.duel; return h('div', 'heading', logo(), h('p', 'duel', h('span', '', a), h('i', '', 'vs.'), h('span', '', b))); }
export function logo(): HTMLElement { const e = h('div', 'brand', h('span', '', GAME.word), h('b', '', GAME.year)); e.setAttribute('role', 'heading'); e.setAttribute('aria-label', GAME.title); return e; }
/** The invitation in the corner of the menu. */
export function invitation(): HTMLAnchorElement { const a = link('made', INVITE.follow, h('small', '', 'Follow the game'), h('span', 'line', markup(LOGO), INVITE.name)); small(a); return a; }

// ------------------------------------------------------------------ loading
export interface LoadPage { el: HTMLElement; set(progress: number, step: string, detail?: string): void; tick(): void; /** the small game that shortens the time */ readonly recce: Recce }

const BARS = 40;
export function loadPage(): LoadPage {
  const step = new Txt(), detail = new Txt(), pct = new Txt(), name = h('b', 'step'), more = h('span', 'detail'), num = h('b', 'pct'); name.append(step.node); more.append(detail.node); num.append(pct.node, h('small', '', '%'));
  const bars = Array.from({ length: BARS }, () => h('i')), flags = bars.map(b => new Flag(b, 'on')), next = bars.map(b => new Flag(b, 'next'));
  const recce = new Recce(), el = h('section', 'load', markup(TURN), heading(), recce.el, h('div', 'state', num, h('div', '', name, more)), h('div', 'bars', ...bars), h('footer', 'hints', ...driveHints()));
  let target = 0, shown = 0, last = performance.now();
  return {
    el, recce,
    set(f, s, more) { target = Math.max(target, Math.min(1, f)); if (s) step.set(s); if (more !== undefined) detail.set(more); },
    tick() {
      const now = performance.now(), dt = Math.min(.1, (now - last) / 1000); last = now; recce.tick(now); shown += (target - shown) * (1 - Math.exp(-dt * 5)); if (target - shown < 5e-4) shown = target;
      const k = Math.floor(shown * BARS + 1e-6); flags.forEach((f, i) => f.set(i < k)); next.forEach((f, i) => f.set(i === k)); pct.set(String(Math.floor(shown * 100 + 1e-6)));      // the next bar blinks: a sign of life while one long step is running
    },
  };
}

// ------------------------------------------------------------------ controls
const CONTROLS: [group: string, rows: [string, string, string][]][] = [
  ['Driving', [['Throttle', '↑ / W', 'RT'], ['Brake, reverse', '↓ / S', 'LT'], ['Steer', '← → / A D', 'Left_stick'], ['Handbrake', 'Space', 'A'], ['Gear up, gear down', 'E Q / Shift Z', 'RB LB'], ['Back to the road', 'R', 'Y']]],
  ['View', [['Camera: back seat, cabin, eyes, behind', 'C', 'X'], ['Look back', 'V', 'B'], ['Look around, zoom', 'Mouse drag, Wheel', 'Right_stick'], ['Instruments on, off', 'H', ''], ['Full screen', 'F', '']]],
  ['Stage', [['Pause', 'Esc / P', 'Menu'], ['Restart', 'Enter', 'View']]]];
export function controlsPage(): HTMLElement {
  const body = h('div', 'body', h('header', '', h('h2', '', 'Controls'), h('span', 'th', 'Keyboard'), h('span', 'th', 'Gamepad')));
  for (const [g, rows] of CONTROLS) { const f = h('div', 'group', h('h3', '', g)); for (const [a, k, b] of rows) f.append(h('span', 'name', a), keys(k), b ? pads(b) : h('span')); body.append(f); } return body;
}

// ------------------------------------------------------------------ credits
const CREDITS: [string, string | (() => Node)][] = [[GAME.title, () => h('span', '', 'Directed by Michal Madej, ', link('author', INVITE.page, INVITE.name), ' on X. Made with Claude.')],
  ['Surfaces, plants and sky', 'Scans from Poly Haven, public domain (CC0), the plants by Rob Tuytel and Rico Cilliers. Thank you.'], ['Letters', 'Archivo by Omnibus-Type and Doto by Óliver Lalan, SIL Open Font License.'],
  ['Lancia Delta', 'After “Lancia Delta HF Integrale Evo 2” by TARANTULA (Sketchfab), CC BY 4.0, changed.'], ['Audi quattro, Audi Coupé', 'After “1980 Audi Ur Quattro” by Robert Doman (Sketchfab), CC BY 4.0, changed.'], ['BMW M3', 'After “[FREE] BMW M3 E30” by Martin Trafas (Sketchfab), CC BY 4.0, changed.'], ['Voice of the co-driver', 'Made with Chatterbox by Resemble AI, MIT. A computer voice, no real person.'], ['People beside the road', 'From the Microsoft Rocketbox Avatar Library, MIT, changed.'], ['Roads from maps', 'Course © OpenStreetMap contributors (ODbL). Heights © Environment Agency 2015, Copernicus EU-DEM, USGS. Wood © ESA WorldCover. In full: licences.txt.'], ['Championship', 'Results of 1988 from juwra.com. Makes and names belong to their owners, who have nothing to do with this game.'], ['Based on', () => h('span', '', link('author', ORIGIN.page, ORIGIN.name), '. Code under the ', link('author', ORIGIN.code, 'MIT licence'), ', artwork under ', link('author', ORIGIN.art, 'CC BY 4.0'), '. Changed: cars, roads, championship, people, colours, look and name.')], ['All licences', () => link('author', 'licences.txt', 'licences.txt')]];
export function creditsPage(): HTMLElement { const l = h('dl'); for (const [who, what] of CREDITS) l.append(h('dt', '', who), h('dd', '', typeof what === 'string' ? what : what())); return h('div', 'body', h('header', '', h('h2', '', 'Credits')), l); }

// ------------------------------------------------------------------ paper: the time card
const head = (left: string, line: string | Node, right: Node) => h('header', '', h('div', '', h('h2', '', left), p('', line)), right);
/** Something that was stamped or written on the form; n = number of the row, so that the ink is worn differently everywhere. */
const inked = <E extends HTMLElement>(e: E, n: number): E => { e.classList.add('inked'); e.style.setProperty('--n', String(n)); return e; };
/** A stamped time: the form has a box for every figure, colon and point are printed. */
function figures(t: string, n: number): Node[] {
  return [...t].map((c, i) => { if (!/\d/.test(c)) return h('span', 'pt', c); const b = inked(h('b', '', c), n), k = (i * 7 + n * 5) % 25; b.style.setProperty('--dx', String(k % 5 - 2)); b.style.setProperty('--dy', String((k * 3 >> 2) % 5 - 2)); return h('span', 'fig', b); });
}

export function card(s: HudState, map: StageMap | null, units: Units, driver = '', stage?: { title: string; rally: string; box: string; place: string; overall: string }): HTMLElement {
  const D = s.whole ? 0 : 2, r = s.result ?? { time: s.time, splits: [], penalties: 0, best: false, previousBest: null, topSpeed: 0 }, way = map ? map.finish - map.start : 1490, apart = (a: number, b: number) => s.whole ? Math.floor(a + 1e-6) - Math.floor(b + 1e-6) : a - b, whole = r.splits.length === (map?.splits.length ?? 3), best = r.best ? r.time : r.previousBest, rows = h('div', 'rows', h('span', 'th', 'Control'), h('span', 'th', 'Time'), h('span', 'th', stage ? 'To rival' : 'To best')); let n = 0;
  const row = (cls: string, a: string, b: string, time: Node[], diff: Node | string) => { rows.append(h('span', 'name ' + cls, a, h('small', '', b)), h('span', 'time ' + cls, ...time), h('span', 'diff ' + cls, typeof diff !== 'string' ? diff : diff ? inked(h('b', '', diff), n) : null)); n++; };
  r.splits.forEach((t, i) => { const d = s.splits[i]?.delta; row('', 'Split ' + (i + 1), map ? distance(map.splits[i] - map.start, units) : '', figures(clock(t, D, true), n), d == null ? '' : delta(apart(t, t - d), D)); }); if (r.penalties) row('red', 'Penalties', '', [inked(h('b', '', `+${r.penalties.toFixed(0)} s`), n)], h('small', '', stage ? 'in the time, a rule of the game' : 'in the time'));
  row('total', 'Finish', distance(way, units), figures(clock(r.time, D, true), n), r.previousBest !== null ? delta(apart(r.time, r.previousBest), D) : '');
  const foot = (a: string, b: string) => h('div', '', h('small', '', a), h('b', '', b)), place = stage ? [foot('On the stage', stage.place), foot('In the rally', stage.overall)] : [];
  return h('div', 'paper card', head(stage ? stage.title : 'Time card', driver ? h('span', 'who', 'Driver', inked(h('bdi', '', driver), 3)) : '', h('span', 'box', stage?.box ?? GAME.year)), rows, h('div', 'foot', foot('Top speed', `${speed(r.topSpeed, units)} ${units}`), foot('Average', whole ? `${speed(way / Math.max(1, r.time - r.penalties), units)} ${units}` : '–'), foot(stage ? 'Fastest rival' : 'Best time', best === null ? '–' : clock(best, D, true)), ...place), h('footer', '', stage?.rally ?? '', h('span', 'who', GAME.title)));
}

// ------------------------------------------------------------------ the browser draws with the slow one of two graphics cards
/** Chrome on Windows does not follow the wish for the fast card (crbug.com/369219127); only the settings of Windows help. */
export function slowGpuNote(name: string): HTMLElement {
  const way = h('span', 'path'); for (const w of ['Windows Settings', 'System', 'Display', 'Graphics']) way.append(h('span', '', w)); const card = name.replace(/\s*\((TM|R|C)\)/gi, '').trim();
  return h('aside', 'gpu', p('', `Your browser uses ${card || 'the built-in graphics chip'}. If you have a faster graphics card:`), way, p('', 'Add your browser there, choose High performance, then restart the browser.'));
}

// ------------------------------------------------------------------ cannot run
export function fatalPage(title: string, text: string[], reason = ''): HTMLElement {
  const again = h('button', 'again', 'Try again'); again.type = 'button'; again.addEventListener('click', () => location.reload()); const body = h('div', 'words', h('h1', '', title || 'This browser cannot show the stage'));
  if (title) for (const t of text) { if (t) body.append(p('', t)); }
  else {
    const t = h('div', 'table'); for (const [b, v] of [['Chrome, Edge', '113 or newer on Windows and Mac'], ['Safari', '26 or newer on Mac'], ['Firefox', '141 or newer on Windows, 147 on Macs with an Apple chip'], ['Linux', 'Chrome 144 or newer, not with every graphics card']]) t.append(h('b', '', b), h('span', '', v));
    body.append(p('', 'It is drawn with WebGPU. These browsers have it:'), t, p('small', 'Is yours on the list? Then turn on hardware acceleration in its settings and update the graphics driver.'));
  }
  if (reason) body.append(p('small', reason)); body.append(again); return h('section', 'fatal', h('div', 'tape'), body, h('div', 'tape'));
}
