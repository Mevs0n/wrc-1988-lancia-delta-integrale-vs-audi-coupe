// Shading of plants (light per vertex), bark and stone (per pixel) and impostors.
struct Imp { rect: vec4f, lo: vec3f, page: f32, size: vec3f, azimuth0: f32, center: vec3f, radius: f32 }
@group(2) @binding(0) var barkBase: texture_2d_array<f32>;
@group(2) @binding(1) var barkNormal: texture_2d_array<f32>;
@group(2) @binding(2) var impBase: texture_2d_array<f32>;
@group(2) @binding(3) var impNormal: texture_2d_array<f32>;
@group(2) @binding(4) var impLight: texture_2d_array<f32>;
@group(2) @binding(5) var<storage, read> imps: array<Imp>;
@group(2) @binding(6) var twigBase: texture_2d<f32>;                         // photographed twigs (pipeline/photo/twigs.py): colour relative to the mean of the leaves * .4, alpha
@group(2) @binding(7) var twigNormal: texture_2d<f32>;                       // normal x, y, translucency, light that the neighbours leave

const LEAF_TINT = vec3f(1.45, 1.38, .80);                                   // light that comes through a leaf is yellower
/** Second layer of the bark and stone pictures: birch trunks turn black at the foot, stones and logs carry moss. */
const SECOND = array<u32, 8>(6, 2, 2, 4, 4, 6, 6, 6);
const RATIO = array<vec2f, 8>(vec2f(1.1, 1.24), vec2f(1), vec2f(1), vec2f(1), vec2f(1), vec2f(3.64), vec2f(1), vec2f(1.2));

/** The sun on plants, measured in the sunny frames of the film (495 and 528): neighbouring leaves pass it on to each other, more in a carpet of small plants (SUN_LOW) than in a tree (SUN_HIGH). In the carpet it hardly matters where one leaf looks (SUN_WRAP), and its gloss is SUN_GLOSS times stronger. */
/** Not even dead grass or a dry leaf throws back more of the light than this. */
const DRY_LEAF = .24; const SUN_LOW = 2.3; const SUN_HIGH = 1.3; const SUN_WRAP = 0.3; const SUN_GLOSS = .6;
/** Leaves of trees and bushes in the sun, measured in photographs (sRGB 100, 120, 60 where the ground beside them has 150, 150, 90): the crown is lit as a whole (`broad`), so less light goes round between the leaves. */
const CROWN_SUN = .72;
fn sun_gain(low: f32) -> f32 { return mix(mix(SUN_HIGH, SUN_LOW, low), mix(1, 1.5, low), evening()); }

/** A leaf has two sides: the viewer sees the light on the side that looks at him, and what comes through from the other one. The change from one side to the other is soft, because one vertex stands for several leaves.
    Colour, sky visibility and translucency of the plants are fitted to renders of the film with exactly these formulas (pipeline/veg/build.py, shader()): changes here must go there too. */
fn leaf_light(albedo: vec3f, n: vec3f, rel: vec3f, sd: vec2f, height: f32, vis: f32, trans: f32, rough: f32, low: f32) -> vec3f {
  var sun = 0.0; if (F.sun > 0) { sun = sun_visible_vertex(rel) * F.sun * vis * wood_dark(sd.y, height); } return leaf_shade(albedo, n, rel, soft_fetch(sd, height), vis, trans, rough, low, sun);
}
fn leaf_shade(albedo: vec3f, n: vec3f, rel: vec3f, s: Soft, vis: f32, trans: f32, rough: f32, low: f32, sun: f32) -> vec3f {
  let v = normalize(-rel); let d = dot(n, v); let r = 2 * d * n - v; let zz = vec2f(n.z * n.z, r.z * r.z) - .3333; let tint = vec3f(s.tint.x, 0, s.tint.y);
  let k = dot(s.g.xyz, n); let m = 1 + s.g.w * zz.x; let one = max(m + k, .15) * (1 + tint * n.z); let two = max(m - k, .15) * (1 - tint * n.z); let front = mix(two, one, sat(.5 + 2.5 * d)); let back = one + two - front;
  let NoV = max(abs(d), .05); let eb = env_brdf(rough, NoV); let body = albedo * (1 - trans); let through = albedo * LEAF_TINT * trans;
  let own = select(vis, mix(vis, 1.0, .22), CLEAR_SKY) * beside_sky(rel); let e0 = s.e * own; let lamps = beside_lamps(rel, n, 1) * vis; var c = e0 * (body * front + through * back) + lamps * (body + through); var g = e0 * (1 + tint * r.z) * (max(1 + dot(s.g.xyz, r) + s.g.w * zz.y, .15) * (.034 * eb.x + eb.y) * .85);
  if (sun > 0) {
    let l = F.sunDir; let q = select(-1.0, 1.0, d >= 0); let NoL = dot(n, l) * q; let e = F.sunColor * sun;
    let w = SUN_WRAP * low; let a = max(vec2f(NoL, -NoL), vec2f(0)) * (1 - w) + w * .5; c += e * (sun_gain(low) / PI) * (body * a.x + through * a.y);
    if (NoL > 0) { let h = normalize(l + v); g += e * (NoL * mix(1.0, SUN_GLOSS, low) * fresnel1(.034, sat(dot(v, h))) * ggx(sat(dot(n, h) * q), NoL, NoV, max(rough, .3))); }
  }
  return c + g;
}

/** Snow on what looks up: share of a surface with this normal. What is left of leaves and grass in winter has little colour. */
const SNOW = vec3f(.58, .61, .65);
/** Frost lies on what is low; needles high up stay green until there is real snow. */
fn snowed(c: vec3f, n: vec3f, most: f32) -> vec3f { if (F.cover.z <= 0) { return c; } let k = select(F.cover.z, F.cover.z * F.cover.z, most < .7); return mix(mix(c, lum(c) * vec3f(1.05, 1, .92), .82 * k), SNOW, k * most * smoothstep(-.05, .75, n.z)); }

/** The far west of America: the slim trees between the firs are alders, darker than birches and with grey trunks full of moss. */
const ALDER = MOSSY > .6 && MOSSY < .8;
/** What the year does to a plant. grows (Variant.grows, set by scatter.ts): 1 = loses its leaves, 2 = a fallen leaf, 3 = grass and heather, 4 = needles, 5 = ferns and berries, 6 = moss, 7 = a beech in the colour of one day (pipeline/tracks), 8 = a tree of the south, green all the year, 10 = a birch in the colour of one day, 11 = a bush and 12 = grass on a road of its own (Road.light.scrub, .herbs), 13 = a fern that is green all the year, 0 = the rest. */
fn dressed(own: vec3f, grows: f32) -> vec3f { let c = select(own, own / (1 + 3.0 * max(lum(own) - .08, 0.0)), grows == 1); let low = grows == 3 || grows == 5; if (SCRUB.w > 0 && (grows == 11 || grows == 7)) { let l = lum(c); return mix(c, l * SCRUB.rgb, SCRUB.w) / (1 + 3.0 * max(l - .08, 0.0)); } if (SCRUB.w > 0 && grows == 2) { return lum(c) * vec3f(1.30, .97, .60) * .6; } if (HERBS.w > 0 && grows == 12) { return mix(c, lum(c) * HERBS.rgb, HERBS.w); } if (grows == 4) { if (NEEDLES.w > 0) { return mix(c, lum(c) * NEEDLES.rgb, NEEDLES.w); } if (SCRUB.w > 0) { return mix(c, lum(c) * vec3f(.84, 1.07, .58), .55); } return needles(c); } if (grows == 8 || grows == 14) { return c; } if (grows == 10) { let l = lum(c); return mix(c, l * vec3f(.80, 1.06, .38), .86) * select(1.0, .85, ALDER) / (1 + 4.2 * max(l - .08, 0.0)); } if (grows == 13) { return mix(c, lum(c) * vec3f(.76, 1.07, .42), .92); } if (grows == 7) { return mix(c, lum(c) * vec3f(1.10, 1, .50), .55); } if (all(F.land.xyz == vec3f(0))) { return mix(c, lum(c) * vec3f(1.16, 1, .60), select(select(0.0, .27, grows == 1), select(.5, .28, grows == 5), low)) * select(1.0, .70, grows == 5); } if (grows == 2) { return mix(c, lum(c) * vec3f(1.45, .95, .55) * .55, max(F.land.x, F.land.y)); } if (grows == 6) { return mix(needles(c), lum(c) * vec3f(1.28, 1.0, .52), max(select(0.0, .9, F.wood.x > 0), .6 * F.wood.z)); } return seasonal(c, select(0.0, select(1.0, .25, grows == 5 && F.land.z < .5), low)); }       // ferns stay fresh while the grass dries out
/** Leaves that are not there: those of bare trees, and most of the fallen ones in summer and under snow. */
fn gone(id: u32, grows: f32) -> bool { if (grows == 5 && MOSS_DRY > .7) { return true; } if (grows == 1) { return hash1(id * 11u + 5u) < F.land.y; } return grows == 2 && (F.cover.z > .5 || ((F.land.x > .5 || SCRUB.w > 0) && hash1(id * 3u + 7u) > .12)); }

struct LeafOut { @builtin(position) pos: vec4f, @location(0) color: vec3f, @location(1) cover: f32 }
@vertex fn leaf_vertex(v: VegIn) -> LeafOut {
  var p = place(v); var o: LeafOut; o.cover = 1;
  // a bare twig (pipeline/tracks/birch.py): a line with a direction instead of a normal and half its width in uv (y = -1). Never thinner than a pixel, else it falls apart into dashes; what it is thinner than that, it covers less (not much less: the smoothing over time takes what shows in every third frame for noise and wipes it out)
  if (v.uv.y < 0 && variants[p.variant].grows == 1) { let to = normalize(p.rel); let side = normalize(cross(p.normal, to) + vec3f(1e-5, 0, 0)); let half = abs(v.uv.x) * p.scale; let pixel = select(0.0, 0.9 * V.tanY * V.size.w * length(p.rel), V.kind == 0); let w = max(half, pixel); o.cover = mix(.70, 1.0, half / w); p.rel += side * (sign(v.uv.x) * w); p.normal = normalize(cross(side, p.normal) * .6 * -sign(dot(cross(side, p.normal), to) + 1e-6) + vec3f(0, 0, .4)); }
  o.pos = V.viewProj * vec4f(p.rel, 1);
  let T = variants[p.variant]; if (gone(p.id, T.grows)) { o.pos = vec4f(0, 0, -1, 1); return o; } let low = select(0.0, 1.0, T.height < 1.3); if (T.grows == 0 && T.height < .25) { o.pos = vec4f(0, 0, -1, 1); return o; } var own = srgb_to_linear(v.color.rgb) * vary(p.id, T);      // the sticks on the ground are smooth pipes: left out
  if ((T.grows == 1 || T.grows == 10 || T.grows == 13) && v.light.y < .004) { own = min(lum(own), .09) * vec3f(1.12, .98, .84); }                                                                        // the thin wood of bushes and young trees
  let base = snowed(dressed(own, select(T.grows, 0.0, (T.grows == 1 || T.grows == 10 || T.grows == 13) && v.light.y < .004)) * shot_tone(mix(.5, 1, low)), p.normal, mix(.62, .92, low)); o.color = leaf_light(base, p.normal, p.rel, p.sd, p.height, v.light.x, v.light.y, v.color.a, low); if (v.uv.y < 0 && T.grows == 1) { o.color *= .50; }      // thin wood against the sky is dark, also under frost
  return o;
}
@fragment fn leaf_fragment(i: LeafOut) -> @location(0) vec4f { if (i.cover < .98 && noise4(i.pos.xy, F.frame + 9).x > i.cover) { discard; } return vec4f(i.color, 1); }

/** Twigs from photographs: a card carries the colour, the visibility and the translucency of the leaves it stands for, the picture their shape and relief. */
struct CardOut { @builtin(position) pos: vec4f, @location(0) color: vec3f, @location(1) rel: vec3f, @location(2) normal: vec3f, @location(3) uv: vec2f, @location(4) light: vec4f, @location(5) e: vec3f, @location(6) g: vec4f, @location(7) tint: vec3f }
@vertex fn card_vertex(v: VegIn) -> CardOut {
  var p = place(v); var o: CardOut; let T = variants[p.variant]; if (T.grows == 3) { p.rel.z -= min(.06, .15 * T.height); }      // on a slope the lower half of a tuft would hang in the air
  if (gone(p.id, T.grows)) { o.pos = vec4f(0, 0, -1, 1); return o; } if (V.kind == 0 && T.height > .7 && v.uv.y * 10 < 2) { p.rel += p.normal * (v.pos.w * length(F.wind.xy) * .004 * sin(F.time * 6.1 + dot(p.world, vec3f(2.7, 3.1, 2.3)))); }      // the shoots of broad-leaved trees tremble in the wind
  o.pos = V.viewProj * vec4f(p.rel, 1); o.rel = p.rel; o.normal = p.normal; o.uv = v.uv;
  let low = select(0.0, 1.0, T.height < 1.3); o.color = dressed(srgb_to_linear(v.color.rgb) * vary(p.id, T) * mix(1, mix(.66, 1.2, hash1(p.id * 13u + 3u)), low), T.grows) * shot_tone(mix(.5, 1, low)); if (CLEAR_SKY && (T.grows == 3 || T.grows == 12)) { o.color *= mix(vec3f(1), select(vec3f(1.05, .90, .80), vec3f(.92, .72, .60), T.height < .4), mix(.3, 1.0, F.land.x) * max(F.sun, .4 * F.cover.x) * (1 - F.rain) * (1 - smoothstep(4.0, 6.2, abs(p.sd.y)))); }       // the grass beside the road wears its dust: fresh green it looked like cut paper
  let s = soft_fetch(p.sd, p.height); o.e = s.e; o.g = s.g; o.tint = vec3f(s.tint, low * select(1.0, .75, T.height < .2)); var sun = 0.0; if (F.sun > 0) { sun = sun_visible_vertex(p.rel) * F.sun * wood_dark(p.sd.y, p.height); } o.light = vec4f(v.light, v.color.a, sun); return o;
}
@fragment fn card_fragment(i: CardOut) -> @location(0) vec4f {
  let du = dpdx(i.uv); let dv = dpdy(i.uv); let dx = dpdx(i.rel); let dy = dpdy(i.rel); let sharp = select(1.0, mix(.4, .32, i.tint.z), V.kind == 0); let t = textureSampleGrad(twigBase, linearRepeat, i.uv, du * sharp, dv * sharp);     // half a step sharper: the frames average it again
  let size = vec2f(textureDimensions(twigBase)); let mip = max(0, .5 * log2(min(dot(du * size, du * size), dot(dv * size, dv * size))));      // thin things melt away in the small pictures: the threshold goes down with them
  var f = cross(dy, dx); f *= inverseSqrt(max(dot(f, f), 1e-20)); f *= select(-1.0, 1.0, dot(f, i.rel) < 0);
  // a card seen from its edge is only stripes: it goes before that. In a tuft (rows 4 to 7 of the page) the foot lies in the shade of all the others
  let row = i.uv.y * 10; let flat = i.tint.z > .5 && row < 4; let edge = select(smoothstep(.12, .42, abs(dot(f, normalize(i.rel))) * mix(1, 1.7, i.tint.z)), 1.0, flat); let foot = select(1.0, mix(mix(.70, .30, smoothstep(.76, .98, i.tint.z)), 1.0, smoothstep(.02, .55, 1 - fract(row))), i.tint.z > .5 && !flat);
  let broad = i.tint.z < .5 && (row < 2 || (row >= 8 && (row < 9 || i.uv.x < .5)));                   // leaves of trees and bushes: the crown turns to the light as a whole, not every card for itself (pipeline/photo/broad.py gives the way out of the leaves)
  if (t.a * (1 + select(.07, .30, i.tint.z < .5 && row >= 8 && (row >= 9 || i.uv.x > .5)) * mip) * edge < select(.45, mix(.28, .62, noise4(i.pos.xy, F.frame + 5).z), V.kind == 0) + select(0.0, min(.035 * mip, .14), broad)) { discard; }      // a shoot of leaves stays ragged when it is small
  // a tuft of grass stands on a small foot, and every blade of it goes into the ground at another place. The picture ends in one straight line, as wide as the card: where the ground rises beside it, that line stays behind as a wedge
  if (i.tint.z > .5 && row >= 4 && row < 6) { let x = i.uv.x * 4; let side = abs(fract(x) - .5) * 2; if (1 - fract(row) < .17 * hash1(u32(x * 46.0) * 31u + 7u) + .30 * pow(side, 2.5)) { discard; } }
  let m = textureSampleGrad(twigNormal, linearRepeat, i.uv, du * sharp, dv * sharp); let k = m.xy * 2 - 1;
  let a = cross(dy, f); let b = cross(f, dx); let tu = a * du.x + b * dv.x; let tv = a * du.y + b * dv.y; let q = sign(dot(dx, a)) * inverseSqrt(max(max(dot(tu, tu), dot(tv, tv)), 1e-20));
  let n = normalize((tu * k.x - tv * k.y) * (q * 1.35) + f * sqrt(max(1 - dot(k, k), .05)) + i.normal * select(mix(.45, 1.8, i.tint.z), 1.15, broad));
  let vis = i.light.x * (.35 + .75 * m.a) * mix(.35, 1, foot); var s: Soft; s.e = i.e; s.g = i.g; s.tint = i.tint.xy;
  var own = i.color * t.rgb * 2.5; if (i.tint.z > .5) { let k = lum(own) / DRY_LEAF; own *= inverseSqrt(1 + k * k); }
  return vec4f(leaf_shade(snowed(own, n, mix(.36, .85 * (.45 + .9 * m.a) * smoothstep(.0, .5, 1 - fract(row)), i.tint.z)), n, i.rel, s, vis, i.light.y * m.b, mix(i.light.z, .95, sat(mip * .25)), .45 * i.tint.z, i.light.w * min(1, .45 + .75 * m.a) * i.light.x * foot * select(1.0, CROWN_SUN, broad)), 1);
}

/** Bark near the camera: scars, lichen and dirt, else a thin trunk is a smooth pipe. */
fn lump(p: vec3f) -> f32 { let i = floor(p); let f = p - i; let u = f * f * (3 - 2 * f); var r = 0.0; for (var k = 0u; k < 8u; k++) { let c = vec3f(f32(k & 1u), f32((k >> 1u) & 1u), f32(k >> 2u)); let q = vec3i(i + c); let w = mix(1 - u, u, c); r += w.x * w.y * w.z * hash1((bitcast<u32>(q.x) * 73856093u) ^ (bitcast<u32>(q.y) * 19349663u) ^ (bitcast<u32>(q.z) * 83492791u)); } return r; }
fn worn(c: vec3f, rel: vec3f) -> vec3f { let near = 1 - smoothstep(9.0, 16.0, length(rel)); if (near <= 0) { return c; } let p = rel + V.cam; let scars = smoothstep(.56, .74, lump(p * vec3f(45, 45, 130))); let spots = smoothstep(.50, .72, lump(p * vec3f(26, 26, 17))); let dirt = lump(p * vec3f(9, 9, 4)); var o = c * mix(.62, 1.25, dirt) * (1 - .55 * scars); o = mix(o, lum(c) * vec3f(.80, .86, .62), .55 * spots); return mix(c, o, near); }

/** Metres that one pixel covers. */
fn fwidth_of(dx: vec3f, dy: vec3f) -> f32 { return sqrt(max(dot(dx, dx), dot(dy, dy))); }
struct SolidOut { @builtin(position) pos: vec4f, @location(0) rel: vec3f, @location(1) normal: vec3f, @location(2) color: vec4f, @location(3) uv: vec2f, @location(4) @interpolate(flat) layer: u32, @location(5) e: vec3f, @location(6) g: vec4f, @location(7) vis: vec2f, @location(8) dark: f32 }
@vertex fn solid_vertex(v: VegIn) -> SolidOut {
  let p = place(v); var o: SolidOut; o.pos = V.viewProj * vec4f(p.rel, 1); o.rel = p.rel; o.normal = p.normal; let T = variants[p.variant]; var tone = vary(p.id, T); if (T.grows == 7) { tone = vec3f(.50, .49, .46) * T.bright.y; } if (T.grows == 10) { tone = select(vec3f(1.05, 1.03, .98), vec3f(.36, .35, .29), ALDER) * T.bright.y; } if (T.height < .12) { tone *= .6; } if (T.grows == 0 && T.height < .6) { tone *= mix(vec3f(1), vec3f(1.24, .90, .62), F.soil.y); } if (T.grows == 4) { tone *= vec3f(.74, .79, .86); }   // the bark of a beech is grey whatever its leaves do; stones on red earth wear its dust
  o.color = vec4f(srgb_to_linear(v.color.rgb) * tone, v.color.a); o.uv = v.uv; let b = u32(v.light.y * 255 + .5); o.layer = select(b & 7u, 255u, b == 255u); o.vis = vec2f(v.light.x, f32(b >> 3u) / 31);
  o.dark = wood_dark(p.sd.y, p.height); let s = soft_fetch(p.sd, p.height); o.e = s.e * (1 + vec3f(s.tint.x, 0, s.tint.y) * p.normal.z); o.g = s.g; return o;
}
@fragment fn solid_fragment(i: SolidOut) -> @location(0) vec4f {
  var n = normalize(i.normal); var c = i.color.rgb; var rough = i.color.a; var ao = 1.0;
  let dx = dpdx(i.rel); let dy = dpdy(i.rel); let du = dpdx(i.uv); let dv = dpdy(i.uv);
  if (i.layer < 200u) {
    var t = textureSampleGrad(barkBase, linearRepeat, i.uv, i.layer, du, dv).rgb; var m = textureSampleGrad(barkNormal, linearRepeat, i.uv, i.layer, du, dv); let w = i.vis.y * (1 - .85 * F.wood.x);
    if (w > .004) { let r = RATIO[i.layer]; let l = SECOND[i.layer]; var over = textureSampleGrad(barkBase, linearRepeat, i.uv * r, l, du * r, dv * r).rgb; over = mix(over, lum(over) * vec3f(1.02, 1, .62), .75 * F.wood.z); over = mix(over, lum(over) * vec3f(1.25, 1.10, .72), select(MOSS_DRY, .85, CLEAR_SKY && MOSSY <= 0 && SCRUB.w <= 0)); t = mix(t, over, w); m = mix(m, textureSampleGrad(barkNormal, linearRepeat, i.uv * r, l, du * r, dv * r), w); }
    if (CLEAR_SKY && i.layer == 5u) { t = mix(t, lum(t) * vec3f(1.13, 1, .80), .88); c.b = min(c.b, c.g); } c *= t * 2; ao = mix(.8, 1.12, m.a);
    let a = cross(dy, n); let b = cross(n, dx); let T = a * du.x + b * dv.x; let B = a * du.y + b * dv.y; let q = sign(dot(dx, a)) * inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); let k = m.rg * 2 - 1; n = normalize(n + (T * k.x + B * k.y) * q);   // the sign: y of the screen points down, and mirrored views turn it round again
  }
  // a birch is not a white pipe: short dark lines across, black scars where branches were, grey in between
  if (i.layer == 1u) { let p = i.rel + V.cam; let far = length(i.rel); let lines = smoothstep(.56, .70, lump(p * vec3f(15, 15, 42))) * (1 - smoothstep(14.0, 38.0, far)); let scars = smoothstep(.62, .72, lump(p * vec3f(13, 13, 9) + 3.7)); c *= mix(.66, .98, lump(p * vec3f(2.5, 2.5, 3.1))) * (1 - .62 * lines) * (1 - .80 * scars); }
  // bark from further off: its plates, cracks and pale scales melt into one tone in the small pictures of the texture, and the trunk turns into a painted pipe. They come back here, coarser with the distance
  var dapple = 1.0; if (i.layer == 0u || i.layer == 3u || i.layer == 4u) { let away = length(i.rel); if (away < 90) {
    let p = i.rel + V.cam; let far = 1 - smoothstep(45.0, 90.0, away); let mid = 1 - smoothstep(14.0, 34.0, away); let plate = lump(p * vec3f(8, 8, 2.6)); var tone = mix(.66, 1.30, smoothstep(.25, .75, plate)); let gap = abs(lump(p * vec3f(13, 13, 2.2) + 5.1) - .5); let line = fwidth_of(dx, dy) * 6;
    tone *= mix(1, .50, (1 - smoothstep(.03, .09 + line, gap)) * mid); if (mid > 0) { tone *= mix(1, mix(.72, 1.24, lump(p * vec3f(30, 30, 11))), mid); } let grey = smoothstep(.55, .72, lump(p * vec3f(3.1, 3.1, 1.3) + 2.7));
    c = mix(c, c * tone, far); c = mix(c, lum(c) * vec3f(1.02, 1.03, .90), .55 * grey * far); rough = max(rough, .92); ao *= mix(1, .8 + .25 * plate, far); dapple = mix(1, mix(.12, 1.18, smoothstep(.36, .60, lump(p * vec3f(1.9, 1.9, 1.25) + 9.4))), far); } }          // the sun comes through the crowns in patches
  // the stones of roads made from maps: broken by frost, not ground round by a river. Flat faces, and cracks where two of them meet
  if (CLEAR_SKY && i.layer == 5u) { let close = 1 - smoothstep(28.0, 60.0, length(i.rel)); if (close > 0) {
    let p = i.rel + V.cam; let r = lump(p * 1.35); let w = lump(p.yzx * 2.1 + 7.3); let q = round(n * 1.9 + (vec3f(r, w, r + w - .5) - .5) * 1.1) / 1.9; n = normalize(mix(n, q, .5 * close)); let gap = min(abs(r - .5), abs(w - .5)); c *= mix(1, mix(.60, 1.0, smoothstep(.003, .020, gap)) * mix(.80, 1.16, lump(p * vec3f(6, 6, 9))), close); } }
  c = snowed(worn(c, i.rel), n, .85); let v = normalize(-i.rel); let NoV = max(dot(n, v), .05); let eb = env_brdf(rough, NoV);
  var o = c * soft_eval(i.e, i.g, n) * (i.vis.x * ao); var g = soft_eval(i.e, i.g, normalize(mix(reflect(-v, n), n, rough * rough))) * ((.028 * eb.x + eb.y) * .8 * i.vis.x * ao);
  if (F.sun > 0) { let l = F.sunDir; let NoL = dot(n, l); if (NoL > 0) { let h = normalize(l + v); let e = F.sunColor * (F.sun * sun_visible(i.rel, n, i.pos.xy) * NoL * ao * i.dark * dapple); o += e * c / PI; g += e * (fresnel1(.03, sat(dot(v, h))) * ggx(sat(dot(n, h)), NoL, NoV, max(rough, .25))); } }
  return vec4f(o + g + dark_lamps(i.rel, n, 0, c * ao), 1);
}

struct ImpOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) @interpolate(flat) rect: vec4f, @location(2) @interpolate(flat) views: vec3f, @location(3) @interpolate(flat) misc: vec4f, @location(4) e: vec3f, @location(5) g: vec4f, @location(6) rel: vec3f, @location(7) @interpolate(flat) tone: vec4f, @location(8) dark: f32 }
@vertex fn imp_vertex(@builtin(vertex_index) vi: u32, @builtin(instance_index) at: u32) -> ImpOut {
  let id = list[at]; let I = inst[id]; let T = variants[I.w >> 24u]; let m = imps[u32(T.misc.z)]; let scale = f32((I.w >> 8u) & 255u) * .01; let yaw = f32(I.w & 255u) * (2 * PI / 256); let foot = vec3f(I.x, I.y, I.z) - V.cam;
  let q = vec2f(f32((0x1Au >> vi) & 1u), f32((0x34u >> vi) & 1u));         // 0 0, 1 0, 0 1, 1 0, 1 1, 0 1 -> two triangles
  let c = vec2f(q.x * 2 - 1, q.y); let to = normalize(vec2f(-foot.x, -foot.y)); let right = vec2f(-to.y, to.x);   // towards the camera, and to the right as seen from there
  var flat = vec3f(1); if (T.grows == 1 || T.grows == 4) { flat = squat(T.height); } let half = max(m.size.x, m.size.y) * .5 * scale * flat.x; let h = (m.lo.z + m.size.z * c.y) * flat.z;
  let tilt = tilt_of(I.w, T.misc.w); let top = turn_z(vec3f(tilt.y, -tilt.x, 0), vec2f(cos(yaw), sin(yaw))).xy * (h * scale); let p = vec3f(foot.xy + right * half * c.x + top, foot.z + h * scale);
  var o: ImpOut; o.pos = V.viewProj * vec4f(p + vec3f(to * half * .25, 0), 1); o.uv = vec2f(c.x * .5 + .5, 1 - c.y); o.rel = p; o.tone = vec4f(vary(id, T) * shot_tone(select(.5, 1, T.height < 1.3)), select(T.grows, 9.0, T.grows == 1 && gone(id, 1))); o.rect = m.rect;
  // direction from the tree to the camera in the space of the tree, as an index of the eight pictures
  let az = atan2(to.y, to.x) - yaw; let k = fract((az - m.azimuth0) / (2 * PI) + 2) * 8; o.views = vec3f(floor(k), fract(k), m.page); o.misc = vec4f(half, right, 0);
  let sd = instSD[id]; let s = soft_fetch(vec2f(f32(i32(sd << 16u) >> 16u) / 20, f32(i32(sd) >> 16u) / 200), max(h * scale, .3)); o.e = s.e * select(1.0, 1.25, T.height < 5.5) * (1 + vec3f(s.tint.x, 0, s.tint.y) * .3); o.g = s.g; o.dark = wood_dark(f32(i32(sd) >> 16u) / 200, max(h * scale, .3)); return o;
}
struct ImpHit { uv: vec2f, page: u32 }
fn imp_pick(i: ImpOut) -> ImpHit {                                          // one of the two nearest pictures, mixed by noise over the pixels
  let n = noise4(i.pos.xy, F.frame).y; var k = u32(i.views.x) + select(0u, 1u, n < i.views.y); k = k & 7u; let cell = vec2f(f32(k & 3u), f32(k >> 2u)); var r: ImpHit; r.uv = (i.rect.xy + (cell + clamp(i.uv, vec2f(.004), vec2f(.996))) * i.rect.zw * vec2f(.25, .5)); r.page = u32(i.views.z); return r;
}
@fragment fn imp_fragment(i: ImpOut) -> @location(0) vec4f {
  let size = vec2f(textureDimensions(impBase)); let ddx = dpdx(i.uv) * i.rect.zw * vec2f(.25, .5) / size; let ddy = dpdy(i.uv) * i.rect.zw * vec2f(.25, .5) / size; let h = imp_pick(i); let uv = h.uv / size;
  let b = textureSampleGrad(impBase, linearClamp, uv, h.page, ddx, ddy); if (sat((b.a - 0.06) * 1.25) < select(.5, clamp(noise4(i.pos.xy, F.frame + 3).x, .04, .96), V.kind == 0)) { discard; }
  let m = textureSampleGrad(impNormal, linearClamp, uv, h.page, ddx, ddy); let q = textureSampleGrad(impLight, linearClamp, uv, h.page, ddx, ddy); if (i.tone.w == 9 && q.g > .05) { discard; }     // bare: only what lets no light through is left, trunk and branches
  let nv = normalize(m.rgb * 2 - 1); let right = vec3f(i.misc.yz, 0); let to = vec3f(right.y, -right.x, 0); let away = length(i.rel); let far = smoothstep(300.0, 380.0, away);
  // on the hill across the valley a tree is a dozen pixels: with the full light on its cap and the dark under it, it looks like a mushroom
  let n = normalize(mix(normalize(right * nv.x + vec3f(0, 0, 1) * nv.y + to * nv.z), normalize(vec3f(-i.rel.xy / away, .8)), .6 * far)); let open = mix(q.r, .70, .7 * far);
  var c = snowed(mix(b.rgb * i.tone.rgb * select(1.0, .34, ALDER && i.tone.w == 10), dressed(b.rgb * i.tone.rgb, i.tone.w), select(1.0, max(smoothstep(.02, .10, q.g), smoothstep(1.0, 1.12, b.g / max(b.r, 1e-4))), i.tone.w == 4 || i.tone.w == 10 || i.tone.w == 11)), n, .62);      // the trunks keep their colour
  if (CLEAR_SKY && i.tone.w == 0) { c = min(lum(c) * .85, .17) * vec3f(1.13, 1, .80); }       // a rock far away: with the moss of the film it is a pale green heap
  var o = (c * (1 - q.g) * soft_eval(i.e, i.g, n) + c * LEAF_TINT * q.g * soft_eval(i.e, i.g, -n)) * open; let v = normalize(-i.rel); let NoV = max(dot(n, v), .08); let eb = env_brdf(q.b, NoV); let g = soft_eval(i.e, i.g, reflect(-v, n)) * ((.034 * eb.x + eb.y) * .8 * open);
  if (F.sun > 0) { let NoL = dot(n, F.sunDir); let e = F.sunColor * (F.sun * sun_visible(i.rel, n, i.pos.xy) * open * sun_gain(0) / PI * i.dark * select(CROWN_SUN, 1.0, i.tone.w == 4 || i.tone.w == 9)); if (NoL > 0) { o += e * NoL * c * (1 - q.g); } else { o += e * -NoL * c * LEAF_TINT * q.g; } }
  return vec4f(o + g + dark_lamps(i.rel, n, 1, c * open), 1);
}
@fragment fn imp_depth(i: ImpOut) { let h = imp_pick(i); let size = vec2f(textureDimensions(impBase)); if (textureSampleLevel(impBase, linearClamp, h.uv / size, h.page, 2).a < .5) { discard; } }
