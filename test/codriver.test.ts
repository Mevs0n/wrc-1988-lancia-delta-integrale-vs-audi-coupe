/** Does the co-driver read every corner in time? The computer drives all roads both ways. Prints BAD and ends with an error when he is late, silent or talks over himself.
 *    node test/codriver.test.ts [road=langan] [say=1 (prints every call)] [lines=lines.json (lengths are guessed from the text, before anything is recorded)] */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs';
import { loadTrack } from './physics.lib.ts';
import { parsePack } from '../src/core/pack.ts';
import { CoDriver } from '../src/game/codriver.ts';
import { faults, timeline } from './codriver.lib.ts';
import { Plan } from '../src/physics/ai.ts';
import { Game } from '../src/game/game.ts';
import { FINISH } from '../src/game/stage.ts';
import { ROADS } from '../src/world/roads.ts';

const o = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), file = new URL('../public/assets/audio/codriver.pack', import.meta.url), say = o.say === '1';
const meta = o.lines ? null : parsePack(new Uint8Array(fs.readFileSync(file))).meta, breaks = meta?.breaks ?? {}, sec = o.lines ? Object.fromEntries(JSON.parse(fs.readFileSync(o.lines, 'utf8')).map(l => [l.id, .3 + .24 * l.text.split(' ').length])) : meta.seconds;
let all = 0, bad = 0, calls = 0, screams = 0; const used = {};
for (const road of o.road ? [o.road] : Object.keys(ROADS).filter(r => r !== 'film')) { const base = await loadTrack(road); for (const back of [false, true]) {
  const g = new Game(base); g.counts = false; g.setCourse({ back, cover: 'gravel', sky: 'cloudy', target: { time: 66, splits: [17, 33, 50] } }); g.demo(); const D = new CoDriver(sec, breaks), rows = [], said = [], told = new Map(); let t = 0, end = 0;
  while (t < 200 && !(g.phase === 'finish' && t > end + 4)) { const was = D.told; g.update(1 / 60); t += 1 / 60; if (g.phase !== 'finish') end = t; const c = D.update(g.eye, 1 / 60); if (c) { rows.push({ t, ...c }); said.push([t, c.clip, g.car.s, c.cut !== undefined]); used[c.clip] = (used[c.clip] ?? 0) + 1; if (c.clip.startsWith('brake')) screams++; } for (let i = was; i < D.told; i++) if (c) { told.set(i, [g.car.s, t + sec[c.clip], c.clip]); } }
  // he has to be silent again before the corner begins; the first ones stand right behind the start line
  const N = g.notes, miss = N.map((n, i) => [n, i]).filter(([n, i]) => n.grade && n.s0 > 45 && n.s0 < FINISH && !told.has(i)); all += N.filter(n => n.grade && n.s0 > 45 && n.s0 < FINISH).length; bad += miss.length; calls += said.length;
  for (const f of faults(timeline(rows, sec), sec, breaks)) { console.log('BAD:', f); process.exitCode = 1; }
  if (say) for (const [a, clip, s, cut] of said) console.log(`${a.toFixed(1).padStart(6)} s  ${s.toFixed(0).padStart(5)} m  ${clip}${cut ? '  (cut)' : ''}`); console.log(`${road} ${back ? 'back ' : 'there'} ${said.length} calls, not read: ${miss.map(([n]) => `${n.s0 | 0} m ${n.text}`).join(', ') || 'none'}`);
} }
console.log(`${all - bad} of ${all} corners read, ${calls} calls, ${screams} times "brake"`); if (o.lines === undefined && bad > all * .08) { console.log('BAD: too many corners are not read'); process.exitCode = 1; }

// ---- somebody who only knows the throttle: he has to be warned, to hear what happened, and nobody may talk without end. Then a rally without pace notes, where only arrows are read
{ const base = await loadTrack('leustu'), drive = (course, keys, time) => { const g = new Game(base), D = new CoDriver(sec), said = []; g.counts = false; g.setCourse({ back: false, cover: 'gravel', sky: 'cloudy', target: null, ...course }); if (keys) g.start(); else g.demo(); for (let t = 0; t < time; t += 1 / 60) { if (keys && t > 5) for (const k of keys) g.input.down.add(k); if (keys && Math.abs(t - time * .7) < 1 / 120) g.input.queue.push('reset'); g.update(1 / 60); const c = D.update(g.eye, 1 / 60); if (c) said.push([t, c.clip]); } return said; };
  const blind = drive({ notes: false }, null, 70), mad = drive({}, ['ArrowUp'], 60), has = (L, k) => L.some(q => q[1].startsWith(k)), show = L => L.map(([t, c]) => `${t.toFixed(1)} ${c}`).join(' | '); console.log('only throttle:', show(mad)); console.log('no pace notes:', show(blind));
  for (const [ok, what] of [[has(mad, 'terror') || has(mad, 'crash') || has(mad, 'off') || has(mad, 'hit'), 'nothing said about leaving the road'], [has(mad, 'reset'), 'nothing said after the key R'], [has(blind, 'arrow'), 'no arrow read without pace notes'], [!blind.some(q => /^>?[1-6][LR]/.test(q[1])), 'corners read in a rally without pace notes'], [mad.length < 40, 'talks without end']]) if (!ok && !o.road) { console.log('BAD:', what); process.exitCode = 1; } }

// ---- crashes: Michal heard him break off and talk over himself (2026-12-23). From some second on somebody drives who only knows the throttle and once pulls the wheel. One voice, whole words, breath, one scream and one sentence for one accident
if (!o.lines) { let runs = 0, wrong = 0, cuts = 0, screams = 0; const D = Object.keys(ROADS).filter(r => r !== 'film' && (!o.road || r === o.road));
  for (const road of D) { const base = await loadTrack(road); for (const back of [false, true]) for (const mad of [9, 12, 16, 20, 25, 31]) for (const jerk of [false, true]) {
    const g = new Game(base), D = new CoDriver(sec, breaks), said = []; g.counts = false; g.setCourse({ back, cover: 'gravel', sky: 'cloudy', target: { time: 66, splits: [17, 33, 50] } }); g.demo();
    for (let t = 0; t < mad + 30; t += 1 / 60) { if (t > mad) { g.auto = false; g.input.down.add('ArrowUp'); if (jerk && t > mad + 2 && t < mad + 2.5) g.input.down.add('ArrowLeft'); else g.input.down.delete('ArrowLeft'); } g.update(1 / 60); const c = D.update(g.eye, 1 / 60); if (c) said.push({ t, ...c }); }
    const T = timeline(said, sec), F = faults(T, sec, breaks); runs++; wrong += F.length; cuts += T.filter(q => q.cut !== undefined).length; screams += T.filter(q => /^(terror|crash)/.test(q.clip)).length; for (const f of F) console.log('BAD:', road, back ? 'back' : 'there', mad, jerk ? 'jerk' : '', f);
  } }
  console.log(`${runs} drives with a crash: ${screams} screams, ${cuts} times broken off after a word, ${wrong} faults`); if (wrong) process.exitCode = 1; }

// ---- does he see it coming? (Michal, 2026-12-24: he has to foresee, but on the very edge.) A driver who follows the road with his foot down, and brakes with all he has HEARD seconds after the first sound of "Slow down!", gets round in a good third of the cases (it is the very last moment; warned earlier more would, but then he shouts at everybody); the computer, who brakes in time, hears it hardly ever; and a corner has been read before the edge comes
if (!o.lines) { const HEARD = .4; let warned = 0, made = 0, calm = 0, drives = 0, read = 0, early = 0;
  for (const road of Object.keys(ROADS).filter(r => r !== 'film' && (!o.road || r === o.road))) { const base = await loadTrack(road); for (const back of [false, true]) for (const mad of [1e9, 9, 16, 23, 30, 37, 44, 51, 58]) {
    const g = new Game(base), D = new CoDriver(sec, breaks); g.counts = false; g.setCourse({ back, cover: 'gravel', sky: 'cloudy', target: null }); g.demo(); const ai = g.ai.step.bind(g.ai); let on = false, stop = 1e9, end = 0; const over = {};
    g.ai.step = () => { const c = ai(); if (on) { c.throttle = 1; c.brake = c.handbrake = c.clutch = 0; } return c; }; if (mad > 1e8) drives++;
    for (let t = 0; t < Math.min(mad + 20, 85); t += 1 / 60) {
      on = t > mad && t < stop; g.update(1 / 60); const e = g.eye, v = g.car.speed, c = D.update(e, 1 / 60), off = g.hud.offRoad || g.events.some(q => q.type === 'hit' && q.strength > .2); if (c && /^>?[1-6][LR]/.test(c.clip)) over[D.told - 1] ??= t + sec[c.clip];
      if (mad > 1e8) { if (c?.clip.startsWith('brake')) calm++; continue; }
      if (on && stop > 1e8 && c?.clip.startsWith('brake')) { warned++; stop = t + c.wait + HEARD; const n = g.notes.findIndex(q => q.grade && q.s0 > g.car.s + .2 * v); end = n < 0 ? 1e9 : g.notes[n].s1; if (n >= 0 && t > mad + 3) { read++; if (over[n] <= t) early++; } }
      if (t > mad && off) break; if (stop < 1e8 && g.car.s > end) { made++; break; }
    }
  } }
  console.log(`"Slow down!": ${made} of ${warned} times the corner could still be driven; ${calm} times in ${drives} drives of somebody who brakes in time; the corner was read before it ${early} of ${read} times`);
  if (!o.road && (made < .3 * warned || calm > .1 * drives || early < .8 * read)) { console.log('BAD: he does not see it coming, or warns without need'); process.exitCode = 1; } }

// ---- a real player drives harder than the computer: on the keys, foot down or on the brake and nothing between, near the limit, over it, off the road now and then. In build 15 he heard "Slow down!" seven to nine times a minute (Michal, 2026-12-24: "nearly all the time"); now not even once in a whole drive on average, and never twice in a minute
if (!o.lines) { let total = 0, drives = 0, wrong = 0; const by = {};
  for (const road of Object.keys(ROADS).filter(r => r !== 'film' && (!o.road || r === o.road))) { const base = await loadTrack(road); for (const back of [false, true]) for (const [who, side, stop] of [['brisk', 7, 6.5], ['sharp', 8.5, 7.5], ['on the limit', 10, 8], ['over it', 12, 9]]) {
    const g = new Game(base), D = new CoDriver(sec, breaks), said = []; g.counts = false; g.setCourse({ back, cover: 'gravel', sky: 'cloudy', target: null }); g.demo(); const P = new Plan(g.track, { side: side * .78, push: 999, stop: stop * .78, top: 60 }), ai = g.ai.step.bind(g.ai); let now = 0, next = 0, foot = 1;
    g.ai.step = () => { const c = ai(); if (g.phase !== 'drive') return c; if (now >= next) { next = now + .12; const v = g.car.speed, w = P.speed(g.car.s + v * .15); foot = v > w + 1 ? -1 : v > w ? 0 : 1; } c.throttle = foot > 0 ? 1 : 0; c.brake = foot < 0 ? .8 : 0; return c; };
    for (let t = 0; t < 110 && g.phase !== 'finish'; t += 1 / 60) { now = t; g.update(1 / 60); const c = D.update(g.eye, 1 / 60); if (c) said.push({ t, ...c }); }
    const n = said.filter(q => q.clip.startsWith('brake')).length; total += n; drives++; (by[who] ??= []).push(n); for (const f of faults(timeline(said, sec), sec, breaks)) { wrong++; console.log('BAD:', road, back ? 'back' : 'there', who, f); }
  } }
  console.log(`hard drivers: "Slow down!" ${total} times in ${drives} drives (${Object.entries(by).map(([k, v]) => `${k} ${v.reduce((a, b) => a + b, 0)}`).join(', ')}), ${wrong} faults`); if (wrong || !o.road && total > .85 * drives) { console.log('BAD: he shouts too often'); process.exitCode = 1; } }
