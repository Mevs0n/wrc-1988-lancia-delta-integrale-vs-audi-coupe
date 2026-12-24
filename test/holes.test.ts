// @ts-nocheck: runs in node, without its types
/** Nobody may look through a car. Every body is looked at from the driver's eyes, from the cage, over the bonnet and from ten places outside, with exactly the parts the game draws in that view:
 * where any part of the body lies in the way, one of the drawn faces has to be there, turned to the camera. `node test/holes.test.ts [car ...]`, a picture of each fault with `OUT=folder`, only the views from the seat and over the bonnet with `ONLY=seat`. */
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';

interface Draw { kind: string; first: number; count: number; hero?: number; lod?: number; name?: string }
interface Node { name: string; parent: string | null; lo: number[]; size: number[]; draws: Draw[] }
const dir = path.join(import.meta.dirname, '../public/assets/car'), OUT = process.env.OUT, SOLID = ['opaque', 'mirror', 'lamp', 'emissive', 'led', 'screen', 'cutout', 'visor'];
/** as insideOf() in src/render/car.ts, which node cannot load */
const insideOf = (car: string) => ({ delta: 'delta', hf4wd: 'delta', coupe: 'coupe', quattro: 'coupe' } as Record<string, string>)[car] ?? 'field';
const W = 480, H = 270, TOL = .04, /** from outside the back of a thin edge does not matter, only a view deeper into the car, m */ DEEP = .25, /** pixels: outlines one pixel wide */ LIMIT = 40;
type V3 = [number, number, number]; interface Cam { name: string; p: V3; t: V3; fov: number; hero: boolean; rows: [number, number] }
/** the same numbers as in src/game/cameras.ts and the rows of the bonnet pass in src/render/cabin.ts */
const CAMS: Cam[] = [
  { name: 'oci', p: [-.365, -.285, 1.14], t: [-.365, .715, .975], fov: 50, hero: true, rows: [0, .95] }, { name: 'kabina', p: [0, -.55, 1.22], t: [0, .45, 1.085], fov: 45, hero: true, rows: [0, .72] }, { name: 'kapota', p: [0, .8, 1.04], t: [0, 8, .66], fov: 45, hero: false, rows: [0, 1] },
  ...([['predek', 0, 6, 1.4], ['zad', 0, -6, 1.4], ['levy bok', -6, 0, 1.2], ['pravy bok', 6, 0, 1.2], ['predek vlevo', -4, 4.5, 1.8], ['predek vpravo', 4, 4.5, 1.8], ['zad vlevo', -4, -4.5, 1.8], ['zad vpravo', 4, -4.5, 1.8], ['shora', 0, .01, 7]] as [string, number, number, number][]).map(([name, x, y, z]) => ({ name, p: [x, y, z] as V3, t: [0, 0, .7] as V3, fov: 42, hero: false, rows: [0, 1] as [number, number] })),
];

type Tri = { pos: Float32Array; kind: Uint8Array /** 1 = drawn in the bonnet pass, 2 = solid, 4 = glass, 8 = wipers of the body, which the seat leaves out, 16 = glass of its mirrors and the scuttle under the windscreen */; count: number; /** lamps for the night stand on the nose */ lamps: boolean };
async function mesh(file: string): Promise<Tri> {
  const p = parsePack(new Uint8Array(fs.readFileSync(file)), file) as any, vb = await p.bytes('vb') as Uint8Array, ib = await p.bytes('ib') as Uint8Array, v = new Uint16Array(vb.slice().buffer), idx = new Uint32Array(ib.slice().buffer), pos: number[] = [], kind: number[] = [];
  for (const n of p.meta.nodes as Node[]) { 
    for (const d of n.draws) { if ((d.lod ?? 0) !== 0) continue; const solid = SOLID.includes(d.kind); if (!solid && d.kind !== 'glass') continue; const k = d.name === 'wipers' ? 8 : solid ? 2 | (d.hero === 0 ? 0 : 1) | (d.kind === 'mirror' ? 16 : 0) : 4;
      for (let i = d.first; i < d.first + d.count; i += 3) { for (let c = 0; c < 3; c++) for (let a = 0; a < 3; a++) pos.push(n.lo[a] + n.size[a] * v[idx[i + c] * 10 + a] / 65535); kind.push(v[idx[i] * 10 + 3] >= 200 << 8 ? k | 16 : k); } } }
  return { pos: new Float32Array(pos), kind: new Uint8Array(kind), count: kind.length, lamps: !!p.meta.nodes.find((n: any) => n.name === 'popup')?.draws.some((d: any) => d.light === 'aux') };
}

/** Triangles that count as wipers although they share an edge with the bonnet: without them its rear edge looks torn from the seat. */
function torn(t: Tri) {
  const key = (i: number, c: number) => [0, 1, 2].map(a => Math.round(t.pos[(i * 3 + c) * 3 + a] * 5000)).join(), edges = (i: number) => { const k = [0, 1, 2].map(c => key(i, c)); return [0, 1, 2].map(c => [k[c], k[(c + 1) % 3]].sort().join('|')); };
  const skin = new Set<string>(); for (let i = 0; i < t.count; i++) if (t.kind[i] & 1) for (const e of edges(i)) skin.add(e); let n = 0; for (let i = 0; i < t.count; i++) if (t.kind[i] === 8 && edges(i).some(e => skin.has(e))) n++; return n;
}

/** Faces of the body's own pillars that the seat would still show in front of those of the cabin. */
function rods(t: Tri) { let n = 0; for (let i = 0; i < t.count; i++) { if (!(t.kind[i] & 1)) continue; const p = (a: number) => [0, 1, 2].map(c => t.pos[(i * 3 + c) * 3 + a]), mean = (v: number[]) => (v[0] + v[1] + v[2]) / 3, x = Math.abs(mean(p(0))); if (x > .48 && x < .70 && mean(p(1)) < .85 && Math.max(...p(2)) > 1.11) n++; } return n; }

/** A face at the lower corners of the windscreen: foot of the pillar, seal, corner of the door, inner side of the skin. They hang in the air as black scraps when the rest of the pillar is left out, so the seat may not show them, and what is missing there is no hole. */
function foot(t: Tri, i: number) {
  const o = i * 9, P = t.pos, [x, y, z] = [0, 1, 2].map(a => (P[o + a] + P[o + 3 + a] + P[o + 6 + a]) / 3), side = Math.abs(x); if (side < .62 || side > .80 || y < .3 || y > .95 || z < .88 || z > 1.2 || t.kind[i] & 16) return false; if (side < .76 && y < .79) return true;
  const u = [0, 1, 2].map(a => P[o + 3 + a] - P[o + a]), v = [0, 1, 2].map(a => P[o + 6 + a] - P[o + a]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n); return side > .67 && l > 0 && n[0] * x < 0 && Math.abs(n[0]) > .72 * l && y > .41 && y < .94;
}
function scraps(t: Tri) { let n = 0; for (let i = 0; i < t.count; i++) if (t.kind[i] & 1 && foot(t, i)) n++; return n; }

/** focal length in pixels; ahead, right, up */
function frame(c: Cam) { const n = (a: V3): V3 => { const l = Math.hypot(...a); return [a[0] / l, a[1] / l, a[2] / l]; }, d = n([c.t[0] - c.p[0], c.t[1] - c.p[1], c.t[2] - c.p[2]]), r = n([d[1], -d[0], 0]), u: V3 = [r[1] * d[2] - r[2] * d[1], r[2] * d[0] - r[0] * d[2], r[0] * d[1] - r[1] * d[0]]; return { f: H / 2 / Math.tan(c.fov * Math.PI / 360), d, r, u }; }
/** Does this point lie on the bonnet or the wings? Pillars, roof and cage of the body are left out on purpose from the seat: the cabin brings its own. What stands behind the pane of the windscreen always counts, a high bonnet reaches over 1.05 m. behind = what is drawn there: the dashboard of the model itself may give way to the dark shelf behind ours. */
function ahead(c: Cam, x: number, y: number, z: number, pane: number, behind: number) { const { f, d, r, u } = frame(c), a = (x + .5 - W / 2) / f, b = (H / 2 - y - .5) / f, at = (k: number) => c.p[k] + z * (d[k] + a * r[k] + b * u[k]); if (behind < Infinity && at(1) < .80) return false; return Math.abs(at(0)) < .55 && pane < z && c.p[1] + pane * (d[1] + a * r[1] + b * u[1]) > .15 && at(1) > .45 || at(2) < 1.05 && at(1) > (Math.abs(at(0)) < .45 ? .45 : Math.abs(at(0)) < .55 ? .60 : .78); }

/** Close to the nose and the tail: slots of the grille, bumpers, lamps. A hole of a few centimetres is too small for the views from afar, but the grass behind the car shows in it. */
const NEAR_CAMS: Cam[] = [['nos', 1], ['zad zblizka', -1]].flatMap(([what, s]) => ([[0, 1.7, 1.1], [1.1, 1.5, 1.15], [-1.1, 1.5, 1.15], [1.5, .9, .75], [-1.5, .9, .75], [.6, 1.7, .45], [-.6, 1.7, .45]] as V3[]).map(([x, y, z], i) => ({ name: `${what} ${i + 1}`, p: [x, (s as number) * (2.05 + y), z] as V3, t: [x * .1, (s as number) * 1.9, .58] as V3, fov: 42, hero: false, rows: [0, 1] as [number, number] })));
/** Pixels in which one looks right through the car, away from its outline. */
function through(m: Tri, c: Cam): number[] {
  const whole = depth(m, c, 14, false), drawn = depth(m, c, 14, true), out: number[] = [];
  for (let y = 2; y < H - 2; y++) for (let x = 2; x < W - 2; x++) { const i = y * W + x; if (drawn[i] < Infinity || whole[i] === Infinity) continue; let edge = false; for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) edge ||= whole[i + b * W + a] === Infinity; if (!edge) out.push(i); }
  return out;
}

/** the largest group of pixels that touch: single ones are cracks of 4 mm in a joint, a group is an opening */
function group(px: number[]): number { const left = new Set(px); let most = 0; for (const p of px) { if (!left.delete(p)) continue; const q = [p]; for (let k = 0; k < q.length; k++) for (const b of [-W, 0, W]) for (const a of [-1, 0, 1]) if (left.delete(q[k] + a + b)) q.push(q[k] + a + b); most = Math.max(most, q.length); } return most; }

/** nearest distance per pixel. mask = kinds that count; cull = only faces turned to the camera */
function depth(m: Tri, c: Cam, mask: number, cull: boolean): Float32Array {
  const out = new Float32Array(W * H).fill(Infinity), { f, d, r, u } = frame(c), NEAR = .05;
  for (let i = 0; i < m.count; i++) { if (!(m.kind[i] & mask)) continue; const q: V3[] = [];
    for (let k = 0; k < 3; k++) { const o = i * 9 + k * 3, x = m.pos[o] - c.p[0], y = m.pos[o + 1] - c.p[1], z = m.pos[o + 2] - c.p[2]; q.push([x * r[0] + y * r[1] + z * r[2], x * u[0] + y * u[1] + z * u[2], x * d[0] + y * d[1] + z * d[2]]); }
    const poly: V3[] = []; for (let k = 0; k < 3; k++) { const a = q[k], b = q[(k + 1) % 3]; if (a[2] >= NEAR) poly.push(a); if ((a[2] >= NEAR) !== (b[2] >= NEAR)) { const s = (NEAR - a[2]) / (b[2] - a[2]); poly.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, NEAR]); } }
    for (let k = 2; k < poly.length; k++) { const s = [poly[0], poly[k - 1], poly[k]].map(a => [W / 2 + f * a[0] / a[2], H / 2 - f * a[1] / a[2], 1 / a[2]]), [A, B, C] = s, area = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (Math.abs(area) < 1e-9 || (cull && area > 0)) continue;      // y points down: a face turned to us runs the other way round
      const x0 = Math.max(0, Math.ceil(Math.min(A[0], B[0], C[0]) - .5)), x1 = Math.min(W - 1, Math.floor(Math.max(A[0], B[0], C[0]) - .5)), y0 = Math.max(0, Math.ceil(Math.min(A[1], B[1], C[1]) - .5)), y1 = Math.min(H - 1, Math.floor(Math.max(A[1], B[1], C[1]) - .5));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const px = x + .5, py = y + .5, a = ((B[0] - px) * (C[1] - py) - (B[1] - py) * (C[0] - px)) / area, b = ((C[0] - px) * (A[1] - py) - (C[1] - py) * (A[0] - px)) / area, g = 1 - a - b; if (a < 0 || b < 0 || g < 0) continue; const z = 1 / (a * A[2] + b * B[2] + g * C[2]); if (z < out[y * W + x]) out[y * W + x] = z; } }
  } return out;
}

/** From the seat no road shows below the edge of the bonnet: 1 = lies under it in the picture, so the scuttle or the dashboard has to close it. The wipers lie nearer than 1 m and do not count. */
function under(c: Cam, drawn: Float32Array): Uint8Array {
  const out = new Uint8Array(W * H), { f, d, r, u } = frame(c);
  for (let x = 0; x < W; x++) for (let y = 0, run = 0; y < H; y++) { if (run >= 3) { out[y * W + x] = 1; continue; } const z = drawn[y * W + x], a = (x + .5 - W / 2) / f, b = (H / 2 - y - .5) / f, at = (k: number) => c.p[k] + z * (d[k] + a * r[k] + b * u[k]); run = z < Infinity && at(1) > 1 && Math.abs(at(0)) < .6 && at(2) < 1.2 ? run + 1 : 0; }
  return out;
}

/** the places over the bonnet of single cars, read as text: node cannot load cameras.ts */
const BONNETS = new Map([...fs.readFileSync(path.join(import.meta.dirname, '../src/game/cameras.ts'), 'utf8').match(/BONNETS[^=]*= \{(.*)\}/)![1].matchAll(/(\w+): \[([\d.]+), ([\d.]+)\]/g)].map(q => [q[1], [0, +q[2], +q[3]] as V3]));
const all = fs.readdirSync(dir).filter(c => fs.existsSync(`${dir}/${c}/exterior.pack`)), cars = process.argv.length > 2 ? process.argv.slice(2) : all, cabins = new Map<string, Tri>(); let bad = 0;
for (const car of cars) {
  const m = await mesh(`${dir}/${car}/exterior.pack`), inside = insideOf(car), said: string[] = []; if (!cabins.has(inside) && fs.existsSync(`${dir}/${inside}/cabin.pack`)) cabins.set(inside, await mesh(`${dir}/${inside}/cabin.pack`));
  for (const c0 of CAMS) {
    const c = c0.name === 'kapota' && BONNETS.has(car) ? { ...c0, p: BONNETS.get(car)! } : c0; if (process.env.ONLY === 'seat' && !['oci', 'kabina', 'kapota'].includes(c.name)) continue;
    const whole = depth(c.hero ? { ...m, kind: m.kind.map((k, i) => foot(m, i) ? 0 : k) } : m, c, c.hero ? 2 : 14, c.hero), drawn = depth(m, c, c.hero ? 1 : 14, true), pane = c.hero ? depth(m, c, 4, false) : null, cabin = c.hero && cabins.has(inside) ? depth(cabins.get(inside)!, c, 2, true) : null, gap = c.hero ? under(c, drawn) : null; let holes = 0, through = 0; const pic = Buffer.alloc(W * H * 3);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * W + x, seen = y >= H * c.rows[0] && y < H * c.rows[1] && (!cabin || cabin[i] === Infinity), hole = seen && gap?.[i] === 1 && drawn[i] === Infinity || seen && whole[i] < Infinity && drawn[i] > whole[i] + (c.hero ? TOL : DEEP) && (!c.hero || ahead(c, x, y, whole[i], pane![i], drawn[i])); if (hole) { holes++; if (drawn[i] === Infinity) through++; } const g = drawn[i] < Infinity ? Math.max(40, 230 - (drawn[i] % 1) * 160) : 0; pic[i * 3] = hole ? 255 : cabin && cabin[i] < Infinity ? 90 : g; pic[i * 3 + 1] = hole ? 0 : g; pic[i * 3 + 2] = hole ? 0 : g; }
    const limit = LIMIT + (c.name === 'kapota' && m.lamps ? 10 : 0);      // four round lamps more to draw a line around
    if (holes > limit) { bad++; said.push(`${c.name} ${holes}${through > limit ? ` (${through} right through)` : ''}`); } if (OUT) fs.writeFileSync(`${OUT}/${car}-${c.name.replace(/ /g, '-')}.ppm`, Buffer.concat([Buffer.from(`P6 ${W} ${H} 255\n`), pic]));
  }
  if (process.env.ONLY !== 'seat') for (const c of NEAR_CAMS) {
    const px = through(m, c); if (group(px) > 8 || px.length > 30) { bad++; said.push(`${c.name} ${px.length} right through, near ${px[px.length >> 1] % W},${Math.floor(px[px.length >> 1] / W)}`); }
    if (OUT && px.length) { const d = depth(m, c, 14, true), pic = Buffer.alloc(W * H * 3); for (let i = 0; i < W * H; i++) pic.fill(d[i] === Infinity ? 0 : Math.max(20, 255 - 70 * d[i]), i * 3, i * 3 + 3); for (const i of px) { pic[i * 3] = 255; pic[i * 3 + 1] = pic[i * 3 + 2] = 0; } fs.writeFileSync(`${OUT}/${car}-${c.name.replace(/ /g, '-')}.ppm`, Buffer.concat([Buffer.from(`P6 ${W} ${H} 255\n`), pic])); }
  }
  const left = rods(m); if (left) { bad++; said.push(`pillar of the body in the windscreen ${left} triangles`); }
  const loose = scraps(m); if (loose) { bad++; said.push(`torn scraps at the corners of the windscreen ${loose} triangles`); }
  const bits = torn(m); if (bits > 12) { bad++; said.push(`torn bonnet edge ${bits} triangles`); }
  console.log(`${car.padEnd(9)} ${said.length ? 'HOLES (pixels): ' + said.join(', ') : 'closed'}`);
}
console.log(bad ? `${bad} BAD` : 'all closed'); process.exitCode = bad ? 1 : 0;
