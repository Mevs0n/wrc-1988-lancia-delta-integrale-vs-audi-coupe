"""Hears a whole drive again, with engine and all: does it say what he was meant to say?   python listen.py out result.mp3 takes/

out.json comes from test/codriver_mix.ts, result.mp3 from mix.py, takes/ from say.py (what every clip says). Prints the row of calls with the words that a speech recogniser hears there, WRONG where a corner is heard with another number or side, or where less than half of a sentence is heard. Screams are not judged by words. The end code is the number of WRONG corners."""
import json, os, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'say.py')).read(); ns = {'re': re}; exec(src[src.index('NUM ='):src.index('def trim')], ns); norm = ns['norm']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pack import SHORT, original
base, sound, takes = sys.argv[1:4]; T = json.load(open(base + '.json')); R = 16000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', sound, '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4')
m = WhisperModel('small.en', device='cpu', compute_type='int8', cpu_threads=2); HINT = 'Rally pace notes: hairpin left, two right, three left, four, five, six, into, long, tightens up, opens up, over crest, one fifty.'
hear = lambda a, b: ' '.join(s.text.strip() for s in m.transcribe(np.pad(x[max(0, int(a * R)):int(b * R)], 6000), language='en', beam_size=3, hotwords=HINT, condition_on_previous_text=False)[0])
whole = m.transcribe(x, language='en', word_timestamps=True, condition_on_previous_text=False, hotwords=HINT)[0]; words = [w for s in whole for w in s.words]; wrong = 0; corner = re.compile(r'(hairpin|one|two|three|four|five|six) (left|right)')
for i, q in enumerate(T):
    source = original(q['clip'], takes); text = SHORT[source][2] if source in SHORT else json.load(open(f'{takes}/{source}.json'))['text']; want = norm(text); a, b = q['start'], q['end']; got = norm(' '.join(w.word for w in words if a - .15 < (w.start + w.end) / 2 < b + .15)); alone = norm(hear(a - .1, b + .1)); flag = ''
    if corner.search(want): flag = '' if any(corner.findall(g)[:1] == corner.findall(want)[:1] for g in (got, alone)) else 'WRONG'
    elif '_3' not in q['clip'] and q['why'] == 'finished' and max(len(set(want.split()) & set(g.split())) for g in (got, alone)) < .5 * len(set(want.split())): flag = 'WRONG'
    wrong += bool(flag); print(f"{a:6.2f} – {b:6.2f}  {q['clip']:12s} {text!r:44s} whole: {got!r:36s} alone: {alone!r}  {flag}{'' if q['why'] == 'finished' else '  ' + q['why']}", flush=True)
print(len(T), 'calls,', wrong, 'WRONG'); sys.exit(min(wrong, 99))
