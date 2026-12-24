/** Numbers of the car "VARG R4". Mass, springs, dampers, bars, tyre and gear speeds come from the simulation of the film (drive.py, hardpoints.py); what the film did not need (tyre curves, engine, differentials) is chosen to fit them. */

import type { CarId } from '../types.ts';

export const G = 9.81;
/** Physics steps per second. */
export const HZ = 480;
export const DT = 1 / HZ;

export interface GripSet {
  /** friction at the design load */
  mu: number;
  /** slip at the peak: along (ratio) and across (tangent of the slip angle) */
  peakX: number; peakY: number;
  /** shape: the higher, the more grip is lost beyond the peak (1.0 none, 1.5 a third) */
  shape: number;
  /** rolling resistance as a share of the load */
  roll: number;
}

export const CAR = {
  // ---- masses. The body swings on the springs, a corner = wheel, hub, brake and half of the links
  bodyMass: 1090, cornerMass: 32,
  /** moments of inertia of the whole car about its centre of mass, kg m²: pitch (about X), roll (about Y), yaw (about Z) */
  Ipitch: 1700, Iroll: 500, Iyaw: 1950,
  /** centre of mass in car space: a little in front of the middle, height above the ground */
  cgY: .05, cgZ: .48,
  wheelbase: 2.46, trackHalf: .78, yFront: 1.23, yRear: -1.23,
  tyreR: .325, tyreW: .205,

  // ---- suspension, per wheel: front, rear
  spring: [34e3, 33e3], damperBump: [1500, 1450], damperRebound: [2900, 2800],
  /** deep in the travel the dampers get harder, by this share, and rubber stops and tyres give back only a part of the push: a car that lands from a jump stays down */
  bumpDeep: 6.5, reboundDeep: 1, stopReturn: .15, tyreReturn: .2,
  /** anti-roll bars, N per metre of difference between left and right */
  bar: [500, 0],
  /** free travel up and down before the rubber stops work, and their stiffness */
  bumpStop: .09, droopStop: .095, bumpRate: 420e3, bumpDamp: 6000, droopRate: 90e3,
  /** tyre as a vertical spring; close to the rim it gets hard */
  tyreRate: 205e3, tyreDamp: 550, rimGap: .085, rimRate: 700e3,
  /** nothing below a wheel pushes harder than this, N */
  loadMax: 34e3,

  // ---- tyres
  /** friction falls with the load: mu · (1 − loadFade · (load / loadRef − 1)) */
  loadRef: 3000, loadFade: .075,
  /** metres that a tyre has to roll until its force follows */
  relaxX: .12, relaxY: .32,
  wheelInertia: 1.15,
  /** grass, moss and mud against a wheel beside the road, N per m/s */
  brush: 48,
  tarmac: { mu: .95, peakX: .105, peakY: .170, shape: 1.37, roll: .014 } as GripSet,
  dirt: { mu: .74, peakX: .20, peakY: .26, shape: 1.18, roll: .040 } as GripSet,
  soft: { mu: .60, peakX: .28, peakY: .32, shape: 1.10, roll: .120 } as GripSet,

  /** grip of the rear tyres against the front ones */
  rearGrip: .94,

  // ---- engine: five cylinders, 2.1 litres, turbo
  idle: 1050, limiter: 8180, engineInertia: .17,
  /** full load at full boost, N m, every 1000 rpm from 0 */
  torque: [0, 110, 175, 270, 372, 408, 400, 368, 318, 210],
  /** share of the torque without boost */
  noBoost: .50,
  /** for the sound and the dials: number of cylinders, whether a turbo feeds them (without one noBoost is 1), and whether they lie flat */
  cylinders: 5, turbo: true, flat: false, inline: false,
  frictionA: 14, frictionB: .0062,

  // ---- drive
  /** speed at 8200 rpm in the gears 1 … 6, m/s; reverse */
  top: [11.5, 16.5, 21.6, 27.0, 33.0, 40.0], topReverse: 10.5,
  /** change of gear, s. Up: the lever leaves the gear (`neutral`), the next one is in (`gear`), full power again (`cut`); down: next one in, clutch closed. `lift` = the driver takes his foot off and shifts by hand, no cut of the spark */
  change: { cut: .078, neutral: .014, gear: .034, down: .085, end: .165, lift: false },
  /** losses between crankshaft and wheels */
  efficiency: .88,
  clutchTorque: 760,
  /** share of the torque that goes to the front axle */
  frontShare: .28,
  /** differentials: locking torque without load, share of the axle torque added to it, and what a difference of speed adds (N m per rad/s) */
  centre: { preload: 30, ramp: .10, viscous: 9 }, front: { preload: 15, ramp: .15, viscous: 4 }, rear: { preload: 30, ramp: .30, viscous: 8 },

  // ---- brakes, N m per wheel at full pedal
  brakeFront: 2200, brakeRear: 1750, handbrakeRear: 2800,

  // ---- air: 0.5 · density · area · coefficient
  drag: .56, liftFront: .10, liftRear: .24, airY: .1, airZ: .62,

  // ---- steering
  /** largest angle of the front wheels, rad, and how the steering wheel follows: 9 : 1 around the middle, quicker towards the lock (the hands never leave the rim) */
  steerMax: .60, steerRatio: 9, steerWheelMax: 108,
  /** inner wheel turns further (share of the ideal) */
  ackermann: .35,

  /** body for collisions: half width, nose, tail (car space) */
  halfW: .89, nose: 2.0, tail: -1.83,
};
export type CarParams = typeof CAR;

/** What the cars of the eighties have of their own; everything else is that of the VARG. Displacement, power and mass are those of the works cars as published; shape of the torque, springs, differentials and brakes are chosen.
 * `top` counts at 8200 rpm for every car, so an engine with a lower limiter gets higher numbers for the same road speed. `top` has one entry per gear. */
/** Shifting by hand through an H gate. The best drivers of the time needed about a fifth of a second. */
const LEVER = { cut: .20, neutral: .045, gear: .155, down: .155, end: .25, lift: true };
const NONE = { preload: 0, ramp: 0, viscous: 0 };
/** Driven by two wheels only: the whole torque on one axle, nothing couples the other one to it, and the lock is a gentle one. */
const REAR = { frontShare: 0, centre: NONE, rear: { preload: 40, ramp: .30, viscous: 8 } }, FRONT = { frontShare: 1, centre: NONE, front: { preload: 25, ramp: .16, viscous: 5 }, cgY: .22 };
/** A car of the field by its mass on the start line (kg); inertia grows with the mass and the length. */
const car = (mass: number, p: Partial<CarParams> & { nose: number; tail: number }): Partial<CarParams> => { const body = mass - 4 * CAR.cornerMass, k = body / 992 * ((p.nose - p.tail) / 3.86) ** 1.3; return { bodyMass: body, Ipitch: Math.round(1560 * k), Iyaw: Math.round(1800 * k), Iroll: Math.round(460 * body / 992), cgY: .10, cgZ: .47, change: LEVER, ...p }; };
/** Distance of the axles as on the real car, m; the middle between them stays where it is. */
const axles = (m: number) => ({ wheelbase: m, yFront: m / 2, yRear: -m / 2 });
const OTHERS: Record<Exclude<CarId, 'varg'>, Partial<CarParams>> = {
  // Lancia Delta HF Integrale, Group A 1988: four cylinders, 1995 cm³, turbo, about 280 hp at 6500 rpm, 380 N m at 4000, 1120 kg
  delta: {
    bodyMass: 992, Ipitch: 1560, Iroll: 460, Iyaw: 1800, cgY: .08, cgZ: .47, limiter: 7500, engineInertia: .16, torque: [0, 95, 165, 285, 380, 368, 330, 290, 205, 100], noBoost: .54,
    top: [12.0, 17.2, 22.6, 29.0, 37.2, 48.7], topReverse: 11, frontShare: .47, halfW: .895, nose: 2.01, tail: -1.85, cylinders: 4, change: LEVER,
  },
  // Audi quattro of the works team, 1983: five cylinders, 2.1 litres, turbo, about 340 hp, a little over 1100 kg, five gears, drive shared 50 : 50, long and heavy at the front
  quattro: {
    ...axles(2.524),
    bodyMass: 1000, Ipitch: 1800, Iroll: 470, Iyaw: 2120, cgY: .17, cgZ: .47, limiter: 7800, torque: [0, 105, 170, 270, 430, 425, 398, 345, 270, 150], noBoost: .44,
    top: [12.4, 18.6, 25.9, 35.1, 47.6], frontShare: .50, halfW: .89, nose: 2.16, tail: -2.25, change: LEVER,
  },
  // Audi Coupé Quattro, Group A 1988: five cylinders, 2226 cm³, no turbo, about 200 hp, 267 N m, five gears. Figures of the works cars of 1987
  coupe: {
    ...axles(2.524),
    bodyMass: 1010, Ipitch: 1800, Iroll: 465, Iyaw: 2120, cgY: .16, cgZ: .47, limiter: 7500, engineInertia: .15, torque: [0, 115, 165, 212, 247, 267, 237, 200, 150, 80], noBoost: 1, turbo: false,
    top: [12.2, 17.8, 24.3, 32.5, 44.1], frontShare: .50, halfW: .86, nose: 2.14, tail: -2.22, change: LEVER,
  },
  // Lancia Delta HF 4WD, Group A 1987 and the first two rallies of 1988: eight valves less, narrower body and tyres, more drive to the front
  hf4wd: car(1130, { limiter: 7300, engineInertia: .16, torque: [0, 95, 165, 285, 365, 350, 310, 262, 185, 90], noBoost: .54, top: [12.0, 18.0, 25.4, 34.8, 48.7], frontShare: .56, cgY: .10, halfW: .885, nose: 2.01, tail: -1.85, cylinders: 4 }),
  // Ford Sierra RS Cosworth, Group A 1988: 1993 cm³, turbo, about 300 hp, rear wheels only
  sierra: car(1180, { ...axles(2.608), limiter: 7300, torque: [0, 90, 160, 270, 370, 390, 355, 290, 200, 100], noBoost: .46, top: [13.0, 19.0, 26.3, 35.8, 48.7], ...REAR, cgY: .02, halfW: .893, nose: 2.21, tail: -2.28, cylinders: 4 }),
  // Ford Sierra XR4x4, Group A 1988 (Sweden, New Zealand): V6, 2.8 litres, no turbo, about 220 hp and 276 N m, 34 : 66 as on the road car
  xr4x4: car(1200, { ...axles(2.608), limiter: 6800, engineInertia: .17, torque: [0, 175, 215, 250, 276, 276, 260, 200, 120, 60], noBoost: 1, turbo: false, top: [13.4, 19.6, 27.1, 36.8, 49.9], frontShare: .34, cgY: .10, halfW: .888, nose: 2.21, tail: -2.28, cylinders: 6 }),
  // BMW M3 (E30), Group A 1988: 2302 cm³, no turbo, about 285 hp at 8000, rear wheels only
  m3: car(1060, { ...axles(2.562), limiter: 8500, engineInertia: .12, torque: [0, 110, 165, 205, 235, 255, 262, 262, 250, 215], noBoost: 1, turbo: false, top: [11.8, 17.4, 24.1, 32.3, 43.5], ...REAR, cgY: .0, halfW: .897, nose: 2.12, tail: -2.20, cylinders: 4 }),
  // Mazda 323 4WD, Group A 1988: 1597 cm³, turbo, about 250 hp, 50 : 50
  mazda: car(1100, { ...axles(2.4), limiter: 7800, engineInertia: .13, torque: [0, 80, 140, 225, 300, 310, 285, 250, 185, 90], noBoost: .46, top: [12.0, 17.6, 24.9, 34.2, 46.4], frontShare: .50, halfW: .887, nose: 2.04, tail: -1.87, cylinders: 4 }),
  // Toyota Celica GT-Four (ST165), Group A 1988: 1998 cm³, turbo, 295 hp, 380 N m, six gears, 50 : 50, 1100 kg
  celica: car(1100, { ...axles(2.525), limiter: 7500, torque: [0, 98, 172, 292, 380, 376, 343, 292, 205, 100], noBoost: .50, top: [12.4, 17.6, 23.0, 29.4, 37.7, 49.2], frontShare: .50, cgY: .14, halfW: .885, nose: 2.24, tail: -2.15, cylinders: 4 }),
  // Toyota Supra Turbo (A70), Group A, until the Celica came in May 1988: 2954 cm³ in six cylinders, turbo, about 295 hp, rear wheels only, the heaviest of all
  supra: car(1350, { ...axles(2.595), limiter: 6900, engineInertia: .19, torque: [0, 130, 210, 340, 420, 410, 350, 280, 190, 100], noBoost: .54, top: [13.4, 19.6, 26.9, 36.4, 49.3], ...REAR, cgY: .08, halfW: .887, nose: 2.29, tail: -2.28, cylinders: 6, inline: true }),
  // Volkswagen Golf GTI 16V, Group A 1988: 1781 cm³, no turbo, about 185 hp, front wheels only
  golf: car(930, { ...axles(2.475), limiter: 7900, engineInertia: .11, torque: [0, 80, 115, 145, 165, 178, 184, 182, 165, 120], noBoost: 1, turbo: false, top: [12.6, 18.0, 24.9, 33.6, 44.8], ...FRONT, halfW: .888, nose: 2.02, tail: -1.86, cylinders: 4 }),
  // Opel Kadett GSI 16V, Group A 1988: 1998 cm³, no turbo, about 205 hp, front wheels only
  kadett: car(960, { ...axles(2.52), limiter: 7800, engineInertia: .12, torque: [0, 95, 130, 165, 190, 205, 212, 205, 180, 130], noBoost: 1, turbo: false, top: [11.6, 16.8, 22.6, 30.2, 40.6], ...FRONT, halfW: .885, nose: 2.01, tail: -1.95, cylinders: 4 }),
  // Renault 11 Turbo, Group A 1988: 1397 cm³, turbo, about 185 hp, front wheels only
  renault: car(930, { ...axles(2.483), limiter: 6900, engineInertia: .11, torque: [0, 70, 120, 200, 245, 240, 215, 180, 130, 70], noBoost: .44, top: [12.6, 18.4, 25.1, 33.6, 45.2], ...FRONT, halfW: .888, nose: 2.04, tail: -1.90, cylinders: 4 }),
  // Nissan 200SX (S12), Group A 1988: V6, 2960 cm³, no turbo, about 230 hp, rear wheels only
  nissan: car(1170, { ...axles(2.425), limiter: 7200, engineInertia: .17, torque: [0, 160, 205, 235, 255, 265, 262, 230, 180, 110], noBoost: 1, turbo: false, top: [12.6, 18.4, 25.3, 34.0, 45.9], ...REAR, cgY: .06, halfW: .888, nose: 2.18, tail: -2.25, cylinders: 6 }),
  // Subaru RX Turbo, Group A 1988: flat four, 1781 cm³, turbo, about 200 hp, 50 : 50
  subaru: car(1130, { ...axles(2.465), limiter: 7000, engineInertia: .13, torque: [0, 80, 140, 215, 255, 255, 235, 195, 140, 80], noBoost: .48, top: [13.0, 19.4, 27.5, 37.9, 51.0], frontShare: .50, cgY: .15, halfW: .886, nose: 2.13, tail: -2.21, cylinders: 4, flat: true }),
};
/** The car that was chosen last. */
export let chosen: CarId = 'varg';
const FIRST: CarParams = { ...CAR };
export const CAR_IDS: readonly CarId[] = ['delta', 'hf4wd', 'coupe', 'sierra', 'xr4x4', 'm3', 'mazda', 'celica', 'supra', 'golf', 'kadett', 'renault', 'nissan', 'subaru', 'quattro'];
/** Choose the car. Call it before a Car, Track fingerprint or Game is made: they read CAR once. */
export const CARS_OF = OTHERS;
export function useCar(id: CarId) { chosen = id; Object.assign(CAR, FIRST, id === 'varg' ? {} : OTHERS[id]); }

/** Mouth of the exhaust in car space, where flames, sparks and vapour come out: measured on the bodies. */
const PIPES: Partial<Record<CarId, readonly [number, number, number]>> = { delta: [-.517, -1.73, .381], hf4wd: [-.517, -1.73, .381], coupe: [-.398, -2.19, .401], quattro: [-.398, -2.19, .401], m3: [-.432, -2.19, .287], sierra: [-.42, -2.21, .30], xr4x4: [-.42, -2.16, .30], mazda: [-.42, -1.88, .29], celica: [-.42, -2.05, .29], supra: [-.42, -2.23, .29], golf: [-.42, -1.85, .27], kadett: [-.38, -1.87, .29], renault: [-.42, -1.83, .29], nissan: [-.42, -2.26, .29], subaru: [-.42, -2.18, .29] };
export const pipe = () => PIPES[chosen] ?? [.4125, -1.99, .33];

/** The chosen car with another engine: `power` = its torque compared with the usual one. The Delta HF 4WD of the first rallies of 1988 had about 250 hp, the Integrale about 280. */
export const tuned = (power = 1): CarParams => power === 1 ? CAR : { ...CAR, torque: CAR.torque.map(t => t * power) };

/** Hands and feet of the driver, see driver.ts. "help" below is the steering help of the settings, 0 … 1. */
export const HANDS = {
  // ---- a key becomes a turn of the hands: seconds from nothing to full (slow and fast car), back to nothing, from one side to the other (per half)
  press: .19, pressFast: .15, release: .10, over: .10,
  /** full key: slip of the front tyres, as a share of their best slip */
  slip: 1.25,
  /** tail out: from this slip angle of the rear axle on (rad; less help allows more, a key into the slide too) the hands steer against it, rad per rad */
  catchFrom: .12, catchFree: .11, dare: .23, catch: .55, catchHelp: .3,
  /** a key against the slide, or none any more, brings the tail back within about so many seconds. Shares of the side force of the front tyres: against the push of the rear ones, per rad/s of wrong turning speed, and the most that helps the tail back while no key is pressed */
  back: .8, hold: .9, meet: 1.8, push: .75,
  /** without a key the hands calm the turning of the car, rad per rad/s, and what the help adds */
  calm: .12, calmHelp: 1.1,
  /** the car follows the road by itself a little while no key is pressed: share of the side force that the road needs; the hands turn the car back to the road at most as fast as with so many g */
  road: .95, lane: 2,
  /** fastest movement of the front wheels, rad/s, and how directly they follow, s */
  rate: 4.6, lag: .024,
  /** how much of the wheelspin the help takes away, and how much less while a steering key is pressed; how much more a rear wheel may lock then. A stab of the brake lets the tail come round; a foot that stays on the brake for longer than `stab` seconds does not: `sure` = how much of `dare` it takes away */
  spinHelp: .8, spinTurn: .85, lockTurn: .5, stab: .3, sure: 1,
  // ---- pedals: seconds from nothing to full and back
  gas: .12, gasOff: .06, brake: .12, brakeOff: .06,
};
export type HandParams = typeof HANDS;

/** Steering wheel in degrees for an angle of the front wheels, and back. */
export function wheelDegrees(steer: number, p: CarParams = CAR): number {
  const x = Math.min(1, Math.abs(steer) / p.steerMax), k = p.steerRatio * (p.steerMax * 180 / Math.PI) / p.steerWheelMax;
  return Math.sign(steer) * p.steerWheelMax * (1 - (1 - x) ** k);
}
