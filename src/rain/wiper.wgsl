// The wiper as seen from the car: its parts with baked material, drawn into a layer of its own, and that layer smeared along the way of the blade during the exposure of the picture. Car space.
struct Part { m0: vec4f, m1: vec4f, m2: vec4f, lo: vec4f, size: vec4f }
struct WiperU {
  layer: mat4x4f,                          // car space to clip space of the layer
  full: mat4x4f,                           // car space to clip space of the picture
  eye: vec3f, bend: f32,
  envX: vec3f, lip: f32,                   // axes of the car in the space of the surroundings cube
  envY: vec3f, first: u32,
  envZ: vec3f, count: u32,
  sunDir: vec3f, sway: f32,                // way of the arm during the exposure, rad
  sunColor: vec3f, dense: f32,           // texels of the layer per pixel of the picture
  pivot: vec4f, up: vec4f, right: vec4f, axis: vec4f,        // frame of the spindle
  turn: vec4f,                             // cosine and sine of the angle of the arm; scales of the two shapes
  parts: array<Part, 4>,
}
@group(0) @binding(0) var<uniform> W: WiperU;
@group(0) @binding(1) var smp: sampler;
@group(0) @binding(2) var env: texture_cube<f32>;
@group(0) @binding(3) var tBase: texture_2d<f32>;
@group(0) @binding(4) var tNrm: texture_2d<f32>;
@group(0) @binding(5) var tOrm: texture_2d<f32>;
@group(0) @binding(6) var<storage, read> shapes: array<vec2u>;
@group(0) @binding(7) var layer: texture_2d<f32>;

struct In { @builtin(vertex_index) vi: u32, @builtin(instance_index) id: u32, @location(0) pos: vec4f, @location(1) nrm: vec2f, @location(2) tan: vec4f, @location(3) uv: vec2f }
// `sample`: colour is worked out four times per pixel. The spring, the steel strip and the rivets are thinner than a pixel, and nothing smooths this picture over time (cabin_taa.wgsl lets everything behind the glass pass)
struct Out { @builtin(position) pos: vec4f, @location(0) @interpolate(perspective, sample) p: vec3f, @location(1) @interpolate(perspective, sample) n: vec3f, @location(2) @interpolate(perspective, sample) t: vec4f, @location(3) @interpolate(perspective, sample) uv: vec2f }
/** Bright points count less when neighbours are mixed, or one glint beats all samples around it. The layer holds squashed colours, smear() turns them back. */
fn squash(c: vec3f) -> vec3f { return c / (1.0 + 6.0 * max(c.r, max(c.g, c.b))); }
fn unsquash(c: vec3f) -> vec3f { return c / max(1.0 - 6.0 * max(c.r, max(c.g, c.b)), 1e-3); }
fn octa(e: vec2f) -> vec3f { var n = vec3f(e, 1.0 - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.0); n.x += select(t, -t, n.x >= 0.0); n.y += select(t, -t, n.y >= 0.0); return normalize(n); }
fn offset(k: u32) -> vec3f { let a = shapes[k]; return vec3f(f32(i32(a.x << 16u) >> 16u), f32(i32(a.x) >> 16u), f32(i32(a.y << 16u) >> 16u)); }
fn place(v: In) -> Out {
  let P = W.parts[v.id]; var p = P.lo.xyz + P.size.xyz * v.pos.xyz; if (v.id == 3u) { let k = v.vi - W.first; p += offset(k) * (W.turn.z * W.bend) + offset(k + W.count) * (W.turn.w * W.lip); }
  let q = vec4f(p, 1.0); var o: Out; o.p = vec3f(dot(P.m0, q), dot(P.m1, q), dot(P.m2, q)); let n = octa(v.nrm); let t = octa(v.tan.xy); o.n = vec3f(dot(P.m0.xyz, n), dot(P.m1.xyz, n), dot(P.m2.xyz, n)); o.t = vec4f(dot(P.m0.xyz, t), dot(P.m1.xyz, t), dot(P.m2.xyz, t), sign(v.tan.z)); o.uv = v.uv; return o;
}
@vertex fn part_layer(v: In) -> Out { var o = place(v); o.pos = W.layer * vec4f(o.p, 1.0); return o; }
@vertex fn part_full(v: In) -> Out { var o = place(v); o.pos = W.full * vec4f(o.p, 1.0); return o; }

/** Light from outside; towards the pane it is only what the glass mirrors and the dark cabin. */
fn around(d: vec3f, lod: f32) -> vec3f { let open = smoothstep(-0.35, 0.25, dot(d, W.axis.xyz)); return textureSampleLevel(env, smp, W.envX * d.x + W.envY * d.y + W.envZ * d.z, lod).rgb * mix(0.22, 1.0, open); }
@fragment fn paint_layer(i: Out) -> @location(0) vec4f { return vec4f(squash(colour(i, 1.0)), 1.0); }
@fragment fn paint(i: Out) -> @location(0) vec4f { return vec4f(colour(i, 0.0), 1.0); }
/** far: 1 = seen through the glass, where spring, strip and rivets are finer than a pixel: relief flattened, bare steel dull and dark as wet steel in the shade of the bonnet's edge. 0 = seen from outside. */
fn colour(i: Out, far: f32) -> vec3f {
  let base = textureSample(tBase, smp, i.uv).rgb; let q = textureSample(tNrm, smp, i.uv).rgb; var m = textureSample(tOrm, smp, i.uv).rgb; m.g = mix(m.g, max(m.g, 0.55), far); m.r *= 1.0 - 0.6 * far; let v = normalize(W.eye - i.p); let g = normalize(i.n); let t = normalize(i.t.xyz - g * dot(g, i.t.xyz)); let b = cross(g, t) * i.t.w;
  let k = (q.xy * 2.0 - 1.0) * (1.0 - 0.75 * far); var n = normalize(t * k.x + b * k.y + g * sqrt(max(1.0 - dot(k, k), 0.02))); if (dot(n, v) < 0.02) { n = normalize(n + v * (0.03 - dot(n, v))); } let ao = q.z; let c = max(dot(n, v), 0.02); let f0 = mix(vec3f(0.04), base * (1.0 - 0.72 * far), m.b); let nx = dpdx(n); let ny = dpdy(n); let r2 = m.g * m.g; let rough = clamp(sqrt(sqrt(r2 * r2 + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.2))), 0.05, 1.0);          // relief finer than a pixel is a rough surface, not many small mirrors
  let f5 = pow(1.0 - c, 5.0); let r = reflect(-v, n); var o = base * (1.0 - m.b) * around(n, 5.0) * ao + around(r, rough * 6.0) * (f0 + (max(vec3f(1.0 - rough), f0) - f0) * f5 * (1.0 - 0.6 * far)) * mix(ao, 1.0, 0.25);
  let gc = max(dot(g, v), 0.02); let fc = (0.02 + 0.98 * pow(1.0 - gc, 5.0)) * m.r; o = mix(o, around(reflect(-v, g), 0.6) * mix(ao, 1.0, 0.2), fc);
  let l = W.sunDir; let nl = dot(n, l); if (nl > 0.0) { let h = normalize(l + v); let nh = max(dot(n, h), 0.0); let a2 = max(rough * rough * rough * rough, 0.0004); let d = nh * nh * (a2 - 1.0) + 1.0; o += W.sunColor * nl * ao * (base * (1.0 - m.b) * 0.3183 + f0 * min(a2 / (3.1416 * d * d) * 0.25 / max(c * nl, mix(0.05, 0.5, far)), 40.0)); let gh = max(dot(g, h), 0.0); let e = gh * gh * (0.0016 - 1.0) + 1.0; o += W.sunColor * nl * m.r * 0.02 * min(0.0016 / (3.1416 * e * e) * 0.25 / max(gc * nl, 0.05), 80.0); }
  // glints: no brighter than about twice the sky, else the blur of the shutter draws every single one out to a bright line
  let sky = textureSampleLevel(env, smp, W.envZ, 6.0).rgb; let top = mix(2.0, 0.045, far) * max(sky.r, max(sky.g, sky.b)) + 0.02; o *= top / (top + max(max(o.r, max(o.g, o.b)) - top, 0.0));
  o = mix(o, dot(o, vec3f(0.2126, 0.7152, 0.0722)) * vec3f(0.98, 1.0, 1.03), 0.85);              // black rubber and paint under a blue sky and over snow: the eye takes them for black, so only a trace of the colour stays
  return o;
}

// ---------------------------------------------------------------- over the picture
struct Fan { @builtin(position) pos: vec4f, @location(0) q: vec2f }
fn plane(q: vec2f) -> vec4f { return vec4f(W.pivot.xyz + W.up.xyz * q.x + W.right.xyz * q.y + W.axis.xyz * 0.014, 1.0); }
/** Rectangle around everything that the wiper has touched during the exposure. q.x along the arm, q.y across, metres. */
@vertex fn fan(@builtin(vertex_index) k: u32) -> Fan {
  let h = 0.11 + 0.76 * sin(min(abs(W.sway) * 0.5, 1.4)); let a = vec2f(mix(-0.05, 0.80, f32(k & 1u)), mix(-h, h, f32(k >> 1u))); var o: Fan; o.q = vec2f(a.x * W.turn.x - a.y * W.turn.y, a.x * W.turn.y + a.y * W.turn.x); o.pos = W.full * plane(o.q); o.pos.z = o.pos.w * 0.5; return o;
}
const SPOTS = array<vec2f, 4>(vec2f(-0.4, -1.0), vec2f(1.0, -0.4), vec2f(-1.0, 0.4), vec2f(0.4, 1.0));
// Along the arm nothing changes for many pixels, so mixing there costs no detail and takes away the steps of its long edges, the row of dots of the spring and the lines that rivets draw in motion. Neighbours lie far apart: a fast blade then has no grid
const ALONG = array<f32, 8>(-0.875, 0.375, -0.375, 0.875, 0.125, -0.625, 0.625, -0.125);
@fragment fn smear(i: Fan) -> @location(0) vec4f {
  // At least four, spread over a good pixel: the blade lies a hand's breadth in front of the eye's focus, a hard edge there would crawl with every shake of the car. A fast blade is soft by itself.
  // One sample per pixel of the way, always at the same places: nothing averages this picture afterwards, so no pattern of samples may show. Longer ways read blurred levels of the layer.
  let dx = dpdx(i.q); let dy = dpdy(i.q); let px = 1.0 / max(length(dx) + length(dy), 1e-6) * 2.0; let way = abs(W.sway) * length(i.q) * px; let soft = 0.6 * (1.0 - smoothstep(1.5, 7.0, way)); let n = clamp(ceil(way), 8.0, 24.0); let arm = W.turn.xy * (min(5.0 * length(dx), 0.02) * smoothstep(0.02, 0.07, length(i.q))); let lod = max(log2(way / n * W.dense), 0.0); var s = vec4f(0.0);
  for (var k = 0.0; k < n; k += 1.0) {
    let a = ((k + 0.5) / n - 0.5) * W.sway; let c = cos(a); let d = sin(a); let o = SPOTS[u32(k) & 3u]; let q = i.q + (dx * o.x + dy * o.y) * soft + arm * ALONG[u32(k) & 7u]; let p = W.layer * plane(vec2f(q.x * c - q.y * d, q.x * d + q.y * c)); let uv = vec2f(p.x, -p.y) / p.w * 0.5 + 0.5; if (all(uv > vec2f(0.0)) && all(uv < vec2f(1.0))) { s += textureSampleLevel(layer, smp, uv, lod); }
  }
  s /= n; if (s.a < 0.002) { discard; } return vec4f(unsquash(s.rgb / s.a) * s.a, s.a);
}
