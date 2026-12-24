/** The open book of the co-driver: the same notes of the road that he reads aloud (codriver.ts), as signs for the shader (`notes_page` in car.wgsl). */
import { lineOf } from './codriver.ts';
import type { Note } from './stage.ts';

/** Signs of the felt pen, 1 … ; 0 = nothing. The shapes stand in the same order in car.wgsl. */
const SIGNS = '0123456789LR->o^+JUMPH';
/** Two pages of eight lines, eight signs to a line. */
export const LINES = 16, WIDE = 8;
/** As he says them (codriver.ts): nearer than LINK is "into", from GAP on the distance is called, rounded to FAR. */
const LINK = 32, GAP = 48, FAR = [50, 70, 100, 150, 200];

/** "4 left long tightens", 70 m to the next → "4L->  70". Hairpin H, long -, tightens >, opens o, over crest ^, into +. */
export function written(n: Note, next?: Note): string {
  const l = lineOf(n); if (!l) return ''; if (l === 'jump') return 'JUMP'; const own = (l[0] === '1' ? 'H' : l[0]) + l[1] + [...l.slice(2)].map(c => ({ l: '-', t: '>', o: 'o', c: '^' } as Record<string, string>)[c]).join('');
  const d = next ? next.s0 - n.s1 : 0, way = !next ? '' : next.grade && d < LINK ? '+' : d < GAP ? '' : String(FAR.reduce((a, b) => Math.abs(b - d) < Math.abs(a - d) ? b : a)); return own.padEnd(WIDE - way.length) + way;
}

export class Notebook {
  /** signs, line by line */ readonly signs = new Uint8Array(LINES * WIDE);
  /** line of the note that counts now, −1 = none */ line = -1;
  private notes: readonly Note[] | null = null; private from = -1; private blind = false; private text: string[] = [];
  /** at = the note that comes next. In a rally without pace notes the pages are empty. Four lines from the top the leaf is turned: farther down his arm lies on the page. Returns true when something else is written there. */
  open(notes: readonly Note[], at: number, blind: boolean): boolean {
    let changed = blind !== this.blind; if (notes !== this.notes) { this.notes = notes; this.text = notes.map((n, i) => written(n, notes[i + 1])).filter(Boolean); this.row = notes.map(n => !!lineOf(n)).reduce<number[]>((a, x) => [...a, a[a.length - 1] + +x], [0]); changed = true; }
    const k = this.row[Math.min(at, this.row.length - 1)], from = k - k % 4; this.line = blind || k >= this.text.length ? -1 : k - from; if (!changed && from === this.from) return false; this.from = from; this.blind = blind;
    this.signs.fill(0); if (!blind) for (let i = 0; i < LINES; i++) [...this.text[from + i] ?? ''].forEach((c, j) => { this.signs[i * WIDE + j] = SIGNS.indexOf(c) + 1; }); return true;
  }
  /** how many lines are written before note i */ private row: number[] = [0];
}
