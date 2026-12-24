/** How long the stages of the season take: the computer driver and simulated people on every ground, both ways. The base times in src/season/data.ts come from here.
 *    node test/season.times.ts [n=12] [car=varg|delta|quattro] [road=film|cropton|langan|turini|evisa|tarzan|condor|leustu|fafe|finntorp|wedekind|motu|radicofani|lagoa|suswa|befiat] [power=1] [firm=1] [cover=thin]      n = people of each level per stage */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { loadTrack } from './physics.lib.ts';
import { LEVELS, play, Road } from './feel.people.ts';
import { useCar } from '../src/physics/params.ts';
import { Game } from '../src/game/game.ts';
import { gripOf, lay } from '../src/world/laid.ts';

const ALL = ['wet', 'dry', 'gravel', 'mud', 'stones', 'ice', 'frost', 'patches', 'thin', 'snow'];
if (!isMainThread) {
  const { cover, back, n, car, power, on, firm } = workerData; useCar(car); const base = await loadTrack(on), out: any = { cover, back }, g = new Game(base); g.counts = false; g.setCourse({ back, cover, sky: 'cloudy', target: null, power, firm }); g.demo();
  let t = 0; while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; } const r = g.hud.result; out.ai = r ? r.time : NaN; out.pen = r?.penalties; out.splits = r?.splits.map(x => (x / r.time).toFixed(3)).join(' '); for (let k = 0; k < 60 * 20; k++) g.update(1 / 60); out.stop = `${g.car.s.toFixed(0)} m ${(g.car.speed * 3.6).toFixed(0)} km/h`;
  const T = lay(base, back, cover, firm), road = new Road(T), k = gripOf(cover) * firm, w = Math.sqrt(k);
  for (const L of LEVELS) { const M = { ...L, dare: L.dare.map(x => x * k), stop: L.stop.map(x => x * k), top: L.top.map(x => x * w) }, runs = Array.from({ length: n }, (_, i) => play(T, road, M, i + 1)), done = runs.filter(q => q.done).map(q => q.time).sort((a, b) => a - b); out[L.name] = `${done.length}/${n} best ${done[0]?.toFixed(1)} mid ${done[done.length >> 1]?.toFixed(1)} R ${(runs.reduce((a, q) => a + q.resets, 0) / n).toFixed(1)}`; }
  parentPort!.postMessage(out);
} else {
  const n = +(process.argv.find(a => a.startsWith('n='))?.slice(2) ?? 12), car = process.argv.find(a => a.startsWith('car='))?.slice(4) ?? 'varg', power = +(process.argv.find(a => a.startsWith('power='))?.slice(6) ?? 1), on = process.argv.find(a => a.startsWith('road='))?.slice(5) ?? 'film', firm = +(process.argv.find(a => a.startsWith('firm='))?.slice(5) ?? 1), one = process.argv.find(a => a.startsWith('cover='))?.slice(6), COVERS = one ? [one] : on === 'film' ? ALL : on === 'langan' ? ['wet', 'dry'] : on === 'turini' ? ['dry', 'patches', 'wet'] : ['gravel', 'ice', 'frost', 'snow'], jobs = COVERS.flatMap(cover => [false, true].map(back => ({ cover, back, n, car, power, on, firm }))), rows: any[] = [];
  await Promise.all([0, 1, 2, 3].map(async () => { for (let j; (j = jobs.shift());) rows.push(await new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: j }); w.on('message', ok); w.on('error', no); })); }));
  for (const c of COVERS) for (const b of [false, true]) { const r = rows.find(q => q.cover === c && q.back === b); console.log(`${c.padEnd(6)} ${b ? 'back ' : 'there'} computer ${r.ai.toFixed(1)} s, +${r.pen}, splits ${r.splits}, stands at ${r.stop} | ${LEVELS.map(l => `${l.name} ${r[l.name]}`).join(' | ')}`); }
}
