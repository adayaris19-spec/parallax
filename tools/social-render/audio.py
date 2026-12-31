# Original sound for the social Reels: a soft pad and simple effects, synthesised here
# (no samples, nothing licensed), plus optional real NASA audio layered in.
# Usage: python3 audio.py <cues.json> <out.wav>
# cues.json: {"dur": s, "key": midi root, "chords": [[t, [semitones]], ...],
#             "fx": [[t, "whoosh"|"hit"|"tick"|"rise"|"cut"|"chime"], ...],
#             "silence": [[from, to]], "clips": [[path, at, from, len, gain]]}
import json, sys, wave, subprocess
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def midi(m): return 440.0 * 2 ** ((m - 69) / 12)

def pad(cfg, N, rng):
    out = np.zeros(N)
    chords = cfg['chords'] + [[cfg['dur'], None]]
    for (t0, notes), (t1, _) in zip(chords, chords[1:]):
        a, b = int(t0 * SR), min(N, int(t1 * SR) + int(1.2 * SR))
        n = b - a; t = np.arange(n) / SR
        e = np.minimum(1, t / 1.0) * np.minimum(1, np.maximum(0, (n / SR - t) / 1.2))
        for s in notes:
            f = midi(cfg['key'] + s)
            for det in (-0.06, 0.0, 0.06):
                ff = f * 2 ** (det / 12)
                out[a:b] += e * (np.sin(2 * np.pi * ff * t + rng.uniform(0, 6.3)) + 0.25 * np.sin(4 * np.pi * ff * t + rng.uniform(0, 6.3))) / 3
    out = lp(out, 1400)
    # slow breathing tremolo
    tt = np.arange(N) / SR
    return out * (0.85 + 0.15 * np.sin(2 * np.pi * 0.18 * tt)) * 0.06

def fx(kind, rng):
    if kind == 'whoosh':
        n = int(0.9 * SR); t = np.arange(n) / SR
        x = hp(lp(rng.standard_normal(n), 2500), 300) * np.sin(np.pi * t / 0.9) ** 2
        return x * 0.10
    if kind == 'rise':
        n = int(2.4 * SR); t = np.arange(n) / SR
        sweep = np.sin(2 * np.pi * (110 * t + 140 * t ** 2))  # rising tone, 110 Hz to about 780 Hz
        x = (0.6 * hp(lp(rng.standard_normal(n), 2200), 400) + 0.4 * sweep) * (t / 2.4) ** 2
        return x * 0.12
    if kind == 'hit':
        n = int(1.6 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 52 * t) * np.exp(-t * 3.2) + 0.3 * lp(rng.standard_normal(n), 900) * np.exp(-t * 9)) * 0.42
    if kind == 'tick':
        n = int(0.05 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120) * 0.12
    if kind == 'chime':
        n = int(2.5 * SR); t = np.arange(n) / SR
        f = midi(84)
        return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 2)) * np.exp(-t * 1.6) * 0.07
    if kind == 'cut':
        n = int(0.12 * SR); t = np.arange(n) / SR
        return lp(rng.standard_normal(n), 3000) * np.exp(-t * 60) * 0.25
    raise ValueError(kind)

def load_clip(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    x = hp(x, 60)
    return x / (np.max(np.abs(x)) + 1e-9)

def main():
    cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
    N = int(cfg['dur'] * SR); rng = np.random.default_rng(cfg.get('seed', 7))
    music = pad(cfg, N, rng)
    other = np.zeros(N)
    for t, kind in cfg.get('fx', []):
        v = fx(kind, rng); a = int(t * SR); v = v[:max(0, N - a)]
        other[a:a + len(v)] += v
    duck = np.ones(N)
    for path, at, frm, ln, gain in cfg.get('clips', []):
        x = load_clip(path)[int(frm * SR):int((frm + ln) * SR)]
        n = len(x); e = np.minimum(1, np.arange(n) / (0.4 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.6 * SR))
        a = int(at * SR); x = (x * e * gain)[:max(0, N - a)]
        other[a:a + len(x)] += x
        duck[a:a + len(x)] = np.minimum(duck[a:a + len(x)], 0.4)
    duck = lp(duck, 3)  # smooth the ducking
    mix = music * duck + other
    L = mix.copy(); R = mix.copy()
    for f0, f1 in cfg.get('silence', []):
        a, b = int(f0 * SR), int(f1 * SR)
        g = np.ones(N); g[a:b] = 0.0
        ramp = int(0.03 * SR); g[a:a + ramp] = np.linspace(1, 0, ramp)
        L *= g; R *= g
    fade = int(0.8 * SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-9); g = min(1.0, 0.89 / peak)
    data = (np.stack([L, R], 1) * g * 32767).astype(np.int16)
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())

if __name__ == '__main__':
    main()
