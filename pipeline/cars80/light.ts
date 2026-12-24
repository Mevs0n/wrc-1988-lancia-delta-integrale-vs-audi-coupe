/** The inside of the cars for weak computers: a second, thinner list of triangles over the same points for dashboards, driver, steering wheel and co-driver (level 2). Only indices, so that pictures, baked light and the poses of the hands stay as they are.
 *    node pipeline/cars80/light.ts out/light.raw.pack && node pipeline/lib/squeeze.mjs out/light.raw.pack public/assets/car/period/light.pack
 *  Run it again whenever one of the packs below has changed: src/render/car.ts compares the number of points and leaves out what does not fit. */
// @ts-nocheck – runs in Node
import fs from 'node:fs';
import { MeshoptSimplifier as M } from 'meshoptimizer/simplifier';
import { parsePack } from '../../src/core/pack.ts';

await M.ready; const A = new URL('../../public/assets/car/', import.meta.url).pathname, FILES = { driver: 'driver.pack', wheel: 'period/wheel.pack', mate: 'period/mate.pack', delta: 'delta/cabin.pack', coupe: 'coupe/cabin.pack', field: 'field/cabin.pack' };
/** Part of the triangles that stays, by node or set; what the player has right in front of the eyes keeps more. */
const SHARE = { hands: .34, cloth: .26, body: .22, head: .3, lead: .5, wheel: .42, delta: .46, coupe: .46, field: .46 };
/** Triangles that hang together, by place of their corners. */
function pieces(ix, pos) {
  const at = new Map(), up = [], root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, name = Array.from({ length: pos.length / 3 }, (_, i) => { const k = [0, 1, 2].map(q => Math.round(pos[i * 3 + q] * 2e4)).join(); if (!at.has(k)) { at.set(k, up.length); up.push(up.length); } return at.get(k); });
  for (let t = 0; t < ix.length; t += 3) { const a = root(name[ix[t]]); up[root(name[ix[t + 1]])] = a; up[root(name[ix[t + 2]])] = a; }
  const out = new Map(); for (let t = 0; t < ix.length; t += 3) { const a = root(name[ix[t]]); if (!out.has(a)) out.set(a, []); out.get(a).push(ix[t], ix[t + 1], ix[t + 2]); } return [...out.values()];
}
const meta = {}, arrays = {}, blobs = []; let at = 0;
for (const [set, file] of Object.entries(FILES)) {
  const p = await parsePack(new Uint8Array(fs.readFileSync(A + file))), vb = await p.bytes('vb'), i0 = await p.bytes('ib'), ib = new Uint32Array(i0.slice().buffer), v = new DataView(vb.buffer, vb.byteOffset, vb.byteLength), N = vb.length / 20, out = [], draws = []; let had = 0, has = 0;
  if (set === 'driver') { const cut = await (await parsePack(new Uint8Array(fs.readFileSync(A + 'period/cut.pack')))).get('driver'); for (let k = 0; k < cut.length; k += 2) ib.fill(0, cut[k] * 3, (cut[k] + cut[k + 1]) * 3); ib.set([142891, 142901, 142903], 166843 * 3); }
  for (const n of p.meta.nodes) for (const d of n.draws) {
    if (d.lod) continue; const idx = []; for (let t = d.first; t < d.first + d.count; t += 3) if (ib[t] !== ib[t + 1] && ib[t + 1] !== ib[t + 2]) idx.push(ib[t], ib[t + 1], ib[t + 2]); had += idx.length / 3;
    if (idx.length < 900 || !['opaque', 'visor', 'cutout'].includes(d.kind)) { draws.push({ node: n.name, draw: d.first, kind: d.kind }); has += idx.length / 3; continue; }          // small things keep the triangles they have
    const ids = [...new Set(idx)], of = new Map(ids.map((x, i) => [x, i])), pos = new Float32Array(ids.length * 3), att = new Float32Array(ids.length * 5);
    ids.forEach((i, j) => { for (let k = 0; k < 3; k++) pos[j * 3 + k] = n.lo[k] + n.size[k] * v.getUint16(i * 20 + k * 2, true) / 65535; att.set([v.getInt16(i * 20 + 8, true) / 32767, v.getInt16(i * 20 + 10, true) / 32767, v.getUint16(i * 20 + 16, true) / 65535, v.getUint16(i * 20 + 18, true) / 65535, 0], j * 5); });
    const part = set === 'mate' ? /mate_([a-z]+)/.exec(d.name)[1] : n.name, near = ['driver', 'mate'].includes(set) && ['head', 'cloth'].includes(part) ? 8 : 1.2;          // helmets and sleeves stand close to the camera on the back seat: an edge that leaves its patch of the picture shows the black between the patches as a chip
    const share = d.kind === 'visor' ? .12 : (SHARE[['driver', 'mate'].includes(set) && p.meta.nodes.length ? part : set] ?? .4) * (set === 'mate' ? 1.7 : 1), r = [];
    // piece by piece, each with a limit of its own: over the whole dashboard a watch face of 5 cm is small enough to be thrown away
    const all = new Uint32Array(idx.map(x => of.get(x))), whole = ['driver', 'wheel', 'mate'].includes(set);                    // people are one skin in many patches
    if (whole) { const [q] = M.simplifyWithAttributes(all, pos, 3, att, 5, [.25, .25, near * (set === 'mate' ? 2 : 1), near * (set === 'mate' ? 2 : 1), 0], null, Math.floor(idx.length / 3 * share) * 3, d.kind === 'visor' ? .004 : .005, ['ErrorAbsolute']); for (const i of q) r.push(i); } else for (const piece of pieces(all, pos)) {
      const lo = [9, 9, 9], hi = [-9, -9, -9]; for (const i of piece) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], pos[i * 3 + k]); hi[k] = Math.max(hi[k], pos[i * 3 + k]); } const size = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
      if (piece.length < 600) { for (const i of piece) r.push(i); continue; }
      const mine = [...new Set(piece)], to = new Map(mine.map((x, i) => [x, i])), p1 = new Float32Array(mine.length * 3), a1 = new Float32Array(mine.length * 5); mine.forEach((x, i) => { p1.set(pos.subarray(x * 3, x * 3 + 3), i * 3); a1.set(att.subarray(x * 5, x * 5 + 5), i * 5); });
      const [q] = M.simplifyWithAttributes(new Uint32Array(piece.map(x => to.get(x))), p1, 3, a1, 5, [.25, .25, 1.2, 1.2, 0], null, Math.floor(piece.length / 3 * share) * 3, Math.min(.0015, size * .01), ['ErrorAbsolute']); for (const i of q) r.push(mine[i]);
    }
    draws.push({ node: n.name, draw: d.first, kind: d.kind, first: out.length, count: r.length }); for (const j of r) out.push(ids[j]); has += r.length / 3; if (idx.length > 9000) console.log(set, n.name, d.kind, idx.length / 3, '->', r.length / 3);
  }
  const b = Buffer.from(new Uint32Array(out).buffer), pad = Buffer.alloc((8 - b.length % 8) % 8); arrays[set] = { dtype: 'u32', shape: [out.length], offset: at, bytes: b.length, codec: 'raw', hint: 'index' }; blobs.push(b, pad); at += b.length + pad.length; meta[set] = { points: N, draws }; console.log(set, had, '->', has, 'triangles');
}
let j = Buffer.from(JSON.stringify({ meta, arrays })); j = Buffer.concat([j, Buffer.alloc((8 - (8 + j.length) % 8) % 8, 32)]); const head = Buffer.alloc(8); head.write('VPK1', 'latin1'); head.writeUInt32LE(j.length, 4); fs.writeFileSync(process.argv[2], Buffer.concat([head, j, ...blobs]));
