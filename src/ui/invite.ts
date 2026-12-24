/** The page that invites to follow the game on X, in front of the second drive. The game cannot know whether somebody follows and does not say so: opening the link only means that the page does not come again. Driving on is always possible. */
import { h, markup } from './dom';
import { allowed, small } from './follow';
import { INVITE, LOGO } from './identity';
import { List, hint, type Nav } from './widgets';

const KEY = 'rally1988.invite';
interface Kept { drives: number; opened: boolean }
const load = (): Kept => { try { const o = JSON.parse(localStorage.getItem(KEY) ?? '{}'); return { drives: Number.isInteger(o.drives) ? o.drives : 0, opened: o.opened === true }; } catch { return { drives: 0, opened: false }; } };
const save = (k: Kept) => { try { localStorage.setItem(KEY, JSON.stringify(k)); } catch { /* private window */ } };

/** Drives that were started in this browser. */
export const drives = () => load().drives;
export const drove = () => { const k = load(); save({ ...k, drives: k.drives + 1 }); };
/** Has somebody opened the link on this page? */
export const following = () => load().opened;

export class Invite {
  readonly name = 'invite'; readonly el: HTMLElement; private list: List; private link = h('a', 'away');
  constructor(go: () => void, private back: () => void) {
    const l = this.link; l.href = INVITE.follow; l.target = '_blank'; l.rel = 'noopener'; l.tabIndex = -1; small(l); l.setAttribute('aria-label', 'Follow on X');
    // the link lies over its line of the list: a click hits a real link, also on a page that opens links for its frames itself
    l.addEventListener('pointermove', () => this.list.select(0)); l.addEventListener('mousedown', e => e.preventDefault()); l.addEventListener('click', () => { save({ ...load(), opened: true }); this.list.label(1, 'Drive on'); this.list.select(1); });
    this.list = new List([{ label: 'Follow on X', run: () => { if (!allowed()) { this.list.label(0, 'Press Enter to open X'); return; } l.click(); } }, { label: 'Drive on without following', run: go }], 860);
    this.list.el.append(l);
    this.el = h('section', 'page side invite', h('header', '', h('p', '', 'Before your second run'), h('div', 'account', markup(LOGO), INVITE.name), h('p', '', 'Michal Madej is behind this game. Follow along on X to see what comes next.')), this.list.el, h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('Enter', 'go on', 'A'), hint('Esc', 'back', 'B')));
  }
  open() { this.list.select(this.list.index); }
  nav(n: Nav): boolean { if (n === 'back') { this.back(); return true; } return this.list.nav(n); }
}
