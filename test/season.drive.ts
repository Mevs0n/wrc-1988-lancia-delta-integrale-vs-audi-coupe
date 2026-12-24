/** The computer drives a whole season through the real game: every stage of every rally, with the clock, the splits against the fastest rival and the way back to the menu.   node test/season.drive.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { loadTrack, onRoad } from './physics.lib.ts';
import { Game } from '../src/game/game.ts';
import { RALLIES } from '../src/season/data.ts';
import { Season } from '../src/season/season.ts';

let bad = 0; const test = (what: string, ok: boolean, more: unknown = '') => { if (!ok) { bad++; console.log('WRONG', what, more); } }, store = new Map(); globalThis.localStorage = { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: k => store.delete(k) };
const roads = {}; for (const id of ['film', 'cropton', 'langan', 'turini', 'evisa', 'tarzan', 'condor', 'leustu', 'fafe', 'finntorp', 'wedekind', 'motu', 'radicofani', 'lagoa', 'suswa', 'befiat']) { const base = await loadTrack(id); roads[id] = { base, g: new Game(base) }; }
const S = Season.start('lancia', 1, 'Computer', 1988), same = new Map();
while (!S.done) {
  const r = S.at, k = S.stage, c = S.course(), what = `${RALLIES[r].name} ${k + 1}`, road = RALLIES[r].stages[k].road ?? 'film', { base, g } = roads[road], id = `${road} ${c.cover} ${c.back}`; onRoad(road); g.setCourse(c); test(`${what}: the track lies the right way`, (g.track.sample(100).x === base.sample(100).x) !== c.back);
  let time = same.get(id); if (!time) {
    g.demo(); let t = 0; while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; const a = g.shown, p = base.project(g.car.x, g.car.y, a.s); if (Math.abs(p.s - a.s) > 1.5) { test(`${what}: the picture has the car at its place`, false, [p.s, a.s]); break; } }
    const q = g.hud.result; test(`${what}: comes to the finish`, !!q, g.car.s); if (!q) break; time = q.time; same.set(id, time); test(`${what}: three splits against the rival`, g.hud.splits.length === 3 && g.hud.splits.every(s => s.delta !== null)); test(`${what}: compared with the fastest rival`, Math.abs(q.previousBest - c.target.time) < 1e-9 && !q.best && !q.record); test(`${what}: no penalties`, q.penalties === 0, q.penalties);
  }
  g.toMenu(); test(`${what}: the menu has the road of the film`, g.track === base && !g.course); S.finish(time);
}
test('nothing went to the best times', ![...store.keys()].some(k => /best|times|ghost/.test(k)), [...store.keys()]); const T = S.standings(); console.log(T.drivers.slice(0, 6).map(s => `${s.place}. ${s.name} ${s.points}`).join(', '), '|', T.makes.slice(0, 4).map(s => `${s.name} ${s.points}`).join(', ')); console.log(bad ? `${bad} WRONG` : `${S.save.runs.flat().length} stages, all well`); if (bad) process.exit(1);
