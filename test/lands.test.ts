/** Open country (src/world/lands.ts): the trees that the picture leaves out do not stop a car, the others stay.   node test/lands.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { loadTrack } from './physics.lib.ts';
import { LANDS, treeless } from '../src/world/lands.ts';
import { lay } from '../src/world/laid.ts';
let bad = 0; const test = (name: string, ok: unknown, more: unknown = '') => { console.log(ok ? 'ok   ' : 'WRONG', name, more); if (!ok) bad++; };
const T = await loadTrack(), wood = T.solids.filter(q => q.type === 'tree' || q.type === 'bush'), hit = (t: typeof T) => wood.filter(q => t.solidsNear(q.x, q.y, .01).includes(q)), open = LANDS.savanna.open, S = lay(T, false, 'gravel', 1, 'savanna'), left = hit(S);
test('a wood keeps all of them', hit(lay(T, true, 'gravel', 1, 'green')).length === wood.length); test('in open country about the share of the land is left', left.length > wood.length * (1 - open) * .4 && left.length < wood.length * (1 - open) * 1.2, `${left.length} of ${wood.length}`);
test('nothing that cannot be seen stops a car', left.every(q => !treeless(q.x, q.y, open))); test('stones stay', T.solids.filter(q => q.type === 'boulder').every(q => S.solidsNear(q.x, q.y, .01).includes(q)));
const n = Array.from({ length: 40000 }, (_, i) => treeless(i % 200 * 2 - 300, Math.floor(i / 200) * 2 - 100, open)).filter(Boolean).length / 40000; test('the share is right', Math.abs(n - open) < .02, n.toFixed(3));
console.log(bad ? `${bad} WRONG` : 'all well'); if (bad) process.exit(1);
