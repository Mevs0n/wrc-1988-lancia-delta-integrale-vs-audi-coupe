/** The picture is as fine as the player has chosen, whatever the computer does (src/app/pace.ts): node test/pace.test.ts. Prints BAD and ends with 1 when something fails. The same in the built game: node tools/graphics.mjs */
import { Pace, PRESETS } from '../src/app/pace.ts';
import { DEFAULT_SETTINGS, type Quality } from '../src/types.ts';
declare const process: { exit(code: number): void };
let bad = 0; const ok = (what: string, yes: boolean, how = '') => { console.log(`${yes ? 'ok ' : 'BAD'} ${what} ${how}`); if (!yes) bad++; };
const say = (P: Pace) => `scale ${P.scale} detail ${P.detail}`, all = Object.keys(PRESETS) as Quality[];
/** seconds of driving with so many ms per picture on a display of 60 Hz; returns how many were drawn */
function drive(P: Pace, seconds: number, ms: (n: number) => number) { let now = 1000, n = 0, last = 0, free = 0; const V = 1000 / 60; for (; now < 1000 + seconds * 1000; now += V) if (P.refresh(now, free > now ? 2 : 0)) { if (last) P.step(now - last); last = now; free = now + ms(n++); } return n; }

ok('the game starts with Ultra', DEFAULT_SETTINGS.tune === 'ultra');
{ const u = PRESETS.ultra; ok('Ultra is the full picture', u.scale === 1 && u.detail === 1 && u.shadowLod === 0, JSON.stringify(u)); ok('and no other preset is finer anywhere', all.every(q => { const p = PRESETS[q]; return p.scale <= u.scale && p.detail <= u.detail && p.lod >= u.lod && p.mirror <= u.mirror && p.mirrorLod >= u.mirrorLod && p.beams <= u.beams && p.shadowLod >= u.shadowLod; })); }
for (const q of all) for (const [name, ms] of Object.entries({ '60': 10, '30': 30, '10': 100, '3': 330 })) { const P = new Pace(); P.use(PRESETS[q]); const was = say(P); drive(P, 60, () => ms); P.fresh(); drive(P, 60, () => ms); ok(`${q}, a card for ${name} pictures a second: nothing changes`, say(P) === was && P.scale === PRESETS[q].scale && P.detail === PRESETS[q].detail, was); }
{ const P = new Pace(); P.use(PRESETS.ultra); P.use(PRESETS.low); ok('the player changes it', P.scale === PRESETS.low.scale && P.detail === PRESETS.low.detail); P.use(PRESETS.ultra); ok('and back', P.scale === 1 && P.detail === 1); }
{ const P = new Pace(); P.fixed = .5; P.keep = .25; P.use(PRESETS.ultra); ok('a test can hold both', P.scale === .5 && P.detail === .25); }
{ const P = new Pace(); P.use(PRESETS.ultra); const n = drive(P, 20, () => 10); ok('a fast card draws every refresh', n >= 1195, String(n)); ok('and is not struggling', !P.struggling); drive(P, 20, () => 60); ok('a slow one is noticed, for the hint about the wrong card', P.struggling); }
{ const P = new Pace(); P.use(PRESETS.ultra); drive(P, 20, n => n % 90 === 89 ? 700 : 10); ok('single jolts are not', !P.struggling, P.mean.toFixed(1)); }
{ const P = new Pace(); let a = 0, b = 0; for (let k = 0; k < 600; k++) { const ms = 1000 / 60 + (k % 2 ? 1.5 : -1.4); a += ms; b += P.smooth(ms); } ok('the clock of the game stays with the real one', Math.abs(a - b) < 40, (a - b).toFixed(1)); }
process.exit(bad ? 1 : 0);
