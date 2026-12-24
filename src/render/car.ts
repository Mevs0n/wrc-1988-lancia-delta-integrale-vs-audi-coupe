/** The car: cabin, driver, steering wheel, outside. Baked materials, light from 24 directions measured in the live surroundings, sun with shadows. */
import type { Gpu } from '../core/gpu';
import { FORM_WGSL, formOf } from './forms';
import { bufferOf, shader, target } from '../core/gpu';
import type { Loader } from '../core/loader';
import type { Textures } from '../core/textures';
import type { CarState } from '../types';
import { DEPTH, HDR, depthState, entry, layoutOf } from './layouts';
import { mat4, type Mat4 } from '../core/math';
import { crewShares } from './crew';
import { addReach } from './reach';
import commonCode from './wgsl/car_common.wgsl?raw';
import carCode from './wgsl/car.wgsl?raw';

export type DrawKind = 'opaque' | 'glass' | 'visor' | 'screen' | 'led' | 'emissive' | 'cutout' | 'mirror' | 'lamp' | 'print';
export interface Draw { kind: DrawKind; first: number; count: number; hero?: number; lod?: number; name?: string; index?: number; color?: number[]; strength?: number; light?: string }
interface NodeMeta { name: string; parent: string | null; lo: number[]; size: number[]; /** first vertex and how many */ verts?: [number, number]; pivot?: number[]; axes?: number[][]; /** axis of a paddle, car space at rest */ hinge?: { point: number[]; axis: number[] }; draws: Draw[] }
interface SetMeta { nodes: NodeMeta[]; /** straps and cable: every vertex takes over a share of the movement of another node (4th value of its place) */ follow?: { node: string; target: string }; morph?: { nodes: string[]; angles: number[]; scale: number; ranges?: { first: number; count: number; at: number }[]; first?: number; count?: number }; /** the body has seats, cage and windscreen of its own (pipeline/cars80/real.py): from outside the shared cabin stays away */ whole?: boolean; /** where the start number stands (pipeline/cars80/build.py): middle and height in metres, map = rows for the first axis, the second one and 1 → place in the atlas */ start?: { usual: string; places: [string, { at: number[]; height: number; map: number[][] }][] }; prtScale: number[]; indScale?: number[]; fillScale?: number; emitScale?: number; [k: string]: any }

export const SETS = ['cabin', 'driver', 'wheel', 'exterior'] as const; export type SetName = typeof SETS[number] | /** the co-driver of the cars of the eighties: comes with the driver */ 'mate';
const NODE_FLOATS = 32, MAX_NODES = 64;

interface Node { meta: NodeMeta; id: number; rest: Mat4; inv: Mat4; local: Mat4; /** node whose movement it shares, + 1 */ follows: number; /** gets the shape of the car, see forms.ts */ bends?: boolean; /** gives way to the forces with a share per vertex (crew.ts): 1 driver, 2 co-driver */ sways?: number }
interface CarSet { name: SetName; meta: SetMeta; vb: GPUBuffer; ib: GPUBuffer; group: GPUBindGroup; nodes: Node[]; morph: boolean; uniform: GPUBuffer }

/** Seen only from the seats: closes the slit between roof and windscreen (mate.py); on low cars it would stand out of the roof. */
const INDOORS = ['lintel'];
/** What to draw: which sets, which level, only what the driver's eyes can see. */
export interface CarView { sets: SetName[]; lod: number; hero: boolean; kinds: DrawKind[]; /** name of a draw that somebody else shows */ without?: string; /** nodes that are not there; missing = seen from outside */ hide?: readonly string[] }

/** Which switch of F.lamps a lamp belongs to (0 = always off). */
const LAMP: Record<string, number> = { head: 1, aux: 2, brake: 3, rear: 4, indicator: 5, reverse: 6 };
/** Files inside the car that the cars of the eighties have of their own: pipeline/cars80/cabin.py. */
const PERIOD = ['wheel.pack', 'cabin.pack', 'cut.pack', 'wheel_base.avif', 'wheel_nrm.avif', 'driver_base.avif', 'cabin_base.avif', 'wheel_fill.avif', ...[0, 1, 2, 3, 4, 5, 6, 7].map(k => `wheel_prt${k}.avif`)];
/** Overalls and helmets in the colours of the team (pipeline/cars80/suits.py), one picture for driver and co-driver: assets/car/suits/<team>.avif. The rest wears plain grey. */
export const suitOf = (car: string) => ({ delta: 'martini', hf4wd: 'martini', coupe: 'audi', quattro: 'audi', sierra: 'ford', xr4x4: 'ford', mazda: 'mazda', celica: 'toyota', supra: 'toyota', m3: 'bmw' } as Record<string, string>)[car] ?? 'plain';
/** Insides of the cars of the eighties (pipeline/cars80/inside.py): cabin and its picture for reflections in assets/car/<folder>, instruments on the dashboard instead of the steering column. */
export const insideOf = (car: string) => car === 'varg' ? '' : ({ delta: 'delta', hf4wd: 'delta', coupe: 'coupe', quattro: 'coupe' } as Record<string, string>)[car] ?? 'field';
/** The helmet in driver.pack lacks one triangle at the back, where the seat used to hide it: it goes into the first place that the cut straps leave free. */
export const PATCH = { at: 166843, of: [142891, 142901, 142903] };
export class Car {
  readonly sets = new Map<SetName, CarSet>(); private setLayout: GPUBindGroupLayout; readonly layout: GPUBindGroupLayout; private pipes = new Map<string, GPURenderPipeline>(); private module!: GPUShaderModule; readonly nodeBuf: GPUBuffer; private nodeData = new Float32Array(NODE_FLOATS * MAX_NODES); private nodes: Node[] = []; private tmp = mat4.create(); private tmp2 = mat4.create();
  /** writes another start number on doors and roof; undefined = the usual one of this car. Does nothing for a car without a place for it. */ number: (n?: number) => Promise<void> = async () => {};
  /** shape and length of this car (forms.ts); [4] = how far each axle stands further out than on the VARG, m */ form = [0, 0, 0, 0, 0, 0, 0, 0];
  readonly prev = new Map<number, Mat4>(); /** folder of the sets inside the assets */ folder = 'car'; /** folder of the outside, when it is another car than the one of the film */ outside = ''; /** folder of what a car of the eighties has of its own inside (PERIOD); empty = the seat of the film */ period = ''; /** folder of the cabin, when this car has one of its own (insideOf) */ inside = ''; /** picture of the clothes (suitOf) */ suit = '';
  constructor(private gpu: Gpu, private frameLayout: GPUBindGroupLayout, private shared: string) {
    const { sto, tex, uni } = entry; const d = gpu.device;
    this.layout = layoutOf(gpu, 'car', [sto(0), sto(1), tex(2, 'float', 'cube'), tex(3), tex(4, 'depth'), uni(5), tex(6), tex(7), tex(8)]);
    this.setLayout = layoutOf(gpu, 'car set', [tex(0), tex(1), tex(2), tex(3, 'float', '2d-array'), tex(4, 'float', '2d-array'), tex(5), tex(6), uni(7), sto(8), sto(9)]);
    this.nodeBuf = d.createBuffer({ size: this.nodeData.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST, label: 'car nodes' }); this.module = shader(d, `${shared}\n${commonCode}\n${FORM_WGSL}\n${carCode}`, 'car');
  }

  /** Adds the thinner shape for weak computers (period/light.pack, made by pipeline/cars80/light.ts) to a set as level 2: more indices over the same points. Without a fitting one the set keeps its near level. */
  private async thin(loader: Loader, key: string, m: SetMeta, points: number, ib: Uint8Array): Promise<Uint8Array> {
    if (!this.inside) return ib; try {
      const p = await loader.pack<Record<string, { points: number; draws: { node: string; draw: number; kind: DrawKind; first?: number; count?: number }[] }>>(`${this.period}/light.pack`), t = p.meta[key]; if (!t || t.points !== points) return ib;
      const more = await p.bytes(key), at = ib.byteLength >> 2, all = new Uint8Array(ib.byteLength + more.byteLength); all.set(ib); all.set(more, ib.byteLength);
      for (const n of m.nodes) for (const d of n.draws.filter(d => !d.lod)) { const q = t.draws.find(q => q.node === n.name && q.kind === d.kind && q.draw === d.first); n.draws.push({ ...d, lod: 2, ...(q?.count ? { first: at + q.first!, count: q.count } : {}) }); }
      return all;
    } catch (e) { console.warn('no light shape:', String(e)); return ib; }
  }

  async load(loader: Loader, textures: Textures, name: SetName) {
    let shown = ''; const write = (m: SetMeta, n: string) => (c: CanvasRenderingContext2D, W: number, H: number) => {
      c.fillStyle = 'rgba(15, 15, 18, .94)'; c.textAlign = 'center'; c.textBaseline = 'alphabetic';
      for (const [side, { at: [a, b], height, map: [p, q, o] }] of m.start!.places) { const s = side === 'left' ? -.001 : .001; c.setTransform(p[0] * W * s, p[1] * H * s, -q[0] * W * .001, -q[1] * H * .001, (p[0] * a + q[0] * b + o[0]) * W, (p[1] * a + q[1] * b + o[1]) * H); c.font = `700 ${height * 1380}px Stage, Arial, sans-serif`; c.fillText(n, 0, height * 500, side === 'roof' ? 900 : 400); } c.resetTransform();       // 1 unit = 1 mm on the car
    };
    const d = this.gpu.device, folder = name === 'exterior' && this.outside || this.folder, where = (x: string) => x === 'driver_base.avif' && this.suit ? this.suit : name === 'cabin' && this.inside ? `${this.inside}/${x}` : `${this.period && name !== 'exterior' && PERIOD.includes(x) ? this.period : folder}/${x}`, p = await loader.pack<SetMeta>(where(`${name}.pack`)), m = p.meta, U = GPUBufferUsage, f = (x: string) => where(`${name}_${x}.avif`); if (this.period && name === 'cabin') m.emitScale = 0;       // no lit keys in the eighties
    const tiny = (c: number[], srgb = false, layers = 1) => { const t = d.createTexture({ size: [1, 1, layers], format: srgb ? 'rgba8unorm-srgb' : 'rgba8unorm', usage: 6 }); for (let l = 0; l < layers; l++) d.queue.writeTexture({ texture: t, origin: [0, 0, l] }, new Uint8Array(c), { bytesPerRow: 256 }, [1, 1]); return t; };
    const one = async (x: string, kind: 'color' | 'data' | 'normal', fallback: () => GPUTexture) => { try { return await textures.image(await loader.bytes(f(x)), { kind, label: `${name} ${x}`, draw: x === 'base' && m.start ? write(m, shown = m.start.usual) : undefined }); } catch (e) { console.warn(`${name}: no ${x}`); return fallback(); } };
    const many = async (x: string, fallback: () => GPUTexture) => { try { return await textures.array(await Promise.all([0, 1, 2, 3, 4, 5, 6, 7].map(k => loader.bytes(f(x + k)))), { kind: 'data', label: `${name} ${x}` }); } catch (e) { console.warn(`${name}: no ${x}`); return fallback(); } };
    const [vb, ib, base, nrm, orm, prt, ind, emit, fill, pos, turned] = await Promise.all([p.bytes('vb'), p.bytes('ib'), one('base', 'color', () => tiny([128, 128, 128, 255], true)), one('nrm', 'data', () => tiny([128, 128, 255, 255])), one('orm', 'data', () => tiny([0, 150, 0, 255])), many('prt', () => tiny([90, 90, 90, 255], false, 8)), m.indScale ? many('ind', () => tiny([0, 0, 0, 255], false, 8)) : Promise.resolve(tiny([0, 0, 0, 255], false, 8)), m.emitScale ? one('emit', 'color', () => tiny([0, 0, 0, 255], true)) : Promise.resolve(tiny([0, 0, 0, 255], true)), m.fillScale ? one('fill', 'data', () => tiny([0, 0, 0, 255])) : Promise.resolve(tiny([0, 0, 0, 255])), m.morph ? p.bytes('morph_pos') : Promise.resolve(null), m.morph ? p.bytes('morph_nrm') : Promise.resolve(null)]);
    if (this.period && name === 'driver') { const idx = new Uint32Array(ib.buffer, ib.byteOffset, ib.byteLength >> 2), cut = await (await loader.pack(where('cut.pack'))).get<Uint32Array>('driver'); for (let k = 0; k < cut.length; k += 2) idx.fill(0, cut[k] * 3, (cut[k] + cut[k + 1]) * 3); idx.set(PATCH.of, PATCH.at * 3); }       // no straps from the helmet to a brace: these triangles shrink to a point
    if (this.inside && name === 'wheel') m.nodes = m.nodes.filter(n => n.name !== 'dials');                // they are on the dashboard
    for (const n of m.nodes) if (!n.parent && n.name.startsWith('wheel_') && m.nodes.some(h => h.name === n.name.replace('wheel', 'hub'))) n.parent = n.name.replace('wheel', 'hub');       // a wheel steers and moves with its hub
    for (const n of m.nodes) for (const x of n.draws) { if (this.period && name === 'driver' && x.name?.startsWith('head_opaque')) x.index = 202; if (x.kind === 'lamp') x.index = LAMP[x.light ?? ''] ?? 0; if (x.kind === 'glass') x.index = (x as { tint?: number[] }).tint?.every(k => k === 1) ? 1 : x.name === 'glass_head' ? 2 : 0; }
    // light scales, morph table
    const u = new Float32Array(64), uu = new Uint32Array(u.buffer); for (let i = 0; i < 24; i++) { u[i] = m.prtScale?.[i] ?? 1; u[24 + i] = m.indScale?.[i] ?? 1; } u[48] = m.fillScale ?? 0; u[49] = m.emitScale ?? 0; u[50] = name === 'exterior' ? 0 : 1;       // inside: reflects the cabin instead of the sky, gets no rain drops
    if (m.morph) { uu[52] = m.morph.first ?? 0; uu[53] = m.morph.count ?? p.shape('morph_pos')[1]; u[54] = m.morph.scale; uu[55] = m.morph.angles.length; }
    let mp = pos, mn = turned; if (this.period && m.morph && pos && turned) {                           // two more poses: hand on its way to the gear lever, and on it
      const v = new DataView(vb.buffer, vb.byteOffset, vb.byteLength), own = m.nodes.filter(n => n.verts && m.morph!.nodes.includes(n.name)), add = addReach({ first: uu[52], count: uu[53], angles: uu[55], scale: u[54], place: i => { const n = own.find(o => i < o.verts![0] + o.verts![1])!, at = (k: number) => n.lo[k] + n.size[k] * v.getUint16(i * 20 + k * 2, true) / 65535; return [at(0), at(1), at(2)]; } }, pos, turned); mp = add.pos; mn = add.nrm;
    }
    if (this.period && name === 'driver') crewShares(vb, new Uint32Array(ib.buffer, ib.byteOffset, ib.byteLength >> 2), m.nodes, false);
    if (name === 'exterior') this.form = this.outside ? formOf(this.outside) : [0, 0, 0, 0, 0, 0, 0, 0];
    const nodes: Node[] = m.nodes.map(meta => { const a = meta.axes ?? [[1, 0, 0], [0, 1, 0], [0, 0, 1]], c = meta.pivot ?? [0, 0, 0], rest = mat4.create(); for (let k = 0; k < 3; k++) for (let i = 0; i < 3; i++) rest[k * 4 + i] = a[k][i]; rest[12] = c[0]; rest[13] = c[1]; rest[14] = c[2]; return { meta, id: 0, rest, inv: mat4.invert(mat4.create(), rest), local: mat4.create(), follows: 0, bends: name === 'cabin' || name === 'exterior', sways: this.period && name === 'driver' && /^(cloth|hands|body)$/.test(meta.name) ? 1 : 0 }; });
    for (const n of nodes) { n.id = this.nodes.length; this.nodes.push(n); if (n.id >= MAX_NODES) throw new Error('too many car nodes'); }
    if (m.follow) { const a = nodes.find(n => n.meta.name === m.follow!.node), b = nodes.find(n => n.meta.name === m.follow!.target); if (a && b) a.follows = b.id + 1; }
    const uniform = bufferOf(d, u, U.UNIFORM), pad = (x: Uint8Array | null) => bufferOf(d, x ?? new Uint8Array(16), U.STORAGE), views = [base, nrm, orm].map(t => t.createView());
    const bind = (uniform: GPUBuffer, mp: Uint8Array | null, mn: Uint8Array | null) => d.createBindGroup({ layout: this.setLayout, label: name, entries: [...views.map((resource, binding) => ({ binding, resource })), { binding: 3, resource: prt.createView({ dimension: '2d-array' }) }, { binding: 4, resource: ind.createView({ dimension: '2d-array' }) }, { binding: 5, resource: emit.createView() }, { binding: 6, resource: fill.createView() }, { binding: 7, resource: { buffer: uniform } }, { binding: 8, resource: { buffer: pad(mp) } }, { binding: 9, resource: { buffer: pad(mn) } }] }), group = bind(uniform, mp, mn);
    const all = name === 'exterior' ? ib : await this.thin(loader, name === 'cabin' ? this.inside.replace(/^.*\//, '') : name, m, vb.byteLength / 20, ib);
    const mate = this.period && name === 'driver' ? await loader.pack<SetMeta>(`${this.period}/mate.pack`).catch(e => { console.warn('no co-driver:', String(e)); return null; }) : null;
    if (mate) {                                                                                         // the co-driver: a pack of his own with the pictures of the driver
      const [v, i0] = await Promise.all([mate.bytes('vb'), mate.bytes('ib')]), i = await this.thin(loader, 'mate', mate.meta, v.byteLength / 20, i0), still = u.slice(); still.fill(0, 52, 56); still[51] = 1; const all = mate.meta.nodes[0], of = (x: Draw) => /head|lead/.test(x.name ?? '');
      crewShares(v, new Uint32Array(i0.buffer, i0.byteOffset, i0.byteLength >> 2), mate.meta.nodes, true); for (const x of all.draws) if (x.name === 'mate_notes') x.index = 201; else if (x.name?.startsWith('mate_head_opaque')) x.index = 202;
      const own: Node[] = [{ ...all, draws: all.draws.filter(x => !of(x) && x.name !== 'mate_lintel') }, { ...all, name: 'lintel', draws: all.draws.filter(x => x.name === 'mate_lintel') }, { ...all, name: 'mate_head', pivot: [.365, -.40, 1.05], draws: all.draws.filter(of) }, { ...all, name: 'head_ball', lo: [all.lo[0] - .73, all.lo[1], all.lo[2]], pivot: [-.365, -.43, 1.012], draws: all.draws.filter(x => x.name === 'mate_head_opaque_ball') }].map((meta, k) => { const rest = mat4.translation(mat4.create(), ...((meta.pivot ?? [0, 0, 0]) as [number, number, number])); return { meta, id: 0, rest, inv: mat4.invert(mat4.create(), rest), local: mat4.create(), follows: 0, sways: meta.name === 'mate' ? 2 : 0 }; }); for (const n of own) { n.id = this.nodes.length; this.nodes.push(n); if (n.id >= MAX_NODES) throw new Error('too many car nodes'); }       // only now: another set may have arrived meanwhile and taken the next numbers
      this.sets.set('mate', { name: 'mate', meta: mate.meta, vb: bufferOf(d, v, U.VERTEX, 'mate vertices'), ib: bufferOf(d, i, U.INDEX, 'mate indices'), group: bind(bufferOf(d, still, U.UNIFORM), null, null), nodes: own, morph: false, uniform });
    }
    if (m.start) {
      let picture = base, last = 0; this.number = async n => {
        const text = n === undefined ? m.start!.usual : String(n); if (text === shown) return; shown = text; const turn = ++last, t = await textures.image(await loader.bytes(f('base')), { kind: 'color', label: `${name} base`, draw: write(m, text) }); if (turn !== last) { t.destroy(); return; }
        views[0] = t.createView(); const s = this.sets.get(name), old = picture; picture = t; if (s) s.group = bind(uniform, mp, mn); d.queue.onSubmittedWorkDone().then(() => old.destroy());
      };
    }
    this.sets.set(name, { name, meta: m, vb: bufferOf(d, vb, U.VERTEX, name + ' vertices'), ib: bufferOf(d, all, U.INDEX, name + ' indices'), group, nodes, morph: !!m.morph, uniform });
  }

  node(name: string): Node | undefined { return this.nodes.find(n => n.meta.name === name); }

  /** Set the turn of a node about the axes of its own frame: rotation vector in radians, and a shift. */
  pose(name: string, rx = 0, ry = 0, rz = 0, tx = 0, ty = 0, tz = 0) {
    for (const n of this.nodes) if (n.meta.name === name) {
      const a = Math.hypot(rx, ry, rz), m = this.tmp; if (a > 1e-9) mat4.axisAngle(m, rx / a, ry / a, rz / a, a); else mat4.translation(m, 0, 0, 0); m[12] = tx; m[13] = ty; m[14] = tz;
      mat4.mul(this.tmp2, n.rest, m); mat4.mul(n.local, this.tmp2, n.inv);
    }
  }

  /** A paddle on the steering wheel: pulled by `angle` about its hinge, then turned with the wheel (rotation about the z axis of its frame). */
  pull(name: string, angle: number, wheel: number) {
    this.pose(name, 0, 0, wheel); if (Math.abs(angle) < 1e-4) return; const n = this.node(name), h = n?.meta.hinge; if (!n || !h) return; const l = Math.hypot(h.axis[0], h.axis[1], h.axis[2]), q = mat4.axisAngle(this.tmp, h.axis[0] / l, h.axis[1] / l, h.axis[2] / l, angle), [x, y, z] = h.point;
    for (let k = 0; k < 3; k++) q[12 + k] = h.point[k] - (q[k] * x + q[4 + k] * y + q[8 + k] * z); mat4.copy(n.local, mat4.mul(this.tmp2, n.local, q));
  }

  /** Matrices of all nodes to the graphics card, and the step of each node since the last frame (now -> then) for the anti-aliasing. */
  upload() {
    const f = this.nodeData; for (const n of this.nodes) {
      const o = n.id * NODE_FLOATS, parent = n.meta.parent ? this.node(n.meta.parent) : undefined, w = parent && parent !== n ? mat4.mul(this.tmp, parent.local, n.local) : n.local, was = this.prev.get(n.id) ?? mat4.copy(mat4.create(), w), st = mat4.mul(this.tmp2, was, mat4.invRigid(this.tmp2, w));
      f.set([n.meta.lo[0], n.meta.lo[1], n.meta.lo[2], n.follows, n.meta.size[0], n.meta.size[1], n.meta.size[2], n.bends ? 1 : n.sways ? 1 + n.sways : 0, w[0], w[4], w[8], w[12], w[1], w[5], w[9], w[13], w[2], w[6], w[10], w[14]], o);
      f.set([st[0], st[4], st[8], st[12], st[1], st[5], st[9], st[13], st[2], st[6], st[10], st[14]], o + 20); this.prev.set(n.id, mat4.copy(was, w));
    }
    this.gpu.queue.writeBuffer(this.nodeBuf, 0, f, 0, Math.max(1, this.nodes.length) * NODE_FLOATS);
  }

  private pipe(kind: string, formats: GPUTextureFormat[], o: { depthOnly?: boolean; blend?: boolean; frontFace?: GPUFrontFace }) {
    const key = `${kind} ${formats} ${o.depthOnly} ${o.frontFace}`; let p = this.pipes.get(key); if (p) return p; const d = this.gpu.device, blend: GPUBlendState | undefined = o.blend ? { color: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' }, alpha: { srcFactor: 'zero', dstFactor: 'one' } } : undefined;
    p = d.createRenderPipeline({ label: `car ${key}`, layout: d.createPipelineLayout({ bindGroupLayouts: [this.frameLayout, this.layout, this.setLayout] }),
      vertex: { module: this.module, entryPoint: o.depthOnly ? 'car_depth' : 'car_vertex', buffers: [{ arrayStride: 20, attributes: [{ shaderLocation: 0, offset: 0, format: 'unorm16x4' }, { shaderLocation: 1, offset: 8, format: 'snorm16x2' }, { shaderLocation: 2, offset: 12, format: 'snorm8x4' }, { shaderLocation: 3, offset: 16, format: 'unorm16x2' }] }] },
      ...(o.depthOnly ? {} : { fragment: { module: this.module, entryPoint: `car_${kind}${formats.length > 1 && !blend ? '_two' : ''}`, targets: formats.map((format, i) => ({ format, ...(blend ? i ? { writeMask: 0 } : { blend } : {}), ...(kind === 'print' ? { writeMask: 8 } : {}) })) } }), primitive: { topology: 'triangle-list', cullMode: o.depthOnly || kind === 'glass' || kind === 'print' ? 'none' : 'back', frontFace: o.frontFace ?? 'ccw' }, depthStencil: o.depthOnly ? { ...depthState(), depthBias: -2, depthBiasSlopeScale: -2 } : depthState(!o.blend && kind !== 'print') });
    this.pipes.set(key, p); return p;
  }

  draw(pass: GPURenderPassEncoder | GPURenderBundleEncoder, frame: GPUBindGroup, offsets: number[], group: GPUBindGroup, v: CarView, formats: GPUTextureFormat[], o: { depthOnly?: boolean; frontFace?: GPUFrontFace } = {}) {
    pass.setBindGroup(0, frame, offsets); pass.setBindGroup(1, group);
    for (const name of v.sets) {
      const s = this.sets.get(name); if (!s) continue; pass.setBindGroup(2, s.group); pass.setVertexBuffer(0, s.vb); pass.setIndexBuffer(s.ib, 'uint32'); const has = s.nodes.some(n => n.meta.draws.some(x => (x.lod ?? 0) === v.lod)), lod = has ? v.lod : 0;
      for (const kind of v.kinds) { let set = false; for (const n of s.nodes) if (!(v.hide ?? INDOORS).includes(n.meta.name)) for (const x of n.meta.draws) { if ((kind === 'print' ? x.kind !== 'glass' : x.kind !== kind) || (x.lod ?? 0) !== lod || (v.hero && x.hero === 0) || (v.without && x.name === v.without)) continue; if (!set) { pass.setPipeline(this.pipe(kind, formats, { ...o, blend: kind === 'glass' })); set = true; } pass.drawIndexed(x.count, 1, x.first, 0, n.id | (((x.index ?? 0) & 255) << 8)); } }
    }
  }
}
