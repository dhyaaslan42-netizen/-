#!/usr/bin/env python3
"""Studio LUT generator — writes 33-point .cube 3D LUTs (Rec.709 in -> Rec.709 out).

The LUTs are *looks* designed for already-normalised Rec.709 footage (phones, YouTube clips,
archive scans). They are NOT log->709 conversion LUTs. Apply them AFTER exposure/white-balance
correction, at 40-100% opacity (see 09_COLOR_GRADING/README.md).

    python3 tools/lut_generator.py            # (re)build every look into 09_COLOR_GRADING/luts
Works with: DaVinci Resolve, Premiere Pro (Lumetri > Creative > Look), Final Cut Pro (Custom LUT),
CapCut desktop (Adjust > LUT), After Effects (Apply Color LUT), ffmpeg (lut3d=file.cube).
"""
from pathlib import Path
import numpy as np

N = 33
OUT = Path(__file__).resolve().parent.parent / "09_COLOR_GRADING" / "luts"
W = np.array([0.2126, 0.7152, 0.0722])  # Rec.709 luma


def luma(c): return (c * W).sum(-1, keepdims=True)
def sat(c, s): y = luma(c); return y + (c - y) * s
def contrast(c, k, pivot=0.45):
    # smooth S-curve around pivot (keeps 0 and 1 anchored)
    x = np.clip(c, 0, 1)
    lo = pivot * (x / pivot) ** k
    hi = 1 - (1 - pivot) * ((1 - x) / (1 - pivot)) ** k
    return np.where(x < pivot, lo, hi)
def lift_gamma_gain(c, lift=(0, 0, 0), gamma=(1, 1, 1), gain=(1, 1, 1)):
    lift, gamma, gain = map(np.array, (lift, gamma, gain))
    c = c * gain + lift * (1 - c)
    return np.clip(c, 0, 1) ** (1 / gamma)
def blacks(c, floor=0.0, ceil=1.0): return floor + c * (ceil - floor)
def split_tone(c, shadow=(0, 0, 0), high=(0, 0, 0), balance=0.5):
    y = luma(c)
    ws = np.clip(1 - y / balance, 0, 1) ** 1.5
    wh = np.clip((y - balance) / (1 - balance), 0, 1) ** 1.5
    return c + ws * np.array(shadow) + wh * np.array(high)
def hue_mask(c, center_deg, width_deg):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    mx, mn = c.max(-1), c.min(-1); d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    dist = np.minimum(abs(h - center_deg), 360 - abs(h - center_deg))
    s = d / (mx + 1e-9)
    return (np.clip(1 - dist / width_deg, 0, 1) * np.clip(s * 3, 0, 1))[..., None]
def protect_skin(orig, graded, amount=0.6):
    m = hue_mask(orig, 25, 30) * amount  # skin hue ~ 15-35 deg
    return graded * (1 - m) + orig * m
def soft_clip(c): return 1 - np.exp(-c * 1.0) / 1.0 if False else np.clip(c, 0, 1)
def film_shoulder(c, k=1.6):
    # filmic highlight roll-off
    return (1 - np.exp(-k * c)) / (1 - np.exp(-k))


# ------------------------------------------------------------------ looks
def teal_orange(c):
    o = c
    c = contrast(c, 1.18)
    c = split_tone(c, shadow=(-0.03, 0.015, 0.05), high=(0.05, 0.015, -0.04), balance=0.45)
    c = sat(c, 1.12)
    return protect_skin(o, c, 0.35)

def dark_documentary(c):
    c = contrast(c, 1.25, 0.5)
    c = lift_gamma_gain(c, lift=(0.0, 0.004, 0.012), gamma=(0.92, 0.93, 0.95), gain=(0.95, 0.96, 0.97))
    c = sat(c, 0.72)
    c = split_tone(c, shadow=(-0.01, 0.0, 0.02), high=(0.02, 0.01, -0.01))
    return blacks(c, 0.02, 0.96)

def moody_blue(c):
    c = contrast(c, 1.15)
    c = lift_gamma_gain(c, lift=(-0.01, 0.0, 0.035), gamma=(0.95, 0.98, 1.04), gain=(0.94, 0.98, 1.02))
    c = sat(c, 0.8)
    return blacks(c, 0.03, 0.97)

def warm_historical(c):
    o = c
    c = film_shoulder(c, 1.2)
    c = lift_gamma_gain(c, lift=(0.03, 0.02, 0.0), gamma=(1.04, 1.0, 0.92), gain=(1.03, 0.99, 0.88))
    c = sat(c, 0.78)
    c = contrast(c, 1.08)
    return protect_skin(o, blacks(c, 0.035, 0.97), 0.2)

def vintage_film(c):
    c = film_shoulder(c, 1.4)
    c = split_tone(c, shadow=(0.0, 0.02, 0.035), high=(0.05, 0.03, -0.03))
    c = sat(c, 0.75)
    c = contrast(c, 0.92)  # flatter
    return blacks(c, 0.06, 0.93)  # faded blacks, rolled whites

def desaturated_doc(c):
    c = sat(c, 0.55)
    c = contrast(c, 1.12)
    return blacks(c, 0.015, 0.98)

def sports_cinematic(c):
    o = c
    c = contrast(c, 1.3, 0.42)
    c = sat(c, 1.18)
    g = hue_mask(o, 110, 45)  # make pitch-greens richer but less neon
    c = c * (1 - g * 0.25) + (sat(c, 0.85) * np.array([0.95, 1.0, 0.95])) * g * 0.25
    c = split_tone(c, shadow=(-0.02, 0.0, 0.03), high=(0.03, 0.01, -0.02))
    return protect_skin(o, c, 0.3)

def natural_skin(c):
    o = c
    c = contrast(c, 1.06)
    c = sat(c, 1.04)
    skin = hue_mask(o, 25, 25)
    c = c + skin * np.array([0.012, 0.004, -0.008])  # gentle warmth on skin only
    return c

def high_contrast(c):
    c = contrast(c, 1.45, 0.45)
    return sat(c, 1.05)

def film_emulation(c):
    # print-film-ish: cross-coupled channels, filmic toe & shoulder, slight green-cyan shadows
    m = np.array([[0.92, 0.06, 0.02], [0.04, 0.90, 0.06], [0.02, 0.08, 0.90]])
    c = c @ m.T
    c = film_shoulder(c, 1.5)
    c = contrast(c, 1.12, 0.4)
    c = split_tone(c, shadow=(-0.01, 0.012, 0.015), high=(0.025, 0.01, -0.02))
    return blacks(sat(c, 0.92), 0.025, 0.975)

def noir_bw(c):
    y = luma(np.clip(c * np.array([1.1, 1.0, 0.8]), 0, 1))
    y = contrast(y, 1.35)
    return blacks(np.repeat(y, 3, -1), 0.02, 0.97)

def archive_sepia(c):
    y = contrast(luma(c), 1.1)
    c = y * np.array([1.07, 0.98, 0.80]) + 0.02
    return blacks(np.clip(c, 0, 1), 0.05, 0.94)

def crime_green(c):
    c = contrast(c, 1.22)
    c = lift_gamma_gain(c, lift=(-0.005, 0.015, 0.005), gamma=(0.96, 1.02, 0.97), gain=(0.96, 1.0, 0.94))
    return blacks(sat(c, 0.7), 0.02, 0.96)


LOOKS = {
    "01_Cinematic_Teal_Orange": teal_orange,
    "02_Dark_Documentary": dark_documentary,
    "03_Moody_Blue": moody_blue,
    "04_Warm_Historical": warm_historical,
    "05_Vintage_Film": vintage_film,
    "06_Desaturated_Documentary": desaturated_doc,
    "07_Sports_Cinematic": sports_cinematic,
    "08_Natural_Skin_Tones": natural_skin,
    "09_High_Contrast": high_contrast,
    "10_Film_Emulation": film_emulation,
    "11_Noir_BW": noir_bw,
    "12_Archive_Sepia": archive_sepia,
    "13_Crime_Thriller_Green": crime_green,
}


def build(fn):
    g = np.linspace(0, 1, N)
    # .cube order: red changes fastest
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")
    c = np.stack([r, gg, b], -1).reshape(-1, 3)
    out = np.clip(fn(c), 0, 1)
    return out


def write_cube(path, data, title):
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\n# Pro Video Editing Studio original LUT — CC0\n# Input: Rec.709 display-referred. Output: Rec.709.\n')
        f.write(f"LUT_3D_SIZE {N}\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n")
        for r, g, b in data:
            f.write(f"{r:.6f} {g:.6f} {b:.6f}\n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in LOOKS.items():
        d = build(fn)
        assert d.shape == (N ** 3, 3) and np.isfinite(d).all()
        write_cube(OUT / f"{name}.cube", d, name.replace("_", " "))
        print("wrote", name, "range", d.min().round(3), d.max().round(3))
