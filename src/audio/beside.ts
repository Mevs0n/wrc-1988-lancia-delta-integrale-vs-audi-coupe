/** What one hears of the people beside the road: the whistles of the marshals, who announce the car, and the helicopter that follows it. Plain nodes of the browser next to the synthesiser of the car; both are drawn from nothing, there are no recordings. */
import { SR } from './dsp.ts';

type P3 = readonly [number, number, number];
/** What the picture knows: places in the world. The helicopter is null when none flies. */
export interface Noises { whistles: readonly P3[]; helicopter: P3 | null }
/** A marshal blows when the car is so near, metres, and again only after so many seconds. */
const HEARS = 130, AGAIN = 25;
/** Loudness of a whistle at 10 m and of the helicopter at 40 m; blades per second (four of them, 480 turns a minute). */
const WHISTLE = .16, ROTOR = .34, BLADES = 32;

/** Loudness by distance r: like 1/r beyond `near`, and gone at `far`. */
export const fade = (r: number, near: number, far: number) => near / Math.max(near, r) * Math.max(0, 1 - r / far);
/** Which marshals blow now: the car comes towards them and has got near. `last` holds the time of everybody's last whistle and is changed. */
export function blowing(whistles: readonly P3[], car: { x: number; y: number; vx: number; vy: number }, t: number, last: number[]): number[] {
  const out: number[] = []; whistles.forEach((w, k) => { const x = w[0] - car.x, y = w[1] - car.y, r = Math.hypot(x, y); if (r < HEARS && r > 15 && x * car.vx + y * car.vy > 5 * r && !(t - (last[k] ?? -1e9) < AGAIN)) { last[k] = t; out.push(k); } }); return out;
}

export class Beside {
  private c: BaseAudioContext; private all: GainNode; private rotor: GainNode; private side: StereoPannerNode; private dull: BiquadFilterNode; private last: number[] = []; private t = 0;
  constructor(c: BaseAudioContext, out: AudioNode = c.destination) {
    this.c = c; const all = this.all = c.createGain(); all.gain.value = 0; this.dull = c.createBiquadFilter(); this.dull.type = 'lowpass'; this.dull.frequency.value = 9000; all.connect(this.dull); this.dull.connect(out);
    // helicopter: noise of the blades in beats, and the whine of the turbine
    const n = SR * 2, b = c.createBuffer(1, n, SR), d = b.getChannelData(0); let s = 7, low = 0; for (let k = 0; k < n; k++) { s = Math.imul(s, 1103515245) + 12345 | 0; low += ((s >> 16) / 32768 - low) * .09; const u = k * BLADES / SR % 1; d[k] = low * (.35 + 2.6 * Math.exp(-u * 7)) + .25 * Math.sin(u * 2 * Math.PI) * Math.exp(-u * 3); }
    const src = c.createBufferSource(); src.buffer = b; src.loop = true; this.rotor = c.createGain(); this.rotor.gain.value = 0; this.side = c.createStereoPanner(); src.connect(this.rotor); this.rotor.connect(this.side); this.side.connect(all); src.start();
    const o = c.createOscillator(), g = c.createGain(); o.type = 'triangle'; o.frequency.value = 2150; g.gain.value = .012; o.connect(g); g.connect(this.rotor); o.start();
  }
  /** Once per picture. ear = camera to world, column-major; volume 0 … 1; inside = through the bodywork and the helmet. */
  update(q: Noises | null, car: { x: number; y: number; vx: number; vy: number }, ear: ArrayLike<number> | null | undefined, inside: boolean, volume: number, dt: number) {
    const now = this.c.currentTime, soft = (p: AudioParam, v: number) => p.setTargetAtTime(v, now, .06); soft(this.all.gain, q && ear ? volume : 0); if (!q || !ear) return; this.t += dt; soft(this.dull.frequency, inside ? 1900 : 9000);
    const at = (p: P3) => { const x = p[0] - ear[12], y = p[1] - ear[13], z = p[2] - ear[14], r = Math.hypot(x, y, z) || 1; return { r, pan: Math.max(-.85, Math.min(.85, (x * ear[0] + y * ear[1] + z * ear[2]) / r)) }; };
    const h = q.helicopter && at(q.helicopter); soft(this.rotor.gain, h ? ROTOR * fade(h.r, 40, 420) : 0); if (h) soft(this.side.pan, h.pan);
    for (const k of blowing(q.whistles, car, this.t, this.last)) { const p = at(q.whistles[k]); this.blow(now + .05 + k % 3 * .12, WHISTLE * fade(p.r, 10, 260), p.pan); }
  }
  /** Nobody has blown yet: another stage, or once more. */
  reset() { this.last = []; }
  /** Two blows of a whistle with a pea: a high tone that trembles. */
  private blow(t: number, loud: number, pan: number) {
    const c = this.c, o = c.createOscillator(), shake = c.createOscillator(), deep = c.createGain(), g = c.createGain(), side = c.createStereoPanner(); o.type = 'sine'; o.frequency.value = 2950; shake.type = 'triangle'; shake.frequency.value = 38; deep.gain.value = 190; shake.connect(deep); deep.connect(o.frequency); side.pan.value = pan; o.connect(g); g.connect(side); side.connect(this.all);
    const v = g.gain; v.setValueAtTime(0, t); for (const [a, b] of [[0, .28], [.40, 1.05]]) { v.setTargetAtTime(loud, t + a, .012); v.setTargetAtTime(0, t + b, .03); } o.start(t); shake.start(t); o.stop(t + 1.4); shake.stop(t + 1.4); o.onended = () => side.disconnect();
  }
}
