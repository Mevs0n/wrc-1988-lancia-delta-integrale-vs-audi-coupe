/** The cars of the eighties: figures of each, and the computer drives each of them over the whole stage.   node test/cars.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts'; import { Track } from '../src/world/track.ts'; import { Game } from '../src/game/game.ts'; import { fingerprint } from '../src/game/record.ts'; import { DEFAULT_SETTINGS } from '../src/types.ts'; import { CAR, CAR_IDS, useCar } from '../src/physics/params.ts';
const only = process.argv.slice(2), POWER = { hf4wd: 265, coupe: 200, sierra: 300, xr4x4: 220, m3: 285, mazda: 250, celica: 295, supra: 295, golf: 185, kadett: 205, renault: 185, nissan: 230, subaru: 200, delta: 285, quattro: 345, varg: 367 };
const dir = path.join(import.meta.dirname, '../public/assets/stage/'), read = (f: string) => parsePack(new Uint8Array(fs.readFileSync(dir + f)), f), boards = new Set<number>(); let bad = 0;
const ok = (what: string, value: number, lo: number, hi: number) => { const good = value >= lo && value <= hi; if (!good) bad++; console.log(good ? '  ok  ' : '  BAD ', what.padEnd(34), value.toFixed(2), `(${lo} … ${hi})`); };
for (const id of CAR_IDS) {
  if (only.length && !only.includes(id)) continue;
  useCar(id); console.log(id); const track = await Track.from(read('track.pack'), read('run.pack')), hp = Math.max(...Array.from({ length: 80 }, (_, i) => { const r = 1000 + i * 100, q = r / 1000, k = q | 0; return r > CAR.limiter ? 0 : (CAR.torque[k] + ((CAR.torque[k + 1] ?? 0) - CAR.torque[k]) * (q - k)) * r / 9549 * 1.3596; }));
  boards.add(fingerprint(track)); ok('mass, kg', CAR.bodyMass + 4 * CAR.cornerMass, 900, 1350); ok('power, hp', hp, POWER[id] * .96, POWER[id] * 1.04); const g: any = new Game(track, null, { ...DEFAULT_SETTINGS, car: id }); g.counts = false; g.start(); g.auto = true; let t = 0, off = 0, hundred = 0, top = 0;
  while (t < 150 && g.phase !== 'finish') { g.update(1 / 60); t += 1 / 60; if (g.phase === 'drive') { if (!hundred && g.car.speed > 27.8) hundred = g.hud.time; top = Math.max(top, g.car.speed * 3.6); off = Math.max(off, Math.abs(g.car.d)); } }
  ok('0-100 km/h, s', hundred, 2.5, 11); ok('top speed of the drive, km/h', top, 100, 170); ok('stage time of the computer, s', g.hud.result?.time ?? 999, 45, 75); ok('penalties, s', g.hud.result?.penalties ?? 99, 0, 0); ok('furthest from the middle, m', off, 0, 4);
}
ok('tables of times, one per car', boards.size, only.length || CAR_IDS.length, only.length || CAR_IDS.length); console.log(bad ? bad + ' BAD' : 'all fine'); process.exit(bad ? 1 : 0);
