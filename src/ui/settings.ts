/** The rows of the settings page, and the place where the settings are kept between visits. */
import { CAR_IDS } from '../physics/params';
import { DEFAULT_SETTINGS, type Settings } from '../types';
import { clamp } from './format';

const KEY = 'rally1988.settings';

/** Settings of the last visit, or the defaults. The car is no row of the page: the seat in the championship decides about it. Unknown or damaged values are ignored. */
export function loadSettings(): Settings {
  const s: any = { ...DEFAULT_SETTINGS };
  try { const o = JSON.parse(localStorage.getItem(KEY) ?? '{}'); for (const r of ROWS) if (r.key in o && r.valid(o[r.key])) s[r.key] = o[r.key]; if (CAR_IDS.includes(o.car)) s.car = o.car; } catch { /* private window */ }
  return s;
}
export function saveSettings(s: Settings) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } }

interface Base { key: keyof Settings; label: string; help: string; group?: string }
export interface Choice extends Base { kind: 'choice'; options: [value: any, label: string][]; valid(v: any): boolean }
export interface Scale extends Base { kind: 'scale'; min: number; max: number; step: number; text(v: number): string; valid(v: any): boolean }
export type Row = Choice | Scale;

const choice = (key: keyof Settings, label: string, options: [any, string][], help: string, group?: string): Choice => ({ kind: 'choice', key, label, options, help, group, valid: v => options.some(o => o[0] === v) });
const scale = (key: keyof Settings, label: string, min: number, max: number, step: number, text: (v: number) => string, help: string, group?: string): Scale => ({ kind: 'scale', key, label, min, max, step, text, help, group, valid: v => typeof v === 'number' && v >= min && v <= max });
const percent = (v: number) => v < .005 ? 'Off' : Math.round(v * 100) + ' %';

export const ROWS: Row[] = [
  choice('tune', 'Graphics', [['low', 'Low'], ['medium', 'Medium'], ['high', 'High'], ['ultra', 'Ultra']], 'Ultra is the finest. If the picture is not smooth, go down a step.', 'Picture'),
  choice('maxPixels', 'Sharpness', [[1280, '1280 px'], [1600, '1600 px'], [1920, '1920 px'], [2560, '2560 px'], [3840, '3840 px']], 'Longest side of the rendered picture. The first thing to lower on a weak graphics card.'),
  scale('motionBlur', 'Motion blur', 0, 1, .1, percent, 'As in a film: fast things smear.'),
  scale('grain', 'Film grain', 0, 1, .1, percent, 'Grain of the film stock.'),
  scale('fov', 'Field of view', 50, 90, 2, v => v + '°', 'How much you see at once. 66° is the usual.'),
  scale('cameraShake', 'Camera shake', 0, 1, .1, percent, 'The camera is bolted to the roll cage.'),
  choice('gearbox', 'Gearbox', [['auto', 'Automatic'], ['manual', 'Manual']], 'Six gears. Manual: you change them yourself.', 'Driving'),
  scale('steeringHelp', 'Steering help', 0, 1, .1, percent, 'Helps to catch a slide. Off is for wheels and brave people.'),
  choice('units', 'Units', [['km/h', 'km/h'], ['mph', 'mph']], 'Speed and distance.'),
  choice('hud', 'Instruments', [[true, 'On'], [false, 'Off']], 'Off: only the car, the road and the time at the finish.'),
  choice('rate', 'Frame rate', [['off', 'Off'], ['line', 'On'], ['table', 'Details']], 'Frames per second and the time of the graphics card in the corner. Key O.'),
  scale('volume', 'Volume', 0, 1, .1, percent, 'Everything you hear.', 'Sound'),
  scale('engineVolume', 'Engine', 0, 1, .1, percent, 'Engine, turbo, gearbox.'),
  scale('effectsVolume', 'Road and rain', 0, 1, .1, percent, 'Tyres, stones, water, wiper.'),
  scale('voiceVolume', 'Co-driver', 0, 1, .1, percent, 'Reads the corners to you and shares your joy and your fear.'),
];


/** One step to the left or right; choices stop at the ends. */
export function change(s: Settings, r: Row, dir: number): Settings {
  const v: any = s[r.key]; let n: any;
  if (r.kind === 'choice') { const i = r.options.findIndex(o => o[0] === v); n = r.options[clamp(i + dir, 0, r.options.length - 1)][0]; }
  else n = clamp(Math.round((Math.round(v / r.step) + dir) * r.step * 1000) / 1000, r.min, r.max);
  return { ...s, [r.key]: n };
}
