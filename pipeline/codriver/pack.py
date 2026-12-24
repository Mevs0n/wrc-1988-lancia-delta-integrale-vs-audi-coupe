"""Puts the best takes into the intercom of a rally car and into one file for the game: public/assets/audio/codriver.pack.

  python pack.py takes/ public/assets/audio/codriver.pack      needs ffmpeg with libopus

Narrow band, hard compression and a little distortion, as from a headset in a loud car; all clips equally loud, shouting a little louder. Clips whose words the speech recogniser did not understand are left out."""
import glob, json, os, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from lib.pack import write_pack
LOUD = {0: -18.5, 1: -18, 2: -16.5, 3: -14.5}; FX = 'highpass=f=260:p=2,lowpass=f=5200:p=2,equalizer=f=2300:t=q:w=1:g=5,acompressor=threshold=-26dB:ratio=5:attack=4:release=90:makeup=4'
def fx(x, sr, tempo=1.):
    a = f'atempo={tempo:.3f},' if tempo > 1.01 else ''
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', a + FX, '-f', 'f32le', '-ar', '48000', '-'], input=x.astype('<f4').tobytes(), capture_output=True, check=True); return np.frombuffer(r.stdout, '<f4').astype(float)
# after a crash he is short (Michal, 2026-12-24: he swears for too long): only this part of the take, from … to in seconds, with a new text; '' = the take is left out (3.2 can be misheard as an insult)
SHORT = {'terror_3': (0, 1.47, 'Aaaaah!'), 'terror_3.2': (0, 0, ''), 'terror_3.3': (0, 1.22, 'Aaaah!'), 'terror_3.4': (0, 0, ''), 'terror_3.5': (0, 1.37, 'Aaaaah!'), 'crash_2': (0, .78, 'Oh no!'), 'crash_2.2': (.88, 1.569, 'Hold on!'), 'crash_2.3': (0, 1.21, 'No! Watch out!'),
         'shock_2': (1.7, 2.45, 'Are you okay?'), 'shock_2.2': (1, 1.705, 'Are we alive?'), 'shock_2.3': (1.18, 2.211, 'My hands are shaking.')}
def short(j, y):
    q = SHORT.get(j['id'])
    if q is None: return j, y
    q_id = j['id']; a, b, text = q; j = dict(j, text=text, ok=j['ok'] if text else 0); y = y[int(a * 48000):int(b * 48000)].copy(); n = min(len(y) // 2, 960); e = np.linspace(0, 1, n) if n else y[:0]
    if n: y[:n] *= e; k = min(len(y) // 2, 11000 if '_3' in q_id else n); y[-k:] *= np.linspace(1, 0, k) ** 1.5      # a scream dies away, else it sounds chopped
    return j, y
def original(clip, takes):
    """The take behind a clip of the pack: later takes move up when one is left out."""
    b, n = clip.rsplit('.', 1) if '.' in clip else (clip, '1'); left = [q for q in [b] + [f'{b}.{i}' for i in range(2, 40)] if os.path.exists(f'{takes}/{q}.json') and SHORT.get(q, (0, 0, 'x'))[2]]; return left[int(n) - 1]
def make(f):
    j = json.load(open(f)); x, sr = sf.read(f[:-5] + '.wav'); words = len(j['text'].split()); quick = .2 + .25 * words      # drawled takes are pulled together, up to a fifth
    y = fx(x / max(abs(x).max(), 1e-6) * .5, sr, 1. if j["mood"] == 3 else min(1.2, max(1., j['sec'] / quick))); e = np.sort(np.abs(y))[len(y) // 2:]; y *= 10 ** (LOUD[j['mood']] / 20) / np.sqrt((e ** 2).mean()); y = np.tanh(1.5 * y) / 1.5 * 1.15; return short(j, y)
def opus(y): return subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '-', '-c:a', 'libopus', '-b:a', '28k', '-application', 'voip', '-f', 'ogg', '-'], input=y.astype('<f4').tobytes(), capture_output=True, check=True).stdout
_w = None
def breaks(ys, sr=48000):
    """Where words end: the recogniser says about when, the quietest moment nearby says exactly. There, and only there, a crash may interrupt him. It always works on half a minute, so many clips go in at once, with a second of silence between them."""
    global _w
    from scipy.signal import resample_poly
    if _w is None: from faster_whisper import WhisperModel; _w = WhisperModel('small.en', device='cpu', compute_type='int8', cpu_threads=1)
    gap = np.zeros(sr); row = np.concatenate([q for y in ys for q in (y, gap)]); heard = [w for s in _w.transcribe(resample_poly(row, 1, 3).astype('float32'), language='en', word_timestamps=True, condition_on_previous_text=False)[0] for w in s.words]; at = 0; r = []
    for y in ys: r.append(ends_of(y, [(w.start - at, w.end - at) for w in heard if at - .3 < (w.start + w.end) / 2 < at + len(y) / sr + .3], sr)); at += len(y) / sr + 1
    return r
def ends_of(y, words, sr):
    k = sr // 100; e = np.sqrt(np.convolve(y ** 2, np.ones(2 * k) / (2 * k), 'same'))[::k // 2]; r = []; loud = np.percentile(e, 90)
    for a, b in zip(words, words[1:]):
        i = max(0, int((a[1] - .1) * 200)); j = int((max(b[0], a[1]) + .06) * 200); q = e[i:j]
        if len(q) and q.min() < .3 * loud and .15 < (i + q.argmin()) / 200 < len(y) / sr - .2: r.append(round((i + int(q.argmin())) / 200, 3))
    return sorted(set(r))
def work(f):
    j, y = make(f); return j, y, None if j['ok'] < .99 else np.frombuffer(opus(y), np.uint8)
if __name__ == '__main__':
    from multiprocessing import Pool
    seconds, blobs, ends, out, rows = {}, {}, {}, [], [[]]; pool = Pool(4)
    for j, y, q in pool.imap(work, sorted(glob.glob(sys.argv[1] + '/*.json')), 4):
        if q is None: out.append(j['id']); continue
        seconds[j['id']] = round(len(y) / 48000, 3); blobs[j['id']] = q
        if j['mood'] == 3: ends[j['id']] = []; continue
        if sum(len(z) / 48000 + 1 for _, z in rows[-1]) + len(y) / 48000 > 28: rows.append([])
        rows[-1].append((j['id'], y))
    for row, r in zip(rows, pool.imap(breaks, [[y for _, y in row] for row in rows])): ends.update(zip([i for i, _ in row], r))
    # a second take needs a first one
    for k in sorted(k for k in list(seconds) if '.' in k[2:]):
        b, n = k.rsplit('.', 1); m = 1
        while m < int(n) and (b if m == 1 else f'{b}.{m}') in seconds: m += 1
        if m < int(n): q = b if m == 1 else f'{b}.{m}'; seconds[q] = seconds.pop(k); blobs[q] = blobs.pop(k); ends[q] = ends.pop(k)
    print(len(seconds), 'clips,', round(sum(seconds.values())), 's,', round(write_pack(sys.argv[2], dict(seconds=seconds, breaks={k: v for k, v in ends.items() if v}), blobs) / 1e6, 2), 'MB; left out:', out)
