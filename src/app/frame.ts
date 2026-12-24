/** From the state of the game to everything that one picture depends on (FrameInput). Nothing is allocated while driving. */
import type { Note } from '../game/stage';
import type { CameraMode, CarEvent, CarState, Cover, Leaves, Settings, Weather } from '../types';
import { mat4, type Mat4 } from '../core/math';
import { LANDS } from '../world/lands';
import type { FrameInput } from '../render/parts';
import { FINAL_LIVELY as FINAL, HERO_LIVELY as HERO, OUTSIDE_LIVELY as OUTSIDE, mixLooks, type FilmLook } from '../render/post/looks';
import { ROAD } from '../world/roads';
import { centrePoint, type StagePoint, type Track, type Vec3 as Point } from '../world/track';

const RAD = Math.PI / 180;
/** Exposure time of the film camera in seconds: half of a picture (1/30 s) in the car, .17 of it outside. The length of the blur per second of movement stays that of the film at every frame rate. */
export const SHUTTER = { inside: .5 / 30, outside: .17 / 30 };
/** The two holes in the clouds: irradiance of the sun at normal incidence and strength of the haze in front of it (cockpit shot, last shot). */
const SUNS = [[3.4, 3.4 * .72, 3.4 * .44], [3.6, 3.6 * .67, 3.6 * .37]] as const, HAZE = [.8, .45], HAZE_FROM = 520, HAZE_TO = 1172;
/** Heading that lies between the two suns. */
const SECOND_SUN = -58 * RAD;
/** Mean wind of the film (its rain drifts with it), m/s. */
const WIND = [1.4, .5];

export interface Lens { tanX: number; tanY: number }
/**
 * Opening of the lens for a window of any shape. `fov` is the horizontal angle at 16 : 9 as in the film. The height of the picture stays the same, wide windows show more on both sides (up to about 113°),
 * tall ones more above and below, so that road and dash never leave the picture.
 */
export function lensFor(fov: number, aspect: number, out: Lens = { tanX: 0, tanY: 0 }): Lens {
  let y = Math.tan(Math.min(Math.max(fov, 5), 120) * RAD / 2) * 9 / 16, x = y * aspect; const least = y * 1.25;
  if (x < least) { x = least; y = x / aspect; } if (x > 1.5) { x = 1.5; y = x / aspect; } if (y > 1.2) { y = 1.2; x = y * aspect; }
  out.tanX = x; out.tanY = y; return out;
}

/**
 * The last shot of the film is exposed for the sun that shines into the lens. Its exposure lies on the curve of the other shots from outside (2.48 stops at the metered level −5.5, −.1 at −1.5) if that curve may go on for more than the usual 1.5 stops.
 * So only the colours belong to the sun; the exposure follows the light, and where the wood hides the sun the picture opens by itself.
 */
const LOW_SUN: Readonly<FilmLook> = { ...FINAL, ev: OUTSIDE.ev, key: OUTSIDE.key, auto: OUTSIDE.auto, close: OUTSIDE.close }, RANGE = 4;
/** In the car the same: driving into the second sun the exposure has to follow for more than 1.5 stops. The shots of the film stay as they are. */
const INSIDE = { ...HERO, exposureRange: RANGE };
/** A stage in full sunlight, darker than in the shade of the wood: the camera man would close the lens */
const BRIGHT = { ...OUTSIDE, ev: OUTSIDE.ev - .45 };
/** A night stage: the lens is opened as far as it goes, softer print so that the edge of the beam is still seen, and the lamps count for five: the car then carries its row of big ones (`popup`, render/cabin.ts). */
const DARK = { ...OUTSIDE, exposureRange: RANGE, contrast: 1.35, open: .1 }, DARK_IN = { ...INSIDE, contrast: 1.6 }, BY_DAY = { head: 1, aux: 1, tail: 1 }, BY_NIGHT = { head: 5, aux: 5, tail: 1 }, SHUT = { head: 0, aux: 0, tail: 1 };
/** On a dry bright day the lamps are off, as in 1988: then one sees the reflector behind the glass (lamps that come up stay shut, the `popup` part moves by the same rule in render/cabin.ts). */
const LIT = { rain: .02, sky: .6 };

/** Smooth noise over the time, −1 … 1. */
function drift(t: number, seed: number) { const i = Math.floor(t), f = t - i, u = f * f * f * (f * (f * 6 - 15) + 10), h = (k: number) => { let x = Math.imul(k ^ Math.imul(seed, 0x9E3779B1), 0x85EBCA6B); x = Math.imul(x ^ (x >>> 13), 0xC2B2AE35); return ((x ^ (x >>> 16)) >>> 0) / 2147483647.5 - 1; }; return h(i) * (1 - u) + h(i + 1) * u; }

/** The plane that lies best in the road which a camera sees: least squares through the surface from 3 to 26 m in front of it. The places move evenly with the camera, so the plane never jumps. */
export class RoadPlane {
  readonly plane: [number, number, number, number] = [0, 0, 1, 0]; private at: StagePoint = { s: 0, d: 0 }; private p: Point = { x: 0, y: 0, z: 0 }; private c = centrePoint(); private hint = NaN;
  constructor(private track: Track) {}
  /** m = camera to world; s = place of the car, tells which part of the road is meant. */
  update(m: ArrayLike<number>, s: number) {
    const T = this.track, fx = -m[8], fy = -m[9], l = Math.hypot(fx, fy) || 1; T.project(m[12], m[13], Math.abs(s - this.hint) < 60 ? this.hint : s, this.at); this.hint = this.at.s; T.sample(this.at.s, this.c);
    const along = (fx * Math.sin(this.c.heading) + fy * Math.cos(this.c.heading)) / l, mid = this.at.s + along * 14.5, span = 11.5, ox = m[12], oy = m[13];
    let w = 0, x = 0, y = 0, z = 0, xx = 0, xy = 0, yy = 0, xz = 0, yz = 0;
    for (let i = 0; i < 12; i++) { const q = mid + ((i + .5) / 6 - 1) * span, dist = Math.abs(q - this.at.s), k = 1 / (5 + dist); for (let j = 0; j < 4; j++) { T.toWorld(q, -1.8 + j * 1.2, this.p); const px = this.p.x - ox, py = this.p.y - oy, pz = this.p.z; w += k; x += k * px; y += k * py; z += k * pz; xx += k * px * px; xy += k * px * py; yy += k * py * py; xz += k * px * pz; yz += k * py * pz; } }
    x /= w; y /= w; z /= w; xx = xx / w - x * x; xy = xy / w - x * y; yy = yy / w - y * y; xz = xz / w - x * z; yz = yz / w - y * z; const det = xx * yy - xy * xy, a = Math.abs(det) > 1e-6 ? (xz * yy - yz * xy) / det : 0, b = Math.abs(det) > 1e-6 ? (yz * xx - xz * xy) / det : 0, h = z - a * x - b * y, n = 1 / Math.hypot(a, b, 1), o = this.plane;
    o[0] = -a * n; o[1] = -b * n; o[2] = n; o[3] = -(o[0] * ox + o[1] * oy + o[2] * h); return o;
  }
}

/** What a picture needs from the game; `view` is that of src/game/cameras.ts. */
export interface Moment { car: CarState; events: readonly CarEvent[]; weather: Weather; view: { mode: CameraMode; matrix: ArrayLike<number>; fov: number; inCar: ArrayLike<number> | null; car: ArrayLike<number>; cut: boolean; shot?: string; eyes?: boolean }; /** another ground than that of the film */ cover?: Cover; leaves?: Leaves; /** red earth */ red?: boolean; /** driven the other way round */ backwards?: boolean; /** for the book of the co-driver */ notes?: readonly Note[]; noteNow?: number; blind?: boolean }
/** gravel on the road, snow on the road, snow on the land, dryness: see Frame.cover in frame.wgsl */
const COVERS: Record<Cover, readonly number[]> = { wet: [0, 0, 0, 0], dry: [0, 0, 0, 1], gravel: [1, 0, 0, .6], mud: [1, 0, 0, 0], stones: [1, 0, 0, .6], ice: [1, 0, 0, .6], frost: [1, .3, .5, .6], patches: [0, .3, .6, .9], thin: [1, .55, .72, .6], snow: [1, .8, .9, 1] };
/** mud, red earth, stones, ice where the puddles were: Frame.soil in frame.wgsl. The red comes from Course.red */
const SOILS: Partial<Record<Cover, readonly number[]>> = { mud: [1, 0, 0, 0], stones: [0, 0, 1, 0], ice: [0, 0, 0, 1], frost: [0, 0, 0, 1], patches: [0, 0, 0, 1], thin: [0, 0, 0, 1], snow: [0, 0, 0, .5] };
/** the sun of a clear day: whiter than through the holes in the clouds, hardly any haze in front of it; a high one is white and lights the ground, not only what stands upright */
const CLEAR_SUN = [6.6, 5.5, 4.1], HIGH_SUN = [3.8, 3.5, 3.05], CLEAR_HAZE = .16;
/** Values that win over those of the stage (tests). */
export interface Overrides { sun?: number | null; rain?: number | null; fog?: number | null; mb?: number | null; lod?: number | null; grain?: number | null }

export class FrameBuilder {
  /** how fast the world runs, less than 1 in slow motion: the shutter is then shorter too, like that of a fast camera */
  flow = 1;
  readonly plane: RoadPlane; private look: Partial<FilmLook> & { exposureRange: number } = { exposureRange: RANGE }; private lens: Lens = { tanX: 1, tanY: 1 }; private inside = true;
  readonly input: FrameInput = {
    time: 0, dt: 0, camera: mat4.create(), tanX: 1, tanY: 1, sun: 0, sunDir: [0, 1, 0], sunColor: [3.4, 2.4, 1.5], sky: 1, fog: 1, rain: 0, haze: .8, wind: [0, 0, 0], car: mat4.create(), speed: 0, sd: [0, 0], road: [0, 0, 1, 0], cockpit: true, shutter: SHUTTER.inside, lodScale: 1, state: null, events: [], cut: true, look: HERO, grain: 1, autoExposure: 1, lamps: { head: 1, aux: 1, tail: 1 },
  };
  private land = [0, 0, 0, 0]; private wood = [0, 0, 0, 0, 0, 0, 0, 0]; private soil = [0, 0, 0, 0];
  constructor(track: Track, private over: Overrides = {}) { this.plane = new RoadPlane(track); }

  /** time = seconds of the picture (wind, water, grain), dt = since the last one, aspect = width / height, lod = coarseness of the plants. */
  build(g: Moment, st: Settings, time: number, dt: number, aspect: number, lod: number, calm = false): FrameInput {
    const i = this.input, c = g.car, w = g.weather, v = g.view, o = this.over, late = w.sunAzimuth < SECOND_SUN ? 1 : 0, S = SUNS[late], ce = Math.cos(w.sunElevation);
    i.time = time; i.dt = dt; mat4.copy(i.camera as Mat4, v.matrix); lensFor(v.fov, aspect, this.lens); i.tanX = this.lens.tanX; i.tanY = this.lens.tanY;
    i.sun = o.sun ?? w.sun; i.sunDir[0] = Math.sin(w.sunAzimuth) * ce; i.sunDir[1] = Math.cos(w.sunAzimuth) * ce; i.sunDir[2] = Math.sin(w.sunElevation); i.sunColor[0] = S[0]; i.sunColor[1] = S[1]; i.sunColor[2] = S[2]; i.haze = Math.round((HAZE[0] + (HAZE[1] - HAZE[0]) * Math.min(Math.max((c.s - HAZE_FROM) / (HAZE_TO - HAZE_FROM), 0), 1)) * 100) / 100; i.sky = w.sky; i.fog = o.fog ?? w.fog; i.rain = o.rain ?? w.rain; i.cover = COVERS[g.cover ?? ROAD.cover ?? 'wet']; const L = LANDS[g.leaves ?? 'autumn'], land = this.land, wood = this.wood; land[0] = L.green; land[1] = L.bare; land[2] = L.dry; land[3] = w.clear; i.land = land; wood[0] = L.open; wood[1] = L.squat; wood[2] = L.needles; wood[3] = L.light; wood[4] = L.leaf[0]; wood[5] = L.leaf[1]; wood[6] = L.leaf[2]; wood[7] = L.ferns; i.wood = wood; i.trees = L.trees ?? null; const E = SOILS[g.cover ?? ROAD.cover ?? 'wet'], soil = this.soil; for (let k = 0; k < 4; k++) soil[k] = E ? E[k] : 0; if (g.red) soil[1] = 1; i.soil = soil;
    if (w.clear > 0) { const C = w.sunElevation > .3 ? HIGH_SUN : CLEAR_SUN; i.sunColor[0] = C[0]; i.sunColor[1] = C[1]; i.sunColor[2] = C[2]; i.haze = CLEAR_HAZE; }
    const own = ROAD.light; if (own) { for (let k = 0; k < 3; k++) i.sunColor[k] = own.color[k]; i.haze = own.haze; if (!own.season) { land.fill(0); wood.fill(0); } land[3] = 0; }      // its plants and its sky are made for one day of the year
    // gusts: the plants bend and tremble with the wind, in the still pictures of the film they stand still
    const gust = calm ? 0 : Math.max(.15, .62 + .34 * drift(time * .21, 1) + .22 * drift(time * .67, 2)), turn = calm ? 0 : .35 * drift(time * .13, 3); i.wind[0] = gust * (WIND[0] * Math.cos(turn) - WIND[1] * Math.sin(turn)); i.wind[1] = gust * (WIND[0] * Math.sin(turn) + WIND[1] * Math.cos(turn));
    mat4.copy(i.car, v.car); i.speed = c.speed; i.sd[0] = c.s; i.sd[1] = c.d; i.road = this.plane.update(v.matrix, c.s);
    // the cameras on the bonnet and at the wheel are fixed to the body too, but they see the car from outside
    const inside = i.cockpit = v.mode === 'cockpit' || (v.mode === 'trackside' && v.shot === 'cabin'); i.shutter = (inside || v.mode === 'bonnet' ? SHUTTER.inside : SHUTTER.outside) * (o.mb ?? st.motionBlur) * this.flow; i.lodScale = o.lod ?? lod * Math.min(1, Math.tan(v.fov * Math.PI / 360) / .649);     // a long lens brings far plants near: finer levels for them
    i.near = v.mode === 'chase' ? .9 : undefined;     // twigs that brush the lens are cut away; car and ground are never that near
    i.eyes = inside && !!v.eyes; i.state = c; i.back = !!g.backwards; i.notes = g.notes; i.noteAt = g.noteNow; i.blind = g.blind; i.events = g.events; i.cut = v.cut || inside !== this.inside; this.inside = inside; i.grain = o.grain ?? st.grain; const dark = w.sky < .1; i.lamps = dark ? BY_NIGHT : i.rain > LIT.rain || i.sky < LIT.sky ? BY_DAY : SHUT; i.look = dark ? inside ? DARK_IN : DARK : inside ? INSIDE : late && i.sun > 0 ? mixLooks(OUTSIDE, LOW_SUN, i.sun, this.look) : (own ? own.elevation > 30 : w.clear > 0 && w.sunElevation > .3) ? BRIGHT : OUTSIDE; return i;
  }
}
