/** Plants, trees and stones: a few hundred shapes, half a million instances, chosen and drawn by the graphics card. */
import type { Gpu } from '../core/gpu';
import { bufferOf, shader } from '../core/gpu';
import type { Loader } from '../core/loader';
import type { Pack } from '../core/pack';
import { DEPTH, HDR, depthState, entry, layoutOf } from './layouts';
import type { Textures } from '../core/textures';
import { ROAD } from '../world/roads';
import { Track } from '../world/track';
import type { StandIn } from '../world/lands';
import cullCode from './wgsl/scatter_cull.wgsl?raw';
import vegCode from './wgsl/scatter.wgsl?raw';
import shadeCode from './wgsl/scatter_shade.wgsl?raw';

type Mat = 'leaf' | 'card' | 'bark' | 'rock' | 'wood' | 'impostor';
interface PartMeta { mat: Mat; zlo: number; zhi: number; first: number; count: number; tex?: number; tex2?: number }
interface VariantMeta { kind: string; height: number; radius: number; lo: number[]; size: number[]; lods: { tris: number; until: number; parts: PartMeta[] }[]; /** has the shape of this plant and only its own colour (vary) */ of?: string; impostor: number | null; /** metres at which it is two pixels high */ far?: number; /** from here on only the share thin / distance is drawn */ thin?: number; vary?: { tint0: number[]; tint1: number[]; bright: number[] } }
interface VegMeta { variants: Record<string, VariantMeta>; impostors?: any[]; bark?: { name: string; uvTile: number }[] }
interface ScatterMeta { variants: string[]; tilt?: number[]; classes: { name: string; first: number; count: number; cell: number[] }[]; big: string[] }

export interface ViewOptions { name: string; lodMin: number; lodMax: number; maxDist: number; /** smaller things (radius / distance) are left out */ minSize: number; /** finest level for plants without an impostor (4 = the fifth, a handful of triangles) */ small?: number; mask?: boolean; classes?: (name: string) => boolean; formats: GPUTextureFormat[]; frontFace?: GPUFrontFace; depthOnly?: boolean }

interface Bucket { variant: number; /** levels of detail that use it: the coarsest one also stands in for missing ones */ lods: number[]; part: PartMeta; base: number; cap: number }
/** Their crowns have two to three times the leaves of a spruce of the same size: they change to the next level of detail earlier */
const BROAD = /^(birch|small_birch|rowan|shrub|beech|olive|acacia|jungle|tawa|mimosa|alder|koivu|bush|crown)_/;
/** what the time of the year changes: trees and shrubs that lose their leaves, fallen leaves, grass and heather, needles, ferns and berries, moss, trees with grey bark in the colour of one day (dressed() in scatter_shade.wgsl) */
const GROWS = [/^(birch|small_birch|rowan|shrub|sapling)_/, /^(leaf|leaves|fallen)_/, /^(heather|gorse|grass|moss|sprout|spray)_/, /^(spruce|pine|young_spruce)_/, /^(fern|bracken|brake|bramble|blueberry|lingonberry)_/, /^moss_/, /^beech_/, /^(pinea|olive|acacia|jungle)_/, /^$/ /* 9 = bare, for the pictures of the distance */, /^koivu_/, /^bush_/, /^(hay|meadow)_/, /^(lush|crown)_/ /* 13 = green all the year */, /^(tawa|mimosa|ponga|alder)_/ /* 14 = plants of the own roads that keep their colour; a name in no group counts as a rock and turns grey in the distance */];
/** Rallies far from Norway: which trees of veg/trees.pack stand in the places of the spruces and pines (pipeline/photo/trees.py). */
const CONIFER = /^(spruce_edge|spruce_deep|pine|young_spruce)_/, OTHERS = ['a', 'b', 'c', 'd', 'e'], STAND_INS: StandIn[] = ['pinea', 'olive', 'acacia', 'jungle'], NORTHERN = /^(birch|rowan)_/, BUSH = /^(small_birch|shrub)_/, FELLED = /^(stump|log)_/;
/** trees with a trunk one can see, how much more than a spruce they lean, and the step of their tilt: bits 16-23 of these hold the root of the angle, so that half a degree and eight degrees both fit */
const TRUNKS = /^(spruce_edge|spruce_deep|pine|birch|rowan|beech|pinea|olive|acacia|jungle)_/, FREE = /^(birch|rowan|beech)_/, LEAN = .003;
/** gives way to feet */
const SOFT = /^(brake|bracken|gorse|bramble|heather|sapling|small_birch|shrub|sprout|grass_tall|fern|hay|bush)_/;
const RANGE = 256, STRIDE = 36, VARY = { tint0: [1.11, 1.01, .94], tint1: [.89, .99, 1.06], bright: [.82, 1.18] };

export class ScatterView {
  args!: GPUBuffer; list!: GPUBuffer; draw!: GPUBindGroup; cull: GPUBindGroup | null = null; maskTexture: GPUTexture | null = null; bundle: GPURenderBundle | null = null; ranges!: GPUBuffer; readonly rangeData = new ArrayBuffer(RANGE * 256); count = 0;
  constructor(readonly o: ViewOptions) {}
}

export class Scatter {
  private vb!: GPUBuffer; private ib!: GPUBuffer; private inst!: GPUBuffer; private sd!: GPUBuffer; private variantBuf!: GPUBuffer; private partBuf!: GPUBuffer; private buckets: Bucket[] = []; private listSize = 0; private argsInit!: Uint32Array; private zero!: GPUBuffer;
  private cullLayout: GPUBindGroupLayout; private drawLayout: GPUBindGroupLayout; private matLayout: GPUBindGroupLayout; private cullPipe!: GPUComputePipeline; private finishPipe!: GPUComputePipeline; private material!: GPUBindGroup; private white: GPUTexture;
  private classes: { name: string; maxDist: number; cells: { first: number; count: number; x: number; y: number; r: number }[] }[] = []; readonly views: ScatterView[] = []; instances = 0; private pipes = new Map<string, GPURenderPipeline>();
  maxDist: Record<string, number> = {}; /** shapes in the order of the variants, for the tools */ names: string[] = [];

  constructor(private gpu: Gpu, private frameLayout: GPUBindGroupLayout, private shared: string) {
    const { sto, rw, uni, tex } = entry; const C = 4;
    this.cullLayout = layoutOf(gpu, 'scatter cull', [sto(0, C), sto(1, C), sto(2, C), rw(3), rw(4), uni(5, true, C), tex(6, 'float', '2d', C)]);
    this.drawLayout = layoutOf(gpu, 'scatter draw', [sto(0), sto(1), sto(2), sto(3)]);
    this.matLayout = layoutOf(gpu, 'scatter material', [tex(0, 'float', '2d-array', 2), tex(1, 'float', '2d-array', 2), tex(2, 'float', '2d-array', 2), tex(3, 'float', '2d-array', 2), tex(4, 'float', '2d-array', 2), sto(5), tex(6, 'float', '2d', 2), tex(7, 'float', '2d', 2)]);
    this.white = gpu.device.createTexture({ size: [1, 1], format: 'r8unorm', usage: 6 }); gpu.queue.writeTexture({ texture: this.white }, new Uint8Array([255, 0, 0, 0]), { bytesPerRow: 256 }, [1, 1]);
  }

  async load(loader: Loader, textures: Textures) {
    const d = this.gpu.device, [veg, sc] = await Promise.all([loader.pack<VegMeta>('veg/veg.pack').catch(() => { console.warn('no plants yet'); return null; }), loader.pack<ScatterMeta>('stage/scatter.pack')]); const V = GPUBufferUsage;
    const first = await loader.pack<VegMeta>('stage/litter.pack').catch(() => null), shapes: Record<string, VariantMeta> = { ...veg?.meta.variants };
    let [vb, ib, inst, sd] = await Promise.all([veg?.bytes('vb') ?? new Uint8Array(0), veg?.bytes('ib') ?? new Uint8Array(0), sc.bytes('inst'), sc.has('sd') ? sc.bytes('sd') : Promise.resolve(new Uint8Array(sc.shape('inst')[0] * 4))]);
    const trees = ROAD.folder && !ROAD.trees ? null : await loader.pack<VegMeta>('veg/trees.pack').catch(() => null), south = ROAD.folder ? null : trees;          // on a road of its own the trees stand in scatter.pack already, and its litter.pack has shapes that borrow from them
    for (const litter of ROAD.folder ? [trees, first] : [first, trees]) if (litter) {                             // leaves, stones and twigs on the road: a second file of the same kind behind the first
      const [vb2, ib2] = await Promise.all([litter.bytes('vb'), litter.bytes('ib')]), nv = vb.byteLength / 20, ni = ib.byteLength / 4, V2 = new Uint8Array(vb.byteLength + vb2.byteLength), I2 = new Uint32Array(ni + ib2.byteLength / 4); V2.set(vb); V2.set(vb2, vb.byteLength); I2.set(new Uint32Array(ib.buffer, ib.byteOffset, ni)); new Uint32Array(ib2.buffer, ib2.byteOffset, ib2.byteLength / 4).forEach((x, i) => { I2[ni + i] = x + nv; });
      vb = V2; ib = new Uint8Array(I2.buffer); for (const [k, m] of Object.entries(litter.meta.variants)) shapes[k] = m.of ? { ...shapes[m.of], vary: m.vary } : { ...m, impostor: m.impostor == null ? null : m.impostor + (veg?.meta.impostors?.length ?? 0), lods: m.lods.map(l => ({ ...l, parts: l.parts.map(p => ({ ...p, first: p.first + ni })) })) };
    }
    const n = this.instances = sc.shape('inst')[0], word = new Uint32Array(inst.buffer, inst.byteOffset, n * 4), pos = new Float32Array(inst.buffer, inst.byteOffset, n * 4);
    // the slowest changing thing first: which shapes exist
    const own = sc.meta.variants.length, names = this.names = [...sc.meta.variants, ...(south ? STAND_INS.flatMap(k => OTHERS.map(o => `${k}_${o}`)) : [])], vf = new Float32Array(names.length * STRIDE), vu = new Uint32Array(vf.buffer), metas = names.map(k => shapes[k] ?? null), cls = new Int32Array(names.length).fill(0);
    sc.meta.classes.forEach((c, ci) => { for (let i = c.first; i < c.first + c.count; i++) cls[word[i * 4 + 3] >>> 24] = ci; });
    const steps = names.map((k, v) => TRUNKS.test(k) ? -LEAN : sc.meta.tilt?.[v] ?? .04); this.lean(names, word, pos, new Int16Array(sd.buffer, sd.byteOffset, sd.byteLength >> 1));
    // the largest number of instances of a shape that can be near the camera at the same time
    const near = names.map(() => 0), RAD = ROAD.reach ? Math.ceil(ROAD.reach / 8) : 27; for (const c of sc.meta.classes) { const cells = c.cell.length - 1, per = names.map(() => new Uint32Array(cells)); for (let k = 0; k < cells; k++) for (let i = c.cell[k]; i < c.cell[k + 1]; i++) per[word[i * 4 + 3] >>> 24][k]++; per.forEach((p, v) => { let m = 0; for (let k = 0; k < cells; k++) { let s = 0; for (let q = Math.max(0, k - RAD); q <= Math.min(cells - 1, k + RAD); q++) s += p[q]; m = Math.max(m, s); } near[v] = Math.max(near[v], m); }); }
    { let room = 0, c = 0; names.forEach((k, v) => { if (v < own && (CONIFER.test(k) || NORTHERN.test(k) || BUSH.test(k))) { room += near[v]; if (CONIFER.test(k)) c = cls[v]; } }); for (let v = own; v < names.length; v++) { near[v] = Math.ceil(room * .45); cls[v] = c; } this.own = own; }
    let base = 0, missing = 0; names.forEach((name, v) => {
      const m = metas[v], o = v * STRIDE; if (!m) { missing++; vf[o + 21] = 0; return; } const soon = m.impostor != null && BROAD.test(name) ? .75 : 1, u = m.lods.map(l => l.until * soon), last = m.lods.length - 1, tree = m.impostor != null, far = this.maxDist[sc.meta.classes[cls[v]].name] ?? m.far ?? u[last] ?? 100, tone = m.vary ?? VARY;
      vf.set([...m.lo, m.radius, ...m.size, m.height, last > 0 ? u[0] : 1e9, last > 1 ? u[1] : 1e9, tree || last > 2 ? u[2] : 1e9, !tree && last > 3 ? u[3] : 1e9], o); vf.set([cls[v], tree ? Math.max(far, 1e3) : far, m.impostor ?? -1, steps[v], ...tone.tint0, m.thin ?? 0, ...tone.tint1, GROWS.findIndex(q => q.test(name)) + 1, ...tone.bright, 0, 0], o + 20);
      for (let l = 0; l < 4; l++) {
        if (l < 3 && l > last) { vu[o + 12 + l] = vu[o + 12 + last]; vu[o + 16 + l] = vu[o + 16 + last]; for (let k = 0; k < vu[o + 16 + last]; k++) this.buckets[vu[o + 12 + last] + k].lods.push(l); continue; }
        const parts = l < 3 ? m.lods[l].parts : tree ? [{ mat: 'impostor' as Mat, zlo: 0, zhi: m.height, first: 0, count: 6 }] : m.lods[3]?.parts ?? []; vu[o + 12 + l] = this.buckets.length; vu[o + 16 + l] = parts.length;
        for (const part of parts) { const cap = near[v] + 8; this.buckets.push({ variant: v, lods: [l], part, base, cap }); base += cap; }
      }
      if (!tree && last > 3) { vu[o + 34] = this.buckets.length; vu[o + 35] = m.lods[4].parts.length; for (const part of m.lods[4].parts) { const cap = near[v] + 8; this.buckets.push({ variant: v, lods: [4], part, base, cap }); base += cap; } }    // far away a handful of triangles is enough
    });
    if (missing) console.warn(missing, 'plants without a shape'); this.listSize = base; const B = this.buckets.length, pf = new Float32Array(B * 4), pu = new Uint32Array(pf.buffer), a = this.argsInit = new Uint32Array(B * 5); this.buckets.forEach((b, i) => { pf[i * 4] = b.part.zlo; pf[i * 4 + 1] = b.part.zhi; pu[i * 4 + 2] = b.base; pu[i * 4 + 3] = b.cap; a.set(b.part.mat === 'impostor' ? [6, 0, 0, b.base, b.base] : [b.part.count, 0, b.part.first, 0, b.base], i * 5); });
    // the vertices of bark and stone carry the number of their texture where leaves have their translucency
    const iu = new Uint32Array(ib.buffer, ib.byteOffset, ib.byteLength / 4); for (const m of Object.values(shapes)) for (const l of m.lods) for (const p of l.parts) if (p.mat !== 'leaf' && p.mat !== 'card' && p.tex2 === undefined) for (let i = p.first; i < p.first + p.count; i++) vb[iu[i] * 20 + 11] = p.tex ?? 255;
    this.places = this.now = pos.slice(); this.across = new Int16Array(sd.buffer, sd.byteOffset, sd.byteLength >> 1).slice(); this.tall = Float32Array.from(names, (_, v) => metas[v]?.height ?? 0); this.soft = Uint8Array.from(names, k => SOFT.test(k) ? 1 : 0); this.low = Uint8Array.from(metas, (m, v) => m && m.height < 1.3 && !this.soft[v] ? 1 : 0); this.pressed.clear();
    this.vb = bufferOf(d, vb, V.VERTEX, 'veg vertices'); this.ib = bufferOf(d, ib, V.INDEX, 'veg indices'); this.inst = bufferOf(d, inst, V.STORAGE, 'instances'); this.sd = bufferOf(d, sd, V.STORAGE, 'instance s, d'); this.variantBuf = bufferOf(d, vf, V.STORAGE); this.partBuf = bufferOf(d, pf, V.STORAGE); this.zero = bufferOf(d, a, V.COPY_SRC);
    if (this.wood) { const k = this.wood; this.wood = null; this.trees(k); } if (this.feet.length) this.trample(this.feet); if (this.stood.length) this.tread(this.stood);
    // cells of 10 m with a circle around them
    this.classes = sc.meta.classes.map(c => { let md = 0; names.forEach((_, v) => { if (metas[v] && near[v] && sc.meta.classes[cls[v]] === c) md = Math.max(md, vf[v * STRIDE + 21]); }); return { name: c.name, maxDist: md, cells: c.cell.slice(0, -1).map((first, k) => {
      const end = c.cell[k + 1]; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = first; i < end; i++) { const x = pos[i * 4], y = pos[i * 4 + 1]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } return { first, count: end - first, x: (x0 + x1) / 2, y: (y0 + y1) / 2, r: end > first ? Math.hypot(x1 - x0, y1 - y0) / 2 + 3 : 0 };
    }) }; });
    await this.materials(loader, textures, veg?.meta, trees?.meta);
    const cm = shader(d, this.shared + cullCode, 'scatter cull'), pl = d.createPipelineLayout({ bindGroupLayouts: [this.frameLayout, this.cullLayout] }); this.cullPipe = d.createComputePipeline({ layout: pl, compute: { module: cm, entryPoint: 'cull' } }); this.finishPipe = d.createComputePipeline({ layout: pl, compute: { module: cm, entryPoint: 'finish' } });
    for (const v of this.views) this.setup(v);
  }

  /** No trunk stands quite upright. Measured in a photograph of a planted wood in Ireland (36 trunks): six of seven within 1.5 degrees, half of them within half a degree, the seventh leans by four to six. Beside the road they reach for the light, on a slope they hang a little downhill, broad-leaved trees lean more than spruces. The foot stays where it is, so what a car can hit is still there. */
  private lean(names: string[], word: Uint32Array, pos: Float32Array, sd: Int16Array) {
    const T = Track.last, kinds = names.map(k => !TRUNKS.test(k) ? 0 : FREE.test(k) ? 1.7 : 1), RAD = Math.PI / 180, q = { x: 0, y: 0, z: 0 };
    for (let i = 0; i < word.length; i += 4) {
      const w = word[i + 3], more = kinds[w >>> 24]; if (!more) continue; let h = Math.imul(i + 77, 0x9e3779b1) >>> 0; const rnd = () => { h = Math.imul(h ^ h >>> 15, 0x85ebca6b) >>> 0; h = (h ^ h >>> 13) >>> 0; return h / 4294967296; };
      const s = sd[i >> 1] / 20, d = sd[(i >> 1) + 1] / 200, a = Math.abs(d), edge = Math.max(0, 1 - Math.max(0, a - 6) / 8), much = rnd() < (more > 1 ? .25 : .17), size = more * RAD * (much ? 3.8 + 3.0 * rnd() : .95 * Math.sqrt(-Math.log(1 - rnd() * .95))), way = 2 * Math.PI * rnd();
      let x = Math.cos(way) * size, y = Math.sin(way) * size;
      if (T && a < 24) { T.toWorld(s, 0, q); const ux = q.x - pos[i], uy = q.y - pos[i + 1], l = Math.hypot(ux, uy); if (l > 1 && l < a + 4) { const down = (T.height(s, d) - T.height(s, d - Math.sign(d) * 1.5)) / 1.5, to = more * RAD * (edge * (.7 + (much ? 1.6 : 0)) + Math.max(-1, Math.min(1, down)) * 1.8); x += ux / l * to; y += uy / l * to; } }
      const yaw = (w & 255) * (Math.PI / 128), c = Math.cos(yaw), n = Math.sin(yaw), bits = (t: number) => 8 + Math.max(-7, Math.min(7, Math.sign(t) * Math.round(Math.sqrt(Math.abs(t) / LEAN))));    // the tilt comes before the turn
      word[i + 3] = (w & 0xff00ffff | bits(n * x - c * y) << 16 | bits(c * x + n * y) << 20) >>> 0;
    }
  }

  /** Where people stand and walk the bracken and the bushes are trodden down. at: x, y of the places, r: metres around each of them. Calling it again brings back what the last call took away. */
  trample(at: number[][], r = 1.05) {
    this.feet = at; const P = this.now, d = this.gpu.device; if (!P) return; const word = new Uint32Array(P.buffer), cell = (x: number, y: number) => Math.floor(x / 2) * 65536 + Math.floor(y / 2), near = new Map<number, number[][]>(), gone = new Set<number>();
    for (const q of at) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const k = cell(q[0] + 2 * i, q[1] + 2 * j), l = near.get(k); if (l) l.push(q); else near.set(k, [q]); }
    if (at.length) for (let i = 0; i < P.length; i += 4) { const wide = this.hedge.has(i); if (!wide && !this.soft[word[i + 3] >>> 24]) continue; const q2 = wide ? 9 : r * r; const l = near.get(cell(P[i], P[i + 1])); if (l?.some(q => (q[0] - P[i]) ** 2 + (q[1] - P[i + 1]) ** 2 < q2)) gone.add(i); }
    for (const i of this.trodden) if (!gone.has(i)) d.queue.writeBuffer(this.inst, i * 4 + 8, P, i + 2, 1);
    const deep = new Float32Array(1); for (const i of gone) if (!this.trodden.has(i)) { deep[0] = P[i + 2] - 900; d.queue.writeBuffer(this.inst, i * 4 + 8, deep); } this.trodden = gone;          // under the ground, the lists stay as they are
  }
  /** Grass and other low plants are pressed down where somebody stands. feet: x, y of everybody. */
  tread(feet: number[][], R = .55) {
    this.stood = feet; const P = this.places, d = this.gpu.device; if (!P) return; const word = new Uint32Array(P.buffer), cell = (x: number, y: number) => Math.floor(x / R) * 65536 + Math.floor(y / R), near = new Map<number, number[][]>(), old = this.pressed, now = this.pressed = new Map<number, number>();
    for (const q of feet) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const k = cell(q[0] + R * i, q[1] + R * j), l = near.get(k); if (l) l.push(q); else near.set(k, [q]); }
    if (feet.length) for (let i = 0; i < P.length; i += 4) {
      const w = word[i + 3], l = this.low[w >>> 24] ? near.get(cell(P[i], P[i + 1])) : undefined; if (!l) continue; const r = Math.min(...l.map(q => Math.hypot(q[0] - P[i], q[1] - P[i + 1]))); if (r >= R) continue;
      const t = Math.max(0, (r - .14) / (R - .14)), size = Math.max(1, Math.round((w >>> 8 & 255) * (.30 + .70 * t * t * (3 - 2 * t)))); now.set(i, (w & 0xffff00ff | size << 8) >>> 0);
    }
    const one = new Uint32Array(1), put = (i: number, w: number) => { one[0] = w; d.queue.writeBuffer(this.inst, i * 4 + 12, one); }; for (const i of old.keys()) if (!now.has(i)) put(i, word[i + 3]); for (const [i, w] of now) if (old.get(i) !== w) put(i, w);
  }
  private stood: number[][] = []; private pressed = new Map<number, number>(); private low = new Uint8Array(0);
  /** Trees of another country in the places of the spruces and pines; null = as in Norway. The edge of a rain forest or of the maquis is closed down to the ground: there most of them are young crowns without a trunk (sunk into the ground). */
  trees(kind: StandIn | null) {
    if (kind === this.wood) return; this.wood = kind; const P = this.places; if (!P || this.own === this.names.length) return; this.hedge.clear(); const to = P.slice(), w = new Uint32Array(to.buffer), from = kind ? this.own + STAND_INS.indexOf(kind) * OTHERS.length : -1;
    if (kind) {
      // birches turn into them as well, bushes into young ones; what was felled turns into a stone, because the car can hit it. They are of every age, old ones and young ones in groups.
      const sort = this.names.map((k, v) => v >= this.own ? 0 : CONIFER.test(k) || NORTHERN.test(k) ? 1 : BUSH.test(k) ? 2 : FELLED.test(k) && kind !== 'jungle' ? 3 : 0), stones = this.names.flatMap((k, v) => v < this.own && /^boulder_/.test(k) ? [v] : []), young = this.own + STAND_INS.indexOf(kind === 'pinea' ? 'olive' : kind) * OTHERS.length;
      const closed = kind === 'jungle' || kind === 'pinea', small = kind === 'jungle' ? [.28, .27] : [.65, .50];
      for (let i = 3; i < w.length; i += 4) {
        const k = sort[w[i] >>> 24]; if (!k || (k === 3 && !stones.length)) continue; const h = Math.imul(i, 0x9e3779b1) >>> 16, x = to[i - 3], y = to[i - 2], old = .5 + .3 * Math.sin(x / 19 + 1.7 * Math.sin(y / 31)) + .3 * Math.sin(y / 23 + 1.3 * Math.sin(x / 17)), size = (w[i] >>> 8 & 255) * (k === 1 ? Math.min(Math.max(.45 + .7 * old + .35 * ((h >>> 5 & 255) / 255 - .5), .4), 1.3) : k === 2 ? .34 + .2 * (h & 255) / 255 : .5);
        const d = Math.abs(this.across[(i >> 2) * 2 + 1]) / 200;
        if (closed && k < 3 && d > 4.6 && d < 13 && (h >>> 3 & 255) / 255 < (d < 9.5 ? .8 : .5)) {
          const v = young + h % OTHERS.length, scale = small[0] + small[1] * (h >>> 8) / 255; to[i - 1] -= .45 * scale * this.tall[v]; this.hedge.add(i - 3); w[i] = (w[i] & 0xff00ff | Math.round(scale * 100) << 8 | v << 24) >>> 0; continue;
        }
        w[i] = (w[i] & 0xff00ff | Math.min(Math.max(Math.round(size), 1), 255) << 8 | (k === 3 ? stones[h % stones.length] : (k === 2 ? young : from) + h % OTHERS.length) << 24) >>> 0;
      }
    }
    this.now = to.slice(); for (const i of this.trodden) to[i + 2] -= 900; for (const [i, k] of this.pressed) w[i + 3] = k; this.gpu.device.queue.writeBuffer(this.inst, 0, to);
  }
  private wood: StandIn | null = null; private own = 0; private feet: number[][] = []; private places: Float32Array | null = null; private now: Float32Array | null = null; private across = new Int16Array(0); private tall = new Float32Array(0); private hedge = new Set<number>(); private soft = new Uint8Array(0); private trodden = new Set<number>();

  private async materials(loader: Loader, textures: Textures, meta: VegMeta | undefined, south: VegMeta | undefined) {
    const d = this.gpu.device, one = (c: number[], srgb = false) => { const t = d.createTexture({ size: [4, 4, 1], format: srgb ? 'rgba8unorm-srgb' : 'rgba8unorm', usage: 6 }); d.queue.writeTexture({ texture: t }, new Uint8Array(Array(16).fill(c).flat()), { bytesPerRow: 16 }, [4, 4]); return t; };
    const nb = Math.max(1, meta?.bark?.length ?? 1), pages = Math.max(1, (meta as any)?.impostorPages ?? 1), get = async (f: string, kind: 'color' | 'data' | 'normal', layers: number, fallback: GPUTexture) => { try { if (south?.impostors && f.startsWith('imp_')) { return await textures.array(await Promise.all([f, f.replace('imp', 'south')].map(q => loader.bytes('veg/' + q))), { kind, label: f }); } return await textures.image(await loader.bytes('veg/' + f), { kind, label: f, layers }); } catch (e) { console.warn('missing', f, String(e)); return fallback; } };
    const flat = async (f: string, kind: 'color' | 'data') => { try { return await textures.image(await loader.bytes('veg/' + f), { kind, label: f }); } catch (e) { console.warn('missing', f, String(e)); return one([110, 110, 110, 255], kind === 'color'); } }, twigs = Promise.all([flat('twig_base.avif', 'color'), flat('twig_nrm.avif', 'data')]);
    const [bb, bn, ib, inr, ia] = await Promise.all([get('bark_base.avif', 'color', nb, one([110, 95, 80, 255], true)), get('bark_nrm.avif', 'data', nb, one([128, 128, 255, 255])), get('imp_base.avif', 'color', pages, one([40, 60, 30, 255], true)), get('imp_nrm.avif', 'data', pages, one([128, 128, 255, 128])), get('imp_ao.avif', 'data', pages, one([160, 60, 160, 255]))]);
    const imps = [...meta?.impostors ?? [], ...(south?.impostors ?? []).map(m => ({ ...m, page: m.page + pages }))], f = new Float32Array(Math.max(1, imps.length) * 16); imps.forEach((m: any, i: number) => f.set([m.x, m.y, m.w, m.h, m.lo[0], m.lo[1], m.lo[2], m.page, m.size[0], m.size[1], m.size[2], m.azimuth0 ?? 0, m.center[0], m.center[1], m.center[2], m.radius], i * 16));
    const [tb, tn] = await twigs, arr = (t: GPUTexture) => t.createView({ dimension: '2d-array' });
    this.material = d.createBindGroup({ layout: this.matLayout, entries: [{ binding: 0, resource: arr(bb) }, { binding: 1, resource: arr(bn) }, { binding: 2, resource: arr(ib) }, { binding: 3, resource: arr(inr) }, { binding: 4, resource: arr(ia) }, { binding: 5, resource: { buffer: bufferOf(d, f, GPUBufferUsage.STORAGE) } }, { binding: 6, resource: tb.createView() }, { binding: 7, resource: tn.createView() }] });
  }

  addView(o: ViewOptions): ScatterView { const v = new ScatterView(o); this.views.push(v); if (this.vb) this.setup(v); return v; }

  private setup(v: ScatterView) {
    const d = this.gpu.device, U = GPUBufferUsage; v.args = d.createBuffer({ size: this.argsInit.byteLength, usage: U.STORAGE | U.INDIRECT | U.COPY_DST | U.COPY_SRC, label: v.o.name + ' args' }); v.list = d.createBuffer({ size: Math.max(16, this.listSize * 4), usage: U.STORAGE, label: v.o.name + ' list' }); v.ranges = d.createBuffer({ size: v.rangeData.byteLength, usage: U.UNIFORM | U.COPY_DST });
    v.draw = d.createBindGroup({ layout: this.drawLayout, entries: [this.inst, v.list, this.variantBuf, this.sd].map((buffer, binding) => ({ binding, resource: { buffer } })) }); this.setMask(v, null);
  }
  /** Picture of the windows for the cockpit: 1 = open. */
  setMask(v: ScatterView, t: GPUTexture | null) {
    v.maskTexture = t; if (!this.vb) return; v.cull = this.gpu.device.createBindGroup({ layout: this.cullLayout, entries: [this.inst, this.variantBuf, this.partBuf, v.args, v.list].map((buffer, binding) => ({ binding, resource: { buffer } }) as GPUBindGroupEntry).concat([{ binding: 5, resource: { buffer: v.ranges, size: 32 } }, { binding: 6, resource: (t ?? this.white).createView() }]) });
  }

  /** Copy the empty draw arguments; must run outside of a pass. */
  reset(enc: GPUCommandEncoder, v: ScatterView) { enc.copyBufferToBuffer(this.zero, 0, v.args, 0, this.argsInit.byteLength); }

  /** Choose the instances for a view. cam: position; dirs: 2D view cone (unit vector and cosine), or null for all around. */
  cull(pass: GPUComputePassEncoder, v: ScatterView, frame: GPUBindGroup, offsets: number[], cam: ArrayLike<number>, cone: { x: number; y: number; cos: number; sin: number } | null, useMask: boolean) {
    const dv = new DataView(v.rangeData); let k = 0; const o = v.o, reach = o.name === 'main' ? Math.max(o.maxDist, ROAD.reach ?? 0) : o.maxDist;
    for (const c of this.classes) {
      if (o.classes && !o.classes(c.name)) continue; const far = Math.min(c.maxDist, reach); let first = -1, end = -1;
      const flush = () => { if (first < 0 || k >= 255) return; const at = k++ * RANGE; dv.setUint32(at, first, true); dv.setUint32(at + 4, end - first, true); dv.setUint32(at + 8, o.lodMin, true); dv.setUint32(at + 12, o.lodMax, true); dv.setFloat32(at + 16, reach, true); dv.setFloat32(at + 20, o.minSize, true); dv.setFloat32(at + 24, useMask ? 1 : 0, true); dv.setUint32(at + 28, o.small ?? 0, true); first = -1; };
      for (const q of c.cells) {                                             // no Math.hypot here, it makes garbage
        const dx = q.x - cam[0], dy = q.y - cam[1], dist = Math.sqrt(dx * dx + dy * dy); let see = q.count > 0 && dist - q.r < far;
        if (see && cone && dist > q.r) { const a = (dx * cone.x + dy * cone.y) / dist, b = Math.sqrt(Math.max(0, 1 - a * a)), sr = q.r / dist, cr = Math.sqrt(1 - sr * sr); /* angle to the axis - angle of the circle > half cone ? */ const ca = a * cr + b * sr; see = ca >= cone.cos || a >= cr; }
        if (see) { if (first < 0) first = q.first; end = q.first + q.count; } else if (q.count) flush();
      }
      flush();
    }
    this.gpu.queue.writeBuffer(v.ranges, 0, v.rangeData, 0, Math.max(1, k) * RANGE); v.count = 0; pass.setBindGroup(0, frame, offsets); pass.setPipeline(this.cullPipe);
    for (let i = 0; i < k; i++) { const n = dv.getUint32(i * RANGE + 4, true); v.count += n; pass.setBindGroup(1, v.cull!, [i * RANGE]); pass.dispatchWorkgroups(Math.ceil(n / 64)); }
    pass.setBindGroup(1, v.cull!, [0]); pass.setPipeline(this.finishPipe); pass.dispatchWorkgroups(Math.ceil(this.buckets.length / 64));
  }

  private pipe(kind: 'leaf' | 'card' | 'solid' | 'impostor', o: ViewOptions): GPURenderPipeline {
    const key = `${kind} ${o.formats} ${o.frontFace} ${o.depthOnly}`; let p = this.pipes.get(key); if (p) return p; const d = this.gpu.device;
    this.module ??= shader(d, this.shared + vegCode + shadeCode, 'scatter'); const targets = o.formats.map(format => ({ format }));
    const buffers: GPUVertexBufferLayout[] = [{ arrayStride: 20, attributes: [{ shaderLocation: 0, offset: 0, format: 'unorm16x4' }, { shaderLocation: 1, offset: 8, format: 'snorm8x2' }, { shaderLocation: 2, offset: 10, format: 'unorm8x2' }, { shaderLocation: 3, offset: 12, format: 'unorm8x4' }, { shaderLocation: 4, offset: 16, format: 'float16x2' }] }];
    const vs = kind === 'impostor' ? 'imp_vertex' : kind === 'card' ? 'card_vertex' : kind === 'leaf' ? 'leaf_vertex' : 'solid_vertex', fs = o.depthOnly ? (kind === 'impostor' ? 'imp_depth' : '') : kind === 'impostor' ? 'imp_fragment' : kind === 'card' ? 'card_fragment' : kind === 'leaf' ? 'leaf_fragment' : 'solid_fragment';
    p = d.createRenderPipeline({ label: key, layout: d.createPipelineLayout({ bindGroupLayouts: [this.frameLayout, this.drawLayout, this.matLayout] }), vertex: { module: this.module, entryPoint: vs, buffers: kind === 'impostor' ? [] : buffers }, ...(fs ? { fragment: { module: this.module, entryPoint: fs, targets: o.depthOnly ? [] : targets } } : {}), primitive: { topology: 'triangle-list', cullMode: kind === 'solid' ? 'back' : 'none', frontFace: o.frontFace ?? 'ccw' }, depthStencil: depthState() });
    this.pipes.set(key, p); return p;
  }
  private module?: GPUShaderModule;

  /** Record the draws of a view once; the numbers of instances come from the graphics card. */
  bundle(v: ScatterView, frame: GPUBindGroup, offsets: number[]): GPURenderBundle {
    const o = v.o, e = this.gpu.device.createRenderBundleEncoder({ colorFormats: o.formats, depthStencilFormat: DEPTH, label: o.name }); e.setBindGroup(0, frame, offsets); e.setBindGroup(1, v.draw); e.setBindGroup(2, this.material); e.setVertexBuffer(0, this.vb); e.setIndexBuffer(this.ib, 'uint32');
    const kindOf = (m: Mat) => m === 'card' ? 'card' : m === 'leaf' ? 'leaf' : m === 'impostor' ? 'impostor' : 'solid';
    for (const kind of ['solid', 'leaf', 'card', 'impostor'] as const) { let set = false; this.buckets.forEach((b, i) => {
      if (kindOf(b.part.mat) !== kind || !b.lods.some(l => l >= Math.min(o.lodMin, 2) && Math.min(l, 3) <= o.lodMax)) return; if (!set) { e.setPipeline(this.pipe(kind, o)); set = true; }
      if (kind === 'impostor') e.drawIndirect(v.args, i * 20); else e.drawIndexedIndirect(v.args, i * 20);
    }); }
    return e.finish();
  }
  get bucketCount() { return this.buckets.length; }
}
