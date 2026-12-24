/** Plan of the stage: start, finish, weather along the road, pace notes. */
import type { Leaves, Sky, Weather } from '../types.ts';
import { LANDS, SKY_SUNS } from '../world/lands.ts';
import { ROAD } from '../world/roads.ts';
import { centrePoint, type Track } from '../world/track.ts';
import { curve } from './mat.ts';

/** Place of the car (its middle) at the start and where the clock stops. Behind the finish 104 m are left to brake. */
export const START = 10, FINISH = 1500;
/** Split times are taken at these fractions of the whole stage (s = 401, 802, 1203). */
export const SPLITS = [.25, .5, .75];

// ---------------------------------------------------------------- weather
/** The film: closed clouds and rain; a first hole in the clouds behind the dark wood (hero shot), a second one, lower and warmer, over the open land at the end, where the rain has stopped. */
const SUN = [[395, 0], [471, .75], [540, 1], [600, 1], [670, 0], [1085, 0], [1175, 1], [1604, 1]] as const;
const RAIN = [[0, .80], [60, .92], [230, .86], [300, .62], [420, .70], [470, .60], [560, .34], [690, .45], [760, .85], [1040, .80], [1130, .42], [1200, .14], [1255, 0], [1604, 0]] as const;
/** Less than in the film (1 to 1.35), so that the colours far away do not turn grey. */
const FOG = [[0, .6], [300, .66], [360, .81], [420, .75], [500, .6], [1604, .6]] as const;
const SKY = [[0, 1], [1604, 1]] as const;
const RAD = Math.PI / 180;
export const newWeather = (): Weather => ({ rain: .8, sun: 0, sunAzimuth: -41 * RAD, sunElevation: 9 * RAD, clear: 0, fog: 1, sky: 1 });
/** Other skies over the same road, for the stages of the season: what becomes of the rain, the sun, the fog and the brightness of the film. The sun can only stand where its shadows are baked: in a clear sky that is one of SKY_SUNS (src/world/lands.ts), on the whole stage. */
/** Light of moon and stars against the sky of the day. Far more than in nature (about a millionth), so that the wood does not sink into black. Below .2 the shaders let the lamps light everything (dark() in outside_light.wgsl). */
const NIGHT = .02;
const SKIES: Record<Sky, { rain: number; sun: number; fog: number; sky: number }> = { film: { rain: 1, sun: 1, fog: 1, sky: 1 }, clear: { rain: 0, sun: 1, fog: .5, sky: 1 }, cloudy: { rain: 0, sun: 0, fog: .8, sky: 1.05 }, rain: { rain: 1.15, sun: 0, fog: 1.1, sky: .9 }, fog: { rain: .1, sun: 0, fog: 2.6, sky: .95 }, dusk: { rain: 0, sun: 0, fog: 1, sky: .4 }, night: { rain: 0, sun: 0, fog: .7, sky: NIGHT } };
/** s = place on the road of the film, also when the stage is driven the other way. */
export function weatherAt(s: number, o: Weather, kind: Sky = 'film', leaves: Leaves = 'bare') {
  // a road with a light of its own: the weather that is baked, or no sun at all and clouds that the shaders draw
  const own = ROAD.light; if (own) { o.clear = o.rain = 0; o.sun = o.sky = 1; o.fog = own.fog; if (kind === 'night') { o.sun = 0; o.sky = NIGHT; } else if (kind === 'rain' || kind === 'fog' || kind === 'cloudy') { const k = SKIES[kind]; o.sun = +!!own.closed; if (kind !== 'cloudy') { o.rain = kind === 'rain' ? .8 : .1; o.sky = k.sky; o.fog = Math.max(own.fog, .5) * k.fog * (kind === 'rain' ? 1.4 : 4); } } o.sunAzimuth = own.azimuth * RAD; o.sunElevation = own.elevation * RAD; return; }
  film(s, o); const k = SKIES[kind]; o.clear = 0; if (kind === 'film') return; o.rain = Math.min(1, (kind === 'rain' ? .45 + .55 * o.rain : o.rain) * k.rain); o.sun *= k.sun; o.fog *= k.fog; o.sky *= k.sky; if (kind === 'clear') { o.clear = o.sun = 1; const [a, e] = SKY_SUNS[LANDS[leaves].sun]; o.sunAzimuth = a * RAD; o.sunElevation = e * RAD; } }
function film(s: number, o: Weather) { const late = s > 850; o.sun = curve(SUN, s); o.rain = curve(RAIN, s); o.fog = curve(FOG, s); o.sky = curve(SKY, s); o.sunAzimuth = (late ? -76.5 : -41) * RAD; o.sunElevation = (late ? 6.9 : 9) * RAD; }

// ---------------------------------------------------------------- pace notes
export interface Note {
  /** where the corner begins and ends */
  s0: number; s1: number;
  /** 1 = hairpin … 6 = nearly flat; 0 = no corner (jump, water) */
  grade: number; side: number; radius: number; text: string;
}
/** Radius below which a corner gets a grade; the same table as the map of the interface (src/ui/map.ts). */
const GRADES = [[52, 1], [70, 2], [92, 3], [135, 4], [205, 5]] as const;
const gradeOf = (r: number) => { for (const [a, g] of GRADES) if (r < a) return g; return 6; };

/** Reads the road like a co-driver: every stretch with a clear bend becomes a corner, graded by its tightest radius. */
export function paceNotes(track: Track): Note[] {
  const P = centrePoint(), ds = 1, n = Math.floor(track.length / ds), k = new Float64Array(n), z = new Float64Array(n), out: Note[] = []; for (let i = 0; i < n; i++) { track.sample(i * ds, P); k[i] = P.curvature; z[i] = track.profile(i * ds); }
  for (let i = 0; i < n;) {
    const limit = 1 / 420; if (Math.abs(k[i]) < limit) { i++; continue; } const side = Math.sign(k[i]); let j = i, turn = 0, top = 0; while (j < n && k[j] * side > limit * .7) { turn += Math.abs(k[j]) * ds; top = Math.max(top, Math.abs(k[j])); j++; }
    if (turn > .10) {
      // begin and end where a third of the tightest curvature is reached
      let a = i, b = j - 1; while (a < b && Math.abs(k[a]) < top / 3) a++; while (b > a && Math.abs(k[b]) < top / 3) b--; const R = 1 / top, grade = gradeOf(R), mean = (p: number, q: number) => { let m = 0, c = 0; for (let e = p; e < q; e++) { m += Math.abs(k[e]); c++; } return m / Math.max(c, 1); };
      let text = grade === 1 ? `hairpin ${side < 0 ? 'left' : 'right'}` : `${grade} ${side < 0 ? 'left' : 'right'}`; if (b - a > 82) text += ' long'; if (mean(a + (b - a) * .6 | 0, b) > 1.25 * mean(a, a + (b - a) * .4 | 0)) text += ' tightens'; else if (mean(a + (b - a) * .6 | 0, b) < .72 * mean(a, a + (b - a) * .4 | 0)) text += ' opens';
      out.push({ s0: a * ds, s1: b * ds, grade, side, radius: R, text });
    } i = j;
  }
  // what else a driver wants to hear
  const jump = track.meta.jump; if (jump) out.push({ s0: jump - 6, s1: jump + 6, grade: 0, side: 0, radius: 0, text: 'jump, stay straight' });
  const over = (s0: number, s1: number) => { let m = 0; for (let s = s0 - 12; s < Math.min(s1, s0 + 25); s += 2) m = Math.max(m, 2 * track.profile(s) - track.profile(s - 14) - track.profile(s + 14)); return m; };
  out.sort((a, b) => a.s0 - b.s0); for (let i = 0; i < out.length; i++) { const c = out[i]; if (!c.grade) continue; if (over(c.s0, c.s1) > .75) c.text += ' over crest'; const q = out[i + 1]; if (q && q.grade && q.s0 - c.s1 < 32) c.text += ` into ${q.grade === 1 ? 'hairpin' : q.grade} ${q.side < 0 ? 'left' : 'right'}`; }
  return out;
}
