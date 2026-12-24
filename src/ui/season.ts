/** The pages of the championship: choice of the seat, calendar with the tables, one rally with its stages. Every sheet is printed paper with tabs. */
import type { RoadId } from '../world/roads';
import { BEST, EXTRA, LEVELS, MAKE_BEST, POINTS, RALLIES, TEAMS, YEAR, tyresFor } from '../season/data';
import type { Rally } from '../season/data';
import type { Placed, Score, Season } from '../season/season';
import { h } from './dom';
import { park } from './park';
import { clock, delta } from './format';
import { hint, type Nav } from './widgets';

const GROUND = { wet: 'Wet tarmac', dry: 'Dry tarmac', gravel: 'Gravel', mud: 'Mud', stones: 'Stones', ice: 'Ice, gravel', frost: 'Ice, snow', patches: 'Snow patches', thin: 'Thin ice', snow: 'Snow' }, SKY = { film: 'Rain', clear: 'Clear', cloudy: 'Cloudy', rain: 'Rain', fog: 'Fog', dusk: 'Dusk', night: 'Night' };
/** 1 → "1st" */
export const nth = (n: number) => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
/** "Massimo Biasion" → "M. Biasion" */
const short = (n: string, you = false) => { if (you) return n; const i = n.indexOf(' '); return i < 0 ? n : n[0] + '. ' + n.slice(i + 1); };

export interface Row { cells: (string | Node)[]; mark?: boolean; faint?: boolean }
/** cols: title and width of every column; act: what Enter does on the line, null = nothing */
export interface Sheet { tab: string; cols: [string, string][]; rows: Row[]; at?: number; none?: string; /** line above the table while this sheet lies on top, instead of the one of the page */ note?: string; act(i: number): { label: string; run(): void } | null }

/** art: a picture at the foot of the paper, below short tables */
export interface Print { title: string; sub: string; box: string; sheets: Sheet[]; art?: Element }

/** Sheets that lie on top of each other, one line is chosen, below them the sign that leads on. `make` prints them again whenever the page comes back. */
export class SheetPage {
  readonly name = 'season'; readonly el: HTMLElement; private tabs = h('div', 'tabs'); private head = h('header'); private sub = h('p'); private about = ''; private th = h('div', 'line th'); private list = h('div', 'lines'); private art = h('div', 'art'); private next = h('button', 'onward'); private sheets: Sheet[] = []; private rows: HTMLElement[] = []; private on = 0; private at = 0;
  constructor(private make: () => Print, private close: () => void, back: Node, first = 0) {
    this.on = first; this.next.type = 'button'; this.next.tabIndex = -1; this.next.addEventListener('click', () => this.sheets[this.on].act(this.at)?.run());
    this.el = h('section', 'page besttimes season', this.tabs, h('div', 'paper sheet', this.head, h('div', 'table', this.th, this.list), this.art), h('div', 'lead', this.next, h('footer', 'hints', hint('Enter', '', 'A'), hint('↑ ↓', 'choose', 'Stick'), hint('← →', 'sheets', 'Stick'), back))); this.el.tabIndex = -1;
  }
  open() { this.print(); this.el.focus({ preventScroll: true }); }
  private print() {
    const { title, sub, box, sheets, art } = this.make(); this.art.replaceChildren(...art ? [art] : []); this.sheets = sheets; this.on = Math.min(this.on, sheets.length - 1); this.about = sub; this.head.replaceChildren(h('div', '', h('h2', '', title), this.sub), h('span', 'box', box));
    this.tabs.replaceChildren(...sheets.map((s, i) => { const b = h('button', 'tab', s.tab); b.type = 'button'; b.tabIndex = -1; b.addEventListener('click', () => this.show(i)); return b; })); this.show(this.on);
  }
  private show(i: number) {
    this.on = i; const S = this.sheets[i]; this.sub.textContent = S.note ?? this.about; [...this.tabs.children].forEach((t, k) => t.classList.toggle('on', k === i)); this.el.style.setProperty('--cols', S.cols.map(c => c[1]).join(' ')); this.th.replaceChildren(...S.cols.map(c => h('span', '', c[0])));
    this.rows = S.rows.map((r, k) => { const e = h('div', 'line' + (r.mark ? ' mark' : '') + (r.faint ? ' faint' : ''), ...r.cells.map(c => h('span', '', c))); e.addEventListener('pointermove', () => { if (this.at !== k) this.choose(k); }); return e; }); this.list.replaceChildren(...this.rows, ...(S.rows.length ? [] : [h('p', 'empty', S.none ?? '')])); this.list.scrollTop = 0; this.art.classList.toggle('off', S.rows.length > 6); this.choose(S.at ?? 0);
  }
  private choose(i: number) { const n = this.rows.length; this.at = n ? Math.max(0, Math.min(n - 1, i)) : 0; this.rows.forEach((r, k) => r.classList.toggle('sel', k === this.at)); this.rows[this.at]?.scrollIntoView({ block: 'nearest' }); const a = this.sheets[this.on].act(this.at); this.next.textContent = a?.label ?? ''; this.next.classList.toggle('off', !a); }
  nav(n: Nav): boolean { const k = this.sheets.length; if (n === 'left' || n === 'right') this.show((this.on + (n === 'left' ? k - 1 : 1)) % k); else if (n === 'up') this.choose(this.at - 1); else if (n === 'down') this.choose(this.at + 1); else if (n === 'ok') this.sheets[this.on].act(this.at)?.run(); else if (n === 'back') this.close(); return true; }
}

const ink = (t: string, n: number) => { const b = h('b', 'inked', t); b.style.setProperty('--n', String(n % 17)); return b; }, time = (t: number) => clock(t, 0, true);
/** 9945 → "2:45:45" */
const hours = (s: number) => [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map((n, i) => i ? String(n).padStart(2, '0') : String(n)).join(':');
/** Which road the stages of a rally are driven on. */
const ROAD: Record<string, string> = { cropton: 'Cropton Forest', langan: 'the Colla di Langan', turini: 'the Col de Turini', evisa: 'the pass between Ota and Evisa', tarzan: 'the stage Tarzan', condor: 'the old road to El Cóndor', leustu: 'the road of Leustu', finntorp: 'a forest road near Finntorp in Värmland', fafe: 'the hills of Lameirinha', lagoa: 'Lagoa Azul near Sintra', wedekind: 'Capitol State Forest', motu: 'Motu Road', radicofani: 'a white road below Radicofani', suswa: 'Mount Suswa', befiat: 'a laterite road near Aké-Béfiat' };
export const roadOf = (R: Rally) => 'Driven on roads after ' + [...new Set(R.stages.map(S => ROAD[S.road!]))].join(' and ');
const crew = (p: Placed) => p.crew.driver;

/** The road under a stage, named after the place on the map it was made from. */
const HERE: Record<RoadId, string> = { film: 'Stand-in road', cropton: 'Cropton Forest', langan: 'Colla di Langan', turini: 'Col de Turini', evisa: 'Ota – Evisa', tarzan: 'Tarzan', condor: 'El Cóndor', leustu: 'Leustu', fafe: 'Fafe', finntorp: 'Finntorp', lagoa: 'Lagoa Azul', wedekind: 'Capitol Forest', motu: 'Motu Road', radicofani: 'Radicofani', suswa: 'Mount Suswa', befiat: 'Aké-Béfiat' };
/** Where ground and weather of a stage come from: Stage.told */
const TOLD: Record<string, string> = { gw: 'Reported', g: 'Partly', w: 'Partly', '': 'Estimated' };
/** What on these sheets is history and what the game made up. */
const RULES: [string, string, string][] = [
  ['Points', 'Places 1 to 10, makes also inside group A or N', 'Real'], ['Title', 'One start outside Europe, a make also eight rallies', 'Real'], ['Equal points', 'The better single results, then who had them first', 'Assumed'],
  ['Rivals', 'Real gaps to the winner, scaled, and some luck', 'Game'], ['Who stopped', 'Real reason and third of the rally, the pace until then', 'Estimated'], ['Conditions', 'Reported: ground and weather as in the reports of 1988. Partly: one of them. Estimated: chosen to fit the rally', 'Partly real'], ['Tyres', 'What the wrong ones cost', 'Estimated'],
  ['Split times', 'Shown while driving, as a help', 'Game'], ['Back to the road', 'Only when you press R (Y on a gamepad), costs 5 seconds', 'Game'], ['Spectators', 'Push a stuck car back, costs only the time', 'Game'], ['Length', 'Every stage is 1.5 km long here; its number, day and length of 1988 are in the itinerary of the rally', 'Game'], ['Safari', 'Stages named after places on the route', 'Game'], ['Audi', 'The game puts these crews together, they entered with different teams', 'Game']];
/** Calendar and tables. rally(r) opens one, again() asks for a new season. */
export function calendar(S: Season, on: { rally(r: number): void; again(): void }): Print {
  const T = S.standings(), over = RALLIES.filter((_, r) => S.over(r)).length, champion = S.done ? S.champion('drivers') : null, maker = S.done ? S.champion('makes') : null, me = T.drivers.find(s => s.you);
  const onward = () => S.done ? { label: 'New season', run: on.again } : { label: `To the ${RALLIES[S.at].name}`, run: () => on.rally(S.at) };
  const points = (list: Score[], what: string): Sheet => ({ tab: what, note: `The best ${what === 'Drivers' ? BEST : MAKE_BEST} results count. The title also takes ${what === 'Drivers' ? 'one start' : 'eight rallies, one of them'} outside Europe.`, none: 'No rally is over yet.', cols: [['', '.7rem'], [what === 'Drivers' ? 'Driver' : 'Make', '1fr'], ['Points', '.95rem'], ...RALLIES.map(R => [R.code, '.52rem'] as [string, string])], at: Math.max(0, list.findIndex(s => s.you)), act: onward, rows: list.map((s, i) => ({ mark: s.you || (what === 'Makes' && s.name === S.team.make), cells: [String(s.place), s.name, ink(String(s.points), i), ...RALLIES.map((_, r) => s.each[r] == null ? '' : s.dropped[r] ? h('s', '', String(s.each[r])) : String(s.each[r]))] })) });
  return { title: `World Rally Championship ${YEAR}`, sub: S.done && champion ? `Champion: ${champion.name}, makes: ${maker?.name ?? 'none'}${me && !champion.you ? `. You are ${nth(me.place)} with ${me.points} points` : ''}` : `${S.team.name}, ${S.team.car}. Every rally on roads made from maps of its country. ${over ? `${over} of ${RALLIES.length} rallies over` : `${RALLIES.length} rallies, three stages each`}${me && over ? `, you are ${nth(me.place)} with ${me.points} points` : ''}`, box: 'WRC', sheets: [
    { tab: 'Calendar', cols: [['', '.7rem'], ['Rally', '3.6rem'], ['Date', '2.7rem'], ['Ground', '1.9rem'], ['Winner', '1fr'], ['You', '.9rem']], at: Math.min(S.at, RALLIES.length - 1), act: r => S.done && r === RALLIES.length - 1 ? { label: 'New season', run: on.again } : S.over(r) ? { label: 'Results', run: () => on.rally(r) } : onward(),
      rows: RALLIES.map((R, r) => { const O = S.over(r) ? S.overall(r) : null, own = O?.find(p => p.crew.you); return { mark: r === S.at, faint: r > S.at, cells: [String(r + 1), h('b', '', R.name), R.date, R.ground, O ? ink(short(crew(O[0]), O[0].crew.you), r) : r === S.at && S.stage ? `${S.stage} of ${R.stages.length} stages driven` : '', own ? ink(nth(own.place), r + 5) : ''] }; }) },
    points(T.drivers, 'Drivers'), points(T.makes, 'Makes'),
    { tab: 'Rules', note: 'What is history here and what is a rule of the game.', cols: [['', '.7rem'], ['Rule', '3rem'], ['How it goes', '1fr'], ['Source', '1.8rem']], act: onward, rows: RULES.map(([a, b, c], i) => ({ cells: [String(i + 1), h('b', '', a), b, c] })) }] };
}

/** One rally: its stages, the result of every stage that is driven and the one of the rally. start() drives the next stage. */
export function rally(S: Season, r: number, on: { start(): void; close(): void }): Print {
  const R = RALLIES[r], over = S.over(r), done = S.save.runs[r]?.length ?? 0, here = r === S.at, next = () => here ? { label: `Start stage ${done + 1}, ${R.stages[done].name}`, run: on.start } : { label: S.done ? 'The championship is over' : 'Championship', run: on.close };
  const result = (list: Placed[], tab: string, final = false): Sheet => ({ tab, act: next, at: list.findIndex(p => p.crew.you), cols: [['', '.7rem'], ['Driver', '3.5rem'], ['Car', '1fr'], ['Group', '.9rem'], ['Time', '1.9rem'], ['Behind', '1.3rem'], ...(final ? [['Points', '.9rem'] as [string, string]] : [])], rows: list.map((p, i) => ({ mark: p.crew.you, faint: p.time === null, cells: [p.time === null ? '–' : String(p.place), h('b', '', crew(p)), p.crew.car, p.crew.group, p.time === null ? p.crew.why ?? 'Retired' : ink(time(p.time), i), p.time !== null && i ? delta(p.gap, 0) : '', ...(final ? [p.time !== null && i < 10 ? ink(String(POINTS[i]), i + 3) : ''] : [])] })) });
  const own = done ? S.overall(r).find(p => p.crew.you)! : null, sheets: Sheet[] = [{ tab: 'Stages', act: next, at: Math.min(done, R.stages.length - 1), cols: [['', '.7rem'], ['Stage', '1fr'], ['Ground', '1.6rem'], ['Weather', '1.1rem'], ['Fastest', '2.9rem'], ['Time', '1.3rem'], ['You', '1.3rem']], rows: R.stages.map((s, k) => { const L = k < done ? S.stageResult(r, k) : null; return { mark: here && k === done, faint: here && k > done, cells: [String(k + 1), h('b', '', s.name), GROUND[s.cover], SKY[s.sky], L ? short(crew(L[0]), L[0].crew.you) : '', L ? ink(time(L[0].time!), k) : '', L ? ink(time(S.save.runs[r][k]), k + 5) : ''] }; }) },
    ...R.stages.slice(0, done).map((_, k) => result(S.stageResult(r, k), `Stage ${k + 1}`))]; if (done) sheets.push(result(S.overall(r), over ? 'Final result' : 'Overall', over));
  if (over) sheets.push({ tab: String(YEAR), note: R.penalties ? 'The real result, time lost at the controls. Stage times are made of it by a rule of the game.' : 'The real result of that year.', act: next, cols: [['', '.7rem'], ['Driver', '3.5rem'], ['Car', '1fr'], ['Group', '.9rem'], [R.penalties ? 'Penalties' : 'Time', '1.9rem'], ['Behind', '1.7rem']], rows: R.field.map((e, i) => ({ faint: !!e.why, cells: [e.why ? '–' : String(i + 1), h('b', '', e.driver), e.car, e.group, e.why ?? hours(R.total + e.gap!), e.gap ? '+' + hours(e.gap) : ''] })) });
  sheets.push({ tab: 'Itinerary', note: R.code === 'EAK' ? 'The Safari had no special stages: these are places on the route.' : 'The stages as they stood in the road book of 1988. Here each is cut to 1.5 km.', act: next, at: Math.min(done, R.stages.length - 1), cols: [['', '.7rem'], ['Stage', '1fr'], ['Number', '1.1rem'], ['Day', '1.2rem'], ['Length', '1.2rem'], ['Conditions', '1.5rem'], ['Driven on', '2.9rem']], rows: R.stages.map((s, k) => ({ mark: here && k === done, cells: [String(k + 1), h('b', '', s.name), s.real ? `SS ${s.real[0]}` : '', s.real ? s.real[2] : '', s.real ? `${s.real[1].toFixed(1)} km` : '', TOLD[s.told ?? ''], s.road ? HERE[s.road] : 'Stand-in road'] })) });
  sheets.push({ tab: 'Entry list', note: `A selection: the first ten and well known crews that did not finish.${S.field(r).some(c => c.no === EXTRA) ? ` Your number ${EXTRA} is an extra entry of the game.` : ''}`, act: next, cols: [['No', '.7rem'], ['Driver', '2.9rem'], ['Co-driver', '3rem'], ['Car', '3.2rem'], ['Entrant', '1fr']], ...(L => ({ at: L.findIndex(c => c.you), rows: L.map(c => ({ mark: c.you, cells: [String(c.no), h('b', '', c.driver), c.mate, c.car, c.entrant || c.driver] })) }))([...S.field(r)].sort((a, b) => a.no - b.no)) });
  return { title: R.name, sub: `${R.date} ${YEAR}, ${R.ground.toLowerCase()}${R.makes ? '' : ', no points for makes'}${R.notes === false ? ', no pace notes' : ''}. ${roadOf(R)}${R.code === 'EAK' ? '. Stages named after places on the route' : ''}${S.added(r)}${own ? `. You are ${nth(own.place)}${own.gap ? `, ${delta(own.gap, 0)} s` : ''}` : ''}`, box: R.code, sheets };
}

/** The service park in front of the second and the third stage: tyres, what the mechanics do, who has stopped. start(grip) drives on. fined = penalties of the last stage in seconds: the car was off the road. */
export function service(S: Season, r: number, fined: number, on: { start(grip: number): void }): Print {
  const R = RALLIES[r], k = S.stage, s = R.stages[k], tyres = tyresFor(s.cover), go = (i: number) => ({ label: `Start with ${tyres[i].name.toLowerCase()}`, run: () => { S.tyre = tyres[i].name; S.keep(); on.start(tyres[i].grip[s.cover]!); } }), plain = () => go(at); let at = 0;
  const old = Math.max(0, tyres.findIndex(t => t.name === S.tyre)), jobs: [string, string][] = [['Wheels', 'Four new tyres, nuts checked'], ['Fuel', 'Filled up for the next stage'], ['Brakes', s.cover === 'dry' ? 'New pads, tarmac is hard on them' : 'Pads checked'], ['Underneath', ['gravel', 'stones', 'mud', 'ice', 'frost', 'thin'].includes(R.stages[k - 1].cover) ? 'Guard taken off, stones and mud cleared out' : 'Looked over, nothing loose'], fined ? ['Suspension', `Straightened after the trip off the road (+${fined.toFixed(0)} s)`] : ['Suspension', 'Looked over, all straight'], ['Windows', 'Washed']];
  const news = S.news(r, k); return { title: 'Service', sub: `Before stage ${k + 1}, ${s.name}: ${GROUND[s.cover].toLowerCase()}, ${SKY[s.sky].toLowerCase()}. ${roadOf(R)}`, art: park(S.team.id), box: R.code, sheets: [
    { tab: 'Tyres', cols: [['', '.7rem'], ['Tyres', '3.6rem'], ['Made for', '4rem'], ['', '1fr']], at: old, act: i => go(at = i), rows: tyres.map((t, i) => ({ cells: [String(i + 1), h('b', '', t.name), t.use, t.name === S.tyre ? 'on the car' : ''] })) },
    { tab: 'Work', cols: [['', '.7rem'], ['Part', '3rem'], ['What the mechanics did', '1fr']], act: plain, rows: jobs.map(([a, b], i) => ({ cells: [String(i + 1), h('b', '', a), h('span', '', b)] })) },
    { tab: 'News', none: 'Nobody stopped on the last stage.', cols: [['No', '.7rem'], ['Stopped', '3.6rem'], ['Car', '4rem'], ['Why', '1fr']], act: plain, rows: news.map(c => ({ cells: [String(c.no), h('b', '', c.driver), c.car, c.why ?? ''] })) }] };
}

/** What the player has chosen in front of a season. */
export interface Seat { team: number; level: number }
export const seatText = (s: Seat) => [TEAMS[s.team].name, `${TEAMS[s.team].car}, with ${TEAMS[s.team].mates}${TEAMS[s.team].id === 'audi' ? ', who entered with different teams' : ''}. You take the seat of ${TEAMS[s.team].seat}`, LEVELS[s.level].name] as const;
export const turnTeam = (s: Seat, d: number) => { s.team = (s.team + d + TEAMS.length) % TEAMS.length; }, turnLevel = (s: Seat, d: number) => { s.level = (s.level + d + LEVELS.length) % LEVELS.length; };
