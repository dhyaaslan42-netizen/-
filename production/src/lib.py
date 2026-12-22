import numpy as np, cv2, math, functools, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.environ.get('SCR', '/tmp/claude-0/-home-user--/3c922239-e04b-5f78-8375-d9004f696977/scratchpad')
W, H = 1080, 1920
FPS = 30

# ---------------------------------------------------------------- easing / timing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eback(x, s=1.4):
    x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def env(t, a, b, fi=0.4, fo=0.4):
    """0..1 envelope: fade in from a, out ending at b"""
    if t < a or t > b: return 0.0
    return min(sstep(a, a + fi, t) if fi > 0 else 1.0, 1 - sstep(b - fo, b, t) if fo > 0 else 1.0)
def lerp(a, b, k): return a + (b - a) * k

# ---------------------------------------------------------------- 3D camera
class Cam:
    def __init__(self, pos=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, f=1300.0, cx=W / 2, cy=H / 2):
        self.pos = np.array(pos, np.float32); self.yaw = yaw; self.pitch = pitch; self.roll = roll
        self.f = f; self.cx = cx; self.cy = cy
        cy_, sy = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)
        Ry = np.array([[cy_, 0, -sy], [0, 1, 0], [sy, 0, cy_]], np.float32)
        Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], np.float32)
        Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]], np.float32)
        self.R = Rz @ Rx @ Ry

    def proj(self, P):
        P = np.asarray(P, np.float32).reshape(-1, 3)
        Q = (P - self.pos) @ self.R.T
        z = Q[:, 2]
        zs = np.maximum(z, 1e-3)
        u = self.cx + self.f * Q[:, 0] / zs
        v = self.cy - self.f * Q[:, 1] / zs
        return u, v, z

# ---------------------------------------------------------------- drawing helpers
def add_points(img, u, v, col, w=None, r=0):
    """additive splat of points into float img. col: (N,3) or (3,)"""
    h, wd = img.shape[:2]
    ui = np.round(u).astype(np.int32); vi = np.round(v).astype(np.int32)
    ok = (ui >= 0) & (ui < wd) & (vi >= 0) & (vi < h)
    if w is not None: ok &= w > 0.003
    ui, vi = ui[ok], vi[ok]
    col = np.asarray(col, np.float32)
    if col.ndim == 1: col = np.tile(col, (ok.sum(), 1))
    else: col = col[ok]
    if w is not None: col = col * w[ok][:, None]
    flat = img.reshape(-1, 3)
    np.add.at(flat, vi * wd + ui, col)

def blur(img, s):
    if s <= 0.3: return img
    return cv2.GaussianBlur(img, (0, 0), s)

def fastblur(img, s):
    """large blur via downscale"""
    if s < 4: return blur(img, s)
    k = int(min(8, max(2, s // 3)))
    h, w = img.shape[:2]
    sm = cv2.resize(img, (w // k, h // k), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), s / k)
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)

def bloom(emis, k=1.0):
    h, w = emis.shape[:2]
    a = cv2.resize(emis, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    b1 = cv2.GaussianBlur(a, (0, 0), 3)
    b2 = cv2.GaussianBlur(cv2.resize(a, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), 4)
    b = cv2.resize(b1, (w, h)) * 0.6 + cv2.resize(b2, (w, h)) * 0.7
    return emis + b * k

def vgrad(c0, c1, h=H, w=W, gamma=1.0):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None] ** gamma
    g = np.array(c0, np.float32) * (1 - y) + np.array(c1, np.float32) * y
    return np.broadcast_to(g, (h, w, 3)).copy()

@functools.lru_cache(maxsize=None)
def radial_sprite(n=256, p=2.0):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    r = np.sqrt(x * x + y * y)
    return (np.clip(1 - r, 0, 1) ** p).astype(np.float32)

def add_glow(img, x, y, rad, col, p=2.0):
    """additive radial glow"""
    rad = int(rad)
    if rad < 2: return
    spr = cv2.resize(radial_sprite(256, p), (2 * rad, 2 * rad))
    paste_add(img, spr[:, :, None] * np.array(col, np.float32), int(x) - rad, int(y) - rad)

def paste_add(img, spr, x0, y0):
    h, w = img.shape[:2]; sh, sw = spr.shape[:2]
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(w, x0 + sw), min(h, y0 + sh)
    if xa >= xb or ya >= yb: return
    img[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0]

def paste_over(img, rgba, x0, y0, a_mul=1.0):
    """rgba float sprite (premult False) alpha composite"""
    h, w = img.shape[:2]; sh, sw = rgba.shape[:2]
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(w, x0 + sw), min(h, y0 + sh)
    if xa >= xb or ya >= yb: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]
    a = s[:, :, 3:4] * a_mul
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + s[:, :, :3] * a

# ---------------------------------------------------------------- noise
@functools.lru_cache(maxsize=None)
def fog_tex(seed=0, w=540, h=960):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(5):
        n = 3 * 2 ** o
        r = rng.random((n * 2, n)).astype(np.float32)
        acc += cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp; amp *= 0.5
    acc /= tot
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    return np.hstack([acc, acc[:, ::-1]])  # mirrored => seamless scrolling

def fog_layer(t, seed, speed=20, col=(0.3, 0.5, 0.8), amt=0.3, ymask=None):
    tex = fog_tex(seed)
    off = int(t * speed) % 540
    f = np.hstack([tex, tex])[:, off:off + 540]
    f = cv2.resize(f, (W, H))
    f = np.clip((f - 0.35) * 1.8, 0, 1) ** 1.5
    if ymask is not None: f = f * ymask
    return f[:, :, None] * np.array(col, np.float32) * amt

@functools.lru_cache(maxsize=None)
def ray_noise(seed=1, n=720):
    rng = np.random.default_rng(seed)
    a = rng.random(n).astype(np.float32)
    a = cv2.GaussianBlur(a[None, :], (0, 0), 1.6)[0]
    return a

def god_rays(cx, cy, t, col, amt=1.0, falloff=900, seed=1, speed=0.02, sharp=3.0, scale=4):
    """volumetric light shafts radiating from (cx,cy) (output coords). Rendered at low res."""
    w, h = W // scale, H // scale
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = x - cx / scale; dy = y - cy / scale
    ang = (np.arctan2(dy, dx) / (2 * np.pi) + 0.5)
    r = np.sqrt(dx * dx + dy * dy) * scale
    nz = ray_noise(seed)
    n = len(nz)
    idx = ((ang + t * speed) * n) % n
    i0 = idx.astype(np.int32) % n; fr = idx - np.floor(idx)
    v = nz[i0] * (1 - fr) + nz[(i0 + 1) % n] * fr
    idx2 = ((ang * 2.0 - t * speed * 1.7) * n) % n
    i0 = idx2.astype(np.int32) % n
    v2 = nz[i0]
    v = (0.6 * v + 0.4 * v2) ** sharp * 3.0
    fall = np.exp(-r / falloff)
    core = np.exp(-r / (falloff * 0.15))
    out = (v * fall + core * 0.5)[:, :, None] * np.array(col, np.float32) * amt
    return cv2.resize(out, (W, H), interpolation=cv2.INTER_LINEAR)

# ---------------------------------------------------------------- fonts / text
FONTS = {
    'mont': S + '/fonts/Montserrat.ttf',
    'cairo': S + '/fonts/Cairo.ttf',
    'oswald': S + '/fonts/Oswald.ttf',
    'inter': S + '/fonts/Inter.ttf',
    'taj': S + '/fonts/Tajawal-ExtraBold.ttf',
    # Year of the Camel (HadiType). Not committed: put the .otf in $SCR/fonts yourself.
    'camel': S + '/fonts/TheYearofTheCamel-ExtraBold.otf',
}

@functools.lru_cache(maxsize=None)
def font(name, size, wght=None):
    f = ImageFont.truetype(FONTS[name], size, layout_engine=ImageFont.Layout.RAQM)
    if wght is not None:
        axes = f.get_variation_axes()
        vals = []
        for a in axes:
            nm = a['name'] if isinstance(a['name'], str) else a['name'].decode()
            if nm.lower().startswith('weight') or nm == 'wght': vals.append(wght)
            elif nm.lower().startswith('slant'): vals.append(0)
            else: vals.append(a.get('default', a['minimum']))
        f.set_variation_by_axes(vals)
    return f

def text_mask(text, fname, size, wght=None, rtl=False, tracking=0, pad=40, features=None):
    f = font(fname, size, wght)
    kw = dict(direction='rtl', language='ar') if rtl else {}
    if features: kw['features'] = list(features)
    if tracking and not rtl:
        # manual letter spacing
        widths = [f.getlength(c) for c in text]
        tw = int(sum(widths) + tracking * (len(text) - 1))
        asc, desc = f.getmetrics()
        im = Image.new('L', (tw + 2 * pad, asc + desc + 2 * pad), 0)
        d = ImageDraw.Draw(im); x = pad
        for c, cw in zip(text, widths):
            d.text((x, pad), c, font=f, fill=255); x += cw + tracking
    else:
        bb = f.getbbox(text, **kw)
        im = Image.new('L', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255, **kw)
    a = np.asarray(im, np.float32) / 255
    ys, xs = np.where(a > 0.01)
    a = a[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]
    return np.ascontiguousarray(a)

@functools.lru_cache(maxsize=None)
def text3d(text, fname='mont', size=200, wght=900, rtl=False, depth=26, ext=(0.0, 1.0),
           face_top=(0.97, 0.98, 1.0), face_bot=(0.55, 0.68, 0.85), side=(0.06, 0.12, 0.25),
           tracking=0, rim=(0.6, 0.85, 1.0)):
    """Extruded 3D text sprite. returns (rgba float32, facemask)"""
    m = text_mask(text, fname, size, wght, rtl, tracking, pad=30 + depth * 2)
    h, w = m.shape
    out = np.zeros((h, w, 4), np.float32)
    sd = np.array(side, np.float32)
    # extrusion layers back -> front
    for k in range(depth, 0, -1):
        dx, dy = ext[0] * k, ext[1] * k
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        lay = cv2.warpAffine(m, M, (w, h))
        shade = 0.35 + 0.65 * (1 - k / depth)
        c = sd * shade
        # edge highlight on extrusion silhouette
        a = lay[:, :, None]
        out[:, :, :3] = out[:, :, :3] * (1 - a) + c * a
        out[:, :, 3:] = np.maximum(out[:, :, 3:], a)
    # front face with vertical gradient
    ys, xs = np.where(m > 0.5)
    y0, y1 = ys.min(), ys.max()
    g = np.clip((np.arange(h, dtype=np.float32) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    face = np.array(face_top, np.float32) * (1 - g) + np.array(face_bot, np.float32) * g
    face = np.broadcast_to(face, (h, w, 3)).copy()
    # bevel: inner edge highlight
    er = cv2.erode(m, np.ones((5, 5), np.uint8))
    edge = np.clip(m - er, 0, 1)
    up = cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, 3]]), (w, h))
    toplight = np.clip(m - up, 0, 1)
    face = face * (1 - 0.25 * edge[:, :, None]) + np.array(rim, np.float32) * (toplight[:, :, None] * 0.9)
    a = m[:, :, None]
    out[:, :, :3] = out[:, :, :3] * (1 - a) + face * a
    out[:, :, 3:] = np.maximum(out[:, :, 3:], a)
    return out, m

@functools.lru_cache(maxsize=None)
def text_flat(text, fname='mont', size=40, wght=600, rtl=False, col=(1, 1, 1), tracking=0):
    m = text_mask(text, fname, size, wght, rtl, tracking, pad=6)
    out = np.zeros(m.shape + (4,), np.float32)
    out[:, :, :3] = col; out[:, :, 3] = m
    return out

@functools.lru_cache(maxsize=None)
def caption(text, size=108, fname='camel', max_w=W - 160, shadow=0.92):
    """White Arabic caption with long swash finals and a soft black shadow. rgba float32"""
    pad = 70
    kw = dict(rtl=True, pad=pad, features=('swsh',))
    m = text_mask(text, fname, size, **kw)
    if m.shape[1] - 2 * pad > max_w:
        m = text_mask(text, fname, int(size * max_w / (m.shape[1] - 2 * pad)), **kw)
    h, w = m.shape
    fat = cv2.dilate(m, np.ones((5, 5), np.uint8))
    keep = np.ones((h, w), np.float32)
    for sigma, gain, dy in ((16, 1.5, 6), (5, 1.7, 3)):  # wide soft layer, then tight dark one
        sh = cv2.warpAffine(cv2.GaussianBlur(fat, (0, 0), sigma), np.float32([[1, 0, 0], [0, 1, dy]]), (w, h))
        keep *= 1 - np.clip(sh * gain, 0, shadow)
    a = m + (1 - keep) * (1 - m)
    out = np.zeros((h, w, 4), np.float32)
    out[:, :, :3] = (m / np.maximum(a, 1e-6))[:, :, None]
    out[:, :, 3] = a
    return out

def draw_caption(img, text, t, a, b, cx=W / 2, cy=H * 0.70, fade=0.12, **kw):
    """show a caption between times a and b (seconds)"""
    al = env(t, a, b, fade, fade)
    if al > 0.003: draw_flat(img, caption(text, **kw), cx, cy, al)

def warp_sprite(rgba, cx, cy, scale=1.0, rot_y=0.0, rot_x=0.0, rot_z=0.0, persp=900.0):
    """Project a flat sprite rotated in 3D, centered at (cx,cy). Returns (patch, x0, y0)."""
    h, w = rgba.shape[:2]
    pts = np.float32([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]]) * scale
    cy_, sy = math.cos(rot_y), math.sin(rot_y); cx_, sx = math.cos(rot_x), math.sin(rot_x)
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], np.float32) @ \
        np.array([[1, 0, 0], [0, cx_, -sx], [0, sx, cx_]], np.float32) @ \
        np.array([[cy_, 0, sy], [0, 1, 0], [-sy, 0, cy_]], np.float32)
    P = pts @ R.T
    zz = persp + P[:, 2]
    dst = np.stack([P[:, 0] * persp / zz + cx, P[:, 1] * persp / zz + cy], 1).astype(np.float32)
    x0, y0 = int(math.floor(dst[:, 0].min())) - 2, int(math.floor(dst[:, 1].min())) - 2
    x1, y1 = int(math.ceil(dst[:, 0].max())) + 2, int(math.ceil(dst[:, 1].max())) + 2
    # clip to canvas region
    cx0, cy0 = max(x0, -50), max(y0, -50); cx1, cy1 = min(x1, W + 50), min(y1, H + 50)
    if cx1 <= cx0 or cy1 <= cy0: return None, 0, 0
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    Mx = cv2.getPerspectiveTransform(src, dst - np.float32([cx0, cy0]))
    patch = cv2.warpPerspective(rgba, Mx, (cx1 - cx0, cy1 - cy0), flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return patch, cx0, cy0

def draw_text3d(img, emis, spr, cx, cy, alpha=1.0, scale=1.0, rot_y=0.0, rot_x=0.0, rot_z=0.0,
                dof=0.0, glow_col=(0.3, 0.6, 1.0), glow=0.6, sweep=None, shadow=0.5):
    """composite a text3d sprite with glow, soft shadow, specular sweep and focus blur"""
    if alpha <= 0.003: return
    rgba, fm = spr
    rgba = rgba.copy()
    if sweep is not None:
        h, w = fm.shape
        xx = np.arange(w, dtype=np.float32)[None, :] + np.arange(h, dtype=np.float32)[:, None] * 0.5
        band = np.exp(-((xx - sweep * (w + h)) / (w * 0.06)) ** 2)
        rgba[:, :, :3] += (band * fm)[:, :, None] * 0.8
    patch, x0, y0 = warp_sprite(rgba, cx, cy, scale, rot_y, rot_x, rot_z)
    if patch is None: return
    if dof > 0.3: patch = blur(patch, dof)
    a = patch[:, :, 3:4] * alpha
    if shadow > 0:
        sh = fastblur(patch[:, :, 3:4].copy() if patch.shape[2] == 4 else a, 18 * scale + 4)
        if sh.ndim == 2: sh = sh[:, :, None]
        tmp = np.zeros((H, W, 1), np.float32)
        _place(tmp, sh * alpha * shadow, x0 + int(14 * scale), y0 + int(26 * scale))
        img *= (1 - tmp)
    _over(img, patch[:, :, :3], a, x0, y0)
    if glow > 0 and emis is not None:
        g = np.zeros((H, W, 1), np.float32)
        _place(g, a, x0, y0)
        emis += g * np.array(glow_col, np.float32) * glow

def _place(dst, src, x0, y0):
    h, w = dst.shape[:2]; sh, sw = src.shape[:2]
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(w, x0 + sw), min(h, y0 + sh)
    if xa >= xb or ya >= yb: return
    dst[ya:yb, xa:xb] = np.maximum(dst[ya:yb, xa:xb], src[ya - y0:yb - y0, xa - x0:xb - x0])

def _over(img, rgb, a, x0, y0):
    h, w = img.shape[:2]; sh, sw = rgb.shape[:2]
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(w, x0 + sw), min(h, y0 + sh)
    if xa >= xb or ya >= yb: return
    aa = a[ya - y0:yb - y0, xa - x0:xb - x0]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - aa) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * aa

def draw_flat(img, spr, cx, cy, alpha=1.0, anchor='c'):
    h, w = spr.shape[:2]
    if anchor == 'c': x0, y0 = int(cx - w / 2), int(cy - h / 2)
    elif anchor == 'l': x0, y0 = int(cx), int(cy - h / 2)
    else: x0, y0 = int(cx - w), int(cy - h / 2)
    _over(img, spr[:, :, :3], spr[:, :, 3:4] * alpha, x0, y0)
    return w
