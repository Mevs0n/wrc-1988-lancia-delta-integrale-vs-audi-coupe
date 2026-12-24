/** People beside the road in the clothes of November 1988: groups of spectators on the inside of the bends, marshals at the start, the finish and the stop, a few alone in the wood.
 *  Plain TypeScript without WebGPU: shapes, places and the way they step back from the car. src/render/people.ts draws them. Rules: docs/people.md. */
import { SHOTS } from '../game/cameras.ts';
import { FINISH, paceNotes, START } from '../game/stage.ts';
import type { Track } from './track.ts';
import { lay } from './laid.ts';
import type { Solid, SolidKind } from './track.ts';

type P3 = [number, number, number];
/** Which colour of the person a vertex takes (index in Person.colours). */
export const SLOT = { skin: 0, hair: 1, coat: 2, legs: 3, boots: 4, hat: 5, extra: 6, vest: 7 } as const;
type Slot = keyof typeof SLOT;
export type Pose = 'pockets' | 'crossed' | 'camera' | 'cup' | 'wave' | 'whistle' | 'board' | 'down' | 'push';
export type Head = 'beanie' | 'cap' | 'hair' | 'hood' | 'long';
export interface Variant { pose: Pose; head: Head; coat: 'short' | 'long' | 'shirt'; vest?: boolean; /** wellingtons over the trousers */ wellies?: boolean; /** narrower shoulders, wider hips, no beard */ woman?: boolean }
export const VARIANTS: Variant[] = [
  { pose: 'pockets', head: 'beanie', coat: 'short', wellies: true }, { pose: 'crossed', head: 'cap', coat: 'long', wellies: true }, { pose: 'camera', head: 'hair', coat: 'short' }, { pose: 'cup', head: 'beanie', coat: 'short' },
  { pose: 'wave', head: 'hair', coat: 'short', wellies: true }, { pose: 'pockets', head: 'hood', coat: 'long' }, { pose: 'down', head: 'cap', coat: 'long', wellies: true }, { pose: 'pockets', head: 'hair', coat: 'short' }, { pose: 'camera', head: 'cap', coat: 'long', wellies: true },
  // marshals
  { pose: 'whistle', head: 'beanie', coat: 'short', vest: true, wellies: true }, { pose: 'board', head: 'cap', coat: 'long', vest: true, wellies: true }, { pose: 'down', head: 'beanie', coat: 'long', wellies: true },
  // mild weather: light jackets, shoes
  { pose: 'pockets', head: 'cap', coat: 'short' }, { pose: 'crossed', head: 'hair', coat: 'short' }, { pose: 'cup', head: 'hair', coat: 'short' }, { pose: 'wave', head: 'hair', coat: 'short' }, { pose: 'whistle', head: 'cap', coat: 'short', vest: true }, { pose: 'board', head: 'hair', coat: 'short', vest: true }, { pose: 'down', head: 'cap', coat: 'short' },
  // heat: short sleeves
  { pose: 'pockets', head: 'hair', coat: 'shirt' }, { pose: 'crossed', head: 'cap', coat: 'shirt' }, { pose: 'camera', head: 'hair', coat: 'shirt' }, { pose: 'down', head: 'cap', coat: 'shirt' }, { pose: 'wave', head: 'hair', coat: 'shirt' }, { pose: 'whistle', head: 'cap', coat: 'shirt', vest: true }, { pose: 'board', head: 'hair', coat: 'shirt', vest: true },
  // women: cold, mild, heat
  { pose: 'crossed', head: 'long', coat: 'long', wellies: true, woman: true }, { pose: 'pockets', head: 'beanie', coat: 'short', wellies: true, woman: true }, { pose: 'cup', head: 'long', coat: 'short', woman: true }, { pose: 'pockets', head: 'long', coat: 'short', woman: true }, { pose: 'down', head: 'long', coat: 'shirt', woman: true }, { pose: 'crossed', head: 'long', coat: 'shirt', woman: true },
  // whoever pushes a car: arms forwards. Cold, mild, heat
  { pose: 'push', head: 'beanie', coat: 'short', wellies: true }, { pose: 'push', head: 'cap', coat: 'short' }, { pose: 'push', head: 'hair', coat: 'shirt' },
];
/** What somebody looks like while pushing. */
export const PUSHING = { cold: 32, mild: 33, hot: 34 };
/** Things that belong to the marshals: table of the time control with clock and cards, fire extinguisher, ambulance, board of the RAC Rally, arrows for a stage without pace notes. The banner is a bed sheet between two poles that fans have painted: the account on X that the game invites to. */
export type Thing = 'table' | 'extinguisher' | 'ambulance' | 'rac' | 'left' | 'right' | 'helicopter' | 'banner';
export const THINGS: Thing[] = ['table', 'extinguisher', 'ambulance', 'rac', 'left', 'right', 'helicopter', 'banner'], FIRST_THING = VARIANTS.length;
/** Kinds by weather. Marshals: with a whistle, with a board, without anything. */
const CROWD = { cold: [0, 1, 2, 3, 4, 5, 6, 7, 8, 26, 27, 28], mild: [2, 7, 12, 13, 14, 15, 28, 29], hot: [19, 20, 21, 22, 23, 30, 31] }, MARSHAL = { cold: [9, 10, 11], mild: [16, 17, 18], hot: [24, 25, 22] };
/** Variant of a policeman (a marshal in jacket has the same one). */
export const POLICE = 18;

// ---------------------------------------------------------------- shapes
interface Ring { c: P3; a: number; b: number }
const sub = (p: P3, q: P3): P3 => [p[0] - q[0], p[1] - q[1], p[2] - q[2]], cross = (a: P3, b: P3): P3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a: P3): P3 => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

/** Floats per vertex: x y z, normal, slot, brightness, part of the head (0 or 1). */
export const STRIDE = 9;
class Mesh {
  v: number[] = []; i: number[] = [];
  readonly fine: boolean;
  constructor(fine: boolean) { this.fine = fine; }
  /** Skin over rings along a line; a = half width across, b = half depth. A ring of size 0 closes the end. */
  tube(rings: Ring[], slot: Slot, o: { seg?: number; head?: boolean; shade?: number; ref?: P3 } = {}) {
    const n = this.fine ? o.seg ?? 10 : Math.max(5, Math.round((o.seg ?? 10) * .55)), first = this.v.length / STRIDE, at: P3[] = [], N: P3[] = [], ref = o.ref ?? [0, 1, 0];
    rings.forEach((r, k) => { const t = unit(sub(rings[Math.min(k + 1, rings.length - 1)].c, rings[Math.max(k - 1, 0)].c)), x = unit(cross(ref, t)), y = cross(t, x); for (let j = 0; j < n; j++) { const w = j / n * 2 * Math.PI, c = Math.cos(w) * Math.max(r.a, 1e-4), s = Math.sin(w) * Math.max(r.b, 1e-4); at.push([r.c[0] + x[0] * c + y[0] * s, r.c[1] + x[1] * c + y[1] * s, r.c[2] + x[2] * c + y[2] * s]); N.push([0, 0, 0]); } });
    const tri = (a: number, b: number, c: number) => { const f = cross(sub(at[b], at[a]), sub(at[c], at[a])); if (Math.hypot(...f) < 1e-9) return; for (const q of [a, b, c]) for (let k = 0; k < 3; k++) N[q][k] += f[k]; this.i.push(first + a, first + b, first + c); };
    for (let k = 0; k + 1 < rings.length; k++) for (let j = 0; j < n; j++) { const a = k * n + j, b = k * n + (j + 1) % n; tri(a, b, b + n); tri(a, b + n, a + n); }
    // the points of a closed end lie on each other: they share one normal
    for (const k of [0, rings.length - 1]) if (rings[k].a < 1e-3) { const s: P3 = [0, 0, 0]; for (let j = 0; j < n; j++) for (let q = 0; q < 3; q++) s[q] += N[k * n + j][q]; for (let j = 0; j < n; j++) N[k * n + j] = [...s]; }
    at.forEach((p, k) => this.v.push(...p, ...unit(N[k]), SLOT[slot], o.shade ?? 1, o.head ? 1 : 0));
  }
  /** Flat piece, seen from the side from which its corners run counter-clockwise. */
  quad(a: P3, b: P3, c: P3, d: P3, slot: Slot) { const n = unit(cross(sub(b, a), sub(c, a))), f = this.v.length / STRIDE; for (const p of [a, b, c, d]) this.v.push(...p, ...n, SLOT[slot], 1, 0); this.i.push(f, f + 1, f + 2); if (c !== d) this.i.push(f, f + 2, f + 3); }
  box(c: P3, h: P3, slot: Slot, shade = 1, head = false) { for (let k = 0; k < 3; k++) for (const e of [-1, 1]) { const n: P3 = [0, 0, 0]; n[k] = e; const u = (k + 1) % 3, w = (k + 2) % 3, f = this.v.length / STRIDE; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const p: P3 = [...c]; p[k] += e * h[k]; p[u] += a * h[u]; p[w] += b * h[w]; this.v.push(...p, ...n, SLOT[slot], shade, head ? 1 : 0); } this.i.push(...(e > 0 ? [f, f + 1, f + 2, f, f + 2, f + 3] : [f, f + 2, f + 1, f, f + 3, f + 2])); } }
}
/** Colours of a thing by SLOT (0xRRGGBB); the vest slot is the face with the picture on it. */
export const PAINT: Record<Thing, number[]> = {
  table: [0xe8e4d8, 0x2a2b2d, 0x8a6a45, 0x6d7074, 0x1b1c1e, 0x9a2a24, 0xd8d5ca, 0xf0eee6], extinguisher: [0, 0x151515, 0xa81c16, 0, 0x151515, 0, 0, 0xe8e4d8], ambulance: [0x2c363b, 0x15191c, 0xe9e8e2, 0xc4501c, 0x141517, 0x2447a8, 0x8f9396, 0xe9e8e2],
  rac: [0, 0, 0x6b5238, 0x6b5238, 0, 0, 0, 0xeeeade], left: [0, 0, 0x6b5238, 0x6b5238, 0, 0, 0, 0xeeeade], right: [0, 0, 0x6b5238, 0x6b5238, 0, 0, 0, 0xeeeade], helicopter: [0x20282c, 0x1a1b1d, 0xe6e4dc, 0xb0261c, 0x1a1b1d, 0x26282a, 0x8f9396, 0xe6e4dc], banner: [0, 0, 0x6b5238, 0x6b5238, 0, 0, 0, 0xf0efe8],
};
/** Shape of a thing; it looks along +y like a person. */
export function thing(t: Thing, fine: boolean): Mesh {
  const m = new Mesh(fine), up: P3 = [0, 1, 0]; const post = (x: number, y: number, h: number, r = .022) => m.tube([R(x, y, h, 0), R(x, y, h, r), R(x, y, -.12, r)].reverse(), 'coat', { seg: 6 });
  if (t === 'table') {
    m.box([0, 0, .74], [.60, .30, .015], 'coat'); for (const x of [-.54, .54]) for (const y of [-.24, .24]) m.box([x, y, .36], [.014, .014, .365], 'legs');
    m.box([-.36, .02, .875], [.10, .05, .12], 'boots'); m.box([-.36, .073, .885], [.082, .004, .082], 'vest'); m.box([-.36, .079, .905], [.004, .003, .030], 'hair'); m.box([-.342, .079, .885], [.022, .003, .004], 'hair');         // clock with two hands
    m.box([.06, .04, .764], [.15, .11, .008], 'skin'); m.box([.38, -.02, .795], [.10, .08, .04], 'hat'); m.tube([R(.20, -.16, .756, 0), R(.20, -.16, .757, .042), R(.20, -.16, .98, .042), R(.20, -.16, 1.0, .026), R(.20, -.16, 1.05, .026), R(.20, -.16, 1.051, 0)], 'extra', { seg: 8 });        // cards, box, thermos
  } else if (t === 'extinguisher') { m.tube([R(0, 0, 0, 0), R(0, 0, .003, .075), R(0, 0, .46, .075), R(0, 0, .53, .035), R(0, 0, .56, .022), R(0, 0, .561, 0)], 'coat', { seg: 10 }); m.box([0, .03, .585], [.014, .07, .012], 'boots'); m.box([0, .076, .30], [.045, .004, .06], 'vest'); }
  else if (t === 'ambulance') {
    // a van of the seventies with a high roof: outline seen from the side (y forwards, z), 1.9 m wide
    const side: [number, number][] = [[-2.25, .42], [2.18, .42], [2.28, .62], [2.24, .98], [1.62, 1.16], [1.10, 1.90], [.95, 2.32], [.70, 2.42], [-2.10, 2.42], [-2.25, 2.30]], W = .95, slot = (k: number): Slot => k === 4 ? 'skin' : 'coat';
    side.forEach(([y0, z0], k) => { const [y1, z1] = side[(k + 1) % side.length]; m.quad([-W, y1, z1], [W, y1, z1], [W, y0, z0], [-W, y0, z0], slot(k)); }); for (const e of [-1, 1]) for (let k = 1; k + 1 < side.length; k++) { const p = ([y, z]: [number, number]): P3 => [e * W, y, z]; const [a, b, c] = [p(side[0]), p(side[k]), p(side[k + 1])]; if (e > 0) m.quad(a, b, c, c, 'coat'); else m.quad(a, c, b, b, 'coat'); }
    for (const e of [-1, 1]) { m.box([e * W, -.35, 1.28], [.006, 1.88, .10], 'legs'); m.box([e * W, .98, 1.62], [.008, .27, .21], 'skin'); m.box([e * W, -.2, 1.75], [.008, .38, .17], 'skin'); m.box([e * .70, 2.262, .80], [.13, .02, .09], 'vest', 1.1); m.box([e * .52, -2.255, 1.75], [.30, .01, .24], 'skin'); m.box([e * 1.02, 1.30, 1.42], [.05, .02, .10], 'boots'); for (const y of [-1.45, 1.45]) { m.tube([R(e * .98, y, .33, 0), R(e * .98, y, .33, .31), R(e * .92, y, .33, .33), R(e * .72, y, .33, .33), R(e * .72, y, .33, 0)].reverse(), 'boots', { seg: 14, ref: up }); m.tube([R(e * 1.0, y, .33, 0), R(e * 1.0, y, .33, .17), R(e * .96, y, .33, .18)].reverse(), 'extra', { seg: 10, ref: up }); } }
    m.box([0, 2.265, .80], [.55, .012, .075], 'boots'); m.box([0, 2.27, .52], [.93, .05, .06], 'extra'); m.box([0, -2.27, .52], [.93, .04, .06], 'extra'); m.tube([R(0, .55, 2.41, 0), R(0, .55, 2.415, .09), R(0, .55, 2.53, .08), R(0, .55, 2.57, .04), R(0, .55, 2.575, 0)], 'hat', { seg: 10 });
  } else if (t === 'helicopter') {
    // a light one with a glass nose, 9 m long without the rotor; the rotor is the part that turns (the "head")
    const H = (y: number, z: number, a: number, b = a): Ring => ({ c: [0, y, z], a, b }), along = { ref: [0, 0, 1] as P3 };
    m.tube([H(2.75, 1.25, 0), H(2.70, 1.25, .30, .28), H(2.30, 1.32, .66, .62), H(1.60, 1.42, .84, .82), H(.95, 1.48, .88, .88)], 'skin', { ...along, seg: 14 }); m.tube([H(.97, 1.48, .885, .885), H(.1, 1.48, .88, .88), H(-1.0, 1.50, .74, .76), H(-1.7, 1.66, .36, .42), H(-1.9, 1.70, .20, .24), H(-5.9, 1.92, .10, .12), H(-6.0, 1.92, 0)], 'coat', { ...along, seg: 14 }); m.box([0, -.4, 1.42], [.885, .75, .07], 'legs');
    m.box([0, -.25, 2.42], [.36, .85, .20], 'coat'); m.box([0, -5.75, 2.32], [.03, .22, .62], 'legs'); m.box([0, -4.9, 1.88], [.85, .16, .02], 'coat'); m.tube([R(.14, -5.85, 1.95, 0), R(.14, -5.85, 1.95, .80), R(.16, -5.85, 1.95, .80), R(.16, -5.85, 1.95, 0)], 'boots', { seg: 12, ref: up });
    for (const e of [-1, 1]) { m.tube([R(e * .95, 1.75, .18, 0), R(e * .95, 1.7, .12, .04), R(e * .95, -1.3, .08, .04), R(e * .95, -1.35, .08, 0)], 'extra', { ...along, seg: 6 }); for (const y of [.9, -.7]) m.tube([R(e * .55, y, .85, .035), R(e * .95, y, .10, .035)], 'extra', { ...along, seg: 6 }); }
    m.tube([R(0, 0, 2.5, .09), R(0, 0, 2.95, .07), R(0, 0, 2.96, 0)], 'extra', { seg: 8 }); m.box([0, 0, 2.92], [5.3, .13, .012], 'boots', 1, true); m.box([0, 0, 2.94], [.13, 5.3, .012], 'boots', 1, true);
  } else if (t === 'banner') {
    // the cloth hangs a little between the poles, both sides are painted
    const W = 2.1, N = 10, x = (k: number) => -W + 2 * W * k / N, sag = (k: number) => -.07 * (1 - (x(k) / W) ** 2), back = (k: number) => .05 * Math.sin(k * 1.9); for (const e of [-W, W]) post(e, -.02, 2.65, .025);
    for (let k = 0; k < N; k++) for (const e of [1, -1]) { const p = (j: number, z: number): P3 => [x(j), back(j) + e * .006, z + sag(j)], a = p(k, 1.75), b = p(k + 1, 1.75), c = p(k + 1, 2.55), d = p(k, 2.55); if (e > 0) m.quad(b, a, d, c, 'vest'); else m.quad(a, b, c, d, 'vest'); }
  } else { const w = t === 'rac' ? 1.15 : .36, z = t === 'rac' ? 1.25 : 1.05, h = t === 'rac' ? .23 : .25; for (const x of t === 'rac' ? [-1.0, 1.0] : [0]) post(x, -.035, z + h); m.box([0, 0, z], [w, .010, h], 'vest'); }
  return m;
}
const R = (x: number, y: number, z: number, a: number, b = a): Ring => ({ c: [x, y, z], a, b });
/** Elbow and hand of the right arm (x > 0) and of the left one, in metres; the person looks along +y. */
const ARMS: Record<Pose, [[P3, P3], [P3, P3]]> = {
  pockets: [[[.31, -.07, 1.13], [.215, .10, .95]], [[-.31, -.07, 1.13], [-.215, .10, .95]]], crossed: [[[.29, .07, 1.15], [-.07, .215, 1.20]], [[-.29, .07, 1.13], [.08, .20, 1.13]]], camera: [[[.23, .20, 1.24], [.075, .19, 1.575]], [[-.23, .20, 1.24], [-.075, .21, 1.555]]],
  cup: [[[.29, .03, 1.13], [.12, .27, 1.24]], [[-.31, -.07, 1.13], [-.215, .10, .95]]], wave: [[[.36, .06, 1.58], [.30, .13, 1.86]], [[-.28, -.02, 1.13], [-.27, .05, .87]]], whistle: [[[.27, .16, 1.22], [.045, .165, 1.55]], [[-.28, -.02, 1.13], [-.27, .05, .87]]],
  board: [[[.27, .08, 1.13], [.07, .30, 1.14]], [[-.27, .08, 1.13], [-.12, .29, 1.10]]], push: [[[.25, .20, 1.20], [.20, .50, 1.14]], [[-.25, .20, 1.20], [-.20, .50, 1.14]]], down: [[[.28, -.02, 1.13], [.275, .05, .87]], [[-.28, -.02, 1.13], [-.275, .05, .87]]],
};
/** One person, 1.75 m tall, feet at the origin. `fine` = seen from near. */
export function shape(o: Variant, fine: boolean): Mesh {
  const m = new Mesh(fine);
  for (const e of [-1, 1]) {
    const f = e < 0 ? .05 : -.03;                                                                                     // one foot stands a little in front
    m.tube([R(e * .090, .01, .90, .088, .100), R(e * .103, .02 + f * .4, .70, .084, .090), R(e * .115, .03 + f * .8, .49, .068, .073), R(e * .12, f, .30, .066, .070), R(e * .12, f - .01, .07, .060, .066)], 'legs', { shade: .95 });
    if (o.wellies) m.tube([R(e * .12, f, .405, .0, .0), R(e * .12, f, .40, .077, .083), R(e * .12, f, .24, .071, .077), R(e * .12, f - .01, .09, .058, .070)], 'boots', { shade: 1.1 });
    m.tube([R(e * .12, f - .10, .045, 0), R(e * .12, f - .085, .05, .042, .046), R(e * .122, f, .06, .049, .060), R(e * .128, f + .10, .045, .052, .044), R(e * .131, f + .165, .036, .040, .034), R(e * .132, f + .19, .032, 0)], 'boots', { ref: [0, 0, 1], seg: 8 });
  }
  const W = o.woman ? .90 : 1, hip = o.woman ? 1.05 : 1, low = o.coat === 'long' ? .56 : .80, thin = o.coat === 'shirt' ? -.014 : 0, body = (g: number, z0: number): Ring[] => [R(0, .01, z0 + .03, 0), R(0, .01, z0, .205 * hip + g, .155 * hip + g), R(0, .01, z0 + .06, .212 * hip + g, .160 * hip + g), R(0, 0, 1.0, .200 + g, .150 + g), R(0, 0, 1.16, .212 * W + g, .156 * W + g), R(0, 0, 1.30, .222 * W + g, .150 + g), R(0, -.005, 1.40, .190 * W + g, .122 + g), R(0, -.01, 1.46, .118 + g, .092 + g)];
  m.tube([...body(thin, low), ...(thin ? [R(0, .003, 1.487, .074, .078), R(0, .003, 1.482, 0)] : [R(0, 0, 1.50, .086, .086), R(0, .005, 1.535, .083, .086), R(0, .005, 1.53, 0)])], 'coat', { seg: 14 }); if (fine && o.coat !== 'shirt') m.tube([R(0, .163, low + .02, .012, .006), R(0, .157, 1.0, .012, .006), R(0, .158, 1.2, .012, .006), R(0, .118, 1.42, .012, .006)], 'coat', { seg: 5, shade: .45 });                // zip
  if (o.vest) m.tube([R(0, .01, .90, 0), ...body(.014 + thin, .86).slice(1, 7), R(0, -.01, 1.455, .13, .10), R(0, -.01, 1.45, 0)], 'vest', { seg: 14 });
  ARMS[o.pose].forEach(([q, h], k) => {
    const e = k ? -1 : 1, s: P3 = [e * .205 * W, -.005, 1.385], up = o.pose === 'wave' && !k, mid = (a: P3, b: P3, t: number): P3 => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t], ref: P3 = up ? [0, 1, 0] : [e, .3, 0], ring = (c: P3, r: number): Ring => ({ c, a: r, b: r });
    m.tube([ring(mid(s, q, -.12), 0), ring(mid(s, q, -.05), .058), ring(mid(s, q, .12), .073), ring(mid(s, q, .55), .065), ...(o.coat === 'shirt' ? [ring(mid(s, q, .70), .068), ring(mid(s, q, .69), 0)] : [ring(mid(s, q, .92), .060), ring(mid(q, h, .10), .058), ring(mid(q, h, .55), .052), ring(mid(q, h, .88), .046), ring(mid(q, h, .89), 0)])], 'coat', { ref, shade: .97, seg: 9 });
    if (o.coat === 'shirt') m.tube([ring(mid(s, q, .60), 0), ring(mid(s, q, .61), .046), ring(mid(s, q, .95), .043), ring(mid(q, h, .15), .044), ring(mid(q, h, .55), .037), ring(mid(q, h, .92), .029), ring(mid(q, h, .93), 0)], 'skin', { ref, shade: .95, seg: 8 });
    if (o.pose !== 'pockets' && !(o.pose === 'cup' && k)) m.tube([ring(mid(q, h, .86), 0), ring(mid(q, h, .88), .034), ring(mid(q, h, 1.0), .046), ring(mid(q, h, 1.14), .040), ring(mid(q, h, 1.22), .018), ring(mid(q, h, 1.24), 0)], k || !up ? 'extra' : 'skin', { ref, seg: 7, shade: .55 });
  });
  // neck, head, nose, ears
  m.tube([R(0, 0, 1.46, .055), R(0, .01, 1.58, .054)], 'skin', { head: true, shade: .8, seg: 8 });
  m.tube([R(0, .025, 1.527, 0), R(0, .028, 1.535, .034, .040), R(0, .022, 1.56, .055, .072), R(0, .015, 1.60, .068, .090), R(0, .010, 1.65, .075, .098), R(0, .006, 1.70, .076, .098), R(0, 0, 1.745, .060, .080), R(0, 0, 1.765, .03, .04), R(0, 0, 1.77, 0)], 'skin', { head: true, seg: 12 });
  if (fine) { m.tube([R(0, .100, 1.675, 0), R(0, .106, 1.66, .010, .009), R(0, .118, 1.635, .014, .013), R(0, .108, 1.618, .013, .010), R(0, .100, 1.612, 0)], 'skin', { head: true, seg: 6, shade: 1.03 }); for (const e of [-1, 1]) m.tube([R(e * .076, 0, 1.612, 0), R(e * .079, 0, 1.62, .008, .014), R(e * .082, -.004, 1.655, .009, .019), R(e * .078, -.004, 1.675, 0)], 'skin', { head: true, seg: 6, shade: .9 }); }
  if (o.head === 'beanie') m.tube([R(0, .003, 1.70, 0), R(0, .003, 1.672, .080, .103), R(0, .001, 1.70, .086, .109), R(0, 0, 1.722, .083, .106), R(0, -.002, 1.765, .073, .092), R(0, -.004, 1.80, .046, .058), R(0, -.004, 1.813, .012), R(0, -.004, 1.815, .026), R(0, -.004, 1.838, .034), R(0, -.004, 1.862, .022), R(0, -.004, 1.868, 0)], 'hat', { head: true, seg: 12 });
  if (o.head !== 'beanie' && o.head !== 'long') m.tube([R(0, -.045, 1.56, 0), R(0, -.040, 1.565, .058, .056), R(0, -.028, 1.62, .078, .082), R(0, -.020, 1.68, .085, .092), R(0, -.004, 1.73, .080, .102), R(0, 0, 1.775, .058, .076), R(0, 0, 1.795, 0)], 'hair', { head: true, seg: 11 });
  if (o.head === 'long') m.tube([R(0, -.055, 1.38, 0), R(0, -.055, 1.385, .088, .042), R(0, -.050, 1.46, .096, .060), R(0, -.036, 1.56, .092, .076), R(0, -.026, 1.64, .092, .088), R(0, -.012, 1.72, .088, .104), R(0, 0, 1.775, .064, .082), R(0, 0, 1.80, 0)], 'hair', { head: true, seg: 11 });
  if (o.head === 'cap') { m.tube([R(0, 0, 1.735, 0), R(0, 0, 1.728, .088, .108), R(0, .006, 1.752, .098, .124), R(0, .004, 1.782, .086, .110), R(0, 0, 1.800, .04, .05), R(0, 0, 1.802, 0)], 'hat', { head: true, seg: 12 }); m.tube([R(0, .09, 1.728, 0), R(0, .10, 1.735, .062, .012), R(0, .145, 1.728, .052, .010), R(0, .165, 1.722, 0)], 'hat', { head: true, ref: [0, 0, 1], seg: 8, shade: .85 }); }
  if (o.head === 'hood') m.tube([R(0, -.03, 1.47, 0), R(0, -.03, 1.475, .10, .09), R(0, -.045, 1.56, .100, .098), R(0, -.040, 1.66, .104, .112), R(0, -.025, 1.75, .096, .112), R(0, -.02, 1.80, .062, .075), R(0, -.02, 1.818, 0)], 'coat', { head: true, seg: 12, shade: .93 });
  if (o.pose === 'camera') { m.box([0, .185, 1.665], [.070, .024, .044], 'boots', .8, true); m.tube([R(0, .20, 1.662, .032), R(0, .27, 1.660, .036), R(0, .29, 1.660, .038), R(0, .285, 1.660, 0)], 'boots', { head: true, ref: [0, 0, 1], seg: 9, shade: 1.2 }); }
  if (o.pose === 'cup') m.tube([R(.115, .30, 1.225, 0), R(.115, .30, 1.226, .028), R(.115, .30, 1.31, .034), R(.115, .30, 1.30, 0)], 'hat', { seg: 8 });
  if (o.pose === 'board') m.box([-.02, .335, 1.16], [.115, .006, .155], 'skin', 1.35);
  return m;
}

// ---------------------------------------------------------------- places
export interface Person { x: number; y: number; z: number; s: number; d: number; /** direction of the eyes, 0 = north, clockwise */ yaw: number; size: number; variant: number; /** 0xRRGGBB, sRGB, by SLOT */ colours: number[]; marshal: boolean }
/** Tape between two stakes, places in the world. */
export interface Tape { a: P3; b: P3 }
/** things: `variant` counts on from FIRST_THING, they never move */
export interface Plan { people: Person[]; tapes: Tape[]; things: Person[] }
/** How many of the spectators there are (1 = Lombard RAC Rally 1988, a stage in the forest), and which clothes: nobody wears a woollen hat in Greece. */
export interface Crowd { crowd: number; dress: 'cold' | 'mild' | 'hot'; /** most people there have dark skin; missing = light */ skin?: 'dark'; /** false = an open road without tape */ tape?: boolean; /** policemen between the spectators: the colour of their uniform */ police?: number; /** another number, other people */ seed?: number; /** the helicopter of a works team flies ahead of the car */ helicopter?: boolean; /** RAC Rally: board of the sponsor, arrows at the corners because there are no pace notes */ rac?: boolean }
export const RAC: Crowd = { crowd: 1, dress: 'cold' };

const SKIN = [0xc99a80, 0xd2a68c, 0xbd8a70, 0xd8ae97, 0xc48f76], DARK = [0x4a3024, 0x5b3b2b, 0x3d271d, 0x6a4734, 0x50342a], BLACK = [0x17130f, 0x1b1613, 0x211a16], HAIR = [0x2a1d15, 0x3b2a1d, 0x5b432c, 0x17130f, 0x77716a, 0x8a6b42];
/** Waxed and quilted jackets, anoraks; a few loud ones between many quiet ones. */
const COAT = { cold: [0x3f4430, 0x3f4430, 0x2b3527, 0x23293a, 0x1f2430, 0x4a3b2b, 0x5a4e3c, 0x34373b, 0x7a1f22, 0x23457f, 0xb4481d, 0x1c5a4a], mild: [0x3f4430, 0x2b3550, 0x6b6f76, 0x7a1f22, 0x35598c, 0xc9c2b2, 0x55432f], hot: [0xd8d4c8, 0xc4473a, 0xe0c25a, 0x5f8fbf, 0xefece4, 0x7da36a] };
const LEGS = [0x2f3f5c, 0x3b4c6a, 0x263349, 0x3c3a30, 0x4d4638, 0x22242a], BOOTS = { wellies: [0x24301f, 0x2b3a26, 0x15171a], shoes: [0x2b1f17, 0x17181a, 0x4a3626] }, HAT = [0x8a2226, 0x22335c, 0x2c4a33, 0x5b5346, 0xb8b0a0, 0x2a2a2c, 0xa8752a], GLOVE = [0x25262a, 0x4b3a2a, 0x5b2024, 0x2c3a55], VEST = [0xf2611a, 0xf2611a, 0xe8e02a];

/** Numbers that are the same on every computer. */
const dice = (seed: number) => () => { seed = seed + 0x6d2b79f5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
/** Nobody stands nearer to the middle of the road. */
export const NEAREST = 4.3;

/** back = the stage is driven the other way round: the tape at the finish of the film is not there. */
export function placePeople(track: Track, o: Crowd = RAC, back = false): Plan {
  const rnd = dice(1988 + (o.seed ?? 0) * 7919), pick = <T>(a: readonly T[]) => a[Math.floor(rnd() * a.length)], people: Person[] = [], tapes: Tape[] = [], things: Person[] = [], P = track.sample(0), w = { x: 0, y: 0, z: 0 };
  const free = (s: number, d: number) => {
    if (Math.abs(d) < NEAREST || Math.abs(d) > 13) return false; track.toWorld(s, d, w); const at = track.project(w.x, w.y, s); if (Math.abs(at.d) < NEAREST) return false;                                          // not on the other side of a hairpin
    const z = track.height(s, d); if (Math.abs(track.height(s + .5, d) - z) > .38 || Math.abs(track.height(s, d + .5) - z) > .38 || track.surface(s, d).water > .004) return false;
    for (const q of track.solidsNear(w.x, w.y, 2.2)) if (Math.hypot(q.x - w.x, q.y - w.y) < q.r + (q.kind === 'fixed' ? .85 : .30)) return false;
    for (const p of people) if (Math.hypot(p.x - w.x, p.y - w.y) < .62) return false;
    for (const p of things) if (Math.hypot(p.x - w.x, p.y - w.y) < (THINGS[p.variant - FIRST_THING] === 'ambulance' ? 2.8 : .95)) return false;
    // the cameras of the replay see the road, not a back
    for (const c of SHOTS) if (c.kind === 'stand' && Math.abs(c.s! - s) < 6 && Math.sign(c.d!) === Math.sign(d)) return false;
    w.z = z; return true;
  };
  const add = (s: number, d: number, marshal: boolean, role?: number) => {
    if (!free(s, d)) return false; const at = { ...w }, v = role === undefined ? pick(CROWD[o.dress]) : MARSHAL[o.dress][role], kind = VARIANTS[v]; track.sample(s, P); const look = P.heading + (d > 0 ? -Math.PI / 2 : Math.PI / 2), cold = o.dress === 'cold', coat = marshal && o.dress !== 'hot' ? pick(COAT.cold.slice(0, 8)) : pick(COAT[o.dress]), dark = o.skin === 'dark' && rnd() < .9, skin = pick(dark ? DARK : SKIN);
    people.push({ x: at.x, y: at.y, z: at.z - .015, s, d, yaw: look + (d > 0 ? -.3 : .3) + (rnd() - .5) * .8, size: marshal ? .97 + rnd() * .07 : (rnd() < .1 ? .74 + rnd() * .12 : .92 + rnd() * .13) * (kind.woman ? .95 : 1), variant: v, marshal, colours: [skin, pick(dark ? BLACK : HAIR), coat, pick(LEGS), pick(kind.wellies ? BOOTS.wellies : BOOTS.shoes), pick(HAT), cold ? pick(GLOVE) : skin, pick(VEST)] }); return true;
  };
  const group = (s0: number, side: number, n: number, long: number) => { let got = 0; for (let k = 0; k < n * 14 && got < n; k++) if (got && rnd() < .55) { const q = people[people.length - 1], e = rnd() < .5 ? -1 : 1; if (Math.abs(q.s - s0) < long + 2 && add(q.s + e * (.66 + rnd() * .30), side * Math.max(NEAREST + .3, Math.abs(q.d) + (rnd() - .5) * .5), false)) got++; } else if (add(s0 + (rnd() + rnd() - 1) * long, side * (NEAREST + .5 + rnd() * rnd() * 5.5), false)) got++; return got; };
  const tape = (s0: number, s1: number, side: number) => { if (o.tape === false) return; let last: P3 | null = null; for (let s = s0; s <= s1; s += 4) { const d = side * (NEAREST - .25); track.toWorld(s, d, w); const p: P3 = [w.x, w.y, track.height(s, d)], shut = track.solidsNear(w.x, w.y, 1).some(q => q.kind === 'fixed' && Math.hypot(q.x - p[0], q.y - p[1]) < q.r + .1); if (last && !shut) tapes.push({ a: last, b: p }); last = shut ? null : p; } };

  // time control in front of the start, table and extinguisher at the stop, ambulance where there is room near the start
  const put = (t: Thing, s: number, d: number, turn: number, room = 0) => {
    if (!free(s, d)) return false; const at = { ...w }; if (room) { for (const q of track.solidsNear(at.x, at.y, room + .6)) if (Math.hypot(q.x - at.x, q.y - at.y) < q.r + (q.kind === 'fixed' ? room : room - .8)) return false; for (const e of [-2, 2]) for (const u of [-.9, .9]) if (Math.abs(track.height(s + e, d + u) - at.z) > .30) return false; }
    track.sample(s, P); things.push({ x: at.x, y: at.y, z: at.z, s, d, yaw: P.heading + turn, size: 1, variant: FIRST_THING + THINGS.indexOf(t), marshal: false, colours: t === 'ambulance' && !o.rac ? PAINT[t].map((c, k) => k === SLOT.legs ? 0xb0261c : c) : PAINT[t] }); return true;
  };
  const near = (t: Thing, s: number, d: number, turn: number, long: number, wide: number, room = 0) => { for (let r = 0; r <= 1; r += .05) for (const a of [0, 1, -1]) for (const b of [0, .5, 1]) if (put(t, s + a * r * long, d + Math.sign(d) * b * r * wide, turn, room)) return true; return false; }, toRoad = (d: number) => d > 0 ? -Math.PI / 2 : Math.PI / 2;
  near('table', 4, -5, toRoad(-5), 4, 2); near('extinguisher', 5.5, -4.8, 0, 4, 2); near('table', track.length - 5, -5, toRoad(-5), 5, 2); near('extinguisher', track.length - 6.5, -5, 0, 5, 2); near('ambulance', 14, -7, .25, 12, 6, 2.4) || near('ambulance', 14, 7, -.25, 14, 6, 2.4) || near('ambulance', 40, -7, .25, 30, 6, 2.4) || near('ambulance', 40, 7, -.25, 30, 6, 2.4);
  if (o.tape !== false) near('ambulance', FINISH + 34, -7, .25, 24, 6, 2.4) || near('ambulance', FINISH + 34, 7, -.25, 24, 6, 2.4) || near('ambulance', FINISH - 40, -7, .25, 34, 6, 2.4) || near('ambulance', FINISH - 40, 7, -.25, 34, 6, 2.4) || near('ambulance', FINISH - 130, -7, .25, 60, 6, 2.4) || near('ambulance', FINISH - 130, 7, -.25, 60, 6, 2.4);
  if (o.rac) {
    near('rac', START + 9, 5.6, Math.PI, 8, 2); near('rac', FINISH - 8, -5.6, Math.PI, 12, 2);
    // a road that was built for the rally has its own arrows; both kinds together would only confuse
    let own = false; for (let s = START; s < FINISH && !own; s += 20) { track.toWorld(s, 0, w); own = track.solidsNear(w.x, w.y, 14).some(q => q.type === 'board'); }
    // on the outside of the corner, turned to the driver, as many as there are corners of grade 1 to 3
    if (!own) for (const n of paceNotes(track)) if (n.grade >= 1 && n.grade <= 3) near(n.side > 0 ? 'right' : 'left', n.s0 + 2, -Math.sign(n.side) * 4.5, Math.PI, 14, 2);
  }
  // marshals: two at the start, two at the finish, two at the stop
  for (const [s, d, v] of [[4, -6, 2], [6.5, -4.7, 0], [START + 1.5, -4.6, 1], [START + 4, 4.7, 0], [FINISH - 1, 4.8, 2], [FINISH + 1.5, -4.8, 0], [track.length - 3, 4.6, 1], [track.length - 5, 5.6, 2]]) for (let k = 0; k < 40 && !add(s + (k ? (rnd() - .5) * 8 : 0), d + (k ? Math.sign(d) * rnd() * 1.5 : 0), true, v); k++);
  // spectators where a forest road leads to the stage: the tightest bends, always on the inside
  const bends: { s: number; k: number }[] = []; for (let s = 60; s < FINISH - 30; s += 3) { const k = track.sample(s, P).curvature; if (Math.abs(k) > 1 / 190) bends.push({ s, k }); } bends.sort((a, b) => Math.abs(b.k) - Math.abs(a.k)); const spots: { s: number; k: number }[] = []; for (const b of bends) if (spots.length < 9 && spots.every(q => Math.abs(q.s - b.s) > 65)) spots.push(b);
  spots.forEach((b, k) => { const n = Math.round((k < 3 ? 22 : 11) * o.crowd), side = Math.sign(b.k); if (!n) return; if (group(b.s, side, n, k < 3 ? 17 : 11) > 5 && k < 5) tape(b.s - 14, b.s + 14, side); if (o.tape !== false) add(b.s - 13, side * (NEAREST + .4), true, Math.floor(rnd() * 3)); });
  group(START + 14, 1, Math.round(8 * o.crowd), 9); group(FINISH + 4, -1, Math.round(16 * o.crowd), 14); for (let k = 0; k < 12 * o.crowd; k++) group(90 + rnd() * (FINISH - 140), rnd() < .5 ? -1 : 1, 1 + Math.floor(rnd() * 2.4), 2);
  // policemen: one beside every group, two at the start and two at the finish, in the colour of their uniform
  if (o.police) [...spots.map(b => [b.s + 9, Math.sign(b.k)]), [START - 3, 1], [START + 7, -1], [FINISH - 5, 1], [FINISH + 6, -1]].forEach(([s, side]) => { for (let k = 0; k < 12; k++) if (add(s + rnd() * 6, side * (NEAREST + .1 + rnd()), false)) { const p = people[people.length - 1]; p.variant = POLICE; p.size = 1; p.colours[2] = p.colours[3] = p.colours[5] = o.police!; p.colours[4] = 0x15171a; break; } });
  if (o.helicopter) things.push({ x: 0, y: 0, z: -500, s: 0, d: 0, yaw: 0, size: 1, variant: FIRST_THING + THINGS.indexOf('helicopter'), marshal: false, colours: PAINT.helicopter });
  // a trunk or a bush that a car can hit cannot be taken away: a banner goes where the fewest stand between it and the car that comes, 14 and 28 m before it
  const hides = (s: number, d: number) => { let n = 0; const a = { x: 0, y: 0, z: 0 }, b = { x: 0, y: 0, z: 0 }; for (const back of [14, 28]) for (const e of [-1.9, 0, 1.9]) { track.toWorld(s - back, 0, a); track.toWorld(s, d + e, b); const far = Math.hypot(b.x - a.x, b.y - a.y), ux = (b.x - a.x) / far, uy = (b.y - a.y) / far; for (let u = 4; u < far; u += 2) if (track.solidsNear(a.x + ux * u, a.y + uy * u, 2.5).some(q => (q.type === 'tree' || q.type === 'bush' && q.r > .2) && Math.abs((q.x - a.x) * uy - (q.y - a.y) * ux) < q.r + (q.type === 'tree' ? 1.3 : .8))) n++; } return n; };
  const hang = (s: number, side: number) => { const at: { s: number; n: number }[] = []; for (let e = -69; e <= 69; e += 3) if (s + e > START + 14 && s + e < FINISH - 6 && !things.some(q => q.variant === FIRST_THING + THINGS.indexOf('banner') && Math.abs(q.s - s - e) < 60)) at.push({ s: s + e, n: hides(s + e, side * 5.6) + Math.abs(e) / 30 }); at.sort((a, b) => a.n - b.n); for (const q of at) if (q.n > 4) return; else if (near('banner', q.s, side * 5.6, Math.PI + side * .35, 2, 1)) return; };
  // banners of the fans stand behind them, a little turned to the car that comes; nothing of them can be hit
  if (o.crowd) for (const [s, side] of [[START + 26, 1], ...spots.slice(0, 2).map(b => [b.s - 10, Math.sign(b.k)]), [FINISH - 24, -1]]) hang(s, side);
  if (back) for (const side of [-1, 1]) tape(FINISH - 20, FINISH + 1, side);
  people.sort((a, b) => a.s - b.s); matesOf(people).forEach((m, j) => { if (m < 0) return; const p = people[j], q = people[m]; let t = Math.atan2(q.x - p.x, q.y - p.y) - p.yaw; t -= Math.round(t / (2 * Math.PI)) * 2 * Math.PI; p.yaw += Math.max(-.6, Math.min(.6, t * .4)); }); return { people, tapes, things };
}

/** Who stands with whom: the nearest neighbour, if both are nearer than 1.3 m and nobody else has them yet. */
export function matesOf(people: Person[]): Int16Array {
  const out = new Int16Array(people.length).fill(-1); people.forEach((p, j) => { if (out[j] >= 0 || p.marshal) return; let best = -1, l = 1.3; for (let k = j + 1; k < people.length && people[k].s - p.s < 2; k++) { const q = people[k], d = Math.hypot(q.x - p.x, q.y - p.y); if (out[k] < 0 && !q.marshal && d < l) { l = d; best = k; } } if (best >= 0) { out[j] = best; out[best] = j; } }); return out;
}
/** People and things of a stage of the season. The game (what the car hits) and the picture ask for them separately and must get the same ones. */
export const besideStage = (road: Track, o: Crowd, back: boolean): Plan => placePeople(lay(road, back, 'wet'), o, back);
/** What the car hits of the things: circles, numbered from `first` on. thing = index in Plan.things. */
export function thingSolids(things: Person[], first: number): { thing: number; solid: Solid }[] {
  const out: { thing: number; solid: Solid }[] = [], add = (thing: number, x: number, y: number, r: number, high: number, kind: SolidKind, mass: number) => out.push({ thing, solid: { index: first + out.length, x, y, r, top: things[thing].z + high, type: 'thing', kind, mass } });
  things.forEach((q, k) => { const t = THINGS[q.variant - FIRST_THING], c = Math.cos(q.yaw), s = Math.sin(q.yaw); if (t === 'helicopter' || t === 'banner') return; if (t === 'ambulance') for (const e of [-1.45, -.5, .5, 1.45]) add(k, q.x + s * e, q.y + c * e, .85, 2.4, 'fixed', 0); else add(k, q.x, q.y, t === 'table' ? .32 : t === 'rac' ? .25 : t === 'extinguisher' ? .08 : .04, t === 'table' ? .8 : t === 'extinguisher' ? .56 : 1.3, 'breaks', t === 'table' ? 12 : t === 'extinguisher' ? 9 : t === 'rac' ? 8 : 2); });
  return out;
}

// ---------------------------------------------------------------- the car comes
/** How far somebody has gone aside, metres in the world, and how fast he goes. */
export interface Aside { x: number; y: number; vx: number; vy: number; /** seconds since he has seen that the car comes at him; −1 = he has not */ seen: number }
export const newAside = (): Aside => ({ x: 0, y: 0, vx: 0, vy: 0, seen: -1 });
const HALF = [.86, 1.98], LOOK = 1.03, SCARED = 3.6, FAST = 5.8;
/** Whoever the car comes at tries to get away: first a moment of fright (some never move), then a run that has to get going. Always away from the road or along it, never into it. Not everybody makes it.
 *  car: middle, direction and speed (world); out = direction away from the road; seed 0 … 1. */
export function dodge(p: Person, car: { x: number; y: number; yaw: number; vx: number; vy: number }, out: { x: number; y: number }, seed: number, dt: number, a: Aside) {
  const dx = p.x + a.x - car.x, dy = p.y + a.y - car.y, far = dx * dx + dy * dy, vv = car.vx * car.vx + car.vy * car.vy; let danger = false, side = 0;
  if (far < 3600 && vv > 4) { const v = Math.sqrt(vv), ux = car.vx / v, uy = car.vy / v, ahead = dx * ux + dy * uy; side = dx * uy - dy * ux; danger = ahead > -1 && ahead < 3 + v * (LOOK - .22 + .6 * (seed * 7.3 % 1) ** 2) && /* some watch the car more closely than others and see sooner that it slides at them */ Math.abs(side) < HALF[0] + SCARED; if (danger && a.seen < 0) a.seen = 0;
    if (danger && a.seen >= 0) { a.seen += dt; const wait = seed > .9 ? 1.1 : .20 + .40 * seed; if (a.seen > wait) {
      // across the way of the car, on the side where he already is; between the car and the road he stands still
      // in front of the car: towards the forest
      const inside = Math.abs(side) < HALF[0] + .3, e = inside ? (uy * out.x - ux * out.y < 0 ? -1 : 1) : side < 0 ? -1 : 1; let gx = uy * e, gy = -ux * e; const to = gx * out.x + gy * out.y; if (to < 0 && Math.abs(side) > HALF[0] + .3) { gx = gy = 0; } else if (to < 0) { gx -= out.x * to; gy -= out.y * to; } if (gx || gy) { gx += out.x * .55; gy += out.y * .55; } const l = Math.hypot(gx, gy) || 1, most = FAST * (seed > .9 ? .3 : .75 + .25 * (1 - seed)) * (Math.abs(side) > 3 ? .5 : 1), k = Math.min(1, dt * 7.5 / Math.max(.4, Math.hypot(gx / l * most - a.vx, gy / l * most - a.vy))); a.vx += (gx / l * most - a.vx) * k; a.vy += (gy / l * most - a.vy) * k; } } }
  if (!danger) { const k = Math.max(0, 1 - dt * 4.5 / Math.max(.05, Math.hypot(a.vx, a.vy))); a.vx *= k; a.vy *= k; if (a.vx * a.vx + a.vy * a.vy < .0004) a.vx = a.vy = 0; if (far > 900) a.seen = -1; }
  // never into the road
  const in_ = a.vx * out.x + a.vy * out.y; if (in_ < 0) { a.vx -= out.x * in_; a.vy -= out.y * in_; } a.x += a.vx * dt; a.y += a.vy * dt;
}
/** Does the car touch somebody at x, y? */
export function struck(x: number, y: number, car: { x: number; y: number; yaw: number }): boolean { const dx = x - car.x, dy = y - car.y, s = Math.sin(car.yaw), c = Math.cos(car.yaw); return Math.abs(dx * c - dy * s) < HALF[0] + .2 && Math.abs(dx * s + dy * c) < HALF[1] + .2; }

// ---------------------------------------------------------------- the car is stuck
/** People who push a stuck car back to the road. who = numbers in Plan.people, in the order of their places; side = where they stand, −1 left of the car, +1 right; ready = seconds until all are there. */
export interface Help { who: number[]; side: number; ready: number }
/** Nobody comes from farther away, metres; how fast they run, m/s; how many it takes and how many find room. */
const CALL = 25, RUN = 4.5, LEAST = 3, MOST = 5;
/** Their places around the car, metres beside it (towards `side`) and forwards. */
const HANDS: [number, number][] = [[1.42, -1.3], [1.42, -.1], [1.42, 1.1], [.5, -2.55], [-.4, -2.55]];
export function handsOn(h: Help, k: number, car: { x: number; y: number; yaw: number }, out: { x: number; y: number }) { const [a, b] = HANDS[k], x = a * h.side, c = Math.cos(car.yaw), s = Math.sin(car.yaw); out.x = car.x + x * c + b * s; out.y = car.y - x * s + b * c; return out; }
/** Who is near enough to help, or null. */
export function helpers(people: Person[], x: number, y: number, side: number, /** whom the car has hit */ lying?: Set<number>): Help | null {
  const near = people.map((p, k) => ({ k: lying?.has(k) ? -1 : k, l: Math.hypot(p.x - x, p.y - y) })).filter(q => q.k >= 0 && q.l < CALL).sort((a, b) => a.l - b.l).slice(0, MOST); return near.length < LEAST ? null : { who: near.map(q => q.k), side, ready: Math.max(1.2, near[near.length - 1].l / RUN + .6) };
}

// ---------------------------------------------------------------- somebody lies there
/** Who runs to whom, on which side he kneels, and whether he has arrived. */
export interface Aid { who: number; side: number; there: boolean }
/** Whom somebody at x, y runs to: the nearest who lies still, not on the road, on the side of the road where he stands, and has fewer than two helpers. */
export function aidFor(x: number, y: number, side: number, lying: Iterable<{ k: number; x: number; y: number; d: number; v: number }>, aids: Map<number, Aid>): Aid | null {
  let best: Aid | null = null, least = 196; for (const q of lying) { const l = (q.x - x) ** 2 + (q.y - y) ** 2; if (l >= least || q.v > 1.5 || Math.abs(q.d) < 3.8 || Math.sign(q.d) !== side) continue; const mine = [...aids.values()].filter(e => e.who === q.k); if (mine.length > 1) continue; least = l; best = { who: q.k, side: mine.length ? -mine[0].side : 1, there: false }; } return best;
}
/** One step of a helper towards the one who lies at hx, hy; out = away from the road. */
export function aidStep(g: Aid, a: Aside, p: { x: number; y: number }, hx: number, hy: number, out: { x: number; y: number }, dt: number) {
  const gx = hx - out.y * .50 * g.side + out.x * .15 - p.x - a.x, gy = hy + out.x * .50 * g.side + out.y * .15 - p.y - a.y, l = Math.hypot(gx, gy); g.there = l < .32; a.vx = a.vy = 0; if (g.there) return; const go = Math.min(1, (l > 1.2 ? 3.6 : 2.2) * dt / l); a.x += gx * go; a.y += gy * go;
}
