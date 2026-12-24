// The way back from squeeze.mjs: a pack whose arrays lie there raw again, for pack.py.
//   node pipeline/lib/unsqueeze.mjs in.pack out.pack
import fs from 'fs'; import zlib from 'zlib'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
await MeshoptDecoder.ready;
const [, , src, dst] = process.argv, d = fs.readFileSync(src), n = d.readUInt32LE(4), h = JSON.parse(d.toString('utf8', 8, 8 + n)), base = 8 + n, blobs = []; let off = 0;
for (const [k, e] of Object.entries(h.arrays)) {
  let a = d.subarray(base + e.offset, base + e.offset + e.bytes); if (e.codec !== 'raw') a = zlib.gunzipSync(a);
  if (e.codec === 'mvgz' || e.codec === 'migz') { const out = new Uint8Array(e.count * e.stride); (e.codec === 'mvgz' ? MeshoptDecoder.decodeVertexBuffer : MeshoptDecoder.decodeIndexBuffer)(out, e.count, e.stride, new Uint8Array(a)); a = Buffer.from(out); }
  const pad = Buffer.alloc((8 - a.length % 8) % 8); Object.assign(e, { codec: 'raw', offset: off, bytes: a.length }); delete e.count; delete e.stride; blobs.push(a, pad); off += a.length + pad.length;
}
let j = Buffer.from(JSON.stringify(h)); j = Buffer.concat([j, Buffer.alloc((8 - (8 + j.length) % 8) % 8, 32)]); const head = Buffer.alloc(8); head.write('VPK1', 'latin1'); head.writeUInt32LE(j.length, 4); fs.writeFileSync(dst, Buffer.concat([head, j, ...blobs]));
