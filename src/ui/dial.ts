/**
 * The instruments of the cars of the eighties, drawn into the canvas that the renderer puts on the glass behind the steering wheel (`screen` of car/period/wheel.pack): a rev counter with a needle, on its left boost
 * (oil pressure in a car without a turbo), on its right the temperature of the water. White paint on black that the daylight and two small bulbs make visible: much darker than the display of the VARG.
 * A car with an inside of its own (insideOf in src/render/car.ts) has a panel of seven instead, on its dashboard: DIALS in pipeline/cars80/inside_shape.py says where they lie in this canvas.
 */
import { CAR } from '../physics/params';
import type { CarState, HudState } from '../types';

const W = 1024, H = 518, PAINT = '#a9a79d', DIM = '#6d6b65', RED = '#a3271a', NEEDLE = '#c8561c';
interface Dial { x: number; y: number; r: number; from: number; to: number; major: number; minor: number; label: (v: number) => string; name: string; unit: string; red?: [number, number] }
/** The needle turns from half past seven over the top to half past four. */
const angle = (d: Dial, v: number) => (135 + 270 * Math.min(1.02, Math.max(-.015, (v - d.from) / (d.to - d.from)))) * Math.PI / 180;
type Ctx = CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;

export class Dials {
  readonly canvas: HTMLCanvasElement | OffscreenCanvas; private ctx: Ctx; private face: HTMLCanvasElement | OffscreenCanvas; private dials: Dial[];
  private lastDraw = -1; private lastT = -1; private shown = ''; /** needles: revs, the small one on the left, water */ private at = [900, 0, 74, 0, 0, 0, 0]; /** angles at the last drawing */ private drawn: number[] = []; private water = 82; private oil = 88; private fuel = .78;

  constructor(inside?: string) {
    const make = () => typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(W, H) : Object.assign(document.createElement('canvas'), { width: W, height: H }); this.canvas = make(); this.face = make(); this.ctx = this.canvas.getContext('2d', { alpha: false }) as Ctx;
    const plain = (v: number) => String(v); this.dials = [
      { x: 259, y: 259, r: 250, from: 0, to: 10, major: 1, minor: .25, label: plain, name: 'RPM', unit: 'x 1000', red: [CAR.limiter / 1000 - .3, 10] },
      CAR.turbo ? { x: 645, y: 259, r: 120, from: 0, to: 2, major: .5, minor: .1, label: v => v.toFixed(v % 1 ? 1 : 0), name: 'TURBO', unit: 'bar' } : { x: 645, y: 259, r: 120, from: 0, to: 8, major: 2, minor: .5, label: plain, name: 'OIL', unit: 'bar', red: [0, 1] },
      { x: 898, y: 259, r: 120, from: 40, to: 130, major: 30, minor: 10, label: plain, name: 'WATER', unit: '°C', red: [110, 130] },
    ];
    const words = ({ delta: ['GIRI', 'OLIO', 'ACQUA', 'BENZ'], coupe: ['U/MIN', 'ÖL', 'WASSER', 'TANK'] } as Record<string, string[]>)[inside ?? ''] ?? ['RPM', 'OIL', 'WATER', 'FUEL'];
    if (inside) this.dials = [
      { x: 190, y: 190, r: 178, from: 0, to: 10, major: 1, minor: .2, label: plain, name: words[0], unit: 'x 1000', red: [CAR.limiter / 1000 - .3, 10] },
      CAR.turbo ? { x: 515, y: 128, r: 116, from: 0, to: 2.5, major: .5, minor: .1, label: v => v.toFixed(v % 1 ? 1 : 0), name: 'TURBO', unit: 'bar' } : { x: 515, y: 128, r: 116, from: 0, to: 220, major: 40, minor: 10, label: plain, name: 'km/h', unit: '' },
      { x: 770, y: 128, r: 116, from: 0, to: 10, major: 2, minor: .5, label: plain, name: words[1], unit: 'bar', red: [0, 1.5] },
      { x: 450, y: 440, r: 70, from: 50, to: 150, major: 50, minor: 10, label: plain, name: words[1], unit: '°C', red: [130, 150] },
      { x: 605, y: 440, r: 70, from: 40, to: 130, major: 30, minor: 10, label: plain, name: words[2], unit: '°C', red: [110, 130] },
      { x: 760, y: 440, r: 70, from: 8, to: 16, major: 4, minor: 1, label: plain, name: 'VOLT', unit: '' },
      { x: 915, y: 440, r: 70, from: 0, to: 1, major: .5, minor: .25, label: v => ['0', '½', '1'][Math.round(v * 2)], name: words[3], unit: '', red: [0, .12] },
    ];
    this.faces(this.face.getContext('2d', { alpha: false }) as Ctx); this.paint();
  }

  /** Call it every frame. Returns true when the picture changed and has to be uploaded again (at most 40 times a second). */
  draw(car: CarState, _hud: HudState): boolean {
    const now = performance.now(); if (now - this.lastDraw < 1000 / 40) return false; const dt = car.t - this.lastT, run = dt > 0 && dt < 1, work = .55 * Math.min(1, car.rpm / 6800) + .45 * car.throttle; this.lastDraw = now; this.lastT = car.t;
    if (run) { this.water += (81 + 11 * work - this.water) * dt / 14; this.oil += (86 + 26 * work - this.oil) * dt / 40; this.fuel = Math.max(.1, this.fuel - (.00004 + .0004 * work) * dt); }
    // a needle has weight: it comes after the engine by a few hundredths of a second
    const press = 1.6 + 4.2 * Math.min(1, car.rpm / 5500), goal = this.dials.length > 3 ? [car.rpm, CAR.turbo ? 1.5 * car.boost : car.speed * 3.6, press, this.oil, this.water, 12.4 + 1.5 * Math.min(1, car.rpm / 2500), this.fuel] : [car.rpm, CAR.turbo ? 1.5 * car.boost : press, this.water], lag = [.035, .06, this.dials.length > 3 ? .15 : .5, .5, .5, .3, 2]; for (let k = 0; k < goal.length; k++) this.at[k] = run ? this.at[k] + (goal[k] - this.at[k]) * (1 - Math.exp(-dt / lag[k])) : goal[k];
    const key = `${Math.round(this.at[0] / 12)} ${Math.round(this.at[1] * 80)} ${Math.round(this.at[2] * 4)} ${Math.round(this.at[3])} ${Math.round(this.at[4])} ${Math.round(this.at[5] * 10)}`; if (key === this.shown) return false; this.shown = key; this.paint(); return true;
  }

  private faces(c: Ctx) {
    c.fillStyle = '#000'; c.fillRect(0, 0, W, H); c.textAlign = 'center'; c.textBaseline = 'middle';
    for (const d of this.dials) {
      const big = d.r > 150, steps = Math.round((d.to - d.from) / d.minor); c.fillStyle = '#060607'; c.beginPath(); c.arc(d.x, d.y, d.r * 1.06, 0, 7); c.fill();
      if (d.red) { c.strokeStyle = RED; c.lineWidth = d.r * .07; c.beginPath(); c.arc(d.x, d.y, d.r * .925, angle(d, d.red[0]), angle(d, d.red[1])); c.stroke(); }
      for (let k = 0; k <= steps; k++) {
        const v = d.from + k * d.minor, a = angle(d, v), main = Math.abs(v / d.major - d.from / d.major - Math.round((v - d.from) / d.major)) < 1e-6, x = Math.cos(a), y = Math.sin(a), r0 = d.r * (main ? .80 : .89); c.strokeStyle = PAINT; c.lineWidth = d.r * (main ? .034 : .014);
        c.beginPath(); c.moveTo(d.x + x * r0, d.y + y * r0); c.lineTo(d.x + x * d.r * .965, d.y + y * d.r * .965); c.stroke();
        if (main) { c.fillStyle = PAINT; c.font = `700 ${d.r * (big ? .20 : .23)}px Arial, Helvetica, sans-serif`; c.fillText(d.label(Math.round(v * 100) / 100), d.x + x * d.r * .62, d.y + y * d.r * .62); }
      }
      c.fillStyle = DIM; c.font = `700 ${d.r * (big ? .10 : .15)}px Arial, Helvetica, sans-serif`; c.fillText(d.name, d.x, d.y + d.r * (big ? .42 : .52)); c.fillText(d.unit, d.x, d.y + d.r * (big ? .56 : .74));
    }
  }

  /** A needle that has turned since the last drawing is drawn as the wedge it swept, as on film. A sharp one at every new place left gaps, and the smoothing of the cabin over time showed two thin needles instead of one. */
  private paint() {
    const c = this.ctx; c.drawImage(this.face as CanvasImageSource, 0, 0); const v = [this.at[0] / 1000, ...this.at.slice(1)];
    this.dials.forEach((d, k) => {
      const a = angle(d, v[k]), from = this.drawn[k] ?? a, swept = Math.abs(a - from) < .6 ? a - from : 0, tip = d.r * .86, w = d.r * .026; this.drawn[k] = a;
      const needle = (q: number, more: number) => { const x = Math.cos(q), y = Math.sin(q), e = w * .35 + Math.sin(more) * tip, b = w * 1.6; c.beginPath(); c.moveTo(d.x - x * d.r * .2 - y * b, d.y - y * d.r * .2 + x * b); c.lineTo(d.x + x * tip - y * e, d.y + y * tip + x * e); c.lineTo(d.x + x * tip + y * e, d.y + y * tip - x * e); c.lineTo(d.x - x * d.r * .2 + y * b, d.y - y * d.r * .2 - x * b); c.fill(); };
      // the wedge gets paler the wider it is; the needle itself stays visible at its new place
      const wide = Math.abs(swept) * tip / (w * 2); c.fillStyle = NEEDLE; if (wide > .15) { c.globalAlpha = Math.min(.85, 1.1 / (1 + wide)); needle(a - swept / 2, Math.abs(swept) / 2); c.globalAlpha = 1 / (1 + .35 * wide); } needle(a, 0); c.globalAlpha = 1;
      c.fillStyle = '#17171a'; c.beginPath(); c.arc(d.x, d.y, d.r * .095, 0, 7); c.fill();
    });
  }
}
