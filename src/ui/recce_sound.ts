/** Sounds of the small game of the loading screen, made from two oscillators and some noise: the audio of the real game is still on its way. */
export class Noise {
  private a: AudioContext | null = null; private all!: GainNode; private skid!: GainNode; private motor!: GainNode; private note!: OscillatorNode; private hiss!: AudioBuffer;
  /** 0 … 1, from the settings */
  volume = .8;

  /** After a key or a click, browsers allow no sound before. */
  start() {
    if (this.a || !this.volume) return; try {
      const a = this.a = new AudioContext(), n = this.hiss = a.createBuffer(1, a.sampleRate, a.sampleRate), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      this.all = a.createGain(); this.all.gain.value = .5 * this.volume; this.all.connect(a.destination); const gain = (from: AudioNode, f: number, q: number, type: BiquadFilterType) => { const b = a.createBiquadFilter(), g = a.createGain(); b.type = type; b.frequency.value = f; b.Q.value = q; g.gain.value = 0; from.connect(b).connect(g).connect(this.all); return g; };
      const s = a.createBufferSource(); s.buffer = n; s.loop = true; s.start(); this.skid = gain(s, 1100, .8, 'bandpass'); this.note = a.createOscillator(); this.note.type = 'sawtooth'; this.note.start(); this.motor = gain(this.note, 420, .7, 'lowpass');
    } catch { this.a = null; }
  }
  /** Every picture. The last value fades by itself: when the page stands still, no sound hangs in the air. */
  drive(speed: number, slide: number, air: boolean) {
    const a = this.a; if (!a) return; const t = a.currentTime; for (const [g, v] of [[this.skid.gain, Math.min(.32, slide * .55)], [this.motor.gain, .1]] as const) { g.cancelScheduledValues(t); g.setTargetAtTime(v, t, .03); g.setTargetAtTime(0, t + .18, .05); } this.note.frequency.setTargetAtTime(speed * 3.1 * (air ? 1.35 : 1), t, .06);
  }
  private tone(from: number, to: number, long: number, loud: number, type: OscillatorType = 'triangle', wait = 0) { const a = this.a; if (!a) return; const t = a.currentTime + wait, o = a.createOscillator(), g = a.createGain(); o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, t + long); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(loud, t + .008); g.gain.exponentialRampToValueAtTime(.001, t + long); o.connect(g).connect(this.all); o.start(t); o.stop(t + long + .02); }
  private thud(loud: number) { const a = this.a; if (!a) return; const t = a.currentTime, s = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain(); s.buffer = this.hiss; f.type = 'lowpass'; f.frequency.value = 500; g.gain.setValueAtTime(loud, t); g.gain.exponentialRampToValueAtTime(.001, t + .35); s.connect(f).connect(g).connect(this.all); s.start(t, 0, .4); }
  play(what: string, worth: number) {
    if (what === 'factor') this.tone(330 * 2 ** (worth / 6), 340 * 2 ** (worth / 6), .12, .22); else if (what === 'close') this.tone(900, 1300, .08, .12);
    else if (what === 'bank') [523, 659, 784, 1047].slice(0, worth > 400 ? 4 : worth > 100 ? 3 : 2).forEach((f, i) => this.tone(f, f, .16, .24, 'triangle', i * .07)); else if (what === 'hit') { this.thud(.4); this.tone(500, 1100, .3, .16, 'sine'); }
    else if (what === 'sheep') { this.thud(.4); for (let i = 0; i < 5; i++) this.tone(430 - i * 12, 380 - i * 12, .09, .2, 'sawtooth', i * .075); } else if (what === 'jump') this.tone(220, 620, .35, .16, 'sine'); else if (what === 'land') this.thud(.5); else if (what === 'crash') { this.thud(1); this.tone(200, 45, .5, .3, 'square'); } else if (what === 'record') [784, 988, 1175, 1568].forEach((f, i) => this.tone(f, f, .22, .22, 'triangle', i * .09));
  }
  stop() { const a = this.a; this.a = null; if (a) { this.all.gain.setTargetAtTime(0, a.currentTime, .05); setTimeout(() => a.close().catch(() => {}), 400); } }
}
