/** The button that switches the browser to full screen and back. The mouse only: with the keyboard it is F, and an entry of the menu. */
import { h, markup } from './dom';
import { hint } from './widgets';

const icon = (d: string) => markup(`<svg class="corners" viewBox="0 0 20 20" aria-hidden="true"><path d="${d}"/></svg>`);
const IN = 'M7 2H2V7M13 2H18V7M7 18H2V13M13 18H18V13', OUT = 'M2 7H7V2M18 7H13V2M2 13H7V18M18 13H13V18';

export class ScreenButton {
  readonly el = h('button', 'screen'); private back = 0;

  constructor(run: () => void) {
    this.el.type = 'button'; this.el.tabIndex = -1;
    this.el.addEventListener('mousedown', e => e.preventDefault());                                     // the cursor stays in the list, and Space stays the handbrake
    this.el.addEventListener('click', run); document.addEventListener('fullscreenchange', this.paint); this.paint();
  }
  private paint = () => {
    clearTimeout(this.back); this.el.classList.remove('refused');
    const on = !!document.fullscreenElement, text = on ? 'Leave full screen' : 'Full screen'; this.el.setAttribute('aria-label', text); this.el.replaceChildren(icon(on ? OUT : IN), hint('F', text));
  };
  /** The browser said no: its own key still works. */
  refused() {
    const key = /Mac/.test(navigator.platform) ? 'Ctrl + Cmd + F' : 'F11', text = `Press ${key} for full screen`; this.paint(); this.el.classList.add('refused'); this.el.setAttribute('aria-label', text);
    this.el.replaceChildren(icon(IN), h('span', '', text)); this.back = window.setTimeout(this.paint, 6000);
  }
  dispose() { clearTimeout(this.back); document.removeEventListener('fullscreenchange', this.paint); this.el.remove(); }
}
