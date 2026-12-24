/** Writes the list of everything that the co-driver can say: every kind of corner that is on one of the roads, both ways, and the reactions.
 *    node pipeline/codriver/lines.ts lines.json */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs';
import { loadTrack } from '../../test/physics.lib.ts';
import { lay } from '../../src/world/laid.ts';
import { paceNotes } from '../../src/game/stage.ts';
import { lineOf } from '../../src/game/codriver.ts';
import { ROADS } from '../../src/world/roads.ts';

const NAME = ['', 'hairpin', 'two', 'three', 'four', 'five', 'six'], big = s => s[0].toUpperCase() + s.slice(1), out = [], used = new Map();
for (const r of Object.keys(ROADS)) { if (r === 'film') continue; const base = await loadTrack(r); for (const back of [false, true]) for (const n of paceNotes(lay(base, back, 'gravel'))) { const l = lineOf(n); if (n.grade) used.set(l, (used.get(l) ?? 0) + 1); } }
for (let g = 1; g < 7; g++) for (const s of 'LR') used.set(g + s, used.get(g + s) ?? 0);
for (const l of [...used.keys()].sort()) {
  const core = NAME[+l[0]] + (l[1] === 'L' ? ' left' : ' right'), more = [...l.slice(2)].map(c => ({ l: 'long', t: 'tightens up', o: 'opens up', c: 'over crest' })[c]), say = [core, ...more].join(', ');
  for (const mood of [0, 1]) { const end = mood ? '!' : '.'; out.push({ id: `${l}_${mood}`, mood, text: big(say) + end }, { id: `>${l}_${mood}`, mood, text: `Into ${say}${end}` }); } if (l.length === 2) out.push({ id: `${l}_2`, mood: 2, text: `${big(core)}! ${l[1] === 'L' ? 'Left! Left' : 'Right! Right'}!` });
}
const say = (id, mood, ...text) => text.forEach((t, i) => out.push({ id: `${id}_${mood}${i ? '.' + (i + 1) : ''}`, mood, text: t, react: true }));
for (const [d, t] of [[50, 'Fifty'], [70, 'Seventy'], [100, 'One hundred'], [150, 'One fifty'], [200, 'Two hundred']]) { say('d' + d, 0, t + '.'); say('d' + d, 1, t + '!'); }
say('jump', 1, 'Jump! Stay straight!', 'Big jump! Keep it straight!'); say('arrowL', 1, 'Arrows, left!', 'Careful, left!', 'Tight left!'); say('arrowR', 1, 'Arrows, right!', 'Careful, right!', 'Tight right!');
// Michal, 2026-12-23: no cheering, no driving on. He reads, warns and is frightened; the only joy is at the finish
say('ready', 0, 'Okay. Ready.', 'All set. Ready.'); say('3', 0, 'Three.'); say('2', 0, 'Two.'); say('1', 0, 'One.'); say('go', 1, 'Go!', 'And go!');
// not "brake": through the engine it sounds like "right"
say('brake', 2, 'Slow down! Slow down!', 'Too fast! Slow down!');
// the harder the crash, the more fear: a knock, a crash, and one in which he thinks that he dies; then his shaking voice
say('hit', 1, 'Whoa! Careful!', 'Ouch! That was close!', 'Oh! We hit something!'); say('crash', 2, 'Oh no! No, no, no!', 'Oh my God! Hold on!', 'No! Watch out! No!');
say('terror', 3, 'Aaaaah! Oh my God! No!', 'No, no, no, no! Aaaaah!', "Aaaah! We're going to die!", 'Oh my God! Oh my God! Aaaah!', 'Aaaaah! Stop! Stop! Stop!'); say('shock', 2, 'Oh my God. Oh my God. Are you okay?', "I can't breathe. Are we alive?", 'Oh God. Oh God. My hands are shaking.');
// dry irony after small things (Michal, 2026-12-23: "more ironic"); never after a big crash
say('dry', 0, 'Thank you. Thank you very much.', 'Oh, lovely. Just lovely.', 'Brilliant. Very professional.', "Don't worry. It's only a car.", 'Wonderful. The mechanics will love you.', 'Nice. And who is going to pay for that?', 'Interesting line. Very creative.', 'Oh, perfect. I was getting bored.', 'Good. Now the other side, please.', 'And I left a warm office for this.', 'Great driving. My grandmother would be proud.', 'Should I read slower, maybe?');
say('slide', 1, 'Whoa, whoa, whoa!', 'Hold it! Hold it!', 'Catch it! Catch it!');
say('off', 2, "We're off! We're off!", 'Get it back! Get it back!'); say('back', 0, "Okay. We're back on the road.", 'Okay. Back on the road.'); say('stuck', 1, "We're stuck! Try reverse!", "We're stuck!");
say('push', 1, 'Push! Push! Help us!', 'Please, push the car! Push!'); say('thanks', 0, 'Thank you, gentlemen. He does this every time.', 'Thanks, guys. He is still learning.', 'Thank you very much. See you at the next corner.'); say('reset', 0, 'Okay. Carry on.', 'Okay. Next corner.'); say('wrong', 1, 'Wrong way! Turn around!', 'No! The other way!');
say('up', 0, "We're ahead on the split.", 'Good split. We are ahead.'); say('down', 0, "We're behind on the split.", 'We are losing a little time.');
say('win', 1, 'Finish! Fastest time! Yes!', "And finish! That's the fastest time!"); say('close', 0, 'Finish. That was close.', 'Finish. Good job.'); say('lost', 0, 'Finish. We lost some time there.', 'Finish. Too slow today.'); say('wreck', 0, 'Finish. We are still alive.', 'Finish. Look at the car.');
fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1)); console.log(out.length, 'clips,', used.size, 'kinds of corners');
