// Forest floor, verge and banks: leaf litter, moss, turf, bare gravel and mud, mixed by the masks of the mesh and a few noises. Port of ground_material() of the film; comes after road_common.wgsl.

/** One row of land.pack (20 bytes), see docs/ASSETS.md. */
struct LandVertex {
  @location(0) pos: vec4f,       // snorm16x4, relative to the origin of the chunk, times its scale
  @location(1) nrm: vec2f,       // snorm8x2, octahedral
  @location(2) a: vec2f,         // unorm8x2: turf, moss
  @location(3) b: vec4f,         // unorm8x4: bare, mud, wet, shoulder
  @location(4) sd: u32,          // unorm16 (s - s0) / (s1 - s0), snorm16 d / 160
}
struct LandIn {
  @builtin(position) pix: vec4f,
  @location(0) rel: vec3f,
  @location(1) normal: vec3f,
  @location(2) xy: vec2f,                             // metres east and north of the origin of the chunk
  @location(3) m: vec4f,                              // turf, moss, bare, mud
  @location(4) k: vec4f,                              // wet, shoulder, s, d
  @location(5) @interpolate(flat) origin: vec2f,
  @location(6) @interpolate(flat) end: u32,           // 1, 2 = image behind an end of the stage
}
fn land_vertex(v: LandVertex, id: u32) -> LandIn {
  let end = id >> END_SHIFT; let chunk = id & ((1u << END_SHIFT) - 1u); let c = landChunks[chunk * 5u]; let e = landChunks[chunk * 5u + 4u]; let q = v.pos.xyz * c.w; var o: LandIn; o.rel = world_image((c.xyz - V.cam) + q, end); o.pix = V.viewProj * vec4f(o.rel, 1); o.normal = world_image_dir(oct_decode(v.nrm), end); o.end = end; o.xy = q.xy; o.origin = c.xy;
  o.m = vec4f(v.a, v.b.xy); o.k = vec4f(v.b.zw, mix(e.x, e.y, unpack2x16unorm(v.sd).x), unpack2x16snorm(v.sd).y * 160); return o;
}

struct Spot { xy: vec2f, origin: vec2f, dx: vec2f, dy: vec2f, cut: f32 }
struct Scan { color: vec3f, h: f32, slope: vec2f }
/** One look at a scanned tile. M: metres to tile, unit = its rotation. */
fn scan1(p: Spot, layer: i32, scale: f32, cs: vec2f, off: vec2f) -> Scan {
  let M = mat2x2f(cs.x, cs.y, -cs.y, cs.x) * scale; let uv = M * p.xy + fract(M * p.origin + off); let a = M * p.dx; let b = M * p.dy; let c = textureSampleGrad(tileColor, sharpRepeat, uv, min(layer, 5), a, b); let n = textureSampleGrad(tileShape, sharpRepeat, uv, layer, a, b); let g = slope_of(n.xy);
  return Scan(c.rgb, n.b, vec2f(cs.x * g.x + cs.y * g.y, -cs.y * g.x + cs.x * g.y));
}
/** The same tile twice, turned and scaled differently, cut together along a noisy mask: hides the repetition. */
fn scan2(p: Spot, layer: i32, size: f32, k: f32) -> Scan {
  if (p.cut < .002) { return scan1(p, layer, 1 / size, vec2f(1, 0), vec2f(0)); } var b = scan1(p, layer, 1 / (size * k), vec2f(-.32328957, .94630009), vec2f(.37, .61)); b.slope /= k; if (p.cut > .998) { return b; }
  let a = scan1(p, layer, 1 / size, vec2f(1, 0), vec2f(0)); return Scan(mix(a.color, b.color, p.cut), mix(a.h, b.h, p.cut), mix(a.slope, b.slope, p.cut));
}
/** Slope of a height that is only known per pixel, from its neighbours on the screen; as a vector in the plane of the surface. */
fn screen_slope(rel: vec3f, n: vec3f, h: f32) -> vec3f { let a = dpdx(rel); let b = dpdy(rel); let r1 = cross(b, n); let r2 = cross(n, a); let det = dot(a, r1); return (r1 * dpdx(h) + r2 * dpdy(h)) * (sign(det) / max(abs(det), 1e-9)); }

fn land_ground(i0: LandIn) -> Ground {
  var i = i0; if (REF > 0) { let q = fract(noise4(i.pix.xy, F.frame).xy + fract(f32(F.frame) * vec2f(.7548777, .5698403))) - .5; i.xy += dpdx(i0.xy) * q.x + dpdy(i0.xy) * q.y; i.m += dpdx(i0.m) * q.x + dpdy(i0.m) * q.y; i.k += dpdx(i0.k) * q.x + dpdy(i0.k) * q.y; }
  let near = 1 - REF; var p: Spot; p.xy = i.xy; p.origin = i.origin; p.dx = dpdx(i0.xy) * near; p.dy = dpdy(i0.xy) * near; let foot = max(vec2f(length(vec2f(p.dx.x, p.dy.x)), length(vec2f(p.dx.y, p.dy.y))), vec2f(1e-6)); let lg = log2(foot); let geo = normalize(i.normal);
  let big = textureSampleLevel(noiseTex, softRepeat, (p.xy + p.origin) / 75, N_COARSE, 0);
  // on a steep bank a picture laid on from above would be drawn out into stripes: there it is laid on from the side, along the bank and up, with a grainy change from one to the other
  let zx = dpdx(i0.rel.z); let zy = dpdy(i0.rel.z);
  if (near > 0 && geo.z < .90) { let n = abs(geo); let die = noise4(i.pix.xy, F.frame).zw - .5;
    if (max(n.x, n.y) * 1.30 + die.x * .22 > n.z) { let z = i.rel.z + V.cam.z; if (n.x + die.y * .25 > n.y) { p.xy.x = z; p.origin.x = 0; p.dx.x = zx; p.dy.x = zy; } else { p.xy.y = z; p.origin.y = 0; p.dx.y = zx; p.dy.y = zy; } } }
  let fine = textureSampleGrad(noiseTex, softRepeat, p.xy * .1 + fract(p.origin * .1), N_FINE, p.dx * .1, p.dy * .1);
  let vf = .0042 * (1 - keep(lg, vec4f(1.44, 1.57, 1.40, 1.40), vec4f(.23, -.02, -.01, -1.85), vec4f(.20, -.05, -.25, -1.96))) * near; p.cut = cov(fine.x, .46, .54, vf.x);
  // after days of sun only the lowest places are damp
  let turf = i.m.x; let bare = i.m.z; let green = MOSSY * cov(big.x * .55 + big.z * .45 + (fine.y - .5) * .30, .47, .60, 0) * (1 - turf) * (1 - bare); let moss = max(i.m.y * select(1.0, .15, F.wood.x > 0), green); let mud = i.m.w; let dried = F.sun * (1 - smoothstep(.05, .3, F.rain)); let wet = i.k.x * (1 - F.wood.x * step(F.rain, .3)) * (1 - .6 * dried); let f = fine.w - .5; let px = in_pixel(fine.w);

  // litter: wet brown leaves and needles over humus
  let L = scan2(p, T_LITTER, 1.26, 1.31); var c = mix(saturate_color(L.color, .92) * .84, vec3f(.046, .031, .017), cov(fine.y, .30, .70, vf.y) * .55); var g = L.slope; var vs = .159;
  // under planted conifers lie brown needles, in long drifts between the rows
  if (MOSSY > 0) { let k = cov(big.y * .6 + fine.z * .4 + (fine.w - .5) * .3, .40, .58, vf.x); let N = scan2(p, T_NEEDLES, .8, 1.31); c = mix(c, N.color * .80, k); g = mix(g, N.slope, k); }
  // moss: a green carpet with yellow tips, dark between the shoots
  let va = moss + f * 1.25; var a = 0.0;
  if (va > .30) { let M = scan2(p, T_MOSS, 2.6, 1.31); a = cov(va + (M.h - .65) * .7, .37, .63, 1.5625 * (vf.w + px)); c = mix(c, M.color * (.87 + (big.x - .5) * vec3f(1.4, 1.17, 1.09)) * select(1.0, mix(.34, 1.12, smoothstep(.30, .74, M.h * .7 + fine.z * .3)), CLEAR_SKY || MOSSY > 0), a); g = mix(g, M.slope, a); vs = mix(vs, .087, a); }
  // turf: old and new blades lying on each other, they close the ground between the tufts (pipeline/photo/thatch.py)
  var old = 0.0; let vg = max(turf + .20, moss * select(.9, .45, CLEAR_SKY && !FROZEN && MOSS_DRY < .7)) + f; if (vg > .30) { let t = cov(vg, .32, .68, vf.w + px); let M = scan2(p, T_TURF, 2.0, 1.31); c = mix(c, M.color * mix(.38, 1.0, cov(fine.y + (big.y - .5) * .5, .28, .66, vf.y)) * select(1.0, mix(.42, 1.10, smoothstep(.28, .72, M.h * .7 + fine.z * .3)), CLEAR_SKY && !FROZEN), t); g = mix(g, M.slope, t); vs = mix(vs, .066, t); a *= 1 - t; old = t; }
  // late in the year (pipeline/tracks) what grows on the ground has died: straw and rust
  if (FADED_SHARE > 0) { c = mix(c, lum(c) * FADED, FADED_SHARE * (1 - .85 * a * step(.01, green))); }
  // bare gravel like the shoulder of the road, and mud with stones in it
  let edge = i.k.y; let vb = max(bare, edge * .62) + f * 1.1 + (big.x - .5) * .3 - .10 * smoothstep(.2, .6, turf); let vu = mud + f * .8; var b = 0.0; var u = 0.0;
  if (vb > .34 || vu > .28) {
    u = cov(vu, .30, .70, .64 * (vf.w + px)); b = cov(vb, .40, .60, .49 * (vf.w + px)); let M = scan2(p, T_MUD, 1.3, 1.23); var gc = mix(saturate_color(M.color, .50) * 1.25, vec3f(.094, .076, .054), .40); let mc = mix(saturate_color(M.color, .85) * .85, vec3f(.056, .040, .026), .45);
    // next to the road it is the gravel of its shoulder, which runs out raggedly here
    if (edge > 0) { gc = mix(gc, pow(saturate_color(mix(saturate_color(M.color, .48) * 1.35, vec3f(.128, .092, .056), .30), 1.12) * .74, vec3f(1.05)) * .78 * select(vec3f(1), select(vec3f(.72, .69, .64), min(DRY_GRAVEL / vec3f(1.2, 1.1, .92), vec3f(1)), F.cover.x > .5), CLEAR_SKY && F.sun > 0), smoothstep(.0, .25, edge)); }
    c = mix(c, mix(gc, mc, u), b); g = mix(g, M.slope * mix(.75, 1, u), b); c = mix(c, mc, u * .5); vs = mix(vs, .056, b); a *= 1 - b;
  }
  // bare earth is never clean: brown leaves, needles and old grass lie on it in heaps
  if (b > .01 && F.cover.z < .5) { let heap = b * (1 - .5 * u) * cov(fine.x * .6 + fine.z * .4 + (fine.w - .5) * .5, .36, .60, vf.x); var fallen = mix(L.color * .95, vec3f(.105, .078, .046), .35); if (FADED_SHARE > 0) { fallen = mix(fallen, min(lum(fallen), .11) * FADED * .8, FADED_SHARE); } c = mix(c, fallen, .85 * heap); g = mix(g, L.slope, heap); }
  if (GRASS_BETWEEN > 0 && edge > .01) { let M = scan1(p, T_TURF, .5, vec2f(1, 0), vec2f(0)); let mat = GRASS_BETWEEN * smoothstep(0, .5, edge + f * .4); c = mix(c, M.color * vec3f(2.00, 1.58, 1.62), mat); g = mix(g, M.slope, mat); }     // the mat of straw of road.wgsl goes on under the plants
  // stones that the cars have thrown out, fewer and fewer into the grass
  if (near > 0 && edge + b > .02 && F.cover.y < .5) { let at = p.xy + p.origin; let much = sat(edge * .55 + b * .30) * smoothstep(.25, .6, fine.x); let k1 = bits(at, p.dx, p.dy, .05, much, false); let k2 = bits(at + 5.7, p.dx, p.dy, .12, much * .3, false); let rock = grain(c, .075) / 1.44; c = mix(c * k1.dark, k1.color * rock, k1.a); g = mix(g, k1.slope, k1.a); c = mix(c * k2.dark, k2.color * rock, k2.a); g = mix(g, k2.slope, k2.a); }
  // the green cushions of a wood are never bare: dark hollows between the shoots, and leaves and bits of twigs that have fallen on them
  if (CLEAR_SKY && !FROZEN && MOSS_DRY < .7 && near > 0 && edge < .5) { let green_ = max(old, a) * (1 - b) * (1 - u); if (green_ > .05) { c *= mix(1.0, mix(.55, 1.12, smoothstep(.38, .60, fine.x * .6 + fine.w * .4)), green_); let at = p.xy + p.origin; let brown = .9 * F.land.x;       /* in summer last year's leaves lie there, not yellow ones */ let flat_ = smoothstep(.86, .97, geo.z);          /* seen from above only: on a bank they would be drawn out into streaks */ let l1 = bits(at + 6.1, p.dx, p.dy, .060, flat_ * green_ * (.55 - .25 * brown) * smoothstep(.34, .60, fine.y), true); let l2 = bits(at + 2.9, p.dx, p.dy, .095, flat_ * green_ * (.28 - .16 * brown), true); c = mix(c * l1.dark, mix(l1.color * vec3f(.62, .58, .70), lum(l1.color) * vec3f(1.20, .95, .66) * .26, brown), l1.a); g = mix(g, l1.slope, l1.a); c = mix(c * l2.dark, mix(l2.color * vec3f(.62, .58, .70), lum(l2.color) * vec3f(1.20, .95, .66) * .26, brown), l2.a); g = mix(g, l2.slope, l2.a); } }
  // slopes of the dry south are rubble: stones of three sizes lie on the bare earth, more where it is steep
  let steep = smoothstep(.97, .82, geo.z); let open = max(b, steep) * (1 - .6 * old * (1 - steep));
  if (near > 0 && MOSS_DRY > .7 && open > .05 && edge < .5) { let at = p.xy + p.origin; let much = open * mix(.45, 1.0, steep) * smoothstep(.22, .48, fine.x * .5 + big.z * .5); let r1 = bits(at + 1.7, p.dx, p.dy, .16, much * .8, false); let r2 = bits(at + 9.1, p.dx, p.dy, .34, much * .55, false); let r3 = bits(at + 4.4, p.dx, p.dy, .07, much, false); let rock = grain(c, .075) / 1.30;
    c = mix(c * r3.dark, r3.color * rock, r3.a); g = mix(g, r3.slope, r3.a); c = mix(c * r1.dark, r1.color * rock, r1.a); g = mix(g, r1.slope, r1.a); c = mix(c * r2.dark, r2.color * rock, r2.a); g = mix(g, r2.slope, r2.a); }
  // wet ground at the water, damp patches everywhere
  c = mix(c, saturate_color(c, 1.1) * .42, wet * .7); c *= mix(1, .78, cov(big.y, .35, .75, 0)) * 1.44; let damp = cov(fine.z, .42, .68, vf.z); let bu = b * u; let gloss = max(wet, bu) * (1 - .9 * dried);
  let kept = .5 * (keep(lg, vec4f(1.35), vec4f(-7.6), vec4f(-6.3)).x + keep(lg, vec4f(1.35), vec4f(-6.3), vec4f(-7.6)).x); let lost = vs * (1 - kept) * near;
  c = mix(seasonal(c, .8 * sat(turf + .35)), c, max(max(b, u), .7 * old)); if (F.land.x > 0) { c = mix(c, vec3f(.78, 1.02, .36) * (lum(c) * .9), .35 * F.land.x * (1 - F.land.z) * (1 - max(b, u)) * (1 - .6 * old)); }     // the year: green shoots through the litter
  // open country: where the tufts are too far away to be drawn the ground keeps their pattern, straw with dark gaps
  if (F.wood.x > 0 || F.wood.z > 0) { let far = smoothstep(16.0, 48.0, length(i.rel)) * (1 - max(b, u)) * select(.6, 1.0, F.wood.x > 0); if (far > 0) { let t = textureSampleGrad(noiseTex, softRepeat, (p.xy + fract(p.origin / 23) * 23) / 23, N_COARSE, p.dx / 23, p.dy / 23); let tuft = smoothstep(.34, .60, t.x * .6 + t.z * .4); c = mix(c, mix(lum(c) * vec3f(.50, .48, .30), lum(c) * vec3f(1.62, 1.30, .74), tuft) * mix(.85, 1.15, big.y), .80 * far); } }
  // the same beside a road of its own: from the distance on where only a few bushes are drawn, scrub and tufts go on as dark spots of two sizes
  if (CLEAR_SKY && FADED_SHARE > 0 && !FROZEN) { let far = smoothstep(22.0, 60.0, length(i.rel)) * (1 - .55 * u) * (1 - smoothstep(.02, .3, edge)); if (far > 0) {
    let t = textureSampleGrad(noiseTex, softRepeat, (p.xy + fract(p.origin / 31) * 31) / 31, N_COARSE, p.dx / 31, p.dy / 31); let v = textureSampleGrad(noiseTex, softRepeat, (p.xy.yx + fract(p.origin.yx / 9) * 9) / 9, N_COARSE, p.dy.yx / 9, p.dx.yx / 9); let tuft = smoothstep(.46, .60, t.x * .55 + v.z * .45); let bush = smoothstep(.55, .66, t.z * .6 + v.x * .4);
    let hue = select(vec3f(1.05, 1.0, .60), SCRUB.rgb, SCRUB.w > 0); let l = lum(c); let dry = MOSS_DRY > .7; let green = HERBS.w > 0 && !dry; c = mix(c, l * mix(select(select(vec3f(.62, .58, .44), HERBS.rgb * .58, green), vec3f(.58, .49, .32), dry), select(select(vec3f(1.12, 1.04, .84), HERBS.rgb * vec3f(1.12, 1.0, 1.05), green), vec3f(1.12, .95, .62), dry), tuft), select(.75, .92, dry || green) * far); c = mix(c, min(l, .12) * hue * .42, .80 * far * bush); } }
  // farther away than tufts are drawn, dry country is still covered with them: straw, not the grey of bare earth
  if (CLEAR_SKY && MOSS_DRY > .7 && !FROZEN) { let bare = smoothstep(55.0, 105.0, length(i.rel)); if (bare > 0) { let t = textureSampleGrad(noiseTex, softRepeat, (p.xy + fract(p.origin / 17) * 17) / 17, N_COARSE, p.dx / 17, p.dy / 17); let heap = smoothstep(.42, .58, t.x * .5 + t.y * .5);
      // bushes and stones too far to stand there by themselves: sharp along the road, or they smear into stripes
      let u = textureSampleGrad(noiseTex, softRepeat, (p.xy + fract(p.origin / 34) * 34) / 34, N_COARSE, p.dx * .3 / 34, p.dy * .3 / 34); let v = textureSampleGrad(noiseTex, softRepeat, (p.xy.yx + fract(p.origin.yx / 23) * 23) / 23, N_COARSE, p.dx.yx * .3 / 23, p.dy.yx * .3 / 23);
      var dry = mix(vec3f(.070, .059, .036), vec3f(.150, .126, .082), heap) * mix(.75, 1.2, big.y); dry = mix(dry, vec3f(.205, .188, .158), smoothstep(.548, .572, v.x * .7 + u.y * .3)); dry = mix(dry, vec3f(.030, .036, .014), .85 * smoothstep(.505, .540, u.x * .7 + v.y * .3)); c = mix(c, dry, .88 * bare); } }
  if (F.soil.y > 0) { c = redden(c, max(max(b, .18), .75 * smoothstep(.0, .25, edge))); }
  // the tyres of this car beside the road: blades pressed flat, the earth below torn open where a wheel slipped
  var mark = Print(0, 0, 0, vec2f(0), 1); if (near > 0 && i.end == 0u && abs(i.k.w) < 5.9) { let at = vec2f(i.k.w, i.k.z); mark = tyre_print(at, tyre_tracks(at).z, foot, fine.wy, 1, .5 * smoothstep(.4, .6, fine.z), F.soil.x); c = mix(c * mix(1, .66, mark.press) * mark.bars, vec3f(.046, .034, .023) * (.7 + .7 * fine.w), .85 * mark.torn); g *= 1 - .4 * mark.press; }
  // snow on everything that is not steep, in patches when there is only a little of it; litter and grass look through where it is thin
  var thick = F.cover.z; if (FROZEN && thick < 1) { thick = min(thick * 1.25, 1.0); thick = .92 * cov(big.x * .55 + big.y * .20 + f * .45 + .12, 1.0 - thick, 1.12 - thick, vf.w); }
  let snow = thick * smoothstep(.40, .72, geo.z + f * .25) * mix(.72, 1, cov(big.x + f * .3, .30, .55, vf.w));
  var o: Ground; var s = surface_default(); let east = world_image_dir(vec3f(1, 0, 0), i.end); let T = normalize(east - geo * dot(geo, east)); let B = cross(geo, T) * hand(i.end); s.geo = geo; s.albedo = c * mix(shot_tone(.9), 1, smoothstep(.1, .7, edge) * b); s.normal = seen(normalize(tilt(geo, g, T, B) - screen_slope(i0.rel, geo, a) * (.020 * near)), geo, normalize(-i.rel), 1); s.rough = mix(mix(.85, .62, damp), .94, dried); s.f0 = .034 * 2 * mix(.16, .20, gloss);
  s.coatNormal = normalize(mix(s.normal, geo, .4)); s.coat = gloss; s.coatRough = mix(.34, .18, wet); s.ao = 1 - .5 * min(lost, .5); o.s = s; o.sheet = 0; o.sheetNormal = vec3f(0, 0, 1); if (snow > .001) { s.albedo = mix(s.albedo, vec3f(.60, .63, .67) * (.90 + .2 * fine.y) * mix(1, .78, mark.press), snow * (1 - .7 * mark.torn)); s.normal = normalize(mix(s.normal, geo, snow * .8)); s.rough = mix(s.rough, .85, snow); s.coat *= 1 - snow; s.ao = mix(s.ao, 1, snow); o.s = s; } o.lost = lost * (1 - snow); o.coatLost = lost * .36; o.glitter = 1; return o;
}
fn land_surface(i: LandIn) -> Surface { return land_ground(i).s; }

/** Mean colours by the masks, for the mirror, the cube around the car and far away. */
fn land_color(m: vec4f, wet: f32) -> vec3f { var c = vec3f(.128, .078, .034); c = mix(c, vec3f(.070, .079, .020), smoothstep(.3, .7, m.y)); c = mix(c, vec3f(.107, .108, .041), smoothstep(.3, .7, m.x)); if (FADED_SHARE > 0) { c = mix(c, lum(c) * FADED, min(FADED_SHARE * 1.25, 1)); } let bare = smoothstep(.35, .65, m.z); c = mix(seasonal(c, .8), vec3f(.104, .083, .056), bare); return mix(c * mix(1, .6, wet) * (1.25 * shot_tone(.9)), vec3f(.54, .57, .61), F.cover.z * .9); }

@vertex fn land_vs(v: LandVertex, @builtin(instance_index) id: u32) -> LandIn { return land_vertex(v, id); }
@fragment fn land_fs(i: LandIn) -> @location(0) vec4f { return vec4f(shade_ground(land_ground(i), i.rel, i.k.zw, i.pix.xy, 0), 1); }
/** Slopes that the mirror sees from below get the alpha -1: they are holes of the world and not sky. */
@fragment fn land_far(i: LandIn, @builtin(front_facing) front: bool) -> @location(0) vec4f { return vec4f(land_color(i.m, i.k.x) * ground_light(i.k.zw, 1), select(-1.0, 1.0, front)); }
