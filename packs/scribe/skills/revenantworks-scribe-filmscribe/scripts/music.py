"""An original score, made in code, mixed with the narration.

Run it in the episode folder after mkvo.py and render.py info. Reads durs.json, timeline.json and voice/; writes
voice/soundtrack.wav, voice/music_only.wav and voice/voice_only.wav (48 kHz). Example: python music.py
"""
import json, os, sys
if {'-h', '--help'} & set(sys.argv[1:]):
    print(__doc__); sys.exit(0)
for f in ('durs.json', 'timeline.json', 'voice/voice.json'):
    if not os.path.exists(f):
        sys.exit(f'music: {f} is missing here. Run python tts.py, python mkvo.py, node build.js and python render.py info first.')
try:
    import numpy as np, soundfile as sf
    from scipy.signal import fftconvolve, butter, sosfilt, resample_poly
except ImportError as e:
    sys.exit(f'music: {e}. Run pip install scipy==1.18.1 soundfile==0.14.0')

SR = 24000
D = json.load(open('./durs.json', encoding='utf-8'))
starts, durs = D['t0'], D['dur']
TOTAL = D['total']
N = int(TOTAL * SR) + SR
rng = np.random.default_rng(3)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
# D minor world: chords as MIDI notes (bass, then voicing)
PROG_CALM = [[38, 50, 57, 62, 65], [34, 46, 58, 62, 65], [41, 53, 57, 60, 65], [36, 48, 55, 60, 64],
             [38, 50, 57, 62, 65], [43, 55, 58, 62, 67], [34, 46, 58, 62, 65], [33, 45, 57, 61, 64]]
PROG_DARK = [[38, 50, 57, 62, 65], [39, 51, 58, 63, 67], [38, 50, 57, 62, 65], [33, 45, 57, 61, 64]]
# Refill both tables for each film, by scene id: dark chords, and [from, to] fractions of a battle pulse.
SCENE_MOOD = {'desoto': 'dark', 'caroline': 'dark', 'roanoke': 'dark', 'narvaez': 'dark'}
BATTLE = {'desoto': (0.35, 0.6), 'caroline': (0.24, 0.75)}
ids = D['ids']

def tone(f, n, harm=8, det=(-0.004, 0.004)):
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for d in det:
        ph = rng.random() * 6.283
        for h in range(1, harm + 1):
            if f * h > 5000: break
            out += (np.sin(6.2832 * f * (1 + d) * h * t + ph * h) / h).astype(np.float32)
    return out / (len(det) * 1.6)

pad = np.zeros(N, np.float32); bass = np.zeros(N, np.float32)
CH = 7.5  # seconds per chord
t = 0.0; ci = 0
while t < TOTAL + 2:
    si = max(i for i in range(len(starts)) if starts[i] <= min(t, TOTAL - 0.01))
    prog = PROG_DARK if SCENE_MOOD.get(ids[si]) == 'dark' else PROG_CALM
    ch = prog[ci % len(prog)]
    a, n = int(t * SR), int((CH + 3.0) * SR)
    n = min(n, N - a)
    if n <= 0: break
    env = np.minimum(1, np.arange(n) / (2.2 * SR)) * np.minimum(1, (n - np.arange(n)) / (3.0 * SR))
    seg = sum(tone(hz(m), n) * (0.55 if m > 60 else 0.8) for m in ch[1:])
    pad[a:a + n] += (seg * env).astype(np.float32)
    bass[a:a + n] += (tone(hz(ch[0]), n, harm=5, det=(0.0,)) * env * 1.1).astype(np.float32)
    t += CH; ci += 1

# string ostinato and timpani rolls in battle stretches
ost = np.zeros(N, np.float32)
for sid, (fa, fb) in BATTLE.items():
    if sid not in ids: continue
    si = ids.index(sid); a0 = starts[si] + fa * durs[si]; b0 = starts[si] + fb * durs[si]
    beat = 60 / 132 / 2; k = 0; tt = a0
    while tt < b0:
        n = int(beat * 0.9 * SR); a = int(tt * SR)
        note = [38, 38, 41, 38, 39, 38, 36, 38][k % 8]
        e = np.exp(-np.arange(n) / (0.09 * SR)) * np.minimum(1, np.arange(n) / 80)
        ost[a:a + n] += (tone(hz(note), n, harm=10, det=(0.0, 0.006)) * e * 0.9).astype(np.float32)
        tt += beat; k += 1

timp = np.zeros(N, np.float32)
def hit(at, amp=1.0):
    n = int(2.8 * SR); a = int(at * SR)
    if a + n > N: n = N - a
    tt = np.arange(n) / SR
    f = 73.4 * (1 + 0.25 * np.exp(-tt * 18))
    s = np.sin(6.2832 * np.cumsum(f) / SR) * np.exp(-tt * 1.6) + 0.35 * np.sin(6.2832 * 110 * tt) * np.exp(-tt * 3)
    s += rng.normal(0, 1, n) * np.exp(-tt * 40) * 0.3
    timp[a:a + n] += (s * amp).astype(np.float32)
for i, st in enumerate(starts):
    hit(st + 0.05, 1.0 if i else 1.3)
hit(TOTAL - 9.5, 1.2)
for sid, (fa, fb) in BATTLE.items():
    if sid not in ids: continue
    si = ids.index(sid)
    for x in np.arange(starts[si] + fa * durs[si], starts[si] + fb * durs[si], 60 / 132 * 4): hit(x, 0.7)

sos = butter(2, 2600, 'low', fs=SR, output='sos')
pad = sosfilt(sos, pad).astype(np.float32)
mus = pad * 0.30 + bass * 0.34 + ost * 0.22 + timp * 0.55

# swell per scene: rises into each scene, breathes under the middle
sw = np.full(N, 0.8, np.float32)
for i, st in enumerate(starts):
    a = int(st * SR); n = int(min(6, durs[i]) * SR)
    sw[a:a + n] = np.maximum(sw[a:a + n], 1.0 - 0.2 * np.arange(n) / n)
mus *= sw

# ---- sound effects from the film's own cues (timeline.json events) ----
from scipy.signal import butter as _b, sosfilt as _sf
EV = json.load(open('./timeline.json', encoding='utf-8')).get('events', [])
fx = np.zeros(N, np.float32)
def band(x, lo, hi): return _sf(_b(2, [lo, hi], 'band', fs=SR, output='sos'), x).astype(np.float32)
def low(x, hi): return _sf(_b(2, hi, 'low', fs=SR, output='sos'), x).astype(np.float32)
def put(at, sig, g):
    a = int(at * SR); n = min(len(sig), N - a)
    if n > 0: fx[a:a + n] += sig[:n] * g
for e in EV:
    t0, t1 = e['t0'], max(e['t1'], e['t0'] + 1.5)
    n = int((t1 - t0 + 2.0) * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, (n / SR - tt) / 1.5)
    if e['type'] == 'sea':      # surf and hull wash, slow swell
        w = low(rng.normal(0, 1, n).astype(np.float32), 700) * (0.55 + 0.45 * np.sin(6.283 * 0.14 * tt) ** 2)
        put(t0, w * env, 0.16)
    elif e['type'] == 'storm':  # wind with a sweeping band
        w = rng.normal(0, 1, n).astype(np.float32)
        sw = band(w, 300, 1400) * (0.6 + 0.4 * np.sin(6.283 * 0.3 * tt)) + low(w, 250) * 0.8
        put(t0, sw * env, 0.22)
    elif e['type'] == 'fire':   # crackle
        cr = np.zeros(n, np.float32); idx = rng.integers(0, n, int(n / SR * 40)); cr[idx] = rng.normal(0, 1, len(idx))
        put(t0, (band(cr, 1500, 6000) * 3 + low(rng.normal(0, 1, n).astype(np.float32), 400) * 0.3) * env, 0.2)
    elif e['type'] in ('clash', 'battle'):  # steel on steel, shot reports, a low drum
        m = int(3.0 * SR); tt3 = np.arange(m) / SR; sig = np.zeros(m, np.float32)
        for k in range(14 if e['type'] == 'clash' else 6):
            at = int(rng.uniform(0, 2.4) * SR); L = int(0.25 * SR); u = np.arange(L) / SR
            f0 = rng.uniform(1800, 3200)
            hitk = (np.sin(6.283 * f0 * u) + 0.6 * np.sin(6.283 * f0 * 1.51 * u)) * np.exp(-u * 22)
            sig[at:at + L] += hitk[:m - at].astype(np.float32) * rng.uniform(.3, .7)
        for k in range(3 if e['type'] == 'clash' else 1):
            at = int(rng.uniform(0, 2.2) * SR); L = int(0.6 * SR); u = np.arange(L) / SR
            boom = low(rng.normal(0, 1, L).astype(np.float32), 900) * np.exp(-u * 9) + np.sin(6.283 * 60 * u) * np.exp(-u * 6) * 0.8
            sig[at:at + L] += boom[:m - at].astype(np.float32)
        put(t0, sig, 0.28)
fx = np.clip(fx, -1, 1)
mus = mus + fx * 1.0

# reverb (exponential noise tail), stereo decorrelated
def ir(seed):
    r = np.random.default_rng(seed); n = int(3.2 * SR)
    return (r.normal(0, 1, n) * np.exp(-np.arange(n) / (0.75 * SR))).astype(np.float32) * 0.02
L = mus * 0.7 + fftconvolve(mus, ir(1))[:N].astype(np.float32)
R = mus * 0.7 + fftconvolve(mus, ir(2))[:N].astype(np.float32)
music = np.stack([L, R], 1)
music /= np.max(np.abs(music)) + 1e-9

# narration track
V = json.load(open('./voice/voice.json', encoding='utf-8'))
voice = np.zeros(N, np.float32)
for i, v in enumerate(V):
    a, sr = sf.read(f'./voice/s{i+1:02d}.wav', dtype='float32')
    o = int((starts[i] + 1.0) * SR)
    voice[o:o + len(a)] += a[:N - o]
voice /= np.max(np.abs(voice)) + 1e-9

# duck music under the voice
env = np.abs(voice)
win = int(0.25 * SR); env = np.convolve(env, np.ones(win) / win, 'same')
env = np.minimum(1, env / (np.percentile(env[env > 1e-4], 60) + 1e-9))
att = int(0.4 * SR); env = np.convolve(env, np.ones(att) / att, 'same')
gain = 0.22 * (1 - 0.7 * np.clip(env, 0, 1))
fade = np.ones(N, np.float32); fo = int(2.5 * SR); fade[-fo:] = np.linspace(1, 0, fo); fade[:int(0.6 * SR)] = np.linspace(0, 1, int(0.6 * SR))
mix = music * (gain * fade)[:, None] + voice[:, None] * 0.9
mix /= np.max(np.abs(mix)) / 0.95
up = resample_poly(mix, 2, 1, axis=0).astype(np.float32)
sf.write('./voice/soundtrack.wav', up, SR * 2)
sf.write('./voice/music_only.wav', resample_poly(music * fade[:, None] * 0.6, 2, 1, axis=0).astype(np.float32), SR * 2)
sf.write('./voice/voice_only.wav', resample_poly(voice, 2, 1).astype(np.float32), SR * 2)
print('ok', round(len(up) / SR / 2, 1), 's')
