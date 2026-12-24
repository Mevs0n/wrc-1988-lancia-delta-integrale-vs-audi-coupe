/** The arrow of a pace note as SVG text: one thin line of even width with an open point. */

/** Way of the road through a right-hand corner in a box of 100 × 100: it comes from below and bends the more, the lower the grade. 0 = the road lifts the car: arrow above a hump. */
export function bend(grade: number): string {
  if (grade <= 0) return '<path d="M50 60V14M32 32L50 14L68 32M12 90Q50 56 88 90"/>';
  if (grade === 1) return '<path d="M28 90V42A21 21 0 0 1 70 42V74M52 56L70 74L88 56"/>';
  // enters straight, then an arc of `a` degrees, then a straight end with the point
  const g = Math.min(6, grade), a = [0, 0, 104, 78, 56, 37, 21][g] * Math.PI / 180, r = 24, x0 = [0, 0, 26, 28, 33, 39, 43][g], y0 = [0, 0, 56, 54, 52, 50, 48][g], sin = Math.sin(a), cos = Math.cos(a), x1 = x0 + r * (1 - cos), y1 = y0 - r * sin, L = [0, 0, 30, 28, 28, 28, 28][g];
  const px = x1 + sin * L, py = y1 - cos * L, at = (u: number, v: number) => (px + sin * u + cos * v).toFixed(1) + ' ' + (py - cos * u + sin * v).toFixed(1);
  return `<path d="M${x0} 90V${y0}A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}L${at(0, 0)}M${at(-18, -18)}L${at(0, 0)}L${at(-18, 18)}"/>`;
}
