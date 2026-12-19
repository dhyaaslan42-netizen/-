#!/usr/bin/env python3
"""Studio-original sound-effects synthesizer (48 kHz / 24-bit WAV, stereo).

Everything generated here is original work of this studio -> CC0 / no attribution needed.
Each generator is deterministic (fixed seeds) so the library can be rebuilt identically:
    python3 tools/sfx_synth.py            # writes into 04_SOUND_EFFECTS/**/STUDIO_*.wav
Parameters are exposed so new variants can be designed per project:
    python3 tools/sfx_synth.py --only whoosh --out 01_PROJECTS/x/sfx
"""
import argparse, wave
from pathlib import Path
import numpy as np

SR = 48000
STUDIO = Path(__file__).resolve().parent.parent
LIB = STUDIO / "04_SOUND_EFFECTS"


# ---------------------------------------------------------------- helpers
def t_axis(d): return np.arange(int(SR * d)) / SR
def rng(seed): return np.random.default_rng(seed)

def env_adsr(n, a=0.01, d=0.1, s=0.6, r=0.3, total=None):
    total = total or n / SR
    t = np.arange(n) / SR
    e = np.ones(n) * s
    e[t < a] = t[t < a] / max(a, 1e-6)
    m = (t >= a) & (t < a + d)
    e[m] = 1 - (1 - s) * (t[m] - a) / max(d, 1e-6)
    rs = total - r
    m = t >= rs
    e[m] = s * np.clip(1 - (t[m] - rs) / max(r, 1e-6), 0, 1)
    return e

def exp_decay(n, tau): return np.exp(-np.arange(n) / SR / tau)

def onepole_lp(x, fc):
    """time-varying one-pole lowpass; fc scalar or array (Hz)."""
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); z = 0.0
    for i in range(len(x)):
        z = (1 - a[i]) * x[i] + a[i] * z
        y[i] = z
    return y

def svf_bp(x, fc, q=2.0):
    """time-varying state-variable bandpass."""
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    y = np.empty_like(x); low = band = 0.0
    damp = 1.0 / q
    for i in range(len(x)):
        f = 2 * np.sin(np.pi * min(fc[i], SR / 6) / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        y[i] = band
    return y

def lp_fft(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 8)
    return np.fft.irfft(X, len(x))

def hp_fft(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (fc / np.maximum(f, 1)) ** 8)
    return np.fft.irfft(X, len(x))

def pink(n, seed):
    w = rng(seed).standard_normal(n)
    X = np.fft.rfft(w); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    return np.fft.irfft(X / np.sqrt(f), n)

def brown(n, seed):
    b = np.cumsum(rng(seed).standard_normal(n)); return hp_fft(b, 20)

def reverb(x, seed=1, size=1.8, mix=0.3):
    """convolution with synthetic exponentially decaying noise IR (stereo)."""
    n = int(SR * size)
    r = rng(seed)
    dec = exp_decay(n, size / 6) * np.linspace(1, 0, n) ** 0.5
    irL = lp_fft(r.standard_normal(n), 7000) * dec
    irR = lp_fft(r.standard_normal(n), 7000) * dec
    irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
    x = fade(x, 0.0005, 0.08)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    m = len(mono) + n
    N = 1 << int(np.ceil(np.log2(m)))
    M = np.fft.rfft(mono, N)
    L = np.fft.irfft(M * np.fft.rfft(irL, N), N)[:m]
    R = np.fft.irfft(M * np.fft.rfft(irR, N), N)[:m]
    dry = stereo(mono) if x.ndim == 1 else x
    dry = np.vstack([dry, np.zeros((n, 2))])
    wet = np.stack([L, R], 1)
    return dry * (1 - mix) + wet * mix

def stereo(x, width=0.0, seed=0):
    if x.ndim == 2: return x
    if width <= 0: return np.stack([x, x], 1)
    d = int(SR * 0.012 * width)
    R = np.concatenate([np.zeros(d), x])[: len(x)]
    return np.stack([x, x * (1 - width) + R * width], 1)

def pan_sweep(x, start=-1, end=1):
    n = len(x); p = np.linspace(start, end, n)
    l = np.cos((p + 1) * np.pi / 4); r = np.sin((p + 1) * np.pi / 4)
    m = x if x.ndim == 1 else x.mean(1)
    return np.stack([m * l, m * r], 1) * np.sqrt(2)

def softclip(x, drive=1.0): return np.tanh(x * drive) / np.tanh(drive)

def fade(x, fi=0.002, fo=0.02):
    n = len(x); a = int(SR * fi); b = int(SR * fo)
    e = np.ones(n)
    if a: e[:a] = np.linspace(0, 1, a)
    if b: e[-b:] = np.minimum(e[-b:], np.linspace(1, 0, b))
    return x * (e[:, None] if x.ndim == 2 else e)

def normalize(x, peak_db=-1.0):
    p = np.abs(x).max() or 1
    return x / p * 10 ** (peak_db / 20)

def write(path, x, peak_db=-1.0):
    x = stereo(x) if x.ndim == 1 else x
    x = normalize(fade(x), peak_db)
    pcm = np.clip(np.round(x * (2 ** 23 - 1)), -2 ** 23, 2 ** 23 - 1).astype("<i4")
    b = pcm.tobytes()
    b24 = b"".join([b[i:i + 3] for i in range(0, len(b), 4)]) if False else \
        np.frombuffer(b, dtype=np.uint8).reshape(-1, 4)[:, :3].tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b24)
    return path


# ---------------------------------------------------------------- generators
def whoosh(d=1.2, peak=0.55, f0=300, f1=3500, seed=1, reverse=False, pan=True):
    n = int(SR * d); t = np.arange(n) / n
    e = np.where(t < peak, (t / peak) ** 2.2, ((1 - t) / (1 - peak)) ** 1.6)
    fc = f0 + (f1 - f0) * np.sin(np.pi * np.clip(t / (2 * peak) if t.size else t, 0, 1))
    x = svf_bp(rng(seed).standard_normal(n), fc, q=1.4) * e
    x += 0.35 * onepole_lp(rng(seed + 9).standard_normal(n), 600) * e
    if reverse: x = x[::-1]
    x = pan_sweep(x, -0.8, 0.8) if pan else stereo(x)
    return reverb(x, seed, 0.9, 0.18)

def swish(d=0.35, seed=2):
    return whoosh(d, 0.4, 900, 7000, seed, pan=True)

def riser(d=4.0, seed=3, f0=110, f1=1760):
    n = int(SR * d); t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = sum(np.sin(ph * k + k) / k for k in (1, 1.01, 2, 3.02))
    noise = svf_bp(rng(seed).standard_normal(n), 400 + 7000 * (t / d) ** 2, 3)
    shep = np.sin(2 * np.pi * np.cumsum(f * 0.5) / SR) * 0.4
    e = (t / d) ** 2.4
    x = (tone * 0.5 + noise * 0.9 + shep) * e
    x *= 1 + 0.25 * np.sin(2 * np.pi * (2 + 14 * (t / d) ** 2) * t)  # accelerating tremolo
    return reverb(stereo(x, 0.6), seed, 1.5, 0.25)

def downlifter(d=3.0, seed=4):
    n = int(SR * d); t = np.arange(n) / SR
    f = 900 * (40 / 900) ** (t / d)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x += svf_bp(rng(seed).standard_normal(n), 6000 * (1 - t / d) + 150, 2) * 0.8
    x *= exp_decay(n, d / 3)
    return reverb(stereo(x, 0.5), seed, 2.0, 0.3)

def impact(d=4.0, seed=5, sub=45, body=1.0, tail=1.6):
    n = int(SR * d); t = np.arange(n) / SR
    f = sub + 140 * np.exp(-t * 18)  # pitch-dropping kick
    kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * exp_decay(n, 0.55 * tail)
    crack = hp_fft(rng(seed).standard_normal(n), 1500) * exp_decay(n, 0.03)
    thud = lp_fft(rng(seed + 1).standard_normal(n), 300) * exp_decay(n, 0.12) * body
    x = softclip(kick * 1.2 + crack * 0.6 + thud * 1.5, 2.0)
    return reverb(stereo(x, 0.3), seed, 3.0, 0.32)

def bass_drop(d=3.0, seed=6):
    n = int(SR * d); t = np.arange(n) / SR
    f = 120 * (28 / 120) ** (t / d)
    x = softclip(np.sin(2 * np.pi * np.cumsum(f) / SR) * exp_decay(n, 1.2), 3)
    return stereo(x)

def braam(d=5.0, seed=7, root=55):
    n = int(SR * d); t = np.arange(n) / SR
    x = np.zeros(n); r = rng(seed)
    for k, det in [(1, 0), (1, 0.3), (2, -0.2), (1.5, 0.15), (3, 0.1)]:
        f = root * k + det
        saw = 2 * ((f * t + r.random()) % 1) - 1
        x += saw / k
    x = onepole_lp(x, 200 + 2200 * np.exp(-t * 1.2))
    x = softclip(x * env_adsr(n, 0.04, 0.6, 0.7, 2.5, d), 2.5)
    return reverb(stereo(x, 0.8), seed, 3.5, 0.35)

def suspense_hit(d=4.0, seed=8):
    a = impact(d, seed, sub=38, body=0.6, tail=1.2)
    n = int(SR * d); t = np.arange(n) / SR
    cl = sum(np.sin(2 * np.pi * f * t) for f in (311.1, 329.6, 466.2, 493.9))  # tense cluster
    cl = stereo(cl * exp_decay(n, 1.1) * 0.25, 0.7)
    m = min(len(a), len(cl)); a[:m] += cl[:m]
    return a

def glitch(d=0.6, seed=9):
    r = rng(seed); n = int(SR * d); x = np.zeros(n); i = 0
    while i < n:
        L = int(SR * r.uniform(0.008, 0.06))
        kind = r.integers(0, 4); seg = np.arange(min(L, n - i)) / SR
        if kind == 0: s = np.sign(np.sin(2 * np.pi * r.uniform(200, 2500) * seg))
        elif kind == 1: s = r.standard_normal(len(seg))
        elif kind == 2: s = np.round(np.sin(2 * np.pi * r.uniform(60, 900) * seg) * 3) / 3
        else: s = np.zeros(len(seg))
        x[i:i + len(seg)] = s * r.uniform(0.3, 1); i += len(seg)
    return pan_sweep(x, r.uniform(-1, 0), r.uniform(0, 1))

def shutter(seed=10):
    n = int(SR * 0.25); r = rng(seed)
    c1 = hp_fft(r.standard_normal(n), 2500) * exp_decay(n, 0.006)
    c2 = np.roll(hp_fft(r.standard_normal(n), 1800) * exp_decay(n, 0.01), int(SR * 0.07))
    mech = svf_bp(r.standard_normal(n), 900, 6) * exp_decay(n, 0.03) * 0.5
    return reverb(stereo(c1 + c2 * 0.8 + mech, 0.2), seed, 0.4, 0.12)

def projector(d=10.0, seed=11, fps=24):
    n = int(SR * d); t = np.arange(n) / SR; r = rng(seed)
    clicks = np.zeros(n)
    for k in np.arange(0, d, 1 / fps):
        i = int(k * SR + r.normal(0, 30)); L = 400
        if 0 <= i < n - L: clicks[i:i + L] += r.standard_normal(L) * exp_decay(L, 0.002)
    motor = np.sin(2 * np.pi * 120 * t) * 0.15 + svf_bp(r.standard_normal(n), 300, 4) * 0.4
    return stereo(hp_fft(clicks, 700) + motor, 0.3)

def typewriter(d=6.0, seed=12):
    n = int(SR * d); r = rng(seed); x = np.zeros(n); tt = 0.1
    while tt < d - 0.5:
        i = int(tt * SR); L = int(SR * 0.08)
        k = hp_fft(r.standard_normal(L), 1200) * exp_decay(L, 0.008)
        k += svf_bp(r.standard_normal(L), r.uniform(1500, 2600), 8) * exp_decay(L, 0.02) * 0.6
        x[i:i + L] += k * r.uniform(0.6, 1)
        tt += r.uniform(0.07, 0.22)
    i = int((d - 0.4) * SR); L = int(SR * 0.35)  # carriage bell
    x[i:i + L] += np.sin(2 * np.pi * 2093 * np.arange(L) / SR) * exp_decay(L, 0.12) * 0.5
    return reverb(stereo(x, 0.2), seed, 0.5, 0.1)

def radio_static(d=6.0, seed=13):
    n = int(SR * d); t = np.arange(n) / SR; r = rng(seed)
    x = svf_bp(r.standard_normal(n), 2000, 0.8)
    x *= 0.6 + 0.4 * (r.random(n // 600 + 1).repeat(600)[:n] > 0.15)
    x += np.sin(2 * np.pi * (900 + 300 * np.sin(2 * np.pi * 0.3 * t)) * t) * 0.08
    return stereo(x)

def drone(d=20.0, seed=14, root=41.2, dark=True):
    n = int(SR * d); t = np.arange(n) / SR; r = rng(seed)
    x = np.zeros(n)
    ratios = (1, 1.5, 2, 2.38 if dark else 2.52, 3)
    for k in ratios:
        lfo = 1 + 0.003 * np.sin(2 * np.pi * r.uniform(0.05, 0.2) * t)
        x += np.sin(2 * np.pi * np.cumsum(root * k * lfo) / SR + r.random() * 6) / k
    x += onepole_lp(brown(n, seed), 180) * 0.002
    x *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t) ** 2
    x = fade(x, 2.0, 3.0)
    return reverb(stereo(x, 0.9), seed, 4.0, 0.4)

def wind(d=20.0, seed=15, desert=False):
    n = int(SR * d); t = np.arange(n) / SR; r = rng(seed)
    gust = onepole_lp(r.standard_normal(n), 0.4); gust = (gust - gust.min()) / (np.ptp(gust) + 1e-9)
    fc = 250 + gust * (1400 if desert else 900)
    x = svf_bp(pink(n, seed), fc, 1.2) * (0.3 + gust)
    if desert:
        x += hp_fft(r.standard_normal(n), 5000) * gust ** 2 * 0.15  # sand hiss
    return stereo(fade(x, 1.5, 2.0), 0.9)

def heartbeat(d=8.0, bpm=62, seed=16):
    n = int(SR * d); x = np.zeros(n); per = 60 / bpm; tt = 0.2
    while tt < d - 0.6:
        for off, amp in ((0, 1.0), (0.28, 0.7)):
            i = int((tt + off) * SR); L = int(SR * 0.25); tl = np.arange(L) / SR
            b = np.sin(2 * np.pi * (55 + 40 * np.exp(-tl * 40)) * tl) * exp_decay(L, 0.06)
            x[i:i + L] += b * amp
        tt += per
    return stereo(lp_fft(x, 220))

def clock_tick(d=10.0, seed=17):
    n = int(SR * d); x = np.zeros(n); r = rng(seed)
    for k, tt in enumerate(np.arange(0.1, d - 0.1, 0.5)):
        i = int(tt * SR); L = int(SR * 0.05)
        f = 3200 if k % 2 == 0 else 2700
        x[i:i + L] += (svf_bp(r.standard_normal(L), f, 10) + hp_fft(r.standard_normal(L), 3000) * 0.3) * exp_decay(L, 0.006)
    return reverb(stereo(x), seed, 0.6, 0.15)

def sub_boom(seed=18): return impact(5.0, seed, sub=32, body=0.4, tail=2.5)

def tension_pulse(d=8.0, bpm=96, seed=19):
    n = int(SR * d); t = np.arange(n) / SR; x = np.zeros(n); per = 60 / bpm / 2
    for k, tt in enumerate(np.arange(0, d - 0.3, per)):
        i = int(tt * SR); L = int(SR * 0.25); tl = np.arange(L) / SR
        x[i:i + L] += np.sin(2 * np.pi * 55 * tl) * exp_decay(L, 0.09) * (1 if k % 2 == 0 else 0.6)
    x *= np.linspace(0.5, 1, n)
    hi = svf_bp(rng(seed).standard_normal(n), 3000 + 3000 * t / d, 4) * (t / d) ** 2 * 0.3
    return reverb(stereo(softclip(x, 1.5) + hi, 0.3), seed, 1.2, 0.2)

def notification(seed=20, notes=(1318.5, 1760.0)):
    x = np.concatenate([np.sin(2 * np.pi * f * t_axis(0.12)) * exp_decay(int(SR * 0.12), 0.04) for f in notes])
    return reverb(stereo(x), seed, 0.5, 0.15)

def flash_pop(seed=21):
    """camera-flash charge + pop (for photo reveals)"""
    n = int(SR * 0.9); t = np.arange(n) / SR
    whine = np.sin(2 * np.pi * np.cumsum(2000 + 6000 * t / 0.6) / SR) * (t < 0.6) * (t / 0.6) * 0.15
    pop = np.roll(hp_fft(rng(seed).standard_normal(n), 1200) * exp_decay(n, 0.02), int(SR * 0.62))
    return reverb(stereo(whine + pop, 0.2), seed, 0.8, 0.2)

def echo_hit(seed=22):
    base = impact(1.0, seed, sub=60, body=0.8, tail=0.3)[: SR]
    out = np.zeros((SR * 4, 2))
    for k in range(6):
        i = int(k * 0.38 * SR); g = 0.55 ** k
        seg = base * g; ch = k % 2
        out[i:i + len(seg), ch] += seg[:, ch] * 1.0
        out[i:i + len(seg), 1 - ch] += seg[:, 1 - ch] * 0.6
    return out


# name -> (subfolder, generator)
CATALOG = {
    "whoosh_soft":            ("02_transitions/whoosh", lambda: whoosh(1.4, 0.6, 250, 2500, 101)),
    "whoosh_medium":          ("02_transitions/whoosh", lambda: whoosh(1.0, 0.55, 300, 4000, 102)),
    "whoosh_fast":            ("02_transitions/whoosh", lambda: whoosh(0.55, 0.5, 500, 6000, 103)),
    "whoosh_heavy_low":       ("02_transitions/whoosh", lambda: whoosh(1.6, 0.6, 120, 1500, 104)),
    "swish_01":               ("02_transitions/swish", lambda: swish(0.35, 105)),
    "swish_02":               ("02_transitions/swish", lambda: swish(0.28, 106)),
    "whoosh_reverse":         ("02_transitions/reverse", lambda: whoosh(1.5, 0.75, 300, 4500, 107, reverse=True)),
    "air_sweep_long":         ("02_transitions/sweeps", lambda: whoosh(3.0, 0.5, 200, 5000, 108)),
    "glitch_01":              ("02_transitions/glitch", lambda: glitch(0.6, 109)),
    "glitch_02":              ("02_transitions/glitch", lambda: glitch(0.4, 110)),
    "glitch_03_long":         ("02_transitions/glitch", lambda: glitch(1.2, 111)),
    "impact_cinematic_01":    ("01_cinematic/impacts", lambda: impact(4, 201)),
    "impact_cinematic_02_tight": ("01_cinematic/impacts", lambda: impact(3, 202, sub=55, body=1.4, tail=0.9)),
    "impact_trailer_huge":    ("01_cinematic/trailer", lambda: impact(6, 203, sub=36, body=1.8, tail=2.6)),
    "braam_dark":             ("01_cinematic/trailer", lambda: braam(5, 204, 55)),
    "braam_low":              ("01_cinematic/trailer", lambda: braam(6, 205, 41.2)),
    "bass_drop_01":           ("01_cinematic/bass_hits", lambda: bass_drop(3, 206)),
    "sub_boom_01":            ("01_cinematic/bass_hits", lambda: sub_boom(207)),
    "riser_4s":               ("01_cinematic/risers", lambda: riser(4, 208)),
    "riser_8s_long":          ("01_cinematic/risers", lambda: riser(8, 209, 80, 2000)),
    "riser_2s_short":         ("01_cinematic/risers", lambda: riser(2, 210, 200, 2400)),
    "downlifter_3s":          ("01_cinematic/downlifters", lambda: downlifter(3, 211)),
    "suspense_hit_01":        ("01_cinematic/suspense_hits", lambda: suspense_hit(4, 212)),
    "echo_hit_pingpong":      ("06_additional/ui_digital", lambda: echo_hit(213)),
    "camera_shutter":         ("03_documentary/camera", lambda: shutter(301)),
    "camera_flash_pop":       ("03_documentary/camera", lambda: flash_pop(302)),
    "film_projector_loop_10s": ("03_documentary/projector", lambda: projector(10, 303)),
    "typewriter_6s":          ("03_documentary/typewriter", lambda: typewriter(6, 304)),
    "radio_static_6s":        ("03_documentary/radio_tape", lambda: radio_static(6, 305)),
    "drone_dark_20s":         ("05_atmospheric/drones", lambda: drone(20, 401, 41.2, True)),
    "drone_mystery_20s":      ("05_atmospheric/drones", lambda: drone(20, 402, 55, False)),
    "wind_20s":               ("05_atmospheric/wind", lambda: wind(20, 403)),
    "desert_wind_20s":        ("05_atmospheric/wind", lambda: wind(20, 404, True)),
    "heartbeat_62bpm":        ("06_additional/heartbeat", lambda: heartbeat(8, 62, 501)),
    "heartbeat_110bpm_tense": ("06_additional/heartbeat", lambda: heartbeat(8, 110, 502)),
    "clock_tick_10s":         ("06_additional/clock", lambda: clock_tick(10, 503)),
    "tension_pulse_96bpm":    ("04_sports/tension", lambda: tension_pulse(8, 96, 504)),
    "notification_01":        ("06_additional/ui_digital", lambda: notification(505)),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="substring filter on names")
    ap.add_argument("--out", help="override output folder (flat)")
    a = ap.parse_args()
    for name, (sub, gen) in CATALOG.items():
        if a.only and a.only not in name: continue
        dest = (Path(a.out) if a.out else LIB / sub) / f"STUDIO_{name}.wav"
        write(dest, gen())
        print("wrote", dest.relative_to(STUDIO) if dest.is_relative_to(STUDIO) else dest)


if __name__ == "__main__":
    main()
