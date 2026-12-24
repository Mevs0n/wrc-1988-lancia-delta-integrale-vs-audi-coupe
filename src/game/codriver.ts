/** The co-driver: decides once per picture what he says and in which mood. No sound in here, it runs in Node as well (test/codriver.test.ts).
 *
 *  A clip is called "<line>_<mood>" (pipeline/codriver/lines.ts). Lines of corners: grade, side and what is special: "4Llt" = four left, long, tightens; l long, t tightens, o opens, c over crest; ">" in front = "into". Everything else is a reaction.
 *  Moods: 0 = firm, 1 = with pressure, 2 = shouting, 3 = fear of death. */
import type { CarEvent, CarState, HudState } from '../types.ts';
import { clamp } from './mat.ts';
import type { Note } from './stage.ts';

/** What he sees of the drive. */
export interface Eye { car: CarState; hud: HudState; events: readonly CarEvent[]; notes: readonly Note[]; /** the fastest speed (m/s) at each place from which the next corners can still be driven, with full braking (Game.edge) */ edge: (s: number) => number; }
/** A clip to be played in `wait` seconds. cut = the clip before it stops there, counted from its own beginning: always the end of a word. Without it the clip before runs to its end. */
export interface Call { clip: string; wait: number; cut?: number }
/** Seconds of every clip, takes of it as "<clip>.2", "<clip>.3". */
export type Lengths = Record<string, number>;

/** A call ends so many seconds before its corner; the least that still helps; nothing is said earlier than this. */
const AHEAD = 2.4, LEAST = .45, EARLY = 7;
/** Corners nearer than this are one breath: "into". From GAP metres on the distance is called. Without pace notes he reads the arrows from READ metres. */
const LINK = 32, GAP = 48, READ = 70, ARROW = 3;
/** Blows, 0 … 1: from here on he notices, is startled, shouts; at DEATH with more than FAST m/s, or when the car rolls over (rad), he screams for his life. */
const TAP = .08, KNOCK = .2, CRASH = .5, DEATH = .85, FAST = 13, ROLL = 1.05;
/** Irony: how often after something small, seconds between two remarks, seconds without any after a crash. */
const DRY = .45, REST = 14, SHOCK = 15;
/** He is one man with one mouth. Only a crash interrupts him, at the end of the word, and CHOKE seconds later comes one scream, which nothing interrupts. Everything else waits until he has finished and has taken breath:
 *  before "into", before the next corner, before anything else. */
export const CHOKE = .12; const INTO = .08, BREATH = .2, PAUSE = .4;
/** One accident, one short scream, and only if the car has rolled one short sentence (Michal: he swears for too long), whatever the car hits on its way: the accident is over when it has driven on the road for CALM seconds. The same sentence comes back after SAME seconds at the earliest, the same kind of remark after KIND; after a scream, and after the sentence that follows it, he is silent for HUSH. */
const CALM = 3, SAME = 120, KIND = 10, HUSH = 1.05;
/** What he would like to say as soon as he may; after `until` it is stale. The higher rank stays. */
interface Wish { line: string; mood: number; every: number; until: number; rank: number; breath: number }
/** "Slow down!": REACT seconds from its first sound until the car is over the edge; the foot has been down for FOOT seconds; the corner takes away more than a third of the speed (BIG); not again for RARE seconds. Corners are read NOTED seconds before that edge at the latest. */
const REACT = .3, FOOT = 1, BIG = 1.7, RARE = 60, NOTED = 1.7;
/** Said even if the sentence is not new. */
const MUST = new Set(['ready', '3', '2', '1', 'go', 'brake', 'reset', 'wrong', 'stuck']);
/** Clips that belong to the reading; between two others he is silent for HUSH. */
const READS = /^(>?[1-6][LR]|d\d|jump|arrow)/;
const FAR = [50, 70, 100, 150, 200] as const;

/** "4 left long tightens into 3 right" → "4Llt". */
export function lineOf(n: Note): string {
  if (!n.grade) return n.text.startsWith('jump') ? 'jump' : ''; const own = n.text.split(' into ')[0], has = (w: string) => own.includes(w);
  return n.grade + (n.side < 0 ? 'L' : 'R') + (has('long') ? 'l' : '') + (has('tightens') ? 't' : has('opens') ? 'o' : '') + (has('over crest') ? 'c' : '');
}

export class CoDriver {
  private t = 0; private free = 0; /** the note that comes next */ private at = 0; private told = 0; private phase = ''; private s = 0; /** 0 calm … 1 wild */ heat = 0;
  private after: Record<string, number> = {}; private taken: Record<string, number> = {}; private slide = 0; private off = 0; private still = 0; private splits = 0; private split = -1; private crashes = 0; private quiet = 0; private warned = -1; /** how fast the car gathers speed, m/s² */ private gain = 0; private v = 0; /** he has shouted "Slow down!" and the car is still too fast */ private shouted = -1; private foot = 0; private dt = 0; private quietUntil = 0; private rare = RARE; private trust = 1; /** the note before which the distance was called */ private spaced = -1; private pushed = false; /** until when a dry remark waits for a gap; none before `serious` */ private dry = -1; private serious = -1; private shock = -1; private over = false; private seed = Math.random() * 1e6 | 0; private go = false; private ended = -1; private lines: string[] = []; private notes: readonly Note[] | null = null;
  private sec: Lengths; private breaks: Record<string, number[]>; private wish: Wish | null = null; /** what he says now, since when, and whether nothing may interrupt it */ private now = ''; private since = 0; private wild = false; /** in an accident: how long he has been driving well again, -1 = none; what he has said about it: 1 shout, 2 scream */ private calm = -1; private outcry = 0; /** he reads nothing before */ private hush = -1; private said: Record<string, number> = {};
  /** `breaks`: where words end in a clip, seconds from its beginning. */
  constructor(sec: Lengths, breaks: Record<string, number[]> = {}) { this.sec = sec; this.breaks = breaks; }

  /** Reads he with more pressure? Only when it is really fast, and then for a while: the voice must not jump to and fro. */ private keen = false;
  /** Seconds until he is silent. */
  get talking() { return Math.max(0, this.free - this.t); }
  reset() { this.t = this.free = this.at = this.told = this.slide = this.off = this.still = this.splits = this.crashes = this.quiet = this.heat = 0; this.warned = this.ended = this.spaced = this.dry = this.serious = this.split = this.shock = this.calm = this.hush = -1; this.outcry = 0; this.said = {}; this.wish = null; this.now = ''; this.wild = false; this.over = false; this.shouted = -1; this.foot = this.quietUntil = 0; this.rare = RARE; this.trust = 1; this.pushed = this.go = this.keen = false; this.after = {}; }

  /** Is there a clip of this line, in this mood or in the nearest one? */
  private clip(line: string, mood: number): string { for (const m of [mood, mood - 1, mood + 1, mood - 2, mood + 2, mood - 3]) if (`${line}_${m}` in this.sec) return `${line}_${m}`; return ''; }
  private speak(clip: string, wait = 0, cut?: number): Call | null {
    if (!clip) return null; let n = 1; while (`${clip}.${n + 1}` in this.sec) n++; const k = this.taken[clip] = (this.taken[clip] ?? this.seed) + 1, take = k % n ? `${clip}.${k % n + 1}` : clip; this.said[take] = this.t;
    this.now = take; this.since = this.t + wait; this.free = this.since + this.sec[take]; this.quiet = 0; this.wild = false; return cut === undefined ? { clip: take, wait } : { clip: take, wait, cut };
  }
  /** A reaction, not oftener than every `every` seconds, when he is silent and has taken breath. */
  private react(line: string, mood: number, every: number, breath = PAUSE): Call | null {
    if (this.talking || this.quiet < breath || breath === PAUSE && line !== 'shock' && this.quiet < HUSH && this.now && !READS.test(this.now) || this.t < (this.after[line] ?? -1)) return null; const id = this.clip(line, mood); if (!MUST.has(line) && !this.fresh(id)) return null; const c = this.speak(id); if (c) this.after[line] = this.t + every; return c;
  }
  /** Turns to a take that has not been heard for a while; false = there is none, and he keeps quiet. */
  private fresh(id: string): boolean {
    let n = 1; while (`${id}.${n + 1}` in this.sec) n++; for (let i = 0, k = this.taken[id] ?? this.seed; i < n; i++, k++) { const m = (k + 1) % n; if (this.t - (this.said[m ? `${id}.${m + 1}` : id] ?? -SAME) >= SAME) { this.taken[id] = k; return true; } } return false;
  }
  /** The same for something that has just happened: it waits up to `patience` seconds for the end of the sentence. 0 = asked for again in every picture, as long as it is true. */
  private soon(line: string, mood: number, every: number, patience: number, rank: number, breath = PAUSE) {
    if (this.t < (this.after[line] ?? -1) || this.wish && this.wish.rank > rank && this.wish.until >= this.t) return; this.wish = { line, mood, every, until: this.t + patience, rank, breath };
  }
  private wished(): Call | null { const w = this.wish; if (!w) return null; if (w.until < this.t) { this.wish = null; return null; } const c = this.react(w.line, w.mood, w.every, w.breath); if (c) this.wish = null; return c; }
  /** A scream: the word that he is saying comes to its end, he chokes, and out it comes. A scream does not interrupt another one. */
  private burst(line: string, mood: number, every: number): Call | null {
    if (this.wild && this.talking || this.t < (this.after[line] ?? -1)) return null; let wait = Math.max(0, CHOKE - this.quiet), cut: number | undefined;
    if (this.talking) { const at = this.t - this.since, all = this.sec[this.now]; cut = this.breaks[this.now]?.find(b => b > at + .03 && b < all - .2); wait = (cut ?? all) - at + CHOKE; }
    const c = this.speak(this.clip(line, mood), wait, cut); if (!c) return null; this.after[line] = this.t + every; for (const q of ['hit', 'off', 'slide', 'wrong', 'back', 'stuck']) this.after[q] = Math.max(this.after[q] ?? 0, this.free + 8); this.wild = true; this.wish = null; this.calm = 0; this.hush = this.free + HUSH; this.told = Math.min(this.told, this.at); this.spaced = -1; return c;
  }

  update(e: Eye, dt: number): Call | null {
    const h = e.hud, c = e.car, ph = h.phase, old = this.phase; this.phase = ph; if (ph === 'pause') { this.phase = old; return null; }
    if (ph === 'countdown' && old !== 'countdown') this.reset(); if (e.notes !== this.notes) { this.notes = e.notes; this.lines = e.notes.map(lineOf); }
    if (ph !== 'countdown' && ph !== 'drive' && ph !== 'finish') { this.free = 0; return null; } this.t += dt; this.quiet = this.talking ? 0 : this.quiet + dt;
    if (ph === 'countdown') { this.s = c.s; const k = h.countdown; return k > 3.2 ? this.react('ready', 0, 60, 0) : k > .2 ? this.react(String(Math.min(3, Math.ceil(k - .1))), 0, 9, 0) : null; }
    if (ph === 'finish') return this.finish(h);
    this.dt = dt; const v = Math.abs(c.speed); if (dt > 0) this.gain += (clamp((v - this.v) / dt, 0, 8) - this.gain) * (1 - Math.exp(-dt / .15)); this.v = v;
    const q = this.happens(e, dt); if (q || this.shock > 0 || this.t < this.hush) return q;          // with the fright in his bones he reads nothing
    this.fast(e); return this.wished() ?? (this.wish ? null : this.reads(e) ?? (h.offRoad ? null : this.news(e)));
  }

  private finish(h: HudState): Call | null {
    if (this.ended < 0) this.ended = this.t; if (this.t < this.ended + .35 || !h.result || this.after.finish || this.talking || this.quiet < PAUSE) return null; const r = h.result, d = r.previousBest === null ? 0 : r.time - r.previousBest; this.after.finish = 1;
    return this.speak(this.clip(d < 0 ? 'win' : this.crashes > 2 ? 'wreck' : d > 6 ? 'lost' : 'close', d < 0 ? 1 : 0));
  }

  /** What has just happened to the car. */
  private happens(e: Eye, dt: number): Call | null {
    const c = e.car, h = e.hud, v = Math.hypot(c.vx, c.vy); let hit = 0, scrape = 0; for (const q of e.events) if (q.type === 'hit') hit = Math.max(hit, q.strength); else if (q.type === 'scrape') scrape = Math.max(scrape, q.strength);
        // drift: the angle between where the car looks and where it goes
    const drift = v > 7 ? Math.abs(Math.atan2(Math.sin(c.yaw - Math.atan2(c.vx, c.vy)), Math.cos(c.yaw - Math.atan2(c.vx, c.vy)))) : 0; if (drift > .42) this.slide += dt; else if (drift < .14) this.slide = 0;
    const want = clamp((v - 14) / 20, 0, 1) + (this.slide > .2 ? .4 : 0) + (h.offRoad ? .5 : 0) + clamp(1 - h.toGo / 350, 0, .5); this.heat = Math.min(1, this.heat + Math.min(1, hit) * .5); this.heat += (Math.min(1, want) - this.heat) * (1 - Math.exp(-dt / (want > this.heat ? 1.2 : 3))); this.keen = this.heat > (this.keen ? .5 : .72);
    if (!this.go) { this.go = true; this.soon('go', 1, 9, .8, 5, 0); return this.wished(); }
    // put back on the road: another place from one picture to the next
    const jumped = Math.abs(c.s - this.s) > v * dt * 4 + 2.5; this.s = c.s; if (jumped) { this.at = 0; while (this.at < e.notes.length && e.notes[this.at].s0 < c.s + 1) this.at++; this.told = this.spaced = this.at; this.off = this.still = this.slide = 0; if (!h.pushed && !this.pushed && this.shock < 0) this.soon('reset', 0, 2, 3, 4); }
    const over = Math.abs(c.roll) > ROLL, rolls = over && !this.over && v > 3; this.over = over; let most = 0; for (const q of e.events) if (q.type === 'hit') most = Math.max(most, Math.hypot(q.vx ?? 0, q.vy ?? 0));
    if (this.calm >= 0) { this.calm = hit > TAP || h.offRoad || over || v < 7 || this.t < this.hush || this.talking ? 0 : this.calm + dt; if (this.calm > CALM) { this.calm = -1; this.outcry = 0; } }
    if (hit > CRASH || rolls) {
      if (this.calm < 0) this.crashes++; this.dry = -1; this.serious = this.t + SHOCK; const worst = rolls || hit > DEATH && most > FAST;
      if (worst && this.outcry < 2) { const first = !this.outcry, q = this.burst('terror', 3, 15); if (q) { this.outcry = 2; if (first && rolls) this.shock = this.free + HUSH; return q; } } else if (!this.outcry) { const q = this.burst('crash', 2, 15); if (q) { this.outcry = 1; return q; } }
    }
    if (this.shock > 0 && this.t > this.shock) { if (this.talking) return null; this.shock = -1; const q = this.react('shock', 2, 60); if (q) this.hush = this.free + HUSH; return q; }
    if (hit > KNOCK || scrape > .5) { this.maybe(); if (this.calm < 0) this.soon('hit', 1, KIND, .5, 1); } if (hit > TAP) this.maybe();
    if (h.pushed && !this.pushed) { this.pushed = true; this.soon('push', 1, 9, 2, 2); } if (!h.pushed && this.pushed) { this.pushed = false; this.soon('thanks', 0, 9, 2, 2); }
    if (h.wrongWay) this.soon('wrong', 1, 20, 0, 2, HUSH);
    if (h.offRoad) { this.off += dt; if (this.off > .35 && v > 9 && this.calm < 0) this.soon('off', 2, KIND, 0, 3); } else if (this.off > 0) { const long = this.off > 1.2; this.off = 0; if (long && v > 4) { if (this.t > this.serious && this.chance() < .5) this.dry = this.t + 5; else if (this.calm < 0) this.soon('back', 0, KIND, 1.5, 1); } }
    this.still = v < 1.2 ? this.still + dt : 0; if (this.still > 4 && !h.pushed && this.shock < 0) this.soon('stuck', 1, 30, 0, 1, HUSH);
    if (this.slide > .55 && drift > .6) this.soon('slide', 1, 10, 0, 1);
    return null;
  }

  /** 0 … 1, another row in every drive. */
  private chance() { this.seed = Math.imul(this.seed, 1103515245) + 12345 & 0x7fffffff; return (this.seed >> 8) % 1000 / 1000; }
  /** Something small has happened: perhaps he has a remark about it. */
  private maybe() { if (this.dry < this.t && this.t > this.serious && this.t > (this.after.dry ?? 0) && this.chance() < DRY) this.dry = this.t + 5; }

  /** Has the next corner to be read now? Corners that follow it closely are counted in, so that the last of them is not too late. */
  private due(e: Eye): boolean {
    const v = Math.max(Math.abs(e.car.speed), 9); let sum = 0; for (let i = this.at; i < Math.min(this.at + 4, e.notes.length); i++) {
      const n = e.notes[i], left = (n.s0 - e.car.s) / v; if (left > EARLY + 4) break; const long = this.sec[this.clip(this.lines[i], 1)] ?? .8; sum += long; if (i === this.at ? left - long < AHEAD || this.tooFast(e, long + NOTED) : left - sum < 1.5 || this.tooFast(e, sum + NOTED)) return (e.notes[this.at].s0 - e.car.s) / v < EARLY;
    } return false;
  }

  /** "Slow down!" is for the moment in which a driver has missed a corner: he still has his foot down on the very edge from which it could just be driven, and it is a corner in which he would really fly off. Whoever lifts, brakes, drives on the limit or slides through hears nothing (Michal: not like a driving school, and he shouted it nearly all the time).
   *  Once in RARE seconds at the most, and when the driver came through without listening he is better than his co-driver thought: then twice as long, and next time only for more. */
  private fast(e: Eye) {
    const v = Math.abs(e.car.speed); this.foot = e.car.throttle > .5 && e.car.brake < .1 ? this.foot + this.dt : 0;
    if (this.shouted > 0 && this.t > this.shouted + 5) { if (this.calm < 0 && this.off === 0) { this.rare = Math.min(this.rare * 2, 240); this.trust += .05; } this.shouted = -1; }
    if (e.hud.blind || e.hud.offRoad || v < 15 || this.foot < FOOT || this.t < this.quietUntil) return; const wait = this.talking + (this.talking ? BREATH : Math.max(0, BREATH - this.quiet)), i = e.notes.findIndex(n => n.s0 > e.car.s + .2 * v);
    if (!this.tooFast(e, wait + REACT)) return; let slow = 99; for (let d = 0; d < 110; d += 5) slow = Math.min(slow, e.edge(e.car.s + d)); if (v < slow * BIG * this.trust) return;
    this.soon('brake', 2, 3, 0, 3, BREATH); if (!wait && this.wish?.line === 'brake') { this.shouted = this.t; this.quietUntil = this.t + this.rare; this.warned = i < 0 ? -1 : e.notes[i].s0; if (i >= 0) this.told = Math.min(this.told, i); }
  }

  /** Will he be faster than the car can bear, `time` seconds from now, if he goes on like this? With the foot down a car is much faster by then. */
  private tooFast(e: Eye, time: number): boolean { const v = Math.abs(e.car.speed), w = v + this.gain * time; return w > e.edge(e.car.s + (v + w) / 2 * time); }

  private reads(e: Eye): Call | null {
    const N = e.notes, s = e.car.s, v = Math.max(Math.abs(e.car.speed), 9); while (this.at < N.length && s > N[this.at].s0 - .2 * v) this.at++;
    if (e.hud.blind) { const n = N[this.at]; if (!n || this.told > this.at || !n.side || n.grade > ARROW || n.s0 - s > READ || this.talking || this.quiet < PAUSE) return null; this.told = this.at + 1; return this.speak(this.clip(n.side < 0 ? 'arrowL' : 'arrowR', 1)); }
    if (this.talking) return null; const i = Math.max(this.at, this.told), n = N[i]; if (!n || !this.lines[i]) { if (n) this.told = i + 1; return null; }
    const was = this.at; this.at = i; const now = this.due(e); this.at = was; const before = N[i - 1], reads = READS.test(this.now) || this.now.startsWith('brake'), linked = reads && i > 0 && this.told === i && this.quiet < INTO + .2 && !!before?.grade && !!n.grade && n.s0 - before.s1 < LINK && s < before.s1 && i <= was + 1 && (n.s0 - s) / v < EARLY - 1; if (this.quiet < (linked ? INTO : reads ? BREATH : PAUSE)) return null; if (!now && !linked) return this.gap(e, i);
    const left = (n.s0 - s) / v, mood = this.warned === n.s0 ? 2 : +this.keen, full = this.clip((linked ? '>' : '') + this.lines[i], mood), bare = this.clip(this.lines[i].slice(0, 2), mood); this.told = i + 1;
    // no time for the whole sentence before "Slow down!" is due: a shorter one, or first the warning and then the corner
    let hold = false; for (const q of [full, this.clip(this.lines[i], mood), bare]) if (q && this.sec[q] < left - LEAST + (q === bare ? .5 : 0)) { if (q[0] !== '>' && this.quiet < BREATH || this.t > this.quietUntil && this.foot > FOOT && this.tooFast(e, this.sec[q] + BREATH + REACT)) { hold = true; continue; } return this.speak(q); }
    if (hold) this.told = i; return null;
  }
  /** Between two corners: how far it is, when there is time to say it. */
  private gap(e: Eye, i: number): Call | null {
    const N = e.notes, a = N[i - 1], b = N[i]; if (e.hud.offRoad || !a || this.told !== i || this.spaced === i || this.quiet > BREATH + .2 || !a.side || e.car.s > a.s1) return null; const d = b.s0 - a.s1; if (d < GAP || this.tooFast(e, .7 + BREATH + REACT)) return null; let f: number = FAR[0]; for (const q of FAR) if (Math.abs(q - d) < Math.abs(f - d)) f = q;
    this.spaced = i; return this.speak(this.clip('d' + f, +this.keen));
  }

  /** Nothing to read: a dry remark, or how the split time was. He never drives his driver on (Michal does not want it). */
  private news(e: Eye): Call | null {
    const h = e.hud, s = e.car.s, n = e.notes[Math.max(this.at, this.told)], room = h.blind ? 9 : n ? (n.s0 - s) / Math.max(Math.abs(e.car.speed), 9) : 9; if (h.splits.length > this.splits + 1 || this.split < 0 && h.splits.length > this.splits) this.split = this.t;
    // only on a straight, in peace, with time enough to finish and to take breath before the next corner; a split is news for a short while
    if (h.splits.length > this.splits && this.t > this.split + 15) { this.splits = h.splits.length; this.split = -1; }
    if (this.talking || this.quiet < PAUSE || this.tooFast(e, 3) || room < 4.5 || this.slide > 0 || this.calm >= 0 || e.notes.some(q => q.grade && s > q.s0 - 2.6 * Math.max(Math.abs(e.car.speed), 9) && s < q.s1)) return null;
    if (this.t < this.dry) { this.dry = -1; return this.react('dry', 0, REST); } if (h.splits.length <= this.splits) return null;
    this.splits = h.splits.length; this.split = -1; const d = h.splits[h.splits.length - 1].delta; return d === null ? null : this.react(d < 0 ? 'up' : 'down', 0, KIND);
  }
}
