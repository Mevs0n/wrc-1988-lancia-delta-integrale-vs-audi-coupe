/**
 * The application: start, loading, one loop, settings, pause, end. docs/app.md describes the whole.
 *
 *   input → Game.update(dt) → cameras, weather → FrameInput → Renderer.render → interface → sound
 */
import { placed } from '../game/cameras';
import { insideOf, suitOf } from '../render/car';
import type { CarId, HudState, Phase, Settings } from '../types';
import { DEFAULT_SETTINGS } from '../types';
import { initGpu, Unsupported, type Gpu } from '../core/gpu';
import { mat4 } from '../core/math';
import { BETWEEN, Game, type Course } from '../game/game';
import { useCar } from '../physics/params';
import { Dials, UI, loadSettings, saveSettings } from '../ui';
import { roadside } from '../world/laid';
import { RAC, type Crowd } from '../world/people';
import { ROAD, wished } from '../world/roads';
import { Track } from '../world/track';
import { Files } from './files';
import { FilmMoment } from './film';
import type { Moment } from './frame';
import { Loading, nextFrame } from './loading';
import { builtIn, cardName, onWindows } from './machine';
import { Pace, PRESETS } from './pace';
import type { Params } from './params';
import { Robot } from './robot';
import { Scene } from './scene';
import { Sound } from './sound';
import { Stats } from './stats';

declare global { interface Window { __ready?: boolean; __fail?: string; __stats?: any; __frames?: any; __dump?: (which?: string) => Promise<{ w: number; h: number; data: string }>; __regions?: (w?: number) => Promise<{ w: number; h: number; names: string[]; data: string }>; __R?: any; __app?: any } }

/** pixels of the output while the page loads */
const MODERATE = 1920 * 1080;
/** pictures that are drawn when something has changed while the game stands still: the anti-aliasing needs some to settle */
const SETTLE = 24;

export class App {
  settings: Settings; readonly pace = new Pace(); readonly sound = new Sound(); ui: UI | null = null; gpu!: Gpu; scene!: Scene; track!: Track; stats!: Stats; game: Game | null = null; film: FilmMoment | null = null; times: Record<string, number> = {}; readonly files = new Files('assets/');
  private car: CarId; private change = 0; private robot: Robot | null = null; private raf = 0; private last = 0; private lastDraw = 0; private time = 0; private since = 0; private pictures = 0; private settle = SETTLE; private dead = false; private faults = 0; private phase: Phase | '' = ''; private idleMouse = 0; private wake: WakeLockSentinel | null = null; private outside = mat4.create();

  constructor(readonly canvas: HTMLCanvasElement, readonly p: Params) {
    this.settings = p.ui && !p.test ? loadSettings() : { ...DEFAULT_SETTINGS }; if (p.quality) this.settings.tune = p.quality; if (p.grain !== null) this.settings.grain = p.grain;
    if (p.drive) this.settings.car = p.drive; this.car = this.settings.car; useCar(this.car);
    canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;display:block;touch-action:none;outline:none';
    if (p.ui) this.ui = new UI(document.body, this.settings, { restart: () => this.go(() => this.game?.restart()), resume: () => this.go(() => this.game?.resume()), menu: () => this.game?.toMenu(ROAD.folder ? null : BETWEEN), replay: () => this.game?.replay(), settings: s => this.use(s), fullscreen: () => this.fullscreen(), stage: c => this.go(() => { const G = this.game; if (!G) return; G.setCourse(c); this.drawMap(c.back); this.beside(c); this.scene.R.car.car.number(c.number); G.start(); }) }, { test: p.test || undefined });
  }

  /** Centre line of the road for the maps of the interface; back = driven the other way round. */
  private line: Float32Array[] = []; private length = 0; private turned: boolean | null = null;
  private drawMap(back: boolean) { if (back === this.turned) return; this.turned = back; const [x, y, z] = back ? this.line.map(a => a.slice().reverse()) : this.line; this.ui?.setTrack(x, y, z, this.length); }

  // ---------------------------------------------------------------- start
  async start() {
    try { await this.load(); this.begin(); setTimeout(() => this.files.tidy(), 3000); } catch (e) { this.fail(e); }
  }
  private fail(e: unknown) {
    console.error(e); window.__fail = e instanceof Unsupported ? e.message : e instanceof Error ? e.stack || e.message : String(e); this.stop();
    if (e instanceof Unsupported) this.ui?.unsupported(e.message); else this.ui?.fatal('The game could not be started', /^Error: \d{3} /.test(String(e)) ? 'A part of the game did not arrive. Check the connection and load the page again.' : String(e instanceof Error ? e.message : e));
  }
  private lost(reason: string) { if (this.dead) return; window.__fail = 'device lost: ' + reason; this.stop(); this.ui?.deviceLost(reason); }
  private stop() { this.dead = true; cancelAnimationFrame(this.raf); this.sound.hide(true); }

  private async load() {
    const p = this.p, loading = new Loading((x, step, detail) => this.ui?.loading(x, step, detail), () => this.files.note, () => this.files.online); this.times = loading.times; if (!navigator.gpu) throw new Unsupported('This browser has no WebGPU.'); const gpu = this.gpu = await initGpu(r => this.lost(r)), loader = this.files; loader.onProgress = loading.arrived; await loader.init();
    const track = this.track = await loading.run('Stage', 2, async () => { const [a, b] = await Promise.all([loader.pack('stage/track.pack'), ROAD.folder ? undefined : loader.pack('stage/run.pack')]), [x, y, z] = await Promise.all([a.get('x'), a.get('y'), a.get('z')]); this.line = [x, y, z] as Float32Array[]; this.length = a.meta.length; this.drawMap(false); return Track.from(a, b); });
    const S = this.scene = new Scene(gpu, this.canvas, track, p, { w: p.w, h: p.h }); if (p.car) S.R.car.car.folder = p.car; if (this.settings.car !== 'varg') { S.R.car.car.outside = `car/${this.settings.car}`; S.R.car.car.period = 'car/period'; const suit = suitOf(this.settings.car); if (suit) S.R.car.car.suit = `car/suits/${suit}.avif`; const own = insideOf(this.settings.car); if (own) { S.R.car.car.inside = `car/${own}`; S.R.car.options.screenGain = .5; S.R.car.options.soft = 1.6; S.thin = p.thin; } S.dash = new Dials(own); } this.stats = new Stats(S.R, this.pace, this.card = cardName(this.gpu)); this.hooks();
    await Promise.all([S.load(loader, loading, p.no), p.audio ? loading.tryRun('Sound', 1, () => this.sound.load(loader)) : null]);
    if (p.film !== null) { this.film = new FilmMoment(track, p.shot); await this.settleSize(); return; }
    placed.eye = p.eye; placed.car = this.settings.car; this.game = new Game(track, null, this.settings); this.game.counts = !p.test; if (p.cam) this.game.camera = this.game.menuCamera = p.cam; this.game.eyes = p.eyes; this.game.rear = p.rear; await loading.run('Shaders', 2, () => this.warmUp(x => loading.part('Shaders', x))); this.use(this.settings); loader.release();
  }

  /** Everything that will be drawn is drawn once behind the loading screen: shaders are compiled, textures arrive, buffers get their size. */
  private async warmUp(tell: (done: number) => void) {
    const G = this.game!, S = this.scene, st = this.settings; await this.settleSize(); const places: [number, typeof G.camera][] = this.p.test ? [[Math.max(this.p.s ?? 20, 11), 'cockpit']] : [[20, 'cockpit'], [520, 'cockpit'], [560, 'chase'], [900, 'trackside'], [1200, 'cockpit'], [1200, 'trackside'], [60, 'trackside']];
    let n = 0; const steps = places.length + 1; for (const [s, cam] of places) { tell(n++ / steps); G.demo(s); G.camera = cam; for (let k = 0; k < 3; k++) { G.update(1 / 60); this.time += 1 / 60; S.fit(st.maxPixels, this.first, this.pace.scale, performance.now()); S.draw(G, G.hud, st, this.time, 1 / 60); } await S.done(); await nextFrame(); if (this.dead) return; }
    tell(n / steps); this.ui?.rest(); G.camera = this.p.cam ?? 'cockpit'; G.toMenu(ROAD.folder ? null : BETWEEN); S.restart(G);
    // the pictures in full size
    for (let k = 0; k < 3; k++) { G.update(1 / 60); this.time += 1 / 60; S.fit(st.maxPixels, 1, this.pace.scale, performance.now()); S.draw(G, G.hud, this.settings, this.time, 1 / 60); await S.done(); }
  }
  private async settleSize() {
    this.pace.fixed = this.p.scale; this.pace.keep = this.p.detail; this.pace.hz = this.p.hz; this.preset(); await nextFrame(); const S = this.scene, c = S.canvas, k = devicePixelRatio || 1, side = Math.max(c.clientWidth, c.clientHeight) * k, seen = Math.min(1, this.settings.maxPixels / side); this.first = this.film || this.p.w || this.pace.fixed !== null ? 1 : Math.min(1, Math.sqrt(MODERATE / Math.max(1, c.clientWidth * c.clientHeight * k * k * seen * seen))); S.fit(this.settings.maxPixels, this.first, this.pace.scale, performance.now());
  }
  /** size of the output while loading / full size: that of a large window would come on top of the peak of memory */
  private first = 1;
  /** What the player has chosen under Graphics, Ultra until then. Nothing else decides how fine the picture is. */
  private preset() { const q = PRESETS[this.settings.tune]; this.pace.use(q); this.scene.quality(q); this.scene.detail(this.pace.detail); }

  /** name of the graphics card, '' = the browser does not tell */
  private card = '';

  private begin() {
    const p = this.p, G = this.game; if (this.dead) return;
    if (G) {
      G.input.attach(window, this.canvas); const unlock = () => this.sound.unlock(); for (const e of ['keydown', 'pointerdown', 'touchend']) addEventListener(e, unlock, true); if (p.test) unlock();
      addEventListener('keydown', e => { if (e.code === 'KeyF' && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !this.ui?.modal) this.fullscreen(); }); addEventListener('keydown', e => { if (e.code === 'KeyO' && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target instanceof HTMLInputElement)) this.nextRate(); }); document.addEventListener('visibilitychange', () => { this.sound.hide(document.hidden); this.pace.fresh(); this.last = 0; this.keepAwake(); }); addEventListener('blur', () => { if (!this.p.test && !G.input.analogSteer && !G.input.analogPedals) G.pause(); }); addEventListener('pointermove', () => { this.idleMouse = 0; });
      if (p.auto) G.demo(p.s ?? undefined); else if (p.s !== null) { G.demo(p.s); G.auto = false; this.stand(p.s); } else if (p.keys) G.start(); if (p.keys) this.robot = new Robot(p.keys); this.ui?.ready();
    }
    this.raf = requestAnimationFrame(this.tick);
  }
  /** The car stands on the road at s, engine running, nobody drives. */
  private stand(s: number) { const G = this.game!, P = this.track.sample(s); G.body.place(s, P.lineD, 0, 0); for (let k = 0; k < 90; k++) G.update(1 / 60); }

  // ---------------------------------------------------------------- the loop
  /** pictures that were sent to the graphics card and are not finished */
  private flying = 0; private landed = () => { this.flying--; };
  private sent() { this.flying++; this.gpu.queue.onSubmittedWorkDone().then(this.landed, this.landed); }
  private tick = (now: number) => {
    if (this.dead) return; this.raf = requestAnimationFrame(this.tick); if (!this.pace.refresh(now, this.flying)) return;
    try { if (this.film) this.drawFilm(now); else this.drawGame(now); this.faults = 0; } catch (e) { if (++this.faults === 1) console.error(e); if (this.faults > 20) this.fail(e); }
  };

  /** ?stats=1 shows the table whatever the settings say. */
  private showStats(now: number, more = '') { this.stats.show(now, this.p.stats ? 'table' : this.settings.rate, more); }
  private drawGame(now: number) {
    const G = this.game!, S = this.scene, p = this.p, t0 = performance.now(), real = this.last ? now - this.last : 1000 / 60; this.last = now; const dt = p.step ? 1 / p.step : Math.min(this.pace.smooth(real), 100) / 1000; this.since += dt; this.robot?.update(this.since);
    G.input.enabled = !this.ui?.modal; const hudKey = G.input.actions; G.update(dt); if (hudKey.has('hud')) this.toggleHud(); const h: HudState = G.hud; if (h.phase !== this.phase) this.enter(h.phase); this.ui?.update(h, G.playRate); if (p.audio) this.sound.update(this.seen(G), h, dt, G.flow === 0, S.wiperPhase, (S.parts.get('people') as any)?.noises ?? null, G.eye); this.mouse(dt);
    const sized = S.fit(this.settings.maxPixels, 1, this.pace.scale, now); if (sized) this.settle = SETTLE;
    // in the pause the picture stays as it is; it is drawn again only when something has changed
    const paused = h.phase === 'pause'; if (paused && this.settle <= 0) { this.lastDraw = 0; this.showStats(now); return; } if (paused) this.settle--; const step = paused ? 0 : dt * G.flow; this.time += step; S.frame.flow = G.flow;
    S.detail(this.pace.detail); S.draw(this.moment(this.seen(G)), h, this.settings, this.time, step); this.sent(); const cpu = performance.now() - t0, ms = this.lastDraw ? now - this.lastDraw : real; this.lastDraw = now; const T = S.R.timer.ms, gpu = T['(gpu)'] ?? 0; this.stats.add(ms, cpu, gpu, G.car.s);
    if (!paused) { this.pace.step(ms); this.slow(ms); } this.showStats(now, `${h.phase} s ${G.car.s.toFixed(1)}  d ${G.car.d.toFixed(2)}  ${(G.car.speed * 3.6).toFixed(0)} km/h`); if (++this.pictures === p.frames) this.ready();
  }

  /** Who and what stands beside the road. */
  private beside(c: Course | null) {
    const people = c?.people ?? RAC, back = !!c?.back, key = c ? `${back} ${c.cover === 'snow' || c.cover === 'thin'}` : ''; if (people !== this.there || back !== this.thereBack) { this.there = people; this.thereBack = back; this.scene.parts.get('people')?.set?.(people, back); }
    if (key !== this.boards) { this.boards = key; this.scene.parts.get('props')?.dress?.(c && this.game ? roadside(this.game.road, back, c.cover) : null); }
  }
  private there: Crowd = RAC; private thereBack = false; private boards = '';
  /** What the picture and the sound get: the car with its place on the road of the film, whichever way it is driven. */
  private seen(G: Game): Moment { const people = this.scene.parts.get('people') as any; if (people) { people.help = G.helping; people.onHit ??= (j: number, v: number) => this.game?.struck(j, v); G.lying = people.lying; } if (!G.course) return G; const m = this.turnedView; m.cover = G.course.cover; m.leaves = G.course.leaves; m.red = G.course.red; m.backwards = G.course.back; m.car = G.shown; m.events = G.events; m.weather = G.weather; m.view = G.view; m.notes = G.notes; m.noteNow = G.noteNow; m.blind = G.blind; return m; }
  private turnedView = {} as Moment;
  /** ?out=200&dist=6&up=1.6: another camera, degrees around the car (0 = in front of it) */
  private moment(g: Moment): Moment {
    const p = this.p; if (p.out === null) return g; const c = g.car, a = p.out * Math.PI / 180 + c.yaw, x = c.x + Math.sin(a) * p.dist, y = c.y + Math.cos(a) * p.dist, z = c.z + p.up; mat4.lookAlong(this.outside, [x, y, z], [c.x - x, c.y - y, c.z + .6 - z], [0, 0, 1]); return { cover: g.cover, leaves: g.leaves, red: g.red, backwards: g.backwards, car: g.car, events: g.events, weather: g.weather, view: { mode: 'free', matrix: this.outside, fov: g.view.fov, inCar: null, car: g.view.car, cut: g.view.cut } };
  }

  /** A frame of the film: with motion blur the drive runs up to it, else everything stands still. After `frames` pictures the last one stays. */
  private drawFilm(now: number) {
    const p = this.p, F = this.film!, S = this.scene, moving = (p.mb ?? 0) > 0, n = this.pictures; if (S.fit(1e5, 1, this.pace.scale, now) && n >= p.frames) this.settle = SETTLE; if (n >= p.frames && !p.live && (moving || --this.settle < 0)) return;
    const dt = 1 / 60, left = Math.max(0, p.frames - 1 - n), f = p.film! - (moving ? left * F.shot.fps * dt : 0); F.set(f); F.view.cut = n === 0; this.time = F.car.t; const t0 = performance.now(); S.draw(this.moment(F), F.hud, this.settings, this.time + (moving ? 0 : n * dt), dt, true); this.sent(); this.stats.add(this.lastDraw ? now - this.lastDraw : 0, performance.now() - t0, S.R.timer.ms['(gpu)'] ?? 0, F.car.s); this.lastDraw = now;
    this.showStats(now, `${F.name} ${f.toFixed(1)}  s ${F.car.s.toFixed(1)}`); if (++this.pictures === p.frames) this.ready();
  }
  private ready() { this.scene.done().then(nextFrame).then(() => { window.__ready = true; }); }

  // ---------------------------------------------------------------- changes
  private go(f: () => void) { f(); this.canvas.focus?.(); this.sound.unlock(); this.keepAwake(); }
  private enter(ph: Phase) { const old = this.phase; this.phase = ph; if (ph === 'pause') this.settle = 0; if (old === 'pause') { this.pace.fresh(); this.lastDraw = 0; } else if (ph === 'countdown' || ph === 'replay' || ph === 'menu') { if (ph === 'menu') { const c = this.game!.course; this.drawMap(!!c?.back); this.beside(c); } if (ph === 'countdown') { this.scene.parts.get('props')?.reset?.(); this.scene.parts.get('people')?.reset?.(); } this.scene.restart(this.seen(this.game!)); } this.keepAwake(); }
  /** New settings, also while driving. */
  use(s: Settings) { this.settings = { ...s }; this.another(s.car); if (this.p.grain !== null) this.settings.grain = this.p.grain; this.preset(); this.game?.setSettings(this.settings); this.sound.settings(this.settings); this.settle = SETTLE; }
  /** Another car or another road means other data and other physics: the page starts again, a moment after the last key, so that one can go through the list. */
  private another(car: CarId) {
    clearTimeout(this.change); if ((car === this.car && !wished()) || this.p.test) return;
    this.change = window.setTimeout(() => { const u = new URL(location.href); u.searchParams.delete('drive'); u.searchParams.delete('road'); if (u.href === location.href) location.reload(); else location.replace(u.href); }, wished() ? 200 : 1500);
  }
  /** Key O: nothing, one line, table. */
  private nextRate() { const s: Settings = { ...this.settings, rate: ({ off: 'line', line: 'table', table: 'off' } as const)[this.settings.rate] }; this.settings = s; this.ui?.setSettings(s); saveSettings(s); this.game?.setSettings(s); }
  private toggleHud() { const s = { ...this.settings, hud: !this.settings.hud }; this.settings = s; this.ui?.setSettings(s); saveSettings(s); this.game?.setSettings(s); }
  private fullscreen() { const d = document, nav = navigator as any; if (d.fullscreenElement) { nav.keyboard?.unlock?.(); d.exitFullscreen().catch(() => {}); } else if (!d.fullscreenEnabled) this.ui?.noFullscreen(); else d.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => { nav.keyboard?.lock?.(['Escape'])?.catch(() => {}); }, () => this.ui?.noFullscreen()); }
  /** The mouse pointer goes away while driving. */
  private mouse(dt: number) { const hide = !this.ui?.modal && (this.idleMouse += dt) > 1.5; const c = hide ? 'none' : ''; if (this.canvas.style.cursor !== c) this.canvas.style.cursor = c; }
  /** The screen must not go dark while somebody drives with a gamepad. */
  private keepAwake() { const want = !document.hidden && (this.phase === 'drive' || this.phase === 'countdown' || this.phase === 'replay'); if (want && !this.wake) navigator.wakeLock?.request('screen').then(w => { this.wake = w; w.addEventListener('release', () => { this.wake = null; }); }).catch(() => {}); else if (!want && this.wake) { this.wake.release().catch(() => {}); this.wake = null; } }

  /** Six seconds of slow pictures: perhaps the wrong graphics card is at work. Told once. */
  private slow(ms: number) { const P = this.pace; if (this.told || !P.live) return; this.slowFor = P.struggling ? this.slowFor + ms : Math.max(0, this.slowFor - ms); if (this.slowFor < 6000) return; this.told = true; const name = onWindows() ? builtIn(this.gpu) : null; if (name) this.ui?.slowGpu(name); }
  private told = false; private slowFor = 0;

  /** For tests and tools. */
  private hooks() { Object.defineProperty(window, '__stats', { configurable: true, get: () => this.stats.summary }); Object.defineProperty(window, '__frames', { configurable: true, get: () => this.stats.last }); window.__dump = which => this.stats.dump(which); window.__regions = async w => (await import('./regions')).regions(this.scene.R, this.track, w); window.__R = this.scene.R; window.__app = this; }
}
