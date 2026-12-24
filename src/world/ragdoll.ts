/** Somebody whom the car has hit: a body of 15 points with joints that flies, tumbles and comes to rest. Plain TypeScript without WebGPU; src/world/folk.ts turns it into bones. No blood and no wounds. docs/people.md. */

/** Bones whose places are the points. */
export const POINTS = ['Pelvis', 'Spine2', 'Head', 'L UpperArm', 'L Forearm', 'L Hand', 'R UpperArm', 'R Forearm', 'R Hand', 'L Thigh', 'L Calf', 'L Foot', 'R Thigh', 'R Calf', 'R Foot'];
/** How far a point stays above the ground: thickness of the body there, metres. */
const THICK = [.12, .13, .12, .10, .05, .04, .10, .05, .04, .11, .07, .07, .11, .07, .07];
/** Share of the mass, for the pull of the joints (1 / mass). */
const LIGHT = [.35, .3, .9, .8, 1.6, 2.4, .8, 1.6, 2.4, .6, 1, 1.5, .6, 1, 1.5];
/** what collides with other bodies */ const CORE = [0, 1, 2, 4, 7, 10, 13];
const TRUNK = [0, 1, 3, 6, 9, 12], LIMBS: [number, number][] = [[3, 4], [4, 5], [6, 7], [7, 8], [9, 10], [10, 11], [12, 13], [13, 14]];
const STEP = 1 / 120, G = 9.81, /** a body is thrown up at so many m/s at most */ RISE = 1.9;
/** Shape of the car: half width, from tail to nose, bonnet and roof above the ground, room below the floor. */
const CAR = { half: .86, tail: -1.98, nose: 1.92, screen: .75, back: -1.5, bonnet: .88, roof: 1.36, floor: .2 };
export interface Hitting { x: number; y: number; z: number; yaw: number; vx: number; vy: number }

export class Doll {
  /** places and places one step ago, world, metres from the origin */ readonly at: Float64Array; private old: Float64Array;
  /** seconds since the hit */ t = 0; asleep = false; private still = 0; private left = 0; /** strength of the muscles, 1 … 0 */ private tense = 0; /** when he first lay on the ground */ private lands = 0; /** side to which he falls over, and where his legs are in their kicking */ private lean = 1; private phase = 0; /** everybody flies and slides his own way */ private rub = .75; /** how willingly he rolls, 0 … 1 */ private rolls = 1; private turned = 0; private rolling = 0; private fast = Infinity; private low = 9; private links: [number, number, number, number][] = [];
  private bump = new Float64Array(POINTS.length);
  /** height of the ground and its slope around the hips */ private g = { x: 0, y: 0, z: 0, dx: 0, dy: 0 };

  /** points: 15 × 3 in the world; car: what hit them */
  constructor(points: ArrayLike<number>, car: Hitting, seed: number) {
    const a = this.at = Float64Array.from(points), n = POINTS.length, d = (i: number, j: number) => Math.hypot(a[i * 3] - a[j * 3], a[i * 3 + 1] - a[j * 3 + 1], a[i * 3 + 2] - a[j * 3 + 2]); this.old = a.slice();
    // kind: 0 = always this far, 1 = never nearer, 2 = never farther, 4 = the same, gently and only on the ground, 3 = muscles pull it there
    for (let i = 0; i < TRUNK.length; i++) for (let j = 0; j < i; j++) this.links.push([TRUNK[i], TRUNK[j], d(TRUNK[i], TRUNK[j]), 0]); for (const i of [1, 3, 6]) this.links.push([2, i, d(2, i), 0]); for (const [i, j] of LIMBS) this.links.push([i, j, d(i, j), 0]);
    for (const [i, k, j, most] of [[3, 4, 5, .42], [6, 7, 8, .42], [9, 10, 11, .5], [12, 13, 14, .5]]) this.links.push([i, j, (d(i, k) + d(k, j)) * most, 1]); this.links.push([2, 0, d(2, 0) * .86, 1], [11, 14, .16, 1], [10, 13, .15, 1], [5, 0, .2, 1], [8, 0, .2, 1], [11, 1, .62, 1], [14, 1, .62, 1], [10, 13, .56, 2], [11, 14, .85, 2], [4, 7, .8, 2]);
    // nobody flies like a rag: he bends his hips and knees and brings his arms in front of him
    this.links.push([11, 0, .68, 3], [14, 0, .74, 3], [10, 1, .5, 3], [13, 1, .56, 3], [5, 1, .36, 3], [8, 1, .4, 3], [5, 2, .34, 3], [8, 2, .42, 3], [2, 0, d(2, 0) * .95, 3]);
    // hardly anybody lies stretched: one leg, sometimes one arm stays bent
    const one = seed * 7 % 1; if (one < .8) this.links.push([one < .4 ? 11 : 14, 0, .52 + one * .25, 4]); if (seed * 13 % 1 < .6) this.links.push([seed * 29 % 1 < .5 ? 5 : 8, 1, .44, 4]);
    // and nobody lies on his own knees and arms
    this.links.push([10, 1, .68, 5], [13, 1, .68, 5], [5, 1, .40, 5], [8, 1, .40, 5], [11, 0, .78, 5], [14, 0, .74, 5]);
    // the bumper takes the legs along, the trunk follows later: it turns onto the bonnet
    const v = Math.hypot(car.vx, car.vy), k = Math.min(1, 16 / Math.max(v, .1)) * (.76 + .42 * (seed * 23 % 1)), foot = Math.min(a[11 * 3 + 2], a[14 * 3 + 2]) - .07, spin = (seed - .5) * .7, s = Math.sin(car.yaw), c = Math.cos(car.yaw), edge = ((a[0] - car.x) * c - (a[1] - car.y) * s) / CAR.half, out = Math.min(5.5, v * .30) * Math.max(-1, Math.min(1, edge + (seed - .5) * 1.2)), wide = [c * out, -s * out]; this.lean = seed < .5 ? -1 : 1; this.phase = seed * 40; this.rolls = Math.min(1, .35 + (seed * 61 % 1)); this.rub = .85 + .45 * (seed * 41 % 1);
    // whoever is caught by a corner of the car is spun around and thrown aside, in the middle he goes over the bonnet
    for (let i = 0; i < n; i++) { const h = a[i * 3 + 2] - foot, low = h < .75 ? .66 + .16 * seed : h < 1.1 ? .5 + .14 * seed : .30 + .15 * seed, side = (i > 2 && i < 6) || (i > 8 && i < 12) ? spin : -spin; this.old[i * 3] -= (car.vx * k * (low + side * .25) + wide[0]) * STEP; this.old[i * 3 + 1] -= (car.vy * k * (low - side * .25) + wide[1]) * STEP; const turn = Math.max(-1, Math.min(1, edge * 1.1 + (seed * 17 % 1 - .5) * .9)) * Math.min(6, v * .4), rx = a[i * 3] - a[0], ry = a[i * 3 + 1] - a[1]; this.old[i * 3] += ry * turn * STEP; this.old[i * 3 + 1] -= rx * turn * STEP; this.old[i * 3 + 2] -= Math.min(1.2, v * .08) * (h < 1.1 ? 1 : -.4) * STEP; }
  }

  /** ground: height at a place of the world. The car goes on and may meet the body again. */
  step(dt: number, ground: (x: number, y: number) => number, car: Hitting | null) {
    if (this.asleep && !(car && this.near(car))) return; this.asleep = false; this.left = Math.min(this.left + dt, .1); const a = this.at, g = this.g, x = a[0], y = a[1]; g.x = x; g.y = y; g.z = ground(x, y); g.dx = (ground(x + .5, y) - g.z) / .5; g.dy = (ground(x, y + .5) - g.z) / .5;
    // the ground is not flat: how far it lies above or below that plane under every point
    for (let i = 0; i < POINTS.length; i++) { const k = i * 3, d = ground(a[k], a[k + 1]) - g.z - g.dx * (a[k] - x) - g.dy * (a[k + 1] - y); this.bump[i] = Math.max(-.6, Math.min(.6, d)); }
    const cx = car ? car.x - car.vx * this.left : 0, cy = car ? car.y - car.vy * this.left : 0; let gone = 0; while (this.left >= STEP) { this.left -= STEP; gone += STEP; this.t += STEP; this.one(car, cx + (car?.vx ?? 0) * gone, cy + (car?.vy ?? 0) * gone); }
    let most = 0; for (let i = 0; i < a.length; i++) most = Math.max(most, Math.abs(a[i] - this.old[i])); this.still = most < .12 * STEP + .0004 ? this.still + dt : 0; if (this.still > .6 || this.t > 14) this.asleep = true;
  }
  /** Two bodies do not fly through each other. */
  apart(b: Doll) {
    const p = this.at, q = b.at, x = p[0] - q[0], y = p[1] - q[1], z = p[2] - q[2]; if (x * x + y * y + z * z > 4 || this.asleep && b.asleep) return; for (const i of CORE) for (const j of CORE) { const k = i * 3, l = j * 3, u = p[k] - q[l], v = p[k + 1] - q[l + 1]; let w = p[k + 2] - q[l + 2]; const d = Math.sqrt(u * u + v * v + w * w) || 1e-6, m = (.44 - d) / d * .55; if (m <= 0) continue; /* on the ground they push sideways, nobody is set upright */ if (this.lands && b.lands) w *= .12; for (const [a, o, n, s, D] of [[p, this.old, k, 1, this], [q, b.old, l, -1, b]] as const) { if (D.asleep) continue;      // who has come to rest is not pushed into the ground
      a[n] += u * m * s; a[n + 1] += v * m * s; a[n + 2] += w * m * s; o[n] += u * m * s * .6; o[n + 1] += v * m * s * .6; o[n + 2] += w * m * s * .6; } }
  }
  /** speed of the hips, m/s, and its direction */
  get flight() { const k = 1 / STEP; return { vx: (this.at[0] - this.old[0]) * k, vy: (this.at[1] - this.old[1]) * k }; }
  private near(c: Hitting) { const x = this.at[0] - c.x, y = this.at[1] - c.y; return x * x + y * y < 9 && Math.hypot(c.vx, c.vy) > .5; }

  private one(car: Hitting | null, cx: number, cy: number) {
    const a = this.at, o = this.old, n = POINTS.length; let mx = 0, my = 0, mz = 0; for (let i = 0; i < n; i++) { mx += a[i * 3] - o[i * 3]; my += a[i * 3 + 1] - o[i * 3 + 1]; mz += a[i * 3 + 2] - o[i * 3 + 2]; } mx /= n; my /= n; mz /= n;
    // who lies on the ground only gets slower, whatever he rolls over or bumps into, unless the nose of the car hits him again
    if (this.lands) { const v = Math.hypot(mx, my); if (v > this.fast) { const w = 1 - this.fast / v; for (let i = 0; i < n; i++) { o[i * 3] += mx * w; o[i * 3 + 1] += my * w; } mx *= 1 - w; my *= 1 - w; } else this.fast = v; } else this.fast = Infinity;
    // muscles: the limbs do not swing like ropes
    this.tense = Math.max(0, Math.min(1, (this.t - .20) * 3)) * (this.lands ? Math.max(0, 1 - (this.t - this.lands) * 5) : .42); const own = 1 - 1.1 * STEP, high = (this.lands ? .6 : RISE) * STEP - mz; if (high < 0) { for (let i = 0; i < n; i++) o[i * 3 + 2] -= high; mz += high; } for (let i = 0; i < n; i++) { const k = i * 3, vx = mx + (a[k] - o[k] - mx) * own, vy = my + (a[k + 1] - o[k + 1] - my) * own, vz = mz + (a[k + 2] - o[k + 2] - mz) * own - G * STEP * STEP; o[k] = a[k]; o[k + 1] = a[k + 1]; o[k + 2] = a[k + 2]; a[k] += vx; a[k + 1] += vy; a[k + 2] += vz; }
    // whoever comes down fast rolls on over his side, slower and slower
    const pace = this.lands ? Math.hypot(mx, my) / STEP : 0, since = this.t - this.lands, roll = pace > 2.2 && this.turned < 5 * this.rolls && a[8] - a[2] < .4 && a[2] - a[8] < .4 ? Math.min(1, (pace - 2.2) / 1.2) : 0; /* as long as he is much too fast the ground brakes him all the same */ this.rolling = roll * Math.max(0, Math.min(1, (13 - pace) / 5));
    if (roll > 0) this.over(roll, mx / STEP, my / STEP);
    if (this.lands) { const g = this.g, over = (k: number, i: number) => a[k + 2] - g.z - g.dx * (a[k] - g.x) - g.dy * (a[k + 1] - g.y) - this.bump[i], high = (over(0, 0) + over(3, 1)) / 2; this.low = Math.min(this.low, high); if (high > this.low + (roll > .1 ? .15 : .06)) for (let i = 0; i < n; i++) { const k = i * 3, up = a[k + 2] - o[k + 2] - g.dx * (a[k] - o[k]) - g.dy * (a[k + 1] - o[k + 1]); if (up > 0) a[k + 2] -= up; a[k + 2] -= 14 * STEP * STEP; } } else this.low = 9;
    // who has come down stays down: nothing lifts his chest, arms or head again
    if (this.lands && since > .06) { const g = this.g; for (let i = 0; i < n; i++) { const k = i * 3, high = a[k + 2] - g.z - g.dx * (a[k] - g.x) - g.dy * (a[k + 1] - g.y); if (high < (roll > .1 ? .50 : .24)) continue; const up = a[k + 2] - o[k + 2] - g.dx * (a[k] - o[k]) - g.dy * (a[k + 1] - o[k + 1]); if (up > 0) { a[k + 2] -= up * .9; } } }
    // on the ground nobody holds a leg or an arm up
    if (this.lands && roll < .1) for (let i = 4; i < n; i++) { const g = this.g, k = i * 3; if (a[k + 2] - g.z - g.dx * (a[k] - g.x) - g.dy * (a[k + 1] - g.y) - this.bump[i] > (since > .35 ? .16 : .28)) { a[k + 2] -= (since > .35 ? 52 : 34) * STEP * STEP; if (i === 11 || i === 14) { const rx = a[9] - a[18], ry = a[10] - a[19], l = (Math.hypot(rx, ry) || 1) * (i === 11 ? 1 : -1); a[k] += rx / l * 22 * STEP * STEP; a[k + 1] += ry / l * 22 * STEP * STEP; } } }
    // cloth and heather brake the whole body
    if (this.lands) { const g = this.g; if (a[2] - g.z - g.dx * (a[0] - g.x) - g.dy * (a[1] - g.y) < .42) { const l = Math.hypot(mx, my), w = Math.min(1, this.rub * (1 - .30 * this.rolling) * G * STEP * STEP / Math.max(l, 1e-9)); for (let i = 0; i < n; i++) { o[i * 3] += mx * w; o[i * 3 + 1] += my * w; } } }
    // nobody stands or slides on his head: the hips tip over
    if (this.lands && a[2] - a[8] > .12) { const l = Math.hypot(mx, my) || 1, w = 16 * STEP * STEP; for (const i of [0, 9, 12]) { a[i * 3] += (l > 1e-6 ? mx / l : this.lean) * w; a[i * 3 + 1] += my / l * w; a[i * 3 + 2] -= w * 1.6; } }
    // on the car he folds and rolls, he does not stand on his head: hips and legs come down behind him
    if (!this.lands && this.t > .1 && a[2] - a[8] > -.1) { const w = 34 * STEP * STEP; for (const i of [10, 11, 13, 14]) if (a[i * 3 + 2] > a[2] + .05) a[i * 3 + 2] -= w; if (a[2] - a[8] > .2) for (const i of [0, 9, 12]) a[i * 3 + 2] -= w * .6; }
    // arms and knees come out from under the trunk, each to its side
    if (this.lands) for (const [i, e] of [[4, 1], [5, 1], [7, -1], [8, -1], [10, .5], [13, -.5]]) { const rx = a[9] - a[18], ry = a[10] - a[19], l = Math.hypot(rx, ry); if (l < .1) continue; const k = i * 3, out = ((a[k] - (a[0] + a[3]) / 2) * rx + (a[k + 1] - (a[1] + a[4]) / 2) * ry) / l * Math.sign(e), w = Math.abs(e) * 30 * STEP * STEP / l * Math.sign(e); if (out < .30 * Math.abs(e) + .06) { a[k] += rx * w * (1 - roll); a[k + 1] += ry * w * (1 - roll); } }
    // he slides on his back or side, never sitting upright
    if (this.lands && a[8] - a[2] - this.g.dx * (a[6] - a[0]) - this.g.dy * (a[7] - a[1]) > .16) { const x = a[27] - a[36], y = a[28] - a[37], l = Math.hypot(x, y) || 1, w = this.lean * 42 * STEP * STEP / l; for (const i of [1, 2, 3, 6]) { a[i * 3] += x * w; a[i * 3 + 1] += y * w; } }
    for (let r = 0; r < 7; r++) { for (const [i, j, l, kind] of this.links) this.pull(i, j, l, kind); this.joints(); }
    if (car) this.metal(car, cx, cy); this.floor(); if (this.fresh) { this.fresh = false; for (let i = 0; i < n; i++) { o[i * 3] += mx * .3; o[i * 3 + 1] += my * .3; } }
  }
  /** The trunk turns about its own length, its upper side towards where he slides; arms and legs follow, bent. */
  private over(much: number, vx: number, vy: number) {
    this.turned += STEP * 6 * much; const a = this.at, o = this.old, ux = a[3] - a[0], uy = a[4] - a[1], uz = a[5] - a[2], l = Math.hypot(ux, uy, uz) || 1, x = ux / l, y = uy / l, z = uz / l, across = vx * y - vy * x, w = Math.max(-8.5, Math.min(8.5, across / .28)) * STEP, v = Math.hypot(vx, vy) || 1, along = (vx * x + vy * y) / v, /* who slides head or feet first comes round to lie across */ round = -(along < 0 ? -1 : 1) * Math.sign(across || this.lean) * 5.5 * Math.abs(along) * STEP, ax = -x * w, ay = -y * w, az = -z * w + round * -1, qx = (a[0] + a[3]) / 2, qy = (a[1] + a[4]) / 2, qz = (a[2] + a[5]) / 2;
    let bx = 0, by = 0, bz = 0; for (const i of TRUNK) { const k = i * 3; bx += a[k] - o[k]; by += a[k + 1] - o[k + 1]; bz += a[k + 2] - o[k + 2]; } bx /= TRUNK.length; by /= TRUNK.length; bz /= TRUNK.length;
    for (let i = 0; i < POINTS.length; i++) {
      const k = i * 3, rx = a[k] - qx, ry = a[k + 1] - qy, rz = a[k + 2] - qz, tx = ay * rz - az * ry, ty = az * rx - ax * rz, tz = ax * ry - ay * rx, m = much * (TRUNK.includes(i) ? .34 : .20); o[k] += (a[k] - o[k] - bx - tx) * m; o[k + 1] += (a[k + 1] - o[k + 1] - by - ty) * m; o[k + 2] += (a[k + 2] - o[k + 2] - bz - tz) * m;
    }
  }
  private pull(i: number, j: number, l: number, kind: number) {
    const a = this.at, p = i * 3, q = j * 3, x = a[p] - a[q], y = a[p + 1] - a[q + 1], z = a[p + 2] - a[q + 2], d = Math.sqrt(x * x + y * y + z * z) || 1e-6; if (kind === 1 && d >= l || (kind === 2 || kind === 4) && d <= l || kind >= 4 && !this.lands || kind === 5 && d >= l) return; if (kind === 4 && a[p + 2] - this.g.z > .32) return; if (kind === 3 && i !== 2) l *= 1 + .34 * Math.sin(this.t * 11 + this.phase + i); const k = (l - d) / d / (LIGHT[i] + LIGHT[j]) * (kind === 4 ? .02 : kind === 5 ? .05 : kind === 3 ? (i === 5 || i === 8 ? .020 : .010) * this.tense : kind ? .5 : 1), u = k * LIGHT[i], v = k * LIGHT[j]; a[p] += x * u; a[p + 1] += y * u; a[p + 2] += z * u; a[q] -= x * v; a[q + 1] -= y * v; a[q + 2] -= z * v;
  }
  /** Direction in which the chest looks. */
  front(out = [0, 0, 0]) {
    const a = this.at, rx = a[18] - a[9] + a[36] - a[27], ry = a[19] - a[10] + a[37] - a[28], rz = a[20] - a[11] + a[38] - a[29], ux = a[3] - a[0], uy = a[4] - a[1], uz = a[5] - a[2]; let x = uy * rz - uz * ry, y = uz * rx - ux * rz, z = ux * ry - uy * rx; const l = Math.hypot(x, y, z) || 1; out[0] = x / l; out[1] = y / l; out[2] = z / l; return out;
  }
  /** Knees bend backwards only, elbows forwards only. */
  private f = [0, 0, 0];
  private joints() {
    const a = this.at, f = this.front(this.f); for (const [i, k, j, way] of [[9, 10, 11, 1], [12, 13, 14, 1], [3, 4, 5, -1], [6, 7, 8, -1]]) { const p = i * 3, q = k * 3, r = j * 3, b = ((a[q] - (a[p] + a[r]) / 2) * f[0] + (a[q + 1] - (a[p + 1] + a[r + 1]) / 2) * f[1] + (a[q + 2] - (a[p + 2] + a[r + 2]) / 2) * f[2]) * way; if (b > -.005) continue; const m = -b * way * .4; for (let c = 0; c < 3; c++) { a[q + c] += f[c] * m; a[p + c] -= f[c] * m * .3; a[r + c] -= f[c] * m * .5; } }
    // the back does not bend like a bow: a thigh goes hardly behind the trunk
    for (const [h, k] of [[9, 10], [12, 13]]) { const p = h * 3, q = k * 3, b = (a[q] - a[p]) * f[0] + (a[q + 1] - a[p + 1]) * f[1] + (a[q + 2] - a[p + 2]) * f[2]; if (b > -.10) continue; const m = (-.10 - b) * .3; for (let c = 0; c < 3; c++) { a[q + c] += f[c] * m; a[p + c] -= f[c] * m * .5; } }
  }
  /** just come down: the ground takes a third of the speed */ private fresh = false;
  private floor() {
    const a = this.at, o = this.old, g = this.g, l = 1 / Math.sqrt(1 + g.dx * g.dx + g.dy * g.dy), nx = -g.dx * l, ny = -g.dy * l; for (let i = 0; i < POINTS.length; i++) {
      const k = i * 3, deep = (g.z + this.bump[i] + g.dx * (a[k] - g.x) + g.dy * (a[k + 1] - g.y) + THICK[i] - a[k + 2]) * l; if (deep <= 0) continue; if ((i < 3 || this.t > .3) && !this.lands) { this.lands = this.t; this.fresh = true; } const vx = a[k] - o[k], vy = a[k + 1] - o[k + 1], vz = a[k + 2] - o[k + 2], vn = vx * nx + vy * ny + vz * l; let tx = vx - vn * nx, ty = vy - vn * ny, tz = vz - vn * l; const t = Math.hypot(tx, ty, tz), rub = Math.min(1, ((i > 8 && this.lands ? .5 : 1.5) * (1 - .75 * this.rolling) * G * STEP * STEP + .35 * (1 - this.rolling) * Math.max(0, -vn)) / Math.max(t, 1e-9));
      a[k] += nx * deep; a[k + 1] += ny * deep; a[k + 2] += l * deep; tx *= 1 - rub; ty *= 1 - rub; tz *= 1 - rub; const up = vn < 0 ? -vn * .12 : vn; o[k] = a[k] - tx - nx * up; o[k + 1] = a[k + 1] - ty - ny * up; o[k + 2] = a[k + 2] - tz - l * up;
    }
  }
  /** The car is a box with a bonnet. It pushes, lifts, and passes over whoever lies flat. */
  private metal(c: Hitting, cx: number, cy: number) {
    const a = this.at, o = this.old, s = Math.sin(c.yaw), e = Math.cos(c.yaw); if (Math.abs(a[0] - cx) > 4 || Math.abs(a[1] - cy) > 4) return; for (let i = 0; i < POINTS.length; i++) {
      const k = i * 3, r = THICK[i], dx = a[k] - cx, dy = a[k + 1] - cy, x = dx * e - dy * s, y = dx * s + dy * e, z = a[k + 2] - c.z; if (Math.abs(x) > CAR.half + r || y < CAR.tail - r || y > CAR.nose + r || z < (this.t > .25 ? .45 : CAR.floor)) continue; const slope = (y - CAR.screen) / -.75, top = (y > CAR.screen ? CAR.bonnet : CAR.bonnet + (CAR.roof - CAR.bonnet) * Math.min(1, slope) - Math.max(0, CAR.back - y) * .9) + r; if (z >= top) continue;
      const up = top - z, side = CAR.half + r - Math.abs(x), nose = CAR.nose + r - y, tail = y - CAR.tail + r, least = Math.min(side, nose, tail); let px = 0, py = 0;
      if (up < .42 && up < least * 1.6 && !(this.lands && z - CAR.floor < .45)) { a[k + 2] += up * .8; o[k + 2] += up * .72; px = (Math.abs(x) > .12 ? Math.sign(x) : this.lean) * (this.t > .2 ? 20 : 9) * STEP * STEP; if (this.t > .2) { const v = Math.hypot(c.vx, c.vy); if (v > 4) { o[k] += c.vx / v * 10 * STEP * STEP; o[k + 1] += c.vy / v * 10 * STEP * STEP; } } } else if (least === side) px = (x < 0 ? -side : side) * .7; else { if (least === nose) this.fast = Infinity; py = least === nose ? nose * .7 : -tail * .7; if (this.t > .12) px = (Math.abs(x) > .12 ? Math.sign(x) : this.lean) * 90 * STEP * STEP; }      // whoever is still before the bumper is pushed aside
      const mx = px * e + py * s, my = -px * s + py * e; a[k] += mx; a[k + 1] += my;
      // later the metal only makes room: nobody is dragged along by its sides or its tail
      if (this.t > .1 && least !== nose) { o[k] += mx * .85; o[k + 1] += my * .85; }
      // and nobody flies ahead faster than the car
      const v = Math.hypot(c.vx, c.vy) || 1, ux = c.vx / v, uy = c.vy / v, over = (a[k] - o[k]) * ux + (a[k + 1] - o[k + 1]) * uy - v * STEP; if (over > 0) { o[k] += ux * over; o[k + 1] += uy * over; }
      // the metal takes the body along
      const grab = up < .42 ? (this.t < .15 ? .03 : .001) : this.t < .15 ? .10 : .002; o[k] += (a[k] - o[k] - c.vx * STEP) * grab; o[k + 1] += (a[k + 1] - o[k + 1] - c.vy * STEP) * grab;
    }
  }
}
