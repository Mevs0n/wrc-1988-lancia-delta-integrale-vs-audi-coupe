/**
 * The entry form: the name on the time card. It comes in front of the first start; later the same form changes the name.
 *
 * Enter always means the slab, whatever has the cursor, and every letter goes into the name. Everything works with keyboard, gamepad, mouse and touch.
 */
import { cleanName } from '../net/name';
import { h } from './dom';
import { GAME } from './identity';
import type { Driver } from './driver';
import { Letters } from './letters';
import { sign } from './sign';
import { hint, type Nav } from './widgets';

const TURN = [hint('', 'letter', 'Stick'), hint('', 'next', 'A'), hint('', 'delete', 'X'), hint('', 'done', 'B')];

export interface EntryEvents { /** a finished name, and the form is done */ save(name: string): void; /** the slab was used and everything is there */ go(): void; back(): void }

export class EntryForm {
  readonly name = 'entry'; readonly el: HTMLElement; readonly field: Letters;
  private go: HTMLElement; private rule = h('p', 'rule', h('span', '', '2 to 16 Latin letters or figures')); private keys = h('footer', 'hints'); private index = 1;

  /** first = in front of the first start, else the form only changes the name; `about` = printed lines: what is driven */
  constructor(private driver: Driver, readonly first: boolean, about: [string, string][], private on: EntryEvents, private typing: boolean) {
    this.field = new Letters(driver.entered ? driver.name : '', driver.name, () => this.check());
    this.field.refused = () => { this.rule.classList.remove('bad'); void this.rule.offsetWidth; this.rule.classList.add('bad'); this.shown = performance.now(); };
    const sheet = h('div', 'paper form', h('header', '', h('div', '', h('h2', '', 'Entry form'), h('p', '', GAME.title)), h('span', 'box', GAME.year)), h('p', 'th', 'Name on the time card'), this.field.el, this.rule, h('div', 'foot', ...about.map(([a, b]) => h('div', '', h('small', '', a), h('b', '', b)))));
    this.go = this.big(); this.el = h('section', 'page side entry', sheet, this.go, this.keys); this.select(1); this.hints();
  }

  /** The slab that leads on. */
  private big(): HTMLElement {
    const e = h('button', 'go', sign(this.first ? 460 : 320, 96), h('span', '', this.first ? 'Enter' : 'Save')); e.type = 'button'; e.addEventListener('click', () => this.enter()); e.addEventListener('pointermove', () => this.select(1)); return e;
  }
  /** The name that counts: what is written, or the neutral one when nothing is. '' = not finished */
  private get result() { return this.field.value.trim() ? cleanName(this.field.value) : this.driver.name; }
  private check() { if (!this.field) return; this.rule.classList.toggle('bad', performance.now() - this.shown < 600 || (!!this.field.value && !this.result && !this.field.turning && this.bad)); if (this.result) this.bad = false; }
  private bad = false; /** when a sign was refused */ private shown = -1e4;

  private enter() { const n = this.result; if (!n) { this.bad = true; this.check(); this.select(0); return; } this.on.save(n); this.on.go(); }


  // ------------------------------------------------------------------ choosing
  private select(i: number) { this.index = i; this.go.classList.toggle('sel', i === 1); this.field.el.classList.toggle('sel', i === 0); }
  open() { if (this.typing) this.field.input.focus({ preventScroll: true }); else this.go.focus({ preventScroll: true }); }
  /** A letter came while something else had the cursor: it belongs to the name. */
  write() { if (document.activeElement !== this.field.input) { this.field.input.focus({ preventScroll: true }); this.field.go(99); } if (this.index !== 1) this.select(1); }
  /** Is the cursor of the keyboard in the name? */
  get writing() { return document.activeElement === this.field.input; }
  private hints() { const t = this.field.turning; this.keys.replaceChildren(...t ? TURN : [hint('↑ ↓', 'choose', 'Stick'), hint('Enter', 'go on', 'A'), hint('Esc', 'back', 'B')]); }
  nav(n: Nav, pad = false): boolean {
    if (this.field.turning) { if (!this.field.nav(n)) { this.select(1); this.hints(); } return true; }
    if (n === 'back') this.on.back(); else if (n === 'up' || n === 'down') this.select(1 - this.index); else if (n !== 'ok') return false;
    else if (this.index === 0) { if (pad) { this.field.turn(true); this.hints(); } else this.select(1); } else this.go.click();
    if (n === 'up' || n === 'down') { if (!pad && this.index === 0) this.field.input.focus({ preventScroll: true }); } return true;
  }
}
