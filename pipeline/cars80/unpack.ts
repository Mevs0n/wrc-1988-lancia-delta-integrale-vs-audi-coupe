/** Packs that squeeze.mjs has written, as raw packs again, so that Python can read them: node pipeline/cars80/unpack.ts in.pack out.raw.pack */
import fs from 'node:fs';
import { parsePack } from '../../src/core/pack.ts';

const [, , src, dst] = process.argv, p = await parsePack(new Uint8Array(fs.readFileSync(src))), blobs: Buffer[] = [], arrays: Record<string, unknown> = {}; let at = 0;
for (const [k, e] of Object.entries(p.entries)) { const b = Buffer.from(await p.bytes(k)), pad = Buffer.alloc((8 - b.length % 8) % 8); arrays[k] = { dtype: e.dtype, shape: e.shape, offset: at, bytes: b.length, codec: 'raw' }; blobs.push(b, pad); at += b.length + pad.length; }
let j = Buffer.from(JSON.stringify({ meta: p.meta, arrays })); j = Buffer.concat([j, Buffer.alloc((8 - (8 + j.length) % 8) % 8, 32)]); const head = Buffer.alloc(8); head.write('VPK1', 'latin1'); head.writeUInt32LE(j.length, 4); fs.writeFileSync(dst, Buffer.concat([head, j, ...blobs]));
