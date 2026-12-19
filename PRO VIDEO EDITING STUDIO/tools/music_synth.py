#!/usr/bin/env python3
"""Studio-original music beds (CC0) — functional underscore for drafts and final edits when no licensed
track fits. Deterministic, 48 kHz stereo WAV. Each bed is built in sections so it has an arc
(intro -> build -> peak -> outro) and can be trimmed with the `--dur` option.

    python3 tools/music_synth.py                 # build all beds into 05_MUSIC_LIBRARY/*/STUDIO_*.wav
    python3 tools/music_synth.py --only piano --dur 45
"""
import argparse
from pathlib import Path
import numpy as np
import sfx_synth as S  # reuse DSP helpers (same folder)

SR = S.SR
LIB = Path(__file__).resolve().parent.parent / "05_MUSIC_LIBRARY"
A4 = 440.0


def midi(n): return A4 * 2 ** ((n - 69) / 12)


def piano_note(f, d, vel=0.7, seed=0):
    n = int(SR * d); t = np.arange(n) / SR
    x = np.zeros(n)
    for k, (amp, dec) in enumerate([(1, 1.8), (0.45, 1.2), (0.25, 0.8), (0.12, 0.5), (0.07, 0.35), (0.04, 0.25)], 1):
        inh = 1 + 0.0004 * k * k
        x += amp * np.sin(2 * np.pi * f * k * inh * t + k) * np.exp(-t / (dec * (1.5 if f < 200 else 1)))
    hammer = S.hp_fft(np.random.default_rng(seed).standard_normal(n), 2000) * np.exp(-t / 0.004) * 0.05
    a = np.minimum(1, t / 0.004)
    return (x * a + hammer) * vel


def pad(freqs, d, seed=0, bright=0.4):
    n = int(SR * d); t = np.arange(n) / SR; r = np.random.default_rng(seed); x = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.13):
            ph = r.random() * 6
            saw = 2 * ((f * (1 + det / 100) * t + ph) % 1) - 1
            x += saw / len(freqs)
    x = S.onepole_lp(x, 300 + 1800 * bright)
    return x * S.env_adsr(n, min(1.5, d / 3), 0.5, 0.85, min(2.0, d / 3), d)


def kick(d=0.5):
    n = int(SR * d); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(50 + 120 * np.exp(-t * 30)) / SR) * np.exp(-t / 0.18)


def snare(d=0.3, seed=1):
    n = int(SR * d); t = np.arange(n) / SR
    return S.hp_fft(np.random.default_rng(seed).standard_normal(n), 1200) * np.exp(-t / 0.07) * 0.6 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.4


def hat(d=0.08, seed=2):
    n = int(SR * d); t = np.arange(n) / SR
    return S.hp_fft(np.random.default_rng(seed).standard_normal(n), 7000) * np.exp(-t / 0.015) * 0.35


def taiko(d=1.2, seed=3):
    n = int(SR * d); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 20)) / SR) * np.exp(-t / 0.35)
    skin = S.lp_fft(np.random.default_rng(seed).standard_normal(n), 900) * np.exp(-t / 0.05)
    return S.softclip(body + skin * 0.8, 1.5)


def place(buf, x, at, gain=1.0, ch=None):
    i = int(at * SR)
    if i >= len(buf): return
    x = x[: len(buf) - i]
    if buf.ndim == 2:
        if x.ndim == 1: x = np.stack([x, x], 1)
        buf[i:i + len(x)] += x * gain
    else:
        buf[i:i + len(x)] += x * gain


def master(buf, seed=0, verb=0.25):
    st = buf if buf.ndim == 2 else np.stack([buf, buf], 1)
    st = S.reverb(st, seed, 2.5, verb)
    st = S.softclip(st / (np.abs(st).max() + 1e-9) * 1.4, 1.2)
    return S.fade(st, 0.05, 2.5)


# ------------------------------------------------------------------ beds
def emotional_piano(d=60, bpm=66, seed=1):
    """i-VI-III-VII in A minor; sparse right-hand melody; pad enters at 1/3."""
    beat = 60 / bpm; bar = beat * 4
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    buf = np.zeros(int(SR * (d + 4))); r = np.random.default_rng(seed)
    t, i = 0.0, 0
    mel_scale = [69, 71, 72, 74, 76, 79, 81]
    while t < d - bar / 2:
        ch = prog[i % 4]
        place(buf, piano_note(midi(ch[0] - 12), bar * 1.2, 0.55), t)
        for k, nn in enumerate(ch):  # arpeggio
            place(buf, piano_note(midi(nn), beat * 2.5, 0.35 + 0.05 * k, seed + i), t + k * beat * 0.5 + beat)
        if t > d * 0.2:
            for b in range(2):
                if r.random() < 0.75:
                    place(buf, piano_note(midi(int(r.choice(mel_scale))), beat * 2, 0.45), t + b * beat * 2 + r.choice([0, beat]))
        if t > d / 3:
            place(buf, pad([midi(n) for n in ch], bar + 0.5, seed + i, 0.25) * 0.18, t)
        t += bar; i += 1
    return master(buf[: int(SR * d)], seed, 0.35)


def dark_suspense(d=60, seed=2):
    """Low drone + dissonant cluster swells + heartbeat-like pulse that accelerates in the last third."""
    buf = np.zeros(int(SR * d))
    dr = S.drone(d, seed, 36.7, True); m = min(len(buf), len(dr))
    st = np.zeros((len(buf), 2)); st[:m] += dr[:m] * 0.6
    t = 4.0; r = np.random.default_rng(seed)
    while t < d - 6:
        cl = pad([midi(n) for n in (62, 63, 68)], 5, int(t), 0.15) * 0.25
        place(st, cl, t); t += r.uniform(7, 11)
    t = d * 0.3
    while t < d - 1:
        prog = (t - d * 0.3) / (d * 0.7)
        place(st, S.heartbeat(1.0, 60, 1)[:SR] * (0.3 + 0.4 * prog), t)
        t += 1.0 - 0.45 * prog
    return master(st, seed, 0.3)


def epic_build(d=60, seed=3):
    """Taiko ostinato + braams + strings pad; rises to a peak at 75% then a final hit."""
    buf = np.zeros((int(SR * (d + 6)), 2)); beat = 60 / 90
    prog = [[50, 57, 62], [46, 53, 58], [48, 55, 60], [45, 52, 57]]  # Dm Bb C A
    t, i = 0.0, 0
    while t < d - 4:
        lvl = min(1, t / (d * 0.75))
        place(buf, pad([midi(n) for n in prog[i % 4]], beat * 4 + 0.5, i, 0.2 + 0.6 * lvl) * (0.15 + 0.2 * lvl), t)
        if t > d * 0.15:
            pattern = [0, 1.5, 2, 3] if lvl < 0.6 else [0, 0.5, 1.5, 2, 2.5, 3, 3.5]
            for p in pattern: place(buf, taiko(), t + p * beat, 0.35 + 0.4 * lvl)
        if i % 4 == 0 and t > d * 0.3:
            place(buf, S.braam(4, seed + i, 36.7), t, 0.35 + 0.3 * lvl)
        t += beat * 4; i += 1
    place(buf, S.riser(4, seed, 90, 1800), d - 8, 0.5)
    place(buf, S.impact(6, seed, 34, 1.6, 2.4), d - 4, 0.9)
    return master(buf[: int(SR * d)], seed, 0.25)


def sports_drive(d=60, bpm=124, seed=4):
    """Four-on-the-floor drive with off-beat bass and stabs; breakdown at 50%, drop at 62%."""
    beat = 60 / bpm; buf = np.zeros((int(SR * (d + 2)), 2)); r = np.random.default_rng(seed)
    roots = [45, 45, 41, 43]
    t, b = 0.0, 0
    while t < d - beat:
        bar_i = int(t / (beat * 4)); root = roots[bar_i % 4]
        breakdown = 0.5 * d <= t < 0.62 * d
        if not breakdown:
            place(buf, kick(), t, 0.9)
            if b % 4 in (1, 3): place(buf, snare(), t, 0.5)
        place(buf, hat(), t + beat / 2, 0.5 if not breakdown else 0.2)
        n = int(SR * beat * 0.45); tt = np.arange(n) / SR
        bass = S.softclip(np.sin(2 * np.pi * midi(root - 12) * tt) * np.exp(-tt / 0.2) * 1.5, 2)
        place(buf, bass, t + beat / 2, 0.55 if not breakdown else 0.25)
        if b % 8 == 0:
            place(buf, pad([midi(root + k) for k in (12, 15, 19)], beat * 8, b, 0.6) * 0.18, t)
        t += beat; b += 1
    place(buf, S.riser(beat * 8, seed, 200, 3000), 0.62 * d - beat * 8, 0.35)
    place(buf, S.impact(3, seed, 50, 1, 1), 0.62 * d, 0.6)
    return master(buf[: int(SR * d)], seed, 0.15)


def investigation(d=60, bpm=84, seed=5):
    """Muted pulse + pizzicato-like plucks + tension pad — crime / investigation underscore."""
    beat = 60 / bpm; buf = np.zeros((int(SR * (d + 2)), 2)); r = np.random.default_rng(seed)
    notes = [57, 60, 64, 63, 57, 62, 60, 56]
    t, k = 0.0, 0
    while t < d - beat:
        place(buf, kick(0.4) * 0.6, t, 0.5 if k % 2 == 0 else 0.25)
        nn = notes[k % len(notes)]
        n = int(SR * 0.35); tt = np.arange(n) / SR
        pl = np.sin(2 * np.pi * midi(nn) * tt) * np.exp(-tt / 0.07) + 0.3 * np.sin(4 * np.pi * midi(nn) * tt) * np.exp(-tt / 0.04)
        if r.random() < 0.8: place(buf, pl, t + beat / 2, 0.35)
        if k % 16 == 0: place(buf, pad([midi(x) for x in (45, 52, 56, 63)], beat * 16, k, 0.25) * 0.2, t)
        t += beat; k += 1
    return master(buf[: int(SR * d)], seed, 0.25)


def ambient_bed(d=90, seed=6):
    """Neutral, slow-moving ambient pad (under talking heads / long-form)."""
    buf = np.zeros((int(SR * (d + 8)), 2)); chords = [[57, 64, 69, 71], [53, 60, 65, 69], [55, 62, 67, 71], [52, 59, 64, 67]]
    t, i = 0.0, 0
    while t < d:
        place(buf, pad([midi(n) for n in chords[i % 4]], 9, seed + i, 0.18) * 0.3, t)
        t += 7.5; i += 1
    return master(buf[: int(SR * d)], seed, 0.4)


CATALOG = {
    "emotional_piano_66bpm_Am": ("emotional_piano", emotional_piano),
    "dark_suspense_drone_pulse": ("dark_mystery_suspense", dark_suspense),
    "epic_taiko_build_90bpm_Dm": ("historical_epic_orchestral", epic_build),
    "sports_drive_124bpm": ("sports_motivation", sports_drive),
    "investigation_pulse_84bpm": ("tension_building", investigation),
    "ambient_neutral_bed": ("ambient_background", ambient_bed),
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); ap.add_argument("--dur", type=float); a = ap.parse_args()
    for name, (folder, fn) in CATALOG.items():
        if a.only and a.only not in name: continue
        x = fn(a.dur) if a.dur else fn()
        p = S.write(LIB / folder / f"STUDIO_{name}.wav", x, -1.0)
        print("wrote", p.relative_to(LIB.parent))
