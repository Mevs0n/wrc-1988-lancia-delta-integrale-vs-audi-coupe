/** Opens the confirmation of X in a small window above the game. X does not allow its pages in a frame of another page, and only the person can confirm with the own account, so a window is the nearest there is.
 *  Inside of a frame (the game on a page of somebody else) a new window is refused, or gets the limits of the frame and X does not work in it: there the plain link opens a tab, and so it does where the browser blocks windows. */
const WIDE = 600, HIGH = 720;

/** Can this page open a window of its own? */
const alone = () => { try { return self === top; } catch { return false; } };

/** Makes the link open its address in the small window. A click with Ctrl, Shift or the middle button does what the browser does with it. */
export function small(a: HTMLAnchorElement): void {
  a.addEventListener('click', e => {
    if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || !alone()) return;
    const x = Math.round(screenX + Math.max(0, outerWidth - WIDE) / 2), y = Math.round(screenY + Math.max(0, outerHeight - HIGH) / 2);
    // without "noopener" in the list: with it the browser does not say whether the window came
    const w = window.open(a.href, 'follow', `popup,width=${WIDE},height=${HIGH},left=${x},top=${y}`); if (!w) return;
    e.preventDefault(); try { w.opener = null; w.focus(); } catch { /* X has cut the connection already */ }
  });
}

/** Browsers open windows and links only for a key or a click, the button of a gamepad does not count. */
export const allowed = () => navigator.userActivation?.isActive ?? true;
