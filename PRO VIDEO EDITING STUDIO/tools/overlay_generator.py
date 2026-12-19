#!/usr/bin/env python3
"""Studio-original overlay generator (CC0). Renders blend-ready overlays into 08_OVERLAYS.

Blend modes (written into every file name):
  *_SCREEN.mp4   -> black background, use blend mode SCREEN / ADD (light leaks, dust, flares, rays, smoke, flashes)
  *_OVERLAY.mp4  -> mid-grey 50% background, use blend mode OVERLAY / SOFT LIGHT (film grain)
  *.png (alpha)  -> normal blend (vignettes, frames, viewfinder)

    python3 tools/overlay_generator.py                 # all, 1080x1920 (9:16)
    python3 tools/overlay_generator.py --landscape     # 1920x1080 versions
    python3 tools/overlay_generator.py --only leak
For a 16:9 project you can also rotate/scale the 9:16 files: light leaks & smoke are orientation-free.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

STUDIO = Path(__file__).resolve().parent.parent
OUT = STUDIO / "08_OVERLAYS"
FPS = 30


def lowfreq(h, w, cells, seed, octaves=3):
    """smooth value noise in 0..1 (upscaled random grids)"""
    r = np.random.default_rng(seed); acc = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(octaves):
        gh, gw = max(2, int(cells * 2 ** o * h / max(h, w))), max(2, int(cells * 2 ** o * w / max(h, w)))
        g = (r.random((gh, gw)) * 255).astype(np.uint8)
        acc += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), dtype=float) / 255 * amp
        tot += amp; amp *= 0.5
    return acc / tot


class Writer:
    def __init__(self, path, w, h, crf=20, gray=False):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                   "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                                   "-tag:v", "avc1", str(path)], stdin=subprocess.PIPE)
        self.path = path

    def add(self, f):
        self.p.stdin.write(np.clip(f * 255, 0, 255).astype(np.uint8).tobytes())

    def close(self):
        self.p.stdin.close(); self.p.wait(); print("wrote", self.path.relative_to(STUDIO))


def smoothstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ video overlays
def light_leak(w, h, name, palette, seed, dur=6):
    """drifting soft colour blobs; loop-friendly (starts/ends dark)"""
    r = np.random.default_rng(seed); n = int(dur * FPS)
    sw, sh = w // 4, h // 4
    yy, xx = np.mgrid[0:sh, 0:sw] / max(sw, sh)
    edge = lambda: r.choice([r.uniform(-0.25, 0.1), r.uniform(0.9, 1.25)])
    blobs = [((edge() if i % 2 == 0 else r.uniform(0, 1)) * sw / max(sw, sh), (r.uniform(0, 1) if i % 2 == 0 else edge()) * sh / max(sw, sh),
              r.uniform(0.12, 0.3), np.array(palette[i % len(palette)]) * 0.8, r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2)) for i in range(4)]
    wr = Writer(OUT / "light_leaks" / f"{name}_SCREEN.mp4", w, h)
    for i in range(n):
        t = i / n; env = np.sin(np.pi * t) ** 1.5
        img = np.zeros((sh, sw, 3))
        for (cx, cy, rad, col, vx, vy) in blobs:
            d2 = (xx - cx - vx * t) ** 2 + (yy - cy - vy * t) ** 2
            img += np.exp(-d2 / (rad ** 2))[..., None] * col
        img = img * env * (0.85 + 0.15 * np.sin(2 * np.pi * (3 * t)))
        big = np.asarray(Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
        wr.add(big)
    wr.close()


def film_grain(w, h, seed=1, dur=3):
    """grey 0.5 based grain; blend OVERLAY at 20-60% opacity. Rendered half-res then upscaled = organic clumps."""
    r = np.random.default_rng(seed); n = int(dur * FPS)
    w, h = (w * 2 // 3) // 2 * 2, (h * 2 // 3) // 2 * 2  # 720p grain: scaled up in the NLE, keeps the file small
    wr = Writer(OUT / "film_grain" / f"film_grain_35mm_{w}x{h}_OVERLAY.mp4", w, h, crf=27)
    for i in range(n):
        g = r.standard_normal((h // 2, w // 2))
        g = np.asarray(Image.fromarray(((g * 0.18 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) / 255
        wr.add(np.repeat(g[..., None], 3, -1))
    wr.close()


def dust_scratches(w, h, seed=2, dur=6):
    r = np.random.default_rng(seed); n = int(dur * FPS)
    wr = Writer(OUT / "dust_scratches" / f"dust_scratches_old_film_SCREEN.mp4", w, h, crf=22)
    scratches = [(r.uniform(0, w), r.integers(10, 60)) for _ in range(3)]
    for i in range(n):
        im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        for _ in range(r.integers(12, 34)):  # dust specks & hairs
            x, y = r.uniform(0, w), r.uniform(0, h); s = r.uniform(2, 9)
            if r.random() < 0.75:
                d.ellipse([x, y, x + s, y + s * r.uniform(0.6, 1.4)], fill=int(r.uniform(120, 255)))
            else:
                pts = [(x + np.cos(a) * k * 8, y + np.sin(a * 1.3) * k * 6) for k, a in enumerate(np.cumsum(r.normal(0, 0.6, 8)))]
                d.line(pts, fill=int(r.uniform(100, 220)), width=1)
        for j, (sx, life) in enumerate(scratches):  # vertical scratches that jitter and live for a while
            if (i + j * 37) % 90 < life:
                x = sx + r.normal(0, 2)
                d.line([(x, 0), (x + r.normal(0, 6), h)], fill=int(r.uniform(90, 180)), width=int(r.integers(1, 3)))
        if r.random() < 0.08: scratches[r.integers(0, 3)] = (r.uniform(0, w), r.integers(10, 60))
        im = im.filter(ImageFilter.GaussianBlur(0.7))
        a = np.asarray(im, dtype=float)[..., None] / 255 * np.array([1.0, 0.97, 0.9])
        wr.add(a)
    wr.close()


def vhs(w, h, seed=3, dur=4):
    r = np.random.default_rng(seed); n = int(dur * FPS)
    wr = Writer(OUT / "vhs_glitch" / "vhs_tracking_scanlines_SCREEN.mp4", w, h, crf=22)
    scan = (np.arange(h) % 4 < 1).astype(float)[:, None] * 0.10
    band_y = r.uniform(0, h)
    for i in range(n):
        f = np.zeros((h, w, 3))
        f += scan[..., None]
        band_y = (band_y + h / (FPS * 2.5)) % h
        yy = np.arange(h)[:, None]
        band = np.exp(-((yy - band_y) / (h * 0.015)) ** 2)
        noise = r.random((h, w // 8)).repeat(8, 1)[:, :w]
        f += (band * noise * 0.55)[..., None]
        if r.random() < 0.12:  # tracking tear
            y0 = int(r.uniform(0, h - 40)); hh = int(r.uniform(4, 30))
            f[y0:y0 + hh] += r.random((hh, 1, 3)) * 0.35
        f[..., 0] *= 1.05; f[..., 2] *= 1.1
        wr.add(f)
    wr.close()


def rgb_glitch_burst(w, h, seed=4, dur=1.0):
    r = np.random.default_rng(seed); n = int(dur * FPS)
    wr = Writer(OUT / "vhs_glitch" / "rgb_glitch_burst_1s_SCREEN.mp4", w, h, crf=20)
    for i in range(n):
        f = np.zeros((h, w, 3)); k = np.sin(np.pi * i / n)
        for _ in range(int(r.integers(3, 12) * k) + 1):
            y0 = int(r.uniform(0, h)); hh = int(r.uniform(6, h * 0.08)); x0 = int(r.uniform(-w * .2, w * .8))
            ww = int(r.uniform(w * 0.2, w)); ch = r.integers(0, 3)
            f[y0:y0 + hh, max(0, x0):x0 + ww, ch] = r.uniform(0.4, 1)
        wr.add(f * k)
    wr.close()


def flash(w, h, name, dur, color=(1, 1, 1), shape="spike"):
    n = int(dur * FPS); wr = Writer(OUT / "flash" / f"{name}_SCREEN.mp4", w, h)
    for i in range(n):
        t = i / (n - 1)
        a = np.exp(-((t - 0.3) / 0.12) ** 2) if shape == "spike" else np.sin(np.pi * t) ** 2
        wr.add(np.ones((h, w, 3)) * np.array(color) * a)
    wr.close()


def film_burn(w, h, seed=5, dur=1.6):
    r = np.random.default_rng(seed); n = int(dur * FPS)
    base = lowfreq(h // 4, w // 4, 3, seed, 4)
    wr = Writer(OUT / "flash" / "film_burn_transition_1.6s_SCREEN.mp4", w, h)
    for i in range(n):
        t = i / (n - 1); thr = 1.1 - 1.5 * np.sin(np.pi * t)
        m = smoothstep((base - thr) * 4 + 0.5)
        hot = smoothstep((base - thr) * 4 - 0.4)
        col = m[..., None] * np.array([1.0, 0.45, 0.08]) + hot[..., None] * np.array([0.0, 0.5, 0.75])
        big = np.asarray(Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
        wr.add(big)
    wr.close()


def lens_flare(w, h, seed=6, dur=3):
    n = int(dur * FPS); wr = Writer(OUT / "flares_rays" / "anamorphic_flare_sweep_3s_SCREEN.mp4", w, h)
    yy, xx = np.mgrid[0:h // 2, 0:w // 2].astype(float) * 2
    for i in range(n):
        t = i / (n - 1); cx = -0.2 * w + 1.4 * w * t; cy = h * 0.38
        env = np.sin(np.pi * t)
        dx, dy = (xx - cx) / w, (yy - cy) / h
        core = np.exp(-(dx ** 2 + dy ** 2) / 0.0006)
        streak = np.exp(-(dy ** 2) / 0.00004) * np.exp(-np.abs(dx) / 0.35)
        halo = np.exp(-((np.sqrt(dx ** 2 + dy ** 2) - 0.08) ** 2) / 0.0002) * 0.25
        f = core[..., None] * np.array([1, 0.95, 0.85]) + streak[..., None] * np.array([0.35, 0.6, 1.0]) + halo[..., None] * np.array([0.6, 0.4, 1])
        f = np.asarray(Image.fromarray(np.clip(f * env * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
        wr.add(f)
    wr.close()


def light_rays(w, h, seed=7, dur=6):
    n = int(dur * FPS); r = np.random.default_rng(seed)
    sw, sh = w // 3, h // 3
    yy, xx = np.mgrid[0:sh, 0:sw].astype(float)
    ox, oy = sw * 0.85, -sh * 0.1
    ang = np.arctan2(yy - oy, xx - ox); dist = np.hypot(xx - ox, yy - oy) / max(sw, sh)
    freqs = r.uniform(8, 40, 6); phases = r.uniform(0, 6, 6)
    wr = Writer(OUT / "flares_rays" / "god_rays_top_right_SCREEN.mp4", w, h)
    for i in range(n):
        t = i / n
        rays = sum(np.clip(np.sin(ang * f + p + 0.6 * np.sin(2 * np.pi * t + k)), 0, 1) ** 6 for k, (f, p) in enumerate(zip(freqs, phases)))
        f = rays / 3 * np.exp(-dist * 1.6) * (0.8 + 0.2 * np.sin(2 * np.pi * t))
        f = f[..., None] * np.array([1.0, 0.9, 0.7])
        wr.add(np.asarray(Image.fromarray(np.clip(f * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255)
    wr.close()


def smoke(w, h, seed=8, dur=8):
    """drifting fog/smoke wisps (domain-warped value noise)."""
    n = int(dur * FPS); sw, sh = w // 6, h // 6
    A = lowfreq(sh * 2, sw * 2, 4, seed, 4); B = lowfreq(sh * 2, sw * 2, 3, seed + 1, 3)
    wr = Writer(OUT / "smoke" / "smoke_fog_drift_SCREEN.mp4", w, h, crf=22)
    for i in range(n):
        t = i / n
        ox = int(t * sw * 0.9); oy = int(sh * 0.6 - t * sh * 0.4)
        a = A[oy:oy + sh, ox:ox + sw]; b = B[sh // 2:sh // 2 + sh, sw - ox // 2 - 1:2 * sw - ox // 2 - 1][:sh, :sw]
        v = smoothstep((a * 0.7 + b * 0.5 - 0.55) * 2.2) * (0.5 + 0.5 * np.linspace(0.2, 1, sh)[:, None])
        v *= np.sin(np.pi * t) ** 0.3 if False else 1
        f = v[..., None] * np.array([0.85, 0.87, 0.9])
        wr.add(np.asarray(Image.fromarray(np.clip(f * 255, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float) / 255)
    wr.close()


def particles(w, h, seed=9, dur=8):
    """floating dust motes in a light beam"""
    r = np.random.default_rng(seed); n = int(dur * FPS); P = 140
    pos = r.random((P, 2)) * [w, h]; vel = r.normal(0, 1, (P, 2)) * [6, 4] + [4, -3]
    size = r.uniform(1, 4.5, P); bright = r.uniform(0.3, 1, P); phase = r.uniform(0, 6, P)
    wr = Writer(OUT / "dust_scratches" / "floating_dust_particles_SCREEN.mp4", w, h, crf=22)
    for i in range(n):
        im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        pos += vel / FPS * 3; pos %= [w, h]
        for (x, y), s, b, ph in zip(pos, size, bright, phase):
            v = int(255 * b * (0.6 + 0.4 * np.sin(i / 12 + ph)))
            d.ellipse([x, y, x + s, y + s], fill=v)
        im = im.filter(ImageFilter.GaussianBlur(1.2))
        a = np.asarray(im, dtype=float)[..., None] / 255 * np.array([1, 0.95, 0.85])
        wr.add(a)
    wr.close()


# ------------------------------------------------------------------ stills with alpha
def vignette_png(w, h, strength, name):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    a = smoothstep((d - 0.35) / 0.65) ** 1.3 * strength
    img = np.zeros((h, w, 4), np.uint8); img[..., 3] = (a * 255).astype(np.uint8)
    p = OUT / "vignettes" / f"{name}_{w}x{h}.png"; p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img, "RGBA").save(p); print("wrote", p.relative_to(STUDIO))


def frames(w, h):
    d = OUT / "frames"; d.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(STUDIO / "06_FONTS/english/robotocondensed/RobotoCondensed-Variable.ttf"), int(w * 0.035))
    # camera viewfinder / REC
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    m, L, lw = int(w * 0.06), int(w * 0.09), max(3, w // 300)
    for (x, y, sx, sy) in [(m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)]:
        dr.line([(x, y), (x + sx * L, y)], fill="white", width=lw); dr.line([(x, y), (x, y + sy * L)], fill="white", width=lw)
    dr.ellipse([m + L * 0.2, m + L * 0.5, m + L * 0.2 + w * 0.03, m + L * 0.5 + w * 0.03], fill=(230, 30, 30, 255))
    dr.text((m + L * 0.2 + w * 0.045, m + L * 0.45), "REC", fill="white", font=font)
    cx, cy, c = w / 2, h / 2, w * 0.03
    dr.line([(cx - c, cy), (cx + c, cy)], fill=(255, 255, 255, 200), width=2); dr.line([(cx, cy - c), (cx, cy + c)], fill=(255, 255, 255, 200), width=2)
    im.save(d / f"camera_viewfinder_REC_{w}x{h}.png")
    # film strip borders (sprocket holes)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    bw = int(min(w, h) * 0.07)
    vertical = h > w
    if vertical:
        dr.rectangle([0, 0, bw, h], fill=(12, 12, 12, 255)); dr.rectangle([w - bw, 0, w, h], fill=(12, 12, 12, 255))
        step = int(bw * 1.1)
        for y in range(step // 3, h, step):
            for x0 in (bw * 0.28, w - bw * 0.72):
                dr.rounded_rectangle([x0, y, x0 + bw * 0.44, y + bw * 0.6], radius=bw * 0.08, fill=(0, 0, 0, 0))
    else:
        dr.rectangle([0, 0, w, bw], fill=(12, 12, 12, 255)); dr.rectangle([0, h - bw, w, h], fill=(12, 12, 12, 255))
        step = int(bw * 1.1)
        for x in range(step // 3, w, step):
            for y0 in (bw * 0.28, h - bw * 0.72):
                dr.rounded_rectangle([x, y0, x + bw * 0.6, y0 + bw * 0.44], radius=bw * 0.08, fill=(0, 0, 0, 0))
    im.save(d / f"film_strip_border_{w}x{h}.png")
    # archive photo frame (white border + shadow) — place photo underneath in the hole
    pw, ph = int(w * 0.78), int(w * 0.78 * 1.15)
    im = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0)); sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([50, 50, pw + 50, ph + 50], fill=(0, 0, 0, 150)); sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(sh); dr = ImageDraw.Draw(im)
    dr.rectangle([30, 30, pw + 30, ph + 30], fill=(242, 236, 222, 255)); b = int(pw * 0.05)
    dr.rectangle([30 + b, 30 + b, pw + 30 - b, ph + 30 - int(b * 3.2)], fill=(0, 0, 0, 0))
    im.save(d / f"archive_photo_frame_polaroid.png")
    print("wrote frames in", d.relative_to(STUDIO))


JOBS = {
    "leak_warm": lambda w, h: light_leak(w, h, "light_leak_01_warm_amber", [(1, .55, .15), (1, .3, .05), (1, .8, .4)], 11),
    "leak_red": lambda w, h: light_leak(w, h, "light_leak_02_red_magenta", [(1, .15, .1), (.9, .1, .4), (1, .5, .2)], 12),
    "leak_gold": lambda w, h: light_leak(w, h, "light_leak_03_golden_hour", [(1, .75, .3), (1, .9, .6), (.9, .5, .1)], 13),
    "leak_cool": lambda w, h: light_leak(w, h, "light_leak_04_cool_teal", [(.2, .6, 1), (.4, .9, .9), (.6, .5, 1)], 14),
    "grain": lambda w, h: film_grain(w, h),
    "dust": dust_scratches, "particles": particles, "vhs": vhs, "glitch": rgb_glitch_burst,
    "flash_white": lambda w, h: flash(w, h, "flash_white_0.5s", 0.5),
    "flash_warm": lambda w, h: flash(w, h, "flash_warm_dip_0.8s", 0.8, (1, .85, .6), "dip"),
    "burn": film_burn, "flare": lens_flare, "rays": light_rays, "smoke": smoke,
    "vignette": lambda w, h: [vignette_png(w, h, s, n) for s, n in ((0.55, "vignette_soft"), (0.85, "vignette_cinematic_heavy"))],
    "frames": frames,
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); ap.add_argument("--landscape", action="store_true")
    a = ap.parse_args()
    w, h = (1920, 1080) if a.landscape else (1080, 1920)
    for k, fn in JOBS.items():
        if a.only and a.only not in k: continue
        fn(w, h)
