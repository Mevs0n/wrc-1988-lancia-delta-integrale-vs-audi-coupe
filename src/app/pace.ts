/**
 * How fine the picture is, and when one is drawn.
 *
 * The player decides how fine it is, nobody else: the game starts with Ultra, and only Settings → Graphics changes that. Nothing here measures the computer, and no slow picture ever takes anything away.
 * (Up to build fifteen the game judged the computer by itself. It took Ultra only at 100 pictures a second, and one measurement on a graphics card that was still asleep was enough for a coarse picture.)
 */
import type { Quality } from '../types';

export interface Preset {
  /** size of the world picture in front of the anti-aliasing / size of the output */
  scale: number;
  /** how much there is to draw, 1 = everything, 0 = the simplest shapes (Scene.detail) */
  detail: number;
  /** > 1: plants change to coarser shapes earlier */
  lod: number;
  /** picture in the wet road: size / size of the world picture, plants in it like `lod`; steps through the beams of the sun; shape of the car that throws its shadow, 0 = the finest */
  mirror: number; mirrorLod: number; beams: number; shadowLod: number;
}
export const PRESETS: Record<Quality, Preset> = {
  low: { scale: .7, detail: 0, lod: 1.8, mirror: .35, mirrorLod: 2.2, beams: 7, shadowLod: 1 },
  medium: { scale: .85, detail: .5, lod: 1.3, mirror: .42, mirrorLod: 1.8, beams: 9, shadowLod: 1 },
  high: { scale: 1, detail: 1, lod: 1, mirror: .5, mirrorLod: 1.5, beams: 12, shadowLod: 1 },
  ultra: { scale: 1, detail: 1, lod: .75, mirror: .7, mirrorLod: 1, beams: 18, shadowLod: 0 },
};

/** Below this time between two refreshes there is no display that waits (tests without a window). */
const NO_DISPLAY = 3.2;
/** One picture that took longer than this is a jolt and says nothing about the graphics card; the third in a row does. */
const JOLT = 250;
const clamp = (x: number, a: number, b: number) => x < a ? a : x > b ? b : x;

export class Pace {
  /** milliseconds between two refreshes of the display */
  period = 1000 / 60;
  /** of the preset, or of the address of a test */
  scale = 1; detail = 1;
  /** set for tests: these instead of the preset */
  fixed: number | null = null; keep: number | null = null;
  /** set for tests: refreshes per second of a display that does not exist */
  hz: number | null = null;
  /** milliseconds between two pictures, mean of the last second or two */
  mean = 0;
  private last = 0; private gaps = new Float64Array(90); private gapAt = 0; private gapN = 0; private sorted = new Float64Array(90); private debt = 0; private due = 0; private jolts = 0;

  /** The only way to another picture: a preset that the player has chosen. */
  use(p: Preset) { this.scale = this.fixed ?? p.scale; this.detail = this.keep ?? p.detail; this.fresh(); }
  /** After a pause, a change of the window, a jump: the last times say nothing. */
  fresh() { this.last = 0; this.debt = 0; this.mean = 0; this.jolts = 0; }

  /** false: the browser runs as fast as it can */
  get live() { return this.period >= NO_DISPLAY; }
  /** Fewer than 45 pictures a second. */
  get struggling() { return this.mean > 22.3; }

  /** Call it at every refresh with its time. True: draw a picture now. flying = pictures that the graphics card has not finished yet: when it is behind, no more are sent. A queue of old pictures would answer late to the wheel, and when it is full the browser stands still for half a second. */
  refresh(now: number, flying = 0): boolean {
    const full = flying > (this.period < 12 ? 2 : 1);
    if (this.hz) { this.period = 1000 / this.hz; if (now < this.due - .5 || full) return false; this.due = Math.max(this.due + this.period, now - this.period); return true; }
    if (this.last > 0) { const gap = now - this.last; if (gap > .3 && gap < 60) { this.gaps[this.gapAt] = gap; this.gapAt = (this.gapAt + 1) % this.gaps.length; this.gapN = Math.min(this.gapN + 1, this.gaps.length); if (this.gapN >= 30 && this.gapAt % 30 === 0) this.measure(); } }
    this.last = now; return !full;
  }
  /** The time between two refreshes is what the shorter ones of the gaps have in common: late pictures only make them longer. */
  private measure() {
    const n = this.gapN, a = this.sorted.subarray(0, n); a.set(this.gaps.subarray(0, n)); a.sort(); const p = a[Math.floor(n * .25)]; if (Math.abs(p - this.period) >= this.period * .02) this.period = p;
  }

  /** Real time since the last picture → time of the game: whole numbers of refreshes where the clock of the browser trembles. What is cut off is given back slowly, so both clocks stay together. */
  smooth(ms: number): number {
    const p = this.period, k = Math.round(ms / p); if (!this.live || k < 1 || Math.abs(ms - k * p) > .2 * p) { this.debt = 0; return ms; } const back = clamp(this.debt * .05, -.2, .2), out = k * p + back; this.debt += ms - out; return out;
  }

  /** After every picture: real time since the last one. It only counts, for the hint about the wrong graphics card. */
  step(ms: number) { if (ms > JOLT) { if (++this.jolts < 3) return; } else this.jolts = 0; this.mean = this.mean ? this.mean + (Math.min(ms, 1000) - this.mean) * Math.min(1, ms / 1500) : ms; }
}
