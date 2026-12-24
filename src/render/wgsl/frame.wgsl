// Shared by every shader of the world and the car: uniforms of the frame and of the view, samplers, small helpers.
const PI = 3.14159265359;

struct Frame {
  sunDir: vec3f, sun: f32,              // direction to the sun (world), 0 = closed clouds .. 1
  sunColor: vec3f, sky: f32,            // irradiance of the sun at normal incidence, brightness of the sky (1 = film)
  carPos: vec3f, time: f32,             // car origin in the world, seconds
  carX: vec3f, rain: f32,               // axes of the car space in the world, rain 0..1
  carY: vec3f, way: f32,                 // way: 1, -1 = the stage is driven towards smaller metres of the road
  carZ: vec3f, fog: f32,                // fog density factor, 1 = film
  mirrorPlane: vec4f,                   // plane of the road for the mirrored picture: n, d  (dot(n, world) + d = 0)
  wind: vec3f, frame: u32,              // wind at the plants, m/s; frame counter
  carSD: vec2f, speed: f32, dt: f32,
  lamps: vec4f,                         // head lamps, lamp pod, brake lamps, tail lamps: 0..1
  cover: vec4f,                         // what lies on the stage, 0..1: gravel on the road, snow on the road, snow on the land, dryness. All 0 = the road of the film
  land: vec4f,                          // time of the year and sky, 0..1: green leaves, bare trees, dry grass, clear blue sky. All 0 = the autumn of the film under its clouds
  soil: vec4f,                          // stages of the championship, 0..1: mud, red earth, many stones, ice where the film has puddles
  wood: vec4f,                          // the country (src/world/lands.ts): share of missing trees, how low and broad the others are, how much needles take the colour of `leaf`, more light from the sky
  leaf: vec4f,                          // colour of green leaves, share of missing ferns and berries
}

struct View {
  viewProj: mat4x4f,                    // relative position (world - cam) to clip space, with jitter
  viewProjStill: mat4x4f,               // the same without jitter
  prevViewProj: mat4x4f,                // last frame without jitter, for positions relative to the camera of the last frame
  invViewProj: mat4x4f,                 // clip space (with jitter) to relative position
  cam: vec3f, near: f32,
  camStep: vec3f, kind: f32,            // camera now - camera of the last frame; 0 = main, 1 = mirror, 2 = cube, 3 = shadow
  right: vec3f, tanX: f32,
  up: vec3f, tanY: f32,
  forward: vec3f, lodScale: f32,        // LOD distances are multiplied with this
  size: vec4f,                          // width, height, 1 / width, 1 / height
  jitter: vec4f,                        // shift of this frame in uv, shift of the last frame
  planes: array<vec4f, 6>,              // frustum in relative space, inside: dot(p.xyz, rel) + p.w > 0
  mirrorClip: vec4f,                    // world plane, geometry below it is cut in the mirror (0 = off)
}

@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var<uniform> V: View;
@group(0) @binding(2) var linearClamp: sampler;
@group(0) @binding(3) var linearRepeat: sampler;
@group(0) @binding(4) var shadowCompare: sampler_comparison;
@group(0) @binding(5) var blueNoise: texture_2d<f32>;

fn sat(x: f32) -> f32 { return clamp(x, 0.0, 1.0); }
fn sq(x: f32) -> f32 { return x * x; }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }
fn srgb_to_linear(c: vec3f) -> vec3f { return select(pow((c + .055) / 1.055, vec3f(2.4)), c / 12.92, c <= vec3f(.04045)); }

/** Colour of leaves and grass in another time of the year than the autumn of the film. Only what is yellow, red or brown changes, needles stay. grass: 1 for what grows on the ground (it dries out), 0 for trees. */
fn seasonal(c: vec3f, grass: f32) -> vec3f {
  let l = lum(c); let warm = smoothstep(.72, 1.10, c.r / max(c.g, 1e-4)); let turned = mix(c, F.leaf.rgb * (l * .68), F.land.x * warm); let green = mix(turned, lum(turned) * vec3f(1.02, 1, .82), .32 * F.land.x + .10 * grass);     // measured in photographs of road sides: summer greens are duller than one thinks
  return mix(green, vec3f(1.20, .99, .62) * (l * .78), F.land.z * grass * .85);
}

/** Needles are a dull olive in every photograph of a wood, not emerald (measured: 52, 58, 46 of 255). Needles and moss in a country where the wood is not dark and bluish. */
fn needles(own: vec3f) -> vec3f { let c = mix(own, vec3f(1.16, 1.0, .66) * (lum(own) * 1.12), .62); return mix(c, F.leaf.rgb * (lum(c) * (1 + .5 * F.wood.y)), F.wood.z); }
/** Is there no tree at this place? In squares of 2 m, the same in src/world/lands.ts. */
fn treeless(p: vec2f) -> bool { if (F.wood.x <= 0) { return false; } let q = bitcast<vec2u>(vec2i(floor(p / 2))); var h = q.x * 374761393u + q.y * 668265263u; h = (h ^ (h >> 13u)) * 1274126177u; return f32((h ^ (h >> 16u)) >> 8u) / 16777216.0 < F.wood.x; }

/** Red earth instead of brown, just as bright. */
fn redden(c: vec3f, k: f32) -> vec3f { return mix(c, vec3f(1.95, .77, .32) * lum(c), .85 * k * F.soil.y); }

fn oct_decode(e: vec2f) -> vec3f { var n = vec3f(e, 1.0 - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.0); n.x += select(t, -t, n.x >= 0); n.y += select(t, -t, n.y >= 0); return normalize(n); }

/** Four blue noise values for a pixel, another set in every frame. */
fn noise4(pix: vec2f, frame: u32) -> vec4f { let n = textureLoad(blueNoise, vec2u(pix) & vec2u(127), 0); return fract(n + f32(frame & 63u) * vec4f(.61803399, .75487767, .56984029, .8191725)); }
fn hash1(p: u32) -> f32 { var x = p * 747796405u + 2891336453u; x = ((x >> ((x >> 28u) + 4u)) ^ x) * 277803737u; return f32((x >> 22u) ^ x) / 4294967295.0; }
fn hash_u(p: u32) -> u32 { var x = p * 747796405u + 2891336453u; x = ((x >> ((x >> 28u) + 4u)) ^ x) * 277803737u; return (x >> 22u) ^ x; }

/** Relative position of a pixel (uv, reversed depth). */
fn rel_from_depth(uv: vec2f, z: f32) -> vec3f { let p = V.invViewProj * vec4f(uv.x * 2 - 1, 1 - uv.y * 2, z, 1); return p.xyz / p.w; }
/** Direction of the ray through a pixel. */
fn ray_dir(uv: vec2f) -> vec3f { return normalize(V.forward + V.right * (uv.x * 2 - 1) * V.tanX + V.up * (1 - uv.y * 2) * V.tanY); }
