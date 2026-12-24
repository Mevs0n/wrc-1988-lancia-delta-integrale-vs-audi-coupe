/** The same road as another stage: driven the other way, or with gravel or snow on it.
 *
 *  Works like a Track for everything that drives (physics, cameras, pace notes, clock). Its s runs from 0 to the length in the direction of the stage and d points to the right of it, so nobody who drives has to know which way round the road is.
 *  The picture and the sound know only the road of the film: `home` turns a place of this stage into the place there. World coordinates are the same in both. */
import type { Cover, Leaves } from '../types.ts';
import { LANDS, treeless } from './lands.ts';
import { ROAD } from './roads.ts';
import { centrePoint, surfacePoint, type CentrePoint, type Solid, type StagePoint, type SurfacePoint, type Track, type TrackMeta, type Vec3 } from './track.ts';

/** grip = friction compared with what the tyre has on the same ground in the film; dirt = at least so much loose ground on the road; water = what is left of the puddles; ice = share of the friction that is gone where a puddle has frozen; bumps = height of the stones that lie in the road, m */
const COVERS: Record<Cover, { grip: number; dirt: number; water: number; soft: number; ice?: number; bumps?: number }> = {
  wet: { grip: 1, dirt: 0, water: 1, soft: 1 }, dry: { grip: 1.10, dirt: 0, water: 0, soft: .8 },
  gravel: { grip: 1.02, dirt: .9, water: .35, soft: 1 },
  // wet earth, the puddles stay
  mud: { grip: .82, dirt: 1, water: 1, soft: 1 },
  // washed out and full of stones
  stones: { grip: .98, dirt: .95, water: 0, soft: .9, bumps: .016 },
  // frozen gravel without and with old snow, no studs; the puddles are sheets of ice
  ice: { grip: .90, dirt: .9, water: 0, soft: .6, ice: .55 }, frost: { grip: .86, dirt: .9, water: 0, soft: .6, ice: .55 },
  // tarmac with what is left of the snow
  patches: { grip: .90, dirt: .15, water: 0, soft: .7, ice: .5 },
  // studded tyres on ice that is worn through to the gravel in the tracks
  thin: { grip: .80, dirt: 1, water: 0, soft: .7 },
  // studded tyres on packed snow
  snow: { grip: .74, dirt: 1, water: 0, soft: .7 },
};
/** Share of the grip of the film's road that is there on the driven line, for the computer driver. */
export const gripOf = (c: Cover): number => ({ wet: 1, dry: 1.08, gravel: .78, mud: .64, stones: .74, ice: .64, frost: .61, patches: .80, thin: .61, snow: .56 })[c];

/** What stands beside the road in another country. The film's Norwegian signs, arrow boards and marker posts are gone, the snow poles stay only where there is snow.
 *  When the stage is driven the other way round, the boards of start, finish and stop move to the other end and turn to the driver, and the tape at the old finish is taken down. */
export interface Moved { solid: number; x: number; y: number; z: number; /** turn, clockwise from above */ turn: number }
export interface Roadside { gone: Set<number>; moved: Moved[] }
export function roadside(base: Track, back: boolean, cover: Cover): Roadside {
  const gone = new Set<number>(), moved: Moved[] = [], at = { s: 0, d: 0 }, w = { x: 0, y: 0, z: 0 };
  const shows = (q: Solid) => { base.project(q.x, q.y, NaN, at); return !!base.meta.arrows?.some(a => !!a[3] === back && Math.abs(a[0] - at.s) < .5 && Math.sign(a[1]) === Math.sign(at.d)); };
  base.solids.forEach((q, i) => {
    // the arrows of a road that was built for its rally belong there: one set for each direction
    if ((q.type === 'board' && !shows(q)) || q.type === 'post' || (q.type === 'pole' && cover !== 'snow' && cover !== 'thin')) { gone.add(i); return; } if (q.type !== 'sign' && q.type !== 'tape') return;
    base.project(q.x, q.y, NaN, at); if (q.type === 'tape') { if (back && at.s > ROAD.tape[0] && at.s < ROAD.tape[1]) gone.add(i); return; }
    if (!ROAD.race.some(s => Math.abs(s - at.s) < 1)) { gone.add(i); return; } if (!back) return;
    const s = base.length - at.s, there = base.sample(s), side = -Math.sign(at.d), edge = side < 0 ? there.edgeL : there.edgeR, d = side * Math.max(Math.abs(at.d), Math.abs(edge) + .6); base.toWorld(s, d, w);
    moved.push({ solid: i, x: w.x, y: w.y, z: base.height(s, d), turn: there.heading + Math.PI - base.sample(at.s).heading });
  });
  return { gone, moved };
}

/** Smooth noise −1 … 1 with a stone about every metre, on the road only: it fades out at 2.4 to 3 m from the middle. */
function bumps(s: number, d: number) {
  const side = Math.min(1, Math.max(0, (3 - Math.abs(d)) / .6)); if (!side) return 0; const x = s * 1.1, y = d * 1.6 + 50, i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), n = (p: number, q: number) => { let h = Math.imul(p, 374761393) + Math.imul(q, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 2147483648 - 1; };
  return side * ((n(i, j) * (1 - a) + n(i + 1, j) * a) * (1 - b) + (n(i, j + 1) * (1 - a) + n(i + 1, j + 1) * a) * b);
}

export class Laid {
  readonly meta: TrackMeta; readonly length: number; readonly solids: Solid[]; readonly runMeta = null; readonly runTime = 0; /** factor of the friction, read by the car */ readonly grip: number;
  private base: Track; private back: boolean; private k: (typeof COVERS)[Cover];

  constructor(base: Track, back: boolean, cover: Cover, tyre = 1, leaves?: Leaves) { this.base = base; this.back = back; this.k = COVERS[cover]; this.grip = this.k.grip * tyre; this.length = base.length; const R = roadside(base, back, cover); this.gone = R.gone; this.clearing(leaves && (!ROAD.light || ROAD.light.season) ? LANDS[leaves].open : 0); for (const m of R.moved) { const q = base.solids[m.solid]; this.gone.add(m.solid); this.moved.push({ ...q, x: m.x, y: m.y, top: q.top - base.height(...this.foot(q)) + m.z }); } this.solids = base.solids.slice(); for (const q of this.moved) this.solids[q.index] = q; this.meta = back && base.meta.jump ? { ...base.meta, jump: base.length - base.meta.jump } : base.meta; }

  private gone: Set<number>; private moved: Solid[] = [];
  /** Trees that the picture leaves out do not stop a car. Their places are a little off here, so a tree at the edge of a square may be seen and let the car through, but nothing that cannot be seen stops it. */
  private clearing(share: number) { if (share) this.base.solids.forEach((q, i) => { if (q.type === 'tree' || q.type === 'bush') for (const x of [-.3, 0, .3]) for (const y of [-.3, 0, .3]) if (treeless(q.x + x, q.y + y, share)) { this.gone.add(i); return; } }); }
  private foot(q: Solid): [number, number] { const p = this.base.project(q.x, q.y); return [p.s, p.d]; }
  private s(s: number) { return this.back ? this.length - s : s; }
  private d(d: number) { return this.back ? -d : d; }
  /** More things to hit, numbered after those of the road. Before a car is built on it. */
  put(list: Solid[]) { for (const q of list) { this.solids[q.index] = q; this.moved.push(q); } }
  /** Place on the road of the film, and the other way round. */
  home(p: StagePoint): StagePoint { p.s = this.s(p.s); p.d = this.d(p.d); return p; }

  sample(s: number, out: CentrePoint = centrePoint()): CentrePoint {
    this.base.sample(this.s(s), out); if (!this.back) return out;
    out.s = this.length - out.s; out.heading += Math.PI; out.slope = -out.slope; out.curvature = -out.curvature; out.bank = -out.bank; const e = out.edgeL; out.edgeL = out.edgeR; out.edgeR = e; out.lineD = -out.lineD; return out;
  }
  profile(s: number) { return this.base.profile(this.s(s)); }
  toWorld(s: number, d: number, out: Vec3 = { x: 0, y: 0, z: 0 }) { return this.base.toWorld(this.s(s), this.d(d), out); }
  project(x: number, y: number, hintS = NaN, out: StagePoint = { s: 0, d: 0 }) { return this.home(this.base.project(x, y, this.s(hintS), out)); }
  height(s: number, d: number) { const h = this.base.height(this.s(s), this.d(d)), k = this.k.bumps; return k ? h + k * bumps(this.s(s), this.d(d)) : h; }
  normal(s: number, d: number, out: Vec3 = { x: 0, y: 0, z: 1 }, e = .09) { return this.base.normal(this.s(s), this.d(d), out, e); }
  surface(s: number, d: number, out: SurfacePoint = surfacePoint()) { const k = this.k; this.base.surface(this.s(s), this.d(d), out); if (k.ice) out.ice = k.ice * Math.min(1, Math.max(0, (out.water - .001) / .003)); out.water *= k.water; out.soft *= k.soft; if (k.dirt > out.dirt) out.dirt = k.dirt; if (k.dirt > 0) out.patch = 0; return out; }
  solidsNear(x: number, y: number, r: number, out: Solid[] = []) {
    this.base.solidsNear(x, y, r, out); let n = 0; for (const q of out) if (!this.gone.has(q.index)) out[n++] = q; out.length = n;
    for (const q of this.moved) { const a = q.x - x, b = q.y - y, l = r + q.r; if (a * a + b * b < l * l) out.push(q); } return out;
  }
}
export const lay = (base: Track, back: boolean, cover: Cover, tyre = 1, leaves?: Leaves): Track => new Laid(base, back, cover, tyre, leaves) as unknown as Track;
