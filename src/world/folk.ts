/** How the people beside the road stand, move and are dressed: bones, movements and who wears what. Plain TypeScript without WebGPU; src/render/folk.ts draws them. docs/people.md.
 *  Bodies, faces and movements come from the Rocketbox avatars of Microsoft (MIT, public/assets/people/LICENSE-Rocketbox.txt), packed by pipeline/people. Their space: metres, z up, they look along −y. */
import { POINTS, type Doll } from './ragdoll.ts';
import { POLICE, VARIANTS, type Crowd, type Person } from './people.ts';

export interface Rest { name: string; /** direction (w x y z) and place of every bone at rest */ q: number[][]; p: number[][]; /** mean brightness of the cloth above and below the belt */ bright?: [number, number, number]; hair?: boolean }
export interface GeometryMeta { bones: string[]; parents: number[]; bodies: Rest[]; heads: Rest[]; hats: { name: string; head: string }[]; colour: string[]; hair: string[] }
export interface Clip { name: string; first: number; frames: number; speed: number }
/** Matrices per person: the bones of the body, those that move the head (another person's head has another rest), what is held, the hat. */
export const SLOTS = 64, HEAD_SLOT = 52, HELD_SLOT = 62, HAT_SLOT = 63;
const UP = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'L Clavicle', 'L UpperArm', 'R Clavicle', 'R UpperArm'];
/** Bone of a vertex of the head → its matrix. */
export const headSlots = (bones: string[]) => bones.map(b => HEAD_SLOT + Math.max(0, UP.includes(b) ? UP.indexOf(b) : UP.indexOf('Spine2')));

export type Held = 'camera' | 'cup' | 'cards' | Brolly | null;
/** Umbrellas of the time: a black one, a green one, a big one from the golf course. */
export const BROLLY = ['black', 'green', 'golf'] as const; export type Brolly = typeof BROLLY[number];
export const brolly = (h: Held): h is Brolly => (BROLLY as readonly (string | null)[]).includes(h);
/** What somebody looks like. Colours: 0xRRGGBB, −1 = as in the picture. */
export interface Look { body: number; head: number; hat: number; held: Held; top: number; low: number; hatColour: number; /** gloves, −1 = bare hands */ gloves: number; /** wool around the neck, in the colour of the hat */ scarf: boolean; woman: boolean; /** dark skin over a light picture */ dark?: boolean; /** black boots */ police?: boolean }
/** Clothes by weather; how often, and the colours that the cloth may take. */
type Wear = [body: string, share: number, colours: number[]];
const WAX = [0x4d4f33, 0x4d4f33, 0x3b4128, 0x2a3040, 0x54432f, 0x3c3f42, 0xb8922e, 0x34507c, 0x7e322e, 0x3b6150], DOWN = [0x24365c, 0x7a2024, 0x2c4a3a, 0x33363c, 0x5b4a36, 0x8a4a20, 0x47505c, 0x5a2a3c], COAT = [0x6e5a40, 0x2c3140, 0x3a3f36, 0x4a4238, 0x35363a, 0x7a6a4c, 0xa8862c], KNIT = [0x2f3d58, 0x6b2a2a, 0x3b4a35, 0x6d6353], PLAID = [-1, 0x2c4a78, 0x3d5a38, 0x7a5a2c], VESTS = [0x7d6f52, 0x4c5136, 0x5b3a28, 0x2f3a52];
const SUN = [-1, 0xb9b4a4, 0x8a9db0, 0x9c3f34, 0xb08a3e, 0x55697f, 0x6d7b52, 0xc4beb0];
const MEN: Record<Crowd['dress'], Wear[]> = {
  hot: [['polo', 4, SUN], ['brown', 1.5, [-1]], ['tee', 3, SUN], ['blue', 3, [-1, ...SUN]], ['shorts', 2, [-1]], ['shirt', 3, [-1]]],
  cold: [['waxed', 4.5, WAX], ['quilt', 1, DOWN], ['coat', 2.6, COAT], ['bomber', 1.2, [-1]], ['jumper', 2, KNIT], ['vest', 1.8, VESTS], ['plaid', 1.2, PLAID], ['blazer', .7, [-1]], ['tweed', 1.2, [-1]], ['denim', 1.6, [-1]]],
  mild: [['vest', 3, VESTS], ['denim', 3, [-1]], ['bomber', .6, [-1]], ['jumper', 4.5, KNIT], ['plaid', 3, PLAID], ['track', 2, [-1, 0x24407c, 0x2d6247]], ['shirt', 2.5, [-1, 0x4f6484, 0x8a7f66, 0x6f3b36]], ['waxed', 1, WAX], ['blazer', 1, [-1]]],
}, WOMEN: Record<Crowd['dress'], Wear[]> = { hot: [['blouse', 1, [-1]], ['green', 1, [-1]]], cold: [['quilt', 1.4, DOWN], ['coat', 2.6, COAT], ['waxed', 3, WAX], ['belted', .7, [-1]], ['leather', .4, [-1]], ['cardigan', .4, [-1]]], mild: [['leather', .5, [-1]], ['belted', .5, [-1]], ['cardigan', 1, [-1]], ['waxed', 1.2, WAX], ['coat', .5, COAT]] };
/** The head that belongs to a body, and those that may take its place (the hands have the same skin). */
const OWN: Record<string, string> = { tweed: 'm03', vest: 'm05', blazer: 'm07', track: 'm06', denim: 'm14', shirt: 'm14', jumper: 'm02', waxed: 'garden', quilt: 'garden', coat: 'm02', wind: 'm06', bomber: 'm05', plaid: 'm05', marshal: 'm07', leather: 'f04', belted: 'f07', cardigan: 'f09', polo: 'm07', brown: 'm06', tee: 'm02', blue: 'm06', shorts: 'm02', blouse: 'f04', green: 'f04' };
const ANY = ['m02', 'm03', 'm05', 'm06', 'm07', 'm13', 'm14', 'garden', 'beard'], HER = ['f07', 'f09', 'f07', 'f04'], /** in the warmth, without the short fair hair of a later time */ WARM = ['f07', 'f09', 'f13'];
/** The first two are black men; the others get darker skin when they are drawn. */
const AFRICA = ['m12', 'm04', 'm12', 'm04', 'm12', 'm07', 'm02'];
/** Bare arms in the same picture as the cloth: only what is not skin takes another colour. */
export const SLEEVES = ['polo', 'tee', 'blue', 'green', 'blouse'];
/** Hair that fits under a woollen hat. */
const SHORT = ['m02', 'm03', 'm05', 'm06', 'm07', 'm13', 'm14', 'garden', 'm12', 'f04', 'f09'];
const LEGS = [0x3d4a60, 0x4c5a70, 0x2f3239, 0x4a4537, 0x3a3630, 0x26282d, 0x565a5e];
/** Worn open: in the cold with a scarf, and not by two neighbours. */
const OPEN = ['coat', 'blazer', 'tweed', 'denim', 'vest', 'belted', 'cardigan'];
const GLOVES = [0x202226, 0x202226, 0x3a2c22, 0x2a3350, 0x4a2024];
const HATS = [-1, 0x7a2226, 0x27375c, 0x2c4a33, 0x8a7a5e, 0x3a3a3e];

const TWEED = [0x5a5142, 0x4a4a46, 0x6b5a40, 0x3c4034, 0x54463a], PEAK = [0x27375c, 0x7a2226, 0x2c4a33, 0xb9b4a4, 0x8a4a20, 0x2f3136];
/** What somebody has on his head: wool in the cold, caps in every weather, the cap of the uniform. '' = nothing. A cap covers less than wool, but some hair is too thick for it. */
function hatOf(head: string, police: boolean, dress: Crowd['dress'], woman: boolean, r: number, hood = false): string {
  if (head === 'beard' || head === 'm04') return ''; if (police) return 'service'; if (hood && head !== 'f09') return 'hood'; if (dress === 'cold') return head === 'f04' ? 'beanie' : woman ? (r < .5 && SHORT.includes(head) ? 'beanie' : '') : r < .34 && SHORT.includes(head) ? 'beanie' : !NARROW.includes(head) ? '' : r < .58 ? 'flat' : r < .74 ? 'peak' : '';
  return woman || !NARROW.includes(head) ? '' : dress === 'hot' ? (r < .34 ? 'peak' : r < .40 ? 'flat' : '') : r < .15 ? 'flat' : r < .32 ? 'peak' : '';
}
/** Heads that are narrow enough for a cap. */
const NARROW = ['m03', 'm05', 'm07', 'm12', 'm13', 'm14', 'garden', 'f07', 'f09'];

/** Neighbours do not look alike: the last few faces and clothes are not taken again at once. */
export function looksOf(people: Person[], m: GeometryMeta, dress: Crowd['dress'], skin?: Crowd['skin'], wet = false): Look[] {
  const out: Look[] = []; people.forEach((p, n) => { let best: Look | null = null, least = 9; for (let k = 0; k < 16 && least > 0; k++) { const l = lookOf(p, n + k * 1009, m, dress, skin, wet, n); let same = 0; for (let j = Math.max(0, n - 40); j < n; j++) { const far = Math.abs(people[j].s - p.s); if (far > 16) continue; if (out[j].head === l.head) same += 2 / (1 + far / 3); if (brolly(l.held) && brolly(out[j].held) && Math.hypot(people[j].x - p.x, people[j].y - p.y) < 2.4) same += 3; if (far > 9) continue; if (!p.marshal && out[j].body === l.body && out[j].top === l.top) same += 1; else if (!p.marshal && out[j].body === l.body && m.bodies[l.body].name !== 'waxed' && m.bodies[l.body].name !== 'quilt') same += .8; } if (same < least) { least = same; best = l; } } out.push(best!); }); return out;
}
export function lookOf(p: Person, n: number, m: GeometryMeta, dress: Crowd['dress'], skin?: Crowd['skin'], wet = false, /** the same at every try for one person, or whoever is rare would be drawn too often */ who = n): Look {
  const v = VARIANTS[p.variant], r = (k: number) => { const x = Math.sin((n + 1) * 12.9898 + k * 78.233 + p.s) * 43758.5453; return x - Math.floor(x); }, rare = (Math.sin((who + 1) * 12.9898 + 12 * 78.233 + p.s) * 43758.5453 % 1 + 1) % 1, uniform = p.colours[2], pick = <T>(a: readonly T[], k: number) => a[Math.floor(r(k) * a.length)], cold = dress === 'cold';
  const police = !p.marshal && p.variant === POLICE; let [body, , colours]: Wear = police ? ['waxed', 1, [uniform]] : dress === 'hot' ? ['polo', 1, [0xd2601e]] : ['marshal', 1, [-1]]; if (!p.marshal && !police) { const list = (v.woman ? WOMEN : MEN)[dress]; let at = r(1) * list.reduce((a, w) => a + w[1], 0); for (const w of list) if ((at -= w[1]) <= 0) { [body, , colours] = w; break; } }
    const hood = false; let top = pick(colours, 5);
  const dark = skin === 'dark' ? rare < .9 : !police && !p.marshal && !v.woman && rare < .012; if (dark) { if (body === 'brown') body = 'polo'; } const free = ANY.includes(OWN[body]) && r(2) < .9, head = dark ? pick(v.woman && !p.marshal ? ['f07', 'f09'] : skin === 'dark' ? AFRICA : ['m12'], 3) : v.woman && !p.marshal ? pick(cold ? HER : WARM, 3) : free ? pick(!cold ? ANY.filter(q => q !== 'beard') : ANY, 3) : OWN[body], hat = m.hats.findIndex(h => h.name === hatOf(head, police, dress, !!v.woman, r(4), hood));
  return { body: m.bodies.findIndex(b => b.name === body), head: m.heads.findIndex(b => b.name === head), hat, held: v.pose === 'camera' ? 'camera' : v.pose === 'cup' ? 'cup' : v.pose === 'board' ? 'cards' : wet && !police && !p.marshal && r(13) < (v.woman ? .30 : .17) ? BROLLY[Math.floor(r(14) * 2.6)] : null, top, low: police ? uniform : ['waxed', 'quilt', 'coat'].includes(body) ? pick(LEGS, 9) : -1, hatColour: police ? uniform : m.hats[hat]?.name === 'hood' ? top : m.hats[hat]?.name === 'flat' ? pick(TWEED, 6) : m.hats[hat]?.name === 'peak' ? pick(PEAK, 6) : pick(HATS, 6), gloves: police ? 0x17181a : cold && (body === 'waxed' || body === 'quilt' || r(7) < .6) ? pick(GLOVES, 8) : -1, scarf: cold && !p.marshal && m.hats[hat]?.name !== 'hood' && r(11) < (OPEN.includes(body) ? .85 : .3), woman: !!v.woman && !p.marshal, dark, police };
}

// ---------------------------------------------------------------- movement
/** What somebody does at the moment. */
export type Act = 'idle' | 'watch' | 'shock' | 'flinch' | 'kneel' | 'talk' | 'cheer' | 'picture' | 'walk' | 'run' | 'push';
const IDLE = { m: ['m_idle_neutral_01', 'm_idle_neutral_03', 'm_idle_neutral_05', 'm_idle_neutral_07', 'm_idle_look_around_01', 'm_idle_look_around_03', 'm_idle_waiting_01', 'm_idle_waiting_02', 'm_idle_breathe_01', 'm_idle_look_around_02'], f: ['f_idle_neutral_01', 'f_idle_neutral_02', 'f_idle_look_around_01', 'f_idle_waiting_01', 'f_idle_neutral_06', 'f_idle_look_around_02'] };
const TALK = { m: ['m_gestic_talk_neutral_01', 'm_gestic_talk_relaxed_01', 'm_gestic_talk_relaxed_02', 'm_gestic_laugh_low'], f: ['f_gestic_talk_neutral_01'] };
const CHEER = { m: ['m_cheer_01', 'm_cheer_03', 'm_claphands_01', 'm_claphands_02', 'm_wave_01', 'm_wave_02'], f: ['f_cheer_01', 'f_claphands_01', 'f_wave_01'] };

/** How somebody holds arms and legs while nothing else is to be done; lies over the clips. Sides: [left, right]. */
export type Arm = 'free' | 'pocket' | 'cross' | 'back' | 'hold';
export interface Stance { arms: [Arm, Arm]; /** the weight on one leg: side −1 .. 1 */ weight: number; /** the free foot: forwards, outwards (metres), turned (radians) */ foot: [number, number, number]; /** back: turned, bent to the front */ twist: number; bow: number }
/** One person's movement: two clips flow into each other. */
export interface Motion { stance: Stance; /** how much of the stance is there, 0 .. 1 */ rest: number; act: Act; a: number; ta: number; b: number; tb: number; mix: number; seed: number; /** whoever kneels beside somebody: where his left and his right hand go, in the space of the body, and how far they are there, 0 .. 1 */ touch?: { at: number[][]; w: number; t: number }; /** hit by the car: the pose at that moment and where the 15 points are now, in the space of the body */ fall?: { from: { q: Float32Array; at: number[] }; at: Float64Array; doll: Doll; /** seconds since he came to rest */ lies?: number } }
export const newMotion = (seed: number): Motion => ({ stance: stanceOf(seed, null), rest: 1, act: 'idle', a: -1, ta: 0, b: -1, tb: 0, mix: 1, seed });

export function stanceOf(seed: number, held: Held): Stance {
  const r = (k: number) => { const x = Math.sin(seed * 917.3 + k * 37.719) * 24634.6345; return x - Math.floor(x); }, a = r(1), arms: [Arm, Arm] = held === 'camera' ? ['hold', 'hold'] : held ? [r(2) < .7 ? 'pocket' : 'free', 'free'] : a < .42 ? ['pocket', 'pocket'] : a < .54 ? ['pocket', 'free'] : a < .62 ? ['free', 'pocket'] : a < .64 ? ['cross', 'cross'] : a < .82 ? ['back', 'back'] : ['free', 'free'], e = r(3) < .5 ? -1 : 1, w = .35 + .65 * r(4);
  return { arms, weight: e * w, foot: [.02 + .16 * r(5) * (r(6) < .75 ? 1 : -.6), .02 + .09 * r(7), .15 + .45 * r(8)], twist: (r(9) - .5) * .28, bow: r(10) * .09 };
}

type M = Float32Array;
/** q (w x y z) times vector, added to out. */
const turn = (q: M, i: number, x: number, y: number, z: number, o: M, k: number) => { const w = q[i], a = q[i + 1], b = q[i + 2], c = q[i + 3], tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x); o[k] += x + w * tx + b * tz - c * ty; o[k + 1] += y + w * ty + c * tx - a * tz; o[k + 2] += z + w * tz + a * ty - b * tx; };
/** a ← r · a for the bone at i */
const before = (r: number[], a: M, i: number) => { const [w, x, y, z] = r, e = a[i], f = a[i + 1], g = a[i + 2], h = a[i + 3]; a[i] = w * e - x * f - y * g - z * h; a[i + 1] = w * f + x * e + y * h - z * g; a[i + 2] = w * g - x * h + y * e + z * f; a[i + 3] = w * h + x * g - y * f + z * e; };

/** Rest of a body in the form that the movement needs. */
interface Bones { off: M; back: M; p: M; high: number }
export class Poser {
  readonly clips: Clip[]; private fps: number; private byName = new Map<string, number>(); private bodies: Bones[]; private heads: Bones[]; private hats: Bones[]; private par: number[]; private at: Record<string, number> = {}; private q: M; private p: M; private held: Record<'camera' | 'cup' | 'cards', { q: M; p: number[]; bone: number }>;
  private unit = new Float32Array(4); private up: number[]; private chain: { arm: number; fore: number; hand: number[] }[];
  private m: GeometryMeta; private fq: Int16Array; private fp: M;
  constructor(m: GeometryMeta, clips: { fps: number; clips: Clip[] }, fq: Int16Array, fp: M) {
    this.m = m; this.fq = fq; this.fp = fp; this.clips = clips.clips; this.fps = clips.fps; clips.clips.forEach((c, i) => this.byName.set(c.name, i)); this.par = m.parents; m.bones.forEach((b, i) => { this.at[b] = i; }); const n = m.bones.length; this.q = new Float32Array(n * 4); this.p = new Float32Array(n * 3); this.up = UP.map(b => this.at[b]);
    const rest = (r: Rest): Bones => { const back = new Float32Array(n * 4), off = new Float32Array(n * 3), p = new Float32Array(r.p.flat()); r.q.forEach(([w, x, y, z], i) => back.set([w, -x, -y, -z], i * 4)); for (let i = 1; i < n; i++) { const k = this.par[i]; turn(back, k * 4, p[i * 3] - p[k * 3], p[i * 3 + 1] - p[k * 3 + 1], p[i * 3 + 2] - p[k * 3 + 2], off, i * 3); } return { off, back, p, high: p[2] / .9 }; };
    this.bodies = m.bodies.map(rest); this.heads = m.heads.map(rest); this.hats = m.hats.map(h => this.heads[m.heads.findIndex(q => q.name === h.head)]); this.chain = ['L', 'R'].map(s => ({ arm: this.at[s + ' UpperArm'], fore: this.at[s + ' Forearm'], hand: m.bones.flatMap((b, i) => b.startsWith(s + ' Hand') || b.startsWith(s + ' Finger') ? [i] : []) }));
    // what is held keeps its place in the hand: taken from the moment in which it is used
    const hold = (clip: string, frame: number, bone: string, where: (g: (b: string) => number[]) => number[]) => { const c = this.clips[this.byName.get(clip)!]; this.mixed({ ...newMotion(0), a: c === undefined ? 0 : this.byName.get(clip)!, ta: frame / this.fps }); this.place(this.bodies[0]); const i = this.at[bone], x = where(b => [0, 1, 2].map(k => this.p[this.at[b] * 3 + k])), q = this.q.slice(i * 4, i * 4 + 4), inv = new Float32Array([q[0], -q[1], -q[2], -q[3]]), o = new Float32Array(3); turn(inv, 0, x[0] - this.p[i * 3], x[1] - this.p[i * 3 + 1], x[2] - this.p[i * 3 + 2], o, 0); return { q: inv, p: [...o], bone: i }; };
    this.held = { camera: hold('m_take_picture', 44, 'R Hand', g => { const h = g('Head'), a = g('L Finger2'), b = g('R Finger2'); return [(a[0] + b[0]) / 2, Math.min(a[1], b[1], h[1] - .15), (a[2] + b[2]) / 2 + .02]; }), cup: hold('m_drink_idle', 60, 'R Hand', g => { const a = g('R Finger02'), b = g('R Finger21'), c = g('R Hand'); return [(a[0] + b[0]) / 2 - .002, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + .012]; }), cards: hold('m_drink_idle', 60, 'R Hand', g => { const a = g('R Finger2'); return [a[0] + .06, a[1] - .06, a[2] + .06]; }) };
  }
  /** Which clip belongs to what somebody does. */
  clipOf(act: Act, m: Motion, woman: boolean, held: Held): number {
    const s = woman ? 'f' : 'm', pick = (a: string[]) => a[Math.floor(m.seed * 997) % a.length]; return this.byName.get(act === 'walk' ? s + '_walk_neutral' : act === 'run' ? (woman ? 'f_run_fast_01' : m.seed < .5 ? 'm_run_fast_01' : 'm_run_fast_02') : act === 'picture' ? 'm_take_picture' : act === 'talk' && !held ? pick(TALK[s]) : act === 'cheer' && !held ? pick(CHEER[s]) : act === 'flinch' || act === 'kneel' ? s + '_crouch_in' : act === 'watch' || act === 'shock' ? (woman ? 'f_idle_look_around_01' : 'm_idle_nervous_01') : act === 'push' ? s + '_walk_neutral' : held === 'cup' || held === 'cards' ? 'm_drink_idle' : pick(IDLE[s]))!;
  }
  /** A step in time. pace = how fast the feet really go, m/s. */
  step(m: Motion, act: Act, dt: number, pace: number, woman: boolean, held: Held) {
    const want = this.clipOf(act, m, woman, held); if (m.a < 0) { m.a = want; m.act = act; m.ta = m.seed * this.clips[want].frames / this.fps; } else if (want !== m.a && (m.mix >= 1 || (act === 'flinch' || act === 'run') && m.mix > .35)) { m.b = m.a; m.tb = m.ta; m.a = want; m.ta = act === 'cheer' || act === 'walk' || act === 'run' || act === 'flinch' || act === 'kneel' ? 0 : act === 'picture' ? .8 : m.seed * this.clips[want].frames / this.fps; m.mix = 0; } m.act = act;
    const speed = (k: number) => { const c = this.clips[k]; return /crouch/.test(c.name) ? 2.6 : c.speed ? Math.min(1.6, Math.max(c.speed > 5 ? .85 : 0, pace / c.speed)) : .92 + .16 * m.seed; }; m.ta += dt * speed(m.a); if (act === 'picture' && m.ta > 56 / this.fps) m.ta = 56 / this.fps; if (act === 'kneel') m.ta = Math.min(m.ta, this.clips[m.a].frames * .72 / this.fps); if (act === 'flinch') m.ta = Math.min(m.ta, this.clips[m.a].frames * (.26 + .16 * m.seed) / this.fps); if (m.b >= 0) m.tb += dt * speed(m.b); m.mix = Math.min(1, m.mix + dt / (act === 'run' || act === 'flinch' ? .16 : .35)); const still = act === 'idle' || act === 'talk' ? 1 : 0; m.rest = Math.max(0, Math.min(1, m.rest + (still ? dt / .7 : -dt / .3)));
  }
  /** Directions of all bones and the place of the pelvis: q, p[0..2]. */
  private mixed(m: Motion) {
    const N = this.par.length, q = this.q, e = m.mix < 1 && m.b >= 0 ? 1 - m.mix * m.mix * (3 - 2 * m.mix) : 0; q.fill(0); this.p[0] = this.p[1] = this.p[2] = 0;
    for (const [clip, t, w] of [[m.a, m.ta, 1 - e], [m.b, m.tb, e]] as const) {
      if (w <= 0 || clip < 0) continue; const c = this.clips[clip], n = c.speed ? c.frames - 1 : c.frames, f = ((t * this.fps) % n + n) % n, i = Math.floor(f), u = f - i, a = c.first + i, b = c.first + (i + 1) % (c.speed ? c.frames : n);
      for (const [fr, k] of [[a, (1 - u) * w], [b, u * w]] as const) { for (let j = 0; j < N * 4; j += 4) { const o = fr * N * 4 + j, F = this.fq, s = q[j] * F[o] + q[j + 1] * F[o + 1] + q[j + 2] * F[o + 2] + q[j + 3] * F[o + 3] < 0 ? -k / 32767 : k / 32767; q[j] += F[o] * s; q[j + 1] += F[o + 1] * s; q[j + 2] += F[o + 2] * s; q[j + 3] += F[o + 3] * s; } for (let j = 0; j < 3; j++) this.p[j] += this.fp[fr * 3 + j] * k; }
    }
    for (let j = 0; j < N * 4; j += 4) { const l = 1 / (Math.hypot(q[j], q[j + 1], q[j + 2], q[j + 3]) || 1); q[j] *= l; q[j + 1] *= l; q[j + 2] *= l; q[j + 3] *= l; }
  }
  /** Places of the bones from their directions. */
  private place(r: Bones) { const p = this.p; for (let b = 1; b < this.par.length; b++) { const k = this.par[b]; for (let j = 0; j < 3; j++) p[b * 3 + j] = p[k * 3 + j]; turn(this.q, k * 4, r.off[b * 3], r.off[b * 3 + 1], r.off[b * 3 + 2], p, b * 3); } }
  /** Turns a part of an arm so that it points along d; the hand goes with the forearm. */
  private aim(bones: number[], from: number, to: number, d: number[], w: number) {
    const p = this.p; let x = p[to * 3] - p[from * 3], y = p[to * 3 + 1] - p[from * 3 + 1], z = p[to * 3 + 2] - p[from * 3 + 2]; const l = Math.hypot(x, y, z) || 1, e = Math.hypot(...d); x /= l; y /= l; z /= l; const a = d[0] / e, b = d[1] / e, c = d[2] / e, dot = x * a + y * b + z * c, r = [1 + dot, (y * c - z * b) * w, (z * a - x * c) * w, (x * b - y * a) * w], n = Math.hypot(...r) || 1; const k = r.map(v => v / n); for (const i of bones) before(k, this.q, i * 4);
  }
  /** Two parts of a limb so that its end comes to a place; pole = where the elbow or the knee points. */
  private reach(r: Bones, a: number, b: number, c: number, all: number[], low: number[], t: number[], pole: number[], w: number) {
    const p = this.p, at = (i: number) => [p[i * 3], p[i * 3 + 1], p[i * 3 + 2]], A = at(a), B = at(b), C = at(c), sub = (x: number[], y: number[]) => [x[0] - y[0], x[1] - y[1], x[2] - y[2]], len = (x: number[]) => Math.hypot(x[0], x[1], x[2]), l1 = len(sub(B, A)), l2 = len(sub(C, B)); const T = [0, 1, 2].map(k => C[k] + (t[k] - C[k]) * w), D = sub(T, A), d = Math.min(l1 + l2 - .004, Math.max(Math.abs(l1 - l2) + .01, len(D))), u = D.map(x => x / (len(D) || 1)), k = pole[0] * u[0] + pole[1] * u[1] + pole[2] * u[2], q = [pole[0] - u[0] * k, pole[1] - u[1] * k, pole[2] - u[2] * k], n = len(q) || 1, cos = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), sin = Math.sqrt(Math.max(0, 1 - cos * cos)), one = [0, 1, 2].map(j => u[j] * cos + q[j] / n * sin);
    this.aim(all, a, b, one, 1); this.place(r); const E = at(b); this.aim(low, b, c, [0, 1, 2].map(j => A[j] + u[j] * d - E[j]), 1); this.place(r);
  }
  /** Weight on one leg, hands in the pockets, arms crossed … over whatever the clip does. */
  private stand(r: Bones, m: Motion) {
    const w = m.rest * m.rest * (3 - 2 * m.rest), S = m.stance, p = this.p, h = r.high, q = this.q, A = this.at; if (w < .01) return; this.place(r); const names = this.m.bones, side = (k: number) => k ? 'R' : 'L', place = (b: string) => [0, 1, 2].map(k => p[A[b] * 3 + k]);
    // feet stay where they are, except the free one
    const feet = [0, 1].map(k => place(side(k) + ' Foot')), free = S.weight > 0 ? 1 : 0, e = free ? -1 : 1; feet[free][1] -= S.foot[0] * w; feet[free][0] += e * S.foot[1] * w; feet[free][2] += .004 * w;
    p[0] += S.weight * .055 * w; p[2] -= (.008 + .012 * Math.abs(S.weight)) * w; const roll = -S.weight * .075 * w, tilt = (a: number, axis: 1 | 2 | 3, bones: (n: string) => boolean) => { const t = [Math.cos(a / 2), 0, 0, 0]; t[axis] = Math.sin(a / 2); names.forEach((n, b) => { if (bones(n)) before(t, q, b * 4); }); }, leg = /Thigh|Calf|Foot|Toe/;
    tilt(roll, 2, n => n === 'Pelvis'); tilt(-roll * .7, 2, n => n !== 'Pelvis' && !leg.test(n)); tilt(S.bow * w, 1, n => n !== 'Pelvis' && !leg.test(n) && n !== 'Head'); tilt(S.twist * w, 3, n => n !== 'Pelvis' && n !== 'Spine' && !leg.test(n) && n !== 'Head'); this.place(r);
    for (const k of [0, 1]) { const s = side(k), t = A[s + ' Thigh'], c = A[s + ' Calf'], f = A[s + ' Foot'], foot = [f, A[s + ' Toe0']], keep = q.slice(f * 4, f * 4 + 4), toe = q.slice(foot[1] * 4, foot[1] * 4 + 4); this.reach(r, t, c, f, [t, c, ...foot], [c, ...foot], feet[k], [(k ? -1 : 1) * .15, -1, 0], 1); q.set(keep, f * 4); q.set(toe, foot[1] * 4); if (k === free) { const a = e * S.foot[2] * w / 2; for (const b of foot) before([Math.cos(a), 0, 0, Math.sin(a)], q, b * 4); } }
    const X = p[0], arm = (k: number, to: number[], pole: number[], hand: number[]) => { const c = this.chain[k]; this.reach(r, c.arm, c.fore, c.hand[0], [c.arm, c.fore, ...c.hand], [c.fore, ...c.hand], [to[0] + X, to[1], to[2] * h], pole, w); this.aim(c.hand, c.hand[0], A[side(k) + ' Finger2'], hand, w); };
    for (const k of [0, 1]) { const o = k ? -1 : 1, kind = S.arms[k]; if (kind === 'pocket') arm(k, [o * .215, -.060, 1.045], [o * .45, .95, 0], [o * -.62, .22, -.75]); else if (kind === 'back') arm(k, [o * .07, .20, .985], [o * .8, .5, 0], [o * -.9, .1, -.35]); else if (kind === 'hold') arm(k, [o * .085, -.27, 1.17], [o * .6, .3, -.8], [o * -.5, -.75, .45]); else if (kind === 'cross') arm(k, k ? [.145, -.190, 1.225] : [-.135, -.160, 1.165], [o * .8, .25, -.7], k ? [.62, .78, .12] : [-.55, .83, -.05]); }
  }
  /** Fingers close to the side of the palm, radians per joint; the palm is where the thumb is. */
  private grip(r: Bones, k: number, bend: number[]) {
    const s = k ? 'R' : 'L', A = this.at, p = this.p, at = (b: string) => [0, 1, 2].map(j => p[A[s + ' ' + b] * 3 + j]), sub = (a: number[], b: number[]) => a.map((v, j) => v - b[j]), cross = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const hand = at('Hand'), one = at('Finger1'), four = at('Finger4'), side = sub(one, four), l = Math.hypot(...side) || 1, u = side.map(v => v / l), fore = sub(at('Finger2'), hand), palm = cross(fore, u), thumb = sub(at('Finger02'), hand), e = palm[0] * thumb[0] + palm[1] * thumb[1] + palm[2] * thumb[2] > 0 ? 1 : -1, to = cross(u, fore), way = (to[0] * palm[0] + to[1] * palm[1] + to[2] * palm[2]) * e > 0 ? 1 : -1;
    for (let f = 1; f < 5; f++) { let a = 0; ['', '1', '2'].forEach((j, n) => { a += bend[n] * (.9 + .07 * f); const h = a * way / 2, c = Math.sin(h); before([Math.cos(h), u[0] * c, u[1] * c, u[2] * c], this.q, A[`${s} Finger${f}${j}`] * 4); }); }
  }
  /** Pose of this moment (directions of the bones, 15 points of the body), from which a body begins to fall. */
  pose(m: Motion, look: Look, head: number): { q: M; at: number[] } { this.write(m, look, head, this.spare, 0); return { q: this.q.slice(), at: POINTS.flatMap(b => [0, 1, 2].map(k => this.p[this.at[b] * 3 + k])) }; }
  private spare = new Float32Array(SLOTS * 12);
  /** Bones of somebody who falls: the trunk turns with hips and shoulders, the limbs point to their joints. at = the 15 points in the space of the body. */
  private tumble(r: Bones, from: { q: M; at: number[] }, at: ArrayLike<number>) {
    const q = this.q, A = this.at, axes = (a: ArrayLike<number>) => { const v = (i: number, j: number) => [0, 1, 2].map(k => a[i * 3 + k] - a[j * 3 + k]), one = (x: number[]) => { const l = Math.hypot(...x) || 1; return x.map(c => c / l); }, up = one(v(1, 0)), w = v(6, 3).map((c, k) => c + v(12, 9)[k]), t = w[0] * up[0] + w[1] * up[1] + w[2] * up[2], right = one(w.map((c, k) => c - up[k] * t)); return [right, up, [right[1] * up[2] - right[2] * up[1], right[2] * up[0] - right[0] * up[2], right[0] * up[1] - right[1] * up[0]]]; };
    const a = axes(from.at), b = axes(at), R = [0, 1, 2].map(i => [0, 1, 2].map(j => a[0][j] * b[0][i] + a[1][j] * b[1][i] + a[2][j] * b[2][i])), tr = R[0][0] + R[1][1] + R[2][2]; let t: number[];
    if (tr > 0) { const s = Math.sqrt(tr + 1) * 2; t = [s / 4, (R[2][1] - R[1][2]) / s, (R[0][2] - R[2][0]) / s, (R[1][0] - R[0][1]) / s]; } else { const i = R[0][0] > R[1][1] && R[0][0] > R[2][2] ? 0 : R[1][1] > R[2][2] ? 1 : 2, j = (i + 1) % 3, k = (i + 2) % 3, s = Math.sqrt(1 + R[i][i] - R[j][j] - R[k][k]) * 2; t = [(R[k][j] - R[j][k]) / s, 0, 0, 0]; t[i + 1] = s / 4; t[j + 1] = (R[j][i] + R[i][j]) / s; t[k + 1] = (R[k][i] + R[i][k]) / s; }
    q.set(from.q); for (let i = 0; i < this.par.length; i++) before(t, q, i * 4); for (let k = 0; k < 3; k++) this.p[k] = at[k]; this.place(r);
    const to = (i: number, j: number) => [0, 1, 2].map(k => at[j * 3 + k] - at[i * 3 + k]), n = this.m.bones; this.aim([A.Neck, A.Head], A.Neck, A.Head, [0, 1, 2].map(k => at[6 + k] - this.p[A.Neck * 3 + k]), .8); this.place(r);
    for (const [k, s] of ['L', 'R'].entries()) { const c = this.chain[k], o = 3 + k * 3, l = 9 + k * 3, T = A[s + ' Thigh'], C = A[s + ' Calf'], F = A[s + ' Foot'], foot = n.flatMap((b, i) => b === s + ' Foot' || b.startsWith(s + ' Toe') ? [i] : []); this.aim([c.arm, c.fore, ...c.hand], c.arm, c.fore, to(o, o + 1), 1); this.place(r); this.aim([c.fore, ...c.hand], c.fore, c.hand[0], to(o + 1, o + 2), 1); this.place(r); this.aim([T, C, ...foot], T, C, to(l, l + 1), 1); this.place(r); this.aim([C, ...foot], C, F, to(l + 1, l + 2), 1); this.place(r); }
  }
  /** Matrices of a person, 12 numbers each (rows), written to out from `at` on. head = turn of the head, radians clockwise. */
  write(m: Motion, look: Look, head: number, out: Float32Array, at: number) {
    const body = this.bodies[look.body], q = this.q, p = this.p; if (m.fall) { this.tumble(body, m.fall.from, m.fall.at); head = 0; } else { this.mixed(m); p[2] *= body.high; this.stand(body, m); }
    if (!m.fall && m.act !== 'push') { this.place(body); const calm = Math.max(0, m.rest * 2 - 1); for (const k of [0, 1]) { const a = m.stance.arms[k], b = look.held === 'camera' && a === 'hold' ? [.35, .55, .45] : look.held && k ? (look.held === 'cup' ? [.30, .60, .45] : null) : a === 'cross' ? [.10, .22, .18] : a === 'back' ? [.4, .6, .4] : a === 'free' ? [.12, .22, .16] : null; /* a cup stays in the fingers and an empty hand is never spread, whatever he does */ const w = look.held === 'cup' && k ? 1 : a === 'free' || !look.held && m.act !== 'cheer' ? Math.max(calm, .8) : calm; const c = b ?? (calm < .5 && !look.held && m.act !== 'cheer' ? [.14, .26, .18] : null); if (c && w > 0) this.grip(body, k, c.map(v => v * w)); } }
    const yaw = (b: number, a: number) => before([Math.cos(a / 2), 0, 0, -Math.sin(a / 2)], q, b * 4); yaw(this.at.Neck, head * .45); yaw(this.at.Head, head);
    if (m.act === 'flinch' && !m.fall) {     // fright: he ducks and holds his hands before him
      const w = (1 - m.rest) * (m.seed < .45 ? .65 + .6 * m.seed : .3), t = .06 * w, r = [Math.cos(t), Math.sin(t), 0, 0]; for (let b = 1; b < this.par.length; b++) if (!/Thigh|Calf|Foot|Toe|Head/.test(this.m.bones[b])) before(r, q, b * 4); this.place(body);
      this.chain.forEach((c, k) => { const e = k ? -1 : 1, u = m.seed * (k ? 23 : 31) % 1, h = w * (.25 + .75 * u); this.aim([c.arm, c.fore, ...c.hand], c.arm, c.fore, [e * (.25 + .4 * u), -.55 + .5 * (m.seed * 13 % 1), -.7 + .4 * u], h); this.place(body); this.aim([c.fore, ...c.hand], c.fore, c.hand[0], [e * (-.35 + .5 * u), -.75, .2 + .7 * (m.seed * 19 % 1)], h); this.place(body); });
    }
    if (m.act === 'run' && !m.fall) {     // whoever runs for his life bends forwards
      const t = (.08 + .09 * (m.seed * 41 % 1)) * (1 - m.rest), r = [Math.cos(t), Math.sin(t), 0, 0]; for (let b = 1; b < this.par.length; b++) if (!/Thigh|Calf|Foot|Toe|Head/.test(this.m.bones[b])) before(r, q, b * 4);
    }
    if (m.act === 'kneel' && m.touch && !m.fall) {     // he bends over whoever lies there and lays his hands on him
      const w = m.touch.w * m.touch.w * (3 - 2 * m.touch.w), T = m.touch.at, p = this.p, r = [Math.cos(.04 * w), Math.sin(.04 * w), 0, 0]; this.place(body);
      const far = () => Math.max(...this.chain.map((c, k) => Math.hypot(p[c.arm * 3] - T[k][0], p[c.arm * 3 + 1] - T[k][1], p[c.arm * 3 + 2] - T[k][2]))); for (let n = 0; n < 12 && far() > .50; n++) { for (let b = 1; b < this.par.length; b++) if (!/Thigh|Calf|Foot|Toe/.test(this.m.bones[b])) before(r, q, b * 4); this.place(body); }
      this.chain.forEach((c, k) => { const e = k ? -1 : 1; this.reach(body, c.arm, c.fore, c.hand[0], [c.arm, c.fore, ...c.hand], [c.fore, ...c.hand], T[k], [e * .8, .35, .1], w); this.aim(c.hand, c.hand[0], this.at[(k ? 'R' : 'L') + ' Finger2'], [e * -.25, -.85, -.35], w * .8); this.place(body); });
    }
    if (m.act === 'shock' && !m.fall) {     // he has seen it: hands to the head, or one before the mouth
      const w = (1 - m.rest) ** 2, H = this.at.Head * 3, p = this.p, mouth = m.seed * 83 % 1 < .4; this.place(body); const x = p[H], y = p[H + 1], z = p[H + 2];
      this.chain.forEach((c, k) => { const e = k ? -1 : 1; if (mouth && k) return; this.reach(body, c.arm, c.fore, c.hand[0], [c.arm, c.fore, ...c.hand], [c.fore, ...c.hand], mouth ? [x + e * .055, y - .145, z - .035] : [x + e * .125, y - .035, z + .10], mouth ? [e * .5, -.3, -.9] : [e * 1, -.45, -.1], w); this.aim(c.hand, c.hand[0], this.at[(k ? 'R' : 'L') + ' Finger2'], mouth ? [e * -.55, .1, .75] : [e * -.55, .35, .75], w); this.place(body); });
    }
    if (m.act === 'push' && !m.fall) {     // the back leans forwards, the arms are on the car
      const r = [Math.cos(.17), Math.sin(.17), 0, 0]; for (let b = 1; b < this.par.length; b++) if (!/Thigh|Calf|Foot|Toe/.test(this.m.bones[b])) before(r, q, b * 4); this.place(body);
      this.chain.forEach((c, k) => { const e = k ? -1 : 1; this.aim([c.arm, c.fore, ...c.hand], c.arm, c.fore, [e * .25, -.8, -.45], 1); this.place(body); this.aim([c.fore, ...c.hand], c.fore, c.hand[0], [e * -.1, -1, .05], 1); this.place(body); });
    }
    if (brolly(look.held) && !m.fall) {      // the hand with the umbrella before the shoulder
      const c = this.chain[1], u = m.seed * 17 % 1; this.place(body); this.aim([c.arm, c.fore, ...c.hand], c.arm, c.fore, [-.22, -.30 - .15 * u, -.85], 1); this.place(body); this.aim([c.fore, ...c.hand], c.fore, c.hand[0], [.34, -.62, .55 + .3 * u], 1); this.place(body); this.grip(body, 1, [.45, .75, .6]);
    }
    this.place(body); { const S = this.at.Spine2 * 3, N = this.at.Neck * 3, H = this.at.Head * 3; for (let k = 0; k < 3; k++) { const a = (p[N + k] - p[S + k]) * -.05, b = (p[H + k] - p[N + k]) * -.17; p[N + k] += a; p[H + k] += a + b; } }      // the head sits between the shoulders, a thick jacket hides the neck
    const mat = (qi: number, back: M, bi: number, rx: number, ry: number, rz: number, px: number, py: number, pz: number, o: number) => {
      // R = q · back; the place of the bone at rest goes to p
      const a = q[qi], b = q[qi + 1], c = q[qi + 2], d = q[qi + 3], e = back[bi], f = back[bi + 1], g = back[bi + 2], h = back[bi + 3], w = a * e - b * f - c * g - d * h, x = a * f + b * e + c * h - d * g, y = a * g - b * h + c * e + d * f, z = a * h + b * g - c * f + d * e;
      const m00 = 1 - 2 * (y * y + z * z), m01 = 2 * (x * y - w * z), m02 = 2 * (x * z + w * y), m10 = 2 * (x * y + w * z), m11 = 1 - 2 * (x * x + z * z), m12 = 2 * (y * z - w * x), m20 = 2 * (x * z - w * y), m21 = 2 * (y * z + w * x), m22 = 1 - 2 * (x * x + y * y);
      out[o] = m00; out[o + 1] = m01; out[o + 2] = m02; out[o + 3] = px - m00 * rx - m01 * ry - m02 * rz; out[o + 4] = m10; out[o + 5] = m11; out[o + 6] = m12; out[o + 7] = py - m10 * rx - m11 * ry - m12 * rz; out[o + 8] = m20; out[o + 9] = m21; out[o + 10] = m22; out[o + 11] = pz - m20 * rx - m21 * ry - m22 * rz;
    };
    const N = this.par.length; for (let b = 0; b < N; b++) mat(b * 4, body.back, b * 4, body.p[b * 3], body.p[b * 3 + 1], body.p[b * 3 + 2], p[b * 3], p[b * 3 + 1], p[b * 3 + 2], at + b * 12);
    const other = (r: Bones, b: number, slot: number) => mat(b * 4, r.back, b * 4, r.p[b * 3], r.p[b * 3 + 1], r.p[b * 3 + 2], p[b * 3], p[b * 3 + 1], p[b * 3 + 2], at + slot * 12); const H = this.heads[look.head]; for (let k = 0; k < UP.length; k++) other(H, this.up[k], HEAD_SLOT + k); if (look.hat >= 0) other(this.hats[look.hat], this.at.Head, HAT_SLOT);
    if (m.fall) out.fill(0, at + HELD_SLOT * 12, at + HELD_SLOT * 12 + 12); else if (brolly(look.held)) {      // its top is above the head; the stick goes through the hand
      const g = this.at['R Finger1'] * 3, t = this.at['R Finger0'] * 3, h = this.at.Head * 3, x = (p[g] + p[t]) / 2, y = (p[g + 1] + p[t + 1]) / 2, z = (p[g + 2] + p[t + 2]) / 2, a = p[h] * .75 - x, b = p[h + 1] - .05 - y, c = Math.max(.55, p[h + 2] + .46 - z), l = Math.hypot(a, b, c), n = Math.hypot(b, a) || 1, w = Math.acos(c / l) / 2, keep = q.slice(0, 4); q.set([Math.cos(w), -b / n * Math.sin(w), a / n * Math.sin(w), 0], 0); this.unit.set([1, 0, 0, 0]); mat(0, this.unit, 0, 0, 0, .92 - l, x, y, z, at + HELD_SLOT * 12); q.set(keep, 0);
    } else if (look.held === 'camera') {      // between both hands, turned to where the face looks; hanging from the right hand when they are apart
      const l = this.at['L Finger1'] * 3, g = this.at['R Finger1'] * 3, gap = Math.hypot(p[l] - p[g], p[l + 1] - p[g + 1], p[l + 2] - p[g + 2]), high = Math.min(1, Math.max(0, ((p[l + 2] + p[g + 2]) / 2 - 1.25) / .25)), t = .55 * (1 - high) / 2, a = -head * high / 2, w = Math.min(1, Math.max(0, (gap - .26) / .15)), c = [Math.cos(a) * Math.cos(t), Math.cos(a) * Math.sin(t), Math.sin(a) * Math.sin(t), Math.sin(a) * Math.cos(t)], keep = q.slice(0, 4); q.set(c, 0); const one = [1, 0, 0, 0]; this.unit.set(one);
      mat(0, this.unit, 0, 0, 0, 0, (p[l] + p[g]) / 2 * (1 - w) + p[g] * w, (p[l + 1] + p[g + 1]) / 2 * (1 - w) + p[g + 1] * w - .012, (p[l + 2] + p[g + 2]) / 2 * (1 - w) + (p[g + 2] - .05) * w + .012, at + HELD_SLOT * 12); q.set(keep, 0);
    } else if (look.held && !brolly(look.held)) { const h = this.held[look.held], i = h.bone, w = new Float32Array(3); turn(q, i * 4, h.p[0], h.p[1], h.p[2], w, 0); mat(i * 4, h.q, 0, 0, 0, 0, p[i * 3] + w[0], p[i * 3 + 1] + w[1], p[i * 3 + 2] + w[2], at + HELD_SLOT * 12); }
  }
  /** Place of a bone after write(), for tests. */
  bone(name: string) { const i = this.at[name] * 3; return [this.p[i], this.p[i + 1], this.p[i + 2]]; }
}

// ---------------------------------------------------------------- what they hold
/** Small things without a picture: x y z, normal, colour 0xRRGGBB. Camera of the time with a silver top, plastic cup, clipboard with the time cards. */
export function heldShape(t: Exclude<Held, null>): { v: number[][]; i: number[] } {
  const v: number[][] = [], i: number[] = [], i_ = (a: number[]) => { i.push(...a); }, box = (c: number[], h: number[], col: number) => { for (let k = 0; k < 3; k++) for (const e of [-1, 1]) { const u = (k + 1) % 3, w = (k + 2) % 3, f = v.length, n = [0, 0, 0]; n[k] = e; for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const p = [...c]; p[k] += e * h[k]; p[u] += a * h[u]; p[w] += b * h[w]; v.push([...p, ...n, col]); } i.push(...(e > 0 ? [f, f + 1, f + 2, f, f + 2, f + 3] : [f, f + 2, f + 1, f, f + 3, f + 2])); } };
  /** rings along an axis: along, radius, colour */
  const round = (axis: 1 | 2, rings: [number, number, number][], n = 16) => { for (let k = 0; k + 1 < rings.length; k++) { const [h0, r0, col] = rings[k], [h1, r1] = rings[k + 1], f = v.length, s = Math.hypot(h1 - h0, r1 - r0) || 1, side = (h1 - h0) / s, along = (r0 - r1) / s; for (let j = 0; j <= n; j++) { const a = j / n * 2 * Math.PI, c = Math.cos(a), d = Math.sin(a); for (const [h, r] of [[h0, r0], [h1, r1]]) v.push(axis === 2 ? [c * r, d * r, h, c * side, d * side, along, col] : [c * r, h, -d * r, c * side, along, -d * side, col]); } for (let j = 0; j < n; j++) { const a = f + j * 2; i.push(a, a + 2, a + 3, a, a + 3, a + 1); } } };
  if (brolly(t)) {      // eight panels between ribs, hollow, the rim curved inwards; top of the canopy at .92
    const R = t === 'golf' ? .56 : .47, deep = t === 'golf' ? .20 : .17, S = 6, P = 5, cloth = (k: number) => t === 'golf' ? (k % 2 ? 0xc9c5ba : 0x7d1f24) : t === 'green' ? (k % 2 ? 0x24382c : 0x213328) : k % 2 ? 0x17181b : 0x141518;
    const at = (k: number, i: number, j: number) => { const g = i / P, u = j / S, a = (k + u) / 4 * Math.PI, sag = Math.sin(u * Math.PI), rr = R * Math.sin(g * 1.35) / Math.sin(1.35) * (1 - .075 * sag * g); return [Math.cos(a) * rr, Math.sin(a) * rr, .92 - deep * (1 - Math.cos(g * 1.35)) / (1 - Math.cos(1.35)) - .012 * sag * Math.sin(g * Math.PI) + .018 * sag * g ** 3]; };
    for (let k = 0; k < 8; k++) for (const e of [1, -1]) { const f = v.length; for (let i = 0; i <= P; i++) for (let j = 0; j <= S; j++) { const p = at(k, i, j), a = at(k, Math.min(P, i + .1), j), b = at(k, Math.max(i, .2), j + .1), c = at(k, Math.max(i, .2), j - .1), d = at(k, Math.max(.05, i - .1), j), x = [a[0] - d[0], a[1] - d[1], a[2] - d[2]], y = [b[0] - c[0], b[1] - c[1], b[2] - c[2]], n = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]], l = Math.hypot(...n) || 1; v.push([p[0], p[1], p[2] - (e < 0 ? .002 : 0), n[0] / l * e, n[1] / l * e, n[2] / l * e, cloth(k)]); }
      for (let i = 0; i < P; i++) for (let j = 0; j < S; j++) { const a = f + i * (S + 1) + j, b = a + S + 1; i_(e > 0 ? [a, b, b + 1, a, b + 1, a + 1] : [a, b + 1, b, a, a + 1, b + 1]); } }
    round(2, [[-.16, 0, 0x2a1a12], [-.16, .013, 0x2a1a12], [-.05, .012, 0x2a1a12], [.0, .0055, 0x8d9094], [.92, .0055, 0x8d9094], [.955, .003, 0x8d9094], [.955, 0, 0x8d9094]], 8);
  } else if (t === 'camera') { box([0, 0, 0], [.068, .017, .030], 0x17181a); box([0, 0, .037], [.066, .016, .0075], 0xa9abad); box([0, -.004, .052], [.020, .019, .011], 0xa0a2a5); box([-.045, 0, .048], [.009, .009, .004], 0x8f9194); box([0, .021, .048], [.013, .006, .008], 0x0c0c0d); box([.022, -.001, .047], [.005, .005, .003], 0x1b1c1e); box([0, -.0172, .002], [.062, .0012, .024], 0x232325); for (let k = 0; k < 14; k++) { const a = k / 13 * Math.PI; box([Math.cos(a) * .072, .012 + .01 * Math.sin(a), .030 - Math.sin(a) * .17], [.0065, .0016, .0215], 0x1a1614); } box([.046, 0, .048], [.011, .011, .004], 0x8f9194); round(1, [[-.075, 0, 0x0b1016], [-.075, .021, 0x101112], [-.078, .024, 0x101112], [-.078, .027, 0x1c1d1f], [-.050, .027, 0x101112], [-.050, .025, 0x1c1d1f], [-.016, .025, 0]]); }
  else if (t === 'cup') round(2, [[-.040, 0, 0x8f8a7c], [-.040, .026, 0xb4ae9e], [.018, .0308, 0xb4ae9e], [.024, .0314, 0xb4ae9e], [.034, .0338, 0xc4beae], [.037, .0352, 0xc4beae], [.039, .0345, 0xc4beae], [.037, .032, 0x8f8a7c], [.026, .030, 0x2a1a10], [.026, 0, 0]]);
  else { box([0, 0, 0], [.115, .155, .003], 0x6b4a2c); box([0, .005, .004], [.103, .140, .001], 0xe9e6da); box([0, -.143, .008], [.035, .010, .005], 0x9a9ca0); for (let k = 0; k < 9; k++) box([k % 3 ? 0 : -.02, -.10 + k * .024, .0052], [k % 3 ? .085 : .065, .0014, .0002], 0x55575c); const c = Math.cos(.75), d = Math.sin(.75); for (const q of v) { const [, y, z, , ny, nz] = q; q[1] = y * c + z * d + .02; q[2] = -y * d + z * c + .05; q[4] = ny * c + nz * d; q[5] = -ny * d + nz * c; } }
  return { v, i };
}
