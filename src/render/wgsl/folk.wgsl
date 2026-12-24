// People with bones beside the road (src/render/folk.ts). Comes after SHARED_GROUND.
struct Folk { foot: vec4f, place: vec4f, look: vec4u, bright: vec3f, hand: u32 }        // foot (world), turn · s, d, height, size · first matrix, colour above, below the belt, of the hat (0xRRGGBB, high byte 1 = take it) · brightness of the cloth above, below, of the hands · colour of the gloves, 1 << 25 = wears a hat, 1 << 26 = dark skin, 1 << 27 = bare arms, 1 << 28 = wellingtons, 1 << 29 = the hat is a cap, which covers less, 1 << 30 = the face is a black man's own picture
@group(2) @binding(0) var<storage, read> folk: array<Folk>;
@group(2) @binding(1) var<storage, read> bones: array<vec4f>;             // three rows per matrix
@group(2) @binding(2) var<storage, read> shown: array<u32>;               // person of every drawn part
@group(2) @binding(3) var cloth: texture_2d_array<f32>;
@group(2) @binding(4) var folds: texture_2d_array<f32>;
@group(2) @binding(5) var clothSampler: sampler;

struct FolkVertex { @location(0) pos: vec3f, @location(1) nrm: vec4f, @location(2) uv: vec2f, @location(3) bone: vec4u, @location(4) weight: vec4f, @location(5) k: vec4u }        // k: layer of the picture, 0 cloth and skin · 1 hair · 2 one colour (in uv), part of the clothes, layer of the folds
struct FolkIn {
  @builtin(position) pos: vec4f, @location(0) rel: vec3f, @location(1) n: vec3f, @location(2) uv: vec2f, @location(3) place: vec3f, @location(4) @interpolate(flat) k: vec4u, @location(5) @interpolate(flat) dye: vec4f, @location(6) @interpolate(flat) flat_: vec3f, @location(7) high: f32, @location(8) @interpolate(flat) skin: vec4f, @location(9) rest: f32, @location(10) fold: f32,
}
fn folk_srgb(u: u32) -> vec3f { return pow(vec3f(f32((u >> 16u) & 255u), f32((u >> 8u) & 255u), f32(u & 255u)) / 255, vec3f(2.2)); }
fn folk_turn(v: vec3f, a: f32) -> vec3f { let s = sin(a); let c = cos(a); return vec3f(v.x * c + v.y * s, v.y * c - v.x * s, v.z); }

@vertex fn folk_vs(v: FolkVertex, @builtin(instance_index) id: u32) -> FolkIn {
  let p = folk[shown[id]]; var o: FolkIn; var a = vec4f(0); var b = vec4f(0); var c = vec4f(0);
  for (var j = 0u; j < 4u; j++) { let w = v.weight[j]; if (w > 0) { let m = (p.look.x + v.bone[j]) * 3u; a += bones[m] * w; b += bones[m + 1u] * w; c += bones[m + 2u] * w; } }
  // a hat lies over the hair: loose locks stay under it
  if (v.k.y == 1u && ((p.hand >> 25u) & 1u) == 1u) { o.pos = vec4f(0, 0, -1, 1); return o; } var rest = v.pos + select(vec3f(0), v.nrm.xyz * .006, v.k.z == 3u); if (v.k.z == 3u && ((p.hand >> 29u) & 1u) == 0u) { let tight = 1 - .06 * smoothstep(1.60, 1.68, v.pos.z); rest = vec3f(rest.x * tight, -.02 + (rest.y + .02) * tight, rest.z - .10 * max(rest.z - 1.74, 0.)); } let q = vec4f(rest, 1); let n = v.nrm.xyz; let own = vec3f(dot(a, q), dot(b, q), dot(c, q)); let m = vec3f(dot(a.xyz, n), dot(b.xyz, n), dot(c.xyz, n));
  // they look along −y, the game wants +y
  let body = folk_turn(vec3f(-own.xy, own.z), p.foot.w) * p.place.w; o.n = folk_turn(vec3f(-m.xy, m.z), p.foot.w);
  var rel = p.foot.xyz - V.cam + body; if (V.kind == 1) { let below = dot(V.mirrorClip.xyz, rel + V.cam) + V.mirrorClip.w; if (below < 0) { rel -= V.mirrorClip.xyz * below; } }
  o.pos = V.viewProj * vec4f(rel, 1); o.rel = rel; o.uv = v.uv; o.place = vec3f(p.place.xy, p.place.z + body.z); o.k = v.k; o.high = own.z; o.skin = vec4f(f32(((p.hand >> 26u) & 1u) * select(1u, 1u - ((p.hand >> 30u) & 1u), v.k.z == 0u)), f32((p.hand >> 27u) & 1u), f32(((p.hand >> 25u) & 1u) + ((p.hand >> 29u) & 1u)), f32((p.hand >> 28u) & 1u) * (1 + f32(p.hand >> 31u))); o.rest = v.pos.z; o.fold = select(max(v.nrm.w, 0.), 1., v.nrm.w <= 0); let part = v.k.z; var dye = p.look.w; var bright = select(.026, .045, ((p.hand >> 29u) & 1u) == 1u); if (part == 1u) { dye = p.look.y; bright = p.bright.x; } if (part == 2u) { dye = p.look.z; bright = p.bright.y; } if (part == 4u) { dye = p.hand; bright = p.bright.z; }
  o.dye = vec4f(folk_srgb(dye), select(0., 1 / max(bright, .004), part > 0u && part < 5u && ((dye >> 24u) & 1u) == 1u)); let e = vec2u(round(v.uv * 65535)); o.flat_ = folk_srgb((e.x << 8u) | (e.y >> 8u)); return o;
}

/** Normal of the folds without tangents in the file: from the way the picture lies on the screen. */
fn folk_bump(n: vec3f, dp1: vec3f, dp2: vec3f, d1: vec2f, d2: vec2f, t: vec2f) -> vec3f {
  let a = cross(dp2, n); let b = cross(n, dp1); let u = a * d1.x + b * d2.x; let v = a * d1.y + b * d2.y; let l = max(dot(u, u), dot(v, v)); if (l < 1e-20) { return n; } let k = inverseSqrt(l); /* the sign: y of the screen points down, without it every fold is turned inside out; mirrored views turn it round again */ return normalize(n * sqrt(max(1 - dot(t, t), .05)) + (u * t.x - v * t.y) * k * sign(dot(dp1, a)));
}
/** 1 = skin of a light picture: red, green and blue stand to each other as in skin. Black skin is dark already. */
fn folk_skin(c: vec3f) -> f32 { return smoothstep(1.35, 1.6, c.r / max(c.g, .002)) * (1 - smoothstep(4., 6., c.r / max(c.g, .002))) * smoothstep(1.1, 1.3, c.g / max(c.b, .002)) * smoothstep(.04, .11, c.r); }
/** The photographs of the faces are too orange for the shade of a forest: the same skin, less coloured. Eyes: grey-white instead of red around the iris; what is painted red behind the lids is only dark. */
fn folk_face(i: FolkIn, c: vec3f) -> vec3f {
  let l = dot(c, vec3f(.2126, .7152, .0722)); if (i.k.z == 5u) { let far = distance(i.uv, vec2f(.263, .932)); return mix(c, vec3f(.34, .30, .28) * (1 - .5 * smoothstep(.05, .08, far)), sat(smoothstep(1.25, 1.9, c.r / max(c.g, .004)) * smoothstep(.022, .03, far) + smoothstep(.045, .06, far))); }
  if (i.k.z == 0u) { let e = vec2f((abs(i.uv.x - .5) - .068) / .032, (abs(i.uv.y - .5) - .2175) / .018); if (dot(e, e) < 1 && c.r > 2.3 * c.g) { return vec3f(.55, .42, .36) * l; } }
  return mix(c, l * pow(max(c, vec3f(.0001)) / max(l, .0001), vec3f(.62)), smoothstep(1.25, 1.5, c.r / max(c.g, .002)) * smoothstep(.03, .09, c.r));
}
fn folk_colour(i: FolkIn, picture: vec3f) -> vec3f { var c = picture; if (i.k.y == 0u && (i.k.z == 0u || i.k.z == 5u || (i.k.z == 4u && i.dye.w <= 0))) { c = folk_face(i, c); } if (i.k.y == 2u) { return i.flat_; } var bare = 0.; if (i.skin.x + i.skin.y > 0 && i.k.y == 0u && i.k.z != 5u && i.k.z != 3u) { bare = folk_skin(c); } let own = mix(c, c * vec3f(.21, .17, .15), bare * i.skin.x); if (i.dye.w <= 0 || (i.skin.w > 0 && i.k.z == 2u && i.rest < BOOTS)) { return select(own, vec3f(dot(own, vec3f(.2126, .7152, .0722)) * .45), i.skin.w > 1.5 && i.k.z == 2u); } let raw = dot(c, vec3f(.2126, .7152, .0722)) * i.dye.w; let l = mix(raw, pow(max(raw, .0001), .32), select(.88, 0., i.k.z == 3u)); return mix(mix(i.dye.rgb, vec3f(dot(i.dye.rgb, vec3f(.2126, .7152, .0722))), .36) * min(l, 2.2) * .85, own, bare * i.skin.y); }
const BOOTS = .335;        // height of their rim, metres
/** Rim of the woollen hat in the picture of the face. */
fn folk_hem(i: FolkIn) -> f32 { let c = abs(i.uv.x - .5); return select(.634, .826 - .75 * max(c - .02, 0.), c < .23); }
/** The skull under a woollen hat is not drawn: some heads are larger than the hat. All heads share the layout of their picture. */
fn folk_under(i: FolkIn) -> bool { if (i.skin.z > 1.5) { return i.k.y == 0u && i.k.z == 0u && i.rest > 1.732; } return i.skin.z > 0 && i.k.y == 0u && (i.k.z == 0u || i.k.z == 5u) && 1 - i.uv.y > folk_hem(i) + .04; }
fn folk_open(i: FolkIn) -> f32 { return mix(.5, 1, smoothstep(0, .8, i.high)); }
fn folk_speck(p: vec2f) -> f32 { let c = floor(p); let f = fract(p); let u = f * f * (3 - 2 * f); let h = vec4f(hash1(u32(c.x) + u32(c.y) * 4099u), hash1(u32(c.x) + 1u + u32(c.y) * 4099u), hash1(u32(c.x) + (u32(c.y) + 1u) * 4099u), hash1(u32(c.x) + 1u + (u32(c.y) + 1u) * 4099u)); return mix(mix(h.x, h.y, u.x), mix(h.z, h.w, u.x), u.y) * 2 - 1; }
/** Creases of cloth, how high at a place of its picture: long soft folds with sharp backs, broken by smaller ones. */
fn folk_crease(e: vec2f) -> f32 { let q = e + vec2f(folk_speck(e * .021 + 5), folk_speck(e * .021 + 43)) * 16; let a = 1 - abs(folk_speck(q * vec2f(.020, .041))); let b = 1 - abs(folk_speck(q * vec2f(.071, .050) + 23)); let where_ = smoothstep(-.25, .65, folk_speck(e * .0125 + 61)); return a * a * a * 4.2 * where_ + b * b * b * 1.5 * (1.15 - where_); }
/** Light cloth and hair in the sun: a photo keeps their folds. */
fn folk_soft(c: vec3f) -> vec3f { let l = dot(c, vec3f(.2126, .7152, .0722)); return c * select(1., (.22 + (l - .22) * .45) / max(l, .001), l > .22); }
fn folk_light(i: FolkIn, front: bool, hair: bool) -> vec4f {
  let d1 = dpdx(i.uv); let d2 = dpdy(i.uv); let p1 = dpdx(i.rel); let p2 = dpdy(i.rel); let c = textureSampleBias(cloth, clothSampler, i.uv, i.k.x, -.5); let t = textureSampleBias(folds, clothSampler, i.uv, i.k.w, -.5).rg * 2 - 1;
  var s = surface_default(); let g = normalize(select(-i.n, i.n, front || !hair)); s.geo = g; s.normal = g; if (i.k.y == 0u) { 
    var slope = t; if (i.k.z == 1u || i.k.z == 2u) { slope = t * 1.15; let near = sat(1.5 - max(length(d1), length(d2)) * 1024 * .28); if (near > 0) { let e = i.uv * 1024; let h = folk_crease(e); slope += vec2f(h - folk_crease(e + vec2f(1.5, 0)), folk_crease(e + vec2f(0, 1.5)) - h) / 1.5 * near * select(.52, .20, i.dye.w <= 0); } } s.normal = folk_bump(g, p1, p2, d1, d2, slope / max(1., length(slope) / .8)); } s.albedo = folk_soft(folk_colour(i, c.rgb)); let eye = i.k.y == 0u && i.k.z == 5u; let fold = select(mix(1., i.fold, .92), max(i.fold, .5), eye); s.ao = folk_open(i) * fold; s.albedo *= mix(.72, 1., sat(fold * 1.35));
  // skin shines a little and lets the light run around its edge; wool and cotton do not
  let skin = i.k.y == 0u && (i.k.z == 0u || (i.k.z == 4u && i.dye.w <= 0)); s.rough = select(.88, .55, skin); s.f0 = select(.010, .026, skin); var hairy = 0.; /* faces have the same layout of their pictures, the skin of a body has another one */ let head = hair && i.k.z == 0u; if (skin) { let socket = vec2f((abs(i.uv.x - .5) - .066) / .036, (i.uv.y - .280) / .020); s.albedo *= select(.90, .74, head) * (1 - .10 * exp(-dot(socket, socket)) * f32(head)); if (head && i.skin.z > .5 && i.skin.z < 1.5) { let hem = folk_hem(i); s.albedo *= 1 - .66 * smoothstep(hem - .115, hem - .005, 1 - i.uv.y); } if (head) { let side = abs(i.uv.x - .5); s.albedo *= (1 - .30 * smoothstep(.13, .24, side) * step(i.uv.y, .46)) * (1 - .24 * smoothstep(.425, .50, i.uv.y)); }      // the sides of the face and the throat lie in the shade of hat, hair and collar
   
    // blood under it, uneven and never quite matt; pores where they are large enough to be seen
    let e = i.uv * 1024; let w = max(length(d1), length(d2)) * 1024; let blot = folk_speck(e * .045 + 7); let pore = folk_speck(e * .55) * sat(1.6 - w * .7); s.trans = .13; if (i.skin.z > 1.5) { s.albedo *= 1 - .55 * smoothstep(1.672, 1.716, i.rest); }      // the shade of the cap
    s.albedo *= vec3f(1 + .05 * blot, 1 - .04 * blot, 1 - .05 * blot) * (1 + .09 * pore); s.rough = .50 - .10 * blot; let hair_ = 1 - smoothstep(.02, .07, c.r - c.b * .9); hairy = hair_; s.rough = mix(s.rough, .92, hair_); s.f0 = mix(s.f0, .008, hair_); s.trans *= 1 - hair_; s.normal = normalize(s.normal + vec3f(pore, folk_speck(e * .55 + 91), 0) * .10 * sat(1.6 - w * .7));
  } else if (i.k.y == 0u && !eye) {
    // cloth: worn and washed unevenly; from near its threads can be seen, wool in loops, the rest in slanting lines
    let e = i.uv * 1024; let w = max(length(d1), length(d2)) * 1024; let worn = folk_speck(e * .030 + 3) * .6 + folk_speck(e * .11 + 17) * .4; let wool = i.k.z == 3u && i.skin.z < 1.5; let q = select(vec2f(e.x + e.y, e.x - e.y) * .9, e * vec2f(1.6, 1.1), wool); let thread = sin(q.x * 2) * select(.45 + .55 * sin(q.y * .7), cos(q.y * 2), wool) * sat(1.3 - w * 1.1); let fuzz = folk_speck(e * .8) * sat(1.6 - w * .8);
    s.albedo *= (1 + .10 * worn) * (1 + select(.10, .20, wool) * thread + .08 * fuzz); s.normal = normalize(s.normal + vec3f(thread, fuzz, 0) * select(.06, .14, wool)); s.rough = clamp(s.rough + .05 * worn, .5, .95);
  }
  // rain: shoulders, arms and shins get dark and shine, what hangs straight down or lies under it stays dry
  if (F.rain > 0 && !eye) { let soak = F.rain * sat(.30 + .90 * s.geo.z + .35 * folk_speck(i.uv * 14) + .5 * (1 - smoothstep(.15, .75, i.high))) * sat(fold * 1.2); if (skin) { s.rough = mix(s.rough, mix(.36, .74, hairy), .5 * soak); s.f0 = mix(s.f0, .028, soak); s.albedo *= 1 - .18 * soak * hairy; } else { s.albedo *= 1 - select(.56, .18, i.k.y == 1u) * soak; s.rough = mix(s.rough, select(.58, .50, i.k.y == 1u), .85 * soak); s.f0 = mix(s.f0, select(.020, .025, i.k.y == 1u), soak); } }
  /* the thin rim of a cap is seen from its edge: nothing of it may flash */ if (i.k.y == 0u && i.k.z == 3u) { s.rough = .94; s.f0 = .004; }
  if (eye) { s.albedo *= vec3f(.70, .68, .66); s.rough = .22; s.f0 = .024; s.normal = s.geo; } if (i.k.y == 1u) { /* single locks catch the light, not the whole head */ let e = i.uv * 1024; let fine = sat(1.7 - max(length(d1), length(d2)) * 1024 * .5); let lock_ = folk_speck(e * vec2f(.55, .045)) * .6 + folk_speck(e * vec2f(.045, .55) + 31) * .4; s.albedo *= 1 + .30 * lock_ * fine; s.normal = normalize(s.normal + vec3f(lock_, -lock_, 0) * .22 * fine); s.rough = max(s.rough * .85, .68); s.f0 = .008; s.trans = .15; } if (i.k.y == 2u) { s.rough = .4; s.f0 = .04; }
  var l = shade(s, i.rel, ambient_fetch(i.place.xy, i.place.z), sun_visible(i.rel, s.geo, i.pos.xy), vec3f(0));
  // the lit ground beside them throws light back from below
  if (F.sun > 0) { l += s.albedo * F.sunColor * F.sun * max(F.sunDir.z, 0.) * vec3f(.20, .15, .08) * .45 / PI * sat(.5 - .5 * s.normal.z) * sat(1.3 - i.high * .45); } if (hair && i.k.y == 1u && c.a < .42) { discard; } if (hair && folk_under(i)) { discard; } /* what is seen of the inside of a head, under the rim of a hat, is dark */ return vec4f(l * select(1., .06, hair && !front && i.k.y == 0u), 1);
}
@fragment fn folk_fs(i: FolkIn, @builtin(front_facing) front: bool) -> @location(0) vec4f { return folk_light(i, front, false); }
@fragment fn hair_fs(i: FolkIn, @builtin(front_facing) front: bool) -> @location(0) vec4f { return folk_light(i, front, true); }
fn folk_plain(i: FolkIn, c: vec4f) -> vec4f { let n = normalize(i.n); let a = folk_soft(folk_colour(i, c.rgb)); var o = a * ambient_eval(ambient_fetch(i.place.xy, i.place.z), n) * folk_open(i) * i.fold; if (F.sun > 0) { let NoL = dot(n, F.sunDir); if (NoL > 0) { o += F.sunColor * F.sun * sun_visible_vertex(i.rel) * NoL * a / PI; } } return vec4f(o, 1); }
@fragment fn folk_far(i: FolkIn) -> @location(0) vec4f { return folk_plain(i, textureSample(cloth, clothSampler, i.uv, i.k.x)); }
@fragment fn hair_far(i: FolkIn) -> @location(0) vec4f { let c = textureSample(cloth, clothSampler, i.uv, i.k.x); let o = folk_plain(i, c); if (i.k.y == 1u && c.a < .42) { discard; } return o; }
/** Shadow of hair: only where there is some. */
@fragment fn hair_cut(i: FolkIn) { let c = textureSample(cloth, clothSampler, i.uv, i.k.x); if (i.k.y == 1u && c.a < .42) { discard; } }
