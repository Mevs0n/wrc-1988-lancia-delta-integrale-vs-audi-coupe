/**
 * The interface of the game: loading screen, menu, instruments, time card. DOM and CSS on top of the canvas, no framework.
 *
 *   const ui = new UI(document.body, loadSettings(), { start, restart, resume, menu, replay, settings, fullscreen });
 *   ui.setTrack(x, y, z, length); ui.loading(.1, 'Road'); … ui.ready();
 *   every frame: game.input.enabled = !ui.modal; ui.update(game.hud, game.playRate);
 *
 * The pages follow hud.phase. While one is open (ui.modal) the interface reads keyboard and gamepad itself and keeps the keys away from the game.
 */
import './type.css';
import './ui.css';
import './book.css';
import { ROAD, wish, type RoadId } from '../world/roads';
import { DEFAULT_SETTINGS, type HudState, type Phase, type RunResult, type Settings } from '../types';
import { isHandheld } from './device';
import { h } from './dom';
import { loadDriver, saveDriver, type Driver } from './driver';
import { EntryForm } from './entry';
import { clock, distance } from './format';
import { Hud } from './hud';
import { drives, drove, following, Invite } from './invite';
import { GAME } from './identity';
import { StageMap } from './map';
import { card, controlsPage, creditsPage, fatalPage, heading, invitation, loadPage, slowGpuNote, type LoadPage } from './pages';
import type { Course } from '../game/game';
import { RALLIES, TEAMS } from '../season/data';
import { Season } from '../season/season';
import { roadOf, SheetPage, calendar, nth, rally, seatText, service, turnLevel, turnTeam, type Seat } from './season';
import { ScreenButton } from './screen';
import { saveSettings } from './settings';
import { List, SettingsRows, hint, type Item, type Nav } from './widgets';

export interface UIEvents { restart(): void; resume(): void; menu(): void; replay(): void; settings(s: Settings): void; fullscreen(): void; /** drive a stage of the championship */ stage(c: Course): void }
/** test: nobody plays. The entry form stays away. Missing = the browser decides: one without a window or steered by a program belongs to a test. */
export interface UIOptions { test?: boolean }
/** pad = the button of a gamepad, not a key */
interface Page { name: string; el: HTMLElement; nav(n: Nav, pad?: boolean): boolean; open(): void }

const KEYS: Record<string, Nav> = { ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', Enter: 'ok', NumpadEnter: 'ok', Space: 'ok', Escape: 'back', Backspace: 'back' };
/** On the entry form all other keys write. */
const FORM: Record<string, Nav> = { ArrowUp: 'up', ArrowDown: 'down', Enter: 'ok', NumpadEnter: 'ok', Escape: 'back' };
/** Milliseconds between the finish line and the time card: the instruments stand still, the game shows the car from inside for as long. */
const STAND = 1600;
const PAD: Record<number, Nav> = { 12: 'up', 13: 'down', 14: 'left', 15: 'right', 0: 'ok', 1: 'back', 2: 'del', 9: 'ok' };

/** set while the page loads again with the car of the team */
const BACK = 'rally1988.back';
const robot = () => navigator.webdriver || /Headless/.test(navigator.userAgent);
export class UI {
  readonly el = h('div', 'ui');
  /** The invitation to follow the game, in the corner of the menu. */
  private made = invitation();
  /** Full screen on and off, in the corner of every page. */
  private screen = new ScreenButton(() => this.on.fullscreen());
  private hud = new Hud(); private load: LoadPage = loadPage(); private pages: Page[] = []; private s: Settings; private phase: Phase | '' = ''; private isReady = false; private dead = false; private map: StageMap | null = null; private raf = 0;
  private gpu: string | null = null; private last: RunResult | null = null;                          // name of a slow graphics card; the last run, whose time card was open
  private mine = new Set<string>(); private held = new Set<Nav>(); private repeatAt = 0; private guard = 0; private moved = 0; private cursor = true; private due = 0; private driver: Driver = loadDriver(); private test: boolean;
  private season: Season | null = null; /** the rally whose stage is driven now, −1 = none, a drive of the computer or of a test */ private rally = -1;

  constructor(readonly root: HTMLElement, settings: Settings, private on: UIEvents, o: UIOptions = {}) {
    this.test = o.test ?? robot(); this.s = { ...settings }; this.loaded = settings.car; if (isHandheld()) this.el.dataset.input = 'touch'; this.el.append(this.hud.el, this.load.el, this.made, this.screen.el); this.made.addEventListener('mousedown', e => e.preventDefault()); root.append(this.el); this.apply(); this.show('loading');
    this.resize(); addEventListener('resize', this.resize); addEventListener('keydown', this.keydown, true); addEventListener('keyup', this.keyup, true); addEventListener('pointermove', this.pointer, true); addEventListener('gamepadconnected', this.plugged);
    const tick = () => { this.raf = this.isReady ? 0 : requestAnimationFrame(tick); this.load.tick(); }; tick();
  }

  /** A page is open: the game must not react to keys, buttons and the mouse. */
  get modal() { return !this.isReady || this.pages.length > 0 || this.dead; }

  /** Centre line of the stage in world metres (any number of samples), for all maps. */
  setTrack(x: ArrayLike<number>, y: ArrayLike<number>, z: ArrayLike<number>, length: number) { this.map = new StageMap(x, y, z, length); this.hud.setMap(this.map); }
  /** Settings that were changed somewhere else. */
  setSettings(s: Settings) { this.s = { ...s }; this.apply(); }
  /** The browser seems to draw with the built-in graphics chip: menu and pause say how to change that. May be called at any time, name = adapter.info.description. */
  slowGpu(name: string) { if (this.gpu !== null) return; this.gpu = name; const p = this.pages[0]; if (p && (p.name === 'menu' || p.name === 'pause')) p.el.append(slowGpuNote(name)); }
  /** progress 0…1, step = what is being loaded or built, for example "Trees"; detail = a second line, for example "48 of 190 MB" */
  loading(progress: number, step: string, detail?: string) { this.load.set(progress, step, detail); }
  /** Everything is there: the loading screen goes away with the next update(). */
  ready() { this.load.set(1, ''); this.load.recce.dispose(); this.isReady = true; }
  /** The loading is nearly over and draws in full size: nothing else may draw now. */
  rest() { this.load.recce.rest(); }

  /** Every frame. rate = speed of the replay (game.playRate), only to name it. */
  update(s: HudState, rate = 1) {
    if (this.dead || !this.isReady) return;
    if (s.phase !== this.phase) this.enter(s.phase, s); if (this.due && performance.now() > this.due) this.finish(s); if (this.pages.length) this.pad(); else this.hud.update(s, rate);
    const cursor = this.pages.length > 0 || performance.now() - this.moved < 1500; if (cursor !== this.cursor) { this.cursor = cursor; this.el.classList.toggle('still', !cursor); document.documentElement.style.cursor = cursor ? '' : 'none'; }
  }

  /** Something that cannot be repaired. */
  fatal(title: string, text: string) { this.stop(fatalPage(title, [text])); }
  /** The browser has no WebGPU or no usable graphics card. */
  unsupported(reason = '') { this.stop(fatalPage('', [], reason)); }
  deviceLost(reason = '') { this.stop(fatalPage('The graphics\u00a0card has stopped', ['The driver was restarted, or the browser took the card away.', 'Your season is safe. If it happens again, lower Graphics in the settings.'], reason)); }
  private stop(el: HTMLElement) { this.dead = this.isReady = true; this.load.recce.dispose(); this.pages = []; this.el.replaceChildren(el); this.show('fatal'); document.documentElement.style.cursor = ''; el.querySelector('button')?.focus(); }

  /** The browser did not allow it: the button names the key that always works. */
  noFullscreen() { this.screen.refused(); }

  dispose() { this.screen.dispose(); cancelAnimationFrame(this.raf); this.load.recce.dispose(); this.isReady = true; removeEventListener('resize', this.resize); removeEventListener('keydown', this.keydown, true); removeEventListener('keyup', this.keyup, true); removeEventListener('pointermove', this.pointer, true); removeEventListener('gamepadconnected', this.plugged); this.el.remove(); document.documentElement.style.fontSize = document.documentElement.style.cursor = ''; }

  // ------------------------------------------------------------------ pages
  private show(name: string) { this.el.dataset.page = name; this.made.tabIndex = name === 'menu' ? 0 : -1; }
  private enter(p: Phase, s: HudState) {
    this.phase = p; this.due = 0; if (p === 'countdown') this.last = null; this.el.dataset.phase = p; const l = this.load.el; if (l.isConnected && !l.classList.contains('gone')) { l.classList.add('gone'); setTimeout(() => l.remove(), 900); }
    for (const q of this.pages) q.el.remove(); this.pages = [];
    if (p === 'menu') { const r = this.rally; this.rally = -1; this.open(this.menuPage(s)); if (r >= 0) { this.championship(); this.openRally(r); } else if (this.isBack()) { this.championship(); this.openRally(this.saved!.at); } } else if (p === 'pause') this.open(this.pausePage(s)); else if (p === 'finish' && this.known(s)) this.finish(s); else { this.show('drive'); (document.activeElement as HTMLElement | null)?.blur?.(); this.hud.touch(); if (p === 'finish') { this.due = performance.now() + STAND; } }
  }
  private open(p: Page) { this.pages.at(-1)?.el.classList.add('under'); this.pages.push(p); this.el.append(p.el); this.show(p.name); this.held = this.buttons(); p.open(); }
  private close() { if (this.pages.length < 2) return; this.pages.pop()!.el.remove(); const top = this.pages.at(-1)!; top.el.classList.remove('under'); this.show(top.name); top.open(); }
  private apply() { this.hud.units = this.s.units; this.load.recce.noise.volume = this.s.volume; this.hud.el.classList.toggle('off', !this.s.hud); this.el.classList.toggle('bare', !this.s.hud); }
  private change(s: Settings) { this.s = s; saveSettings(s); this.apply(); this.on.settings({ ...s }); }

  private menuPage(s: HudState): Page {
    const list: List = new List([
      { label: 'Championship', note: '1988', run: () => this.admit(() => this.championship()) }, { label: 'Driver', note: ' ', run: () => { if (this.test || this.driver.entered) this.open(this.entryPage(false)); else this.admit(() => this.championship()); } },
      { label: 'Settings', run: () => this.open(this.settingsPage()) }, { label: 'Controls', run: () => this.open(this.plain('controls plate', controlsPage())) }, { label: 'Credits', run: () => this.open(this.plain('credits plate', creditsPage())) }, { label: 'Full screen', run: () => this.on.fullscreen() }]);
    const page = this.side('menu', h('header', '', heading(), h('p', 'touch', 'Driving needs a keyboard or a gamepad.')), list, () => {}, [this.gpu ? slowGpuNote(this.gpu) : null], this.made), open = page.open;
    page.open = () => { const S = this.saved; if (S && !S.done) list.note(0, `Rally ${S.at + 1}/${RALLIES.length}`); list.note(1, this.driver.entered ? this.driver.name : ''); open(); }; return page;
  }
  // ------------------------------------------------------------------ in front of the first start
  /** Has this driver still to say how much help is wanted? Only somebody who is new here is asked. */
  private fresh = false;
  /** The way to the first drive: the entry form, then how much help the car gives, then `go`. Later nothing is asked. */
  private admit(go: () => void) {
    if (!this.test && !this.driver.entered) { this.fresh = true; this.open(this.entryPage(true, () => { this.close(); this.open(this.helpPage(go)); })); } else if (this.fresh) this.open(this.helpPage(go)); else go();
  }
  /** Beginner = full steering help: what it brings with each car is in docs/handling.md. */
  private helpPage(go: () => void): Page {
    this.guard = performance.now() + 500; const take = (steeringHelp: number) => { this.fresh = false; if (steeringHelp !== this.s.steeringHelp) this.change({ ...this.s, steeringHelp }); this.close(); go(); };
    return this.side('help', h('header', '', h('h1', '', 'Your first drive'), h('p', '', 'How much should the car help you? You can change it later under Settings, Steering help.')), new List([{ label: 'Beginner', note: 'Full steering help', run: () => take(1) }, { label: 'I know rally games', note: 'Half the help', run: () => take(DEFAULT_SETTINGS.steeringHelp) }], 720), () => this.close());
  }
  // ------------------------------------------------------------------ the invitation
  /** The first drive is free of it. In front of the second one, and then of every tenth, a page invites to follow the game on X, as long as nobody has opened the link; the way on is always open. */
  private invited(go: () => void) { const n = drives(); if (this.test || following() || !n || (n - 1) % 10) go(); else { this.guard = performance.now() + 500; this.open(new Invite(() => { this.close(); go(); }, () => this.close())); } }
  private begin(go: () => void) { if (!this.test) drove(); go(); }
  // ------------------------------------------------------------------ the championship
  private get saved() { const S = this.season ??= Season.load(this.driver.name); if (S) S.name = this.driver.name; return S; }
  private championship() { if (!this.saved) return this.open(this.seatPage()); this.open(new SheetPage(() => calendar(this.saved!, { rally: r => this.openRally(r), again: () => this.open(this.seatPage()) }), () => this.close(), this.backHint())); }
  private openRally(r: number) { const S = this.saved!, done = S.save.runs[r]?.length ?? 0; this.open(new SheetPage(() => rally(S, r, { start: () => { if (this.changeCar(S.model(r), RALLIES[r].stages[S.stage].road)) return; const go = (grip = 1) => { this.rally = r; this.invited(() => this.begin(() => this.on.stage(S.course(grip)))); }; if (S.stage) this.open(new SheetPage(() => service(S, r, this.fined, { start: grip => { this.close(); go(grip); } }), () => this.close(), this.backHint())); else go(); }, close: () => this.close() }), () => this.close(), this.backHint(), done ? done + 1 : 0)); }
  /** The stage is driven with the car of the team. Another one means that the page loads again (App.another); the rally is then opened at once. */
  private loaded: Settings['car'];
  private changeCar(car: Settings['car'], road: RoadId = ROAD.id) { const near = road === ROAD.id; if (this.test || (near && this.s.car === car && this.loaded === car)) return false; wish(road); const b = this.pages.at(-1)?.el.querySelector('.onward'); if (b) b.textContent = near ? 'The car is on its way' : 'On the way to the stage'; if (near && this.s.car === car) return true; try { sessionStorage.setItem(BACK, '1'); } catch { /* private window */ } this.change({ ...this.s, car }); return true; }
  private isBack() { try { const b = sessionStorage.getItem(BACK) !== null; sessionStorage.removeItem(BACK); return b && !!this.saved && !this.saved.done; } catch { return false; } }
  /** penalties on the last stage, for the mechanics */
  private fined = 0;
  /** Which seat, how fast the others: in front of a new season. */
  private seatPage(): Page {
    const seat: Seat = { team: 0, level: 0 }, old = this.saved; if (old) { seat.team = Math.max(0, TEAMS.findIndex(t => t.id === old.save.team)); seat.level = old.save.level; } const crew = h('p'), paint = () => { const [team, more, level] = seatText(seat); list.note(0, team); list.note(1, level); crew.textContent = more; };
    const list: List = new List([{ label: 'Team', note: ' ', run: () => { turnTeam(seat, 1); paint(); } }, { label: 'Rivals', note: ' ', run: () => { turnLevel(seat, 1); paint(); } }, { label: 'Start the season', run: () => { this.season = Season.start(TEAMS[seat.team].id, seat.level, this.driver.name); this.season.keep(); while (this.pages.length > 1) this.close(); this.championship(); } }, { label: 'Back', run: () => this.close() }], 640);
    const page = this.side('seat', h('header', '', h('h1', '', 'Season 1988'), crew), list, () => this.close()), nav = page.nav; page.nav = (n, pad) => { const d = n === 'left' ? -1 : n === 'right' ? 1 : 0; if (d && list.index < 2) { (list.index ? turnLevel : turnTeam)(seat, d); paint(); return true; } return nav(n, pad); };
    page.el.querySelector('.hints')!.append(hint('← →', 'change', 'Stick')); paint(); return page;
  }
  /** first = in front of the first start, else somebody only changes the name */
  private entryPage(first: boolean, go = () => {}): Page {
    if (first) this.guard = performance.now() + 500;                                                    // a second, impatient Enter must not skip the form
    return new EntryForm(this.driver, first, [['Championship', '1988'], ['Rallies', String(RALLIES.length)], ['Stages', String(RALLIES.reduce((n, r) => n + r.stages.length, 0))]], { save: name => { this.driver = { ...this.driver, name, entered: true }; if (!this.test) saveDriver(this.driver); }, go: () => { if (first) go(); else this.close(); }, back: () => this.close() }, this.el.dataset.input !== 'touch');
  }
  private pausePage(s: HudState): Page {
    const list = new List([{ label: 'Continue', run: () => this.on.resume() }, { label: 'Restart stage', run: () => this.on.restart() }, { label: 'Settings', run: () => this.open(this.settingsPage()) }, { label: 'Controls', run: () => this.open(this.plain('controls plate', controlsPage())) }, { label: 'Leave stage', run: () => this.on.menu() }], 470);
    return this.side('pause', h('header', '', h('h1', '', 'Paused'), h('p', '', `${clock(s.time, s.whole ? 0 : 1, true)}, ${distance(s.toGo, this.s.units)} to go`)), list, () => this.on.resume(), [this.gpu ? slowGpuNote(this.gpu) : null]);
  }
  /** The time card of this run was open before: somebody comes back from the replay. */
  private known(s: HudState) { const r = s.result, e = this.last; return !!r && !!e && r.time === e.time && r.topSpeed === e.topSpeed; }
  private finish(s: HudState) {
    const r = s.result, again = this.known(s); this.due = 0; if (r && !again) { this.last = r; if (this.rally >= 0) { this.fined = r.penalties; this.season!.finish(r.time); this.season!.keep(); } }
    const el = card(s, this.map, this.s.units, r?.driver === 'computer' ? 'Computer' : this.driver.name, this.stageCard());
    const first: Item = this.rally >= 0 ? { label: 'Results', run: () => this.on.menu() } : { label: 'Drive again', run: () => this.on.restart() }, list = new List([first, { label: 'Watch replay', run: () => this.on.replay() }, { label: 'Main menu', run: () => { this.rally = -1; this.on.menu(); } }], 470);
    const page = this.side('finish', null, list, () => this.on.menu(), [el]); page.el.classList.toggle('fresh', !again); if (!again) this.guard = performance.now() + 800; this.open(page);   // a hand still on the handbrake must not start the stage again
  }
  /** What the time card says about a stage of the championship, after it was counted. */
  private stageCard() { const r = this.rally, S = this.season; if (r < 0 || !S) return undefined; const k = S.save.runs[r].length - 1, R = RALLIES[r], mine = (L: ReturnType<Season['overall']>) => nth(L.find(p => p.crew.you)!.place); return { title: `Stage ${k + 1}, ${R.stages[k].name}`, rally: `${R.name} 1988, ${roadOf(R)[0].toLowerCase() + roadOf(R).slice(1)}`, box: R.code, place: mine(S.stageResult(r, k)), overall: mine(S.overall(r)) }; }
  /** A list on the left. `link` = one more place to choose after the last entry, it stands somewhere else on the screen. */
  private side(name: string, title: Node | null, list: List, back: () => void, extra: (Node | null)[] = [], link?: HTMLElement): Page {
    if (link) { link.onfocus = () => list.el.classList.add('away'); link.onblur = () => list.el.classList.remove('away'); } const last = list.items.length - 1;
    const nav = (n: Nav) => { const on = !!link && document.activeElement === link; if (n === 'back') back(); else if (on && (n === 'up' || n === 'down')) list.select(n === 'up' ? last : 0); else if (on && n === 'ok') link.click(); else if (link && ((n === 'down' && list.index === last) || (n === 'up' && !list.index))) link.focus({ preventScroll: true }); else return list.nav(n); return true; };
    return { name, el: h('section', 'page side ' + name, title, list.el, h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('Enter', 'open', 'A')), ...extra), open: () => list.select(list.index), nav };
  }
  private settingsPage(): Page {
    const help = h('p', 'help'), rows = new SettingsRows(this.s, s => this.change(s), r => { help.textContent = r.help; });
    return { name: 'settings', el: h('section', 'page plate settings', h('div', 'body', h('header', '', h('h2', '', 'Settings'), help), rows.el), h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('← →', 'change', 'Stick'), this.backHint())), open: () => rows.select(rows.index), nav: n => n === 'back' ? (this.close(), true) : rows.nav(n) };
  }
  private plain(cls: string, body: HTMLElement): Page {
    const el = h('section', 'page ' + cls, body, h('footer', 'hints', this.backHint())); el.tabIndex = -1; return { name: cls.split(' ')[0], el, open: () => el.focus({ preventScroll: true }), nav: n => { if (n === 'back' || n === 'ok') this.close(); return true; } };
  }
  private backHint() { const e = h('button', 'back', hint('Esc', 'back', 'B')); e.type = 'button'; e.tabIndex = -1; e.addEventListener('click', () => this.close()); return e; }

  // ------------------------------------------------------------------ input
  /** The hints name keys or buttons, depending on what was used last. */
  private device(pad: boolean) { const n = pad ? 'pad' : 'keys'; if (this.el.dataset.input !== n) { this.el.dataset.input = n; this.hud.pad = pad; } }
  private plugged = () => this.device(true);
  private keydown = (e: KeyboardEvent) => {
    this.device(false); this.hud.touch(); const top = this.pages.at(-1); if (top instanceof EntryForm) return this.write(top, e); const n = KEYS[e.code], own = this.mine.has(e.code), stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (e.repeat && own && !top) return stop();                                                         // the key that closed a page is still down
    if (e.metaKey || e.altKey || (e.ctrlKey && top)) return;
    if (!this.isReady && !e.ctrlKey && this.load.recce.key(e.code, true, e.repeat)) return stop();
    if (!e.repeat && !this.dead) { if (e.code === 'KeyF' && !e.ctrlKey) { stop(); this.mine.add(e.code); this.on.fullscreen(); return; } if (this.isReady && e.code === 'KeyH' && this.pages.length < 2) { stop(); this.mine.add(e.code); this.change({ ...this.s, hud: !this.s.hud }); return; } }
    if (!top || !n) return; stop(); const link = document.activeElement; if (n === 'ok' && link instanceof HTMLAnchorElement) { if (!e.repeat) { this.mine.add(e.code); link.click(); } return; }
    if (e.repeat && (!own || n === 'ok' || n === 'back')) return;                                       // held down since the drive, or a key that must not repeat
    this.mine.add(e.code); if (performance.now() > this.guard) top.nav(n);
  };
  /** Keys on the entry form: a few choose, all others write the name. None of them reaches the game. */
  private write(form: EntryForm, e: KeyboardEvent) {
    e.stopImmediatePropagation(); const n = FORM[e.code] ?? (e.code === 'Space' && !form.writing ? 'ok' : undefined), command = e.metaKey || e.ctrlKey || e.altKey; if (e.isComposing || e.keyCode === 229) return;                                                  // the keyboard of another language is choosing a letter
    if (command || !n) { this.mine.add(e.code); if (!e.metaKey && !(e.ctrlKey && !e.altKey) && (e.key.length === 1 || e.code === 'Backspace')) form.write(); return; }
    e.preventDefault(); if (e.repeat && (!this.mine.has(e.code) || n === 'ok' || n === 'back')) return; this.mine.add(e.code); if (performance.now() > this.guard) form.nav(n);
  }
  private keyup = (e: KeyboardEvent) => { if (!this.isReady) this.load.recce.key(e.code, false); if (this.mine.delete(e.code)) { e.preventDefault(); e.stopImmediatePropagation(); } };
  private pointer = () => { this.moved = performance.now(); this.hud.touch(); };

  private buttons(): Set<Nav> {
    const down = new Set<Nav>(); for (const g of navigator.getGamepads?.() ?? []) { if (!g) continue; for (const i in PAD) if (g.buttons[+i]?.pressed) down.add(PAD[i]); const x = g.axes[0] ?? 0, y = g.axes[1] ?? 0; if (Math.abs(y) > .6 && Math.abs(y) > Math.abs(x)) down.add(y < 0 ? 'up' : 'down'); else if (Math.abs(x) > .6) down.add(x < 0 ? 'left' : 'right'); } return down;
  }
  /** Gamepad: buttons and left stick, directions repeat. */
  private pad() {
    const now = performance.now(), down = this.buttons(), before = this.held; this.held = down; if (down.size) this.device(true);
    for (const n of down) { const first = !before.has(n); if (first || (now > this.repeatAt && n !== 'ok' && n !== 'back')) { this.repeatAt = now + (first ? 400 : 110); if (now > this.guard) this.pages.at(-1)?.nav(n, true); return; } }
  }

  /** 1 rem = 100 px of the 1920 × 1080 layout, in steps of 1/24, so that lines and figures stay sharp in the usual windows. At least half the size, as long as the instruments fit beside each other. */
  private resize = () => { const w = innerWidth, narrow = w < 760 && innerHeight > w * .8, k = Math.min(w / 1920, innerHeight / 1080), u = narrow ? w / 760 : Math.max(Math.min(12, w / 1060 * 24), Math.round(k * 24)) / 24; document.documentElement.style.fontSize = 100 * u + 'px'; this.el.classList.toggle('narrow', narrow); this.el.classList.toggle('tight', w / u < 1420); this.el.classList.toggle('slim', w / u < 1915); this.el.classList.toggle('high', innerHeight / u > 1230); this.el.classList.toggle('short', !narrow && innerHeight / u < 940); };
}
