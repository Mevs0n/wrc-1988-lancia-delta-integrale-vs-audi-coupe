/** Do the arrow boards of the roads made from maps point where the road goes, in both directions, and does the driver see only those that are meant for him?   node test/arrows.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { paceNotes } from '../src/game/stage.ts';
import { RALLIES } from '../src/season/data.ts';
import { lay } from '../src/world/laid.ts';
import { ROADS } from '../src/world/roads.ts';
import { loadTrack, onRoad } from './physics.lib.ts';

const REACH = 40, SIGHT = 60; let bad = 0; const test = (what: string, good: boolean, more: unknown = '') => { console.log(good ? '  ok  ' : ' WRONG', what, more); if (!good) bad++; };
for (const road of Object.values(ROADS).filter(r => r.folder)) {
  const base = await loadTrack(road.id); onRoad(road.id); const props = parsePack(new Uint8Array(fs.readFileSync(path.join(import.meta.dirname, '../public/assets', road.folder, 'props.pack'))), 'props'), P = await props.get('pieces'), W = props.shape('pieces')[1], type = props.meta.pieceTypes.indexOf('board'), arrows = base.meta.arrows ?? [], at = { s: 0, d: 0 };
  test(`${road.id}: every board is in the list`, base.solids.filter(q => q.type === 'board').length === arrows.length, arrows.length);
  for (const back of [false, true]) {
    const T = lay(base, back, 'frost'), way = back ? 'back' : 'there', notes = paceNotes(T).filter(n => n.grade), seen = arrows.filter(a => !!a[3] === back);
    for (const [s0, d0, side] of seen) {
      const s = back ? T.length - s0 : s0, d = back ? -d0 : d0, bend = notes.find(n => n.s1 > s && n.s0 < s + REACH), what = `${road.id} ${way}, ${s0} m`;
      test(`${what}: points ${side < 0 ? 'left' : 'right'} like the bend`, bend?.side === side, bend?.text); test(`${what}: stands on the outside`, Math.sign(d) === -side);
      let face = NaN; for (let i = 0; i < P.length / W; i++) if (P[i * W + 4] === type) { base.project(P[i * W], P[i * W + 1], NaN, at); if (Math.abs(at.s - s0) < .5 && Math.sign(at.d) === Math.sign(d0)) face = P[i * W + 9] * Math.cos(T.sample(s).heading) - P[i * W + 10] * Math.sin(T.sample(s).heading); }
      test(`${what}: its face looks at the driver`, face > .9, face.toFixed(2)); const near = base.toWorld(s0, d0); test(`${what}: is there`, T.solidsNear(near.x, near.y, .5).some(q => q.type === 'board'));
    }
    const boards = T.solids.filter((q, i) => { if (q.type !== 'board') return false; T.project(q.x, q.y, NaN, at); return T.solidsNear(q.x, q.y, .3).some(o => o.index === i); }); test(`${road.id} ${way}: no others`, boards.length === seen.length, boards.length);
    // where a rally without pace notes comes past
    if (RALLIES.some(R => R.notes === false && R.stages.some(S => S.road === road.id))) for (const n of notes.filter(n => n.grade <= 2)) test(`${road.id} ${way}: ${n.text} at ${n.s0} m has an arrow`, seen.some(a => { const s = back ? T.length - a[0] : a[0]; return a[2] === n.side && s > n.s0 - SIGHT && s < n.s1; }));
  }
}
console.log(bad ? `${bad} WRONG` : 'all well'); if (bad) process.exit(1);
