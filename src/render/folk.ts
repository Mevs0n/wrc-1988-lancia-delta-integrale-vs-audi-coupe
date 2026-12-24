/** Draws people with real clothes, faces and movements (src/world/folk.ts says who and how; shader: wgsl/folk.wgsl). People (people.ts) decides where they stand and what they do. Each kind of body, head and hat is one instanced draw per level of detail. */
import type { Loader } from '../core/loader';
import { Doll, type Hitting } from '../world/ragdoll';
import { bufferOf, shader } from '../core/gpu';
import { depthState, entry, layoutOf } from './layouts';
import type { WorldView } from './parts';
import type { Renderer } from './renderer';
import { SHARED_GROUND } from './shared';
import { BROLLY, brolly, HAT_SLOT, headSlots, HELD_SLOT, heldShape, looksOf, newMotion, stanceOf, Poser, SLEEVES, SLOTS, type Act, type GeometryMeta, type Look, type Motion } from '../world/folk';
import type { Crowd, Person } from '../world/people';
import code from './wgsl/folk.wgsl?raw';

const STRIDE = 32, ROW = 16, LOD = 3, HELD = ['camera', 'cup', 'cards', ...BROLLY] as const, A = (format: GPUVertexFormat, offset: number, shaderLocation: number): GPUVertexAttribute => ({ format, offset, shaderLocation });
const VERTEX: GPUVertexBufferLayout = { arrayStride: STRIDE, attributes: [A('float32x3', 0, 0), A('snorm8x4', 12, 1), A('unorm16x2', 16, 2), A('uint8x4', 20, 3), A('unorm8x4', 24, 4), A('uint8x4', 28, 5)] };
interface Part { first: number; count: number; base: number }
type Skin = 'folk' | 'hair';
interface List { buf: GPUBuffer; group: GPUBindGroup; ids: Uint32Array; draws: { skin: Skin; part: Part; first: number; n: number }[]; used: number }

export class Folk {
  ready = false; triangles = 0; draws = 0; readonly options = { /** up to here all triangles, then a third, then a tenth, metres */ near: 8, middle: 26, /** nobody is drawn beyond */ far: 260 };
  private module: GPUShaderModule; private layout: GPUBindGroupLayout; private pipes = new Map<string, GPURenderPipeline>(); private vb!: GPUBuffer; private ib!: GPUBuffer; private cloth!: GPUTexture; private folds!: GPUTexture; private sampler: GPUSampler; private meta!: GeometryMeta; private poser!: Poser;
  /** kind (bodies, heads, hats, things) × level */
  private parts: Part[][] = []; private people: Person[] = []; private looks: Look[] = []; private motions: Motion[] = []; private rows = new Float32Array(0); private rowsBuf!: GPUBuffer; private bones = new Float32Array(0); private boneBuf!: GPUBuffer; private lists = new Map<WorldView, List>(); private lod = new Uint8Array(0); private wait = new Float32Array(0); private kinds: number[][] = []; private n = 0;
  constructor(private R: Renderer) { this.layout = layoutOf(R.gpu, 'folk', [entry.sto(0, 1), entry.sto(1, 1), entry.sto(2, 1), entry.tex(3, 'float', '2d-array', 2), entry.tex(4, 'float', '2d-array', 2), { binding: 5, visibility: 2, sampler: {} }]); this.module = shader(R.gpu.device, SHARED_GROUND + '\n' + code, 'folk'); this.sampler = R.gpu.device.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear', maxAnisotropy: 4 }); }

  async load(loader: Loader) {
    const d = this.R.gpu.device, [g, c] = await Promise.all([loader.pack<GeometryMeta>('people/geometry.pack'), loader.pack<{ fps: number; clips: any[] }>('people/clips.pack')]), m = this.meta = g.meta; this.poser = new Poser(m, c.meta, await c.get<Int16Array>('q'), await c.get<Float32Array>('p'));
    const verts: Uint8Array[] = [], index: number[] = [], slots = headSlots(m.bones); let count = 0; const add = (v: Uint8Array, i: ArrayLike<number>): Part => { const p = { first: index.length, count: i.length, base: count }; verts.push(v); count += v.length / STRIDE; for (let k = 0; k < i.length; k++) index.push(i[k]); return p; };
    // hair lies behind the pictures of cloth and faces in the same array; it has no folds
    const kind = async (key: string, move?: (b: number) => number) => { const out: Part[] = []; for (let l = 0; l < LOD; l++) { const v = await g.bytes(`${key}${l}_v`); for (let o = 0; o < v.length; o += STRIDE) { if (move) for (let k = 20; k < 24; k++) v[o + k] = move(v[o + k]); v[o + 31] = v[o + 29] ? 0 : v[o + 28]; if (v[o + 29]) v[o + 28] += m.colour.length; } out.push(add(v, await g.get(`${key}${l}_i`))); } this.parts.push(out); };
    for (const b of m.bodies) await kind('body_' + b.name); for (const h of m.heads) await kind('head_' + h.name, b => slots[b]); for (const h of m.hats) await kind('hat_' + h.name, () => HAT_SLOT);
    for (const t of HELD) { const s = heldShape(t), v = new Uint8Array(s.v.length * STRIDE), D = new DataView(v.buffer); s.v.forEach((q, k) => { const o = k * STRIDE; for (let j = 0; j < 3; j++) { D.setFloat32(o + j * 4, q[j], true); D.setInt8(o + 12 + j, Math.round(q[3 + j] * 127)); } D.setUint16(o + 16, q[6] >> 8, true); D.setUint16(o + 18, (q[6] & 255) << 8, true); D.setUint8(o + 20, HELD_SLOT); D.setUint8(o + 24, 255); D.setUint8(o + 29, 2); }); const p = add(v, s.i); this.parts.push([p, p, { ...p, count: t === 'cards' || brolly(t) ? p.count : 0 }]); }
    for (const b of m.bodies) await kind('scarf_' + b.name);
    const all = new Uint8Array(count * STRIDE); let at = 0; for (const v of verts) { all.set(v, at); at += v.length; } this.vb = bufferOf(d, all, GPUBufferUsage.VERTEX, 'folk vertices'); this.ib = bufferOf(d, new Uint32Array(index), GPUBufferUsage.INDEX, 'folk indices');
    const files = (names: string[]) => Promise.all(names.map(n => loader.bytes(`people/${n}.avif`))), [a, b] = await Promise.all([files([...m.colour, ...m.hair]), files(m.colour.map(n => n + '_n'))]); this.cloth = await this.R.textures.array(a, { kind: 'color', label: 'folk colour' }); this.folds = await this.R.textures.array(b, { kind: 'normal', label: 'folk folds' });
    await Promise.all((['folk', 'hair'] as Skin[]).map(async k => this.pipes.set(this.key(k, this.R.main), await d.createRenderPipelineAsync(this.descriptor(k, this.R.main))))); this.ready = true; if (this.people.length || this.n) this.set(this.people, this.dress, this.skin);
  }
  private dress: Crowd['dress'] = 'cold'; private skin?: Crowd['skin']; private wet = false;
  /** It rains: some have brought umbrellas. */
  rain(on: boolean) { if (on === this.wet || this.motions?.some(m => m.fall)) return; this.wet = on; this.set(this.people, this.dress, this.skin); }
  set(people: Person[], dress: Crowd['dress'], skin?: Crowd['skin']) {
    this.people = people; this.dress = dress; this.skin = skin; this.n = people.length; if (!this.ready) return; const d = this.R.gpu.device, n = people.length, m = this.meta, H = m.bodies.length, T = H + m.heads.length, X = T + m.hats.length; this.looks = looksOf(people, m, dress, skin, this.wet); this.motions = people.map((_, k) => { const seed = (k * .618034 + .37) % 1, q = newMotion(seed); q.stance = stanceOf(seed, this.looks[k].held); return q; }); this.kinds = this.looks.map(l => [l.body, H + l.head, ...(l.hat >= 0 ? [T + l.hat] : []), ...(l.held ? [X + HELD.indexOf(l.held)] : []), ...(l.scarf ? [X + HELD.length + l.body] : [])]);
    this.rows = new Float32Array(Math.max(1, n) * ROW); this.bones = new Float32Array(Math.max(1, n) * SLOTS * 12); this.lod = new Uint8Array(n); this.wait = new Float32Array(n).fill(1); const U = new Uint32Array(this.rows.buffer), dye = (c: number) => c < 0 ? 0 : (1 << 24 | c); this.looks.forEach((l, k) => { const b = m.bodies[l.body].bright ?? [.1, .1, .2]; U.set([k * SLOTS, dye(l.top), dye(l.low), dye(l.hatColour)], k * ROW + 8); this.rows.set([b[0], b[1], b[2], l.hat >= 0 ? 1 : 0], k * ROW + 12); U[k * ROW + 15] = dye(l.gloves) | (l.hat >= 0 ? 1 << 25 : 0) | (l.hat >= 0 && m.hats[l.hat].name !== 'beanie' ? 1 << 29 : 0) | (l.dark ? 1 << 26 : 0) | (['m12', 'm04'].includes(m.heads[l.head].name) ? 1 << 30 : 0) | (SLEEVES.includes(m.bodies[l.body].name) ? 1 << 27 : 0) | (['waxed', 'quilt'].includes(m.bodies[l.body].name) ? 1 << 28 : 0) | (l.police ? 1 << 31 : 0); });
    this.rowsBuf?.destroy(); this.boneBuf?.destroy(); this.rowsBuf = bufferOf(d, this.rows, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST, 'folk'); this.boneBuf = bufferOf(d, this.bones, GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST, 'folk bones'); for (const l of this.lists.values()) l.buf.destroy(); this.lists.clear();
  }
  /** The car hits person k. o = its row in the data of People; car: ground below it as z. */
  fall(k: number, data: Float32Array, o: number, car: Hitting) {
    const m = this.motions[k]; if (!this.ready || !m || m.fall) return; if (m.a < 0) this.poser.step(m, 'idle', 0, 0, this.looks[k].woman, this.looks[k].held); const from = this.poser.pose(m, this.looks[k], data[o + 8]), size = Math.max(.93, data[o + 7]), s = Math.sin(data[o + 3]), c = Math.cos(data[o + 3]), at = new Float64Array(from.at.length);
    for (let i = 0; i < at.length; i += 3) { const x = -from.at[i] * size, y = -from.at[i + 1] * size; at[i] = data[o] + x * c + y * s; at[i + 1] = data[o + 1] + y * c - x * s; at[i + 2] = data[o + 2] + from.at[i + 2] * size; } m.fall = { from, at: Float64Array.from(from.at), doll: new Doll(at, car, m.seed) };
  }
  /** Whoever fell flies, slides or lies: his place in the data of People follows the hips. false = he stands. */
  falling(k: number, data: Float32Array, o: number, dt: number, ground: (x: number, y: number) => number, car: Hitting | null): boolean {
    const f = this.motions[k]?.fall; if (!f) return false; const D = f.doll; if (dt > 0) D.step(dt, ground, car); const p = D.at, size = Math.max(.93, data[o + 7]), s = Math.sin(data[o + 3]), c = Math.cos(data[o + 3]); data[o] = p[0]; data[o + 1] = p[1]; data[o + 2] = Math.min(ground(p[0], p[1]), p[2] - .05);
    for (let i = 0; i < p.length; i += 3) { const x = p[i] - data[o], y = p[i + 1] - data[o + 1]; f.at[i] = -(x * c - y * s) / size; f.at[i + 1] = -(x * s + y * c) / size; f.at[i + 2] = (p[i + 2] - data[o + 2]) / size; }
    // whoever lies still breathes; two in three move an arm or try to lift the head
    if (D.asleep) { const seed = this.motions[k].seed, t = f.lies = (f.lies ?? 0) + dt, soft = Math.min(1, t), a = f.at; a[5] += .017 * soft * Math.sin(t * 2.3 + seed * 9); if (seed * 37 % 1 < .85) { const u = soft * Math.max(0, Math.sin(t * .8 + seed * 20 - 1)) ** 2, h = seed * 53 % 1 < .5 ? 4 : 7; a[h * 3 + 2] += .07 * u; a[h * 3 + 5] += .14 * u; a[8] += .045 * u; const g = seed * 71 % 1 < .5 ? 10 : 13, w = soft * Math.max(0, Math.sin(t * .6 + seed * 31)) ** 2; a[g * 3 + 2] += .09 * w; } }
    return true;
  }
  /** Person k kneels at person who, or nobody (−1): one hand goes to the chest, the other to the arm or the hip; now and then he shifts them. */
  tend(k: number, who: number, data: Float32Array, o: number, dt: number) {
    const m = this.motions[k], D = this.motions[who]?.fall?.doll; if (!m) return; if (!D) { m.touch = undefined; return; } const T = m.touch ??= { at: [[0, 0, 0], [0, 0, 0]], w: 0, t: 0 }, p = D.at, size = Math.max(.93, data[o + 7]), s = Math.sin(data[o + 3]), c = Math.cos(data[o + 3]); T.t += dt; T.w = Math.min(1, T.w + (T.t > .7 ? dt / .8 : 0));
    const put = (u: number[], x: number, y: number, z: number) => { x -= data[o]; y -= data[o + 1]; u[0] = -(x * c - y * s) / size; u[1] = -(x * s + y * c) / size; u[2] = (z - data[o + 2]) / size; }, a = T.at[0], b = T.at[1], h = m.seed * 53 % 1, go = Math.sin(T.t * 1.1 + m.seed * 9), f = .5 + .5 * Math.tanh(go * 3);
    // chest, and between hips and the nearer shoulder
    const one = [p[3], p[4], p[5] + .13], near = Math.hypot(p[9] - data[o], p[10] - data[o + 1]) < Math.hypot(p[18] - data[o], p[19] - data[o + 1]) ? 9 : 18, g = .35 + .45 * f, two = h < .5 ? [p[0] + (p[3] - p[0]) * g * .6, p[1] + (p[4] - p[1]) * g * .6, Math.max(p[2], p[5]) + .13] : [p[near], p[near + 1], p[near + 2] + .09 + .03 * f]; put(a, one[0], one[1], one[2]); put(b, two[0], two[1], two[2]); if (a[0] < b[0]) { T.at[0] = b; T.at[1] = a; }
  }
  /** Has he nothing in his hands? */
  empty(k: number) { return !this.looks[k]?.held; }
  /** Where the hips of a fallen person are and how fast they go. */
  hips(k: number) { const D = this.motions[k]?.fall?.doll; return D ? { x: D.at[0], y: D.at[1], z: D.at[2], ...D.flight } : null; }
  /** Bodies push each other away. */
  crowd(who: Iterable<number>) { const D = [...who].flatMap(k => this.motions[k]?.fall ? [this.motions[k].fall!.doll] : []); for (let i = 0; i < D.length; i++) for (let j = 0; j < i; j++) D[i].apart(D[j]); }
  /** Everybody stands again. */
  stand() { for (const m of this.motions) m.fall = undefined; }
  /** Before every picture. at(k) = row of the person in the data of People: place, turn, s, d, height, size; head = turn of the head. */
  prepare(data: Float32Array, row: number, eye: ArrayLike<number>, dt: number, act: (k: number) => Act, pace: (k: number) => number) {
    if (!this.ready || !this.n) return; const q = this.R.gpu.queue, B = SLOTS * 12; let from = -1; const flush = (to: number) => { if (from >= 0) q.writeBuffer(this.boneBuf, from * B * 4, this.bones, from * B, (to - from) * B); from = -1; };
    for (let k = 0; k < this.n; k++) {
      const o = k * row, r = k * ROW, x = data[o] - eye[12], y = data[o + 1] - eye[13], z = data[o + 2] + 1 - eye[14], l = Math.sqrt(x * x + y * y + z * z), size = Math.max(.93, data[o + 7]); for (let j = 0; j < 7; j++) this.rows[r + j] = data[o + j]; this.rows[r + 7] = size; this.lod[k] = l < this.options.near ? 0 : l < this.options.middle ? 1 : 2;
      // whoever is far away or behind the camera moves in larger steps
      const behind = -(x * eye[8] + y * eye[9] + z * eye[10]) < -2, step = this.motions[k].fall ? 0 : l > this.options.far ? 1e9 : behind ? .25 : l > 90 ? .12 : l > 45 ? .05 : 0; this.wait[k] += dt; if (this.wait[k] < step && this.motions[k].a >= 0) { flush(k); continue; }
      const m = this.motions[k], L = this.looks[k], w = Math.min(this.wait[k], .5); this.wait[k] = 0; this.poser.step(m, act(k), m.a < 0 ? 0 : w, pace(k), L.woman, L.held); this.poser.write(m, L, data[o + 8], this.bones, k * B); if (from < 0) from = k;
    }
    flush(this.n); q.writeBuffer(this.rowsBuf, 0, this.rows);
  }
  private key(k: Skin, v: WorldView) { return `${k} ${v.format} ${v.frontFace} ${v.target === 'main'}`; }
  private descriptor(k: Skin, v: WorldView): GPURenderPipelineDescriptor {
    const module = this.module, d = this.R.gpu.device, fs = v.format ? `${k}_${v.target === 'main' ? 'fs' : 'far'}` : k === 'hair' ? 'hair_cut' : ''; return { label: `${k} ${v.name}`, layout: d.createPipelineLayout({ bindGroupLayouts: [this.R.frameLayout, this.R.aroundLayout, this.layout] }), vertex: { module, entryPoint: 'folk_vs', buffers: [VERTEX] }, primitive: { topology: 'triangle-list', cullMode: k === 'hair' ? 'none' : 'back', frontFace: v.frontFace }, depthStencil: depthState(), ...(fs ? { fragment: { module, entryPoint: fs, targets: v.format ? [{ format: v.format }] : [] } } : {}) };
  }
  private pipe(k: Skin, v: WorldView) { const key = this.key(k, v); let p = this.pipes.get(key); if (!p) this.pipes.set(key, p = this.R.gpu.device.createRenderPipeline(this.descriptor(k, v))); return p; }
  /** ids of the visible people (list of People). */
  cull(v: WorldView, ids: ArrayLike<number>, n: number, people: number) {
    if (!this.ready || !this.n) return; const d = this.R.gpu.device; let L = this.lists.get(v); if (!L) { const buf = d.createBuffer({ size: this.n * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST, label: 'folk shown' }); this.lists.set(v, L = { buf, ids: new Uint32Array(this.n * 4), draws: [], used: 0, group: d.createBindGroup({ layout: this.layout, label: 'folk', entries: [{ binding: 0, resource: { buffer: this.rowsBuf } }, { binding: 1, resource: { buffer: this.boneBuf } }, { binding: 2, resource: { buffer: buf } }, { binding: 3, resource: this.cloth.createView({ dimension: '2d-array' }) }, { binding: 4, resource: this.folds.createView({ dimension: '2d-array' }) }, { binding: 5, resource: this.sampler }] }) }); }
    const near = v.target === 'main' || v.target === 'shadow', bins = this.bins ??= new Map<number, number[]>(); for (const b of bins.values()) b.length = 0; for (let j = 0; j < n; j++) { const id = ids[j]; if (id >= people) continue; const lod = near ? this.lod[id] : 2; for (const k of this.kinds[id]) { const key = k * LOD + lod; let b = bins.get(key); if (!b) bins.set(key, b = []); b.push(id); } }
    L.draws.length = 0; let at = 0, tris = 0; const H = this.meta.bodies.length, T = H + this.meta.heads.length; for (const [key, b] of bins) { const part = this.parts[Math.floor(key / LOD)][key % LOD], kind = Math.floor(key / LOD); if (!b.length || !part.count) continue; L.draws.push({ skin: kind >= H && kind < T ? 'hair' : 'folk', part, first: at, n: b.length }); for (const id of b) L.ids[at++] = id; tris += part.count / 3 * b.length; }
    L.used = at; if (at) d.queue.writeBuffer(L.buf, 0, L.ids, 0, at); if (v.target === 'main') { this.triangles = tris; this.draws = L.draws.length; }
  }
  private bins?: Map<number, number[]>;
  draw(pass: GPURenderPassEncoder, v: WorldView) {
    const L = this.lists.get(v); if (!this.ready || !L?.draws.length) return; pass.setBindGroup(1, v.around); pass.setBindGroup(2, L.group); pass.setVertexBuffer(0, this.vb); pass.setIndexBuffer(this.ib, 'uint32'); for (const k of ['folk', 'hair'] as Skin[]) { let set = false; for (const q of L.draws) if (q.skin === k) { if (!set) { pass.setPipeline(this.pipe(k, v)); set = true; } pass.drawIndexed(q.part.count, q.n, q.part.first, q.part.base, q.first); } }
  }
}
