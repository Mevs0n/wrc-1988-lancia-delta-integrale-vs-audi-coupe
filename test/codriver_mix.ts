/** A drive to listen to: the real sound of the car, driven by the computer, and the co-driver in it. Without picture and browser.
 *    node test/codriver_mix.ts out [road=leustu] [back=1] [cover=gravel] [seconds=60] [car=delta] [mad=20 (from this second on somebody drives who only knows the throttle)] [till=22 (and until then)] [jerk=1 (and pulls the wheel once)]       writes out.wav (the car), out.json (what is said from when to when, and why it ends) and out.txt (the same to read, with speed, way to the next corner and the hardest blow of the last half second); pipeline/codriver/mix.py puts both together */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs';
import { loadTrack } from './physics.lib.ts';
import { loadSound, writeWav } from './audio_render.ts';
import { parsePack } from '../src/core/pack.ts';
import { BEEPS, Controls, Ears } from '../src/audio/controls.ts';
import { BLOCK, SR } from '../src/audio/dsp.ts';
import { Synth } from '../src/audio/synth.ts';
import { CoDriver } from '../src/game/codriver.ts';
import { timeline, faults } from './codriver.lib.ts';
import { Game } from '../src/game/game.ts';
import { CAR, useCar } from '../src/physics/params.ts';

const out = process.argv[2], o = Object.fromEntries(process.argv.slice(3).map(a => a.split('='))), A = new URL('../public/assets/audio/', import.meta.url), meta = parsePack(new Uint8Array(fs.readFileSync(o.pack ?? new URL('codriver.pack', A)))).meta, sec = meta.seconds, breaks = meta.breaks ?? {};
useCar(o.car ?? 'delta'); const data = await loadSound(new URL('audio.pack', A)), track = await loadTrack(o.road ?? 'leustu'), g = new Game(track); g.counts = false; g.setCourse({ back: o.back === '1', cover: o.cover ?? 'gravel', sky: 'clear', target: { time: 66, splits: [17, 33, 50] } }); g.demo(); g.camera = 'cockpit';
const S = new Synth(data, { cylinders: CAR.cylinders, turbo: CAR.turbo, flat: CAR.flat, inline: CAR.inline }), C = new Controls(), ears = new Ears(), D = new CoDriver(sec, breaks), n = Math.ceil(+(o.seconds ?? 60) * SR / BLOCK) * BLOCK, L = new Float32Array(n), R = new Float32Array(n), l = new Float32Array(BLOCK), r = new Float32Array(BLOCK), said = [], blows = [];
C.open = data.arrays.open.data; C.openStep = data.meta.openStep; C.patch = data.arrays.patch.data; let frame = 0, time = 0, count = -1, phase = '';
for (let i = 0; i < n; i += BLOCK) {
  while (frame / 60 <= i / SR) {
    frame++; const now = frame / 60, mad = o.mad && now > +o.mad && now < +(o.till ?? 1e9); if (o.mad) { g.auto = !mad; if (mad) g.input.down.add('ArrowUp'); else g.input.down.clear(); if (mad && o.jerk && now > +o.mad + 2 && now < +o.mad + 2.5) g.input.down.add('ArrowLeft'); else g.input.down.delete('ArrowLeft'); } g.update(1 / 60); const h = g.hud; C.volumes = [.8, 1, 1]; C.update(g.car, g.events, g.weather, ears.look('cockpit', g.view.matrix, g.car, 1 / 60), 1 / 60); time += 1 / 60; S.post(C.row.slice(), Float32Array.from(C.events), time); C.events.length = 0;
    if (h.phase === 'countdown') { const k = Math.ceil(h.countdown); if (k !== count) S.beep(k > 0 ? BEEPS.count : BEEPS.go); count = k; } else if (h.phase === 'finish' && phase === 'drive') S.beep(BEEPS.finish); phase = h.phase;
    const c = D.update(g.eye, 1 / 60); for (const q of g.events) if (q.type === 'hit') blows.push([i / SR, q.strength]);
    if (c) { const next = g.notes.find(n => n.grade && n.s0 > g.car.s); said.push({ t: i / SR, ...c, kmh: Math.round(Math.abs(g.car.speed) * 3.6), corner: next ? Math.round(next.s0 - g.car.s) : null, note: next?.text ?? '', blow: +Math.max(0, ...blows.filter(q => q[0] > i / SR - .5).map(q => q[1])).toFixed(2), roll: Math.round(Math.abs(g.car.roll) * 57.3), off: !!g.hud.offRoad }); }
  }
  S.render(l, r); L.set(l, i); R.set(r, i);
}
const T = timeline(said, sec); writeWav(out + '.wav', L, R); fs.writeFileSync(out + '.json', JSON.stringify(T));
const text = T.map(q => `${q.start.toFixed(2).padStart(6)} – ${q.end.toFixed(2).padStart(6)} s  ${q.clip.padEnd(12)} ${String(q.kmh).padStart(3)} km/h  ${q.corner ?? '-'} m to "${q.note}"  blow ${q.blow}  roll ${q.roll}°${q.off ? '  off the road' : ''}  ${q.why}`).join('\n'); fs.writeFileSync(out + '.txt', text + '\n'); console.log(text); for (const f of faults(T, sec, breaks)) console.log('BAD', f);
