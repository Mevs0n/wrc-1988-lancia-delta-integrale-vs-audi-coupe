/** Draws the people beside the road and the tape in front of them. Who stands where: src/world/people.ts; shader: wgsl/people.wgsl; docs/people.md. */
import type { Loader } from '../core/loader';
import { bufferOf, shader } from '../core/gpu';
import { depthState, entry, layoutOf } from './layouts';
import type { FrameInput, WorldPart, WorldView } from './parts';
import type { Renderer } from './renderer';
import { SHARED_GROUND } from './shared';
import { Folk } from './folk';
import type { Act } from '../world/folk';
import { besideStage, matesOf, FIRST_THING, placePeople, RAC, shape, dodge, newAside, struck, handsOn, PUSHING, type Help, STRIDE, thing, THINGS, thingSolids, VARIANTS, aidFor, aidStep, type Aid, type Aside, type Crowd, type Person, type Plan, POLICE } from '../world/people';
import type { CarState } from '../types';
import { Track } from '../world/track';
import { BACK, SHOTS } from '../game/cameras';
import code from './wgsl/people.wgsl?raw';

const ROW = 24, ROPE = 11, A = (format: GPUVertexFormat, offset: number, shaderLocation: number): GPUVertexAttribute => ({ format, offset, shaderLocation });
const BODY: GPUVertexBufferLayout = { arrayStride: STRIDE * 4, attributes: [A('float32x3', 0, 0), A('float32x3', 12, 1), A('float32x3', 24, 2)] }, TAPE: GPUVertexBufferLayout = { arrayStride: ROPE * 4, attributes: [A('float32x3', 0, 0), A('float32x3', 12, 1), A('float32x2', 24, 2), A('float32x3', 32, 3)] };
type Kind = 'people' | 'rope' | 'spot';
const GROUND = 20, HELI = FIRST_THING + THINGS.indexOf('helicopter');

export class People implements WorldPart {
  readonly name = 'people'; ready = false; readonly options = { /** farther away a person has fewer triangles, metres */ fine: 24, far: 260 };
  plan: Plan = { people: [], tapes: [], things: [] }; /** drawn in the last picture, for tests */ triangles = 0; shown = 0;
  /** who pushes the stuck car, set by the app before every picture */ help: Help | null = null;
  /** what is heard of them: marshals with a whistle, and the helicopter */ readonly noises: { whistles: [number, number, number][]; helicopter: [number, number, number] | null } = { whistles: [], helicopter: null };
  /** the people themselves, once their clothes and movements are loaded; until then the simple figures of this file */ readonly folk: Folk;
  /** people, then things */
  private all: Person[] = [];
  private module: GPUShaderModule; private layout: GPUBindGroupLayout; private group!: GPUBindGroup; private vb!: GPUBuffer; private ib!: GPUBuffer; private rope: GPUBuffer | null = null; private ropes = 0; private ranges: { first: number; count: number }[][] = [];
  private data = new Float32Array(0); private buf!: GPUBuffer; private aside: Aside[] = []; private heads = new Float32Array(0); private pipes = new Map<string, GPURenderPipeline>(); private lists = new Map<WorldView, { n: number; id: Uint16Array; fine: Uint8Array }>(); private last = NaN;

  constructor(private R: Renderer) { this.layout = layoutOf(R.gpu, 'people', [entry.sto(0, 1)]); this.module = shader(R.gpu.device, SHARED_GROUND + '\n' + code, 'people'); this.folk = new Folk(R); }

  async load(loader: Loader) {
    const d = this.R.gpu.device, v: number[] = [], ix: number[] = []; this.ranges = [...VARIANTS.map(o => (fine: boolean) => shape(o, fine)), ...THINGS.map(t => (fine: boolean) => thing(t, fine))].map(make => [true, false].map(fine => { const m = make(fine), first = ix.length, base = v.length / STRIDE; for (const x of m.v) v.push(x); for (const i of m.i) ix.push(i + base); return { first, count: m.i.length }; }));
    this.vb = bufferOf(d, new Float32Array(v), GPUBufferUsage.VERTEX, 'people vertices'); this.ib = bufferOf(d, new Uint32Array(ix), GPUBufferUsage.INDEX, 'people indices'); this.set(RAC);
    await Promise.all((['people', 'rope', 'spot'] as Kind[]).map(async k => this.pipes.set(this.key(k, this.R.main), await d.createRenderPipelineAsync(this.descriptor(k, this.R.main))))); this.ready = true; const more = this.folk.load(loader).catch(e => console.warn('simple people:', String(e))); if (this.wait) await more;
  }
  /** Other people for another rally. */
  set(crowd: Crowd, back = false) {
    const T = Track.last, d = this.R.gpu.device; if (!T) return; this.plan = crowd === RAC ? (p => ({ ...p, things: p.things.filter(q => THINGS[q.variant - FIRST_THING] === 'banner') }))(placePeople(T, crowd)) : besideStage(T, crowd, back); this.hits.clear(); for (const q of thingSolids(this.plan.things, T.solids.length)) if (q.solid.kind === 'breaks') this.hits.set(q.solid.index, this.plan.people.length + q.thing); this.falls.clear(); this.back = back; if (back) for (const p of [...this.plan.people, ...this.plan.things]) { p.s = T.length - p.s; p.d = -p.d; }       // the light is kept by places on the road of the film
    const P = this.all = [...this.plan.people, ...this.plan.things], n = P.length; this.data = new Float32Array(Math.max(1, n) * ROW); const U = new Uint32Array(this.data.buffer); this.aside = P.map(newAside); this.lying.clear(); this.heads = new Float32Array(n); this.steps = new Float32Array(n); this.turns = new Float32Array(n); this.looks = Uint8Array.from(P, p => p.variant); this.dress = crowd.dress; this.lists.clear(); this.last = NaN;
    P.forEach((p, i) => { this.data.set([p.x, p.y, p.z, p.yaw, p.s, p.d, 0, p.size, 0, p.variant >= FIRST_THING ? 2 + Math.max(0, p.variant - FIRST_THING - THINGS.indexOf('rac') + 1) : VARIANTS[p.variant].woman ? (i * .618034 + .13) % 1 * .6 : VARIANTS[p.variant].coat === 'shirt' ? .5 + (i * .618034 + .13) % 1 * .5 : (i * .618034 + .13) % 1, 0, 0], i * ROW); U.set(p.colours, i * ROW + 12); if (p.variant !== HELI) { const e = .4, h = T.height(p.s, p.d), a = T.toWorld(p.s + e, p.d), b = T.toWorld(p.s, p.d + e), ax = a.x - p.x, ay = a.y - p.y, bx = b.x - p.x, by = b.y - p.y, da = T.height(p.s + e, p.d) - h, db = T.height(p.s, p.d + e) - h, k = ax * by - ay * bx || 1, t = THINGS[p.variant - FIRST_THING]; this.data.set([(da * by - db * ay) / k, (db * ax - da * bx) / k, t === 'ambulance' ? 1.5 : t === 'table' ? .75 : t ? .22 : .42 * p.size, t === 'ambulance' ? 1.7 : 1], i * ROW + GROUND); } });
    // nobody stands in bracken up to the neck: their place and the way to the road are trodden down, and what tells the driver the way is kept free
    const free: number[][] = [], way = (s: number, d: number) => { for (let e = Math.abs(d) + .8; e > 2.4; e -= .8) { const w = T.toWorld(s, Math.sign(d) * e); free.push([w.x, w.y]); } }; for (const p of P) if (p.variant !== HELI) way(p.s, p.d);
    // nothing grows between a banner and the car that comes
    for (const p of P) if (THINGS[p.variant - FIRST_THING] === 'banner') for (const m of [14, 28]) for (const e of [-1.9, 0, 1.9]) { const a = T.toWorld(p.s + (back ? m : -m), 0), b = T.toWorld(p.s, p.d + e), ax = a.x, ay = a.y, n = Math.ceil(Math.hypot(b.x - ax, b.y - ay)); for (let k = 3; k <= n; k++) free.push([ax + (b.x - ax) * k / n, ay + (b.y - ay) * k / n]); }
    for (const q of T.solids) if (q.type === 'board' || q.type === 'sign') { const w = T.project(q.x, q.y); for (let k = -12; k <= 1; k += 1) way(w.s + (back ? -k : k), w.d); } for (const c of back ? BACK : SHOTS) if (c.kind === 'stand') way(back ? T.length - c.s! : c.s!, back ? -c.d! : c.d!); this.R.scatter.trample(free);
    this.buf?.destroy(); this.buf = bufferOf(d, this.data, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST, 'people'); this.group = d.createBindGroup({ layout: this.layout, label: 'people', entries: [{ binding: 0, resource: { buffer: this.buf } }] });
    this.folk.set(this.plan.people, crowd.dress, crowd.skin); this.R.scatter.tread(this.plan.people.map(p => [p.x, p.y])); this.speeds = new Float32Array(this.plan.people.length); this.pushes = new Uint8Array(this.plan.people.length); this.mates = matesOf(this.plan.people); this.ways = Float32Array.from(this.plan.people, p => { const s = p.s + (back ? 25 : -25), q = T.toWorld(Math.max(0, Math.min(T.length, s)), 0); return Math.atan2(q.x - p.x, q.y - p.y); });
    this.noises.whistles = this.plan.people.filter(p => VARIANTS[p.variant].pose === 'whistle').map(p => [p.x, p.y, p.z + 1.6]); this.noises.helicopter = null;
    // tape: hangs a little between two stakes
    const r: number[] = [], w = { s: 0, d: 0 }, quad = (a: number[], b: number[], c: number[], e: number[]) => { for (const q of [a, b, c, a, c, e]) r.push(...q); };
    for (const t of this.plan.tapes) {
      const dx = t.b[0] - t.a[0], dy = t.b[1] - t.a[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l; T.project(t.a[0], t.a[1], NaN, w); const s = w.s, o = w.d, N = 8, at = (k: number, up: number) => { const u = k / N; return [t.a[0] + dx * u, t.a[1] + dy * u, t.a[2] + (t.b[2] - t.a[2]) * u + .92 - .10 * 4 * u * (1 - u) + up * .07, nx, ny, 0, u * l, up, s, o, .92]; };
      for (let k = 0; k < N; k++) quad(at(k, 0), at(k + 1, 0), at(k + 1, 1), at(k, 1));
      for (const e of [t.a, t.b]) for (let k = 0; k < 4; k++) { const c = (j: number, z: number) => { const g = (j + .5) * Math.PI / 2, m = (k + 1) * Math.PI / 2; return [e[0] + Math.cos(g) * .024, e[1] + Math.sin(g) * .024, e[2] + z, Math.cos(m), Math.sin(m), 0, 0, -1, s, o, z]; }; quad(c(k, -.1), c(k + 1, -.1), c(k + 1, 1.06), c(k, 1.06)); }
    }
    this.rope?.destroy(); this.band = new Float32Array(r); this.torn.clear(); this.rope = r.length ? bufferOf(d, this.band, GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST, 'people tape') : null; this.ropes = r.length / ROPE;
  }

  /** Heads follow the car, and whoever is in its way goes aside. */
  prepare(i?: FrameInput) {
    if (!i || !this.ready) return; const c = i.state, P = this.plan.people; if (!c || !P.length) return; let dt = this.last === this.last ? c.t - this.last : 0; this.last = c.t; if (dt < 0 || dt > .5) { this.upright(); dt = 0; } if (dt > 0 && this.lying.size > 1) { this.folk.crowd(this.lying); this.folk.crowd(this.lying); }
    const car = { x: c.x, y: c.y, z: c.z, yaw: c.yaw, vx: c.vx, vy: c.vy }, k = 1 - Math.exp(-dt * 6); for (let j = 0; j < P.length; j++) {
      const p = P[j], a = this.aside[j], o = j * ROW, dx = c.x - p.x, dy = c.y - p.y, near = dx * dx + dy * dy; const at = this.help ? this.help.who.indexOf(j) : -1; if (this.lying.has(j)) { if (near < 10000) { car.z = this.ground(c.x, c.y); this.folk.falling(j, this.data, o, dt, this.ground, car); const T = Track.last!; T.project(this.data[o], this.data[o + 1], p.s, this.w); this.data[o + 4] = this.w.s; this.data[o + 5] = this.w.d; this.hint = this.w.s; } continue; }
      if (at < 0) { if (near < 3600 || a.vx || a.vy) { const e = this.outward(p); dodge(p, c, e, (j * .618034 + .21) % 1, dt, a); } this.looks[j] = p.variant; }
      else { const g = handsOn(this.help!, at, c, this.goal), gx = g.x - p.x - a.x, gy = g.y - p.y - a.y, l = Math.hypot(gx, gy), go = l > 0 ? Math.min(1, 4.6 * dt / l) : 0; a.x += gx * go; a.y += gy * go; this.looks[j] = l < .6 ? PUSHING[this.dress] : p.variant; }
      if (at < 0 && dt > 0 && near < 9 && !this.figures && Math.hypot(c.vx, c.vy) > 1.2 && struck(p.x + a.x, p.y + a.y, c)) { this.hint = p.s; car.z = this.ground(c.x, c.y); this.folk.fall(j, this.data, o, car); this.lying.add(j); this.onHit?.(j, Math.hypot(c.vx, c.vy)); continue; }
      if (at < 0 && dt > 0 && !this.figures && this.lying.size && this.bowled(j, o)) continue; if (at < 0 && dt > 0) this.aid(j, near, c, dt);
      let want = 0; if (!this.figures && near >= 14400) { const m = this.mates[j], u = Math.sin(c.t * .13 + j * 2.4); want = m >= 0 && u < .45 ? Math.atan2(P[m].x - p.x, P[m].y - p.y) - p.yaw : u < -.3 ? 0 : this.ways[j] - p.yaw + .25 * Math.sin(c.t * .31 + j); want -= Math.round(want / (2 * Math.PI)) * 2 * Math.PI; want = Math.max(-.9, Math.min(.9, want)); } if (near < 14400) { let lx = dx, ly = dy; if (near > 64 && this.lying.size) { let least = 324; for (const q of this.lying) { const u = this.data[q * ROW] - p.x - a.x, v = this.data[q * ROW + 1] - p.y - a.y, l = u * u + v * v; if (l < least) { least = l; lx = u; ly = v; } } } want = Math.atan2(lx, ly) - p.yaw; want -= Math.round(want / (2 * Math.PI)) * 2 * Math.PI; want = Math.max(-.95, Math.min(.95, want)); } this.heads[j] += (want - this.heads[j]) * (dt ? k : 1);
      const far = Math.hypot(p.x + a.x - this.data[o], p.y + a.y - this.data[o + 1]), pace = dt > 0 ? Math.min(1, far / dt / 1.2) : 0; this.speeds[j] += ((dt > 0 ? Math.min(6, far / dt) : 0) - this.speeds[j]) * (dt ? Math.min(1, dt * 9) : 1); this.pushes[j] = +(this.looks[j] !== p.variant); this.steps[j] += (pace - this.steps[j]) * (dt ? k * 1.5 > 1 ? 1 : k * 1.5 : 1); this.data[o + 10] = (this.data[o + 10] + far * 4.2) % (2 * Math.PI); this.data[o + 11] = this.steps[j];       // legs
      // whoever walks turns to where he goes, whoever pushes to the car; the head keeps its direction
      let body = 0; if (this.looks[j] !== p.variant) body = Math.atan2(dx - a.x, dy - a.y) - p.yaw; else if (this.steps[j] < .15 && near < 14400 && this.lying.size && near > 64) { let least = 324; for (const q of this.lying) { const u = this.data[q * ROW] - p.x - a.x, v = this.data[q * ROW + 1] - p.y - a.y, l = u * u + v * v; if (l < least) { least = l; body = Math.atan2(u, v) - p.yaw; } } } else if (this.steps[j] > .15 && far > 1e-5) body = Math.atan2(p.x + a.x - this.data[o], p.y + a.y - this.data[o + 1]) - p.yaw; body -= Math.round(body / (2 * Math.PI)) * 2 * Math.PI; if (at < 0 && this.speeds[j] < 1.2) body = Math.max(-2.2, Math.min(2.2, body)); let more = body - this.turns[j]; more -= Math.round(more / (2 * Math.PI)) * 2 * Math.PI; this.turns[j] += more * (dt ? k : 0); this.data[o + 3] = p.yaw + this.turns[j];
      if (at >= 0 || a.x * a.x + a.y * a.y > .5) { const T = Track.last!; T.project(p.x + a.x, p.y + a.y, p.s, this.w); this.data[o + 2] = T.height(this.w.s, this.w.d) - .015; } else this.data[o + 2] = p.z;
      this.data[o] = p.x + a.x; this.data[o + 1] = p.y + a.y; let head = this.heads[j] - this.turns[j]; head -= Math.round(head / (2 * Math.PI)) * 2 * Math.PI; this.data[o + 8] = Math.max(-1.3, Math.min(1.3, head));
    }
    if (dt > 0) this.tear(c); for (const e of i.events ?? []) { const j = e.type === 'hit' && e.solid !== undefined ? this.hits.get(e.solid) : undefined; if (j !== undefined && !this.falls.has(j)) this.falls.set(j, { t: 0, vx: e.vx ?? c.vx, vy: e.vy ?? c.vy }); }
    for (const [j, f] of this.falls) {
      // it tips over in the direction of the blow and slides a few metres
      f.t += dt; const p = this.all[j], o = j * ROW, v = Math.hypot(f.vx, f.vy) || 1, u = Math.min(1, f.t / .9), way = Math.min(7, v * .35) * u * (2 - u), a = 1.5 * Math.min(1, f.t / .45) ** 2, x = p.x + f.vx / v * way, y = p.y + f.vy / v * way, T = Track.last!; T.project(x, y, p.s, this.w); this.data[o] = x; this.data[o + 1] = y; this.data[o + 2] = T.height(this.w.s, this.w.d) + .35 * 4 * u * (1 - u) + .04; this.data[o + 10] = f.vx / v * a; this.data[o + 11] = f.vy / v * a;
    }
    for (let j = P.length; j < this.all.length; j++) if (this.all[j].variant === HELI) this.fly(j, c, dt);
    if (!this.figures) this.folk.rain(i.rain > .3), this.folk.prepare(this.data, ROW, i.camera, i.dt > 0 ? Math.min(.1, i.dt) : 0, j => this.act(j, c), j => this.speeds[j]);
    this.R.gpu.queue.writeBuffer(this.buf, 0, this.data);
  }

  /** wait for the real people before the first picture (proof page) */ wait = false; /** neighbour in a talk, or −1 */ private mates: Int16Array = new Int16Array(0); private speeds = new Float32Array(0); private pushes = new Uint8Array(0);
  private get figures() { return !this.folk.ready; }
  /** whom the car has hit */ readonly lying = new Set<number>(); /** told when the car hits person j at so many m/s */ onHit?: (j: number, v: number) => void; private hint = 0; private from = { x: 0, y: 0 }; private g = { s: 0, d: 0 };
  private ground = (x: number, y: number) => { const T = Track.last!; T.project(x, y, this.hint, this.g); return T.height(this.g.s, this.g.d); };
  /** Direction away from the road. */
  private outward(p: Person) { const T = Track.last!, q = T.toWorld(p.s, 0), e = this.from; e.x = p.x - q.x; e.y = p.y - q.y; const l = Math.hypot(e.x, e.y) || 1; e.x /= l; e.y /= l; return e; }
  /** Tape that the car drives through is torn off and lies on the ground. */ private band = new Float32Array(0); private torn = new Set<number>();
  private tear(c: CarState) {
    const s = Math.sin(c.yaw), e = Math.cos(c.yaw), L = 48 * ROPE; this.plan.tapes.forEach((t, k) => { if (this.torn.has(k) || Math.abs(t.a[0] - c.x) > 9 || Math.abs(t.a[1] - c.y) > 9) return; for (let u = 0; u <= 1; u += .05) { const x = t.a[0] + (t.b[0] - t.a[0]) * u - c.x, y = t.a[1] + (t.b[1] - t.a[1]) * u - c.y; if (Math.abs(x * e - y * s) > .86 || Math.abs(x * s + y * e) > 1.95) continue;
      this.torn.add(k); const o = k * 2 * L, v = this.band.slice(o, o + L); for (let i = 0; i < L; i += ROPE) { const q = v[i + 6] / (Math.hypot(t.b[0] - t.a[0], t.b[1] - t.a[1]) || 1), way = 1.1 * Math.sin(Math.PI * q) + .25 * Math.sin(q * 17 + k) + v[i + 7] * .06; v[i] += s * way; v[i + 1] += e * way; this.hint = v[i + 8]; v[i + 2] = this.ground(v[i], v[i + 1]) + .05 + .02 * Math.sin(q * 40); v[i + 3] = v[i + 4] = 0; v[i + 5] = 1; v[i + 10] = .05; } if (this.rope) this.R.gpu.queue.writeBuffer(this.rope, o * 4, v); return; } });
  }
  private upright() { if (this.torn.size && this.rope) this.R.gpu.queue.writeBuffer(this.rope, 0, this.band); this.torn.clear(); this.aids.clear(); this.second.clear(); for (const a of this.aside) Object.assign(a, newAside()); this.lying.clear(); this.folk.stand(); }
  /** direction in which the car appears */ private ways = new Float32Array(0);
  /** knocked down by another body: they knock down nobody else */ private second = new Set<number>();
  /** Somebody who flies knocks down whoever stands in his way. */
  private bowled(j: number, o: number): boolean {
    for (const q of this.lying) { if (this.second.has(q)) continue; const h = this.folk.hips(q); if (!h) continue; const x = this.data[o] - h.x, y = this.data[o + 1] - h.y, v = Math.hypot(h.vx, h.vy); if (x * x + y * y > .25 || v < 3.5 || h.z > this.data[o + 2] + 1.7 || x * h.vx + y * h.vy < 0) continue; this.folk.fall(j, this.data, o, { x: h.x - h.vx / v * 2, y: h.y - h.vy / v * 2, z: this.data[o + 2], yaw: Math.atan2(h.vx, h.vy), vx: h.vx * .55, vy: h.vy * .55 }); this.lying.add(j); this.second.add(j); return true; } return false;
  }
  /** Two people run to everybody who lies there, once the car is away; never onto the road. */
  private aids = new Map<number, Aid>();
  private aid(j: number, near: number, c: CarState, dt: number) {
    const p = this.plan.people[j], a = this.aside[j]; let g = this.aids.get(j); const from = (p.x - c.x) * c.vx + (p.y - c.y) * c.vy < 0; if (near < (from ? 200 : 900) && c.vx * c.vx + c.vy * c.vy > 9) { if (g) this.aids.delete(j); return; } if (!this.lying.size || p.marshal && !g) return;
    if (!g) { const found = aidFor(p.x + a.x, p.y + a.y, Math.sign(p.d), [...this.lying].flatMap(k => { const h = this.folk.hips(k); return h ? [{ k, x: h.x, y: h.y, d: this.data[k * ROW + 5], v: Math.hypot(h.vx, h.vy) }] : []; }), this.aids); if (!found) return; this.aids.set(j, g = found); }
    const h = this.folk.hips(g.who); if (h) aidStep(g, a, p, h.x, h.y, this.outward(p), dt), this.folk.tend(j, g.there && g.side > 0 ? g.who : -1, this.data, j * ROW, dt); else this.aids.delete(j);
  }
  /** The car leaves the road near him, or somebody lies there: hands out of the pockets. */
  private alarm(j: number, c: CarState): boolean { const o = j * ROW, x = this.data[o], y = this.data[o + 1], u = c.x - x, v = c.y - y; if (u * u + v * v < 400 && Math.abs(c.d) > 2.9 && c.vx * c.vx + c.vy * c.vy > 9) return true; for (const q of this.lying) { const a = this.data[q * ROW] - x, b = this.data[q * ROW + 1] - y; if (a * a + b * b < 324) return true; } return false; }
  /** What somebody does: runs aside, pushes, takes a picture, cheers when the car comes, or only looks. */
  private act(j: number, c: CarState): Act {
    const v = this.speeds[j]; if (this.pushes[j]) return 'push'; const aid = this.aids.get(j); if (aid?.there && v < .6) return aid.side > 0 ? 'kneel' : (j + Math.floor(c.t / 5)) % 2 ? 'talk' : 'watch'; if (v < 1 && !this.pushes[j] && this.alarm(j, c)) { const x = this.data[j * ROW] - c.x, y = this.data[j * ROW + 1] - c.y; const u = (j * .618034 + .4) % 1, r = Math.max(13, Math.hypot(c.vx, c.vy) * (1.05 - .5 * u)); if (x * x + y * y < r * r && x * c.vx + y * c.vy > 0 && u < .9) return 'flinch'; if (v < .25) return this.lying.size && this.folk.empty(j) && (j * .754877 + .1) % 1 < .42 ? 'shock' : 'watch'; } if (v > (this.aside[j].seen >= 0 ? .5 : 2.1)) return 'run'; if (v > .25) return 'walk'; const p = this.plan.people[j], dx = p.x - c.x, dy = p.y - c.y, l = dx * dx + dy * dy, fast = c.vx * c.vx + c.vy * c.vy > 25; if (!fast || p.marshal || l > 14400) { const m = this.mates[j]; return m >= 0 && Math.floor(c.t / 7 + j * .37 + (j < m ? 0 : 1)) % 2 ? 'talk' : 'idle'; }
    const pose = VARIANTS[p.variant].pose; if (p.variant === POLICE && !p.marshal) return 'idle'; if (pose === 'camera') return l < 4900 ? 'picture' : 'idle'; return l < 3000 && (pose === 'wave' || (j * .618034) % 1 < .45) ? 'cheer' : 'idle';
  }

  private key(k: Kind, v: WorldView) { return `${k} ${v.format} ${v.frontFace} ${v.target === 'main'}`; }
  private descriptor(k: Kind, v: WorldView): GPURenderPipelineDescriptor {
    const module = this.module, d = this.R.gpu.device; return { label: `${k} ${v.name}`, layout: d.createPipelineLayout({ bindGroupLayouts: [this.R.frameLayout, this.R.aroundLayout, this.layout] }), vertex: { module, entryPoint: k + '_vs', buffers: k === 'spot' ? [] : [k === 'people' ? BODY : TAPE] }, primitive: { topology: 'triangle-list', cullMode: k === 'rope' ? 'none' : 'back', frontFace: v.frontFace }, depthStencil: depthState(k !== 'spot'), ...(v.format ? { fragment: { module, entryPoint: `${k}_${v.target === 'main' ? 'fs' : 'far'}`, targets: [{ format: v.format, ...(k === 'spot' ? { blend: { color: { srcFactor: 'zero', dstFactor: 'src', operation: 'add' }, alpha: { srcFactor: 'zero', dstFactor: 'one', operation: 'add' } } as GPUBlendState } : {}) }] } } : {}) };
  }
  /** A new run: whatever fell stands again. */
  reset() { this.falls.clear(); this.upright(); this.steps.fill(0); this.turns.fill(0); for (let j = 0; j < this.all.length; j++) this.data[j * ROW + 10] = this.data[j * ROW + 11] = 0; this.last = NaN; }
  /** solid of the track → number in `all`; what was hit, when and how fast */
  private hits = new Map<number, number>(); private falls = new Map<number, { t: number; vx: number; vy: number }>(); private steps = new Float32Array(0); /** turn of the body away from its first direction; kind that is drawn (whoever pushes has his arms forwards) */ private turns = new Float32Array(0); private looks = new Uint8Array(0); private dress: Crowd['dress'] = 'cold'; private goal = { x: 0, y: 0 }; private back = false; private spin = 0; private w = { s: 0, d: 0 };
  /** It flies some 130 metres ahead of the car, above the trees, and sways a little. */
  private fly(j: number, c: CarState, dt: number) {
    const T = Track.last!, o = j * ROW, e = this.back ? -1 : 1, s = Math.max(5, Math.min(T.length - 5, c.s + e * (130 + 15 * Math.sin(c.t * .23)))), d = 9 * Math.sin(c.t * .31), p = T.toWorld(s, d), z = T.height(s, 0) + 30 + 3 * Math.sin(c.t * .17), a = T.sample(s).heading + (this.back ? Math.PI : 0) + .25 * Math.cos(c.t * .31), first = this.data[o + 2] < -400 || Math.hypot(p.x - this.data[o], p.y - this.data[o + 1]) > 150, k = first ? 1 : 1 - Math.exp(-dt * 1.2);
    this.data[o] += (p.x - this.data[o]) * k; this.data[o + 1] += (p.y - this.data[o + 1]) * k; this.data[o + 2] += (z - this.data[o + 2]) * k; let turn = a - this.data[o + 3]; turn -= Math.round(turn / (2 * Math.PI)) * 2 * Math.PI; this.data[o + 3] += turn * k; this.data[o + 4] = s; this.data[o + 5] = d; this.spin = (this.spin + dt * 41) % (2 * Math.PI); this.data[o + 8] = this.spin; const h = this.noises.helicopter ??= [0, 0, 0]; for (let k = 0; k < 3; k++) h[k] = this.data[o + k];
  }
  private pipe(k: Kind, v: WorldView) { const key = this.key(k, v); let p = this.pipes.get(key); if (!p) this.pipes.set(key, p = this.R.gpu.device.createRenderPipeline(this.descriptor(k, v))); return p; }

  /** Runs many times per picture: makes no objects. */
  cull(_: GPUCommandEncoder, v: WorldView) {
    if (!this.ready) return; const P = this.all; let L = this.lists.get(v); if (!L) this.lists.set(v, L = { n: 0, id: new Uint16Array(P.length), fine: new Uint8Array(P.length) }); L.n = 0; const f = v.data.f, at = v.data.pos, main = v.target === 'main', scale = f[91] || 1, far = Math.min(v.far, this.options.far, main ? 1e9 : 60); let tris = 0;
    for (let j = 0; j < P.length; j++) {
      const o = j * ROW, x = this.data[o] - at[0], y = this.data[o + 1] - at[1], z = this.data[o + 2] + .9 - at[2], r = Math.sqrt(x * x + y * y + z * z); if (r > far) continue; let out = false; for (let q = 92; q < 112; q += 4) if (x * f[q] + y * f[q + 1] + z * f[q + 2] + f[q + 3] < (P[j].variant >= FIRST_THING ? -6 : -1.2)) { out = true; break; } if (out) continue;
      const fine = main && r * scale < this.options.fine ? 0 : 1; L.id[L.n] = j; L.fine[L.n++] = fine; tris += this.ranges[P[j].variant][fine].count / 3;
    }
    if (!this.figures) this.folk.cull(v, L.id, L.n, this.plan.people.length);
    if (main) { this.triangles = tris; this.shown = L.n; }
  }
  /** Dark spots on the ground where people and things keep the sky away. */
  late(pass: GPURenderPassEncoder, v: WorldView) {
    const L = this.lists.get(v); if (!this.ready || !L?.n || v.target !== 'main') return; pass.setBindGroup(1, v.around); pass.setBindGroup(2, this.group); pass.setPipeline(this.pipe('spot', v)); for (let j = 0; j < L.n; j++) if (this.all[L.id[j]].variant !== HELI && !this.falls.has(L.id[j]) && !this.lying.has(L.id[j])) pass.draw(6, 1, 0, L.id[j]);
  }
  draw(pass: GPURenderPassEncoder, v: WorldView) {
    const L = this.lists.get(v); if (!this.ready || !L) return; pass.setBindGroup(1, v.around); pass.setBindGroup(2, this.group); if (this.rope && v.target !== 'cube') { pass.setPipeline(this.pipe('rope', v)); pass.setVertexBuffer(0, this.rope); pass.draw(this.ropes); } if (!L.n) return; const real = !this.figures; if (real) { this.folk.draw(pass, v); pass.setBindGroup(2, this.group); }
    pass.setPipeline(this.pipe('people', v)); pass.setVertexBuffer(0, this.vb); pass.setIndexBuffer(this.ib, 'uint32'); for (let j = 0; j < L.n; j++) { const id = L.id[j]; if (real && id < this.plan.people.length) continue; const g = this.ranges[this.looks[id]][L.fine[j]]; pass.drawIndexed(g.count, 1, g.first, 0, id); }
  }
}
