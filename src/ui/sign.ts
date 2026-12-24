import { markup } from './dom';

/** The slab behind whatever is chosen: a leaning bar and a short one behind it, like the stripes on a door. w × h in 1/100 rem. */
export function sign(w: number, hgt: number): SVGSVGElement {
  const lean = hgt * .2, short = hgt * .16, gap = hgt * .1, bar = (a: number, b: number) => `M${(a + lean).toFixed(1)} 0H${(b + lean).toFixed(1)}L${b.toFixed(1)} ${hgt}H${a.toFixed(1)}Z`, end = w - lean;
  return markup(`<svg class="sign" viewBox="0 0 ${w} ${hgt}" style="width:${w / 100}rem;height:${hgt / 100}rem"><path class="plate" d="${bar(0, end - short - gap)}"/><path class="dash" d="${bar(end - short, end)}"/></svg>`);
}
