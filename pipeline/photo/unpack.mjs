// The arrays and the description of veg.pack as plain files, for cards.py:  node pipeline/photo/unpack.mjs OLD_VEG.pack WORK
import fs from 'fs'; import zlib from 'zlib'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
await MeshoptDecoder.ready; const [, , src, to] = process.argv, d = fs.readFileSync(src), n = d.readUInt32LE(4), h = JSON.parse(d.toString('utf8', 8, 8 + n)); fs.mkdirSync(to, { recursive: true }); fs.writeFileSync(to + '/meta.json', JSON.stringify(h.meta));
for (const [k, e] of Object.entries(h.arrays)) {
  let b = d.subarray(8 + n + e.offset, 8 + n + e.offset + e.bytes); if (e.codec !== 'raw') b = zlib.gunzipSync(b);
  if (e.codec === 'mvgz') { const o = new Uint8Array(e.count * e.stride); MeshoptDecoder.decodeVertexBuffer(o, e.count, e.stride, b); b = o; } else if (e.codec === 'migz') { const o = new Uint8Array(e.count * e.stride); MeshoptDecoder.decodeIndexBuffer(o, e.count, e.stride, b); b = o; }
  fs.writeFileSync(`${to}/${k}.bin`, b);
}
