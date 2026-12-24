/** The voice of the co-driver in the intercom: small recordings (pipeline/codriver), decoded when they are needed, next to the synthesiser of the car. What he says is decided in src/game/codriver.ts. */
import { Pack } from '../core/pack.ts';
import { CHOKE, type Call } from '../game/codriver.ts';

export interface VoiceMeta { /** length of every clip */ seconds: Record<string, number>; /** where words end in it */ breaks?: Record<string, number[]> }
/** Loudness against the engine; seconds in which a cut word fades; decoded clips that are kept. */
const LOUD = 1.42, CUT = .025, KEEP = 40;

export class Voice {
  private pack: Pack<VoiceMeta>; private c: BaseAudioContext; private out: GainNode; private now: { src: AudioBufferSourceNode; gain: GainNode; start: number; end: number } | null = null; private ready = new Map<string, Promise<AudioBuffer>>(); private turn = 0;
  constructor(c: BaseAudioContext, pack: Pack<VoiceMeta>, out: AudioNode = c.destination) { this.c = c; this.pack = pack; this.out = c.createGain(); this.out.connect(out); }
  set volume(v: number) { this.out.gain.value = v * LOUD; }
  get speaking() { return !!this.now && this.c.currentTime < this.now.end; }
  private clip(id: string): Promise<AudioBuffer> {
    let p = this.ready.get(id); if (p) this.ready.delete(id); else p = this.pack.bytes(id).then(b => this.c.decodeAudioData(b.buffer as ArrayBuffer)); this.ready.set(id, p); if (this.ready.size > KEEP) this.ready.delete(this.ready.keys().next().value!); return p;
  }
  /** One voice, one clip at a time: the next one begins after the end of the one before, or CHOKE seconds after the word at which that one is cut. Decoding takes a few thousandths of a second outside of the page's own thread. */
  say({ clip: id, wait, cut }: Call) {
    const turn = ++this.turn; this.clip(id).then(b => {
      if (turn !== this.turn) return; const c = this.c, q = this.now; if (q && cut !== undefined) this.stop(q.start + cut);
      const src = c.createBufferSource(), gain = c.createGain(), at = Math.max(c.currentTime, q ? q.end + (wait ? CHOKE : 0) : 0); src.buffer = b; src.connect(gain); gain.connect(this.out); src.start(at); src.onended = () => gain.disconnect(); this.now = { src, gain, start: at, end: at + b.duration };
    }).catch(e => { this.ready.delete(id); console.warn('co-driver:', String(e)); });
  }
  /** Silent from `at` on. */
  private stop(at: number) { const q = this.now, t = Math.max(this.c.currentTime, at - CUT); if (!q || t >= q.end) return; q.gain.gain.setValueAtTime(1, t); q.gain.gain.linearRampToValueAtTime(0, t + CUT); q.src.stop(t + CUT); q.end = t + CUT; }
  hush() { this.turn++; this.stop(0); this.now = null; }
}
