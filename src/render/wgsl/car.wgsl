// The car: vertices, light, materials. Needs car_common in front of it.
struct SetU { prt: array<vec4f, 6>, ind: array<vec4f, 6>, fill: f32, emit: f32, inside: f32, mirrored: f32, morphFirst: u32, morphCount: u32, morphScale: f32, morphAngles: u32 }
@group(2) @binding(0) var tBase: texture_2d<f32>;
@group(2) @binding(1) var tNrm: texture_2d<f32>;
@group(2) @binding(2) var tOrm: texture_2d<f32>;
@group(2) @binding(3) var tPrt: texture_2d_array<f32>;
@group(2) @binding(4) var tInd: texture_2d_array<f32>;
@group(2) @binding(5) var tEmit: texture_2d<f32>;
@group(2) @binding(6) var tFill: texture_2d<f32>;
@group(2) @binding(7) var<uniform> U: SetU;
@group(2) @binding(8) var<storage, read> morphPos: array<vec2u>;
@group(2) @binding(9) var<storage, read> morphNrm: array<u32>;

struct CarIn { @builtin(vertex_index) vi: u32, @builtin(instance_index) id: u32, @location(0) pos: vec4f, @location(1) nrm: vec2f, @location(2) tan: vec4f, @location(3) uv: vec2f }
struct CarOut { @builtin(position) pos: vec4f, @location(0) p: vec3f, @location(1) normal: vec3f, @location(2) tangent: vec4f, @location(3) uv: vec2f, @location(4) @interpolate(flat) id: u32, @location(5) rel: vec3f, @location(6) was: vec3f }   // was: where this point has been one frame ago, car space of then

fn apply(n: Node, p: vec3f) -> vec3f { let q = vec4f(p, 1); return vec3f(dot(n.m0, q), dot(n.m1, q), dot(n.m2, q)); }
fn turn(n: Node, v: vec3f) -> vec3f { return vec3f(dot(n.m0.xyz, v), dot(n.m1.xyz, v), dot(n.m2.xyz, v)); }
/** Straps and cable follow the head with a share per vertex. */
fn placed(v: CarIn, N: Node, p: vec3f) -> vec3f { let q = apply(N, p); if (N.lo.w < .5) { return q; } return mix(q, apply(nodes[u32(N.lo.w) - 1u], q), v.pos.w); }
struct Local { p: vec3f, n: vec3f }
fn morphs(v: CarIn) -> bool { return U.morphCount > 0u && v.vi >= U.morphFirst && v.vi < U.morphFirst + U.morphCount; }
/** Place at the angle the steering wheel had one frame ago. */
fn place_was(v: CarIn, N: Node) -> vec3f {
  let k = clamp(C.steerPrev, 0, f32(U.morphAngles) - 1.001); let a = u32(k); let i = v.vi - U.morphFirst; let A = morphPos[a * U.morphCount + i]; let B = morphPos[(a + 1u) * U.morphCount + i];
  let da = vec3f(f32(i32(A.x << 16u) >> 16u), f32(i32(A.x) >> 16u), f32(i32(A.y << 16u) >> 16u)); let db = vec3f(f32(i32(B.x << 16u) >> 16u), f32(i32(B.x) >> 16u), f32(i32(B.y << 16u) >> 16u)); return N.lo.xyz + N.size.xyz * v.pos.xyz + mix(da, db, k - f32(a)) * U.morphScale;
}
fn pose_at(k: u32, v: CarIn, N: Node) -> vec4f { let A = morphPos[(U.morphAngles + k) * U.morphCount + v.vi - U.morphFirst]; return vec4f(N.lo.xyz + N.size.xyz * v.pos.xyz + vec3f(f32(i32(A.x << 16u) >> 16u), f32(i32(A.x) >> 16u), f32(i32(A.y << 16u) >> 16u)) * U.morphScale, f32(A.y >> 16u) / 65535); }
fn normal_at(k: u32, v: CarIn) -> vec3f { let i = (U.morphAngles + k) * U.morphCount + v.vi - U.morphFirst; return oct_decode(unpack4x8snorm(morphNrm[i >> 1u] >> ((i & 1u) * 16u)).xy); }
/** Right arm between rim (0) and gear lever (1), see reach.ts: a parabola through rim, way and lever. p = place on the rim, car space. */
fn reached(v: CarIn, N: Node, p: vec3f, t: f32) -> vec3f { if (t <= 0 || !morphs(v)) { return p; } let l = pose_at(1u, v, N); if (l.w <= 0) { return p; } return p * (2 * (t - .5) * (t - 1)) + pose_at(0u, v, N).xyz * (4 * t * (1 - t)) + (l.xyz + C.knob.xyz * l.w) * (2 * t * (t - .5)); }
fn back(n: Node, p: vec3f) -> vec3f { let q = vec4f(p, 1); return vec3f(dot(n.p0, q), dot(n.p1, q), dot(n.p2, q)); }
fn local(v: CarIn, N: Node) -> Local {
  var o: Local; o.p = N.lo.xyz + N.size.xyz * v.pos.xyz; o.n = oct_decode(v.nrm);
  if (morphs(v)) {                                                                             // sleeves, gloves and belts follow the steering wheel
    let k = clamp(C.steer, 0, f32(U.morphAngles) - 1.001); let a = u32(k); let f = k - f32(a); let i = v.vi - U.morphFirst; let A = morphPos[a * U.morphCount + i]; let B = morphPos[(a + 1u) * U.morphCount + i];
    let da = vec3f(f32(i32(A.x << 16u) >> 16u), f32(i32(A.x) >> 16u), f32(i32(A.y << 16u) >> 16u)); let db = vec3f(f32(i32(B.x << 16u) >> 16u), f32(i32(B.x) >> 16u), f32(i32(B.y << 16u) >> 16u)); o.p += mix(da, db, f) * U.morphScale;
    let ia = a * U.morphCount + i; let ib = ia + U.morphCount; let na = unpack4x8snorm(morphNrm[ia >> 1u] >> ((ia & 1u) * 16u)).xy; let nb = unpack4x8snorm(morphNrm[ib >> 1u] >> ((ib & 1u) * 16u)).xy; o.n = normalize(mix(oct_decode(na), oct_decode(nb), f));
  }
  return o;
}
/** Seen from outside, body and cabin get the shape of the car that is driven (forms.ts). */
fn bent(N: Node) -> bool { return N.size.w == 1 && C.formB.w > .5; }
/** Upper bodies give way to the forces (crew.ts): node of the driver = 2, of the co-driver = 3; was = 1 for one frame ago. */
fn lean(v: CarIn, N: Node, was: u32) -> vec3f { if (N.size.w < 1.5) { return vec3f(0); } return C.lean[(u32(N.size.w) - 2u) * 2u + was].xyz * (v.pos.w / .65); }
@vertex fn car_vertex(v: CarIn) -> CarOut {
  let N = nodes[v.id & 255u]; let l = local(v, N); var o: CarOut; o.p = reached(v, N, placed(v, N, l.p), C.reach) + lean(v, N, 0u); o.normal = turn(N, l.n); if (C.reach > 0 && morphs(v)) { o.normal = normalize(mix(o.normal, normal_at(1u, v), step(1e-4, pose_at(1u, v, N).w) * C.reach)); } if (bent(N)) { o.normal = form_normal(o.p, o.normal, C.formA, C.formB); o.p = form(o.p, C.formA, C.formB); } o.tangent = vec4f(turn(N, oct_decode(v.tan.xy)), sign(v.tan.z)); o.uv = v.uv; o.id = v.id | select(0u, 200u << 8u, v.pos.w > .7); o.rel = to_world(o.p - C.cam); if (V.kind == 1) { o.rel = to_world(o.p) + (F.carPos - V.cam); } o.pos = V.viewProj * vec4f(o.rel, 1);
  var a = l.p; if (C.steerPrev != C.steer && morphs(v)) { a = place_was(v, N); } let q = apply(N, a); o.was = back(N, q); if (C.reach + C.reachPrev > 0) { o.was = reached(v, N, o.was, C.reachPrev); } if (N.lo.w >= .5) { let T = nodes[u32(N.lo.w) - 1u]; o.was = mix(o.was, back(T, apply(T, q)), v.pos.w); } o.was += lean(v, N, 1u); return o;
}
/** Second target of the cabin: how far the point has moved in the picture since the last frame, without the jitter. */
struct Two { @location(0) color: vec4f, @location(1) step: vec2f }
fn moved(i: CarOut) -> vec2f { let a = V.viewProjStill * vec4f(i.rel, 1); let b = C.prevClip * vec4f(i.was, 1); if (b.w <= 0) { return vec2f(0); } return vec2f(a.x / a.w - b.x / b.w, b.y / b.w - a.y / a.w) * .5; }
@vertex fn car_depth(v: CarIn) -> @builtin(position) vec4f { let N = nodes[v.id & 255u]; var p = reached(v, N, placed(v, N, local(v, N).p), C.reach) + lean(v, N, 0u); if (bent(N)) { p = form(p, C.formA, C.formB); } return C.shadow * vec4f(p, 1); }

// ---------------------------------------------------------------- light
/** The co-driver is the driver seen in a mirror (mate.py): the light baked for one direction comes for him from the other side. */
fn lobe_of(i: u32) -> u32 { return select(i, (i & 24u) | ((8u - (i & 7u)) & 7u), U.mirrored > .5); }
struct Lit { diffuse: vec3f, spec: vec3f, open: f32 }
/** Light from the 24 lobes: soft part and wide highlights. n with bump, g without. least = light that gets everywhere: heads move, and where the helmet lay against the seat no light has been baked (202 = helmets). */
fn lobe_light(uv: vec2f, n: vec3f, g: vec3f, v: vec3f, rough: f32, NoV: f32, least: f32) -> Lit {
  var o: Lit; let a2 = min(rough * rough * rough * rough + .035, 1.0); var D = vec3f(0); var W = 0.0; var open = 0.0; let first = select(72u, 0u, U.inside > .5);
  for (var k = 0u; k < 8u; k++) {
    let q = textureSample(tPrt, linearClamp, uv, k).rgb;
    for (var c = 0u; c < 3u; c++) {
      let i = k * 3u + c; let from_ = lobe_of(i); let L = lobes[first + from_]; let l = lobes[24u + from_].xyz; let T = max(q[c] * q[c] * U.prt[i >> 2u][i & 3u], least * (.5 + .5 * dot(g, l))); let e = L.rgb * T; o.diffuse += e; let w = L.w * T; D += l * w; W += w; open += T;
      let NoL = max(dot(n, l), .08); let h = normalize(l + v); let NoH = sat(dot(n, h)); let d = (NoH * a2 - NoH) * NoH + 1; let G = .5 / (NoL * sqrt(NoV * NoV * (1 - a2) + a2) + NoV * sqrt(NoL * NoL * (1 - a2) + a2)); let m = 1 - sat(dot(v, h)); let m2 = m * m;
      o.spec += e * (a2 / (d * d) * G) * (1 + (24.0 * m2 * m2 * m));                                     // PI of the irradiance and 1 / PI of D cancel; the bracket is Fresnel relative to f0 = .04
    }
  }
  // the bump turns the surface towards or away from where the light comes from
  let len = length(D); let f = len / max(W, 1e-6); if (len > 1e-7) { let d = D / len; o.diffuse *= max((1 - f) + f * max(dot(n, d), 0), .05) / max((1 - f) + f * max(dot(g, d), 0), .15); }
  o.open = open; return o;
}
fn indirect_sun(uv: vec2f) -> vec3f { var s = vec3f(0); for (var k = 0u; k < 8u; k++) { let q = textureSample(tInd, linearClamp, uv, k).rgb; let t = q * q; s += lobes[48u + lobe_of(k * 3u)].rgb * (t.r * U.ind[(k * 3u) >> 2u][(k * 3u) & 3u]) + lobes[48u + lobe_of(k * 3u + 1u)].rgb * (t.g * U.ind[(k * 3u + 1u) >> 2u][(k * 3u + 1u) & 3u]) + lobes[48u + lobe_of(k * 3u + 2u)].rgb * (t.b * U.ind[(k * 3u + 2u) >> 2u][(k * 3u + 2u) & 3u]); } return s; }

/** Height on the strip under the windscreen, 0 at its foot, 1 at the pane: hero.py leaves it in the tangent. */
fn lip_of(i: CarOut) -> f32 { return max(i.tangent.x, 0.0) / max(max(i.tangent.x, 0.0) + max(i.tangent.z, 0.0), 1e-4); }
/** Soft patches, 0 to 1, one to a unit. */
fn patches(p: vec2f) -> f32 { let c = floor(p); let f = p - c; let u = f * f * (3 - 2 * f); let k = vec2u(vec2i(c) + 4096); let h = vec4f(hash1(k.x + k.y * 9973u), hash1(k.x + 1u + k.y * 9973u), hash1(k.x + (k.y + 1u) * 9973u), hash1(k.x + 1u + (k.y + 1u) * 9973u)); return mix(mix(h.x, h.y, u.x), mix(h.z, h.w, u.x), u.y); }
struct Mat { base: vec3f, coat: f32, n: vec3f, rough: f32, g: vec3f, metal: f32, cavity: f32 }
fn material(i: CarOut) -> Mat {
  var m: Mat; let b = textureSampleBias(tBase, linearRepeat, i.uv, -.5); let q = textureSampleBias(tNrm, linearRepeat, i.uv, -.5); let o = textureSampleBias(tOrm, linearRepeat, i.uv, -.5);        // the repeating sampler is the anisotropic one: lettering on the bonnet stays sharp at a flat angle
  m.base = b.rgb; m.coat = o.r; m.rough = clamp(o.g, .03, 1); m.metal = o.b; m.cavity = q.b;
  m.g = normalize(i.normal); let t = normalize(i.tangent.xyz - m.g * dot(m.g, i.tangent.xyz)); let bt = cross(m.g, t) * i.tangent.w; let k = q.rg * 2 - 1; let z = sqrt(max(1 - dot(k, k), .02)); m.n = normalize(t * k.x + bt * k.y + m.g * z);
  if (((i.id >> 8u) & 255u) == 200u) {        // the scuttle, see shade_opaque: grained plastic with dust that gathers low down and in the corners, over it the rubber of the pane
    let up = lip_of(i); let rubber = smoothstep(.86, .90, up); let q = vec2f(i.p.x, i.p.z + .4 * i.p.y); let grain = patches(q * 260) - .5; let dust = smoothstep(.42, .85, patches(q * 9) * .6 + patches(q * 31) * .4 + .16 * smoothstep(.35, .70, abs(i.p.x)) - .12 * up) * (1 - rubber);
    m.base = mix(mix(vec3f(.115) * (1 + .5 * grain), vec3f(.30, .255, .20), dust * .55), vec3f(.032), rubber); m.coat = 0; m.rough = mix(.50 + .2 * grain + .3 * dust, .34, rubber); m.metal = 0; m.cavity = .57; m.n = m.g;
  }
  return m;
}
/** Rain on the bodywork: beads that stay on the wax, one in a cell of a grid on the surface, most of them on what looks up. Returns the bent direction of the surface and, in w, how much water stands here. */
fn beads(p: vec3f, fw: vec3f, g: vec3f, rain: f32) -> vec4f {
  let a = abs(g); var q = p.yz; var wide = max(fw.y, fw.z); var x = vec3f(0, 1, 0); var y = vec3f(0, 0, 1); if (a.z >= a.x && a.z >= a.y) { q = p.xy; wide = max(fw.x, fw.y); x = vec3f(1, 0, 0); y = vec3f(0, 1, 0); } else if (a.y >= a.x) { q = p.xz; wide = max(fw.x, fw.z); x = vec3f(1, 0, 0); }
  var bend = vec2f(0); var water = 0.0;
  for (var k = 0; k < 2; k++) {
    let size = select(.0052, .0118, k == 0); let seen = 1 - smoothstep(.16, .42, wide / size); if (seen <= 0) { continue; }
    let u = q / size; let c = floor(u); let i = (u32(c.x + 1024) * 1973u) ^ (u32(c.y + 1024) * 92821u) ^ (u32(k) * 26699u); let h = vec3f(hash1(i), hash1(i + 71u), hash1(i + 163u)); if (h.z > rain * select(.42, .60, a.z > .5)) { continue; }
    let r = .20 + .24 * fract(h.z * 37.7); let d = (fract(u) - .5 - (h.xy - .5) * (1 - 2 * r)) / r; let e = dot(d, d); if (e < 1) { bend += d * (.95 * seen); water = max(water, seen * (1 - e * e)); }
  }
  // threads of water that have run down what stands upright
  if (a.z < .8) {
    let W = .034; let seen = 1 - smoothstep(.10, .30, wide / W); if (seen > 0) { let c = floor(q.x / W); let h = vec3f(hash1(u32(c + 4096) * 7919u), hash1(u32(c + 4096) * 104729u + 7u), hash1(u32(c + 4096) * 1299709u + 3u));
      if (h.x < rain * .30) { let e = (fract(q.x / W) - .5 - (h.y - .5) * .3 - .17 * (patches(vec2f(q.y * 23, h.y * 90)) - .5) * 2 - .06 * sin(q.y * 71 + h.z * 9)) / (.05 + .04 * patches(vec2f(q.y * 60, h.x * 70))); let far = smoothstep(.50, .72, patches(vec2f(q.y * (7 + 8 * h.y), h.z * 50))); if (abs(e) < 1) { bend.x += e * .75 * seen * far; water = max(water, (1 - e * e) * seen * far); } } }
  }
  return vec4f(normalize(g + x * bend.x + y * bend.y), water);
}
/** how strongly the lit road shines back, for head lamps of strength 1 */
const NIGHT_ROAD = .085;
/** lamp over the co-driver's book */
const MAP_LAMP = .011;
/** Everything that reaches the eye from a point of the car. */
fn car_shade(i: CarOut, m: Mat) -> vec3f {
  let fw = fwidth(i.p); let bent = length(fwidth(m.g));                                  // WGSL allows it only outside of every branch
  let v = normalize(to_car(-i.rel)); var n = m.n; if (dot(n, v) < .02) { n = normalize(n + v * (.02 - dot(n, v)) * 1.02); } let NoV = max(dot(n, v), .02); let F0 = mix(vec3f(.04), m.base, m.metal); let body = m.base * (1 - m.metal);
  let L = lobe_light(i.uv, n, m.g, v, m.rough, NoV, select(select(0f, .0006f, U.mirrored > .5), .011f, ((i.id >> 8u) & 255u) == 202u)); var soft = L.diffuse; let inside = U.inside > .5; let fq = textureSample(tFill, linearClamp, i.uv).rgb; soft += fq * fq * U.fill * C.fill;
  if (C.sun > 0) { soft += indirect_sun(i.uv) * C.sun; } if (inside) { soft = indoor(soft, .6); }
  if (!inside && C.formB.z > .5) { soft = mix(soft, vec3f(dot(soft, vec3f(.2126, .7152, .0722))) * vec3f(1.0, .985, 1.035), .75); }        // a camera set to the shade of the wood: white paint stays white under a blue sky
  let r = reflect(-v, n); let hor = sat(1 + 1.2 * dot(r, m.g)); let eb = env_brdf(m.rough, NoV); var mirror: vec3f; let occ = m.cavity * hor * hor;
  if (inside) { mirror = inside_mirror(i.p, r, m.rough) * occ; } else { mirror = outside_mirror(r, m.rough) * occ * sat(L.open * 1.15 + .05); }
  if (!inside && C.formB.z > .5) { soft *= mix(.58, 1.06, smoothstep(.20, 1.05, i.p.z + .42 * m.g.z)) + .55 * m.coat * (1 - .8 * abs(m.g.z)); }        // light from the sky above, little from the wet ground: the sides get darker downwards
  var film = select(select(.04 + .65 * (1 - m.coat), .025 + .32 * (1 - m.coat), C.formB.z > .5), .06, inside);                                                      // outside the clear coat gets dull where mud lies on it
  if (!inside && C.formB.z > .5) { film = max(film, min(bent * 3.2, .30) + .035); film = mix(film, min(film, .03), sat(C.wetGlass * 1.4) * step(.35, m.coat)); }        // rain fills the scratches and the dust
  // sharp reflections from the picture of the surroundings, wide ones from the lobes, which know what is hidden from this very point
  let wide = smoothstep(.28, .5, m.rough) * select(.0, 1.0, inside); let F1 = F0 * eb.x + eb.y; var c = body * soft * mix(1, m.cavity, .6) + mix(mirror * F1, L.spec * F0 * mix(1, m.cavity, .8) + mirror * F1 * .35, wide);
  if (m.coat > .01) { var wet = 0.0; var gn = normalize(mix(m.n, m.g, .7)); let flow = 1 - smoothstep(.0015, .006, max(fw.x, max(fw.y, fw.z))); if (!inside && C.formB.z > .5) { gn = normalize(gn + (sin(i.p.yzx * 410) + sin(i.p.zxy * 263)) * (.0008 * flow)); }        // sprayed lacquer never lies quite flat: close by the mirrored horizon trembles a little
     if (!inside && C.wetGlass > .02 && m.metal < .5) { let w = beads(i.p, fw, gn, sat(C.wetGlass)); gn = normalize(mix(gn, w.xyz, .55)); let pale = dot(body, vec3f(.3333)); c = c * (1 - .28 * w.w * smoothstep(.02, .4, pale)); wet = w.w * m.coat;  c *= 1 - .16 * sat(C.wetGlass) * (1 - m.coat); } let rc = reflect(-v, gn); let NgV = max(dot(gn, v), .02); let f = fresnel1(select(.04, mix(.11, .065, smoothstep(.25, .75, dot(body, vec3f(.3333)))), C.formB.z > .5), NgV) * m.coat; if (!inside && C.formB.z > .5) { c *= 1 - .12 * m.coat * smoothstep(.25, .75, dot(body, vec3f(.3333))); }        // clear coat with water on it: light paint shows its surroundings too
     var w: vec3f; if (inside) { w = inside_mirror(i.p, rc, film); } else { w = outside_mirror(rc, film) * sat(L.open * 1.3 + .1); } if (wet > 0) { let flat_ = outside_mirror(reflect(-v, normalize(mix(m.n, m.g, .7))), .25) * sat(L.open * 1.3 + .1); w = mix(w, min(w, flat_ * 1.35 + .02), min(wet * 2, 1)); } c = c * (1 - f) + w * f * sat(1 + dot(rc, m.g)); }
  if (C.sun > 0) {
    let l = C.sunDir; let NoL = dot(n, l); if (NoL > 0 && dot(m.g, l) > -.05) {
      let sh = own_shadow(i.p, m.g, i.pos.xy); if (sh > .002) { let h = normalize(l + v); let e = C.sunColor * C.sun * sh * NoL * sun_visible(i.rel, vec3f(0), i.pos.xy); let own = C.formB.z > .5 && !inside; let plastic = own && ((i.id >> 8u) & 255u) == 200u; let shine = own && m.metal < .5; let sheen = fresnel(F0, sat(dot(v, h))) * select(1.0, mix(1 - .75 * m.coat, 1.0, m.metal) * mix(.45, 1.0, max(m.metal, smoothstep(.1, .45, m.coat))), own) * ggx(sat(dot(n, h)), NoL, NoV, max(m.rough, .09));
      c += e * select(1.0, .22, plastic) * (body * select(1.0, 1 - .20 * m.coat * smoothstep(.35, .75, dot(body, vec3f(.3333))), own) / PI + select(sheen, sheen / (1 + 16 * sheen), shine));        // against a low sun the wide shine under the lacquer stays below the colour of the paint; only the lacquer itself may blind
      if (m.coat > .01) { let hc = sat(dot(m.g, h)); c += e * m.coat * select(1.0, smoothstep(.1, .45, m.coat), C.formB.z > .5) * fresnel1(select(.04, .09, C.formB.z > .5), sat(dot(v, h))) * min(ggx(hc, max(dot(m.g, l), .01), NoV, max(film, select(.1, .055, C.formB.z > .5))), select(1e4, mix(1e4, 1.2, smoothstep(.06, .12, film)), own)); } }
    }
  }
  if (inside && F.sky < .1) {          // at night the co-driver's lamp shines on his book, a little of it falls on his arms
    let to = vec3f(.47, .33, 1.02) - i.p; let d2 = dot(to, to); let l = to / sqrt(d2); let beam = smoothstep(.80, .97, dot(l, normalize(vec3f(.14, .28, .235)))); c += body * vec3f(1, .74, .42) * (MAP_LAMP * beam * max(dot(n, l), 0) / max(d2, .02));
  }
  if (!inside && C.formB.z > .5 && F.sky < .2 && F.lamps.x > 0) {      // at night the bright road ahead lights nose and bonnet and stands in the lacquer
    let to = vec3f(clamp(i.p.x, -1.5, 1.5), 6.0, -.1) - i.p; let d2 = dot(to, to); let l = to / sqrt(d2); let rc = reflect(-v, m.g); let glint = exp((dot(rc, l) - 1) * 14);
    c += vec3f(1, .88, .68) * (F.lamps.x * NIGHT_ROAD / d2) * (body * max(dot(n, l) * .8 + .2, 0) + m.coat * fresnel1(.12, max(dot(m.g, v), .02)) * glint * 3);
  }
  return c;
}
/** Alpha of the picture = which part of the car this is, for the anti-aliasing: (node + 1) / 64. */
fn tag(i: CarOut) -> f32 { return f32((i.id & 255u) + 1u) / 64.0; }

// ---- the book of pace notes (201): the lines of src/game/notebook.ts in felt pen, eight to a page. Place and slope as in mate.py
const PEN = array<u32, 44>(524050504u, 136415334u, 392000514u, 392000983u, 579174913u, 664697287u, 579174913u, 259942683u, 630478367u, 630610277u, 611069984u, 119306214u, 253239840u, 74336671u, 255653888u, 255652815u, 559972435u, 328856517u, 134488803u, 392050776u, 664695232u, 664697319u, 579174407u, 664695003u, 613566724u, 613566756u, 119306497u, 119304647u, 311517458u, 306783378u, 630608965u, 630610277u, 373901572u, 374957462u, 259938312u, 85217605u, 628945216u, 545392672u, 662781959u, 664697319u, 595951623u, 68174108u, 546058688u, 664697319u);        // 0 … 9 L R - > o ^ + J U M P H: one stroke each, ten points of five by eight, x * 8 + y in six bits
fn pen_at(g: u32, k: u32) -> vec2f { let q = PEN[g * 2u + k / 5u] >> ((k % 5u) * 6u); return vec2f(f32((q >> 3u) & 7u), f32(q & 7u)); }
/** One sign, u = 0 … 4 to the right, 0 … 7 down; soft = half a pixel in the same measure. */
fn pen(g: u32, u: vec2f, soft: f32) -> f32 { var d = 9.0; var a = pen_at(g, 0u); for (var k = 1u; k < 10u; k++) { let b = pen_at(g, k); let e = b - a; let q = u - a; d = min(d, length(q - e * clamp(dot(q, e) / max(dot(e, e), 1e-4), 0, 1))); a = b; } return 1 - smoothstep(.42 - soft, .42 + soft, d); }
/** Colour of the page; px = size of a pixel on it, m. */
fn notes_page(p: vec3f, px: f32) -> vec3f {
  let q = p - C.lean[2].xyz * .34 - vec3f(.300, .045, .787); let x = abs(q.x); let side = select(0u, 1u, q.x > 0); let along = select(.145 - x, x, q.x > 0); let down = .100 - (q.y * .8645 + q.z * .5026);        // from the left edge of the page, from its upper edge
  let row = floor(down / .0235); let k = u32(clamp(row, 0, 7)) + side * 8u; let y = (down - row * .0235 - .004) / .0030; let cell = (along - .010 - .003 * hash1(k * 7u + 3u) - y * .0005) / .0155; let n = floor(cell); let u = vec2f((cell - n) * 6.2 - .4, y * 1.45 + .1);
  let on = row >= 0 && row < 8; var g = 0u; if (on && n >= 0 && n < 8) { let j = k * 8u + u32(n); g = (C.page[j >> 4u][(j >> 2u) & 3u] >> ((j & 3u) * 8u)) & 255u; } let grade = (C.page[k >> 1u][(k & 1u) * 2u]) & 255u; let red = select(0.0, 1.0, on && n < 1 && (grade == 22u || grade == 3u)); let tight = select(0.0, 1.0, on && (grade == 22u || grade == 3u));
  let blur = clamp(px / .0021 * .55, .10, 1.2); var ink = 0.0; if (g > 0u) { ink = pen(g - 1u, u, blur) * clamp(1.6 - blur, .55, 1); }
  let under = (1 - smoothstep(.0005, .0005 + px + .0003, abs(down - row * .0235 - .0212))) * tight * step(.010, along) * step(along, .040); let rule = (1 - smoothstep(.0002, .0003 + px, abs(down - row * .0235 - .0228))) * .16 / (1 + px * 900);
  let now = select(0.0, 1.0, on && f32(k) == C.lean[3].w - 1) * smoothstep(.004, .006, along) * (1 - smoothstep(.134, .137, along)) * smoothstep(.0, .0015, y * .003 + .003) * (1 - smoothstep(.0205, .022, down - row * .0235));        // the line that counts now is marked in yellow
  var c = vec3f(.50, .475, .40) * (.93 + .07 * patches(q.xy * 60)) * mix(.42, 1.0, smoothstep(.0, .022, x)); c = mix(c, vec3f(.20, .30, .48), rule); c *= mix(vec3f(1), vec3f(1.0, .86, .12), now); c = mix(c, mix(vec3f(.028, .034, .075), vec3f(.50, .03, .025), red), ink * .92); return mix(c, vec3f(.50, .03, .025), under * .85);
}
// 200 = the plastic between bonnet and dashboard (hero.py): seen from the seat it belongs to the cabin, whose light is neutral; the open sky alone would paint it blue
fn shade_opaque(i: CarOut) -> vec4f { var m = material(i); let px = length(fwidth(i.p)) * .6; if (((i.id >> 8u) & 255u) == 201u) { m.base = notes_page(i.p, px); m.n = m.g; m.rough = .85; m.coat = 0; m.metal = 0; m.cavity = 1; } var c = car_shade(i, m); if (((i.id >> 8u) & 255u) == 200u) { let up = lip_of(i); let edge = smoothstep(.86, .885, up) * (1 - smoothstep(.90, .955, up)); let under = mix(1.0, .94, smoothstep(.55, .86, up) * (1 - smoothstep(.86, .87, up)));
    c = mix(vec3f(dot(c, vec3f(.2126, .7152, .0722))) * vec3f(.98, 1, 1.03), c, .35) * mix(.85, 1.45, F.sun) * under * (1 + 1.6 * edge) * mix(.92, 1.0, smoothstep(1.0, .66, i.p.y)) * mix(.65, 1.0, smoothstep(.78, .50, abs(i.p.x))); }        // shade under the rubber, a thin light along its round edge, dark under the bonnet and in the corners
  if (U.emit > 0) { c += textureSample(tEmit, linearClamp, i.uv).rgb * U.emit; } return vec4f(c, tag(i)); }
fn shade_cutout(i: CarOut) -> vec4f { let m = material(i); let a = textureSample(tBase, linearClamp, i.uv).a; let c = car_shade(i, m); if (a < .5) { discard; } return vec4f(c, tag(i)); }
fn shade_emissive(i: CarOut) -> vec4f { let m = material(i); return vec4f(car_shade(i, m) + textureSample(tEmit, linearClamp, i.uv).rgb * max(U.emit, 1), tag(i)); }
fn shade_screen(i: CarOut) -> vec4f { let c = textureSample(screenTex, linearClamp, i.uv).rgb; let v = normalize(C.cam - i.p); let n = normalize(i.normal); let f = fresnel1(.04, max(dot(n, v), .02)); return vec4f(c * C.screenGain + inside_mirror(i.p, reflect(-v, n), .12) * f * .7, tag(i)); }
fn shade_led(i: CarOut) -> vec4f {
  let k = (i.id >> 8u) & 255u; let on = f32((C.leds >> k) & 1u); let col = select(select(vec3f(2.2, .033, .011), vec3f(1.8, .576, .018), k < 8u), vec3f(.032, 1.6, .096), k < 5u); let v = normalize(C.cam - i.p); let n = normalize(i.normal); let f = max(dot(n, v), 0.0);
  return vec4f(col * (on * (.35 + .65 * f) + .004) + inside_mirror(i.p, reflect(-v, n), .2) * .05, tag(i));
}
/** The world in the small mirror: its few texels of the cube are drawn large, so nine of them are mixed, bright ones with less weight, or the sky between the stems breaks into white blocks. */
fn beyond(r: vec3f) -> vec3f {
  let a = normalize(cross(r, vec3f(0, 0, 1))); let b = cross(a, r); var s = vec3f(0); var w = 0.0;
  for (var k = 0; k < 9; k++) { let o = (vec2f(f32(k % 3), f32(k / 3)) - 1) * .0052; let c = outside_mirror(normalize(r + a * o.x + b * o.y), .05); let q = 1 / (.35 + max(c.r, max(c.g, c.b))); s += c * q; w += q; }
  return s / w;
}
/** The driver's helmet as the mirror under the roof shows it from the middle of the car, from in front: shell, dark visor with the light of the windscreen in it. a = how much of the pixel it covers. */
fn head_in_mirror(p: vec3f, r: vec3f) -> vec4f {
  let to = vec3f(-.365, -.400, 1.105) + C.lean[0].xyz - p; let t = dot(to, r); let d = r * t - to; let e = length(d * vec3f(1, 1, .92)); let R = .138; let a = 1 - smoothstep(R - .003, R + .003, e); if (a <= 0 || t < 0) { return vec4f(0); }
  let s = (d - r * sqrt(max(R * R - e * e, 0))) / R; let day = (lobes[0].rgb + lobes[8].rgb * 2 + lobes[9].rgb + lobes[15].rgb) * .2; let shell = vec3f(.52, .51, .44) * day * (.40 + .50 * max(s.y * .7 + s.z * .5, 0));
  let visor = (1 - smoothstep(.005, .03, abs(s.z - .06) - .27 + .10 * s.x * s.x)) * smoothstep(.1, .25, s.y); let glass = day * (.05 + .34 * smoothstep(.04, .26, s.z)); return vec4f(mix(shell, glass, visor), a);
}
/** The mirror under the roof is turned to the driver and slightly domed: he sees the rear window with the road behind the car and round it the cabin, whoever looks from the middle of the car sees the driver. Sizes as in inside_shape.py. */
fn rear_view(p: vec3f) -> vec3f {
  let m = vec3f(0, .180, 1.366); let aim = normalize(normalize(vec3f(-.365, -.285, 1.140) - m) + normalize(vec3f(0, -1.63, -.20))); let r = reflect(normalize(p - C.cam), normalize(aim + vec3f((p.x - m.x) * 1.3, 0, (p.z - m.z) * 1.3)));
  let q = p + r * ((-1.45 - p.y) / min(r.y, -.05)); let e = max(abs(q.x) - .52, abs(q.z - 1.175) - .125); let bar = abs(abs(q.x) - .40 + (q.z - 1.05) * .25) - .020;
  let s = p + r * ((-.62 - p.y) / min(r.y, -.05)); let seat = smoothstep(.97, 1.03, length(vec2f((abs(s.x) - .365) / .135, max(s.z - 1.08, 0) / .17)));      // the backs of the two seats
  let cabin = inside_mirror(p, r, .12) * .45; let world = beyond(normalize(r + vec3f(0, 0, .13))) * .62;                                    // lifted, so that the edge of the wood stands in the middle of the low window
  let c = mix(mix(cabin, world, 1 - smoothstep(-.008, .008, e)), cabin, max(1 - seat, (1 - smoothstep(-.005, .005, bar)) * step(e, .0))); if (C.cam.x < -.2) { return c; } let head = head_in_mirror(p, r); return mix(c, head.rgb, head.a);
}
fn shade_mirror(i: CarOut) -> vec4f { if (U.inside > .5) { return vec4f(rear_view(i.p), tag(i)); } let v = normalize(C.cam - i.p); let n = normalize(i.normal); let c = outside_mirror(reflect(-v, n), .06); return vec4f(select(c * .75, mix(c, vec3f(dot(c, vec3f(.2126, .7152, .0722))), .5) * vec3f(.38, .41, .46) + outside_mirror(vec3f(0, -.5, .86), .6) * .05, C.formB.z > .5), tag(i)); }        // the road behind the car in its own colour made the glass look like a hole: silvered glass is darker and bluer
/** The bowl of a lamp: a mirror that shows the land in front of the car upside down. n = where it faces, d = the way the look goes in, both in car space; side = 1 for lamps at the front, -1 at the tail. */
fn bowl_mirror(n: vec3f, d: vec3f, side: f32, rough: f32, seen: f32) -> vec3f {
  let r = reflect(d, n); let out = r.y * side; var c = outside_mirror(normalize(r + vec3f(0, side * max(.12 - out, 0), 0)), rough) * mix(.06, 1.0, smoothstep(-.05, .62, out));        // what does not leave at once meets the other wall and comes out darker
  if (C.sun > 0) { c += C.sunColor * (C.sun * seen * 4 * exp((dot(r, C.sunDir) - 1) * 420)); } return c;
}
/** Lamps of the cars of the 1980s. Where the model has a bowl of its own (metal), that is a mirror; on a plain lens the normal map holds the place on the pane instead (paint.py: tilt), and the look goes on through the ribbed glass to a parabola with a bulb in it. */
struct Lamp { m: Mat, light: vec3f }        // what car_shade is to work with, and what is added to it
fn lamp80(i: CarOut, m: Mat, own: vec3f, on: f32, wide: f32) -> Lamp {
  let v = normalize(to_car(-i.rel)); let side = select(-1.0, 1.0, i.p.y > 0); let lens = m.metal < .5 && m.coat > .3; let bowl = m.metal >= .5; if (!lens && !bowl) { var cap = m; cap.base *= .10; return Lamp(cap, outside_mirror(reflect(-v, m.n), .30) * .38 + own * on * .45); }        // the bulb and its shield, bright metal in the shade of the bowl
  var seen = 0.0; if (C.sun > 0) { seen = sun_visible(i.rel, vec3f(0), i.pos.xy); } let fine = 1 - smoothstep(.0030, .0065, wide); let deep = i.p - v * (.035 / max(abs(v.y), .25)); let rib = fract(i.p.x / .0105) * 2 - 1;        // flutes of the glass: each one is a small lens
  if (bowl) {
    // the normal map of a bowl holds the place between axis and rim, as on the lenses: dark ring where the bulb comes through, dim neck, bright bezel
    let o = (textureSampleLevel(tNrm, linearRepeat, i.uv, 0).rg - .5) / .49; let far = length(o); let neck = 1 - .72 * (1 - smoothstep(.22, .40, far)); let edge = 1 - .80 * smoothstep(.84, .93, far) * (1 - smoothstep(.95, .985, far));
    let n = normalize(m.g + vec3f(rib * .26 * fine, 0, 0)); let t = v.xz / max(v.y * side, .08); let hot = (.05 + 1.5 * exp(-dot(t, t) * 9)) * (1 - .7 * smoothstep(.5, 1.0, far));
    var dark = m; dark.base = vec3f(.02); dark.metal = 0; dark.rough = .6; return Lamp(dark, bowl_mirror(n, -v, side, mix(.16, .07, fine), seen) * (1 + (.34 - rib * rib) * .75 * fine) * (neck * edge) * vec3f(.62, .635, .645) * (mix(.45, 1.0, m.cavity) * select(1.45, 1.0, C.formB.z > .8)) + outside_mirror(normalize(vec3f(v.x * .4, side * .6, .7)), .45) * (.10 * smoothstep(.90, .98, far)) + own * on * hot);
  }
  let q = (textureSampleLevel(tNrm, linearRepeat, i.uv, 0).rg - .5) / .49; let clear = min(m.base.r, min(m.base.g, m.base.b)) > .3; let D = select(.55, .95, clear);
  // the look bent by the flutes, in the measure of the lens: x to the right, y outwards, z up
  var d = vec3f(-v.x, min(-v.y * side, -.12), -v.z); d.x += rib * .16 * fine; d = normalize(d); let w = d.xz; let qq = min(dot(q, q), .97); let B = 2 * D * dot(q, w) - d.y; let t = 2 * D * (1 - qq) / max(B + sqrt(max(B * B + 4 * D * D * dot(w, w) * (1 - qq), 0)), .05); let h = q + w * t;
  let n = normalize(vec3f(-2 * D * h.x, 1, -2 * D * h.y)); let real = vec3f(n.x + rib * .10 * fine, n.y * side, n.z); var back = bowl_mirror(normalize(real), vec3f(d.x, d.y * side, d.z), side, mix(.18, select(.14, .07, clear), fine), seen) * (.68 * (1 + (.34 - rib * rib) * .55 * fine));
  let b = q + w * (D * .55 / -d.y); let e = length(b); let bulb = 1 - smoothstep(.13, .19, e); back = mix(back, back * .25 + vec3f(.02), 1 - smoothstep(.16, .34, e)); back = mix(back, outside_mirror(vec3f(0, side * .6, .8), .5) * .55, bulb); let rim = length(q); back *= 1 - .88 * smoothstep(.86, .97, rim);
  let glow = own * on * (.30 * exp(-e * e * 4) + 2.6 * bulb + .025) * ((1 + rib * rib * .5 * fine) * (1 - .94 * smoothstep(.25, .98, rim))); let mud = sat(1 - m.coat); let tint = select(m.base * vec3f(1.15, 2.1, 1), m.base, clear);
  // coloured lenses: flutes lying across, squares of the reflex glass between them, darker towards the frame
  let row = fract(i.p.z / .0085) * 2 - 1; let cell = fract(i.p.z / .034) * 2 - 1; let reflex = smoothstep(.35, .45, abs(cell)); let ribbed = (1 + (.40 - row * row) * .85 * fine) * mix(1.25, .72, reflex) * (1 - .60 * smoothstep(.78, 1.0, rim)) * (1 + .5 * exp(-e * e * 7));
  // the pane itself: slightly domed, so that sky and horizon bend over it
  var pane = m; pane.g = normalize(m.g + vec3f(q.x * .22, 0, q.y * .22)); pane.n = pane.g; pane.metal = 0; pane.rough = .5; pane.base = mix(select(m.base * select(vec3f(.80, .9, .9), vec3f(1.0, 1.75, .7), m.base.g > m.base.r * .22) * ribbed, vec3f(.02), clear), vec3f(.13, .09, .055), mud); return Lamp(pane, (back * tint * .85 + glow) * (1 - mud));
}
// formB.z = 1: bodies of real.py, .6 = the other cars of the 1980s, with the same paint, dirt, lamps and panes
fn shade_lamp(i: CarOut) -> vec4f { let m = material(i); let step3 = fwidth(i.p); let q = (i.id >> 8u) & 255u; let on = select(0.0, F.lamps[(q - 1u) & 3u], q > 0u && q < 5u); let eye = normalize(C.cam - i.p); let own = textureSample(tEmit, linearClamp, i.uv).rgb * max(U.emit, 1);
  let old = select(own, beside_lens(i.p, eye), q == 1u || q == 2u) * on; var l = Lamp(m, old); if (C.formB.z > .5) { l = lamp80(i, m, own, on, step3.x); } return vec4f(car_shade(i, l.m) + l.light, tag(i)); }
/** Iridium visor of the helmet: an opaque mirror whose colour changes with the angle. The atlas holds the colour seen straight on, with dust and scratches. */
fn iridium(facing: f32) -> vec3f { return mix(mix(vec3f(.27, .285, .31), vec3f(.30, .33, .40), sat(facing / .45)), mix(vec3f(.40, .40, .54), vec3f(.62, .60, .66), sat((facing - .78) / .22)), smoothstep(.45, .78, facing)); }
fn shade_visor(i: CarOut) -> vec4f {
  var m = material(i); let v = normalize(C.cam - i.p); let k = iridium(1 - pow(max(dot(m.n, v), 0), .84)) / vec3f(.27, .285, .31); m.base = min(m.base * k, vec3f(1)); m.metal = 1; m.coat = 0; return vec4f(car_shade(i, m), tag(i));
}
/** What a pane shows from outside. The blue of a clear sky is less deep than on the sheet of film: haze, dust and the greenish glass take a part of it. */
// The sky between the trees is far brighter than anything else around: without the limit a whole patch of the windscreen turned flat white. top = a share of the usual light from that side
fn pane_mirror(r: vec3f, rough: f32) -> vec3f { var c = outside_mirror(r, rough); let w = vec3f(.2126, .7152, .0722); let top = 0.8 * dot(outside_mirror(r, 1.0), w) + 1e-4; let y = dot(c, w); c *= min(1.0, (top + .15 * max(y - top, 0.0)) / max(y, 1e-5)); return mix(c, vec3f(dot(c, vec3f(.2126, .7152, .0722))) * 1.12, select(0.0, .7, C.formB.z > .5)); }
/** Panes. Seen from outside they carry dirt and stickers: orm.r = how much of the glass is covered, base = the colour of that. */
fn shade_glass(i: CarOut) -> vec4f {
  let fw = fwidth(i.p); let bent = min(length(fwidth(i.normal)) * 3, .22) * select(0.0, 1.0, U.inside < .5 && C.formB.z > .5);        // round glass bends the wood to stripes: there it reads softer
  let v = normalize(C.cam - i.p); var n = normalize(i.normal); if (dot(n, v) < 0) { n = -n; } let NoV = max(dot(n, v), .02); let t = textureSample(tBase, linearClamp, i.uv); var r = reflect(-v, n); var drops = 0.0; if (U.inside < .5 && C.wetGlass > .02 && C.formB.z > .5) { let w = beads(i.p, fw * 1.1, n, sat(C.wetGlass)); r = reflect(-v, normalize(mix(n, w.xyz, .6))); drops = w.w; }                     // drops on glass are clear: they bend the picture a little, small ones far away do not show
  // the rear pane is hollow ground in both directions: it gathers the tops of the trees at its lower and outer parts, where a flat one would show nothing but the sky above
  if (U.inside < .5 && C.formB.z > .5 && n.y < -.3 && i.p.y < -1.0) { let up = sat((i.p.z - .88) / .42); r = normalize(vec3f(r.x + i.p.x * .9, r.y - .35, r.z * mix(.30, .95, up))); }
  if (U.inside > .5) { let f = fresnel1(.04, NoV) * 1.8; var c: vec3f; if (dot(C.cam - C.panoPos, C.cam - C.panoPos) < 2.4) { c = inside_mirror(i.p, r, .04); } else { c = outside_mirror(r, .02); } return vec4f(c * f, sat(f + .08)); }
  let back = U.inside < .5 && C.formB.z > .5 && n.y < -.3 && i.p.y < -1.0;        // the rear pane, see above
  let kind = (i.id >> 8u) & 255u; let print = kind == 1u; let lamp = kind == 2u; if (lamp && U.inside < .5) { r = reflect(-v, normalize(n + vec3f(0, 0, (n.z + .12) * .6))); }        // the pane of a lamp is domed
   var cover = textureSample(tOrm, linearClamp, i.uv).r; if (U.inside < .5 && C.formB.z > .5 && abs(n.x) > .6) { cover = max(cover, .075); }        // side panes carry the dust of the road
   let f = select(fresnel1(.04, NoV) * select(1.8, 1.0, print), fresnel1(.085, NoV), C.formB.z > .5 && !print);        // both faces of the glass
  let L = lobe_light(i.uv, n, n, v, .6, NoV, 0);
  var c = t.rgb * L.diffuse * cover + pane_mirror(r, select(select(.02, .035, C.formB.z > .5), .09, back) + bent + .5 * cover) * f * sat(L.open * 1.3 + select(.1, .45, C.formB.z > .5));
  if (C.sun > 0) { let l = C.sunDir; let NoL = dot(n, l); if (NoL > 0) { let e = C.sunColor * C.sun * NoL * sun_visible(i.rel, vec3f(0), i.pos.xy); let h = normalize(l + v); c += e * (t.rgb * cover / PI + f * ggx(sat(dot(n, h)), NoL, NoV, .06 + .4 * cover)); } }
  var veil = select(0.0, .55, back && !print); if (lamp && U.inside < .5 && C.formB.z > .5) { let rib = fract(i.p.x / .0105) * 2 - 1; veil = .13 * rib * rib * (1 - smoothstep(.0030, .0065, fw.x)); c += L.diffuse * (.30 * veil); }        // the flutes of a head lamp catch the light of the sky
  if (drops > 0) { let sky = outside_mirror(normalize(vec3f(n.x * .6, n.y * .6, .75)), .5); c += sky * (.16 * drops); veil = max(veil, .30 * drops); }        // a drop is a small lens that shows the sky
  return vec4f(c, 1 - (1 - cover) * (1 - sat(f)) * (1 - veil) * select(.91, 1.0, print));
}

// every kind for one target (world, bonnet) and for two (cabin: colour and movement)
@fragment fn car_opaque(i: CarOut) -> @location(0) vec4f { return shade_opaque(i); }
@fragment fn car_opaque_two(i: CarOut) -> Two { return Two(shade_opaque(i), moved(i)); }
@fragment fn car_cutout(i: CarOut) -> @location(0) vec4f { return shade_cutout(i); }
@fragment fn car_cutout_two(i: CarOut) -> Two { return Two(shade_cutout(i), moved(i)); }
@fragment fn car_emissive(i: CarOut) -> @location(0) vec4f { return shade_emissive(i); }
@fragment fn car_emissive_two(i: CarOut) -> Two { return Two(shade_emissive(i), moved(i)); }
@fragment fn car_screen(i: CarOut) -> @location(0) vec4f { return shade_screen(i); }
/** The needles move inside of a picture on a dashboard that stands still. Plus 8 tells the smoothing over time (cabin_taa.wgsl) not to hold on to their old place. */
@fragment fn car_screen_two(i: CarOut) -> Two { let c = textureSample(screenTex, linearClamp, i.uv).rgb; var o = shade_screen(i); o.a += 8 * step(.02, c.r - 3 * c.b); return Two(o, moved(i)); }
@fragment fn car_led(i: CarOut) -> @location(0) vec4f { return shade_led(i); }
@fragment fn car_led_two(i: CarOut) -> Two { return Two(shade_led(i), moved(i)); }
@fragment fn car_mirror(i: CarOut) -> @location(0) vec4f { return shade_mirror(i); }
@fragment fn car_mirror_two(i: CarOut) -> Two { return Two(shade_mirror(i), moved(i)); }
@fragment fn car_lamp(i: CarOut) -> @location(0) vec4f { return shade_lamp(i); }
@fragment fn car_lamp_two(i: CarOut) -> Two { return Two(shade_lamp(i), moved(i)); }
@fragment fn car_visor(i: CarOut) -> @location(0) vec4f { return shade_visor(i); }
@fragment fn car_visor_two(i: CarOut) -> Two { return Two(shade_visor(i), moved(i)); }
@fragment fn car_glass(i: CarOut) -> @location(0) vec4f { return shade_glass(i); }
/** Only the alpha of the picture: lettering and thick dirt on the panes move with the car, what one sees through the glass does not. */
@fragment fn car_print(i: CarOut) -> @location(0) vec4f { if (textureSample(tOrm, linearClamp, i.uv).r < .5) { discard; } return vec4f(0, 0, 0, .5); }
