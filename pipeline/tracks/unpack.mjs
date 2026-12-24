// A finished pack back to plain arrays that pipeline/lib/pack.py can read.   node unpack.mjs in.pack out.pack
import fs from 'fs'; import { parsePack } from '../../src/core/pack.ts';
const [, , src, dst] = process.argv, p = parsePack(new Uint8Array(fs.readFileSync(src))), t = {}, blobs = []; let off = 0;
for (const [k, e] of Object.entries(p.entries)) { const b = Buffer.from(await p.bytes(k)), pad = Buffer.alloc((8 - b.length % 8) % 8); t[k] = { dtype: e.dtype, shape: e.shape, offset: off, rawBytes: b.length, codec: 'raw', bytes: b.length }; blobs.push(b, pad); off += b.length + pad.length; }
let j = Buffer.from(JSON.stringify({ meta: p.meta, arrays: t })); j = Buffer.concat([j, Buffer.alloc((8 - (8 + j.length) % 8) % 8, 32)]); const head = Buffer.alloc(8); head.write('VPK1', 'latin1'); head.writeUInt32LE(j.length, 4); fs.writeFileSync(dst, Buffer.concat([head, j, ...blobs]));
