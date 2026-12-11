"""Original score + sound design + mix with voice ducking. All sounds synthesised here (no third-party audio)."""
import json, numpy as np, scipy.io.wavfile as wf
from scipy.signal import butter, sosfilt, fftconvolve

ROOT = '/home/user/messi'
SR = 48000
TOTAL = 59.5
N = int(TOTAL * SR)
rng = np.random.default_rng(5)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def tt(d): return np.arange(int(d * SR)) / SR
def nf(n):
    names = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
    return 440 * 2 ** ((names[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)

def place(buf, sig, t0, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i < 0: sig = sig[-i:]; i = 0
    if i >= buf.shape[1]: return
    n = min(len(sig), buf.shape[1] - i)
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[0, i:i + n] += sig[:n] * g * l; buf[1, i:i + n] += sig[:n] * g * r

def ir(sec=3.2, decay=2.4, seed=1):
    r = np.random.default_rng(seed); t = tt(sec)
    out = []
    for c in range(2):
        x = r.normal(0, 1, len(t)) * np.exp(-t * decay)
        x = lp(x, 5500) ; x[:int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        out.append(x / np.sqrt((x ** 2).sum()) * 0.9)
    return out
IR = ir()
def reverb(st, wet=0.35):
    return st * (1 - wet * 0.4) + np.stack([fftconvolve(st[0], IR[0])[:st.shape[1]], fftconvolve(st[1], IR[1])[:st.shape[1]]]) * wet

# ------------------------------------------------------------------ instruments
def piano(note, dur=4.0, vel=0.8):
    f0 = nf(note) if isinstance(note, str) else note
    t = tt(dur); B = 0.00025; s = np.zeros(len(t))
    for k in range(1, 14):
        fk = f0 * k * np.sqrt(1 + B * k * k)
        if fk > 16000: break
        amp = (vel ** (0.6 + k * 0.12)) / k ** 1.1
        dec = 0.9 + k * 0.55 + f0 / 900
        for det in (-0.6, 0.6):
            s += amp * np.sin(2 * np.pi * (fk + det * k * 0.15) * t + rng.random() * 6) * (0.55 * np.exp(-t * dec) + 0.45 * np.exp(-t * dec * 0.12))
    ham = lp(rng.normal(0, 1, len(t)), 2500) * np.exp(-t * 90) * 0.15 * vel
    s = (s / 6 + ham) * np.minimum(1, t / 0.003)
    s[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))
    return s * 0.5

def strings(notes, dur, att=1.2, rel=1.2, bright=1800, vib=5.2):
    t = tt(dur); s = np.zeros(len(t))
    for n in notes:
        f = nf(n)
        for v in range(5):
            d = (v - 2) * 0.07
            ph = np.cumsum(2 * np.pi * f * 2 ** (d / 12) * (1 + 0.003 * np.sin(2 * np.pi * vib * t + v))) / SR
            s += (2 * ((ph / (2 * np.pi) + rng.random()) % 1) - 1)
    s = lp(lp(s, bright), bright * 1.3) / (len(notes) * 5)
    e = np.minimum(1, t / att) * np.clip((dur - t) / rel, 0, 1)
    return s * e

def drone(f, dur, att=2.0):
    t = tt(dur); e = np.minimum(1, t / att) * np.clip((dur - t) / 1.5, 0, 1)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.003 * t) + 0.2 * lp(rng.normal(0, 1, len(t)), f * 3)
    return s * e * (0.85 + 0.15 * np.sin(2 * np.pi * 0.15 * t))

def timpani(f=55, g=1.0):
    t = tt(3.0)
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 25))) / SR) * np.exp(-t * 1.8)
    s += lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t * 18) * 0.5
    return s * g

def tom(f=90):
    t = tt(0.8)
    return (np.sin(2 * np.pi * np.cumsum(f * (1 + 0.8 * np.exp(-t * 30))) / SR) * np.exp(-t * 7) + lp(rng.normal(0, 1, len(t)), 900) * np.exp(-t * 40) * 0.4)

# ------------------------------------------------------------------ SFX
def impact(big=1.0):
    t = tt(3.5)
    f = 30 + 55 * np.exp(-t * 8)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.3)
    thump = lp(rng.normal(0, 1, len(t)), 700) * np.exp(-t * 20) * 0.9
    crack = hp(rng.normal(0, 1, len(t)), 2000) * np.exp(-t * 35) * 0.25
    tail = lp(rng.normal(0, 1, len(t)), 200) * np.exp(-t * 1.5) * 0.3
    return np.tanh((boom + thump + crack + tail) * 1.5 * big) * 0.85

def impact_low():
    t = tt(3.0)
    return np.tanh((np.sin(2 * np.pi * np.cumsum(28 + 30 * np.exp(-t * 6)) / SR) * np.exp(-t * 1.4) + lp(rng.normal(0, 1, len(t)), 300) * np.exp(-t * 10) * 0.5) * 1.4) * 0.7

def whoosh(dur=0.7, rev=False):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n); out = np.zeros(n); blk = 512
    for i in range(0, n, blk):
        k = i / n; fc = 250 + 5000 * k ** 1.7
        seg = x[max(0, i - 2048):i + blk]
        y = bp(seg, fc * 0.5, min(fc * 1.8, 20000))[-min(blk, n - i):]
        out[i:i + len(y)] = y
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 * (t / dur) ** 0.8
    out = out * e
    return out[::-1] * 1.2 if rev else out * 1.2

def soft_text():
    t = tt(0.35); x = bp(rng.normal(0, 1, len(t)), 1500, 7000)
    return x * np.sin(np.pi * np.clip(t / 0.35, 0, 1)) ** 3 * 0.35

def shutter():
    t = tt(0.25); s = np.zeros(len(t))
    for d, g in ((0.0, 1.0), (0.055, 0.7)):
        i = int(d * SR); m = len(t) - i
        s[i:] += hp(rng.normal(0, 1, m), 1800) * np.exp(-np.arange(m) / SR * 160) * g
        s[i:] += np.sin(2 * np.pi * 1300 * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 220) * 0.3 * g
    return s * 0.5

def projector(dur=2.6):
    t = tt(dur); clicks = np.zeros(len(t))
    for k in np.arange(0, dur, 1 / 24):
        i = int(k * SR); clicks[i:i + 200] += np.exp(-np.arange(min(200, len(t) - i)) / 30) * rng.uniform(0.5, 1)
    s = bp(clicks, 800, 5000) * 0.5 + bp(rng.normal(0, 1, len(t)), 200, 900) * 0.05
    e = np.minimum(1, t / 0.3) * np.clip((dur - t) / 0.5, 0, 1)
    return s * e * 0.6

def heartbeat():
    t = tt(0.7)
    def thump(f, d): return np.sin(2 * np.pi * f * t) * np.exp(-t * d) * np.minimum(1, t / 0.004)
    a = thump(52, 16) + lp(rng.normal(0, 1, len(t)), 150) * np.exp(-t * 30) * 0.3
    b = np.zeros(len(t)); i = int(0.22 * SR); b[i:] = (thump(46, 20) * 0.7)[:len(t) - i]
    return lp(a + b, 180) * 1.4

def riser(dur):
    t = tt(dur); k = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(90 * 2 ** (k * 3.2)) / SR) * 0.3
    nz = bp(rng.normal(0, 1, len(t)), 800, 9000) * 0.4
    s = (tone + nz) * k ** 2.4
    s[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    return s

def typewriter(n=6):
    out = np.zeros(int(0.06 * SR * n + SR * 0.2))
    for k in range(n):
        i = int(k * SR * rng.uniform(0.045, 0.075)) + int(k * 0.0 * SR)
        L = int(0.03 * SR); s = hp(rng.normal(0, 1, L), 2500) * np.exp(-np.arange(L) / SR * 220)
        s += np.sin(2 * np.pi * 2200 * np.arange(L) / SR) * np.exp(-np.arange(L) / SR * 300) * 0.3
        out[i:i + L] += s * rng.uniform(0.5, 1)
    return out * 0.35

def tick():
    t = tt(0.1); return hp(rng.normal(0, 1, len(t)), 3000) * np.exp(-t * 150) * 0.4 + np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 90) * 0.15

def stamp():
    t = tt(0.6)
    return np.tanh((lp(rng.normal(0, 1, len(t)), 1200) * np.exp(-t * 35) * 1.5 + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 12)) * 1.3) * 0.6

def door_slam():
    t = tt(2.5)
    s = lp(rng.normal(0, 1, len(t)), 500) * np.exp(-t * 14) * 1.2 + np.sin(2 * np.pi * 48 * t) * np.exp(-t * 5)
    s += bp(rng.normal(0, 1, len(t)), 1000, 3000) * np.exp(-t * 60) * 0.4
    return np.tanh(s * 1.5) * 0.8

def door_creak(dur=0.7):
    t = tt(dur); f = 180 + 120 * np.sin(2 * np.pi * 1.3 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    g = (np.sin(2 * np.pi * 34 * t) > 0.2).astype(float)
    return bp(saw * g, 300, 2500) * np.sin(np.pi * t / dur) * 0.25

def phone():
    # old electromechanical bell, two short bursts, band-limited (heard "far away")
    t = tt(1.4); s = np.zeros(len(t))
    for a, b in ((0.0, 0.45), (0.6, 1.05)):
        m = (t >= a) & (t < b)
        s[m] = (np.sin(2 * np.pi * 1350 * t[m]) + 0.6 * np.sin(2 * np.pi * 1640 * t[m])) * (np.sin(2 * np.pi * 22 * t[m]) > 0)
    return bp(s, 600, 3500) * 0.25

def paper():
    t = tt(0.9); x = bp(rng.normal(0, 1, len(t)), 1500, 8000)
    g = np.abs(lp(rng.normal(0, 1, len(t)), 30)); g /= g.max()
    return x * g * np.sin(np.pi * t / 0.9) * 0.5

# ------------------------------------------------------------------ score
def score():
    M = np.zeros((2, N))
    # HOOK: low drone + high harmonic tension + sparse piano
    place(M, drone(nf('D1'), 8.4), 0.0, 0.32)
    place(M, strings(['A5', 'D6'], 8.0, att=2.5, bright=3500), 0.0, 0.06, 0.3)
    for t0, n in [(0.2, 'D4'), (1.9, 'A3'), (3.4, 'F4'), (5.0, 'E4'), (6.75, 'D3')]:
        place(M, piano(n, 3.5, 0.55), t0, 0.5, -0.2)
    # SUPERHOOK swell
    place(M, strings(['D3', 'A3', 'D4', 'F4'], 3.0, att=0.9, rel=0.4, bright=2600), 7.2, 0.35)
    place(M, strings(['Bb2', 'F3', 'D4', 'F4', 'Bb4'], 4.8, att=0.05, rel=2.5, bright=3200), 9.0, 0.42)
    place(M, timpani(nf('D2')), 9.0, 0.6)
    place(M, strings(['G2', 'D3', 'Bb3', 'D4'], 4.6, att=1.0, rel=2.0, bright=1500), 11.0, 0.3)
    # ROSARIO: emotional piano arpeggios i-VI-III-VII  (Dm Bb F C) ~ 72 bpm
    prog = [('D3', ['D4', 'F4', 'A4', 'D5']), ('Bb2', ['D4', 'F4', 'Bb4', 'D5']), ('F2', ['C4', 'F4', 'A4', 'C5']), ('C3', ['C4', 'E4', 'G4', 'C5'])]
    beat = 60 / 72
    t = 13.3; i = 0
    while t < 20.8:
        bass, ch = prog[i % 4]
        place(M, piano(bass, 4, 0.6), t, 0.5, -0.3)
        for j, n in enumerate([ch[0], ch[1], ch[2], ch[3], ch[2], ch[1]]):
            place(M, piano(n, 2.5, 0.45), t + j * beat / 3 * 2 / 1.0 * 0.5, 0.33, 0.25)
        t += beat * 2; i += 1
    place(M, strings(['D3', 'A3', 'F4'], 7.6, att=2.0, rel=1.5, bright=1400), 13.3, 0.18)
    # DIAGNOSIS + COST: tension ostinato (8ths) Dm - Gm - Bb - A
    t = 20.9; bars = [('D2', 'D3'), ('G2', 'D3'), ('Bb1', 'F3'), ('A1', 'E3')]; k = 0
    e8 = 60 / 84 / 2
    while t < 34.6:
        lo, hi = bars[(k // 8) % 4]
        place(M, piano(lo if k % 2 == 0 else hi, 0.9, 0.5), t, 0.28, -0.3)
        k += 1; t += e8
    for t0, ns in [(20.9, ['D3', 'F3', 'A3']), (24.3, ['G2', 'D3', 'Bb3']), (27.7, ['Bb2', 'F3', 'D4']), (31.1, ['A2', 'E3', 'C#4'])]:
        place(M, strings(ns, 3.8, att=0.8, rel=0.9, bright=1600), t0, 0.24)
    place(M, drone(nf('D1'), 14.0), 20.9, 0.22)
    place(M, timpani(nf('D2')), 28.8, 0.55)
    # REHOOK: everything drops; just a sub + distant high note
    place(M, drone(nf('D1'), 3.3, att=0.3), 35.4, 0.25)
    place(M, piano('D5', 3.2, 0.35), 35.75, 0.35, 0.3)
    # BUILD: doors closing, stronger ostinato + toms
    t = 38.5; k = 0; e8 = 60 / 92 / 2
    bars = [('D2', 'A2'), ('Bb1', 'F2'), ('G1', 'D2'), ('A1', 'E2')]
    while t < 49.8:
        lo, hi = bars[(k // 8) % 4]
        place(M, piano(lo if k % 2 == 0 else hi, 0.8, 0.6), t, 0.32, -0.25)
        if k % 4 == 0: place(M, tom(70), t, 0.32 + 0.25 * (t - 38.5) / 11)
        k += 1; t += e8
    for t0, ns in [(38.5, ['D3', 'A3', 'D4', 'F4']), (41.1, ['Bb2', 'F3', 'D4', 'F4']), (43.7, ['G2', 'D3', 'Bb3', 'G4']), (46.3, ['A2', 'E3', 'C#4', 'A4'])]:
        place(M, strings(ns, 2.9, att=0.4, rel=0.6, bright=2200), t0, 0.3)
    place(M, timpani(nf('A1')), 46.33, 0.6)
    # CLIFFHANGER: suspended, mysterious, building to the final hit
    place(M, strings(['D3', 'G3', 'A3', 'E4'], 6.9, att=0.6, rel=0.3, bright=1800), 49.8, 0.26)
    for t0, n in [(49.85, 'A5'), (50.7, 'E5'), (51.5, 'G5'), (52.3, 'F5'), (53.1, 'E5'), (53.9, 'D5')]:
        place(M, piano(n, 3.0, 0.45), t0, 0.3, 0.35)
    place(M, strings(['D2', 'A2', 'D3', 'F3', 'A3', 'D4'], 3.0, att=2.6, rel=0.05, bright=3000), 53.7, 0.3)
    # FINAL
    place(M, strings(['D2', 'A2', 'D3', 'F3', 'A3', 'D4', 'F4'], 3.1, att=0.02, rel=2.8, bright=2400), 56.62, 0.4)
    place(M, piano('D2', 3.0, 0.8), 56.62, 0.6); place(M, piano('D3', 3.0, 0.7), 56.62, 0.5)
    place(M, timpani(nf('D2')), 56.62, 0.8)
    M = reverb(M, 0.45)
    M[:, int((TOTAL - 0.6) * SR):] *= np.linspace(1, 0, N - int((TOTAL - 0.6) * SR))
    return M

def sfx():
    S = np.zeros((2, N))
    cues = json.load(open(f'{ROOT}/work/cues.json'))
    for t, kind, g in cues:
        if kind == 'shutter': place(S, shutter(), t - 0.02, 0.5 * g, 0.2)
        elif kind == 'impact_big': place(S, impact(1.0), t - 0.015, 0.75 * g)
        elif kind == 'impact': place(S, impact(0.7), t - 0.015, 0.6 * g)
        elif kind == 'impact_low': place(S, impact_low(), t - 0.015, 0.6 * g)
        elif kind == 'whoosh': place(S, whoosh(0.55), t - 0.45, 0.45 * g, -0.3)
        elif kind == 'whoosh_rev': place(S, whoosh(0.6, True), t - 0.05, 0.4 * g, 0.3)
        elif kind == 'text': place(S, soft_text(), t - 0.12, 0.5 * g, rng.uniform(-0.4, 0.4))
        elif kind == 'type': place(S, typewriter(7), t, 0.8 * g, 0.1)
        elif kind == 'tick': place(S, tick(), t, 0.6 * g, 0.4)
        elif kind == 'projector': place(S, projector(), t, 0.35 * g, -0.2)
        elif kind == 'stamp': place(S, stamp(), t - 0.01, 0.7 * g)
        elif kind == 'door_slam': place(S, door_slam(), t - 0.01, 0.9 * g)
        elif kind == 'door_creak': place(S, door_creak(), t, 0.7 * g)
        elif kind == 'phone': place(S, phone(), t, 0.6 * g, 0.35)
        elif kind == 'paper': place(S, paper(), t, 0.5 * g)
        elif kind.startswith('riser'):
            d = float(kind.split(':')[1]); place(S, riser(d), t, 0.45 * g)
        elif kind.startswith('heartbeat_seq'):
            _, a, b, per = kind.split(':'); a, b, per = float(a), float(b), float(per)
            k = a
            while k < b:
                place(S, heartbeat(), k, 0.85 * g); k += per
    return reverb(S, 0.25)

def env_follow(x, att=0.015, rel=0.35):
    e = np.abs(x); out = np.zeros_like(e)
    a1, r1 = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    v = 0.0
    # vectorised-ish one-pole follower in chunks for speed
    from scipy.signal import lfilter
    sm = lfilter([1 - r1], [1, -r1], e)
    return sm

if __name__ == '__main__':
    sr, vo = wf.read(f'{ROOT}/work/vo_proc.wav'); vo = vo.astype(np.float64) / 32768
    vo = vo * 10 ** (4.0 / 20)                    # gain up (processing chain left ~-20 LUFS)
    v = np.zeros(N); v[:min(N, len(vo))] = vo[:N]
    mus = score(); fx = sfx()
    # ducking: music -9 dB, sfx -3 dB while the voice speaks (look-ahead 60 ms, smooth release)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    lvl = uniform_filter1d(np.abs(v), int(0.03 * SR))
    lvl = np.roll(maximum_filter1d(lvl, int(0.25 * SR)), -int(0.06 * SR))
    speech = np.clip((20 * np.log10(lvl + 1e-6) + 45) / 10, 0, 1)
    speech = uniform_filter1d(speech, int(0.12 * SR))
    duck_m = 10 ** (-11 * speech / 20); duck_s = 10 ** (-7 * speech / 20)
    mus *= duck_m * 0.55; fx *= duck_s * 0.65
    voice = np.stack([v, v])
    mix = voice + mus + fx
    # bus: gentle glue + true-peak-safe limiter
    peak = np.max(np.abs(mix))
    from scipy.ndimage import maximum_filter1d as mf
    env = mf(np.abs(mix).max(0), int(0.004 * SR))
    env = uniform_filter1d(env, int(0.002 * SR))
    lim = 0.84
    gain = np.minimum(1, lim / np.maximum(env, 1e-9))
    gain = uniform_filter1d(np.minimum.accumulate(gain[::-1])[::-1] * 0 + gain, int(0.004 * SR))
    mix = mix * gain
    for name, x in (('mix', mix), ('music', mus), ('sfx', fx)):
        wf.write(f'{ROOT}/audio/{name}.wav', SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16))
    print('peak before limiter', peak)
