/** Between the game and src/audio: where the listener is, when to beep, when to be quiet. */
import { Beside, type Noises } from '../audio/beside';
import type { HudState, Phase, Settings } from '../types';
import { Ears, GameAudio } from '../audio/index';
import { Voice, type VoiceMeta } from '../audio/voice';
import type { Loader } from '../core/loader';
import { parsePack, type Pack } from '../core/pack';
import { CoDriver, type Eye } from '../game/codriver';
import { CAR } from '../physics/params';
import type { Moment } from './frame';

/** The drive behind the menu and behind the time card is heard from farther away. */
const BEHIND: Partial<Record<Phase, number>> = { menu: .4, finish: .6 };
/** Engine and road while the co-driver speaks, and while he screams in a crash: there is a lot of noise, and both together must not distort. */
const DUCK = .52, SCREAM = .34;

export class Sound {
  private audio: GameAudio | null = null; private started = false; private ears = new Ears(); private stopped = false; private hidden = false; private count = 0; private splits = 0; private phase: Phase | '' = ''; private volumes = [.8, 1, 1];
  private words: Pack<VoiceMeta> | null = null; private was = ''; private voice: Voice | null = null; private mate: CoDriver | null = null; private loud = 1; private duck = 1; private sent = 1; private under = DUCK;

  async load(loader: Loader) { const a = new GameAudio(); a.kind = { cylinders: CAR.cylinders, turbo: CAR.turbo, flat: CAR.flat, inline: CAR.inline }; await a.load(loader.base, undefined, await loader.bytes('audio/audio.pack')); this.words = await loader.bytes('audio/codriver.pack').then(b => parsePack<VoiceMeta>(b, 'codriver.pack')).catch(e => { console.warn('co-driver:', String(e)); return null; }); this.audio = a; this.volume(); }
  /** Browsers allow sound only after a key or a click. */
  unlock() { if (!this.audio || this.started) return; this.started = true; this.audio.start().catch(e => { this.started = false; console.warn('sound:', String(e)); }); }
  settings(s: Settings) { this.volumes = [s.volume, s.engineVolume, s.effectsVolume]; this.loud = s.voiceVolume; if (!this.loud) this.voice?.hush(); this.volume(); }
  private volume() { const [a, b, c] = this.volumes; this.sent = this.duck; this.audio?.setVolumes(a * (this.phase && BEHIND[this.phase] || 1), b * this.duck, c * this.duck); if (this.voice) this.voice.volume = a * this.loud; }
  /** the page cannot be seen */
  hide(hidden: boolean) { this.hidden = hidden; this.audio?.setPaused(this.stopped || hidden); }

  /** Once per picture, after the game. held = the replay stands still. */
  update(g: Moment, hud: HudState, dt: number, held: boolean, wiperPhase?: number, noises: Noises | null = null, eye: Eye | null = null) {
    const A = this.audio, old = this.phase, ph = hud.phase; if (!A) return; if (ph !== old) { this.phase = ph; this.volume(); } const stop = ph === 'pause' || held; if (stop !== this.stopped) { this.stopped = stop; A.setPaused(stop || this.hidden); } if (stop) return;
    const v = g.view, mode = v.mode === 'trackside' && v.shot === 'cabin' ? 'cockpit' : v.mode; if (v.cut) this.ears.look(mode, v.matrix, g.car, 0); A.update(g.car, g.events, g.weather, this.ears.look(mode, v.matrix, g.car, dt, wiperPhase), dt);
    if (this.started && A.context) { const B = this.beside ??= new Beside(A.context), [all, , effects] = this.volumes; if (ph === 'countdown' && old !== 'countdown' && old !== 'pause') B.reset(); B.update(ph === 'menu' ? null : noises, g.car, v.matrix, mode === 'cockpit' || mode === 'bonnet', all * effects, dt); }
    if (eye) this.speaks(eye, dt);
    // ---- the clock: five seconds, go, splits, finish
    if (ph === 'countdown') { const n = Math.max(0, Math.ceil(hud.countdown)); if (old === 'countdown' && n !== this.count) A.beep(n ? 'count' : 'go'); else if (old !== 'countdown' && old !== 'pause') A.beep('count'); this.count = n; }
    else if (ph === 'drive') { if (old === 'countdown' && this.count > 0) A.beep('go'); this.count = 0; if (hud.splits.length > this.splits) A.beep('split'); } else if (ph === 'finish' && old === 'drive') A.beep('finish'); this.splits = hud.splits.length;
  }
  /** The co-driver: also heard from the cameras outside, he sits in the player's ear. Not in a replay. */
  private speaks(eye: Eye, dt: number) {
    if (!this.started || !this.words || !this.audio?.context) return; if (!this.voice) { this.voice = new Voice(this.audio.context, this.words); this.mate = new CoDriver(this.words.meta.seconds, this.words.meta.breaks); this.volume(); }
    const ph = eye.hud.phase; if (ph !== 'countdown' && ph !== 'drive' && ph !== 'finish' || ph === 'countdown' && this.was !== ph) this.voice.hush(); this.was = ph; const q = this.mate!.update(eye, dt); if (q && this.loud > 0) { this.voice.say(q); this.under = /_3\b/.test(q.clip) ? SCREAM : DUCK; }
    const want = this.voice.speaking && this.loud > 0 ? 1 - (1 - this.under) * Math.min(1, this.loud) : 1; this.duck += (want - this.duck) * (1 - Math.exp(-dt / (want < this.duck ? .05 : .25))); if (Math.abs(this.duck - this.sent) > .01) this.volume();
  }
  private beside: Beside | null = null;
  dispose() { this.beside = null; this.voice?.hush(); this.voice = this.mate = null; this.audio?.dispose(); this.audio = null; }
}
