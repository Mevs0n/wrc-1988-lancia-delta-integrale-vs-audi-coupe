// Prepares the data files of a build: list with sizes and fingerprints for src/app/files.ts (real progress, lasting cache), large files cut into pieces because many web hosts refuse files above 25 MB.
//   node tools/manifest.mjs [dist/assets] [drop=folder,folder]      part of `npm run build`      drop = folders that are only for tests
// It changes and deletes files, therefore it works only in a folder "dist". Files in public/ stay as they are.
import fs from 'fs'; import path from 'path'; import crypto from 'crypto';
const args = process.argv.slice(2), root = path.resolve(args.find(a => !a.includes('=')) || 'dist/assets'), drop = (args.find(a => a.startsWith('drop=')) || '').slice(5).split(',').filter(n => /^\w+$/.test(n));
const LARGE = 20e6, PART = 1 << 24, SKIP = [/(^|\/)\./, /^manifest\.json$/, /\.(md|txt|map)$/], files = []; let gone = 0;
// the car of the original game: no seat of the championship has it, the pipeline still takes its cabin apart to make the ones of 1988. Its driver, gloves and the rest of the wheel are used by every car and stay
const OLD = [/^car\/(cabin|exterior|pano|ground_ao)[._]/, /^car\/wheel(\.pack|_(base|nrm|fill|prt\d)\.avif)$/, /^car\/driver_base\.avif$/, /^car\/period\/cabin[._]/]; let old = 0;
// and its road: no stage is driven on it (test/season.test.ts), src/world/roads.ts sends every other road to a folder of its own (OWN there). Pictures of ground and boards in stage/ belong to all roads and stay
OLD.push(/^stage\/(track|road|land|scatter|litter|props|light|run)\.pack$/, /^stage\/ground_light\.avif$/, /^(sun|sky)\//);
if (path.basename(path.dirname(root)) !== 'dist' || !fs.existsSync(root)) { console.error('not the data folder of a build:', root); process.exit(1); }
for (const n of drop) fs.rmSync(path.join(root, n), { recursive: true, force: true });
const walk = d => { for (const n of fs.readdirSync(d).sort()) {
  const f = path.join(d, n), rel = path.relative(root, f).split(path.sep).join('/'); if (fs.statSync(f).isDirectory()) { walk(f); continue; } if (OLD.some(r => r.test(rel))) { old += fs.statSync(f).size; fs.rmSync(f); continue; } if (SKIP.some(r => r.test(rel))) { fs.rmSync(f); gone++; continue; } if (/\.\d+$/.test(n)) { console.error('already cut into pieces, build again:', rel); process.exit(1); }
  const b = fs.readFileSync(f), item = { path: rel, bytes: b.length, hash: crypto.createHash('sha256').update(b).digest('hex').slice(0, 12) }; files.push(item);
  if (b.length > LARGE) { item.parts = Math.ceil(b.length / PART); for (let i = 0; i < item.parts; i++) fs.writeFileSync(`${f}.${i}`, b.subarray(i * PART, (i + 1) * PART)); fs.rmSync(f); }
} };
walk(root); fs.writeFileSync(path.join(root, 'manifest.json'), JSON.stringify({ part: PART, files })); const cut = files.filter(f => f.parts); console.log(`${files.length} files, ${(files.reduce((s, f) => s + f.bytes, 0) / 1e6).toFixed(1)} MB${cut.length ? ', in pieces: ' + cut.map(f => `${f.path} (${f.parts})`).join(', ') : ''}${gone ? `, ${gone} left out` : ''}`);
