/** WGSL text that every shader of the world starts with: uniforms, soft light, sky and fog, materials, sun. */
import frame from './wgsl/frame.wgsl?raw';
import film from './wgsl/ends.wgsl?raw';
import ambient from './wgsl/ambient.wgsl?raw';
import brdf from './wgsl/brdf.wgsl?raw';
import surface from './wgsl/surface.wgsl?raw';
import sun from './wgsl/sun.wgsl?raw';
import light from './wgsl/light.wgsl?raw';
import around from './wgsl/around.wgsl?raw';
import beside from './wgsl/outside_light.wgsl?raw';
import { ROAD } from '../world/roads';

/** The numbers of the road that this page drives. */
const L = ROAD.light, faded = L?.faded;
const f = (x: number) => x.toFixed(10), Q = ROAD.finish, ends = !ROAD.folder ? film : film.replace(/(FINISH_AT = )vec2f\(.*?\)/, `$1vec2f(${f(Q.x)}, ${f(Q.y)})`).replace(/(FINISH_DIR = )vec2f\(.*?\)/, `$1vec2f(${f(Q.tx)}, ${f(Q.ty)})`).replace(/(CLEAR_SKY = )false/, `$1${!!L}`).replace(/(CLOUDS = )vec3f\(0\)/, (all, a) => L?.clouds ? `${a}vec3f(${L.clouds.map(f).join(', ')})` : all).replace(/(CLOSED_SKY = )false/, `$1${!!L?.closed}`).replace(/(GRASS_BETWEEN = )0\.0/, `$1${f(L?.middle ?? 0)}`).replace(/(DRY_GRAVEL = )vec3f\(.*?\)/, (all, a) => L?.gravel ? `${a}vec3f(${L.gravel.map(f).join(', ')})` : all).replace(/(FROZEN = )false/, `$1${!!L?.frozen}`).replace(/(SKY_SEEN = )vec3f\(.*?\)/, (all, a) => L?.seen ? `${a}vec3f(${L.seen.map(f).join(', ')})` : all).replace(/(SHADE_TINT = )vec3f\(.*?\)/, (all, a) => L?.shade ? `${a}vec3f(${L.shade.map(f).join(', ')})` : all).replace(/(MOSS_DRY = )0\.0/, `$1${f(L?.parched ?? 0)}`).replace(/(FADED = )vec3f\(.*?\)(.*?= )0\.0/, (all, a, b) => faded ? `${a}vec3f(${faded.color.map(f).join(', ')})${b}${f(faded.share)}` : all).replace(/(MOSSY = )0\.0/, `$1${f(L?.mossy ?? 0)}`).replace(/(FAR_BAND = )vec2f\(0\)/, (all, a) => L?.far ? `${a}vec2f(${L.far.map(f).join(', ')})` : all).replace(/(SCRUB = )vec4f\(0\)/, (all, a) => L?.scrub ? `${a}vec4f(${L.scrub.map(f).join(', ')})` : all).replace(/(HERBS = )vec4f\(0\)/, (all, a) => L?.herbs ? `${a}vec4f(${L.herbs.map(f).join(', ')})` : all).replace(/(NEEDLES = )vec4f\(0\)/, (all, a) => L?.needles ? `${a}vec4f(${L.needles.map(f).join(', ')})` : all);

export const SHARED = [frame, ends, ambient, brdf, surface, sun, light, beside].join('\n');
/** For road, ditch water, props: uses group 1. */
export const SHARED_GROUND = SHARED + '\n' + around;
