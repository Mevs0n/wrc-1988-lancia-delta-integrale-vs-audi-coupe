/** Entry of the page. Everything else is in src/app; the parameters of the address (?film=150, ?auto=1&s=200, …) are described in src/app/params.ts. */
import { App } from './app/app';
import { readParams } from './app/params';

// what earlier versions kept about the test stage: its best times and ghosts, the table of the world, the times that waited for it
try { for (const k of Object.keys(localStorage)) if (/^trollvei84\.|^rally1988\.(times|world|best)/.test(k)) localStorage.removeItem(k); } catch { /* private window */ }

new App(document.getElementById('view') as HTMLCanvasElement, readParams()).start();
