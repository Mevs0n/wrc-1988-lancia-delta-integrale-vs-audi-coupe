/** The right arm of the driver on the gear lever, for the cars that are shifted by hand. The film knows only arms that hold the rim, so two more poses are made from the one that drives straight on: arm on its way, hand on the lever.
 *
 * Two bones (upper arm; forearm with the glove) turn about shoulder and elbow until the hand is where the lever ends; sleeve and glove follow with weights along the arm. The shader (car.wgsl, `reached`) goes through rim, way and lever with one parabola.
 * Places in car space, metres: X right, Y forward, Z up. */
type V3 = [number, number, number];
/** What the poses belong to: `count` points from number `first` on, in `angles` poses; `place` = point at rest. */
export interface Mesh { first: number; count: number; angles: number; scale: number; place(vertex: number): V3 }
/** Of the pose with straight wheels: middle of the right shoulder, elbow and fist. */
const SHOULDER: V3 = [-.185, -.425, .915], ELBOW: V3 = [-.098, -.205, .782], FIST: V3 = [-.202, .125, .862];
/** Knob of the lever in neutral, height of the knob over its pivot. */
export const KNOB: V3 = [0, .066, .712], LEVER = .28;
const WAY: V3 = [-.118, .055, .835];                                                                    // half way: up and back, past the rim

const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a: V3) => Math.sqrt(dot(a, a)), unit = (a: V3): V3 => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], step = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Shortest turn that takes direction a to b, applied to v. */
const carry = (a: V3, b: V3, v: V3): V3 => { const c = dot(a, b), k = cross(a, b); return add(add([v[0] * c, v[1] * c, v[2] * c], cross(k, v)), k, dot(k, v) / Math.max(1 + c, 1e-3)); };

/** Where the elbow goes when the hand is at `to`: it stays as near to its old side as the two lengths allow. */
function elbow(to: V3): V3 {
  const a = len(sub(ELBOW, SHOULDER)), b = len(sub(FIST, ELBOW)), d = sub(to, SHOULDER), l = Math.min(len(d), (a + b) * .999), n = unit(d), x = (a * a - b * b + l * l) / (2 * l), h = Math.sqrt(Math.max(0, a * a - x * x)), out = sub(ELBOW, SHOULDER), side = unit(add(out, n, -dot(out, n)));
  return add(add(SHOULDER, n, x), side, h);
}

/** Adds the two poses behind the poses of the steering angles. The unused fourth number of a place becomes the share (0 … 1) with which it follows the arm. */
export function addReach(m: Mesh, pos: Uint8Array, nrm: Uint8Array): { pos: Uint8Array; nrm: Uint8Array } {
  const { count, first, angles, scale } = m, zero = angles >> 1, P = new Uint8Array((angles + 2) * count * 8), N = new Uint8Array(((angles + 2) * count * 2 + 3) & ~3); P.set(pos.subarray(0, angles * count * 8)); N.set(nrm.subarray(0, angles * count * 2));
  const ip = new Int16Array(P.buffer), up = new Uint16Array(P.buffer), bn = new Int8Array(N.buffer), u1 = unit(sub(ELBOW, SHOULDER)), f1 = unit(sub(FIST, ELBOW)), long = len(sub(ELBOW, SHOULDER));
  const bones = [WAY, KNOB].map(to => { const e = elbow(to); return { e, u: unit(sub(e, SHOULDER)), f: unit(sub(to, e)) }; });
  for (let i = 0; i < count; i++) {
    const rest = m.place(first + i), at = zero * count + i, p: V3 = [rest[0] + ip[at * 4] * scale, rest[1] + ip[at * 4 + 1] * scale, rest[2] + ip[at * 4 + 2] * scale];
    // ---- how much of the point belongs to the arm, and to which bone
    const s = sub(p, SHOULDER), along = Math.max(0, Math.min(long, dot(s, u1))), offU = len(add(s, u1, -along)), fore = sub(p, ELBOW), alongF = dot(fore, f1), offF = len(add(fore, f1, -Math.max(0, alongF)));
    const upper = step(.03, .16, along) * step(.125, .085, offU), lower = step(-.045, .055, alongF) * step(.17, .12, offF), w = Math.max(upper, lower);
    let nx = bn[(at * 2)] / 127, ny = bn[at * 2 + 1] / 127; const nz = 1 - Math.abs(nx) - Math.abs(ny); if (nz < 0) { const x = nx; nx = (1 - Math.abs(ny)) * (x >= 0 ? 1 : -1); ny = (1 - Math.abs(x)) * (ny >= 0 ? 1 : -1); } const n = unit([nx, ny, nz]);
    bones.forEach((b, k) => {
      const o = (angles + k) * count + i, a = add(SHOULDER, carry(u1, b.u, s)), c = add(b.e, carry(f1, b.f, fore)), q = add(p, sub(add(a, sub(c, a), lower), p), w); for (let j = 0; j < 3; j++) ip[o * 4 + j] = Math.round((q[j] - rest[j]) / scale); up[o * 4 + 3] = Math.round(w * 65535);
      const na = carry(u1, b.u, n), nc = carry(f1, b.f, n), t = unit(add(n, sub(add(na, sub(nc, na), lower), n), w)), l = Math.abs(t[0]) + Math.abs(t[1]) + Math.abs(t[2]); let x = t[0] / l, y = t[1] / l; if (t[2] < 0) { const z = x; x = (1 - Math.abs(y)) * (z >= 0 ? 1 : -1); y = (1 - Math.abs(z)) * (y >= 0 ? 1 : -1); } bn[o * 2] = Math.round(x * 127); bn[o * 2 + 1] = Math.round(y * 127);
    });
  }
  return { pos: P, nrm: N };
}

/** Lever and hand over time. The lever stands in its gate and goes through the middle when the gear changes; the hand comes for it, and stays a moment in case another change follows. */
export class Hand {
  /** 0 = on the rim … 1 = on the lever */ reach = 0;
  /** turn of the lever: about the axis to the right (back +) and about the long axis of the car (right +), rad */ rx = 0; ry = 0;
  /** where the knob is, seen from neutral */ readonly knob: V3 = [0, 0, 0];
  private since = 9; private from = 1; private to = 1; private x = 0;
  /** first gear left in front, second behind it, and so on */
  private static gate(g: number): [number, number] { if (g === 0) return [0, 0]; const k = g < 0 ? 6 : g - 1; return [((k >> 1) - 1) * .115, k & 1 ? .15 : -.15]; }
  /** changed = a change of gear began with this picture; gear = the one that is in; dt = seconds */
  step(changed: number, gear: number, dt: number) {
    if (changed) { this.from = this.since < .16 ? this.to : this.from; this.to = Math.max(1, this.from + changed); this.since = 0; } else this.since += dt; if (this.since > .3) this.from = this.to = gear;
    const busy = this.since < .30; this.x = Math.max(0, Math.min(1, this.x + (busy ? dt / .10 : -dt / .24))); this.reach = this.x * this.x * (3 - 2 * this.x);
    const u = step(.055, .165, this.since), a = Hand.gate(this.from), b = Hand.gate(this.to), out = step(0, .42, u), across = step(.3, .7, u), into = step(.58, 1, u); this.rx = a[1] * (1 - out) + b[1] * into; this.ry = a[0] + (b[0] - a[0]) * across;
    this.knob[0] = LEVER * Math.sin(this.ry); this.knob[1] = -LEVER * Math.sin(this.rx); this.knob[2] = LEVER * (Math.cos(this.rx) * Math.cos(this.ry) - 1);
  }
}
