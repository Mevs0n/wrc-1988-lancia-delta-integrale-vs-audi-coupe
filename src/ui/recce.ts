/**
 * The card of the loading screen with the small game: a page of the road book on which a car slides through the forest as long as the big game is not there yet.
 *
 * It must cost nothing: nothing is drawn before the first key, after the end of a run, or after rest(). It takes left and right only, so that no key that starts
 * something in the menu is ever held down when the loading ends.
 */
import { Flag, Txt, h } from './dom';
import { Run, type News, type Thing } from './recce_run';
import { Noise } from './recce_sound';
import { hint } from './widgets';

const KEY = 'rally1988.sideways', SIDE: Record<string, number> = { ArrowLeft: -1, KeyA: -1, ArrowRight: 1, KeyD: 1 };
const INK = '#0d1033', PAGE = '#efe6d0', SIGN = '#ff6a1f', GRASS = '#c9d3ae', PINE = '#5f7d5a', WOOD = '#8a5a34', COATS = ['#c22a12', '#1c25a8', '#e0a800', '#0b7a4b', '#7a3b8f'];
/** metres from the lower to the upper edge, share of it below the car */
const SEEN = 52, BELOW = .2;
/** a hand that is still steering must not start the next run (ms) */
const AGAIN = 350;
/** how long a word (s) */
const WORD = .9;

const best = () => { try { return Math.max(0, Math.floor(Number(localStorage.getItem(KEY))) || 0); } catch { return 0; } };
const keep = (n: number) => { try { localStorage.setItem(KEY, String(n)); } catch { /* private window: it is only a game */ } };
const figures = (n: number) => String(n).replace(/\B(?=(\d{3})+$)/g, '\u2009');

export class Recce {
  readonly el: HTMLElement; readonly noise = new Noise();
  private canvas = h('canvas'); private c = this.canvas.getContext('2d'); private figure = new Txt(); private told = new Txt(); private record = new Txt(); private over: Flag;
  private run = new Run(Date.now()); private going = false; private resting = false; private ended = -1e9; private top = best(); private beaten = false; private last = 0; private marks: number[] = []; private dust: number[] = []; private words: (News & { t: number })[] = []; private shake = 0; private calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** held keys, the last one pressed at the end; a tap that was shorter than a picture */
  private held: number[] = []; private tap = 0; private mouse = 0; private stick = 0; private size: ResizeObserver;

  constructor() {
    const words = h('p', 'told'); words.append(this.told.node); const m = h('b', 'far'); m.append(this.figure.node, h('small', '', ' pts')); const r = h('span', 'record'); r.append(this.record.node);
    this.el = h('div', 'recce', h('header', '', h('b', '', 'Sideways'), m), h('div', 'ground', this.canvas, words), h('footer', '', hint('← →', 'slide', 'Stick'), r)); this.over = new Flag(words, 'off');
    this.canvas.addEventListener('pointerdown', e => { const b = this.canvas.getBoundingClientRect(); this.mouse = e.clientX < b.left + b.width / 2 ? -1 : 1; this.canvas.setPointerCapture?.(e.pointerId); this.press(); }); for (const n of ['pointerup', 'pointercancel']) this.canvas.addEventListener(n, () => { this.mouse = 0; });
    this.size = new ResizeObserver(() => this.fit()); this.size.observe(this.canvas); addEventListener('blur', this.away); this.figure.set('0'); this.told.set('Press ← or →  Long slides pay!'); this.best();
  }

  /** A key of the page. Returns whether it belongs to the game. */
  key(code: string, down: boolean, repeat = false): boolean {
    const s = SIDE[code]; if (!s) return false; this.held = this.held.filter(q => q !== s); if (down) { this.held.push(s); if (!repeat) { this.tap = s; this.press(); } } return true;
  }
  /** Something was steered: set off, or go on after the window was left. */
  private press() {
    if (this.resting || this.going || performance.now() - this.ended < AGAIN) return; if (this.run.off) { this.run = new Run(Date.now()); this.marks = []; this.dust = []; this.words = []; this.beaten = false; this.shake = 0; } this.going = true; this.last = performance.now(); this.over.set(false); this.told.set(''); this.noise.start();
  }
  private away = () => { this.held = []; this.mouse = this.tap = 0; if (this.going) { this.going = false; this.told.set('Steer to go on'); } };
  private pad() { let x = 0; for (const g of navigator.getGamepads?.() ?? []) if (g) { const a = g.buttons[14]?.pressed ? -1 : g.buttons[15]?.pressed ? 1 : g.axes[0] ?? 0; if (Math.abs(a) > Math.abs(x)) x = a; } x = Math.abs(x) < .12 ? 0 : x; if (Math.abs(x) > .5 && Math.abs(this.stick) <= .5) this.press(); this.stick = x; }

  /** Every picture of the loading screen. */
  tick(now: number) {
    if (this.resting) return; this.pad(); if (!this.going) return; const turn = this.tap || this.held.at(-1) || this.mouse || this.stick, r = this.run, real = (now - this.last) / 1000, dt = Math.min(.05, real); this.tap = 0; r.update(real, turn); this.last = now;
    for (const n of r.news.splice(0)) { this.noise.play(n.what, n.worth); if (n.text) { this.words = this.words.filter(w => n.what !== 'close' || w.what !== 'close'); for (const w of this.words) w.y += 2.6; this.words.push({ ...n, t: 0 }); } if (n.what === 'hit' || n.what === 'sheep' || n.what === 'land') this.shake = .6; } if (this.words.length > 5) this.words.splice(0, this.words.length - 5); for (const w of this.words) w.t += dt; this.words = this.words.filter(w => w.t < WORD); this.shake = Math.max(0, this.shake - dt * 3);
    if (this.top && !this.beaten && r.score > this.top) { this.beaten = true; this.words.push({ what: 'bank', text: 'NEW BEST!', x: r.x, y: r.y + 6, worth: 999, t: -.5 }); this.noise.play('record', 0); }
    this.marks.push(r.x, r.y, r.yaw, r.z > 0 ? 0 : r.sliding ? 2 : 1); if (this.marks.length > 400) this.marks.splice(0, 4); for (let i = 3; i < this.dust.length; i += 4) this.dust[i] += dt; if (r.sliding || r.grass) for (const s of [-.7, .7]) this.dust.push(r.x - Math.sin(r.yaw) * 1.6 + Math.cos(r.yaw) * s + Math.random() - .5, r.y - Math.cos(r.yaw) * 1.6 - Math.sin(r.yaw) * s + Math.random() - .5, .5 + Math.random() * .5, 0); while (this.dust.length && this.dust[3] > .7) this.dust.splice(0, 4);
    this.noise.drive(r.speed, r.sliding ? Math.abs(r.slip) : r.grass ? .4 : 0, r.z > 0); this.figure.set(figures(r.score)); if (r.off) { this.going = false; this.ended = now; this.over.set(true); this.told.set(this.save() ? `New best: ${figures(r.score)}! Steer to go again` : `${figures(r.score)} points. Steer to go again`); } this.draw();
  }
  /** The picture of the big game is being measured: from now on the card stands still. */
  rest() { if (this.resting) return; this.resting = true; this.noise.stop(); if (this.going) { this.save(); this.going = false; } this.over.set(false); this.told.set('Road is open. Get ready.'); }
  dispose() { this.save(); this.resting = true; this.noise.stop(); this.size.disconnect(); removeEventListener('blur', this.away); }
  private save() { const n = this.run.score; if (n <= this.top) return false; this.top = n; keep(n); this.best(); return true; }
  private best() { this.record.set(this.top ? `Best ${figures(this.top)}` : ''); }

  // ------------------------------------------------------------------ drawing
  private fit() { const c = this.canvas, k = Math.min(1.5, devicePixelRatio || 1), w = Math.round(c.clientWidth * k), H = Math.round(c.clientHeight * k); if (!w || !H || (c.width === w && c.height === H)) return; c.width = w; c.height = H; this.draw(); }
  private draw() {
    const c = this.c, W = this.canvas.width, H = this.canvas.height; if (!c || !W || !H) return; const r = this.run, T = r.trail, k = H / SEEN, q0 = this.calm ? 0 : this.shake * .5, y0 = r.y - SEEN * BELOW + Math.sin(this.shake * 47) * q0, cx = (r.x + T.x(r.y + 14)) / 2 + Math.sin(this.shake * 61) * q0, X = (x: number) => W / 2 + (x - cx) * k, Y = (y: number) => H - (y - y0) * k;
    c.fillStyle = GRASS; c.fillRect(0, 0, W, H); c.lineJoin = c.lineCap = 'round';
    // the road between two lines of ink
    const left: [number, number][] = [], right: [number, number][] = []; for (let y = y0 - 2; y < y0 + SEEN + 3; y += 1.5) { const a = T.angle(y), w = T.half(y), x = T.x(y), u = Math.cos(a) * w, v = Math.sin(a) * w; left.push([X(x - u), Y(y + v)]); right.push([X(x + u), Y(y - v)]); }
    const line = (p: [number, number][]) => p.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.beginPath(); line([...left, ...right.slice().reverse()]); c.closePath(); c.fillStyle = PAGE; c.fill(); c.strokeStyle = INK; c.lineWidth = k * .25; for (const p of [left, right]) { c.beginPath(); line(p); c.stroke(); }
    // a crest: light before it, dark behind it
    for (const y of T.crests(y0 - 4, y0 + SEEN + 4)) { const a = T.angle(y), w = T.half(y); c.save(); c.translate(X(T.x(y)), Y(y)); c.rotate(a); for (const [at, high, ink] of [[-2.4, 2.4, 'rgba(255, 255, 255, .85)'], [0, .35, INK], [.35, 2.6, 'rgba(13, 16, 51, .2)']] as const) { c.fillStyle = ink; c.fillRect(-w * k, -(at + high) * k, 2 * w * k, high * k); } c.restore(); }
    // wheel marks: grey, black where it slides
    const m = this.marks; c.lineWidth = k * .3; for (const s of [-.65, .65]) for (const kind of [1, 2]) { c.strokeStyle = kind === 2 ? 'rgba(13, 16, 51, .55)' : 'rgba(13, 16, 51, .16)'; c.beginPath(); let on = false; for (let i = 0; i < m.length; i += 4) { const a = m[i + 2], x = X(m[i] + Math.cos(a) * s - Math.sin(a) * 1.3), y = Y(m[i + 1] - Math.sin(a) * s - Math.cos(a) * 1.3); if (on) c.lineTo(x, y); on = m[i + 3] === kind; if (on) c.moveTo(x, y); } c.stroke(); }
    // trees: one place in every square of 6 m, always the same ones
    const S = 6, wide = W / k / 2 + 4; for (let j = Math.floor((y0 - 4) / S); j * S < y0 + SEEN + 4; j++) for (let i = Math.floor((cx - wide) / S); i * S < cx + wide; i++) {
      const q = Math.sin(i * 127.1 + j * 311.7) * 43758.5, f = q - Math.floor(q), g = f * 97 % 1, x = (i + .2 + f * .6) * S, y = (j + .2 + g * .6) * S, z = 1.3 + g; if (f > .85 || Math.abs(x - T.x(y)) * Math.cos(T.angle(y)) < T.half(y) + 3.4) continue; c.fillStyle = PINE; for (const [low, w] of [[0, 1], [.9, .72]]) { c.beginPath(); c.moveTo(X(x), Y(y + z * 1.7)); c.lineTo(X(x + z * w), Y(y - z + low * z)); c.lineTo(X(x - z * w), Y(y - z + low * z)); c.fill(); }
    }
    // the pace note, on a board where the next bend begins
    for (let q = T.next(y0 - 4); q && q.from < y0 + SEEN; q = T.next(q.from)) { const side = Math.sign(q.b - q.a) || 1, at = q.from, off = T.half(at) + 3.6, x = X(Math.max(cx - wide + 6.5, Math.min(cx + wide - 6.5, T.x(at) - side * off / Math.cos(T.angle(at))))), y = Y(at), b = k * 1.9; if (!q.crest && q.a === q.b) continue; c.fillStyle = q.crest || q.grade < 3 ? SIGN : INK; c.fillRect(x - b, y - b, 2 * b, 2 * b); c.fillStyle = '#fff'; c.font = `700 ${k * 2.3}px Stage, Arial, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; if (q.crest) { c.beginPath(); c.moveTo(x - b * .7, y + b * .5); c.quadraticCurveTo(x, y - b * 1.3, x + b * .7, y + b * .5); c.fill(); continue; } c.fillText(String(q.grade), x - side * b * .38, y + k * .12); c.beginPath(); c.moveTo(x + side * b * .86, y); c.lineTo(x + side * b * .28, y - b * .5); c.lineTo(x + side * b * .28, y + b * .5); c.fill(); }
    for (const t of T.things) if (t.y > y0 - 3 && t.y < y0 + SEEN + 3 && t.z <= 0) this.thing(c, t, X(t.x), Y(t.y), k); const d = this.dust; c.fillStyle = 'rgba(176, 150, 104, .4)'; for (let i = 0; i < d.length; i += 4) { c.globalAlpha = Math.max(0, 1 - d[i + 3] / .7); c.beginPath(); c.arc(X(d[i]), Y(d[i + 1]), k * (d[i + 2] + d[i + 3] * 2.2), 0, 7); c.fill(); } c.globalAlpha = 1;
    this.car(c, r, X(r.x), Y(r.y), k); for (const t of T.things) if (t.z > 0) this.thing(c, t, X(t.x), Y(t.y), k);
    // words that rise, and the factor with the time that is left for the next slide
    c.textAlign = 'center'; c.textBaseline = 'middle'; for (const w of this.words) { const big = w.what === 'bank' || w.what === 'crash', a = Math.max(0, w.t) / WORD; c.globalAlpha = Math.min(1, 2.5 - 2.5 * a); c.font = `800 ${k * (big ? 3.2 : 2)}px Stage, Arial, sans-serif`; c.lineWidth = k * .7; c.strokeStyle = '#fff'; c.fillStyle = w.what === 'crash' || w.what === 'sheep' ? '#c22a12' : big ? '#0b7a4b' : INK; const q = c.measureText(w.text).width / 2 + k, x = Math.max(q, Math.min(W - q, X(w.x))), y = Math.max(k * 3, Y(w.y + 6 + a * 7)); c.strokeText(w.text, x, y); c.fillText(w.text, x, y); } c.globalAlpha = 1;
    if (r.chain >= 1) { const n = figures(Math.round(r.chain)), x = k * 1.6; c.textAlign = 'left'; c.font = `800 ${k * (3.4 + r.factor * .16)}px Stage, Arial, sans-serif`; const y = k * 3.4, t = `${n} ×${r.factor}`; c.lineWidth = k * .8; c.strokeStyle = '#fff'; c.strokeText(t, x, y); c.fillStyle = r.factor > 4 ? SIGN : INK; c.fillText(t, x, y); c.fillStyle = 'rgba(13, 16, 51, .25)'; c.fillRect(x, k * 5.6, k * 12, k * .6); c.fillStyle = SIGN; c.fillRect(x, k * 5.6, k * 12 * r.left, k * .6); }
  }

  /** Seen from above: a head and shoulders, a woolly cloud, a trunk. */
  private thing(c: CanvasRenderingContext2D, t: Thing, x: number, y: number, k: number) {
    const z = k * (1 + t.z * .16); if (t.z > 0) { c.fillStyle = 'rgba(13, 16, 51, .25)'; c.beginPath(); c.arc(x + t.z * k * .5, y + t.z * k * .5, k * .6, 0, 7); c.fill(); } c.save(); c.translate(x, y - t.z * k * .6); c.rotate(t.turn); c.scale(z, z); const disc = (px: number, py: number, r: number) => { c.beginPath(); c.arc(px, py, r, 0, 7); c.fill(); };
    if (t.kind === 'log') { c.fillStyle = WOOD; c.strokeStyle = INK; c.lineWidth = .16; c.beginPath(); c.roundRect(-t.size, -.55, 2 * t.size, 1.1, .4); c.fill(); c.stroke(); c.fillStyle = '#d8b07a'; disc(-t.side * (t.size - .5), 0, .42); }
    else if (t.kind === 'sheep') { c.scale(1.25, 1.25); c.fillStyle = INK; const s = t.u < 0 ? -1 : 1; disc(s * 1.02, 0, .34); for (const f of [.12, 0]) { c.fillStyle = f ? INK : '#fff'; for (const [px, py] of [[-.55, -.25], [-.5, .3], [0, -.4], [.05, .4], [.5, -.2], [.5, .25], [0, 0]]) disc(px, py, .4 + f); } }
    else { c.scale(1.6, 1.6); const run = t.hit || t.w > 0; c.strokeStyle = COATS[t.look]; c.lineWidth = .32; c.beginPath(); if (run) { c.moveTo(-.95, -.65); c.lineTo(0, 0); c.lineTo(.95, -.65); if (t.hit) { c.moveTo(-.5, .95); c.lineTo(0, 0); c.lineTo(.5, .95); } } else { c.moveTo(-.55, .1); c.lineTo(.55, .1); } c.stroke(); c.fillStyle = COATS[t.look]; c.beginPath(); c.ellipse(0, 0, .58, .4, 0, 0, 7); c.fill(); c.fillStyle = '#e8b98f'; disc(0, 0, .3); c.fillStyle = t.look % 2 ? INK : '#fff'; c.beginPath(); c.arc(0, -.02, .3, 3.1, 6.3); c.fill(); }
    c.restore();
  }
  private car(c: CanvasRenderingContext2D, r: Run, x: number, y: number, k: number) {
    const body = (dx: number, dy: number, z: number, draw: () => void) => { c.save(); c.translate(x + dx, y + dy); c.rotate(r.yaw); c.scale(z, z); draw(); c.restore(); }, up = r.z * k; body(k * .25 + up * .8, k * .25 + up * .8, k * 1.15, () => { c.fillStyle = 'rgba(13, 16, 51, .25)'; c.beginPath(); c.roundRect(-.95, -2.05, 1.9, 4.1, .3); c.fill(); });
    body(0, -up * .5, k * (1.15 + r.z * .2), () => {
      c.fillStyle = INK; for (const s of [-1, 1]) { c.save(); c.translate(s * .8, -1.25); c.rotate(-r.slip * .9 + r.steer * .15); c.fillRect(-.18, -.38, .36, .76); c.restore(); c.fillRect(s * .8 - .18, .93, .36, .76); }
      c.beginPath(); c.roundRect(-.85, -2, 1.7, 4, .28); c.fillStyle = '#fff'; c.fill(); c.strokeStyle = INK; c.lineWidth = .14; c.stroke(); c.fillStyle = SIGN; c.fillRect(-.22, -1.93, .44, 3.86); c.fillStyle = INK; c.beginPath(); c.moveTo(-.7, -.85); c.lineTo(.7, -.85); c.lineTo(.58, -.3); c.lineTo(-.58, -.3); c.fill(); c.fillRect(-.58, 1.2, 1.16, .36); c.fillStyle = '#fff'; c.fillRect(-.58, -.3, 1.16, 1.5); c.fillStyle = SIGN; c.fillRect(-.22, -.3, .44, 1.5); c.fillStyle = '#ffe9a8'; c.fillRect(-.75, -2, .4, .2); c.fillRect(.35, -2, .4, .2);
    });
  }
}
