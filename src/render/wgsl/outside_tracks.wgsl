// What the tyres have done to the ground: a strip along the road, 12 m wide and 102.4 m long, that repeats along the stage and is written by src/render/outside_tracks.ts. For the ground shaders, which bind it as `trackTex` in their group 2.
/** Share of the strip that counts at p: only behind the car (F.way: which way it drives), not under other copies of the strip. */
fn tracks_there(p: vec2f) -> f32 { let far = (p.y - F.carSD.x) * F.way; return smoothstep(6.0, 4.5, far) * smoothstep(-90.0, -70.0, far) * step(abs(p.x), 5.9); }
fn track_at(d: f32, s: f32) -> vec4f { return textureSampleLevel(trackTex, softRepeat, vec2f(d / 12 + .5, s * F.way / 102.4), 0); }
/** p = metres to the right of the centre line, metres along the stage. x = share of the water that is pushed away (flows back within seconds), y = foam, z = pressed and scraped: up to .45 a tyre that rolled over loose ground, up to 1 rubber on tarmac or torn earth, w = water that was pushed onto both borders. */
fn tyre_tracks(p: vec2f) -> vec4f { let k = tracks_there(p); if (k <= 0) { return vec4f(0); } return track_at(p.x, p.y) * k; }

/** The print in loose ground. press = under a tyre, torn = ground opened by a tyre that slipped, rim = what it has pushed out to both sides, slope = across the road and along it, bars = light on the pattern of the tread. */
struct Print { press: f32, torn: f32, rim: f32, slope: vec2f, bars: f32 }
/** z = tyre_tracks(p).z, foot = size of the pixel across and along, rough = noise 0 .. 1 that frays the borders, give = how much the ground gives way here, kept = how much of the tread can still be read there, melt = how soft the ground is: in wet mud the blocks run together, the more the longer ago the tyre passed, all 0 .. 1. */
fn tyre_print(p: vec2f, z: f32, foot: vec2f, rough: vec2f, give: f32, kept: f32, melt: f32) -> Print {
  var o = Print(0, 0, 0, vec2f(0), 1); let k = tracks_there(p); if (k <= 0) { return o; }
  let e = max(.055, foot.x); let l = track_at(p.x - e, p.y).z * k; let r = track_at(p.x + e, p.y).z * k; if (max(z, max(l, r)) < .01) { return o; }
  let fray = (rough.x - .5) * .26; o.press = smoothstep(.06, .34, z + fray * step(.02, z)) * mix(give, 1, smoothstep(.5, .9, z)); o.torn = smoothstep(.48, .95, z + fray); let pl = smoothstep(.04, .36, l); let pr = smoothstep(.04, .36, r); let near = 1 - smoothstep(.03, .10, foot.x);
  o.rim = sat(max(pl, pr) - o.press) * (.6 + .8 * rough.y) * near * give; o.slope.x = (pl - pr) * .52 * near * (.7 + .6 * rough.x) * give;
  // the tread of a gravel tyre: single slanting blocks with wide gaps, every other row shifted by half and slanting the other way. A block leaves a hollow, the gap a low bridge. Only near the camera, only where the tyre rolled, and only in places: elsewhere the ground is just pressed smooth
  let period = max(foot.x / .05, foot.y / .075); let seen = (1 - smoothstep(.22, .55, period)) * o.press * (1 - o.torn) * kept * (1 - melt * (.25 + .6 * smoothstep(4.0, 45.0, (F.carSD.x - p.y) * F.way)));
  if (seen > .01) {
    let u = p.x / .05 + (rough.x - .5) * .12; let odd = f32(i32(floor(u)) & 1); let v = p.y / .075 + .5 * odd + (fract(u) - .5) * (odd - .5) * 1.1 + (rough.y - .5) * .14; let id = (bitcast<u32>(i32(floor(u))) * 73856093u) ^ (bitcast<u32>(i32(floor(v))) * 19349663u);
    let q = vec2f(fract(u) - .5, fract(v) - .5); let deep = seen * mix(mix(.35, 0, melt), 1, hash1(id)); let a = abs(q); let m = .13 * melt; let hole = (1 - smoothstep(.27 - m, .40 + m * .6, a.x)) * (1 - smoothstep(.25 - m, .38 + m * .6, a.y));
    let wall = smoothstep(vec2f(.22 - m), vec2f(.30), a) * (1 - smoothstep(vec2f(.36), vec2f(.45 + m * .4), a)) * (1 - .35 * melt); o.slope += vec2f(sign(q.x) * wall.x * (1 - smoothstep(.30, .42, a.y)), sign(q.y) * wall.y * (1 - smoothstep(.30, .42, a.x))) * .85 * deep; o.bars = 1 + (.10 - .36 * hole) * deep;
  }
  return o;
}
