/** The page for phones and tablets: says where the game can be played, with the invitation to follow the game and a way to take the address over to the PC. It stands alone: nothing of the game is loaded. */
import './type.css';
import './handheld.css';
import { h, markup } from './dom';
import { GAME, INVITE, LOGO, TURN } from './identity';

const title = h('div', 'brand', h('span', '', GAME.word), h('b', '', GAME.year)), duel = h('p', 'duel', GAME.duel.join(' vs. '));
const follow = h('a', 'follow', markup(LOGO), 'Follow ' + INVITE.name); follow.href = INVITE.follow; follow.target = '_blank'; follow.rel = 'noopener';
const address = location.origin + location.pathname, share = h('button', 'share', 'share' in navigator ? 'Send the link to your PC' : 'Copy link'); share.type = 'button'; let back = 0;
const say = (t: string) => { const old = share.textContent; clearTimeout(back); share.textContent = t; back = window.setTimeout(() => { share.textContent = old; }, 2000); };
const copy = () => { const ok = () => say('Copied'), byHand = () => { const f = h('input'); f.value = address; f.readOnly = true; share.after(f); f.focus(); f.select(); let done = false; try { done = document.execCommand('copy'); } catch { /* not allowed */ } if (done) { f.remove(); ok(); } }; if (navigator.clipboard) navigator.clipboard.writeText(address).then(ok, byHand); else byHand(); };
share.addEventListener('click', () => { if (back) return; if ('share' in navigator) navigator.share({ title: document.title, url: address }).catch(e => { if (e?.name !== 'AbortError') copy(); }); else copy(); });
document.getElementById('view')?.remove(); document.documentElement.classList.add('handheld');
document.body.append(h('main', '', markup(TURN), h('div', 'heading', title, duel), h('div', 'words', h('h1', '', 'This is only playable on\u00a0PC'), h('p', '', 'While you switch to your PC, you can follow the game on\u00a0X.'), follow, share)));
document.fonts.ready.then(() => { (window as any).__ready = true; });
