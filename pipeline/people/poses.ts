// Matrices of every body and head, standing with loose arms and in the middle of a step: shade.py measures in these poses how much of the sky each point sees.
// node pipeline/people/poses.ts out.json
import fs from 'node:fs';
import { parsePack } from '../../src/core/pack.ts';
import { Poser, SLOTS, HAT_SLOT, headSlots, newMotion, type Look } from '../../src/world/folk.ts';
const read = (n: string) => parsePack(new Uint8Array(fs.readFileSync(new URL(`../../public/assets/people/${n}.pack`, import.meta.url))), n), g = read('geometry') as any, c = read('clips') as any;
const P = new Poser(g.meta, c.meta, await c.get('q'), await c.get('p')), out: Record<string, number[]> = {};
const at = (body: number, head: number, hat: number, act: 'idle' | 'walk') => { const m = newMotion(.31), L: Look = { body, head, hat, held: null, top: -1, low: -1, hatColour: 0, gloves: -1, scarf: false, woman: false }, a = new Float32Array(SLOTS * 12); m.stance = { arms: ['free', 'free'], weight: 0, foot: [0, .04, .2], twist: 0, bow: 0 }; m.rest = act === 'idle' ? 1 : 0; P.step(m, act, 0, 1.3, false, null); if (act === 'walk') m.ta = .2; P.write(m, L, 0, a, 0); return Array.from(a); };
for (const act of ['idle', 'walk'] as const) { g.meta.bodies.forEach((b: any, i: number) => { out[`${act} body_${b.name}`] = at(i, 0, -1, act); }); g.meta.heads.forEach((h: any, i: number) => { out[`${act} head_${h.name}`] = at(0, i, -1, act); }); g.meta.hats.forEach((h: any, i: number) => { out[`${act} hat_${h.name}`] = at(0, g.meta.heads.findIndex((q: any) => q.name === h.head), i, act); }); }
fs.writeFileSync(process.argv[2], JSON.stringify({ poses: out, head: headSlots(g.meta.bones), hat: HAT_SLOT }));
