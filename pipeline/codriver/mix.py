"""Puts the co-driver into a drive written by test/codriver_mix.ts: python mix.py out codriver.pack result.mp3 (loudness as in src/audio/voice.ts and src/app/sound.ts)"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from lib.pack import read_pack
LOUD, DUCK, SCREAM = 1.42 * .8, .52, .34
base, pack, out = sys.argv[1:4]; x, sr = sf.read(base + '.wav'); meta, arr = read_pack(pack); said = json.load(open(base + '.json')); v = np.zeros(len(x)); g = np.ones(len(x)); end = 0
for i, q in enumerate(said):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-'], input=arr[q['clip']].tobytes(), capture_output=True, check=True).stdout, '<f4').copy(); a = int(q['start'] * sr); y = y[:max(0, int((q['end'] - q['start']) * sr))]
    if q['why'] != 'finished': n = min(len(y), int(.025 * sr)); y[-n:] *= np.linspace(1, 0, n)
    y = y[:max(0, len(v) - a)]; v[a:a + len(y)] += y; g[a:] = 1.; g[a:a + len(y)] = SCREAM if '_3' in q['clip'] else DUCK
k = np.exp(-1 / (.05 * sr)); s = np.empty_like(g); z = 1.
for i in range(0, len(g), 64): z += (g[i] - z) * (1 - np.exp(-64 / sr / (.05 if g[i] < z else .25))); s[i:i + 64] = z
m = x * s[:, None] + LOUD * v[:, None]; act = np.abs(v) > .02
r = lambda q: np.sqrt((q ** 2).mean()); each = [20 * np.log10(LOUD * r(v[int(q['start'] * sr):][:int(.5 * sr)]) / r((x * s[:, None])[int(q['start'] * sr):][:int(.5 * sr)])) for q in said if q['start'] > 5]; print('call by call, dB:', np.round(np.percentile(each, [5, 50, 95]), 1))
print('voice above the car:', round(20 * np.log10(np.sqrt((LOUD * v[act]) ** 2).mean() / np.sqrt(((x * s[:, None])[act] ** 2).mean())), 1), 'dB, peak', round(abs(m).max(), 2))
m = np.clip(m, -1, 1); sf.write(base + '_mix.wav', m, sr); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', base + '_mix.wav', '-b:a', '160k', out], check=True)
