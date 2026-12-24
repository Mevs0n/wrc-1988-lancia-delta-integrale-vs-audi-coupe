/** Who drives: the name on the time card and whether the entry form is done. It stays in this browser. */
import { cleanName } from '../net/name';

export interface Driver { name: string; entered: boolean }
const KEY = 'rally1988.driver';

/** For people who do not want to think of a name. */
const neutral = () => { const [a, b] = crypto.getRandomValues(new Uint8Array(2)); return 'Driver ' + (1000 + (a * 256 + b) % 9000); };

export function loadDriver(): Driver {
  let o: any = null; try { o = JSON.parse(localStorage.getItem(KEY) ?? 'null'); } catch { /* private window */ }
  return { name: cleanName(o?.name) || neutral(), entered: o?.entered === true };
}
export function saveDriver(d: Driver) { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch { /* private window */ } }
