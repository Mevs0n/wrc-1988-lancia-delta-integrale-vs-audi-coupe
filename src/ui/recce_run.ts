/**
 * The small game of the loading screen, without anything that draws: a forest road without end, seen from above, and a car that is thrown sideways through it.
 * Points come from sliding. They pile up in a chain with a factor that grows, faster beside the edge of the road, and count only when the slide ends well: who leaves the road loses the chain.
 * Metres and seconds; y runs up the page, x to the right, z up, angles from the y axis to the right.
 */
export interface Bend { /** where it begins, where the new direction is reached */ from: number; to: number; /** direction before and after */ a: number; b: number; /** 1 = tightest … 6 = nearly straight, as in the pace notes */ grade: number; /** a straight with a crest at this place */ crest?: number }
export type Kind = 'fan' | 'sheep' | 'log';
export interface Thing { kind: Kind; x: number; y: number; z: number; /** speed */ u: number; v: number; w: number; /** angle; for a log the direction it lies in */ turn: number; /** was struck and flies */ hit: boolean; /** has been passed */ gone: boolean; /** half the length of a log; how soon a spectator jumps (m) */ size: number; side: number; look: number }
/** What the card shows and plays: a word at a place. */
export interface News { what: 'bank' | 'close' | 'hit' | 'sheep' | 'jump' | 'land' | 'factor' | 'crash'; text: string; x: number; y: number; worth: number }

const STEP = 1, AHEAD = 260, GRAVITY = 11;
const smooth = (t: number) => t * t * (3 - 2 * t);

/** The centre line and what stands on it. It is made while it is driven, and what lies far behind is forgotten. */
export class Trail {
  private bends: Bend[] = []; private xs = [0]; private first = 0; private seeds = [1, 1]; private jumped = 0; private planned = 26; things: Thing[] = [];
  constructor(seed: number) { this.seeds = [seed >>> 0, seed * 31 + 7 >>> 0]; this.bends.push({ from: 0, to: 24, a: 0, b: 0, grade: 6 }); this.reach(0); }
  /** Two rows of numbers, one for the road and one for what stands on it: the road is the same however far it is made at once. */
  private random(row = 0) { let t = this.seeds[row] = this.seeds[row] + 0x6d2b79f5 >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }

  /** Makes the road as far as it can be seen from y. */
  reach(y: number) {
    while (this.bends.at(-1)!.to < y + AHEAD) this.bend();
    while (this.first + (this.xs.length - 1) * STEP < y + AHEAD - 40) this.xs.push(this.xs.at(-1)! + Math.tan(this.angle(this.first + (this.xs.length - .5) * STEP)) * STEP);
    while (this.planned < y + AHEAD - 90) this.place();
    if (y - 60 > this.first + 200) { const n = Math.floor((y - 60 - this.first) / STEP); this.xs.splice(0, n); this.first += n * STEP; this.things = this.things.filter(t => t.y > y - 40); }
    while (this.bends.length > 2 && this.bends[1].from < this.first) this.bends.shift();
  }
  private bend() {
    const last = this.bends.at(-1)!, hard = Math.min(1, last.to / 1500), limit = .62 + .3 * hard, a = last.b;
    if (last.to > 70 && last.to - this.jumped > 170 && this.random() < .6) { const from = last.to + 4; this.jumped = from; this.bends.push({ from, to: from + 58, a, b: a, grade: 6, crest: from + 12 }); return; }
    let b = (this.random() * 2 - 1) * limit; if (Math.abs(b - a) < .45) b = a > 0 ? a - .45 - this.random() * .5 : a + .45 + this.random() * .5;
    const turn = Math.abs(b - a), length = 13 + turn * (27 - 7 * hard) * (.8 + this.random() * .5), from = last.to + 3 + this.random() * (22 - 12 * hard);
    this.bends.push({ from, to: from + length, a, b, grade: Math.max(1, Math.min(6, Math.round(7.6 - turn / length * 160))) });
  }
  /** The next thing beside or on the road. */
  private place() {
    const R = () => this.random(1), y = this.planned, near = this.bends.find(q => q.crest && y > q.crest - 14 && y < q.to), add = (kind: Kind, off: number, at: number, size: number, turn = 0) => { const a = this.angle(at); this.things.push({ kind, x: this.x(at) + off / Math.cos(a), y: at, z: 0, u: 0, v: 0, w: 0, turn, hit: false, gone: false, size, side: Math.sign(off) || 1, look: Math.floor(R() * 5) }); }, h = this.half(y), what = R();
    if (y > 150 && !near && what < .26) { const side = R() < .5 ? -1 : 1, n = h * .5; add('log', side * (h + .5 - n), y, n, this.angle(y)); }
    else if (y > 110 && what < .46) { const n = 1 + Math.floor(R() * 3), side = R() < .5 ? -1 : 1; for (let i = 0; i < n; i++) { add('sheep', side * (h * .2 + R() * h * .9), y + i * 2.4, 1); this.things.at(-1)!.u = -side * (.4 + R()); } }
    else { const n = 5 + Math.floor(R() * 6), side = R() < .5 ? -1 : 1, across = y < 30 || R() < .35; for (let i = 0; i < n; i++) add('fan', across ? (R() * 2 - 1) * h : (R() < .72 ? side : -side) * (h - 1.5 + R() * 2.6), y + R() * 12, 9 + R() * 9); }
    this.planned = y + 20 + R() * (34 - 14 * Math.min(1, y / 1500));
  }
  /** Direction of the road. */
  angle(y: number) { for (let i = this.bends.length; i--;) { const q = this.bends[i]; if (y >= q.from) return y >= q.to ? q.b : q.a + (q.b - q.a) * smooth((y - q.from) / (q.to - q.from)); } return this.bends[0].a; }
  x(y: number) { const t = Math.max(0, Math.min(this.xs.length - 1.001, (y - this.first) / STEP)), i = Math.floor(t); return this.xs[i] + (this.xs[i + 1] - this.xs[i]) * (t - i); }
  /** Half the width: narrower the farther one gets. */
  half(y: number) { return 6 - 1.8 * Math.min(1, y / 1500); }
  /** The bend that comes next. */
  next(y: number): Bend | undefined { return this.bends.find(q => q.from > y); }
  /** The crests between two places. */
  crests(from: number, to: number) { return this.bends.filter(q => q.crest && q.crest > from && q.crest <= to).map(q => q.crest!); }
}

/** Longest step in seconds. While the game loads, the page can stand still for a second: then the car stands still too and does not jump. */
export const LONGEST = 1 / 30;
/** After such a gap (s) the car starts slowly again: the driver has to find the road first. */
const GAP = .15;
/** How far the middle of the car may leave the road: grass first, then the trees. */
const VERGE = 1.7;
/** How quickly the car straightens itself (1/s); the angle between nose and way from which on it is a slide; how long a chain lives without one (s); the highest factor */
const HELP = 3.2, SLIDE = .15, HOLD = .85, TOP = 9;

export class Run {
  readonly trail: Trail; x = 0; y = 0; z = 0; /** where the car points */ yaw = 0; /** where it goes */ way = 0; steer = 0; speed = 19; off = false; /** on the grass */ grass = false; /** points that are safe */ points = 0; /** points that can still be lost, and their factor */ chain = 0; factor = 1; news: News[] = [];
  private climb = 0; private ease = 0; private grown = 0; private calm = 0; private flown = 0;
  constructor(seed: number) { this.trail = new Trail(seed); }
  get slip() { return this.yaw - this.way; } get sliding() { return !this.off && this.z <= 0 && !this.grass && Math.abs(this.slip) > SLIDE; } get score() { return Math.round(this.points); }
  /** 1 = the chain is fresh, 0 = it is counted now */
  get left() { return this.chain ? Math.max(0, 1 - this.calm / HOLD) : 0; }

  /** real = seconds since the last picture, turn = −1 (left) … 1 (right) */
  update(real: number, turn: number) {
    if (this.off) return; if (real > GAP) this.ease = 0; const dt = Math.min(real, LONGEST); this.ease = Math.min(1, this.ease + dt / .6);
    const k = dt * (.25 + .75 * this.ease), T = this.trail, y0 = this.y, air = this.z > 0; this.speed += ((19 + 14 * (1 - Math.exp(-this.y / 1100))) * (this.grass ? .7 : 1) - this.speed) * (1 - Math.exp(-k * 1.6));
    this.steer += (turn - this.steer) * (1 - Math.exp(-k * 16)); this.yaw = Math.max(-1.35, Math.min(1.35, this.yaw + this.steer * (air ? .9 : 1.35 + this.speed * .026) * k)); if (!air) this.way += (this.yaw - this.way) * (1 - Math.exp(-k * 3.2));
    if (!air && Math.abs(turn) < .1) this.yaw += (this.way + (T.angle(this.y + this.speed * .2) - this.way) * .35 - this.yaw) * (1 - Math.exp(-k * HELP));                     // hands off: the slide ends, and the car looks a little along the road
    this.x += Math.sin(this.way) * this.speed * k; this.y += Math.cos(this.way) * this.speed * k; T.reach(this.y); this.points += Math.max(0, this.y - y0);
    if (air) { this.climb -= GRAVITY * k; this.z += this.climb * k; this.flown += k; if (this.z <= 0) { this.z = 0; this.climb = 0; this.add(60, 'land', 'JUMP'); } } else if (T.crests(y0, this.y).length) { this.climb = 5.2; this.z = .01; this.flown = 0; this.tell('jump', '', 0); }
    const off = Math.abs(this.x - T.x(this.y)) * Math.cos(T.angle(this.y)), half = T.half(this.y); this.grass = this.z <= 0 && off > half; if (this.z <= 0 && off > half + VERGE) return this.crash('TREE');
    // the chain
    if (this.sliding) { const edge = off > half - 1.7 ? 2 : 1; this.calm = 0; this.chain += Math.min(.8, Math.abs(this.slip)) * 130 * edge * k; this.grown += k * edge * 1.5; if (this.grown > 1) { this.grown = 0; if (this.factor < TOP) { this.factor++; this.tell('factor', `×${this.factor}`, this.factor); } } }
    else if (this.chain && this.z <= 0) { this.calm += k; if (this.calm > HOLD) this.bank(); }
    this.meet(k);
  }
  private tell(what: News['what'], text: string, worth: number) { this.news.push({ what, text, x: this.x, y: this.y, worth }); }
  private add(n: number, what: News['what'], text: string) { this.chain += n; this.calm = 0; this.tell(what, `${text} +${n}`, n); }
  private bank() { const n = Math.round(this.chain * this.factor); this.points += n; this.chain = 0; this.factor = 1; this.grown = 0; if (n >= 20) this.tell('bank', `+${n}`, n); }
  private crash(text: string) { this.off = true; this.chain = 0; this.factor = 1; this.tell('crash', text, 0); }

  /** People, sheep and logs. */
  private meet(k: number) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw); for (const t of this.trail.things) {
      if (t.y > this.y + 45) break; if (t.hit) { t.x += t.u * k; t.y += t.v * k; t.z = Math.max(0, t.z + t.w * k); t.w -= GRAVITY * k; if (t.z > 0) t.turn += 11 * t.side * k; else { t.u *= 1 - 4 * k; t.v *= 1 - 4 * k; } continue; }
      if (t.kind === 'sheep') t.x += t.u * k; const ahead = t.y - this.y;
      if (t.kind === 'fan' && ahead < t.size && ahead > -3) { const d = Math.abs(t.x - this.trail.x(t.y)); if (d < this.trail.half(t.y) + 2) { t.x += t.side * 5.2 * k; t.w = 1; } else t.w = 0; }      // out of the way, at the last moment
      // place in the frame of the car, 4 m long and 1.7 m wide
      const dx = t.x - this.x, dy = t.y - this.y, side = dx * c - dy * s, front = dx * s + dy * c, low = this.z < (t.kind === 'log' ? .5 : 1.1);
      if (t.kind === 'log') { const n = Math.max(-t.size, Math.min(t.size, -(dx * Math.cos(t.turn) - dy * Math.sin(t.turn)))), px = dx + n * Math.cos(t.turn), py = dy - n * Math.sin(t.turn); if (low && Math.abs(px * c - py * s) < .85 && Math.abs(px * s + py * c) < 2.1) return this.crash('LOG'); }
      else if (low && Math.abs(side) < (t.kind === 'fan' ? 1.15 : 1.35) && Math.abs(front) < 2.4) {
        t.hit = true; t.side = Math.sign(side) || 1; t.u = Math.sin(this.way) * this.speed * .8 + c * t.side * 5; t.v = Math.cos(this.way) * this.speed * .9; t.w = 6.5; t.z = .1;
        if (t.kind === 'fan') { this.speed *= .97; this.add(25, 'hit', ['SORRY!', 'OOPS!', 'PARDON!', 'SCUSI!', 'HOPPLA!'][t.look]); } else { this.speed *= .62; this.chain = 0; this.factor = 1; this.grown = 0; this.tell('sheep', 'BAA! Chain lost', 0); } continue;
      }
      if (!t.gone && front < -2.4) { t.gone = true; if (Math.abs(side) < 2.3 && t.kind !== 'log') this.add(15, 'close', 'CLOSE'); else if (t.kind === 'log' && this.z > 0) this.add(40, 'close', 'OVER IT'); }
    }
  }
}
