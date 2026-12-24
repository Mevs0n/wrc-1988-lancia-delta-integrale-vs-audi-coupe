/** The start: five lamps, one goes out with every second, and the figure below them. */
import { Flag, Txt, h } from './dom';

const LAMPS = 5;
export class StartClock {
  readonly el = h('div', 'clock'); private lamps: Flag[] = []; private n = new Txt(); private show: Flag; private go: Flag; private last = NaN;
  constructor() {
    const row = h('div', 'lamps'), figure = h('b'); for (let i = 0; i < LAMPS; i++) { const e = h('i'); this.lamps.push(new Flag(e, 'on')); row.append(e); }
    figure.append(this.n.node); this.el.append(row, figure); this.show = new Flag(this.el, 'on'); this.go = new Flag(this.el, 'away');
  }
  /** seconds left (whole or with fraction), 0 = go; null = hidden */
  set(left: number | null) {
    this.show.set(left !== null); if (left === null) return;
    const n = Math.max(0, Math.ceil(left - 1e-3)); if (n !== this.last) { this.last = n; this.lamps.forEach((l, i) => l.set(i < n)); this.n.set(n ? String(n) : 'GO'); this.go.set(!n); }
  }
}
