/** Tracks of the tyres on the road and beside it: a strip of 12 x 102.4 m that goes along with the car. The ground shaders read it with tyre_tracks() (wgsl/outside_tracks.wgsl). See docs/outside.md. */
import { shader } from '../core/gpu';
import type { Gpu } from '../core/gpu';
import type { FrameInput } from './parts';
import type { Renderer } from './renderer';
import { Track } from '../world/track';
import code from './wgsl/outside_tracks_draw.wgsl?raw';

const W = 384, H = 1024, LONG = 102.4, AHEAD = 8, FORMAT: GPUTextureFormat = 'rgba16float';
const strips = new WeakMap<GPUDevice, GPUTexture>();
/** The strip: there from the beginning, empty until the car drives. For the bind group of the ground. */
export function trackTexture(gpu: Pick<Gpu, 'device'>): GPUTexture { let t = strips.get(gpu.device); if (!t) { t = gpu.device.createTexture({ label: 'tyre tracks', size: [W, H], format: FORMAT, usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING }); strips.set(gpu.device, t); } return t; }

const sst = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

export class Tracks {
  private data = new Float32Array(32); private uniform: GPUBuffer; private group: GPUBindGroup; private fade: GPURenderPipeline; private clear: GPURenderPipeline; private add: GPURenderPipeline; private old: { s: number; d: number; on: boolean }[] = [0, 1, 2, 3].map(() => ({ s: 0, d: 0, on: false })); private head = NaN; private way = 1; private p = { s: 0, d: 0 }; private view: GPUTextureView;

  constructor(private R: Renderer) {
    const d = R.gpu.device, module = shader(d, code, 'tyre tracks'), one = (srcFactor: GPUBlendFactor, dstFactor: GPUBlendFactor, operation: GPUBlendOperation = 'add') => ({ color: { srcFactor, dstFactor, operation }, alpha: { srcFactor, dstFactor, operation } }), layout = d.createBindGroupLayout({ label: 'tyre tracks', entries: [{ binding: 0, visibility: 3, buffer: {} }] }), pl = d.createPipelineLayout({ bindGroupLayouts: [layout] });
    const pipe = (label: string, vs: string, fs: string, blend?: GPUBlendState, topology: GPUPrimitiveTopology = 'triangle-list') => d.createRenderPipeline({ label, layout: pl, vertex: { module, entryPoint: vs }, fragment: { module, entryPoint: fs, targets: [{ format: FORMAT, ...(blend ? { blend } : {}) }] }, primitive: { topology } });
    this.fade = pipe('tracks fade', 'whole', 'nothing', one('zero', 'constant')); this.clear = pipe('tracks end', 'whole', 'nothing'); this.add = pipe('tracks', 'piece', 'press', one('one', 'one', 'max'), 'triangle-strip');
    this.uniform = d.createBuffer({ size: this.data.byteLength, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST, label: 'tyre tracks' }); this.group = d.createBindGroup({ layout, entries: [{ binding: 0, resource: { buffer: this.uniform } }] }); this.view = trackTexture(R.gpu).createView();
  }

  /** Before the world is drawn. */
  encode(enc: GPUCommandEncoder, i: FrameInput) {
    const T = Track.last, st = i.state, u = this.data, way = i.back ? -1 : 1, s = i.sd[0] * way; if (!T || !st || i.dt <= 0) return; const jump = way !== this.way || !(Math.abs(s - this.head) < 30), v = Math.abs(i.speed); if (jump) for (const o of this.old) o.on = false; this.way = way; let any = false;
    for (let k = 0; k < 4; k++) {
      const w = st.wheels[k], o = this.old[k], q = T.project(w.x, w.y, i.sd[0], this.p); q.s *= way; const run = Math.hypot(q.s - o.s, q.d - o.d), on = o.on && w.contact && run < 6, angle = on && run > .01 ? Math.abs(Math.atan2(q.d - o.d, q.s - o.s)) : 0, slip = Math.hypot(w.slipLat, w.slipLong), load = Math.min(1.4, w.load / 3000);
      // a tyre that goes sideways leaves a wider mark
      const half = .5 * (Math.abs(Math.cos(angle)) * .19 + Math.abs(Math.sin(angle)) * .15) + .012, loose = sst(.25, .8, Math.max(w.soft, w.dirt));
      // a rolling tyre only presses its pattern into loose ground (up to .45), one that slips tears the ground open or leaves rubber on tarmac (up to 1); a film of water keeps the rubber off
      const roll = loose * sst(.3, 2, v) * .45 * Math.min(1, .55 + .45 * load), slide = sst(1.2, 6, slip) * Math.min(1, .35 + .65 * load) * (.75 + .25 * loose) * (1 - .8 * (1 - loose) * sst(.0003, .002, w.water)), scrape = roll + (1 - roll) * slide;
      u.set([o.d, o.s, q.d, q.s, half, on ? sst(.4, 4, v) * Math.min(1, .5 + load) : 0, on ? sst(5, 20, v) * (.35 + .65 * sst(.0005, .006, w.water)) : 0, on ? Math.min(1, scrape) * sst(.3, 2, Math.max(v, slip)) : 0], k * 8); any ||= on; o.s = q.s; o.d = q.d; o.on = w.contact;
    }
    this.R.gpu.queue.writeBuffer(this.uniform, 0, u); const p = enc.beginRenderPass({ label: 'tyre tracks', colorAttachments: [{ view: this.view, loadOp: jump ? 'clear' : 'load', storeOp: 'store', clearValue: [0, 0, 0, 0] }], timestampWrites: this.R.timer.pass('tyre tracks') }); p.setBindGroup(0, this.group);
    // water flows back, foam bursts, mud and rubber stay
    const dt = Math.min(i.dt, .1), rain = .6 + .5 * i.rain; p.setPipeline(this.fade); p.setBlendConstant({ r: Math.exp(-dt * rain / 1.6), g: Math.exp(-dt / .55), b: Math.exp(-dt / 400), a: Math.exp(-dt * rain / .9) }); p.draw(3);
    if (!jump && s > this.head) this.empty(p, this.head + AHEAD, s + AHEAD); if (any) { p.setScissorRect(0, 0, W, H); p.setPipeline(this.add); p.draw(4, 8); } p.end(); this.head = jump ? s : Math.max(this.head, s); if (s < this.head - 20) this.head = s;
  }
  /** The strip repeats: what lies in front of the car is an old piece from far behind. */
  private empty(p: GPURenderPassEncoder, a: number, b: number) {
    const row = (x: number) => Math.floor((x / LONG) * H), r0 = row(a), n = Math.min(H, row(b) - r0); if (n <= 0) return; const y = ((r0 % H) + H) % H; p.setPipeline(this.clear); p.setScissorRect(0, y, W, Math.min(n, H - y)); p.draw(3); if (y + n > H) { p.setScissorRect(0, 0, W, y + n - H); p.draw(3); }
  }
}
