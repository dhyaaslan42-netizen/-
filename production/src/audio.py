import numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
TEND = 69.5
N = int(TEND * SR)
rng = np.random.default_rng(3)
t_all = np.arange(N) / SR

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)

# simple stereo reverb IR
def make_ir(sec=2.8, decay=3.2):
    n = int(sec * SR); tt = np.arange(n) / SR
    irL = rng.normal(0, 1, n) * np.exp(-tt * decay); irR = rng.normal(0, 1, n) * np.exp(-tt * decay)
    irL = lp(irL, 6000); irR = lp(irR, 6000)
    return irL / np.abs(irL).sum() * 40, irR / np.abs(irR).sum() * 40
IRL, IRR = make_ir()

def place(buf, sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i)
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    buf[0, i:i + n] += sig[:n] * gain * l * 1.414
    buf[1, i:i + n] += sig[:n] * gain * r * 1.414

def env_ad(n, a, d):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-np.maximum(0, tt - a) / d)

# ---------------------------------------------------------------- SFX
def impact(big=1.0):
    n = int(3.0 * SR); tt = np.arange(n) / SR
    f = 32 + 48 * np.exp(-tt * 9)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.6)
    sub = np.sin(2 * np.pi * 38 * tt) * np.exp(-tt * 2.2) * 0.6
    thump = lp(rng.normal(0, 1, n), 900) * np.exp(-tt * 22) * 0.9
    crack = hp(rng.normal(0, 1, n), 2500) * np.exp(-tt * 40) * 0.25
    s = (boom + sub + thump + crack) * big
    return np.tanh(s * 1.4) * 0.8

def whoosh(dur=0.9, up=True):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    out = np.zeros(n)
    # sweeping band via short blocks
    blk = 1024
    for i in range(0, n, blk):
        k = i / n
        fc = 300 + (4000 if up else 2500) * (k if up else 1 - k) ** 1.5
        seg = x[max(0, i - 2048):i + blk]
        y = bp(seg, fc * 0.6, min(fc * 1.6, 20000))[-(min(blk, n - i)):]
        out[i:i + len(y)] = y
    e = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2
    return out * e * 1.6

def blip(f=1800, dur=0.07):
    n = int(dur * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt * (1 + 0.3 * tt / dur)) * env_ad(n, 0.002, dur / 4) * 0.5

def tick():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    return (hp(rng.normal(0, 1, n), 3000) * np.exp(-tt * 120) * 0.6 +
            np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 60) * 0.4)

def riser(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    k = tt / dur
    f = 120 * 2 ** (k * 3)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35
    nz = hp(rng.normal(0, 1, n), 1500) * 0.5
    return (tone + nz) * k ** 2.2

def glitch(dur):
    n = int(dur * SR); out = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.uniform(0.01, 0.08) * SR)
        if rng.random() < 0.55:
            seg = np.sign(np.sin(2 * np.pi * rng.uniform(200, 2400) * np.arange(L) / SR)) * 0.25
            seg += rng.normal(0, 0.2, L) * (rng.random() < 0.4)
            out[i:i + L] = seg[:max(0, min(L, n - i))]
        i += L + int(rng.uniform(0.01, 0.12) * SR)
    return bp(out, 150, 9000) * 0.8

# ---------------------------------------------------------------- music (synth pads)
def nf(name):
    names = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
    return 440 * 2 ** ((names[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)

def pad(notes, dur, att=1.5, rel=1.5, bright=900):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = np.zeros(n)
    for no in notes:
        f = nf(no)
        for d in (-0.12, 0.0, 0.11):
            ph = rng.random()
            ff = f * 2 ** (d / 12)
            saw = 2 * ((ff * tt + ph) % 1) - 1
            s += saw
    s = lp(s, bright, 2) / (len(notes) * 3)
    e = np.minimum(1, tt / att) * np.minimum(1, (dur - tt) / rel).clip(0, 1)
    return s * e

def pulse(note, dur, bpm=120, bright=500):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = nf(note)
    saw = 2 * ((f * tt) % 1) - 1
    step = 60 / bpm / 2
    g = np.exp(-((tt % step)) * 14)
    s = lp(saw * g, bright)
    e = np.minimum(1, tt / 0.8) * np.minimum(1, (dur - tt) / 0.8).clip(0, 1)
    return s * e

def sub_drone(f, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    e = np.minimum(1, tt / 2) * np.minimum(1, (dur - tt) / 2).clip(0, 1)
    return np.sin(2 * np.pi * f * tt) * e * (0.8 + 0.2 * np.sin(2 * np.pi * 0.2 * tt))

def build():
    sfx = np.zeros((2, N)); mus = np.zeros((2, N))
    # music
    sect = [  # (start, dur, notes, bright, gain)
        (0.0, 8.9, ['A2', 'E3', 'C4', 'E4'], 700, 1.0),
        (8.4, 7.2, ['F2', 'C3', 'A3', 'E4'], 900, 1.0),
        (15.3, 6.7, ['D2', 'A2', 'F3', 'C4'], 1000, 1.0),
        (21.6, 12.0, ['A1', 'E2', 'Bb2', 'E3'], 650, 1.1),
        (33.2, 11.4, ['F1', 'C2', 'Ab2', 'B2'], 750, 1.1),
        (46.9, 5.2, ['F2', 'C3', 'A3', 'C4', 'G4'], 1300, 1.0),
        (51.6, 5.4, ['C2', 'G2', 'E3', 'G3', 'D4'], 1300, 1.0),
        (56.6, 4.5, ['A1', 'E2', 'C3', 'E3', 'B3'], 900, 0.9),
        (60.6, 4.6, ['F1', 'C2', 'A2', 'E3', 'G3'], 900, 0.9),
        (64.8, 4.7, ['C2', 'G2', 'D3', 'G3', 'A3'], 800, 0.85),
    ]
    for st, du, nts, br, g in sect:
        p = pad(nts, du + 1.0, 1.2, 1.4, br) * g
        place(mus, p, st, 0.5, -0.25); place(mus, np.roll(p, 900), st, 0.5, 0.25)
    place(mus, sub_drone(55, 9), 0, 0.25)
    place(mus, pulse('A1', 12.4, 120), 21.8, 0.35, -0.2)
    place(mus, pulse('E2', 12.4, 120, 800), 21.8, 0.12, 0.3)
    place(mus, pulse('F1', 10.9, 132), 33.6, 0.38, -0.2)
    place(mus, pulse('C3', 10.9, 132, 1200), 33.6, 0.10, 0.3)
    # cut everything at the twist
    gate = np.ones(N)
    a, b = int(44.52 * SR), int(46.9 * SR)
    gate[a:b] = 0.0
    fade = int(0.8 * SR); gate[b:b + fade] = np.linspace(0, 1, fade)
    pre = int(0.05 * SR); gate[a - pre:a] = np.linspace(1, 0, pre)
    mus *= gate
    # tail fade
    mus[:, int(68.4 * SR):] *= np.linspace(1, 0, N - int(68.4 * SR))

    # SFX
    for ti, big in [(7.5, 1.0), (11.9, 0.7), (14.62, 1.1), (18.9, 0.7), (26.72, 1.0), (32.82, 0.6), (37.0, 1.1),
                    (47.02, 0.9), (54.2, 0.6), (56.18, 0.6), (65.44, 0.7), (66.5, 1.0)]:
        place(sfx, impact(big), ti - 0.02, 0.9)
    for tc in [4.3, 5.6, 7.35, 12.95, 15.3, 18.6, 24.6, 28.6, 30.9, 33.9, 36.3, 40.4, 42.75, 46.95, 49.9, 52.6, 60.4, 63.9]:
        w = whoosh(0.9, True); place(sfx, w, tc - 0.65, 0.5, -0.5); place(sfx, w[::-1] * 0.6, tc - 0.1, 0.3, 0.5)
    # hook: digital chirps
    for k in range(18):
        place(sfx, blip(rng.uniform(1400, 3200), 0.05), rng.uniform(0.4, 4.2), 0.12, rng.uniform(-0.8, 0.8))
    # chat scene UI sounds
    for k in range(34):
        place(sfx, blip(rng.choice([1320, 1760, 2093]), 0.06), rng.uniform(8.8, 21.4), 0.10, rng.uniform(-0.7, 0.7))
    for tt in np.arange(16.2, 18.8, 0.09):
        place(sfx, tick(), tt, 0.06, 0.3)
    # hiring paused stamp
    place(sfx, tick(), 32.82, 0.4)
    # globe arcs: sparkles
    for k in range(14):
        place(sfx, blip(rng.uniform(2400, 4200), 0.12), rng.uniform(34.2, 40.2), 0.07, rng.uniform(-0.9, 0.9))
    # dissolve: granular hiss
    n = int(4.0 * SR)
    place(sfx, hp(rng.normal(0, 1, n), 4000) * np.sin(np.linspace(0, np.pi, n)) * 0.18, 40.5, 1.0)
    # riser into the twist, then silence, then glitch
    place(sfx, riser(1.6), 42.92, 0.5)
    place(sfx, glitch(2.2), 44.75, 0.35)
    place(sfx, impact(0.5)[: int(0.6 * SR)] * np.linspace(1, 0, int(0.6 * SR)), 44.52, 0.5)
    # warm swell for humans returning
    place(sfx, whoosh(1.6, False) * 0.5, 49.9, 0.4)
    # 700 -> 1 : reverse suction into the single AI worker
    place(sfx, whoosh(0.9, True) * 0.8, 6.45, 0.55)
    # conveyor: identical box passes through the scanner every 2.2/1.7 s, plus belt clatter
    for tt in np.arange(60.5, 63.9, 0.35):
        place(sfx, tick(), tt, 0.07, -0.4)
    for tt in np.arange(60.9, 63.9, 2.2 / 1.7):
        place(sfx, blip(1046, 0.12), tt, 0.16, 0.3); place(sfx, blip(1568, 0.08), tt + 0.09, 0.1, 0.3)
    # reverb send on sfx
    wetL = fftconvolve(sfx[0], IRL)[:N]; wetR = fftconvolve(sfx[1], IRR)[:N]
    sfx = sfx + np.stack([wetL, wetR]) * 0.35
    wmL = fftconvolve(mus[0], IRL)[:N]; wmR = fftconvolve(mus[1], IRR)[:N]
    mus = mus * 0.7 + np.stack([wmL, wmR]) * 0.5
    return mus, sfx

def wr(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x.T * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    import sys
    mus, sfx = build()
    mus /= np.abs(mus).max() + 1e-9; sfx /= np.abs(sfx).max() + 1e-9
    wr(sys.argv[1] + '/music.wav', mus * 0.9)
    wr(sys.argv[1] + '/sfx.wav', sfx * 0.9)
    print('ok')
