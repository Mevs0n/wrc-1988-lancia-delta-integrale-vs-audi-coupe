/** The shape of the single cars above the belt line, and their length. Windscreen, roll cage and cabin of the game belong to one car; every car of the eighties was built around them at first, so all of them came out equally high and with the same flat screen.
 * Seen from outside, body, cage and screen are therefore bent together, by the same function, to the height, the rake, the narrower roof and the curved screen of the real car, and the axles move to its wheelbase. From the seat nothing is bent. The cars drawn since have height, screen and roof of their own (1, 0, 0, 0) and only their axles move. */
import { CARS_OF } from '../physics/params';

/** [height over the belt, share of 58 cm; how far the top of the screen lies further back, m; how much narrower the roof is, share; how far the middle of the screen stands out, m] */
const FORMS: Record<string, [number, number, number, number]> = {
  quattro: [1, 0, 0, 0], coupe: [1, 0, 0, 0], sierra: [1, 0, 0, 0], xr4x4: [1, 0, 0, 0], m3: [1, 0, 0, 0], mazda: [1, 0, 0, 0],
  celica: [1, 0, 0, 0], supra: [1, 0, 0, 0], golf: [1, 0, 0, 0], kadett: [1, 0, 0, 0], renault: [1, 0, 0, 0], nissan: [1, 0, 0, 0], subaru: [1, 0, 0, 0],
};
/** The eight numbers for form() below; `name` = folder of the outside, "car/celica". All zero = nothing is bent, as for the bodies of pipeline/cars80/real.py, which have their real shape. */
export function formOf(name: string): number[] { const k = name.replace(/\/+$/, '').split('/').pop() ?? '', f = FORMS[k]; return f ? [1 - f[0], f[1], f[2], f[3], ((CARS_OF[k as keyof typeof CARS_OF] as { wheelbase?: number })?.wheelbase ?? 2.46) / 2 - 1.23, 0, 0, 0] : [0, 0, 0, 0, 0, 0, 0, 0]; }

/** a: height taken away, rake, narrower, bow; b.x: what each axle is moved out, m */
export const FORM_WGSL = /* wgsl */`
fn form(p: vec3f, a: vec4f, b: vec4f) -> vec3f {
  let up = max(p.z - .885, 0); let t = up / .577; let s = p.y - (.755 - .595 * t); let w = p.x / .72; var q = p; q.z -= a.x * up; q.x *= 1 - a.z * t; q.y -= a.y * t * clamp((p.y + .6) / .76, 0, 1);
  q.y += a.w * max(1 - w * w, 0) * smoothstep(-.25, 0, s) * (1 - smoothstep(.10, .45, s)) * smoothstep(.70, .885, p.z) + b.x * sign(p.y) * clamp((abs(p.y) - .40) / .32, 0, 1); return q;
}
/** Direction of the surface after form(): two directions along it are carried over. */
fn form_normal(p: vec3f, n: vec3f, a: vec4f, b: vec4f) -> vec3f { let u = normalize(cross(n, select(vec3f(1, 0, 0), vec3f(0, 1, 0), abs(n.x) > .7))); let v = cross(n, u); let o = form(p, a, b); return normalize(cross(form(p + u * .002, a, b) - o, form(p + v * .002, a, b) - o)); }
`;
