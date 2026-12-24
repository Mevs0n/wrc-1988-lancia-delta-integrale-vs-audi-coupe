/**
 * One session: the car in the wood behind the menu, the start, the stage against the clock, the finish, the replay.
 *
 *   const game = new Game(track, null, settings); game.input.attach(window, canvas);
 *   every frame: game.input.enabled = !ui.modal; game.update(seconds since the last frame); then draw game.car from game.view.matrix, play game.events, ui.update(game.hud)
 *
 * No DOM in here: everything also runs in Node, much faster than real time.
 */
import type { CameraMode, CarEvent, CarState, Cover, HudState, Phase, Settings, Leaves, Sky, Weather } from '../types.ts';
import { DEFAULT_SETTINGS } from '../types.ts';
import { centrePoint, type StagePoint, type Track } from '../world/track.ts';
import { besideStage, helpers, thingSolids, type Crowd, type Help, type Person } from '../world/people.ts';
import { gripOf, lay, type Laid } from '../world/laid.ts';
import { Car, type Controls } from '../physics/car.ts';
import { Driver, newInput, type DriverMode } from '../physics/driver.ts';
import { Ai, PACE, Plan } from '../physics/ai.ts';
import { lerpCar, newCarState, turn } from '../physics/state.ts';
import { CAR, DT, tuned } from '../physics/params.ts';
import { Cameras, reach, LINE, MENU, POSTER, STOP, stopFor, type Shot, type View } from './cameras.ts';
import { Director } from './director.ts';
import { Helmet } from './helmet.ts';
import { Input } from './input.ts';
import { FINISH, newWeather, paceNotes, SPLITS, START, weatherAt, type Note } from './stage.ts';
import { fingerprint, Recorder, round, type Recorded } from './record.ts';
import { Ghost, loadBest, saveBest, Tape, TAPE_HZ, type Best } from './tape.ts';
import { clamp, sst } from './mat.ts';
import { ROAD } from '../world/roads.ts';
import { cos, hypot, sin } from '../physics/num.ts';

/** Seconds of the countdown, the first time and when somebody tries again; penalties for a reset and for cutting a corner. */
const COUNT = 5, AGAIN = 3, RESET = 5, CUT = 5;
/** Without pace notes: corners up to this grade have an arrow beside the road, which can be read from so many metres. */
const ARROW = 3, READ = 70;
/** Metres that somebody has to win beside the road before it counts as cutting. */
const GAIN = 8;
/** A car is stuck when it does not get this far away from its place with the throttle open: metres and seconds. The second pair is for one that rocks to and fro beside the road. */
const MOVED = 2.5, STUCK = 3.5, ROCKED = 8, ROCKING = 6.5;
/** The ground is known this far from the centre line, in metres. The car comes to a stop before it, as in deep undergrowth: it moves outward at most by EASE times what is left, every second. */
const EDGE = 24, EASE = 2;
/** After so many seconds in the forest nobody finds the road again. */
const LOST = 15;
/** What the car can bear at the very most, m/s² on dry gravel of the film: in a corner, on the brakes (test/edge.ts). For the co-driver's "Slow down!". */
const CORNER = { side: 10.5, stop: 8 };
/** Pushing: from d to `to`, turned by `turn` at first, seconds of moving. */
interface Push { help: Help; t: number; s: number; d: number; to: number; turn: number; time: number }
/** The views of the key C, in this order: mode, and which of its places. */
const VIEWS: { mode: CameraMode; rear?: true; eyes?: true; far?: true }[] = [{ mode: 'cockpit', rear: true }, { mode: 'cockpit' }, { mode: 'cockpit', eyes: true }, { mode: 'chase' }, { mode: 'chase', far: true }], WATCH: CameraMode[] = ['trackside', 'cockpit', 'chase', 'free'];

/** Another stage on the same road: which way round, what lies on it, the sky over it. target = the time that the splits are compared with (the fastest rival). */
export interface Course { back: boolean; cover: Cover; sky: Sky; /** missing = autumn */ leaves?: Leaves; target: { time: number; splits: number[] } | null; /** spectators; missing = as on the stage of the film */ people?: Crowd; /** false: a rally without pace notes; only arrows at the dangerous corners */ notes?: boolean; /** torque of the engine compared with the usual one of this car */ power?: number; /** how firm the ground of that country is, 1 = as usual: factor of the grip */ firm?: number; /** red earth */ red?: boolean; /** start number of the player */ number?: number; /** grip of the chosen tyres compared with the right ones */ tyre?: number }

/** Behind the menu the road without a name looks like a stage of the season as well, not like the one of the film. */
export const BETWEEN: Course = { back: false, cover: 'gravel', sky: 'cloudy', target: null, notes: false };

export class Game {
  /** the stage as it is driven now; `road` is the one of the film */
  track: Track; readonly road: Track; course: Course | null = null; settings: Settings; readonly input = new Input();
  /** state of the car for this picture */
  readonly car: CarState = newCarState();
  /** what happened since the last picture */
  readonly events: CarEvent[] = [];
  readonly hud: HudState; readonly weather: Weather = newWeather(); view!: View; notes!: Note[];
  /** car of the best run at this moment, or null */
  ghost: CarState | null = null;
  /** how clearly the ghost may be seen, 0 … 1: nothing while it is as near as the own car */
  ghostShow = 0;
  /** posts, signs and tape that lie on the ground: 1 per index of track.solids */
  broken!: Uint8Array;
  /** camera that the player has chosen; camera behind the menu; both may be set */
  /** in the car: the driver's eyes instead of the camera on the cage */ get eyes() { return this.cams.eyes; } set eyes(x: boolean) { this.cams.eyes = x; }
  /** in the car: from the back seats, both of the crew in the picture */ get rear() { return this.cams.rear; } set rear(x: boolean) { this.cams.rear = x; }
  camera: CameraMode = 'cockpit'; menuCamera: CameraMode = 'trackside';
  /** the simulation behind `car` */
  body!: Car; driver!: Driver; ai!: Ai;
  phase: Phase = 'menu';
  /** the computer drives, also during a stage (tests, pictures) */
  auto = false;
  /** Do the times count? false = nothing is read from the browser or kept there, no ghost (tests). */
  get counts() { return this.keep; }
  set counts(v: boolean) { this.keep = v; this.best = this.own ? loadBest() : null; this.hud.best = this.best?.time ?? null; if (!v) this.ghost = null; }
  /** seconds of the replay; speed of the replay, 0 = stands */
  playT = 0; playRate = 1;

  private keep = true; private cams!: Cameras; private director!: Director; /** the slow look at the car before the first start */ private intro = false; /** the camera in front of which the car stops */ private last: Shot = STOP; private anchorX = 0; private anchorY = 0; private rockX = 0; private rockY = 0; private rocking = 0; private rest = 0; private helmet = new Helmet(); private a = newCarState(); private b = newCarState(); private left = 0; /** 60 states of the car a second, from the countdown to the stop behind the finish */ readonly tape = new Tape(); private record = new Recorder(); private tick = 0; private best: Best | null; private ghostCar = newCarState(); private mode: DriverMode = { analogSteer: false, analogPedals: false, help: .5, gearbox: 'auto' }; private inp = newInput();
  private clock = 0; private count = 0; private before: Phase = 'drive'; private counting = false; private t0 = 0; private pen = 0; /** times at the splits with the penalties, to compare with the best run */ private totals: number[] = []; private nextSplit = 0; private top = 0; private lastS = 0; private wrong = 0; /** metres driven and seconds spent beside the road, and where it was left */ private out = 0; private away = 0; private outS = 0; private flip = 0; private stuck = 0; private watch: CameraMode = 'trackside'; private noteAt = 0; private P = centrePoint(); private fps = 60; private evAt = 0; private brAt = 0; private endT = 0;

  /** `run` is not needed any more (the track knows the run of the film) and may be null. */
  constructor(track: Track, run: unknown = null, settings: Settings = DEFAULT_SETTINGS) {
    void run; this.track = this.road = track; this.settings = { ...settings }; this.build(); this.best = this.own ? loadBest() : null;
    this.hud = { phase: 'menu', countdown: COUNT, time: 0, speed: 0, gear: 1, rpm: 0, progress: 0, toGo: FINISH - START, splits: [], best: this.best?.time ?? null, note: null, blind: false, whole: false, wrongWay: false, offRoad: false, result: null, fps: 60, penalties: 0 }; this.toMenu(); this.update(0);
  }

  /** Everything that belongs to one way of driving the road. */
  private build() {
    const T = this.track, c = this.course, g = c ? gripOf(c.cover) * (c.firm ?? 1) : 1, pace = g === 1 ? PACE : { side: PACE.side * g, push: PACE.push * g, stop: PACE.stop * g, top: PACE.top };
    this.limit = null; this.body = new Car(T, tuned(c?.power)); this.body.events = this.events; this.broken = this.body.body.broken; this.driver = new Driver(this.body); this.ai = new Ai(this.body, new Plan(T, pace, FINISH + 74));
    const was = this.cams as Cameras | undefined; this.cams = new Cameras(T); if (was) { this.cams.eyes = was.eyes; this.cams.far = was.far; this.cams.rear = was.rear; }          // on another ground the player keeps the view
    this.director = new Director(T, !!c?.back); this.view = this.cams.view; this.notes = paceNotes(T);
  }
  /** Another stage, or null for the one of the film. The car goes to the menu; start() drives it. */
  setCourse(c: Course | null) { if (c === this.course) return; const old = this.course; this.course = c; if (!old !== !c || old?.back !== c?.back || old?.cover !== c?.cover || old?.power !== c?.power || old?.tyre !== c?.tyre || old?.firm !== c?.firm || old?.leaves !== c?.leaves || old?.people !== c?.people) { this.track = c ? lay(this.road, c.back, c.cover, (c.tyre ?? 1) * (c.firm ?? 1), c.leaves) : this.road; this.crowd = []; if (c?.people) { const plan = besideStage(this.road, c.people, c.back); this.crowd = plan.people; (this.track as unknown as Laid).put(thingSolids(plan.things, this.road.solids.length).map(q => q.solid)); } this.build(); } this.best = this.own ? loadBest() : null; this.ghost = null; }
  /** Best times and the record belong to the stage of the film only. */
  private get own() { return this.keep && !this.course && !ROAD.folder; }
  /** The car as the picture and the sound have to see it: with its place on the road of the film. */
  get shown(): CarState { if (!this.course?.back) return this.car; const o = Object.assign(this.turned, this.car), p = this.at; p.s = o.s; p.d = o.d; this.home(p); o.s = p.s; o.d = p.d; return o; }
  /** The drive as the co-driver sees it (codriver.ts). */
  /** place in `notes` of the one that comes next; a rally without pace notes */ get noteNow() { return this.noteAt; } get blind() { return this.course?.notes === false; }
  get eye() { const c = this.course; return { car: this.car, hud: this.hud, events: this.events, notes: this.notes, edge: this.edge }; }
  /** The fastest speed at a place of the road from which the corners behind it can still be driven, with full braking. Measured with test/edge.ts: a driver with his foot down, braking later and later until he flies off. */
  readonly edge = (s: number) => (this.limit ??= new Plan(this.track, { side: CORNER.side * this.grip, push: 999, stop: CORNER.stop * this.grip, top: 99 })).speed(s); private limit: Plan | null = null;
  private get grip() { const c = this.course; return c ? gripOf(c.cover) * (c.firm ?? 1) * (c.tyre ?? 1) : 1; }
  private turned = newCarState(); private at: StagePoint = { s: 0, d: 0 };
  private home(p: StagePoint) { if (this.course?.back) { p.s = this.track.length - p.s; p.d = -p.d; } return p; }

  // ---------------------------------------------------------------- commands
  /** Go to the start line; the clock begins to count down. */
  start() { this.auto = false; this.line(COUNT); this.intro = true; }
  /** Once more, with a shorter countdown. */
  restart() { this.line(AGAIN); }
  /** The computer drives the stage with clock and instruments, from the place `s` at full speed or from the start line. */
  demo(s = START) { this.line(COUNT); this.auto = true; if (s > START) { this.count = 0; this.phase = 'drive'; this.put(s, this.ai.plan.offset(s), this.ai.plan.speed(s)); this.clock = 0; this.nextSplit = SPLITS.filter(q => q * this.track.length < s).length; } this.update(0); }
  /** The car stands beside the road behind the menu; `behind` = ground and sky there. */
  toMenu(behind: Course | null = null) { this.setCourse(behind); this.phase = 'menu'; this.auto = false; this.ghost = null; this.clear(); this.body.body.mend(); this.count = 0; this.put(MENU.s, MENU.d, 0); }
  pause() { if (this.phase === 'drive' || this.phase === 'countdown') { this.before = this.phase; this.phase = 'pause'; this.input.clear(); } }
  resume() { if (this.phase === 'pause') { this.phase = this.before; this.input.clear(); } }
  /** Watch the last run. */
  replay() { if (this.tape.n < 30) return; this.director.plan(this.tape, this.t0, this.last); this.phase = 'replay'; this.playT = this.director.first; this.playRate = 1; this.evAt = this.brAt = 0; this.broken.fill(0); this.watch = 'trackside'; this.ghost = null; this.cams.jump(); this.input.clear(); }
  /** Back to the time card. */
  endReplay() { if (this.phase !== 'replay') return; this.phase = 'finish'; for (const q of this.tape.broken) this.broken[q.index] = 1; this.cams.jump(); }
  setSettings(s: Settings) { this.settings = { ...s }; }
  /** Put the car back on the road (key R): where it left the road, not where it came to rest. Costs five seconds. Nothing but the player does this; only a car that the computer drives through the whole stage is put back by the game. */
  reset() { if (this.driving) this.record.back(); this.back(); }
  private back() {
    const on = this.driving, at = this.body.s, s = clamp((on ? Math.min(at, this.outS) : at) - 4, START, on ? FINISH - 12 : FINISH + 60), d = this.track.sample(s, this.P).lineD * .6; this.put(s, d, 0); if (on) this.fine(RESET);
  }
  /** The clock runs and somebody drives. (`phase` changes with the picture, this with the step of the physics.) */
  private get driving() { return this.phase === 'drive' || (this.phase === 'countdown' && this.count <= 0); }
  /** Drive a written run again, as fast as the machine can; afterwards the game stands in front of its time card, or in the drive when the run never came to the finish. See check.ts. */
  again(r: Recorded) {
    this.auto = false; this.line(r.countdown * DT > (COUNT + AGAIN) / 2 ? COUNT : AGAIN); const i = this.inp, m = this.mode, set = (help: number, flags: number) => { m.help = help / 100; m.gearbox = flags & 1 ? 'manual' : 'auto'; m.analogSteer = !!(flags & 2); m.analogPedals = !!(flags & 4); }; Object.assign(m, r.mode); i.steer = i.throttle = i.brake = i.handbrake = 0; i.shiftUp = i.shiftDown = false;
    for (const c of r.changes) { for (let n = c.after; n > 0 && this.phase !== 'finish'; n -= 8) { this.events.length = 0; this.steps(Math.min(n, 8), false); } if (this.phase === 'finish') break; if (c.back && this.driving) this.back(); i.steer = c.steer / 127; i.throttle = c.gas / 255; i.brake = c.brake / 255; i.handbrake = c.hand / 255; i.shiftUp = c.up; i.shiftDown = c.down; set(c.help, c.flags); }
    this.events.length = 0; this.input.clear(); this.show();
  }
  /** How fast the world runs: 1, less in the slow motion of the replay, 0 while it is held. Rain, wind and spray should follow. */
  get flow() { return this.phase === 'replay' ? Math.min(1, Math.abs(this.playRate)) : 1; }

  private fine(sec: number) { this.pen += sec; }
  private clear() { this.clock = 0; this.pen = 0; this.totals = []; this.nextSplit = 0; this.top = 0; this.counting = false; this.tape.clear(); this.tick = 0; this.wrong = this.out = this.flip = this.stuck = this.rest = this.rocking = 0; this.helpless = false; this.noteAt = 0; const h = this.hud; h.splits = []; h.result = null; h.wrongWay = h.offRoad = false; h.note = null; h.penalties = 0; h.time = 0; }
  private line(count: number) { this.phase = 'countdown'; this.count = count; this.intro = false; this.clear(); this.body.body.mend(); this.put(START, 0, 0); this.cams.jump(); this.input.clear(); this.inp.shiftUp = this.inp.shiftDown = false; this.listen(); if (!this.course) this.record.start(Math.round(count / DT), this.mode, fingerprint(this.track)); else this.record.stop(); if (this.own) this.best ??= loadBest(); this.hud.best = this.course?.target?.time ?? this.best?.time ?? null; }
  private put(s: number, d: number, v: number) { this.push = null; this.body.place(s, d, 0, v); this.driver.reset(); this.ai.reset(); this.helmet.reset(); this.body.write(this.a); this.body.write(this.b); this.left = 0; this.lastS = s; this.helpless = false; this.flip = this.stuck = this.out = this.away = this.wrong = 0; this.outS = s; this.anchorX = this.anchorY = this.rockX = this.rockY = 1e9; this.tape.jump(); this.cams.jump(); }

  // ---------------------------------------------------------------- one picture
  update(realDt: number) {
    const dt = clamp(realDt, 0, .1), I = this.input; this.events.length = 0; for (const q of this.thuds) { this.body.emit('bang', q); if (this.course) { this.body.vel[0] *= .965; this.body.vel[1] *= .965; } } this.thuds.length = 0; if (realDt > 0) this.fps += (1 / Math.max(realDt, 1e-3) - this.fps) * .05; const G = this.car; I.moving = this.phase !== 'countdown' && Math.hypot(G.vx, G.vy) > 1.6; I.reach = reach(this.view.mode, this.view.eyes); I.poll(dt); this.commands();
    if (this.phase === 'replay') this.play(dt); else if (this.phase !== 'pause') this.simulate(dt);
    const c = this.car; this.at.s = c.s; weatherAt(this.home(this.at).s, this.weather, this.course?.sky, this.course?.leaves); const ph = this.phase, film = ph === 'replay', line = this.intro && ph === 'countdown' && this.count > COUNT - 2, watch = film ? this.watch : ph === 'menu' ? this.menuCamera : line || (ph === 'finish' && this.endT > 1.6) ? 'trackside' : this.camera, V = this.cams; V.shot = ph === 'menu' ? POSTER : line ? LINE : film ? this.director.at(this.playT).shot : ph === 'finish' && c.s > STOP.from ? this.last : this.director.shotAt(c.s); V.side = ph === 'menu' ? .3 : ph === 'finish' ? -.14 : 0; V.outside = ph === 'menu'; I.keep = watch === 'free'; for (const e of this.events) if (e.type === 'hit') { const x = e.vx ?? 0, y = e.vy ?? 0, v = hypot(x, y) || 1, sn = sin(c.yaw), cs = cos(c.yaw); this.cams.knock(e.strength, (x * cs - y * sn) / v, (x * sn + y * cs) / v); }
    if (this.phase !== 'pause' || realDt === 0) this.cams.update(c, watch, this.settings, I.look, dt, this.phase === 'pause', film ? this.playRate : 1); this.show(); if (this.phase === 'drive' || this.phase === 'countdown') this.shake(dt);
  }

  private commands() {
    const A = this.input.actions, ph = this.phase; if (!A.size) return;
    if (A.has('away')) this.pause(); if (A.has('pause')) { if (ph === 'replay') this.endReplay(); else if (ph === 'pause') this.resume(); else this.pause(); }
    if (A.has('camera')) { if (ph === 'replay') this.watch = WATCH[(WATCH.indexOf(this.watch) + 1) % WATCH.length]; else if (ph === 'drive' || ph === 'countdown') { this.intro = false; const K = this.cams, at = VIEWS.findIndex(v => v.mode === this.camera && (v.mode === 'chase' ? !!v.far === K.far : !!v.eyes === K.eyes && (K.eyes || !!v.rear === K.rear))), v = VIEWS[(at + 1) % VIEWS.length]; this.camera = v.mode; K.rear = !!v.rear; K.eyes = !!v.eyes; K.far = !!v.far; } }
    if (A.has('restart') && (ph === 'drive' || ph === 'countdown')) this.restart(); else if (A.has('reset') && ph === 'drive') this.reset();
  }

  /** What the person does and how it is to be understood, rounded like in the record. */
  private listen() {
    const I = this.input, m = this.mode, i = this.inp, k = I.drive; m.analogSteer = I.analogSteer; m.analogPedals = I.analogPedals; m.help = this.settings.steeringHelp; m.gearbox = this.settings.gearbox; i.steer = k.steer; i.throttle = k.throttle; i.brake = k.brake; i.handbrake = k.handbrake; i.shiftUp ||= k.shiftUp; i.shiftDown ||= k.shiftDown; round(i, m);
  }

  private simulate(dt: number) {
    const computer = this.phase === 'menu' || this.phase === 'finish' || this.auto, T = this.tape; this.listen();
    this.left += dt; const n = Math.floor(this.left / DT + 1e-6); this.left = Math.max(0, this.left - n * DT); if (!computer) this.record.add(n, this.inp, this.mode);
    const rec = this.steps(n, computer); if (n > 0) this.save(this.b); lerpCar(this.a, this.b, clamp(this.left / DT, 0, 1), this.car); if (!rec) return; const t = T.seconds, L = this.body.body.brokenList; for (const e of this.events) T.events.push({ t, e }); while (T.broken.length < L.length) T.broken.push({ t, index: L[T.broken.length] });
  }

  /** n steps of the physics with the input as it stands. Returns whether they are on the tape. */
  private steps(n: number, computer: boolean): boolean {
    const B = this.body, m = this.mode, inp = this.inp;
    // the tape runs until the car stands behind the finish
    const T = this.tape, rec = this.phase !== 'menu' && !(this.phase === 'finish' && (this.endT > 16 || this.rest > 2));
    for (let i = 0; i < n; i++) {
      if (i === n - 1) this.save(this.a); if (this.push) { this.shove(this.push); if (this.tick++ % (480 / TAPE_HZ) === 0 && rec) { this.save(this.b); T.add(this.b); } continue; } let c: Controls;
      if (computer) { c = this.ai.step(); if (this.count > 0) { c.clutch = 1; c.brake = 1; c.steer = 0; c.throttle = clamp((4700 - B.drive.rpm) / 500, 0, 1); this.ai.hold(); } else if (this.phase === 'menu') { c.clutch = 1; c.brake = 1; c.throttle = 0; c.steer = MENU.steer * CAR.steerMax; this.ai.hold(); } }
      else { inp.clutch = this.count > 0 ? 1 : 0; c = this.driver.step(inp, m); if (this.count > 0) c.brake = 1; inp.shiftUp = inp.shiftDown = false; }
      B.step(c); this.helmet.step(B); this.rules(); if (this.tick++ % (480 / TAPE_HZ) === 0 && rec) { this.save(this.b); T.add(this.b); }
    }
    return rec;
  }
  private save(o: CarState) { this.body.write(o); o.headYaw = this.helmet.yaw; o.headPitch = this.helmet.pitch; o.headRoll = this.helmet.roll; }

  /** Clock, splits, finish, wrong way, stuck cars; once per step of the physics. */
  private rules() {
    if (this.phase === 'menu') return; const B = this.body, s = B.s, v = B.speed; if (this.count > 0) { this.count -= DT; if (this.count <= 0) { this.count = 0; this.counting = true; this.t0 = this.tape.seconds; } }
    else if (this.driving) this.counting = true; const on = this.driving; if (this.phase === 'finish') { this.endT += DT; this.rest = Math.abs(v) < .5 ? this.rest + DT : 0; }
    if (this.counting && this.phase !== 'finish') {
      this.clock += DT; this.top = Math.max(this.top, v);
      if (this.nextSplit < SPLITS.length && s >= SPLITS[this.nextSplit] * this.track.length) { const total = this.clock + this.pen, i = this.nextSplit++, old = (this.course?.target ?? this.best)?.splits[i]; this.totals.push(total); this.hud.splits.push({ at: SPLITS[i], time: this.clock, delta: old ? total - old : null }); }
      if (s >= FINISH && this.lastS < FINISH) this.finish(this.clock - DT * (s - FINISH) / Math.max(s - this.lastS, 1e-6));
    } this.lastS = s;
    // ---- lost: far away, on the roof, or the wheels turn and the car stays where it is
    const T = this.track, computer = !on || this.auto, far = Math.abs(B.d) > 25 || s < -20 || s > T.length + 110, dx = B.pos[0] - this.anchorX, dy = B.pos[1] - this.anchorY, k = this.inp, wants = computer || k.throttle > .4 || (k.brake > .4 && (this.mode.gearbox === 'auto' || B.drive.gear < 0)); this.flip = B.R[8] < .35 ? this.flip + DT : 0;
    if (dx * dx + dy * dy > MOVED * MOVED || this.count > 0) { this.anchorX = B.pos[0]; this.anchorY = B.pos[1]; this.stuck = 0; }
    else if (this.phase !== 'finish') { if (wants && (computer || Math.abs(B.d) > 2.6 || (k.handbrake < .3 && Math.min(k.throttle, k.brake) < .3))) this.stuck += Math.abs(v) < .7 ? DT * 1.5 : DT; }
    const rx = B.pos[0] - this.rockX, ry = B.pos[1] - this.rockY; if (rx * rx + ry * ry > ROCKED * ROCKED || Math.abs(B.d) < 2.6 || this.phase === 'finish' || this.count > 0) { this.rockX = B.pos[0]; this.rockY = B.pos[1]; this.rocking = 0; } else if (wants) this.rocking += DT;
    const lost = this.flip > 1.6 || this.stuck > STUCK || this.rocking > ROCKING || this.away > LOST; if (this.auto) { if (far || lost) this.back(); }
    else {
      // a car with a player in it is never put back by the game. People may push it; when nobody can, they are asked again a second later
      if (lost || Math.abs(B.d) > EDGE - 2 || s < -17) this.helpless = true; else if (Math.abs(v) > 3 && !this.flip) this.helpless = false; this.fence();
      if (on && this.flip < .3 && (this.stuck > STUCK || this.rocking > ROCKING)) { if (this.call()) return; this.stuck = Math.min(this.stuck, STUCK - 1); this.rocking = Math.min(this.rocking, ROCKING - 1); }
    }
    if (on) {
      const P = T.sample(clamp(s, 0, T.length), this.P), away = Math.abs(turn(P.heading, B.yaw)) > 1.9; this.wrong = away && (v > 2 || hypot(B.vel[0], B.vel[1]) < 2) ? this.wrong + DT : 0; this.hud.wrongWay = this.wrong > 1.2; const off = B.d < -P.edgeL - .4 || B.d > P.edgeR + .4; if (off) { this.out += hypot(B.vel[0], B.vel[1]) * DT; this.away += DT; } else { if (this.out > 0 && s - this.outS - this.out > GAIN) this.fine(CUT); this.out = this.away = 0; this.outS = s; } this.hud.offRoad = off;
    }
  }

  /** Where the known ground ends the car runs out of speed; it can still turn round and drive back. */
  private fence() {
    const B = this.body, V = B.vel, L = this.track.length, d = B.d, s = B.s; if (Math.abs(d) < 8 && s > 0 && s < L + 60) return; const h = this.track.sample(clamp(s, 0, L), this.P).heading, q = sin(h), c = cos(h);
    const hold = (x: number, y: number, room: number) => { const over = V[0] * x + V[1] * y - Math.max(0, room) * EASE; if (over > 0) { V[0] -= over * x; V[1] -= over * y; } };
    const o = Math.sign(d); hold(c * o, -q * o, EDGE - Math.abs(d)); if (s < 0) hold(-q, -c, s + 20); else if (s > L) hold(q, c, L + 108 - s);
  }

  /** Spectators and marshals who are near enough come and push the car straight to the road. The clock runs on, but there is no penalty. false = nobody there, or something in the way. */
  private call(): boolean {
    const B = this.body, T = this.track, s = B.s, d = B.d, side = Math.sign(d); if (!this.crowd.length || Math.abs(d) < 1.6 || Math.abs(d) > 9 || B.R[8] < .85 || s < START + 5 || s > FINISH - 15) return false;
    const h = helpers(this.crowd, B.pos[0], B.pos[1], side, this.lying); if (!h) return false; const P = T.sample(s, this.P), to = side * Math.max(.8, Math.min(1.4, (side < 0 ? P.edgeL : P.edgeR) - 1)), at = { x: 0, y: 0, z: 0 };
    for (let k = 3; k <= 10; k++) { T.toWorld(s, d + (to - d) * k / 10, at); for (const y of [-1.3, 0, 1.3]) { const x = at.x + sin(P.heading) * y, z = at.y + cos(P.heading) * y; if (T.solidsNear(x, z, .8).some(q => q.kind === 'fixed')) return false; } }
    this.push = { help: h, t: 0, s, d, to, turn: turn(P.heading, B.yaw), time: 2 + Math.abs(d - to) * .75 }; return true;
  }
  /** One step of pushing: first they run to the car, then it moves. */
  private shove(q: Push) {
    const B = this.body; q.t += DT; if (this.counting) this.clock += DT; B.t += DT; const u = clamp((q.t - q.help.ready) / q.time, 0, 1), k = u * u * (3 - 2 * u), t = B.t; if (u > 0) { B.place(q.s, q.d + (q.to - q.d) * k, q.turn * (1 - k), 0); B.t = t; } if (u < 1) return;
    this.push = null; this.driver.reset(); this.ai.reset(); this.lastS = q.s; this.helpless = false; this.stuck = this.rocking = this.away = this.wrong = 0; this.anchorX = this.anchorY = this.rockX = this.rockY = 1e9;
  }
  /** The picture tells that the car has hit somebody beside the road: a thud, and the car loses a little speed. On the stage of the film the speed stays, because its record is checked by driving it again. */
  struck(_who: number, v: number) { if (this.phase === 'replay' || this.phase === 'menu') return; this.thuds.push(Math.min(.6, .12 + v * .018)); }
  private thuds: number[] = []; /** people whom the car has hit (numbers in Plan.people) */ lying?: Set<number>;
  /** Who pushes the car now, for the picture. */
  get helping(): Help | null { return this.phase === 'replay' ? null : this.push?.help ?? null; }
  /** on its roof, stuck or lost, until it drives again */ private helpless = false; private push: Push | null = null; private crowd: Person[] = [];

  private finish(time: number) {
    const total = time + this.pen, splits = this.hud.splits.map(q => q.time), player = !this.auto && this.own, old = player ? this.best : this.course?.target ?? null, best = player && (!old || total < old.time); this.phase = 'finish'; this.last = stopFor(this.body.speed); this.endT = 0; this.counting = false; this.clock = time; this.hud.wrongWay = this.hud.offRoad = false; this.hud.result = { time: total, splits, penalties: this.pen, best, previousBest: old?.time ?? null, topSpeed: this.top, driver: player || (this.course && !this.auto) ? 'player' : 'computer' }; this.record.stop(); if (!this.auto && !this.course) this.hud.result.record = this.record.text();
    const d = this.driver.out, a = this.ai.out; if (!this.auto) { this.ai.reset(); a.steer = d.steer; a.throttle = 0; a.brake = d.brake; } if (best) { this.best = { time: total, splits: this.totals, ghost: Ghost.from(this.tape, this.t0, this.tape.seconds) }; saveBest(this.best); }
  }

  private play(dt: number) {
    const T = this.tape, D = this.director, k = this.input.drive, old = this.playT, rate = k.steer > .3 ? 4 : k.steer < -.3 ? -4 : k.handbrake > .5 ? 0 : this.watch === 'trackside' ? D.rate(old) : 1, want = clamp(old + dt * rate, D.first, D.end), t = this.playT = clamp(D.skip(want, rate < 0), D.first, D.end); this.playRate = rate; T.at(t, this.car); if (t !== want || T.jumped(old, t)) this.cams.jump(); if (rate < 0) { while (this.evAt > 0 && T.events[this.evAt - 1].t > this.playT) this.evAt--; while (this.brAt > 0 && T.broken[this.brAt - 1].t > this.playT) this.broken[T.broken[--this.brAt].index] = 0; }
    while (this.evAt < T.events.length && T.events[this.evAt].t <= this.playT) { const q = T.events[this.evAt++]; if (rate > 0 && rate <= 1 && q.t > t - .1) this.events.push(q.e); } while (this.brAt < T.broken.length && T.broken[this.brAt].t <= this.playT) this.broken[T.broken[this.brAt++].index] = 1;
    if (t >= D.end && rate > 0) this.endReplay();
  }

  // ---------------------------------------------------------------- interface
  private show() {
    const h = this.hud, c = this.car, replay = this.phase === 'replay'; if (this.phase === 'countdown' && this.count <= 0 && h.countdown <= 0) this.phase = 'drive'; h.phase = this.phase; h.countdown = this.count; h.time = replay ? clamp(this.playT - this.t0, 0, this.clock) : this.clock; h.speed = Math.abs(c.speed); h.gear = c.gear; h.rpm = c.rpm; h.progress = clamp(c.s / this.track.length, 0, 1); h.toGo = Math.max(0, FINISH - c.s); h.penalties = this.pen; h.fps = this.fps; h.blind = this.course?.notes === false; h.whole = !!this.course; h.inside = this.camera === 'cockpit'; h.pushed = !!this.push; h.stranded = this.helpless && !this.push; this.note(c, h);
    if ((this.phase === 'drive' || (this.phase === 'countdown' && this.count <= 0)) && this.best?.ghost && !this.auto) { this.ghost = this.clock < this.best.ghost.seconds ? this.ghostCar : null; if (this.ghost) { this.best.ghost.at(this.clock, this.ghost); this.ghostShow = sst(4.5, 11, hypot(this.ghost.x - c.x, this.ghost.y - c.y)); } } else this.ghost = null;
  }

  /** The co-driver reads the corner that comes next; a corner stays until its second half. */
  private note(c: CarState, h: HudState) {
    const L = this.notes; while (this.noteAt > 0 && c.s < L[this.noteAt - 1].s0 - 5) this.noteAt--; while (this.noteAt < L.length && c.s > L[this.noteAt].s0 + (L[this.noteAt].s1 - L[this.noteAt].s0) * .55) this.noteAt++;
    const n = L[this.noteAt], far = n ? n.s0 - c.s : 1e9; if (!n || (h.blind ? far > READ || !n.side || n.grade > ARROW : far > clamp(Math.abs(c.speed) * 5.5, 90, 170))) { h.note = null; return; } if (!h.note) h.note = { distance: 0, grade: 0, side: 0, text: '' }; h.note.distance = Math.max(0, far); h.note.grade = n.grade; h.note.side = n.side; h.note.text = n.text; const q = L[this.noteAt + 1]; h.note.next = !h.blind && n.grade && q?.grade && q.s0 - n.s1 < 32 ? q : null;
  }

  private shake(dt: number) {
    let strong = 0, weak = 0; for (const e of this.events) { if (e.type === 'hit' || e.type === 'land') strong = Math.max(strong, .25 + .75 * e.strength); if (e.type === 'bang') strong = Math.max(strong, .5 * e.strength); if (e.type === 'splash') weak = Math.max(weak, .6 * e.strength); if (e.type === 'scrape') weak = Math.max(weak, .8 * e.strength); }
    const c = this.car, w = c.wheels, v = Math.abs(c.speed); let slip = 0, soft = 0; for (let i = 0; i < 4; i++) { if (w[i].contact) slip = Math.max(slip, hypot(w[i].slipLong, w[i].slipLat)); soft = Math.max(soft, w[i].soft); } weak = Math.max(weak, clamp((slip - 1.5) / 10, 0, .4), soft * clamp(v / 25, 0, .5), c.limiter ? .25 : 0); this.input.rumble(strong, weak, dt);
  }
}
