/** What grows beside the road in another country or month. There are only the plants of the film; they change their colour, lose their leaves, and in open country most of the trees are missing and the others are low and broad.
 *  The sun of a clear day belongs to it. It can only stand where its shadows are baked: the first sun of the film, or one of the two of pipeline/sun/high.py. `open` has to be the same number there. */
import type { Leaves } from '../types.ts';

/** Trees that stand in the places of the spruces and pines: umbrella pine, olive, umbrella thorn, rain forest (veg/trees.pack). */
export type StandIn = 'pinea' | 'olive' | 'acacia' | 'jungle';

export interface Land {
  /** 0..1: deciduous plants are as `leaf` instead of yellow; share of those that are bare; grass and ferns are straw */ green: number; bare: number; dry: number;
  /** share of trees and bushes that are missing; the others are half as high and half as broad again: 0 or 1 */ open: number; squat: number;
  /** how much needles take the colour of `leaf`; more light from the sky than under the film's trees, 0 = as it is */ needles: number; light: number;
  /** colour of green leaves, brightness about 1 (less where the grass is dark); share of ferns and berries that are missing */ leaf: readonly [number, number, number]; ferns: number;
  /** the sun of a clear sky */ sun: 'low' | 'high' | 'open'; /** missing = spruces and pines */ trees?: StandIn;
}
const OPEN = { open: .75, squat: 1, light: .5, sun: 'open' } as const, FOREST = { open: 0, squat: 0, light: 0 } as const;
export const LANDS: Record<Leaves, Land> = {
  autumn: { ...FOREST, green: 0, bare: 0, dry: 0, needles: 0, leaf: [.64, 1.11, .32], ferns: 0, sun: 'high' },
  green: { ...FOREST, green: 1, bare: 0, dry: .22, needles: 0, leaf: [.77, 1.07, .37], ferns: 0, sun: 'high' },
  bare: { ...FOREST, green: 0, bare: 1, dry: .75, needles: 0, leaf: [.64, 1.11, .32], ferns: 0, sun: 'low' },
  /** Greece in June: dry slopes, low bushes */
  dry: { ...OPEN, green: 1, bare: 0, dry: 1, needles: .75, leaf: [.84, 1.06, .46], ferns: .7, trees: 'olive' },
  /** Portugal in March: half of the trees without leaves, fresh grass between last year's straw */
  spring: { ...FOREST, green: 1, bare: .6, dry: .3, needles: .3, leaf: [.80, 1.05, .38], ferns: .5, sun: 'high', trees: 'pinea' },
  /** Corsica in May */
  maquis: { ...FOREST, green: 1, bare: 0, dry: .2, needles: .5, leaf: [.75, .90, .34], ferns: .4, sun: 'high', trees: 'pinea' },
  /** East Africa at the end of March */
  savanna: { ...OPEN, open: .88, green: 1, bare: 0, dry: .85, needles: 1, leaf: [.90, 1.05, .40], ferns: .9, trees: 'acacia' },
  /** the forest of the Ivory Coast */
  tropic: { ...FOREST, green: 1, bare: 0, dry: 0, needles: .85, leaf: [.75, 1.02, .35], ferns: 0, sun: 'high', trees: 'jungle' },
  /** New Zealand in July: evergreen bush, green grass, brown bracken, a few bare trees */
  south: { ...FOREST, green: .85, bare: .8, dry: .05, needles: .5, leaf: [.53, .84, .35], ferns: 0, sun: 'high' },
  /** the sierras of Córdoba in August: pale grass, hardly a tree */
  pampa: { ...OPEN, open: .88, green: 1, bare: 1, dry: 1, needles: .7, leaf: [.90, 1.03, .56], ferns: .85, trees: 'acacia' },
};

/** azimuth and elevation in degrees */
export const SKY_SUNS = { low: [-41, 9], high: [100, 38], open: [140, 55] } as const;

/** Is there no tree at this place? In squares of 2 m, the same in scatter_cull.wgsl and pipeline/sun/high.cpp. */
export function treeless(x: number, y: number, share: number): boolean {
  let h = (Math.imul(Math.floor(x / 2), 374761393) + Math.imul(Math.floor(y / 2), 668265263)) >>> 0; h = Math.imul(h ^ h >>> 13, 1274126177) >>> 0; return ((h ^ h >>> 16) >>> 8) / 16777216 < share;
}
