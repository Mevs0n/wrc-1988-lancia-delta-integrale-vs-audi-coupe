/** The small game of the loading screen: node test/recce.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { LONGEST, Run, Trail } from '../src/ui/recce_run.ts';

let bad = 0; const check = (ok, what) => { console.log(ok ? 'ok   ' : 'WRONG', what); if (!ok) bad++; };
const median = a => a.slice().sort((x, y) => x - y)[a.length >> 1];

/** A hand that presses keys: decides every `react` seconds, and what it decides comes one decision later. It steers around sheep and logs. */
function drive(seed, react, seconds = 90, frame = () => 1 / 60) {
  const r = new Run(seed), news = {}; let t = 0, due = 0, key = 0, next = 0; while (!r.off && t < seconds) {
    if (t >= due) { due = t + react; key = next; const T = r.trail, d = 5 + r.speed * .42; let aim = T.x(r.y + d); const q = T.things.find(q => !q.hit && q.kind !== 'fan' && q.y > r.y + 1 && q.y < r.y + d + 8 && Math.abs(q.x - T.x(q.y)) < T.half(q.y) + 1); if (q) aim += (q.x > T.x(q.y) ? -1 : 1) * T.half(q.y) * .55; const e = Math.atan2(aim - r.x, d) - r.way - r.slip * .7; next = Math.abs(e) < .05 + react * .7 ? 0 : Math.sign(e); }
    const f = frame(); r.update(f, key); t += Math.min(f, LONGEST); for (const n of r.news.splice(0)) news[n.what] = (news[n.what] ?? 0) + 1;
  } return { t, score: r.score, news };
}
const seeds = Array.from({ length: 120 }, (_, i) => i * 7919 + 3);

const none = median(seeds.map(s => { const r = new Run(s); let t = 0; for (; t < 60 && !r.off; t += 1 / 60) r.update(1 / 60, 0); return t; })); check(none > 2 && none < 9, `hands off it soon ends (${none.toFixed(1)} s)`);
const quick = seeds.map(s => drive(s, .06)), usual = seeds.map(s => drive(s, .14)), slow = seeds.map(s => drive(s, .22)), T = a => median(a.map(q => q.t)), P = a => median(a.map(q => q.score)); console.log(`      quick, usual, slow hand: ${[quick, usual, slow].map(a => `${T(a).toFixed(0)} s, ${P(a)} points`).join('; ')}`);
check(T(quick) > 40, 'it can be driven'); check(T(slow) > 6 && T(slow) < T(usual) && P(slow) < P(usual) && P(usual) < P(quick) * 1.5, 'who reacts faster gets farther');
const all = {}; for (const q of quick.concat(usual)) for (const k in q.news) all[k] = (all[k] ?? 0) + q.news[k]; for (const k of ['bank', 'close', 'hit', 'sheep', 'jump', 'land', 'factor', 'crash']) check(all[k] > 0, `it happens: ${k} (${all[k]})`);
{ let n = 0; const stalls = T(seeds.map(s => drive(s, .06, 90, () => ++n % 90 ? 1 / 60 : 1.2))); check(stalls > T(quick) * .6, `a page that stands still for 1.2 s again and again throws nobody off the road (${stalls.toFixed(0)} s)`); }
check(seeds.every(s => { const a = new Run(s), b = new Run(s); a.update(5, 1); b.update(LONGEST, 1); return a.y <= b.y; }), 'a long gap counts as one short step');
{ const r = new Run(5); r.update(1 / 60, 0); r.chain = 500; r.factor = 4; const had = r.points; r.x = 99; r.update(1 / 60, 0); check(r.off && !r.chain && r.points < had + 5, 'in the trees the chain is lost'); }
{ const r = new Run(5); r.chain = 100; r.factor = 4; const had = r.points; for (let i = 0; i < 80 && r.chain; i++) r.update(1 / 60, 0); check(r.points >= had + 400, 'a chain that ends well counts with its factor'); }
check(seeds.every(s => { const t = new Trail(s); let last = 0; for (let y = 0; y < 6000; y++) { t.reach(y); const x = t.x(y + 100); if (y && !(Math.abs(x - last) < 1.8)) return false; last = x; } return true; }), 'the line has no jumps in 6 km'); check(seeds.every(s => { const a = new Trail(s), b = new Trail(s); for (let y = 0; y < 900; y++) a.reach(y); b.reach(900); return Math.abs(a.x(950) - b.x(950)) < 1e-6; }), 'the same number gives the same road');
process.exit(bad ? 1 : 0);
