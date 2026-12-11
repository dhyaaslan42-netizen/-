"""Rendering engine for the Messi Part 1 reel: plates, camera moves, grading, film texture, captions."""
import numpy as np, cv2, os, json, math, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = '/home/user/messi'
W, H, FPS = 1080, 1920, 30
FONT_AR = f'{ROOT}/assets/fonts/Cairo.ttf'
FONT_KUFI = f'{ROOT}/assets/fonts/NotoKufiArabic.ttf'
FONT_LAT = f'{ROOT}/assets/fonts/Oswald.ttf'
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x):
    if b == a: return float(x >= a)
    t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)
def eio(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k

# ------------------------------------------------------------------ fonts
@functools.lru_cache(None)
def font(path, size, var=None):
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    if var: f.set_variation_by_name(var)
    return f

# ------------------------------------------------------------------ grading
def to_f(img): return np.asarray(img.convert('RGB'), np.float32) / 255.0

def grade(a, mode='doc', strength=1.0):
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    if mode in ('bw', 'archive'):
        b = lum[..., None].repeat(3, 2)
        tint = np.array([1.06, 1.0, 0.88], np.float32) if mode == 'archive' else np.array([1.02, 1.0, 0.96], np.float32)
        b = b * tint
        b = np.clip((b - 0.5) * 1.18 + 0.5, 0, 1)
        out = b
    else:
        sat = {'doc': 0.62, 'warm': 0.78, 'cold': 0.5, 'hero': 0.85}[mode]
        out = lum[..., None] + (a - lum[..., None]) * sat
        # split toning: teal shadows, warm highlights
        sh = (1 - lum)[..., None] ** 2; hi = lum[..., None] ** 2
        teal = np.array([-0.035, 0.01, 0.045], np.float32); warm = np.array([0.05, 0.02, -0.04], np.float32)
        if mode == 'cold': warm = np.array([0.0, 0.01, 0.03], np.float32)
        if mode == 'warm': warm = np.array([0.08, 0.035, -0.05], np.float32)
        out = out + sh * teal + hi * warm
        out = np.clip((out - 0.5) * 1.12 + 0.5, 0, 1)
    # filmic toe/shoulder, lowered overall exposure for a dark documentary look
    out = out * 0.86
    out = out ** 1.08
    out = np.clip(out + 0.012, 0, 1)
    return a + (out - a) * strength

def vignette_map(w=W, h=H, k=0.55, p=2.2):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2 * 0.85)
    return (1 - k * np.clip(r / 1.25, 0, 1) ** p)[..., None].astype(np.float32)
VIG = vignette_map()

# ------------------------------------------------------------------ plates
PLATE_CACHE = {}
def plate(path, mode='fill', g='doc', crop=None, maxz=1.45, bg_dark=0.32, fg_w=None):
    """Return a graded float plate sized to cover the canvas at zoom up to maxz.
    fill: cover crop. fit: sharp image over a blurred, darkened copy (for landscape photos)."""
    key = (path, mode, g, crop, maxz, bg_dark, fg_w)
    if key in PLATE_CACHE: return PLATE_CACHE[key]
    im = Image.open(path).convert('RGB')
    if crop: im = im.crop(tuple(int(c * s) for c, s in zip(crop, (im.width, im.height, im.width, im.height))))
    PW, PH = int(W * maxz), int(H * maxz)
    if mode == 'fill':
        s = max(PW / im.width, PH / im.height)
        im2 = im.resize((max(PW, int(im.width * s + 0.5)), max(PH, int(im.height * s + 0.5))), Image.LANCZOS)
        a = to_f(im2)
    else:
        s = max(PW / im.width, PH / im.height)
        bg = im.resize((int(im.width * s) + 2, int(im.height * s) + 2), Image.BILINEAR)
        bg = bg.crop(((bg.width - PW) // 2, (bg.height - PH) // 2, (bg.width - PW) // 2 + PW, (bg.height - PH) // 2 + PH))
        bg = bg.filter(ImageFilter.GaussianBlur(40))
        a = to_f(bg) * bg_dark
        fw = int(PW * (fg_w or 1.0)); fs = fw / im.width
        fg = to_f(im.resize((fw, int(im.height * fs)), Image.LANCZOS))
        fh = fg.shape[0]
        y0 = (PH - fh) // 2; x0 = (PW - fw) // 2
        # soft feathered edges on the foreground
        m = np.ones((fh, fw), np.float32)
        fe = int(min(fh, fw) * 0.06)
        ramp = np.linspace(0, 1, fe, dtype=np.float32) ** 1.5
        m[:fe] *= ramp[:, None]; m[-fe:] *= ramp[::-1, None]
        if fw < PW: m[:, :fe] *= ramp[None]; m[:, -fe:] *= ramp[None, ::-1]
        ys, xs = max(0, y0), max(0, x0)
        fy, fx = ys - y0, xs - x0
        hh, ww = min(fh - fy, PH - ys), min(fw - fx, PW - xs)
        mm = m[fy:fy + hh, fx:fx + ww, None]
        a[ys:ys + hh, xs:xs + ww] = a[ys:ys + hh, xs:xs + ww] * (1 - mm) + fg[fy:fy + hh, fx:fx + ww] * mm
    a = grade(a, g)
    PLATE_CACHE[key] = a
    return a

def camera(a, z, fx, fy, rot=0.0, jitter=(0, 0)):
    """Crop plate `a` with zoom z (1 = plate covers canvas at its minimum), focus (fx, fy) in 0..1."""
    PH, PW = a.shape[:2]
    base = max(W / PW, H / PH)
    s = base * z
    vw, vh = W / s, H / s
    cx = clamp(fx * PW, vw / 2, PW - vw / 2); cy = clamp(fy * PH, vh / 2, PH - vh / 2)
    c, si = math.cos(rot) * s, math.sin(rot) * s
    M = np.array([[c, -si, W / 2 - (c * cx - si * cy) + jitter[0]], [si, c, H / 2 - (si * cx + c * cy) + jitter[1]]], np.float32)
    return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# ------------------------------------------------------------------ film texture
GRAIN = [cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.7) for _ in range(10)]
def film(img, fi, amount=0.045, flicker=0.0, dust=0.0, t=0.0):
    g = cv2.resize(GRAIN[fi % len(GRAIN)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    lum = img.mean(2, keepdims=True)
    img = img + g * amount * (0.35 + 0.65 * np.sqrt(np.clip(lum, 0, 1)))
    if flicker: img = img * (1 + flicker * (0.5 * math.sin(t * 37.0) + 0.5 * math.sin(t * 23.3 + 1.3)) * 0.5)
    if dust > 0:
        r = np.random.default_rng(fi * 7919)
        ov = np.zeros((H, W), np.float32)
        for _ in range(int(r.poisson(dust * 6))):
            x, y = int(r.uniform(0, W)), int(r.uniform(0, H))
            cv2.circle(ov, (x, y), int(r.uniform(1, 3.5)), float(r.uniform(0.3, 0.9)), -1, cv2.LINE_AA)
        if r.random() < dust * 0.6:  # vertical scratch
            x = int(r.uniform(80, W - 80))
            cv2.line(ov, (x, 0), (x + int(r.uniform(-30, 30)), H), float(r.uniform(0.15, 0.4)), 1, cv2.LINE_AA)
        img = img + cv2.GaussianBlur(ov, (0, 0), 0.8)[..., None] * 0.35
    return img

# ------------------------------------------------------------------ text helpers
def text_layer(txt, size, fpath=FONT_AR, var='Black', fill=(255, 255, 255), shadow=0.75, blur=10, pad=60, ar=True, spacing=0, stroke=0):
    """Render a single text run to an RGBA float array (premultiplied-ready), with a soft shadow."""
    f = font(fpath, size, var)
    kw = dict(direction='rtl', language='ar') if ar else {}
    l, t, r, b = f.getbbox(txt, **kw)
    w, h = r - l + pad * 2, b - t + pad * 2
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), txt, font=f, fill=255, **kw)
    m = np.asarray(im, np.float32) / 255
    sh = cv2.GaussianBlur(m, (0, 0), blur) * shadow
    sh = np.roll(sh, 4, 0)
    col = np.array(fill, np.float32) / 255
    return dict(m=m, sh=sh, col=col, w=w, h=h, pad=pad, ink=(r - l, b - t))

def blit_text(img, tl, cx, cy, alpha=1.0, scale=1.0, col=None, glow=0.0):
    m, sh = tl['m'], tl['sh']
    if scale != 1.0:
        m = cv2.resize(m, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        sh = cv2.resize(sh, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = m.shape
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + w), min(H, y0 + h)
    if xe <= xs or ye <= ys: return
    mm = m[ys - y0:ye - y0, xs - x0:xe - x0, None] * alpha
    ss = sh[ys - y0:ye - y0, xs - x0:xe - x0, None] * alpha
    reg = img[ys:ye, xs:xe]
    reg *= (1 - ss)
    c = tl['col'] if col is None else np.asarray(col, np.float32)
    if glow > 0:
        gl = cv2.GaussianBlur(mm[..., 0], (0, 0), 14)[..., None] * glow
        reg += gl * c
    reg[:] = reg * (1 - mm) + c * mm

def paste_rgba(img, rgba, x0, y0, alpha=1.0):
    h, w = rgba.shape[:2]
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + w), min(H, y0 + h)
    if xe <= xs or ye <= ys: return
    s = rgba[ys - y0:ye - y0, xs - x0:xe - x0]
    a = s[..., 3:4] * alpha
    img[ys:ye, xs:xe] = img[ys:ye, xs:xe] * (1 - a) + s[..., :3] * a
