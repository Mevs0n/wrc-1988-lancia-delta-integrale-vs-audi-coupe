/** What is heard of the co-driver: the calls of one drive with beginning, end and the reason of the end, and what is wrong with them. For codriver.test.ts and codriver_mix.ts. */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { CHOKE } from '../src/game/codriver.ts';

export const kind = clip => clip.match(/^>?(.*?)_\d/)[1], reading = clip => /^(>?[1-6][LR]|d\d|jump|arrow)/.test(clip), crash = clip => /^(terror|crash)/.test(clip);
/** `said`: rows {t, clip, wait, cut?, …} as the decider gives them. */
export function timeline(said, sec) {
  const r = []; for (const q of said) { const last = r.at(-1), start = q.t + q.wait; if (last && q.cut !== undefined) { last.end = last.start + q.cut; last.why = 'broken off after a word by ' + q.clip; } r.push({ ...q, start, end: start + sec[q.clip], why: 'finished' }); } return r;
}
/** Everything that Michal would hear as a fault, in words. */
export function faults(T, sec, breaks) {
  const bad = [], say = (q, text) => bad.push(`${q.start.toFixed(1)} s ${q.clip}: ${text}`), heard = {}, kinds = {};
  T.forEach((q, i) => {
    const a = T[i - 1], k = kind(q.clip), gap = a ? q.start - a.end : 9; if (gap < -1e-6) say(q, `begins ${(-gap).toFixed(2)} s before ${a.clip} is over`);
    if (q.cut !== undefined) { if (!crash(q.clip)) say(q, 'interrupts, but is no crash'); if (crash(a.clip)) say(q, 'interrupts a scream'); if (!breaks[a.clip]?.includes(q.cut)) say(q, `cuts ${a.clip} inside a word`); }
    if (crash(q.clip) ? gap < CHOKE - .02 : !reading(q.clip) || a && !reading(a.clip) && !/^brake/.test(a.clip) ? !/^(ready|go|\d_|brake)/.test(q.clip) && gap < .39 : gap < (q.clip[0] === '>' ? .06 : .18)) say(q, `only ${gap.toFixed(2)} s of breath`);
    if (crash(q.clip)) { if (q.end - q.start > 1.6) say(q, `screams for ${(q.end - q.start).toFixed(1)} s`); const all = T.slice(i).filter(b => b.start < q.start + 8 && /^(terror|crash|shock|hit|off|wrong|stuck|dry)/.test(b.clip)).reduce((n, b) => n + b.end - b.start, 0); if (all > 4) say(q, `goes on about it for ${all.toFixed(1)} s`); }
    if (/^(terror|crash)/.test(q.clip) && T.slice(0, i).some(b => kind(b.clip) === k && q.start - b.end < 3)) say(q, 'a second scream in one accident');
    if (a && crash(a.clip) && !crash(q.clip) && gap < .85) say(q, 'no silence after a scream');
    if (!reading(q.clip) && !/^(ready|go|\d)/.test(q.clip)) { if (heard[q.clip] !== undefined && q.start - heard[q.clip] < 119 && !/^(brake|reset|wrong|stuck)/.test(q.clip)) say(q, 'the same sentence again'); if (kinds[k] !== undefined && q.start - kinds[k] < (k === 'brake' ? 59 : 9.9) && k !== 'reset') say(q, 'the same kind of remark again'); heard[q.clip] = kinds[k] = q.start; }
    if (i > 1 && ![T[i - 2], a, q].some(b => reading(b.clip) || /^(ready|go|\d)/.test(b.clip)) && gap < 1 && a.start - T[i - 2].end < 1 && !crash(q.clip)) say(q, 'three remarks without a second of silence');
  }); return bad;
}
