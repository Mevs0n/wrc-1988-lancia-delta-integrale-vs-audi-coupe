// Full-screen passes of the world layer.
struct FsOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f }
@vertex fn fs_vertex(@builtin(vertex_index) i: u32) -> FsOut { let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); var o: FsOut; o.pos = vec4f(p.x * 2 - 1, 1 - p.y * 2, 0, 1); o.uv = p; return o; }
@fragment fn raw(i: FsOut) -> @location(0) vec4f { return textureLoad(color, vec2i(i.pos.xy), 0); }

@group(1) @binding(0) var color: texture_2d<f32>;
@group(1) @binding(1) var depth: texture_depth_2d;
@group(1) @binding(2) var more: texture_2d<f32>;
/** The sky, and in open country the mountains at its foot: a photograph all around (pipeline/photo/horizon.py; upper half bare mountains, lower half the escarpment of East Africa), turned so that its sun stands where the sun of the stage does. Haze and brightness belong to the weather of the stage. A road of its own has its real mountains in that picture (pipeline/tracks/far.py). */
@fragment fn sky(i: FsOut) -> @location(0) vec4f {
  let dir = ray_dir(i.uv - V.jitter.xy); let c = sky_seen(dir); let size = vec2f(textureDimensions(color)); let turn = atan2(dir.y, dir.x); let step = length(fwidth(dir)) * .70710678;
  if (FAR_BAND.y > 0 && size.x > 16) {
    let row = (FAR_BAND.y - degrees(asin(clamp(dir.z, -1, 1)))) / (FAR_BAND.y - FAR_BAND.x); if (row < 0) { return vec4f(c, 1); }
    // from a road high above a valley one looks down past the foot of the picture: there the slopes go on as their own mirror image and melt into their mean colour, or the last row would hang down like a curtain
    let deep = smoothstep(.93, 1.25, row); let v = min(select(row, max(2 - row, .45), row > 1), .998); var p = textureSampleLevel(color, linearRepeat, vec2f(.5 - turn * .15915494, v), max(log2(step * size.x * .15915494), 0)); if (deep > 0) { p = mix(p, vec4f(textureSampleLevel(color, linearRepeat, vec2f(.5 - turn * .15915494, .93), 7.0).rgb * .85, 1), .75 * deep); }
    let hills = select(p.rgb * 2 * mix(SKY_SEEN, lum(SKY_SEEN) * vec3f(1.04, 1, .90), mix(.45, 1.0, deep)), behind_rain(p.rgb * 2) * SKY_GREY, veiled()); return vec4f(mix(c, hills * F.sky, p.a), 1);       // hills are lit by the sun as well as by the sky: with the blue of the sky alone woods turn teal
  }
  if (F.wood.x <= 0 || dir.z > .19 || size.x < 16) { return vec4f(c, 1); }
  let africa = F.wood.z > .9; let row = (.17453293 - asin(clamp(dir.z, -1, 1))) / .19634954; let u = select(.6162, .6006, africa) + (atan2(F.sunDir.y, F.sunDir.x) - turn) * .15915494;
  let p = textureSampleLevel(color, linearRepeat, vec2f(u, clamp(row, .006, .994) * .5 + select(0.0, .5, africa)), max(log2(step * size.x * .15915494), 0)); let clear = F.land.w;
  let grey = lum(c); let haze = mix(vec3f(grey) * vec3f(.80, .84, .90), vec3f(.150, .205, .285), clear); let land = mix(mix(vec3f(lum(p.rgb)), p.rgb, .6) * .42, p.rgb * .72, clear);
  return vec4f(mix(c, mix(land, haze, mix(.45, .20, clear) + .25 * smoothstep(.030, -.004, dir.z)), p.a), 1);
}
@fragment fn fog(i: FsOut) -> @location(0) vec4f {
  let p = vec2i(i.pos.xy); let c = textureLoad(color, p, 0); let z = textureLoad(depth, p, 0); if (c.a <= 0 || z <= 0) { return c; }
  let rel = rel_from_depth(i.uv, z); return vec4f(fog_apply(c.rgb, rel, shaft_at(more, i.uv, length(rel))), c.a);
}
/** The picture in the road: the way through the fog starts at the plane of the road, not at the mirrored camera. */
@fragment fn mirror_fog(i: FsOut) -> @location(0) vec4f {
  let p = vec2i(i.pos.xy); let c = textureLoad(color, p, 0); let z = textureLoad(depth, p, 0); if (z <= 0) { return c; } let rel = rel_from_depth(i.uv, z);
  let n = V.mirrorClip.xyz; let dc = dot(n, V.cam) + V.mirrorClip.w; let dr = dot(n, rel); let t = sat(-dc / max(dr, 1e-4)); let f = fog_between(V.cam + rel * t, V.cam + rel); return vec4f(mix(c.rgb, f.sky + f.sun, f.amount), 1);
}
/** Half size with a soft kernel (13 reads), skips places without picture. */
@fragment fn down(i: FsOut) -> @location(0) vec4f {
  let t = 1 / vec2f(textureDimensions(color)); var s = vec4f(0); let o = array<vec3f, 13>(vec3f(0, 0, .125), vec3f(-1, -1, .125), vec3f(1, -1, .125), vec3f(-1, 1, .125), vec3f(1, 1, .125), vec3f(-2, 0, .0625), vec3f(2, 0, .0625), vec3f(0, -2, .0625), vec3f(0, 2, .0625), vec3f(-2, -2, .03125), vec3f(2, -2, .03125), vec3f(-2, 2, .03125), vec3f(2, 2, .03125));
  for (var k = 0; k < 13; k++) { s += textureSampleLevel(color, linearClamp, i.uv + o[k].xy * t, 0) * o[k].z; } return select(vec4f(0), vec4f(s.rgb / s.a, 1), s.a > .001);
}
@fragment fn copy(i: FsOut) -> @location(0) vec4f { return textureSampleLevel(color, linearClamp, i.uv, 0); }
@fragment fn copy_world(i: FsOut) -> @location(0) vec4f { return vec4f(textureSampleLevel(color, linearClamp, i.uv, 0).rgb, 0); }
/** Simple picture for tests, until the film look is in place. */
@fragment fn show(i: FsOut) -> @location(0) vec4f { let c = textureSampleLevel(color, linearClamp, i.uv, 0).rgb * 2.0; let x = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); let k = clamp(x, vec3f(0), vec3f(1)); return vec4f(select(1.055 * pow(k, vec3f(1 / 2.4)) - .055, k * 12.92, k <= vec3f(.0031308)), 1); }
