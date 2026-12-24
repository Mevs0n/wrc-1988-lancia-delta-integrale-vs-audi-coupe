/** Every road made from a map has its low plants seated on the ground (pipeline/tracks/settle.py): without that the ground cuts the tufts at the edge of the road into wedges and strips.   node test/seated.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { readdirSync, readFileSync, existsSync } from 'node:fs';
const LOW = new Set(['meadow', 'hay', 'moss', 'heather', 'torga', 'cushion', 'berry', 'fern', 'bracken', 'brake', 'grass_short', 'grass_tall', 'sedge', 'log', 'stick']), OLD = new Set(['stage']), root = new URL('../public/assets/', import.meta.url); let wrong = 0;
for (const road of readdirSync(root)) {
  const f = new URL(`${road}/scatter.pack`, root); if (OLD.has(road) || !existsSync(f)) continue;
  const d = readFileSync(f), m = JSON.parse(d.subarray(8, 8 + d.readUInt32LE(4)).toString()).meta, loose = m.classes.filter((c: { name: string; count: number; seated?: boolean }) => LOW.has(c.name) && c.count && !c.seated).map((c: { name: string }) => c.name);
  console.log(road.padEnd(12), loose.length ? 'WRONG, not seated: ' + loose.join(' ') : 'seated'); if (loose.length) wrong++;
}
process.exit(wrong ? 1 : 0);
