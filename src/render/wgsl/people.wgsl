// People beside the road (src/world/people.ts, docs/people.md). Comes after SHARED_GROUND.
struct Person { foot: vec4f, place: vec4f, head: vec4f, colours: array<vec4u, 2>, ground: vec4f }        // foot (world), turn · s, d, height, size · turn of the head, seed, then of a person: place in the step, how much it walks; of a thing: how far it has tipped over, world · eight colours 0xRRGGBB · slope of the ground, size of the dark spot, how much longer it is than wide
@group(2) @binding(0) var<storage, read> people: array<Person>;

struct PeopleVertex { @location(0) pos: vec3f, @location(1) nrm: vec3f, @location(2) k: vec3f }        // k = slot of the colour, brightness, 1 = part of the head
struct PeopleIn {
  @builtin(position) pos: vec4f,
  @location(0) rel: vec3f,
  @location(1) n: vec3f,
  @location(2) own: vec3f,                            // place on the person before any turn, metres
  @location(3) place: vec3f,                          // s, d, height
  @location(4) shade: f32,
  @location(5) @interpolate(flat) slot: u32,
  @location(6) @interpolate(flat) colour: vec3f,
  @location(7) @interpolate(flat) seed: f32,
}
fn people_turn(v: vec3f, a: f32) -> vec3f { let s = sin(a); let c = cos(a); return vec3f(v.x * c + v.y * s, v.y * c - v.x * s, v.z); }
fn people_colour(u: u32) -> vec3f { return pow(vec3f(f32((u >> 16u) & 255u), f32((u >> 8u) & 255u), f32(u & 255u)) / 255, vec3f(2.2)); }

@vertex fn people_vs(v: PeopleVertex, @builtin(instance_index) id: u32) -> PeopleIn {
  let p = people[id]; var o: PeopleIn; var at = v.pos; var n = v.nrm; if (v.k.z > .5) { at = people_turn(at, p.head.x); n = people_turn(n, p.head.x); }
  // some are slim, some stout; the face stays as it is
  if (p.head.y < 1.5) { let stout = mix(.93, 1.16, fract(p.head.y * 11.7)); at = vec3f(at.xy * mix(stout, 1, smoothstep(1.30, 1.46, at.z)), at.z); }
  // the weight is on one leg: nobody stands like a post
  let lean = select(p.head.y - .5, 0, p.head.y > 1.5) * .05; at.x += lean * at.z * (2.2 - at.z); at.y += select(fract(p.head.y * 7.3) - .4, 0, p.head.y > 1.5) * .03 * at.z * at.z;
  if (p.head.y < 1.5 && p.head.w > .01) { let side = select(-1., 1., v.pos.x > 0); let low = max(.92 - v.pos.z, 0); if (v.k.x > 2.5 && v.k.x < 4.5) { let a = sin(p.head.z) * side * p.head.w; at.y += a * low * .42; at.z += max(cos(p.head.z) * side, 0) * p.head.w * low * .12; } }
  var body = people_turn(at, p.foot.w) * p.place.w; n = people_turn(n, p.foot.w);
  if (p.head.y > 1.5) { let a = length(p.head.zw); if (a > .001) { let k = p.head.zw / a; let c = cos(a); let s = sin(a); let b = dot(body.xy, k); let m = dot(n.xy, k); body = vec3f(body.xy + k * (b * c + body.z * s - b), body.z * c - b * s); n = vec3f(n.xy + k * (m * c + n.z * s - m), n.z * c - m * s); } }
  var rel = p.foot.xyz - V.cam + body; if (V.kind == 1) { let below = dot(V.mirrorClip.xyz, rel + V.cam) + V.mirrorClip.w; if (below < 0) { rel -= V.mirrorClip.xyz * below; } }
  let slot = u32(v.k.x + .5); o.pos = V.viewProj * vec4f(rel, 1); o.rel = rel; o.n = n; o.own = v.pos; o.place = vec3f(p.place.xy, p.place.z + at.z * p.place.w); o.shade = v.k.y; o.slot = slot; o.colour = people_colour(p.colours[slot >> 2u][slot & 3u]); o.seed = p.head.y; return o;
}

/** Sky that a part of the body sees: less between the legs, under the arms and close to the grass. */
fn people_open(i: PeopleIn) -> f32 { return mix(.45, 1, smoothstep(0, .7, i.own.z)) * mix(.8, 1, smoothstep(.0, .16, abs(i.own.x) + i.own.y * .5)); }
/** Painted capitals: distance to the strokes of a letter, 4 wide and 6 high from its lower left corner. */
fn people_line(p: vec2f, a: vec2f, b: vec2f) -> f32 { let d = b - a; return length(p - a - d * sat(dot(p - a, d) / dot(d, d))); }
fn people_ring(p: vec2f, c: vec2f, h: vec2f, r: f32) -> f32 { let q = abs(p - c) - h + r; return abs(length(max(q, vec2f(0))) + min(max(q.x, q.y), 0) - r); }
fn people_letter(k: u32, p: vec2f) -> f32 {
  let stem = people_line(p, vec2f(0), vec2f(0, 6));
  switch k {
    case 0u: { return min(stem, people_line(p, vec2f(0), vec2f(3.4, 0))); }                                                                     // L
    case 1u: { return people_ring(p, vec2f(2, 3), vec2f(2, 3), 1.9); }                                                                          // O
    case 2u: { return min(min(stem, people_line(p, vec2f(4, 0), vec2f(4, 6))), min(people_line(p, vec2f(0, 6), vec2f(2, 2.4)), people_line(p, vec2f(2, 2.4), vec2f(4, 6)))); }        // M
    case 3u: { return min(stem, min(select(people_ring(p, vec2f(1.5, 4.6), vec2f(2.1, 1.4), 1.3), 9., p.x < 0), select(people_ring(p, vec2f(1.6, 1.6), vec2f(2.4, 1.6), 1.5), 9., p.x < 0))); }        // B
    case 4u: { return min(min(people_line(p, vec2f(0), vec2f(2, 6)), people_line(p, vec2f(4, 0), vec2f(2, 6))), people_line(p, vec2f(.8, 2), vec2f(3.2, 2))); }        // A
    case 5u: { return min(min(stem, people_line(p, vec2f(1.8, 2.8), vec2f(3.9, 0))), select(people_ring(p, vec2f(1.5, 4.4), vec2f(2.3, 1.6), 1.5), 9., p.x < 0)); }        // R
    case 6u: { return min(stem, select(people_ring(p, vec2f(1, 3), vec2f(3, 3), 2.4), 9., p.x < 0)); }                                          // D
    case 7u: { return select(people_ring(p, vec2f(2, 3), vec2f(2, 3), 1.9), min(length(p - vec2f(3.9, 4.3)), length(p - vec2f(3.9, 1.7))), p.x > 2.6 && abs(p.y - 3) < 1.3); }        // C
    case 8u: { return min(people_line(p, vec2f(2, 0), vec2f(2, 2.8)), min(people_line(p, vec2f(2, 2.8), vec2f(0, 6)), people_line(p, vec2f(2, 2.8), vec2f(4, 6)))); }        // Y
    case 10u: { return people_line(p, vec2f(2, 0), vec2f(2, 6)); }                                                                              // I
    case 11u: { return min(min(stem, people_line(p, vec2f(4, 0), vec2f(4, 6))), people_line(p, vec2f(0, 3), vec2f(4, 3))); }                    // H
    case 12u: { return min(min(stem, people_line(p, vec2f(0), vec2f(3.5, 0))), min(people_line(p, vec2f(0, 3), vec2f(3, 3)), people_line(p, vec2f(0, 6), vec2f(3.5, 6)))); }        // E
    case 13u: { return min(people_line(p, vec2f(3.6, 1.8), vec2f(3.6, 6)), select(people_ring(p, vec2f(1.8, 1.8), vec2f(1.8, 1.8), 1.7), 9., p.y > 1.8)); }        // J
    case 14u: { let r = people_ring(p, vec2f(2, 3), vec2f(2.3, 3), 2.1); return min(select(r, 9., p.x > 2.4 && p.y < 1.9), min(people_ring(p, vec2f(2, 3), vec2f(1, 1.2), .95), people_line(p, vec2f(3, 2), vec2f(3.3, 1.8)))); }        // @
    case 15u: { return min(people_line(p, vec2f(0, 0), vec2f(4, 6)), people_line(p, vec2f(0, 6), vec2f(4, 0))); }                               // X
    default: { return 9; }
  }
}
const NAME = array<u32, 17>(0u, 1u, 2u, 3u, 4u, 5u, 6u, 9u, 5u, 4u, 7u, 9u, 5u, 4u, 0u, 0u, 8u);        // LOMBARD RAC RALLY
const INVITE = array<u32, 14>(15u, 9u, 14u, 2u, 10u, 7u, 11u, 4u, 0u, 2u, 4u, 6u, 12u, 13u);        // X @MICHALMADEJ: the account in src/ui/identity.ts
fn people_invite(u: f32, v: f32, w: f32) -> f32 { let k = i32(floor(u / 6)); if (k < 0 || k > 13) { return 0; } var name = INVITE; return 1 - smoothstep(.62 - w * .7, .62 + w * .7, people_letter(name[k], vec2f(u - f32(k) * 6 - 1, v))); }
/** u: six per letter, v: up from the foot of the letters, w = width of a pixel */
fn people_name(u: f32, v: f32, w: f32) -> f32 { let k = i32(floor(u / 6)); if (k < 0 || k > 16) { return 0; } var name = NAME; return 1 - smoothstep(.52 - w * .7, .52 + w * .7, people_letter(name[k], vec2f(u - f32(k) * 6 - 1, v))); }
/** What is painted on the face of a board: seed 3 = the name of the rally, 4 = arrow to the left, 5 = to the right, 7 = the banner of the fans. Seen from the front, x runs to the left. */
fn people_print(i: PeopleIn, c: vec3f, pixel: f32, side: f32) -> vec3f {
  if (i.slot != 7u || i.seed < 2.5 || abs(i.n.z) > .5) { return c; } let q = i.own; let blur = max(pixel, 1e-4) * .7; let ink = vec3f(.02, .022, .03);
  if (i.seed < 3.5) { let u = (1.05 - q.x) / 2.1 * 102; let v = (q.z - 1.125) / .25 * 6; return mix(mix(c, vec3f(.045, .07, .20), people_name(u, v, max(blur / 2.1 * 102, .02))), vec3f(.42, .03, .025), smoothstep(.18, .18 + blur, abs(q.z - 1.25))); }
  if (i.seed > 6.5) {
    // painted by hand: the letters dance a little, the paint is uneven; the back shows the same words
    let u = (1.92 - side * q.x) / 3.84 * 84; let k = floor(u / 6); let hang = .07 * (1 - q.x * q.x / 4.41); let v = (q.z + hang - 1.955 - .018 * sin(k * 2.3)) / .39 * 6; let paint = people_invite(u, v, max(blur / 3.84 * 84, .03));
    return mix(c * (.93 + .07 * sin(q.x * 9 + 2 * q.z)), select(vec3f(.018, .025, .33), vec3f(.75, .10, .012), k < .5), paint * (.90 + .10 * sin(u * 1.7 + v)));
  }
  let x = -q.x * select(1., -1., i.seed < 4.5); let z = abs(q.z - 1.05); let head = min(x + .04, .26 - x - z * 1.3); let shaft = min(min(x + .27, .02 - x), .055 - z); return mix(c, ink, smoothstep(-blur, blur, max(head, shaft)));
}
/** Washed cloth of the time is duller than the colour of the thread; only the vest of the marshals shines. */
fn people_worn(i: PeopleIn) -> vec3f { let pixel = fwidth(i.own.x) + fwidth(i.own.z); /* -1 where x runs to the right in the picture */ let side = select(-1., 1., dpdx(i.own.x) * dpdy(i.own.z) > dpdy(i.own.x) * dpdx(i.own.z)); let c = i.colour * i.shade; if (i.seed > 1.5) { return people_print(i, c, pixel, side); } let dull = select(0., .38, i.slot == 2u || i.slot == 3u || i.slot == 5u || i.slot == 6u); return mix(c, vec3f(dot(c, vec3f(.21, .72, .07))), dull); }
fn people_surface(i: PeopleIn) -> Surface {
  var s = surface_default(); let n = normalize(i.n); s.geo = n; s.normal = n; s.albedo = people_worn(i); s.ao = people_open(i); s.rough = .8; s.f0 = .02; let near = 1 - smoothstep(6, 22, length(i.rel)); let q = i.own;
  if (i.seed > 1.5) { s.ao = mix(.5, 1, smoothstep(0, .4, q.z)); s.rough = select(.55, .18, i.slot == 0u && q.z > 1.2); return s; }
  if (i.slot == 0u && q.z > 1.5 && q.y > 0 && abs(q.x) < .07) {
    // eyes, brows and mouth: a few dark places are enough at this distance
    let e = vec2f(abs(q.x) - .031, q.z - 1.672); let eye = exp(-dot(e * vec2f(75, 130), e * vec2f(75, 130))); let brow = exp(-pow((q.z - 1.694) * 160, 2)) * smoothstep(.058, .045, abs(q.x)) * smoothstep(.008, .016, abs(q.x)); let mouth = exp(-pow((q.z - 1.585) * 190, 2)) * smoothstep(.030, .018, abs(q.x));
    s.albedo *= 1 - .72 * eye - .45 * brow; s.albedo = mix(s.albedo, vec3f(.30, .10, .08), mouth * .6); s.albedo = mix(s.albedo, s.albedo * vec3f(1.12, .80, .74), .5 * exp(-dot((vec2f(abs(q.x) - .043, q.z - 1.63)) * 40, (vec2f(abs(q.x) - .043, q.z - 1.63)) * 40)));        // cheeks in the frost
    if (i.seed > .62) { s.albedo *= 1 - .45 * smoothstep(1.605, 1.575, q.z); } s.rough = .5;
  } else if (i.slot == 2u) {
    // quilted jackets in rolls, waxed ones with folds
    if (i.seed < .45) { let w = q.z / .085; let c = abs(fract(w) - .5) * 2; let seam = smoothstep(.72, 1, c); s.normal = normalize(n + vec3f(0, 0, sign(fract(w) - .5)) * seam * .16 * near); s.ao *= 1 - .28 * near * seam; s.rough = .55; }
    else { let w = sin(q.z * 37 + q.x * 21 + i.seed * 40) * sin(q.x * 29 - q.z * 13) * .07 * near; s.normal = normalize(n + vec3f(w, -w, w)); s.rough = .62; }
  } else if (i.slot == 3u) { let w = sin(q.z * 52 + q.y * 30 + i.seed * 60) * smoothstep(.9, .3, q.z) * .18 * near; s.normal = normalize(n + vec3f(0, 0, w)); s.albedo *= mix(1, .72, smoothstep(.45, .1, q.z)); s.rough = .9; }
  else if (i.slot == 4u) { s.rough = .4; s.albedo *= mix(.75, 1, smoothstep(.02, .2, q.z)); }
  else if (i.slot == 5u) { s.normal = normalize(n + vec3f(0, 0, 1) * sin(q.z * 900) * .1 * near); s.rough = .95; }
  // wool, cotton and waxed cloth have no bright edge against the sky; only skin and rubber keep some
  if (i.slot == 2u || i.slot == 3u || i.slot >= 5u) { s.f0 = .008; s.rough = max(s.rough, .85); }
  return s;
}
@fragment fn people_fs(i: PeopleIn) -> @location(0) vec4f { let s = people_surface(i); return vec4f(shade(s, i.rel, ambient_fetch(i.place.xy, i.place.z), sun_visible(i.rel, s.geo, i.pos.xy), vec3f(0)), 1); }
fn people_plain(rel: vec3f, place: vec3f, c: vec3f, n: vec3f, ao: f32) -> vec4f { var o = c * ambient_eval(ambient_fetch(place.xy, place.z), n) * ao; if (F.sun > 0) { let NoL = dot(n, F.sunDir); if (NoL > 0) { o += F.sunColor * F.sun * sun_visible_vertex(rel) * NoL * c / PI; } } return vec4f(o + dark_lamps(rel, n, 0, c * ao), 1); }
@fragment fn people_far(i: PeopleIn) -> @location(0) vec4f { return people_plain(i.rel, i.place, people_worn(i), normalize(i.n), people_open(i)); }

// ---------------------------------------------------------------- dark spots on the ground
struct SpotIn { @builtin(position) pos: vec4f, @location(0) at: vec2f, @location(1) @interpolate(flat) deep: f32 }
@vertex fn spot_vs(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> SpotIn {
  let p = people[id]; let e = vec2f(select(-1., 1., k == 1u || k == 2u || k == 4u), select(-1., 1., k == 2u || k == 4u || k == 5u)); let b = people_turn(vec3f(e * p.ground.z * vec2f(1, p.ground.w), 0), p.foot.w).xy; var o: SpotIn; let rel = p.foot.xyz - V.cam;
  // a little nearer to the eye than the ground, more so far away
  let q = rel + vec3f(b, dot(b, p.ground.xy) + .055); o.pos = V.viewProj * vec4f(q * (1 - .004), 1); o.at = e; o.deep = select(.68, .75, p.ground.z > 1) * (1 - smoothstep(40, 70, length(rel))); return o;
}
@fragment fn spot_fs(i: SpotIn) -> @location(0) vec4f { let r = length(i.at); return vec4f(vec3f(1 - i.deep * .8 * pow(max(1 - r, 0.), 1.3)), 1); }
@fragment fn spot_far(i: SpotIn) -> @location(0) vec4f { return vec4f(1); }

// ---------------------------------------------------------------- tape between stakes
struct RopeVertex { @location(0) pos: vec3f, @location(1) nrm: vec3f, @location(2) uv: vec2f, @location(3) place: vec3f }        // uv: metres along the tape, 0 .. 1 across; across < 0 = stake
struct RopeIn { @builtin(position) pos: vec4f, @location(0) rel: vec3f, @location(1) n: vec3f, @location(2) uv: vec2f, @location(3) place: vec3f }
@vertex fn rope_vs(v: RopeVertex) -> RopeIn { var o: RopeIn; o.rel = v.pos - V.cam; o.pos = V.viewProj * vec4f(o.rel, 1); o.n = v.nrm; o.uv = v.uv; o.place = v.place; return o; }
fn rope_wave(x: f32, w: f32) -> f32 { let a = x - w * .5; let b = x + w * .5; return ((floor(b) * .5 + max(fract(b) - .5, 0)) - (floor(a) * .5 + max(fract(a) - .5, 0))) / w; }
fn rope_colour(i: RopeIn) -> vec3f { let x = i.uv.x * 2.5 + i.uv.y * .25; let c = mix(vec3f(.62, .62, .60), vec3f(.55, .025, .02), rope_wave(x, max(fwidth(x), 1e-4))); return select(c, vec3f(.20, .14, .085), i.uv.y < 0); }
@fragment fn rope_fs(i: RopeIn) -> @location(0) vec4f { var s = surface_default(); let n = normalize(i.n); s.geo = select(-n, n, dot(n, i.rel) <= 0); s.normal = s.geo; s.albedo = rope_colour(i); s.rough = .45; return vec4f(shade(s, i.rel, ambient_fetch(i.place.xy, i.place.z), sun_visible(i.rel, s.geo, i.pos.xy), vec3f(0)), 1); }
@fragment fn rope_far(i: RopeIn) -> @location(0) vec4f { let n = normalize(i.n); return people_plain(i.rel, i.place, rope_colour(i), select(-n, n, dot(n, i.rel) <= 0), 1); }
