/** Where is the very last moment to brake? A driver who follows the road with his foot down gets off the throttle later and later, until he flies off. Compares it with Game.edge, from which the co-driver knows when to shout "Slow down!".
 *    node test/edge.ts [road=leustu] [cover=gravel] [car=delta]       + = the line of the game comes after the real edge (too late), − = before it, in seconds; the median has to be near 0 */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import { loadTrack } from './physics.lib.ts';
import { Game } from '../src/game/game.ts';
import { useCar } from '../src/physics/params.ts';

const o = Object.fromEntries(process.argv.slice(2).map(a => a.split('='))), road = o.road ?? 'leustu', late = []; useCar(o.car ?? 'delta'); const base = await loadTrack(road);
for (const back of [false, true]) for (let mad = 9; mad < 62; mad += 5) {
  let edge = null; const run = until => {
    const g = new Game(base); g.counts = false; g.setCourse({ back, cover: o.cover ?? 'gravel', sky: 'clear', target: null }); g.demo(); const ai = g.ai.step.bind(g.ai); let on = false, first = null;
    g.ai.step = () => { const c = ai(); if (on) { c.throttle = 1; c.brake = c.handbrake = c.clutch = 0; } return c; };
    for (let t = 0; t < until + 4.5 && g.car.s < 1450; t += 1 / 60) { on = t > mad && t < until; g.update(1 / 60); if (on && first === null && g.car.speed > g.edge(g.car.s)) first = t; if (t > mad && (g.hud.offRoad || g.events.some(q => q.type === 'hit' && q.strength > .2))) return { off: t, first }; } return { first };
  };
  const free = run(mad + 18); if (!free.off || free.off > mad + 18) continue; let a = mad, b = free.off; while (b - a > .06) { const m = (a + b) / 2; if (run(m).off) b = m; else a = m; } if (a > mad + .5) late.push((free.first ?? free.off) - a);
}
late.sort((a, b) => a - b); const at = q => late[late.length * q | 0]?.toFixed(2); console.log(`${road} ${o.cover ?? 'gravel'} ${o.car ?? 'delta'}: ${late.length} corners, the line of the game against the real edge: median ${at(.5)} s, one in six before ${at(.16)}, one in six after ${at(.84)}`);
