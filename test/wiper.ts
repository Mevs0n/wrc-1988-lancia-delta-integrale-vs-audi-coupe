/** The wiper alone, without rain and road, so that its edges can be judged picture by picture.
 *    /test/wiper.html?at=park,park,-40:5,0:5     one picture per entry, 1280 x 720 each, two in a row: angle in degrees (park = parked) and speed in rad/s
 *    &shift=.25   the camera moves by so many pixels from picture to picture: a clean edge stays, a broken one crawls      &eyes=1  seen by the driver instead of from the middle
 *    &sun=1 */
import { initGpu, FULLSCREEN, shader, target } from '../src/core/gpu';
import { mat4 } from '../src/core/math';
import type { GlassView } from '../src/rain/rain';
import { Wiper } from '../src/rain/wiper';
import { WiperView } from '../src/rain/wiper_view';

const q = new URLSearchParams(location.search), num = (k: string, v: number) => q.has(k) ? Number(q.get(k)) : v, w = window as any, W = 1280, H = 720, HDR: GPUTextureFormat = 'rgba16float';
async function main() {
  const list = (q.get('at') ?? 'park').split(','), canvas = document.getElementById('c') as HTMLCanvasElement, gpu = await initGpu(r => { w.__fail = r; }), d = gpu.device, rows = Math.ceil(list.length / 2); canvas.width = W * Math.min(2, list.length); canvas.height = H * rows;
  const cx = canvas.getContext('webgpu')!; cx.configure({ device: d, format: gpu.canvasFormat }); const T = GPUTextureUsage;
  // surroundings: a bright sky over a dark wood, brightness as in the game
  const N = 64, cube = d.createTexture({ size: [N, N, 6], format: HDR, mipLevelCount: 7, usage: T.TEXTURE_BINDING | T.COPY_DST | T.RENDER_ATTACHMENT }), sky = shader(d, FULLSCREEN + /* wgsl */`
    @group(0) @binding(0) var<uniform> face: vec4f;
    @fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f { let a = p.xy / face.y * 2 - 1; let k = u32(face.x); var r = vec3f(1, -a.y, -a.x); if (k == 1u) { r = vec3f(-1, -a.y, a.x); } if (k == 2u) { r = vec3f(a.x, 1, a.y); } if (k == 3u) { r = vec3f(a.x, -1, -a.y); } if (k == 4u) { r = vec3f(a.x, -a.y, 1); } if (k == 5u) { r = vec3f(-a.x, -a.y, -1); }
      let n = normalize(r); let stem = .5 + .5 * sin(atan2(n.x, n.y) * 40); let up = smoothstep(.12, .5, n.z + .15 * stem); return vec4f(mix(vec3f(.012, .014, .010) * (.4 + stem), vec3f(.16, .19, .24), up), 1); }`, 'sky');
  const pipe = d.createRenderPipeline({ layout: 'auto', vertex: { module: sky, entryPoint: 'fs_vertex' }, fragment: { module: sky, entryPoint: 'fs', targets: [{ format: HDR }] } });
  for (let l = 0; l < 7; l++) for (let f = 0; f < 6; f++) { const u = d.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST }); d.queue.writeBuffer(u, 0, new Float32Array([f, N >> l, 0, 0])); const e = d.createCommandEncoder(), p = e.beginRenderPass({ colorAttachments: [{ view: cube.createView({ dimension: '2d', baseMipLevel: l, mipLevelCount: 1, baseArrayLayer: f, arrayLayerCount: 1 }), loadOp: 'clear', storeOp: 'store' }] }); p.setPipeline(pipe); p.setBindGroup(0, d.createBindGroup({ layout: pipe.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: u } }] })); p.draw(3); p.end(); d.queue.submit([e.finish()]); }
  const view = await WiperView.create(d, '/assets/'), env = cube.createView({ dimension: 'cube' }), pic = target(d, { w: W, h: H, format: HDR }), eyes = q.get('eyes') === '1', pos = eyes ? [-.365, -.43, 1.2] : [0, -.55, 1.22], aim = eyes ? [-.365, .6, 1.06] : [0, .45, 1.085], tanX = Math.tan(39 * Math.PI / 180), tanY = tanX * H / W;
  const m = shader(d, FULLSCREEN + /* wgsl */`
    @group(0) @binding(0) var t: texture_2d<f32>; @fragment fn tone(@builtin(position) p: vec4f) -> @location(0) vec4f { let c = textureLoad(t, vec2i(p.xy) % vec2i(textureDimensions(t)), 0).rgb; return vec4f(pow(1 - exp(-c * 9), vec3f(1 / 2.2)), 1); }
    @fragment fn back(@builtin(position) p: vec4f) -> @location(0) vec4f { return vec4f(vec3f(select(.09, .012, p.y > 430)), 1); }`, 'show');
  const mk = (entry: string, format: GPUTextureFormat) => d.createRenderPipeline({ layout: 'auto', vertex: { module: m, entryPoint: 'fs_vertex' }, fragment: { module: m, entryPoint: entry, targets: [{ format }] } }), back = mk('back', HDR), tone = mk('tone', gpu.canvasFormat), g = d.createBindGroup({ layout: tone.getBindGroupLayout(0), entries: [{ binding: 0, resource: pic.createView() }] });
  list.forEach((one, k) => {
    const wiper = new Wiper(), [a, s] = one.split(':'), turn = (num('shift', 0) * k) * 2 * tanX / W, look = mat4.lookAlong(mat4.create(), pos as any, [aim[0] - pos[0] + turn, aim[1] - pos[1], aim[2] - pos[2] + turn * .6], [0, 0, 1]); if (a !== 'park') wiper.angle = Number(a) * Math.PI / 180; wiper.speed = Number(s ?? 0);
    const v: GlassView = { pos, right: [look[0], look[1], look[2]], up: [look[4], look[5], look[6]], forward: [-look[8], -look[9], -look[10]], tanX, tanY, width: W, height: H, sunDir: [-.648, .741, .4], sunColor: [3.4, 2.45, 1.5].map(x => x * num('sun', 0) * .1) } as any;
    const e = d.createCommandEncoder(); view.prepare(e, wiper, v, env, 1 / 60); let p = e.beginRenderPass({ colorAttachments: [{ view: pic.createView(), loadOp: 'clear', storeOp: 'store' }] }); p.setPipeline(back); p.draw(3); view.draw(p, HDR, null); p.end();
    p = e.beginRenderPass({ colorAttachments: [{ view: cx.getCurrentTexture().createView(), loadOp: k ? 'load' : 'clear', storeOp: 'store' }] }); p.setPipeline(tone); p.setBindGroup(0, g); p.setViewport((k % 2) * W, (k >> 1) * H, W, H, 0, 1); p.setScissorRect((k % 2) * W, (k >> 1) * H, W, H); p.draw(3); p.end(); d.queue.submit([e.finish()]);
  });
  await d.queue.onSubmittedWorkDone(); w.__ready = true;
}
main().catch(e => { console.error(e); w.__fail = String(e?.stack ?? e); });
