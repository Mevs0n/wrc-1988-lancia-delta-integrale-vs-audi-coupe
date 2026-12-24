/** A season: which stages the player has driven and everything that follows from it. Pure logic, no DOM.
 *
 *  Only the choice of the player, a number for the luck of the others and the own times are kept (localStorage); the times of the rivals and all tables are computed from them, always the same. */
import { BEST, EXTRA, GROUP_POINTS, LEVELS, MAKE_BEST, MAKE_POINTS, POINTS, RALLIES, TEAMS, MODELS, rightTyre, timesOn, type Entry, type Rally, type Team } from './data.ts';
import type { Course } from '../game/game.ts';

export interface Save { v: 1; team: string; level: number; luck: number; /** own times: per rally, per stage, in seconds with the penalties */ runs: number[][]; /** name of the tyres chosen at the last service of this rally */ tyre?: string }
/** A crew in a rally; you: the player. out = number of the stage where it stopped for good, Infinity = never. */
export interface Crew extends Entry { you: boolean; out: number }
/** A line of a result; time null = out; times are whole seconds, as they were taken in 1988 */
export interface Placed { crew: Crew; place: number; time: number | null; gap: number }
export interface Score { name: string; make: string; you: boolean; points: number; /** points of every rally that is over, null = none */ each: (number | null)[]; /** results that do not count, because there are enough better ones */ dropped: boolean[]; place: number }

const KEY = 'rally1988.season';
/** A number 0…1 that belongs to these words, for the luck. */
export function dice(...of: (string | number)[]): number { let h = 2166136261; for (const c of of.join('/')) h = Math.imul(h ^ c.codePointAt(0)!, 16777619); h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); return ((h ^ h >>> 16) >>> 0) / 4294967296; }
/** Luck that is mostly small: −1…1 */
const bell = (...of: (string | number)[]) => (dice(...of, 'a') + dice(...of, 'b') + dice(...of, 'c')) / 1.5 - 1;
/** Real gaps, but nobody falls hopelessly behind on a stage of a minute. */
const gapOf = (x: number) => x < .06 ? x : .06 + (x - .06) * .4;

export interface Finisher { name: string; make: string; group: 'A' | 'N'; you?: boolean }
/** Points of one rally for the makes: the best car of each. `list` = who finished, in order. */
export function makePoints(list: Finisher[]): Map<string, number> { const out = new Map<string, number>(), n = { A: 0, N: 0 }; list.slice(0, 10).forEach((f, i) => { const g = n[f.group]++; if (!out.has(f.make)) out.set(f.make, MAKE_POINTS[i] + (GROUP_POINTS[g] ?? 0)); }); return out; }
/** The championship after these rallies: the best results count, a tie goes to the better single results, then to who had them first (juwra.com, About tiebreaking rules; it does not say since which year). */
export function table(rallies: { makes: boolean; list: Finisher[] }[]): { drivers: Score[]; makes: Score[] } {
  const D = new Map<string, Score>(), M = new Map<string, Score>(), put = (T: Map<string, Score>, name: string, make: string, you: boolean, r: number, p: number) => { let s = T.get(name); if (!s) T.set(name, s = { name, make, you, points: 0, each: rallies.map(() => null), dropped: rallies.map(() => false), place: 0 }); s.make = make; s.each[r] = p; };
  rallies.forEach(({ makes, list }, r) => { list.forEach((f, i) => { if (i < 10 || f.you) put(D, f.name, f.make, !!f.you, r, POINTS[i] ?? 0); }); if (makes) for (const [m, p] of makePoints(list)) put(M, m, m, false, r, p); });
  const order = (T: Map<string, Score>, best: number) => { const all = [...T.values()], top = (s: Score) => s.each.map(p => p ?? 0).sort((a, b) => b - a); for (const s of all) { s.points = top(s).slice(0, best).reduce((a, b) => a + b, 0); s.each.map((p, r) => ({ p: p ?? 0, r })).sort((a, b) => b.p - a.p).slice(best).forEach(q => { s.dropped[q.r] = q.p > 0; }); } const less = (a: Score, b: Score) => { if (a.points !== b.points) return b.points - a.points; const x = top(a), y = top(b), i = x.findIndex((p, k) => p !== y[k]); if (i >= 0) return y[i] - x[i]; for (const p of new Set(x)) if (p > 0) { const u = a.each.flatMap((q, r) => q === p ? [r] : []), v = b.each.flatMap((q, r) => q === p ? [r] : []), k = u.findIndex((r, n) => r !== v[n]); if (k >= 0) return u[k] - v[k]; } return 0; }; all.sort(less); all.forEach((s, i) => { s.place = i && !less(all[i - 1], s) ? all[i - 1].place : i + 1; }); return all; };
  return { drivers: order(D, BEST), makes: order(M, MAKE_BEST) };
}

export class Season {
  readonly save: Save; /** name of the player */ name: string;
  constructor(save: Save, name: string) { this.save = save; this.name = name; }
  static start(team: string, level: number, name: string, luck = Math.floor(Math.random() * 1e9)) { return new Season({ v: 1, team, level, luck, runs: [] }, name); }
  static load(name: string): Season | null {
    try { const o = JSON.parse(localStorage.getItem(KEY) ?? 'null'); if (o?.v !== 1 || !TEAMS.some(t => t.id === o.team) || !LEVELS[o.level] || !Number.isFinite(o.luck) || !Array.isArray(o.runs)) return null; const runs: number[][] = []; for (const r of o.runs.slice(0, RALLIES.length)) { if (!Array.isArray(r) || !r.every(t => Number.isFinite(t) && t > 0) || r.length > RALLIES[runs.length].stages.length) break; runs.push(r); if (r.length < RALLIES[runs.length - 1].stages.length) break; } return new Season({ v: 1, team: o.team, level: o.level, luck: o.luck, runs, tyre: typeof o.tyre === 'string' ? o.tyre : undefined }, name); } catch { return null; }
  }
  keep() { try { localStorage.setItem(KEY, JSON.stringify(this.save)); } catch { /* private window */ } }

  get team(): Team { return TEAMS.find(t => t.id === this.save.team)!; }
  /** the rally that is on, or the next one; the number of rallies when all are over */
  get at() { const n = this.save.runs.length; return n && !this.over(n - 1) ? n - 1 : n; }
  /** the stage that comes next in that rally */
  get stage() { return this.save.runs[this.at]?.length ?? 0; }
  get done() { return this.at >= RALLIES.length; }
  over(r: number) { return this.save.runs[r]?.length === RALLIES[r].stages.length; }

  /** The player has finished the next stage. */
  finish(time: number) { if (this.done) return; const r = this.at; (this.save.runs[r] ??= []).push(time); if (this.over(r)) delete this.save.tyre; }

  private crews: Crew[][] = [];
  /** The crew that leaves its place to the player: the one of the seat, else one with the same car in group A, first of all one of the team itself that did not finish. Nobody with that car: null, the player is one more. */
  private leaves(r: number): Entry | null { const T = this.team, car = this.carIn(r), same = RALLIES[r].field.filter(e => e.car === car && e.group === 'A'), gone = same.filter(e => e.why); return RALLIES[r].field.find(e => e.make === T.make && e.driver === T.seat) ?? gone.findLast(e => e.entrant === T.name) ?? gone.at(-1) ?? same.at(-1) ?? null; }
  /** The car of the player's team in this rally: that of the crew whose seat it is, else the usual one, unless the team itself came with another or the usual one was not there yet. */
  private carIn(r: number): string { const T = this.team, own = RALLIES[r].field.filter(e => e.make === T.make), seat = own.find(e => e.driver === T.seat), early = T.early && r < RALLIES.findIndex(R => R.code === T.early!.until) ? T.early.car : null; return seat?.car ?? (own.some(e => e.car === T.car) ? undefined : own.find(e => e.entrant === T.name)?.car ?? (T.id === 'ford' ? own[0]?.car : undefined)) ?? early ?? T.car; }
  /** The model that the game drives in this rally. */
  model(r: number) { return MODELS[this.carIn(r)] ?? this.team.drive; }
  /** Whose place the player has in this rally. */
  instead(r: number) { return this.leaves(r); }
  /** What the game adds to the history of this rally: a car that nobody in its list had, a model that stands in for another one. */
added(r: number): string { const car = this.carIn(r), name = car.slice(this.team.make.length + 1), old = this.leaves(r); return (old ? `. You drive in place of ${old.driver}` : `. No ${name} in the list of 1988, yours is an extra entry`) + (car === 'Audi 90 Quattro' ? '. The 90 is drawn as the Coupé' : MODELS[car] ? '' : `. The ${name} is not built yet, another car stands in`); }
  /** Who starts: the crews that really did, with the player in place of one of them. */
  field(r: number): Crew[] {
    if (this.crews[r]) return this.crews[r]; const T = this.team, old = this.leaves(r), seat = old?.driver === T.seat ? old : null;
    return this.crews[r] = [...RALLIES[r].field.filter(e => e !== old).map(e => ({ ...e, you: false, out: e.out ?? Infinity })), { no: old?.no ?? EXTRA, driver: this.name, mate: old?.mate ?? T.mate, entrant: old ? old.entrant || old.driver : T.name, make: T.make, car: this.carIn(r), group: 'A', behind: 0, you: true, out: Infinity }];
  }
  /** Time of a rival on a stage. Who was fast there is fast here; the day and the stage add some luck. */
  rival(c: Crew, r: number, k: number): number {
    const S = RALLIES[r].stages[k], b = timesOn(S, RALLIES[r].firm), luck = this.save.luck, form = .012 * bell(luck, r, c.driver), run = .011 * bell(luck, r, k, c.driver); return b.time * b.people * LEVELS[this.save.level].k * (1 + gapOf(c.behind) + form + run);
  }
  private time(c: Crew, r: number, k: number): number | null { return c.you ? this.save.runs[r]?.[k] ?? null : k >= c.out ? null : this.rival(c, r, k); }

  /** The clocks of 1988 showed whole seconds. In a rally the better time on the first stage where they differ decides between equal times; on one stage equal times share a place. */
  private place(r: number, stages: number[]): Placed[] {
    const all = this.field(r).map(crew => { const each = stages.map(k => this.time(crew, r, k)), out = each.some(t => t === null); return { crew, each: each.map(t => Math.floor(t ?? 0)), exact: each.reduce<number>((a, t) => a + (t ?? 0), 0), time: out ? null : each.reduce<number>((a, t) => a + Math.floor(t!), 0), place: 0, gap: 0 }; }).filter(p => p.time !== null || !p.crew.you);
    all.sort((a, b) => { if (a.time === null || b.time === null) return a.time !== null ? -1 : b.time !== null ? 1 : b.crew.out - a.crew.out || a.crew.no - b.crew.no; if (a.time !== b.time) return a.time - b.time; const k = a.each.findIndex((t, i) => t !== b.each[i]); return k < 0 ? a.exact - b.exact : a.each[k] - b.each[k]; });
    const first = all[0]?.time ?? 0; return all.map(({ crew, time }, i) => ({ crew, time, place: i + 1, gap: time === null ? 0 : time - first })).map((p, i, L) => { if (stages.length === 1 && i && p.time !== null && p.time === L[i - 1].time) p.place = L[i - 1].place; return p; });
  }
  /** Result of one stage; who had stopped before does not stand in it. */
  stageResult(r: number, k: number) { return this.place(r, [k]).filter(p => p.time !== null || p.crew.out === k); }
  /** The rally after the stages that the player has driven. */
  overall(r: number) { return this.place(r, Array.from({ length: this.save.runs[r]?.length ?? 0 }, (_, k) => k)); }

  /** The championship after the rallies that are over. */
  standings() { const n = this.save.runs.filter((_, r) => this.over(r)).length; return table(RALLIES.slice(0, n).map((R: Rally, r) => ({ makes: R.makes, list: this.overall(r).filter(p => p.time !== null).map(p => ({ name: p.crew.driver, make: p.crew.make, group: p.crew.group, you: p.crew.you })) }))); }

  /** Who takes the title. In 1988 only those who had started at least once outside Europe could, a make also needed eight rallies (juwra.com). The field here is a selection, so a crew counts as started where it stands in it. */
  champion(of: 'drivers' | 'makes'): Score | null { const n = RALLIES.filter((_, r) => this.over(r)).length, was = (s: Score) => { const at = RALLIES.slice(0, n).filter((R, r) => this.field(r).some(c => (of === 'drivers' ? c.driver : c.make) === s.name)); return at.some(R => R.overseas) && (of === 'drivers' || at.length >= 8); }; return this.standings()[of].find(was) ?? null; }

  /** Tyres on the car when it comes to the service: what was chosen last, at the first service the right ones of the first stage. */
  get tyre() { const r = this.at, k = this.stage; return k > 1 && this.save.tyre || rightTyre(RALLIES[r].stages[Math.max(0, k - 1)].cover).name; }
  set tyre(name: string) { this.save.tyre = name; }
  /** What the player hears at the service: who stopped on the stage before the next one. */
  news(r: number, k: number): Crew[] { return this.field(r).filter(c => c.out === k - 1); }
  /** What the game has to drive next. The times to compare with are those of the fastest rival. tyre = the grip of the chosen tyres there. */
  course(tyre = 1): Course { const r = this.at, k = this.stage, S = RALLIES[r].stages[k], best = Math.min(...this.field(r).filter(c => !c.you && k < c.out).map(c => this.rival(c, r, k))); return { number: this.field(r).find(c => c.you)!.no, people: RALLIES[r].people, leaves: RALLIES[r].leaves, red: RALLIES[r].red, firm: RALLIES[r].firm, tyre: tyre === 1 ? undefined : tyre, notes: RALLIES[r].notes, back: S.back, cover: S.cover, sky: S.sky, target: { time: best, splits: timesOn(S).shares.map(x => x * best) } }; }
}
