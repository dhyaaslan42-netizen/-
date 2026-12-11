"""Shared helpers for the Al-Wehdat Part 1 reel: timing, image ops, typography."""
import math, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = "/home/user/-/wehdat_part1"
FONT = f"{ROOT}/05_graphics/fonts/Cairo.ttf"

# brand colours (RGB 0..1)
GREEN = np.array([0.0, 0.55, 0.27], np.float32)      # deep Wehdat green
GREEN_LT = np.array([0.16, 0.78, 0.42], np.float32)  # readable green on dark
RED = np.array([0.89, 0.11, 0.14], np.float32)
WHITE = np.array([1, 1, 1], np.float32)


# ------------------------------------------------------------------ timing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lin(a, b, t):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)

def sstep(a, b, t):
    k = lin(a, b, t); return k * k * (3 - 2 * k)

def eout(k, p=3):
    k = clamp(k); return 1 - (1 - k) ** p

def eio(k):
    k = clamp(k); return k * k * (3 - 2 * k)

def eback(k, s=1.7):
    k = clamp(k) - 1; return k * k * ((s + 1) * k + s) + 1

def lerp(a, b, k):
    return a + (b - a) * k


# ------------------------------------------------------------------ image io
def load(path):
    im = Image.open(path).convert("RGB")
    return np.asarray(im).astype(np.float32) / 255.0

def to_u8(f):
    return (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)

def luma(f):
    return f[..., 0] * 0.2126 + f[..., 1] * 0.7152 + f[..., 2] * 0.0722

def desat(f, amt=1.0):
    l = luma(f)[..., None]
    return f * (1 - amt) + l * amt

def grade(f, contrast=1.0, sat=1.0, bright=0.0, gamma=1.0, tint=(1, 1, 1)):
    if sat != 1.0:
        l = luma(f)[..., None]; f = l + (f - l) * sat
    if contrast != 1.0:
        f = (f - 0.5) * contrast + 0.5
    if gamma != 1.0:
        f = np.clip(f, 0, 1) ** gamma
    f = f * np.asarray(tint, np.float32) + bright
    return np.clip(f, 0, 1)

def scurve(f, k=0.12):
    f = np.clip(f, 0, 1)
    return f + k * (f - f * f) * (2 * f - 1) * -2.0 * -1  # gentle S

def blur(f, s):
    if s < 0.3: return f
    return cv2.GaussianBlur(f, (0, 0), s)

def sharpen(f, amt=0.35, s=1.2):
    return np.clip(f + amt * (f - cv2.GaussianBlur(f, (0, 0), s)), 0, 1)

@functools.lru_cache(None)
def vignette_mask(strength=0.55, power=2.2):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    v = 1 - strength * np.clip(d, 0, 1.4) ** power / 1.4 ** power * 1.4
    return np.clip(v, 0, 1)[..., None].astype(np.float32)

def vignette(f, strength=0.55):
    return f * vignette_mask(round(strength, 2))

_rng = np.random.default_rng(1956)
_GRAIN = [cv2.resize(_rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H),
                     interpolation=cv2.INTER_LINEAR) for _ in range(12)]

def grain(f, amt, i):
    g = _GRAIN[i % len(_GRAIN)][..., None]
    # grain strongest in mid-tones (film-like)
    l = luma(f)[..., None]
    return np.clip(f + g * amt * (0.35 + 1.3 * l * (1 - l)), 0, 1)

def dust(f, i, n=6, seed=0):
    """sparse film dust / scratches for archive shots"""
    r = np.random.default_rng(i * 7 + seed)
    out = f.copy()
    for _ in range(r.integers(0, n)):
        x, y = int(r.integers(0, W)), int(r.integers(0, H))
        rad = int(r.integers(1, 4)); val = float(r.uniform(-0.35, 0.35))
        cv2.circle(out, (x, y), rad, tuple([float(np.clip(out[y, x, c] + val, 0, 1)) for c in range(3)]), -1, cv2.LINE_AA)
    if r.random() < 0.18:
        x = int(r.integers(80, W - 80))
        cv2.line(out, (x, 0), (x + int(r.integers(-30, 30)), H), (0.85, 0.85, 0.85), 1, cv2.LINE_AA)
    return out


# ------------------------------------------------------------------ framing
def view(img, scale=1.0, cx=0.5, cy=0.5, rot=0.0, persp=0.0, out=(W, H), border=cv2.BORDER_REFLECT):
    """Cover-fit img into out frame, zoomed by scale around image point (cx,cy).
    persp>0 enlarges the bottom more than the top (ground-plane 2.5D parallax)."""
    ow, oh = out
    ih, iw = img.shape[:2]
    s = max(ow / iw, oh / ih) * scale
    # keep the frame inside the image
    hw, hh = ow / (2 * s), oh / (2 * s)
    px = clamp(cx * iw, hw, iw - hw) if iw > 2 * hw else iw / 2
    py = clamp(cy * ih, hh, ih - hh) if ih > 2 * hh else ih / 2
    if persp == 0.0 and rot == 0.0:
        M = np.float32([[s, 0, ow / 2 - s * px], [0, s, oh / 2 - s * py]])
        return cv2.warpAffine(img, M, (ow, oh), flags=cv2.INTER_CUBIC, borderMode=border)
    yy, xx = np.mgrid[0:oh, 0:ow].astype(np.float32)
    ny = (yy - oh / 2) / oh
    sl = s * (1 + persp * ny)                   # local scale per row
    c, sn = math.cos(rot), math.sin(rot)
    dx, dy = xx - ow / 2, yy - oh / 2
    rx, ry = c * dx + sn * dy, -sn * dx + c * dy
    mx = px + rx / sl
    my = py + ry / sl
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=border)

def place(dst, src, x, y, alpha=1.0, mask=None):
    """alpha-composite src (h,w,3) with optional mask (h,w) at top-left x,y"""
    h, w = src.shape[:2]
    x0, y0 = max(int(round(x)), 0), max(int(round(y)), 0)
    x1, y1 = min(int(round(x)) + w, dst.shape[1]), min(int(round(y)) + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return dst
    sx, sy = x0 - int(round(x)), y0 - int(round(y))
    s = src[sy:sy + y1 - y0, sx:sx + x1 - x0]
    a = alpha if mask is None else mask[sy:sy + y1 - y0, sx:sx + x1 - x0, None] * alpha
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s * a
    return dst

def dir_blur(f, length, angle_deg=0.0):
    if length < 2: return f
    k = np.zeros((int(length) | 1, int(length) | 1), np.float32)
    k[k.shape[0] // 2, :] = 1
    M = cv2.getRotationMatrix2D((k.shape[1] / 2 - 0.5, k.shape[0] / 2 - 0.5), angle_deg, 1)
    k = cv2.warpAffine(k, M, k.shape[::-1]); k /= k.sum()
    return cv2.filter2D(f, -1, k)

def zoom_blur(f, amount, cx=W / 2, cy=H / 2, steps=6):
    if amount < 0.004: return f
    acc = f.copy()
    for i in range(1, steps):
        s = 1 + amount * i / steps
        M = np.float32([[s, 0, cx - s * cx], [0, s, cy - s * cy]])
        acc += cv2.warpAffine(f, M, (f.shape[1], f.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / steps

def light_leak(f, amt, warm=(1.0, 0.55, 0.25), cx=0.85, cy=0.2, rad=0.9):
    if amt <= 0.002: return f
    y, x = np.ogrid[0:H, 0:W]
    d = np.sqrt(((x / W - cx) / rad) ** 2 + ((y / H - cy) / (rad * 1.2)) ** 2)
    g = np.clip(1 - d, 0, 1) ** 2
    return np.clip(f + g[..., None] * np.asarray(warm, np.float32) * amt, 0, 1)

def flash(f, amt, col=(1, 1, 1)):
    if amt <= 0.002: return f
    return np.clip(f + (1 - f) * amt * np.asarray(col, np.float32), 0, 1)


# ------------------------------------------------------------------ typography
def _font(size, weight):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([weight, 0])
    return f

@functools.lru_cache(None)
def text_sprite(text, size, weight=900, color=(1, 1, 1), extrude=None, ext_depth=0,
                shadow=0.75, glow=None, stroke=0):
    """Render one line of Arabic text to (rgb, alpha) float arrays incl. soft shadow.
    extrude: rgb colour of a stepped 3D extrusion (down-right)."""
    f = _font(size, weight)
    pad = int(size * 0.55) + ext_depth
    l, t, r, b = f.getbbox(text, direction="rtl", language="ar")
    w, h = r - l + 2 * pad, b - t + 2 * pad
    ox, oy = pad - l, pad - t
    def layer(col, dx=0, dy=0, sw=0):
        im = Image.new("L", (w, h), 0)
        ImageDraw.Draw(im).text((ox + dx, oy + dy), text, font=f, fill=255, direction="rtl",
                                language="ar", stroke_width=sw, stroke_fill=255)
        return np.asarray(im).astype(np.float32) / 255.0
    main = layer(None, sw=stroke)
    rgb = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32)
    # shadow (no box: soft drop shadow only, for readability)
    if shadow:
        sh = cv2.GaussianBlur(layer(None, int(size * .04), int(size * .06), sw=int(size * .03)), (0, 0), size * 0.09)
        a = np.maximum(a, sh * shadow)
    if glow is not None:
        gl = cv2.GaussianBlur(main, (0, 0), size * 0.18) * 0.9
        rgb = rgb * (1 - gl[..., None]) + np.asarray(glow, np.float32) * gl[..., None]
        a = np.maximum(a, gl)
    if extrude is not None:
        for d in range(ext_depth, 0, -1):
            m = layer(None, d, d)
            rgb = rgb * (1 - m[..., None]) + np.asarray(extrude, np.float32) * (0.75 + 0.25 * (1 - d / ext_depth)) * m[..., None]
            a = np.maximum(a, m)
    rgb = rgb * (1 - main[..., None]) + np.asarray(color, np.float32) * main[..., None]
    a = np.maximum(a, main)
    return rgb, a

def draw_text(dst, sprite, cx, cy, alpha=1.0, scale=1.0, blur_px=0.0, anchor="c"):
    rgb, a = sprite
    if alpha <= 0.003: return dst
    if scale != 1.0:
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
        a = cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    if blur_px > 0.3:
        rgb = cv2.GaussianBlur(rgb, (0, 0), blur_px); a = cv2.GaussianBlur(a, (0, 0), blur_px)
    h, w = a.shape
    x = cx - w / 2 if anchor == "c" else (cx - w if anchor == "r" else cx)
    return place(dst, rgb, x, cy - h / 2, alpha, np.clip(a, 0, 1))

def sprite_w(sprite):
    return sprite[1].shape[1]
