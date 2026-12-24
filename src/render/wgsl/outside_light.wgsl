// What the car does to the light around it: it hides a part of the sky from the ground. Closed forms, no textures; needs only frame.wgsl, so every shader of the world can call it (docs/outside.md).
// Car space: X right, Y forward, Z up, origin on the ground between the axles. Numbers: hardpoints.py of the film.
const BESIDE_R = .325;                                                     // tyre: radius, half width
const BESIDE_W = .1025;

/** Place in car space of a point relative to the camera. */
fn beside(rel: vec3f) -> vec3f { let q = rel + (V.cam - F.carPos); return vec3f(dot(q, F.carX), dot(q, F.carY), dot(q, F.carZ)); }
/** Arc tangent, right to .004. */
fn beside_atan(x: vec4f) -> vec4f { let a = abs(x); let far = a > vec4f(1); let t = select(a, 1 / max(a, vec4f(1e-6)), far); let p = t * (1.0583982 - .273 * t); return sign(x) * select(p, 1.5707963 - p, far); }
/** Share of the light of a closed sky that a standing wall takes from a level place at the distance a: the wall reaches from b.x to b.y sideways and from c.x to c.y above the place. */
fn beside_wall(a: f32, b: vec2f, c: vec2f) -> f32 { let h = max(c, vec2f(0)); let k = a / sqrt(a * a + h * h); let t = beside_atan(vec4f(b.y * k.x, b.x * k.x, b.y * k.y, b.x * k.y) / a); return (k.x * (t.x - t.y) - k.y * (t.z - t.w)) * .15915494; }
/** The same for a level plate at the height h above the place, corners from lo to hi. */
fn beside_plate(lo: vec2f, hi: vec2f, h: f32) -> f32 {
  let q = h * h; let r = 1 / sqrt(vec4f(lo * lo, hi * hi) + q); let A = beside_atan(vec4f(hi.y * r.z, hi.y * r.x, lo.y * r.z, lo.y * r.x)); let B = beside_atan(vec4f(hi.x * r.w, lo.x * r.w, hi.x * r.y, lo.x * r.y));
  return (hi.x * r.z * (A.x - A.z) - lo.x * r.x * (A.y - A.w) + hi.y * r.w * (B.x - B.y) - lo.y * r.y * (B.z - B.w)) * .15915494;
}
/** 0 .. 1: how much of the sky the car hides from a level place p (car space). Body = a box over the ground, each wheel = a cylinder that stands on it (and leaves it in a jump); sizes fitted to the traced shade of the real car, public/assets/car/ground_ao.avif (rms .02). */
fn beside_shade(p: vec3f) -> f32 {
  let x = abs(p.x); let y = p.y; let tail = -1.763; let nose = 1.977; let half = .823; if (x > 4.4 || y > 6 || y < -6) { return 0; }
  // the wheels follow the ground as far as their springs let them
  let gap = max(-.085 - p.z, 0); let below = .219 - p.z;
  var body = 0.0; if (below > 0) { body = beside_plate(vec2f(-half - x, tail - y), vec2f(half - x, nose - y), max(below, .02)); }
  if (x > half) { body += beside_wall(x - half + .002, vec2f(tail - y, nose - y), vec2f(below, .70 - p.z)); }
  if (y > nose) { body += beside_wall(y - nose + .002, vec2f(-half - x, half - x), vec2f(below, .414 - p.z)); } else if (y < tail) { body += beside_wall(tail - y + .002, vec2f(-half - x, half - x), vec2f(below, .665 - p.z)); }
  let w = abs(vec2f(x - .78, abs(y) - 1.23)); let H = BESIDE_R + gap; let d2 = w.y * w.y + H * H; let s = 1.6 * (sqrt(d2) - BESIDE_R) + .004;
  let u = vec2f(w.x + BESIDE_W, w.x - BESIDE_W) / s; let g = u / (1 + u * u) + beside_atan(u.xyxy).xy; var tyre = BESIDE_R * H / d2 * (g.x - g.y) * .31830989;
  if (w.x > BESIDE_W) { let side = beside_wall(w.x - BESIDE_W + .002, vec2f(-.329 - w.y, .329 - w.y), vec2f(gap, gap + .6)); tyre = side + tyre * (1 - 2 * side); }
  // below the floor the wheels close what the body leaves open, beside the car both hide the same part
  let a = sat(body); let b = sat(tyre); let edge = smoothstep(5.0, 6.0, abs(y)) + smoothstep(3.4, 4.4, x); return (a + mix(b * (1 - a), max(b - a, 0), smoothstep(.80, .90, x))) * (1 - sat(edge));
}
/** Share of the soft light that is left on level ground near the car. */
fn beside_sky(rel: vec3f) -> f32 { let p = beside(rel); if (p.z > .9 || p.z < -2.5) { return 1; }
  // where the tread stands on the ground hardly any light is left: a narrow dark line round the foot of each tyre
  let q = vec2f(max(abs(abs(p.x) - .78) - .095, 0), max(abs(abs(p.y) - 1.23) - .080, 0)); let foot = exp(-dot(q, q) / (.030 * .030)) * (1 - smoothstep(.01, .06, abs(p.z)));
  return (1 - .90 * pow(sat(beside_shade(p)), .62)) * (1 - .85 * foot); }      // darker than measured in the film: without it the car seems to float

/** What a ray (world, unit vector r) from the wet ground at rel meets of the car: x = share of the soft light that this place sends back, y = how far the car covers the ray. soft = tangent of the angle by which the film scatters.
    Two boxes, body and cabin: under the blurring water only the bright flank, the dark sill, the wheels and the panes can be told apart. */
fn beside_mirror(rel: vec3f, r: vec3f, soft: f32) -> vec2f {
  let p = beside(rel); if (abs(p.x) > 6 || abs(p.y) > 8 || p.z > .6 || p.z < -1.5) { return vec2f(0); }
  let d = vec3f(dot(r, F.carX), dot(r, F.carY), dot(r, F.carZ)); let i = 1 / select(d, vec3f(1e-5), abs(d) < vec3f(1e-5)); var o = vec2f(0);
  let a0 = (vec3f(-.80, -1.80, .23) - p) * i; let a1 = (vec3f(.80, 1.97, .84) - p) * i; let an = min(a0, a1); let ax = max(a0, a1); let t = max(max(an.x, an.y), an.z); let wide = min(min(ax.x, ax.y), ax.z) - t;
  let b0 = (vec3f(-.62, -1.50, .80) - p) * i; let b1 = (vec3f(.62, .55, 1.33) - p) * i; let bn = min(b0, b1); let bx = max(b0, b1); let u = max(max(bn.x, bn.y), bn.z); let high = min(min(bx.x, bx.y), bx.z) - u;
  if (u > 0) { let k = smoothstep(-soft * u, .05 + soft * u, high); o = vec2f(.10 + .45 * smoothstep(1.18, 1.30, p.z + d.z * u), k); }
  if (t > 0) {
    let q = p + d * t; let e = .02 + soft * t; let k = smoothstep(-e, .04 + e, wide); let w = length(vec2f(abs(q.y) - 1.23, q.z - .325)); let flank = step(max(an.y, an.z), an.x);
    var c = mix(.05, .60, smoothstep(.40 - e, .46 + e, q.z)); c = mix(c, .04, flank * (1 - smoothstep(.36 - e, .38 + e, w))); c = mix(c, .02, step(max(an.x, an.y), an.z)); o = vec2f(mix(o.x, c, k), max(o.y, k));
  }
  return o;
}

// ---- lamps. Numbers of the film (lamps.py): light per steradian = main beam + wide part + stray light, colours, places.
const BESIDE_WARM = vec3f(1, .832, .57);
const BESIDE_RED = vec3f(1, .045, .015);
const BESIDE_FRONT = array<vec4f, 4>(vec4f(-.5575, 1.95, .6065, 0), vec4f(-.195, 2.02, .6395, 1), vec4f(.195, 2.02, .6395, 1), vec4f(.5575, 1.95, .6065, 0));   // head lamps, two pairs of the lamp pod
/** Head lamp (x) or a pair of the pod (y = 1) in the direction d (car space, any length). */
fn beside_beam(d: vec3f, pod: f32) -> f32 {
  if (d.y < .02) { return 0; } let t = vec2f(d.x, d.z) / d.y + vec2f(0, .028); let q = t * t;
  let head = exp(-q.x * 161 - q.y * 364) + .10 * exp(-q.x * 10.7 - q.y * 77) + .034 * exp(-q.x * .33 - q.y * 3) + .003 * exp(-q.y * .5); let far = exp(-q.x * 226 - q.y * 283) + .06 * exp(-q.x * 22 - q.y * 58) + .010 * exp(-q.x * .7 - q.y * 2.2) + .002 * exp(-q.y * .5);
  // a night stage: the big lamps throw a wide carpet as well, so that one sees into the hairpins, and nothing shines sideways past the glass
  let night = dark(); let wide = night * (.016 * exp(-q.x * .9 - q.y * 7) + .05 * exp(-q.x * 5 - q.y * 30)); let front = mix(1.0, smoothstep(0, .95, d.y / length(d)), night);
  return 414 * BESIDE_GAIN * mix(select(1.0, .4, CLEAR_SKY), 1.0, night) * front * (mix(head * F.lamps.x, 2 * far * F.lamps.y, pod) + wide * F.lamps.y);
}
const BESIDE_GAIN = .35;                                                    // of the outside shots
const BESIDE_SHINE = .13;                                                   // share of it in the reflections: their peaks would burn out
/** Tail lamp: light per steradian straight behind the car. */
fn beside_tail() -> f32 { return 1.6 * (.0724 * F.lamps.w + .393 * F.lamps.z) * mix(1.0, .12, max(F.land.w, .6 * step(.01, F.cover.x + F.cover.w))); }      // without the film's rain and dusk they hardly show on the ground
/** 0 = by day, 1 = a night stage: only the lamps light the road (Sky 'night' in src/game/stage.ts). */
fn dark() -> f32 { return 1 - smoothstep(.05, .2, F.sky); }
/** Half width and half height of the space that the lamps reach, y metres ahead. At night it is wider, there one sees the stray light as well. */
fn beside_room(y: f32) -> vec2f { let n = dark(); return vec2f(3 + y * (1 + .6 * n), 2 + y * (.7 + .4 * n)); }
/** At night the light ends softly instead of at a line: far away, at the sides of that space (it cut the light off on slopes) and right in front of the car. p in car space. */
fn dark_end(p: vec3f) -> f32 { let n = dark(); if (n <= 0 || p.y < 2) { return 1; } let q = abs(p.xz) / beside_room(p.y); return 1 - n * (1 - (1 - smoothstep(90, 158, p.y)) * (1 - smoothstep(.55, 1, q.x)) * (1 - smoothstep(.55, 1, q.y)) * smoothstep(.2, 3, length(p.xy - vec2f(0, 2)))); }
/** Is this point (car space) one that the lamps can reach at all? 1 = in front of the car, -1 = behind it, 0 = no. */
fn beside_reach(p: vec3f) -> i32 {
  if (p.y > 2.05) { return select(0, 1, F.lamps.x + F.lamps.y > 0 && p.y < 80 + 80 * dark() && all(abs(p.xz) < beside_room(p.y))); }
  return select(0, -1, F.lamps.w + F.lamps.z > 0 && p.y < -1.92 && p.y > -14 && abs(p.x) < 7);
}
/** Light of the lamps that the ground at rel sends to the eye (v). n, albedo: the matt body; m, coat, rough: the film of water; w, sheet, still: normal, share and roughness of standing water. */
fn beside_lamps_ground(rel: vec3f, v: vec3f, n: vec3f, albedo: vec3f, m: vec3f, coat: f32, rough: f32, w: vec3f, sheet: f32, still: f32) -> vec3f {
  let p = beside(rel); let where_ = beside_reach(p); if (where_ == 0) { return vec3f(0); } var sum = vec3f(0); let count = select(2, 4, where_ > 0);
  let NcV = max(dot(m, v), .02); let NwV = max(dot(w, v), .02);
  for (var k = 0; k < count; k++) {
    var at = vec3f(-.66 + 1.32 * f32(k), -1.90, .69); var pod = 0.0; if (where_ > 0) { let q = BESIDE_FRONT[k]; at = q.xyz; pod = q.w; }
    let d = p - at; let d2 = dot(d, d) + .01; let far = sqrt(d2); var e = 0.0; if (where_ > 0) { e = beside_beam(d, pod); } else { e = beside_tail() * max(-d.y / far, 0); } e /= d2; if (e < .0008) { continue; }
    let l = -(F.carX * d.x + F.carY * d.y + F.carZ * d.z) / far; let h = normalize(l + v); let f = fresnel1(.02, sat(dot(v, h))); let NoL = max(dot(n, l), 0) + select(0.0, .07 * dark(), where_ > 0); let NcL = max(dot(m, l), 0); let NwL = max(dot(w, l), 0);
    let soft = .018 / far;                                                   // size of the lens as an angle: it widens the shine a little
    sum += e * (NoL * lum(albedo) * .31830989 * (1 - sheet) * select(.45, 1.0, where_ > 0) + f * select(1.0, BESIDE_SHINE, where_ > 0) * (NcL * coat * (1 - sheet) * ggx(sat(dot(m, h)), NcL, NcV, sqrt(rough * rough + soft)) + NwL * sheet * ggx(sat(dot(w, h)), NwL, NwV, sqrt(still * still + soft))));
  }
  return sum * dark_end(p) * select(BESIDE_RED, BESIDE_WARM, where_ > 0);
}
/** Light of the lamps on other things (plants, stones, posts): irradiance / pi for the normal n, soft = 1 for leaves that take light from everywhere. Multiply it by the albedo. */
fn beside_lamps(rel: vec3f, n: vec3f, soft: f32) -> vec3f {
  let p = beside(rel); let where_ = beside_reach(p); if (where_ == 0) { return vec3f(0); } let ahead = where_ > 0; let d = p - select(vec3f(0, -1.90, .69), vec3f(0, 2, .625), ahead); let d2 = dot(d, d) + .15; let far = sqrt(d2);
  let l = -(F.carX * d.x + F.carY * d.y + F.carZ * d.z) / far; let g = max(mix(dot(n, l), .5, soft * .6), 0) * .31830989 / d2;
  if (ahead) { return BESIDE_WARM * (dark_end(p) * g * 2 * (beside_beam(d, 0) + beside_beam(d, 1))); } return BESIDE_RED * (g * 2 * beside_tail() * max(-d.y / far, 0));
}
/** What people, boards, trunks and distant trees get from the lamps on a night stage; by day nothing, they are as they were. c = their colour, soft as in beside_lamps. */
fn dark_lamps(rel: vec3f, n: vec3f, soft: f32, c: vec3f) -> vec3f { if (F.sky > .2) { return vec3f(0); } return c * (dark() * beside_lamps(rel, n, soft)); }

// ---- the burning front lamps themselves: a reflector behind ribbed glass. Only for fragment shaders.
/** Light of the lens at p (car space) towards the eye (unit vector in car space). The nearer the eye is to the beam, the brighter the hot place on the reflector, which wanders with the eye; around it one sees the dim ribbed glass. */
fn beside_lens(p: vec3f, eye: vec3f) -> vec3f {
  let head = abs(p.x) > .43; let side = sign(p.x); let middle = select(vec2f(side * select(.0975, .292, abs(p.x) > .195), .6395), vec2f(side * .5575, .6065), head); let half = select(vec2f(.072), vec2f(.110, .060), head);
  let q = (vec2f(p.x, p.z) - middle) / half; let t = vec2f(eye.x, eye.z + .03 * eye.y) / max(eye.y, .08); let off = dot(t, t); let r = length(q);
  // ribs of the glass, as long as they are wider than a pixel; each one bends the light a little differently
  let x = (p.x - middle.x) / select(.0118, .0092, head); let fine = 1 - smoothstep(.25, .6, fwidth(x)); let rib = i32(floor(x)) + 64; let u = fract(x) * 2 - 1; let own = hash1(u32(rib) + select(0u, 97u, head) + select(0u, 31u, side > 0)) - .5;
  let d = q - clamp(t * 1.5, vec2f(-.85), vec2f(.85)) + vec2f((u * .16 + own * .20) * fine, 0); let hot = exp(-dot(d, d) * select(4.6, 3.6, head)) + .8 * exp(-dot(d, d) * 24);
  let power = 6 * exp(-off * 60) + 4.2 * exp(-off * 2.2) + .9 / (1 + off * .4);
  let c = u - clamp(t.x * 1.6, -.7, .7); let line = mix(1.0, .42 + 1.5 * exp(-c * c * 7), fine) * (1 + .8 * own * fine);
  // the rest of the reflector: rings of the paraboloid, brighter towards the rim that faces the eye
  let ring = .75 + .25 * cos(r * 19 + own * 2 * fine); let rest = (.16 + .55 * exp(-off * 1.1)) * ring * line * (.75 + .35 * dot(q, t / (1 + sqrt(off))));
  // bulb with its shield in the middle, dark rim
  let bulb = .30 + .70 * smoothstep(.13, .21, length(vec2f(q.x * select(1.0, 1.83, head), q.y))); let edge = select(1 - smoothstep(.88, 1.0, r), (1 - smoothstep(.92, 1.0, abs(q.x))) * (1 - smoothstep(.87, 1.0, abs(q.y))), head);
  return (mix(vec3f(1, .74, .42), vec3f(1, .90, .72), sat(hot)) * (power * hot * mix(1.0, line, .55)) + vec3f(1, .86, .66) * rest) * (bulb * (.10 + .90 * edge));
}
