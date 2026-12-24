/** Name of the game and the account it invites to. Everything that shows the name takes it from here; what cannot read this file: tools/identity.py writes the icons and the arrow boards of the stage, index.html, public/404.html and public/icons/site.webmanifest are changed by hand. */
export const GAME = { word: 'WRC', year: '1988', title: 'WRC 1988 - Lancia Delta Integrale vs. Audi Coupe', /** the two cars that the game is about, as a line below the name */ duel: ['Lancia Delta Integrale', 'Audi Coupe'] };

/** The invitation on X: on the banners beside the road, in the corner of the menu and on the page in front of the second drive. Nobody has to accept it. */
export const INVITE = { name: '@MichalMadej', page: 'https://x.com/MichalMadej', follow: 'https://x.com/intent/follow?screen_name=MichalMadej' };

/** What the game is made from. Its licences (MIT for the code, CC BY 4.0 for the rest) ask for this credit: it has to stay. */
export const ORIGIN = { name: 'Trollvei 84 (RallyBench) by @matthewabides', page: 'https://github.com/matthewthedude/rallybench', code: 'https://opensource.org/license/mit', art: 'https://creativecommons.org/licenses/by/4.0/' };

/** Logo of the network that the invitation leads to. A drawing only: no script and no request goes there before somebody clicks. */
export const LOGO = '<svg class="logo" viewBox="0 0 1200 1227" aria-label="X" role="img"><path d="M714.163 519.284L1160.89 0H1055.03L667.137 450.887L357.328 0H0L468.492 681.821L0 1226.37H105.866L515.491 750.218L842.672 1226.37H1200L714.137 519.284H714.163ZM569.165 687.828L521.697 619.934L144.011 79.6944H306.615L611.412 515.685L658.88 583.579L1055.08 1150.3H892.476L569.165 687.854V687.828Z"/></svg>';

/** The mark of the game, the arrow of a road book. It stands large behind the loading page; tools/identity.py draws the icons with the same shapes. */
export const TURN = '<svg class="turn" viewBox="0 0 64 64" aria-hidden="true"><path d="M20 50V37Q20 27 30 27H41"/><path class="head" d="M39 13L57 27L39 41Z"/><circle cx="20" cy="50" r="8"/></svg>';
