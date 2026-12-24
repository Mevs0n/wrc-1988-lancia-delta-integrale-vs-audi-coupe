// Behind the start and behind the finish the world goes on as its own mirror image (src/world/ends.ts, the numbers are the same). The mirrors are upright planes across the road at s = 0 (y = 0) and at s = 1604. Comes after frame.wgsl.
const STAGE_LENGTH: f32 = 1604;
// The next two are those of the road of the film; shared.ts puts those of another road in their place.
const FINISH_AT = vec2f(-777.021627, 907.321729);
const FINISH_DIR = vec2f(-.9495666026, -.3135654114);                              // away from the stage
/** Is the sky a clear one with its sun already in the baked light (pipeline/tracks)? Else it is that of the film. */
const CLEAR_SKY = false;
// its sky was closed when the light was baked
const CLOSED_SKY = false;
/** How much of a clear sky the camera sees. */
const SKY_SEEN = vec3f(.34, .50, .82);
/** Colour of the shade under it against the traced one: a photographer balances half of the blue away. */
const SHADE_TINT = vec3f(1);
/** Crushed stone that has frozen dry is far paler than the wet shoulder of the film; how much grass grows between the wheel tracks. */
const DRY_GRAVEL = vec3f(2.15, 1.93, 1.64); const GRASS_BETWEEN = 0.0;
/** Was the night so cold that ditches and puddles are ice? */
const FROZEN = false;
/** Colour of the grass and the leaves on the ground at that time of the year, and how much of it there is. */
const FADED = vec3f(1.42, 1.02, .56); const FADED_SHARE = 0.0;
/** The bushes and the grass of a road with a season of its own (Road.light.scrub, .herbs): hue of their leaves at brightness 1, and by which share they take it. */
const SCRUB = vec4f(0); const HERBS = vec4f(0); const NEEDLES = vec4f(0);
/** The picture with the mountains around such a road (sky/horizon.avif, pipeline/tracks/far.py) reaches from … to … degrees above the horizon; 0 = there is none. */
const FAR_BAND = vec2f(0);
/** How much of the ground of such a road is covered with moss and dead needles between the trees, 0 … 1 (Road.light.mossy). */
const MOSSY = 0.0;
/** Fair weather clouds over such a road: how many, 0 … 1, and which piece of the pattern (Road.light.clouds). */
const CLOUDS = vec3f(0);
/** How far the moss on stones and trunks has dried up. */
const MOSS_DRY = 0.0;

/** Place of which p (world) is the image, p itself beside the stage. For everything that is looked up by its place in the world: sun, openness, noise. */
fn world_fold(p: vec3f) -> vec3f { let over = dot(p.xy - FINISH_AT, FINISH_DIR); if (-p.y >= over) { return vec3f(p.x, abs(p.y), p.z); } return vec3f(p.xy - FINISH_DIR * (2 * max(over, 0)), p.z); }
/** The same for metres along the stage. */
fn stage_fold(s: f32) -> f32 { return STAGE_LENGTH - abs(STAGE_LENGTH - abs(s)); }
/** Image of a place given relative to the camera. end: 0 = the thing itself, 1 = its image behind the start, 2 = behind the finish. */
fn world_image(rel: vec3f, end: u32) -> vec3f {
  if (end == 1u) { return vec3f(rel.x, -rel.y - 2 * V.cam.y, rel.z); }
  if (end == 2u) { return vec3f(rel.xy - FINISH_DIR * (2 * (dot(rel.xy, FINISH_DIR) + dot(V.cam.xy - FINISH_AT, FINISH_DIR))), rel.z); }
  return rel;
}
/** Image of a direction or normal. A reflection turns the winding of triangles round. */
fn world_image_dir(n: vec3f, end: u32) -> vec3f {
  if (end == 1u) { return vec3f(n.x, -n.y, n.z); }
  if (end == 2u) { return vec3f(n.xy - FINISH_DIR * (2 * dot(n.xy, FINISH_DIR)), n.z); }
  return n;
}
