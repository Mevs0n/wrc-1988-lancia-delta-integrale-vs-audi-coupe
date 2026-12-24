/** Driver and co-driver give way to the forces: the belts let the upper bodies go a few centimetres, the hips stay in the seats, the driver's hands on the wheel.
 *  Only the picture knows of it; neither the physics nor the cameras do. The share of every vertex stands in the 4th value of its place, worked out when the car is loaded. */
import type { CarEvent, CarState } from '../types';
import type { Draw } from './car';

const G = 9.81, RAD = Math.PI / 180, clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x)), sst = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Shares are kept below .7: from there on the 4th value means something else (hero.py). car.wgsl: SHARE */
const SHARE = .65;
/** A weight on a spring. */
class Mass { x = 0; v = 0; private w: number; constructor(private hz: number, private damp: number) { this.w = 2 * Math.PI * hz; } step(goal: number, dt: number) { const n = Math.max(1, Math.ceil(dt * this.hz * 14)), h = dt / n; for (let i = 0; i < n; i++) { this.v += (this.w * this.w * (goal - this.x) - 2 * this.damp * this.w * this.v) * h; this.x += this.v * h; } return this.x; } }
/** Soft limit: small x stays as it is, large x ends at `most`. */
const soft = (x: number, most: number) => x / Math.sqrt(1 + (x / most) ** 2);

class Body {
  /** m, car space: how far the shoulders are from their usual place, and where they were one frame ago */ readonly at = [0, 0, 0]; readonly was = [0, 0, 0];
  private x: Mass; private y: Mass; private z: Mass; constructor(private loose: number, hz: number) { this.x = new Mass(hz, .42); this.y = new Mass(hz * 1.1, .5); this.z = new Mass(hz * 1.5, .32); }
  hit(x: number, y: number) { this.x.v += x * .9 * this.loose; this.y.v += y * 1.1 * this.loose; }
  step(c: CarState, dt: number) {
    const k = this.loose; for (let i = 0; i < 3; i++) this.was[i] = this.at[i]; if (!(dt > 0)) return;
    this.at[0] = soft(this.x.step(-clamp(c.ay, -14, 14) / G * .036 * k, dt), .060); const y = this.y.step(-clamp(c.ax, -14, 14) / G * .046 * k, dt); this.at[1] = y > 0 ? soft(y, .075) : soft(y, .012);          // forward into the belts, hardly back into the seat
    const z = this.z.step(-clamp(c.az, -14, 20) / G * .018 * k, dt); this.at[2] = z > 0 ? soft(z, .030) : soft(z, .018);
  }
}

export class Crew {
  readonly driver = new Body(1, 2.6); readonly mate = new Body(1.18, 2.2);
  /** head of the co-driver, rad, against his look into the notes: nods up, leans to the right, turns to the right */ pitch = 0; roll = 0; yaw = 0;
  private a = new Mass(1.5, .40); private b = new Mass(2.2, .38); private up = new Mass(1.4, .9);

  step(c: CarState, events: readonly CarEvent[] | undefined, dt: number) {
    dt = Math.min(dt, .1); for (const e of events ?? []) if (e.type === 'hit') { const x = e.vx ?? 0, y = e.vy ?? 0, v = Math.hypot(x, y) || 1, s = Math.sin(c.yaw), q = Math.cos(c.yaw), f = clamp(e.strength, 0, 1), a = Math.sqrt(f) * .3 + f * .7, r = (x * q - y * s) / v * a, l = (x * s + y * q) / v * a; this.driver.hit(r, l); this.mate.hit(r, l); this.a.v += r * 1.6; this.b.v -= l * 2.2; }
    this.driver.step(c, dt); this.mate.step(c, dt); if (!(dt > 0)) return;
    // he reads; every few seconds, when the car runs straight, a glance at the road
    const t = c.t, calm = 1 - sst(3, 7, Math.abs(c.ay)), glance = sst(.55, .75, Math.sin(t * .83) * .6 + Math.sin(t * 1.37 + 2) * .5) * calm * sst(2, 8, Math.abs(c.speed));
    this.roll = soft(this.a.step(-c.ay / G * 9 * RAD, dt), .30); this.pitch = soft(this.b.step(clamp(c.ax, -14, 14) / G * 8 * RAD - clamp(c.az, -14, 14) / G * 3.5 * RAD, dt), .24) + this.up.step(glance, dt) * 13 * RAD; this.yaw = -.06 * (1 - this.up.x) + .02 * Math.sin(t * .6);
  }
}

/** Writes the share of every vertex. notes = the co-driver, whose hands and book hang on his body, not on the steering wheel. */
export function crewShares(vb: Uint8Array, ib: Uint32Array, nodes: { name: string; lo: number[]; size: number[]; draws: Draw[] }[], notes: boolean) {
  const v = new DataView(vb.buffer, vb.byteOffset, vb.byteLength);
  for (const n of nodes) for (const d of n.draws) {
    if (d.lod === 2 || !/cloth|hands|body|notes/.test(d.name ?? '') || (!notes && d.name!.startsWith('hands'))) continue; const at = (i: number, k: number) => n.lo[k] + n.size[k] * v.getUint16(i * 20 + k * 2, true) / 65535, end = d.first + d.count, still = d.name!.includes('body') ? seats(v, ib, d.first, end, at) : null, book = d.name!.includes('notes');
    for (let t = d.first; t < end; t++) { const i = ib[t], y = book ? .06 : at(i, 1), z = book ? .80 : at(i, 2), w = still?.has(i) ? 0 : sst(.50, .98, z) * (notes && !d.name!.includes('body') ? 1 - .5 * sst(-.28, .02, y) : 1 - sst(-.28, .10, y)); v.setUint16(i * 20 + 6, Math.round(w * SHARE * 65535), true); }
  }
}
/** Seats and body are one picture: what hangs together and is as wide as a seat, or lies behind the back, is no person. */
function seats(v: DataView, ib: Uint32Array, from: number, to: number, at: (i: number, k: number) => number) {
  const names = new Map<number, number>(), up: number[] = [], box: number[][] = [], of = new Map<number, number>(), root = (i: number) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let t = from; t < to; t++) { const i = ib[t]; if (of.has(i)) continue; const k = (v.getUint16(i * 20, true) >> 2) + (v.getUint16(i * 20 + 2, true) >> 2) * 16384 + (v.getUint16(i * 20 + 4, true) >> 2) * 268435456; let q = names.get(k); if (q === undefined) { q = up.length; names.set(k, q); up.push(q); } of.set(i, q); }
  for (let t = from; t < to; t += 3) { const a = root(of.get(ib[t])!); up[root(of.get(ib[t + 1])!)] = a; up[root(of.get(ib[t + 2])!)] = a; }
  for (const [i, q] of of) { const r = root(q), b = box[r] ??= [9, -9, 0, 0], x = at(i, 0); b[0] = Math.min(b[0], x); b[1] = Math.max(b[1], x); b[2] += at(i, 1); b[3]++; }
  const out = new Set<number>(); for (const [i, q] of of) { const b = box[root(q)]; if (b[1] - b[0] > .4 || b[2] / b[3] < -.47) out.add(i); } return out;
}
