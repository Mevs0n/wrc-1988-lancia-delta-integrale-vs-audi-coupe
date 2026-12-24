/** The thinner cabin for weak computers (period/light.pack) beside the full one, drawn from the seats: no teeth, gaps or lost faces.
 *    node test/thin.test.ts            OUT=folder writes a picture per view, differences in red
 *  A pixel differs when its depth is more than 6 mm off; edges may be a pixel off, so only spots at least 3 x 3 pixels large count. */
// @ts-nocheck – runs in Node
import fs from 'node:fs';
import { parsePack } from '../src/core/pack.ts';

const A = new URL('../public/assets/car/', import.meta.url).pathname, W = 1920, H = 1080, OUT = process.env.OUT, LIMIT = 150, LENS = 78;
/** eye and the point it looks at, metres of the car */
const VIEWS = { cabin: [[0, -.55, 1.22], [0, .45, 1.085]], eyes: [[-.365, -.43, 1.2], [-.365, .6, 1.06]], left: [[0, -.55, 1.22], [-.9, .3, 1]], right: [[0, -.55, 1.22], [.9, .3, 1]] };
const sub = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); };

function draw(tris, [eye, to]) {
  const f = unit(sub(to, eye)), r = unit(cross(f, [0, 0, 1])), u = cross(r, f), k = W / 2 / Math.tan(LENS * Math.PI / 360), near = .05, depth = new Float32Array(W * H).fill(1e9), shade = new Float32Array(W * H);
  for (const T of tris) {
    const P = T.map(p => { const d = sub(p, eye); return [dot(d, r), dot(d, u), dot(d, f)]; }), bright = .25 + .75 * Math.abs(dot(unit(cross(sub(T[1], T[0]), sub(T[2], T[0]))), [.303, -.505, .808])), C = [];
    for (let i = 0; i < 3; i++) { const p = P[i], q = P[(i + 1) % 3]; if (p[2] >= near) C.push(p); if ((p[2] >= near) !== (q[2] >= near)) { const t = (near - p[2]) / (q[2] - p[2]); C.push(p.map((x, j) => x + (q[j] - x) * t)); } }
    for (let i = 1; i + 1 < C.length; i++) {
      const [a, b, c] = [C[0], C[i], C[i + 1]].map(p => [W / 2 + p[0] / p[2] * k, H / 2 - p[1] / p[2] * k, 1 / p[2]]), area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); if (Math.abs(area) < 1e-9) continue;
      const x0 = Math.max(0, Math.ceil(Math.min(a[0], b[0], c[0]) - .5)), x1 = Math.min(W - 1, Math.floor(Math.max(a[0], b[0], c[0]) - .5)), y0 = Math.max(0, Math.ceil(Math.min(a[1], b[1], c[1]) - .5)), y1 = Math.min(H - 1, Math.floor(Math.max(a[1], b[1], c[1]) - .5));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const px = x + .5 - a[0], py = y + .5 - a[1], s = (px * (c[1] - a[1]) - py * (c[0] - a[0])) / area, t = ((b[0] - a[0]) * py - (b[1] - a[1]) * px) / area; if (s < 0 || t < 0 || s + t > 1) continue; const z = 1 / (a[2] + (b[2] - a[2]) * s + (c[2] - a[2]) * t), j = y * W + x; if (z < depth[j]) { depth[j] = z; shade[j] = bright; } }
    }
  }
  return { depth, shade };
}

const thin = await parsePack(new Uint8Array(fs.readFileSync(A + 'period/light.pack'))); let bad = 0;
for (const car of ['delta', 'coupe', 'field']) {
  const p = await parsePack(new Uint8Array(fs.readFileSync(`${A}${car}/cabin.pack`))), vb = await p.bytes('vb'), ib = new Uint32Array((await p.bytes('ib')).slice().buffer), v = new DataView(vb.buffer, vb.byteOffset, vb.byteLength), less = new Uint32Array((await thin.bytes(car)).slice().buffer), full = [], few = [];
  if (thin.meta[car].points !== vb.length / 20) { bad++; console.log(car, 'BAD: other points, run pipeline/cars80/light.ts again'); continue; }
  for (const n of p.meta.nodes) for (const d of n.draws) {
    if (d.lod || d.kind === 'glass') continue; const at = i => [0, 1, 2].map(k => n.lo[k] + n.size[k] * v.getUint16(i * 20 + k * 2, true) / 65535), list = (ix, first, count, out) => { for (let t = first; t < first + count; t += 3) out.push([at(ix[t]), at(ix[t + 1]), at(ix[t + 2])]); }, q = thin.meta[car].draws.find(q => q.node === n.name && q.kind === d.kind && q.draw === d.first);
    list(ib, d.first, d.count, full); if (q?.count) list(less, q.first, q.count, few); else list(ib, d.first, d.count, few);
  }
  for (const name in VIEWS) {
    const a = draw(full, VIEWS[name]), b = draw(few, VIEWS[name]), off = a.depth.map((z, i) => Math.abs(z - b.depth[i]) > .006 ? 1 : 0); let spots = 0;
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; if (off[i] && [-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1].every(o => off[i + o])) spots++; }
    if (spots > LIMIT) bad++; console.log(car.padEnd(6), name.padEnd(6), spots > LIMIT ? 'BAD' : 'ok ', spots, 'pixels inside spots', `(${full.length} -> ${few.length} triangles)`);
    if (OUT) { const o = Buffer.alloc(W * H * 3); for (let i = 0; i < W * H; i++) { const g = b.depth[i] > 1e8 ? 20 : b.shade[i] * 235; o[i * 3] = off[i] ? 255 : g; o[i * 3 + 1] = o[i * 3 + 2] = off[i] ? 0 : g; } fs.writeFileSync(`${OUT}/${car}-${name}.ppm`, Buffer.concat([Buffer.from(`P6 ${W} ${H} 255\n`), o])); }
  }
}
console.log(bad ? `${bad} BAD` : 'thin cabin fits'); process.exitCode = bad ? 1 : 0;
