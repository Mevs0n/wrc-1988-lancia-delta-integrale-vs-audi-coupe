"""Speaks the lines of the co-driver. A few lines are said in one breath, as in a car: alone, two words come out badly. Then they are cut apart in the pauses, and what is not good enough is said again in other company.

  python say.py lines.json out/ [worker=0/3] [rounds=6] [only=regex] [wild=1 (the screams)]

lines.json: [{"id": "4L_1", "text": "Four left!", "mood": 0|1|2, "hear": "four left"}, ...]
Voice: Chatterbox by Resemble AI (MIT) with the voice that comes with the model; nobody is imitated. What a take is worth: a speech recogniser has to
understand every word, it has to be quick, and the more excited the mood is, the higher and livelier the pitch.
  pip install chatterbox-tts faster-whisper pyworld soundfile "setuptools<80" """
import sys, os, json, re, difflib, zlib
import numpy as np, soundfile as sf, torch, pyworld as pw
from scipy.signal import resample_poly
o = dict(a.split('=', 1) for a in sys.argv[3:]); w, n = map(int, o.get('worker', '0/1').split('/')); T = int(o.get('rounds', 6)); torch.set_num_threads(int(o.get('threads', 1)))
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
MOOD = {0: (.6, .45, .7), 1: (.8, .4, .75), 2: (1.1, .35, .8), 3: (1.9, .3, .9)}                 # exaggeration, cfg, temperature
WILD = re.compile(r'^(terror|crash)')               # said alone and never the same way twice: the highest and loudest take wins
PITCH = {0: 140, 1: 170, 2: 215, 3: 300}          # Hz; close together, so that the voice does not jump
NUM = dict(zip('1 2 3 4 5 6 50 60 70 80 100 150 200 300'.split(), 'one two three four five six fifty sixty seventy eighty|one hundred|one fifty|two hundred|three hundred'.replace(' ', '|', 9).split('|')))
def norm(s):
    s = re.sub(r"[^a-z0-9' ]", ' ', s.lower().replace('-', ' ')).replace('hair pin', 'hairpin'); s = ' '.join(NUM.get(q, q) for q in s.split()); s = re.sub(r'\bfor\b', 'four', s); s = re.sub(r'\b(to|too)\b', 'two', s) if 'too' not in s else s; s = re.sub(r'\bbreak(s?)\b', r'brake\1', s); s = re.sub(r'\b(ok|okay)\b', 'okay', s); return s.replace("'", '').replace('in to', 'into').replace('loosing', 'losing').replace('a hundred', 'one hundred').strip()
def trim(x, sr):
    if len(x) < sr // 10: return x[:0]
    h = sr // 100; e = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)]); on = np.where(e > max(e.max() * .035, 1e-4))[0]
    if not len(on): return x[:0]
    a, b = max(0, on[0] - 6) * h, min(len(x), (on[-1] + 5) * h); y = x[a:b].copy(); k = min(len(y) // 4, sr // 80); y[:k // 3] *= np.linspace(0, 1, k // 3); y[-k:] *= np.linspace(1, 0, k); return y
WORDS = 'Rally pace notes: hairpin left, two right, three left, four right, five left, six right, into, long, tightens up, opens up, over crest, one fifty, brake, flat out.'
def cut(x, sr, words, lines):
    """Pieces of a breath: (line, heard, sound). words = (text, start, end) of the recogniser."""
    heard = [(w, a, b) for t, a, b in words for w in norm(t).split()]; want = [(w, i) for i, l in enumerate(lines) for w in norm(l.get('hear', l['text'])).split()]; of = {}
    for tag, a, b, c, d in difflib.SequenceMatcher(None, [w for w, _ in want], [h[0] for h in heard], autojunk=False).get_opcodes():
        if tag == 'equal':
            for k in range(b - a): of[a + k] = c + k
    h = sr // 100; e = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)]); loud = np.percentile(e, 95); edge, pos = [0], 0
    count = [sum(1 for _, i in want if i == k) for k in range(len(lines))]; out = []
    for k in range(len(lines) - 1):          # the quietest place between the last word of one line and the first of the next
        pos += count[k]; a, b = of.get(pos - 1), of.get(pos)
        if a is None or b is None: edge.append(None); continue
        p, q = max(0, int(heard[a][2] * 100) - 22), min(len(e), int(heard[b][1] * 100) + 22); z = np.convolve(e[p:q], np.ones(4) / 4, 'same') if q - p > 5 else None; edge.append(p + int(z.argmin()) if z is not None and z.min() < .09 * loud else None)
    edge.append(len(e)); pos = 0
    for k, l in enumerate(lines):
        if edge[k] is not None and edge[k + 1] is not None: a, b = edge[k], edge[k + 1]; out.append((l, ' '.join(w for w, s, t in heard if a - 3 <= (s + t) * 50 <= b + 3), x[a * h:b * h]))
    return out
def main():
    import random
    L = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True); L = [l for l in L if re.search(o.get('only', '.'), l['id'])]; first = int(o.get('first', 0)); L = L[:first] if first else L; L = [l for l in L if bool(WILD.match(l['id'])) == ('wild' in o)]; L = [l for i, l in enumerate(L) if i % n == w]
    tts = ChatterboxTTS.from_pretrained('cpu')
    # twice as fast on a processor: whole numbers in the language model, three seconds of the sample voice instead of six
    tts.t3.tfmr = torch.ao.quantization.quantize_dynamic(tts.t3.tfmr, {torch.nn.Linear}, dtype=torch.qint8); G = tts.conds.gen; G['prompt_token'] = G['prompt_token'][:, :75]; G['prompt_token_len'] = torch.tensor([75]); G['prompt_feat'] = G['prompt_feat'][:, :150]
    ear = WhisperModel('small.en', device='cpu', compute_type='int8', cpu_threads=int(o.get('threads', 1))); best = {}; rnd = random.Random(w)
    for l in L:
        f = f"{out}/{l['id']}.json"
        if os.path.exists(f): j = json.load(open(f)); best[l['id']] = j['score'] if j['ok'] > .99 else j['score'] - 5
    if 'wild' in o:
        for l in L:
            top = -9
            for k in range(T):
                torch.manual_seed(100 * k + zlib.crc32(l['id'].encode()) % 97); e = 1.3 + .25 * (k % 4) + (.3 if l['mood'] == 3 else 0); x = trim(tts.generate(l['text'], exaggeration=e, cfg_weight=.3, temperature=.9)[0].numpy().astype(float), tts.sr); d = len(x) / tts.sr
                if not .6 < d < 3.6: continue
                seg, _ = ear.transcribe(np.pad(resample_poly(x, 2, 3), 6400).astype('float32'), language='en', beam_size=2); got = norm(' '.join(q.text for q in seg)); want = set(norm(l['text']).split()); hit = len(want & set(got.split())) / len(want); f0, _ = pw.harvest(x, tts.sr, 70, 700); v = f0[f0 > 0]
                if not len(v): continue
                p, hi = float(np.median(v)), float(np.percentile(v, 90)); S = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / tts.sr); sharp = 10 * np.log10(S[(q > 1000) & (q < 5000)].sum() / S[(q > 80) & (q < 1000)].sum()); score = 2 * np.log2(p / 200) + 1.5 * np.log2(hi / 250) + .06 * sharp + 1.5 * min(hit, .7) - .2 * max(0, d - 2.4) - .7 * len([q for q in got.split() if q not in want and not re.match(r'^(a+h*|o+h*|h[aue]+h*|no|w[oa]+h*)$', q)])
                print(f"  {l['id']} e {e:.2f} {d:.2f}s {p:.0f}/{hi:.0f}Hz ostrost {sharp:.1f} score {score:.2f} | {got}", flush=True)
                if hit >= .5 and score > top: top = score; f = f"{out}/{l['id']}"; sf.write(f + '.wav', x, tts.sr, subtype='FLOAT'); json.dump(dict(id=l['id'], text=l['text'], mood=l['mood'], score=round(score, 2), ok=1., sec=round(d, 3), pitch=round(p), heard=got), open(f + '.json', 'w'))
        return
    for r in range(T):
        left = [l for l in L if best.get(l['id'], -9) < 2.2 - .15 * r]; print(f'round {r}: {len(left)} left', flush=True)
        if r: rnd.shuffle(left)
        for mood in (0, 1, 2):
            q, group = [l for l in left if l['mood'] == mood], []
            while q or group:
                if q and sum(len(norm(g['text']).split()) for g in group) < 9 and len(group) < 4: group.append(q.pop(0)); continue
                torch.manual_seed(zlib.crc32(group[0]['id'].encode()) % 9999 + 17 * r + 5); e, c, t = MOOD[mood]
                x = tts.generate('  '.join(g['text'] for g in group), exaggeration=e, cfg_weight=c, temperature=t)[0].numpy().astype(float); sr = tts.sr
                seg, _ = ear.transcribe(resample_poly(x, 2, 3).astype('float32'), language='en', beam_size=3, word_timestamps=True, hotwords=WORDS); words = [(q_.word, q_.start, q_.end) for s in seg for q_ in s.words]
                for l, got, y in cut(x, sr, words, group):
                    y = trim(y, sr); d = len(y) / sr; want = norm(l.get('hear', l['text']))
                    if d < .2: continue
                    once = lambda s: re.sub(r'\b(\w+)( \1\b)+', r'\1', s); ok = 1. if got == want or mood == 2 and once(got) == once(want) else difflib.SequenceMatcher(None, want.split(), got.split()).ratio() * .98; f0, _ = pw.harvest(y, sr, 70, 650); v = f0[f0 > 0]; p = float(np.median(v)) if len(v) else 100.
                    score = 3 * ok - .9 * max(0, d - (.28 + .27 * len(want.split()))) - 2.5 * abs(np.log2(p / PITCH[mood])); key = score if ok > .99 else score - 5
                    if key <= best.get(l['id'], -9): continue
                    best[l['id']] = key; f = f"{out}/{l['id']}"; sf.write(f + '.wav', y, sr, subtype='FLOAT'); json.dump(dict(id=l['id'], text=l['text'], mood=mood, score=round(score, 2), ok=round(ok, 2), sec=round(d, 3), pitch=round(p), heard=got), open(f + '.json', 'w'))
                    print(f"{l['id']:12s} {'ok ' if ok > .99 else 'BAD'} {score:5.2f} {d:4.2f}s {p:4.0f}Hz | {l['text']} | {got}", flush=True)
                group = []
main()
