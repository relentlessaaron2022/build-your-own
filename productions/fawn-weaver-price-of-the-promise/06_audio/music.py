"""Original score bed, synthesized from scratch (no samples, no licensing). Follows the chapter structure in sentences.json.
  python3 music.py  -> 06_audio/music_bed.wav (48 kHz stereo, reverb applied with ffmpeg afir)"""
import json, os, subprocess
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; rng = np.random.default_rng(11)
J = json.load(open(os.path.join(HERE, 'sentences.json'))); TOTAL = J['total'] + 6.5
N = int(TOTAL * SR); t = np.arange(N) / SR
cards = [x['start'] for x in J['sentences'] if x.get('card')]
bounds = [0.0] + cards + [TOTAL]          # 9 sections: cold open + 8 chapters

def hz(m): return 440 * 2 ** ((m - 69) / 12)
# one chord per section (MIDI notes), D minor world, darker in the middle, a lift at the end
CHORDS = [[38, 50, 57, 62, 65], [34, 46, 53, 58, 62], [36, 48, 55, 60, 64], [38, 50, 57, 60, 65],
          [31, 43, 50, 55, 58], [33, 45, 52, 57, 60], [34, 46, 53, 58, 65], [36, 48, 55, 60, 67], [38, 50, 57, 62, 69]]
PULSE = {3, 4, 5}                          # numbers, lender, twenty million: a slow heartbeat underneath

def env(n, a, r):
    e = np.ones(n); ai, ri = int(a * SR), int(r * SR)
    e[:ai] = np.linspace(0, 1, ai) ** 2; e[-ri:] = np.minimum(e[-ri:], np.linspace(1, 0, ri) ** 2); return e

def onepole(x, fc):
    """cheap low-pass: box filter whose width matches the cutoff (vectorised)"""
    k = max(1, int(SR / (2 * fc))); c = np.cumsum(np.concatenate([np.zeros(k), x]))
    return (c[k:] - c[:-k]) / k

L = np.zeros(N); R = np.zeros(N)
for si in range(len(bounds) - 1):
    s0, s1 = bounds[si], bounds[si + 1]; a0 = max(0, int((s0 - 1.5) * SR)); a1 = min(N, int((s1 + 2.0) * SR)); n = a1 - a0; tt = t[a0:a1]
    e = env(n, 3.0, 3.5)
    for k, m in enumerate(CHORDS[si]):
        f = hz(m); amp = (.16 if k == 0 else .085) * (1.0 if m < 60 else .7)
        lfo = 1 + .25 * np.sin(2 * np.pi * (.04 + .013 * k) * tt + k)
        for det, pan in ((-.0025, .25), (.0025, .75)):
            w = np.sin(2 * np.pi * f * (1 + det) * tt + rng.uniform(0, 6)) + .25 * np.sin(2 * np.pi * 2 * f * (1 + det) * tt)
            L[a0:a1] += w * amp * lfo * e * (1 - pan); R[a0:a1] += w * amp * lfo * e * pan
    if si in PULSE:                        # soft low thump at 56 bpm
        beat = 60 / 56
        for bt in np.arange(s0 + 1.0, s1 - .5, beat):
            i = int(bt * SR); m = min(int(.5 * SR), N - i); tl = np.arange(m) / SR
            th = np.sin(2 * np.pi * (52 - 14 * tl) * tl) * np.exp(-tl * 9) * .32
            L[i:i + m] += th; R[i:i + m] += th

air = rng.normal(0, 1, N); air = onepole(air, 900) - onepole(air, 200)       # band-limited air, very low
L += air * .05; R += np.roll(air, 1200) * .05

for c in cards:                             # chapter-card hit with a short swell before it
    i = int(c * SR); m = min(int(3.5 * SR), N - i); tl = np.arange(m) / SR
    boom = np.sin(2 * np.pi * (58 - 22 * tl / 3.5) * tl) * np.exp(-tl * 1.4) * .55
    L[i:i + m] += boom; R[i:i + m] += boom
    sw = int(1.4 * SR); j = max(0, i - sw); nz = rng.normal(0, 1, i - j) * np.linspace(0, 1, i - j) ** 3 * .12
    nz = onepole(nz, 2500); L[j:i] += nz; R[j:i] += nz[::-1] if len(nz) else nz

fade_in = env(N, 2.5, 6.0); L *= fade_in; R *= fade_in
mix = np.stack([L, R], 1); mix /= np.abs(mix).max() * 1.12
dry = os.path.join(HERE, 'music_dry.wav'); sf.write(dry, mix.astype(np.float32), SR)
ir_n = int(3.2 * SR); ti = np.arange(ir_n) / SR
ir = np.stack([rng.normal(0, 1, ir_n) * np.exp(-ti * 2.2), rng.normal(0, 1, ir_n) * np.exp(-ti * 2.2)], 1); ir[0] = 1.0
irp = os.path.join(HERE, 'music_ir.wav'); sf.write(irp, (ir / np.abs(ir).max()).astype(np.float32), SR)
out = os.path.join(HERE, 'music_bed.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', dry, '-i', irp, '-filter_complex',
                '[0][1]afir=dry=6:wet=4:length=1,highpass=f=35,lowpass=f=6000,alimiter=limit=0.9', '-ar', str(SR), out], check=True)
os.remove(dry); os.remove(irp); print(out, f'{TOTAL:.1f}s')
