"""Generated cinematic plates for scenes without a downloadable photo (pitch, city, syringe, factory, napkin, doors)."""
import numpy as np, cv2, math, os
from PIL import Image
OUT = '/home/user/messi/assets/gen'; os.makedirs(OUT, exist_ok=True)
PW, PH = 1404, 2496
R = np.random.default_rng(11)

def fbm(h, w, oct=6, base=4, seed=0):
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        n = base * 2 ** o
        g = r.normal(0, 1, (n + 1, int(n * w / h) + 2)).astype(np.float32)
        acc += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= 0.55
    acc /= tot; return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)

def vgrad(top, bot, h=PH, w=PW, gamma=1.0):
    k = (np.linspace(0, 1, h, dtype=np.float32) ** gamma)[:, None, None]
    return np.broadcast_to(np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k, (h, w, 3)).copy()

def glow(mask, s): return cv2.GaussianBlur(mask, (0, 0), s)

def bloom(img, k=0.6):
    br = np.clip(img - 0.7, 0, None)
    return img + (glow(br, 8) * 0.6 + glow(br, 30) * 0.8 + glow(br, 80) * 0.6) * k

def save(name, img):
    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/{name}.png'); print('saved', name)

# ------------------------------------------------------------------ football (truncated icosahedron)
def ico_dirs():
    p = (1 + 5 ** 0.5) / 2
    v = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    v = np.array(v, np.float32); v /= np.linalg.norm(v, axis=1, keepdims=True)
    faces = []
    for i in range(12):
        for j in range(i + 1, 12):
            for k in range(j + 1, 12):
                if all(np.dot(v[a], v[b]) > 0.4 for a, b in ((i, j), (j, k), (i, k))): faces.append(v[i] + v[j] + v[k])
    f = np.array(faces, np.float32); f /= np.linalg.norm(f, axis=1, keepdims=True)
    return v, f

def ball(size, rot=(0.4, 0.7, 0.2), vintage=False):
    pent, hexa = ico_dirs()
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x = (xx - size / 2) / (size / 2); y = -(yy - size / 2) / (size / 2)
    rr = x * x + y * y; inside = rr < 1
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    N = np.stack([x, y, z], -1)
    a, b, c = rot
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    Rm = (Rx @ Ry @ Rz).astype(np.float32)
    Nr = N @ Rm.T
    dp = Nr @ pent.T; dh = Nr @ hexa.T
    allc = np.concatenate([dp, dh], -1)
    srt = np.sort(allc, -1)
    seam = np.clip(1 - (srt[..., -1] - srt[..., -2]) / 0.018, 0, 1)
    is_p = dp.max(-1) >= dh.max(-1)
    if vintage:
        base = np.where(is_p[..., None], np.array([0.36, 0.2, 0.1]), np.array([0.46, 0.27, 0.13])).astype(np.float32)
    else:
        base = np.where(is_p[..., None], np.array([0.05, 0.05, 0.055]), np.array([0.9, 0.9, 0.88])).astype(np.float32)
    L = np.array([-0.35, 0.75, 0.55], np.float32); L /= np.linalg.norm(L)
    lam = np.clip(N @ L, 0, 1)
    spec = np.clip(N @ (L + np.array([0, 0, 1])) / np.linalg.norm(L + np.array([0, 0, 1])), 0, 1) ** 40
    rim = (1 - z) ** 3
    col = base * (0.12 + 0.95 * lam[..., None]) * (1 - 0.75 * seam[..., None])
    col += spec[..., None] * (0.5 if not vintage else 0.25) + rim[..., None] * np.array([0.25, 0.3, 0.4]) * 0.5
    a = np.clip((1 - np.sqrt(rr)) * size / 2, 0, 1) * inside
    return col.astype(np.float32), a.astype(np.float32)

def paste(img, col, a, x0, y0):
    h, w = a.shape; img[y0:y0 + h, x0:x0 + w] = img[y0:y0 + h, x0:x0 + w] * (1 - a[..., None]) + col * a[..., None]

# ------------------------------------------------------------------ 1. night pitch under floodlights
def pitch(name, banner=((0.8, 0.1, 0.1), (0.05, 0.05, 0.05)), vintage=True, seed=1):
    r = np.random.default_rng(seed)
    img = vgrad((0.01, 0.015, 0.03), (0.05, 0.06, 0.08), gamma=1.3)
    hz = 1080  # horizon / top of the stands
    # haze
    img += (fbm(PH, PW, 5, 3, seed)[..., None] * 0.05) * np.array([0.6, 0.7, 0.9])
    # floodlight towers
    for tx in (190, 1214):
        cv2.line(img, (tx, hz), (tx + (40 if tx < 700 else -40), 330), (0.02, 0.02, 0.025), 14, cv2.LINE_AA)
        lights = np.zeros((PH, PW), np.float32)
        for i in range(4):
            for j in range(3):
                cv2.circle(lights, (tx - 60 + i * 40 + (40 if tx < 700 else -40), 300 + j * 34), 13, 1.0, -1, cv2.LINE_AA)
        img += lights[..., None] * 1.4 + glow(lights, 25)[..., None] * np.array([1, 0.95, 0.85]) * 1.2 + glow(lights, 120)[..., None] * np.array([0.9, 0.9, 1]) * 1.0
        # volumetric beams down onto the pitch
        beam = np.zeros((PH, PW), np.float32)
        pts = np.array([[tx, 320], [PW // 2 - 500 if tx < 700 else PW // 2 + 500, PH], [PW // 2 + 150 if tx < 700 else PW // 2 - 150, PH]], np.int32)
        cv2.fillPoly(beam, [pts], 1.0)
        beam = glow(beam, 40) * fbm(PH, PW, 4, 3, seed + tx)
        img += beam[..., None] * np.array([0.5, 0.55, 0.6]) * 0.22
    # stands: dark band with crowd bokeh + club-colour banners
    sb = np.zeros((PH, PW), np.float32); sb[hz - 260:hz] = 1
    img = img * (1 - sb[..., None] * 0.85) + sb[..., None] * np.array([0.03, 0.03, 0.035]) * 1
    for _ in range(900):
        x, y = int(r.uniform(0, PW)), int(r.uniform(hz - 250, hz - 10))
        c = np.array([1, 0.85, 0.6]) * r.uniform(0.05, 0.35)
        cv2.circle(img, (x, y), int(r.uniform(1, 4)), c.tolist(), -1, cv2.LINE_AA)
    for i in range(14):
        x = int(i * PW / 13 + r.uniform(-20, 20)); col = banner[i % 2]
        cv2.rectangle(img, (x, hz - 70), (x + 90, hz - 8), [c * 0.55 for c in col], -1, cv2.LINE_AA)
    # pitch in perspective with mowing stripes
    yy = np.arange(hz, PH, dtype=np.float32)
    depth = 1.0 / ((yy - hz + 25) / (PH - hz))
    stripe = ((depth * 2.2).astype(int) % 2).astype(np.float32)
    g = np.array([0.08, 0.2, 0.08], np.float32)
    shade = (0.55 + 0.45 * ((yy - hz) / (PH - hz)))[:, None]
    grass = (g * (0.82 + 0.18 * stripe[:, None]) * shade[..., None]).repeat(PW, 1) if False else np.repeat((g[None, :] * ((0.82 + 0.18 * stripe) * (0.5 + 0.5 * (yy - hz) / (PH - hz)))[:, None])[:, None, :], PW, 1)
    grass *= (0.85 + 0.3 * fbm(PH - hz, PW, 6, 8, seed + 5))[..., None]
    img[hz:] = grass
    # light pools on grass
    pool = np.zeros((PH, PW), np.float32); cv2.ellipse(pool, (PW // 2, hz + 700), (900, 500), 0, 0, 360, 1, -1)
    img += glow(pool, 160)[..., None] * np.array([0.25, 0.3, 0.22]) * 0.6
    # touchline + penalty arc
    cv2.line(img, (-400, PH - 300), (PW + 400, hz + 120), (0.75, 0.75, 0.7), 5, cv2.LINE_AA)
    # ball
    bs = 520
    col, a = ball(bs, vintage=vintage)
    sh = np.zeros((PH, PW), np.float32); cv2.ellipse(sh, (PW // 2 + 40, 1960 + bs // 2 - 20), (int(bs * 0.55), 60), 0, 0, 360, 1, -1)
    img *= (1 - glow(sh, 25)[..., None] * 0.8)
    paste(img, col, a, PW // 2 - bs // 2, 1960 - bs // 2)
    img = bloom(img, 0.5)
    return img

# ------------------------------------------------------------------ 2. river city at dusk
def city(seed=2):
    r = np.random.default_rng(seed)
    hz = 1500
    img = vgrad((0.05, 0.07, 0.16), (0.95, 0.5, 0.22), gamma=1.6)[:, :, :]
    img[:hz] = cv2.resize(vgrad((0.04, 0.06, 0.15), (0.98, 0.52, 0.22), h=hz, gamma=1.8), (PW, hz))
    sun = np.zeros((PH, PW), np.float32); cv2.circle(sun, (980, hz - 40), 70, 1, -1, cv2.LINE_AA)
    img += sun[..., None] * np.array([1.0, 0.8, 0.5]) + glow(sun, 120)[..., None] * np.array([1, 0.55, 0.25]) * 1.2
    clouds = fbm(PH, PW, 6, 3, seed); cm = np.clip((clouds - 0.55) * 3, 0, 1) * (np.arange(PH)[:, None] < hz - 200)
    img = img * (1 - cm[..., None] * 0.5) + cm[..., None] * np.array([0.5, 0.25, 0.2]) * 0.5
    sky = img.copy()
    # skyline
    sil = np.zeros((PH, PW), np.float32); win = np.zeros((PH, PW), np.float32)
    x = -20
    while x < PW:
        bw = int(r.uniform(50, 150)); bh = int(r.uniform(80, 420))
        if 150 < x < 260: bh = 620  # tall tower
        cv2.rectangle(sil, (x, hz - bh), (x + bw, hz), 1, -1)
        for wy in range(hz - bh + 14, hz - 8, 22):
            for wx in range(x + 8, x + bw - 8, 18):
                if r.random() < 0.28: cv2.rectangle(win, (wx, wy), (wx + 7, wy + 10), float(r.uniform(0.5, 1)), -1)
        x += bw + int(r.uniform(0, 12))
    # monument: slender tower with a wide base (generic)
    cv2.fillPoly(sil, [np.array([[540, hz], [600, hz - 760], [640, hz - 760], [700, hz]], np.int32)], 1)
    cv2.rectangle(sil, (420, hz - 120), (820, hz), 1, -1)
    img = img * (1 - sil[..., None]) + sil[..., None] * np.array([0.03, 0.025, 0.04])
    img += win[..., None] * np.array([1.0, 0.75, 0.4]) * 0.8 + glow(win, 6)[..., None] * np.array([1, 0.6, 0.3]) * 0.6
    # river reflection
    ref = sky[hz - (PH - hz):hz][::-1].copy() if hz * 2 > PH else sky[:PH - hz][::-1].copy()
    ripple = fbm(PH - hz, PW, 5, 20, seed + 3)
    shift = ((ripple - 0.5) * 40).astype(np.int32)
    xs = np.clip(np.arange(PW)[None, :] + shift, 0, PW - 1)
    ref = np.take_along_axis(ref, xs[..., None].repeat(3, 2), 1)
    sl = sil[hz - (PH - hz):hz][::-1]
    ref = ref * (1 - sl[..., None] * 0.9) * 0.55
    fade = np.linspace(0.75, 0.12, PH - hz, dtype=np.float32)[:, None, None]
    img[hz:] = ref * np.array([0.8, 0.85, 1.0]) * fade
    img = bloom(img, 0.4)
    return img

# ------------------------------------------------------------------ 3. syringe macro
def syringe(seed=3):
    r = np.random.default_rng(seed)
    img = vgrad((0.02, 0.03, 0.05), (0.01, 0.015, 0.03))
    for _ in range(40):  # bokeh
        x, y, rad = r.uniform(0, PW), r.uniform(0, PH), r.uniform(30, 110)
        b = np.zeros((PH, PW), np.float32); cv2.circle(b, (int(x), int(y)), int(rad), 1, -1, cv2.LINE_AA)
        img += glow(b, 6)[..., None] * np.array([0.2, 0.45, 0.7]) * r.uniform(0.03, 0.12)
    L = np.zeros((PH, PW, 3), np.float32)
    ang = -58 * math.pi / 180
    c, s = math.cos(ang), math.sin(ang)
    def P(u, v): return (int(PW / 2 + u * c - v * s), int(PH / 2 + u * s + v * c))
    def quad(u0, u1, v0, v1): return np.array([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], np.int32)
    barrel = np.zeros((PH, PW), np.float32); cv2.fillPoly(barrel, [quad(-700, 420, -95, 95)], 1, cv2.LINE_AA)
    liquid = np.zeros((PH, PW), np.float32); cv2.fillPoly(liquid, [quad(-180, 420, -85, 85)], 1, cv2.LINE_AA)
    plunger = np.zeros((PH, PW), np.float32); cv2.fillPoly(plunger, [quad(-1100, -180, -30, 30)], 1, cv2.LINE_AA); cv2.fillPoly(plunger, [quad(-200, -170, -88, 88)], 1, cv2.LINE_AA)
    cv2.fillPoly(plunger, [quad(-1130, -1090, -120, 120)], 1, cv2.LINE_AA)
    hub = np.zeros((PH, PW), np.float32); cv2.fillPoly(hub, [quad(420, 520, -45, 45)], 1, cv2.LINE_AA)
    needle = np.zeros((PH, PW), np.float32); cv2.line(needle, P(520, 0), P(1050, 0), 1, 5, cv2.LINE_AA)
    img = img * (1 - barrel[..., None] * 0.35) + barrel[..., None] * np.array([0.08, 0.1, 0.13])
    img += liquid[..., None] * np.array([0.1, 0.35, 0.5]) * 0.8
    # barrel highlights (glass edges)
    hl = np.zeros((PH, PW), np.float32)
    cv2.line(hl, P(-680, -80), P(400, -80), 1, 6, cv2.LINE_AA); cv2.line(hl, P(-680, 70), P(400, 70), 0.5, 4, cv2.LINE_AA)
    for k in range(-600, 400, 90): cv2.line(hl, P(k, -95), P(k, -60), 0.6, 3, cv2.LINE_AA)  # dose marks
    img += hl[..., None] * np.array([0.8, 0.9, 1.0]) + glow(hl, 10)[..., None] * np.array([0.4, 0.6, 0.9]) * 0.5
    img = img * (1 - plunger[..., None]) + plunger[..., None] * np.array([0.2, 0.22, 0.25])
    img = img * (1 - hub[..., None]) + hub[..., None] * np.array([0.35, 0.5, 0.65])
    img = img * (1 - needle[..., None]) + needle[..., None] * np.array([0.85, 0.88, 0.92])
    drop = np.zeros((PH, PW), np.float32); cv2.circle(drop, P(1068, 6), 16, 1, -1, cv2.LINE_AA)
    img += drop[..., None] * np.array([0.6, 0.9, 1.0]) + glow(drop, 30)[..., None] * np.array([0.3, 0.7, 1.0]) * 1.2
    img = bloom(img, 0.7)
    # depth of field: blur everything far from the needle tip
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    tip = P(1000, 0)
    d = np.clip(np.hypot(xx - tip[0], yy - tip[1]) / 1400, 0, 1)[..., None]
    img = img * (1 - d) + cv2.GaussianBlur(img, (0, 0), 9) * d
    return img

# ------------------------------------------------------------------ 4. factory at night
def factory(seed=4):
    r = np.random.default_rng(seed)
    img = vgrad((0.03, 0.035, 0.05), (0.22, 0.12, 0.07), gamma=1.4)
    hz = 1650
    smoke = fbm(PH, PW, 6, 3, seed)
    sil = np.zeros((PH, PW), np.float32)
    # sawtooth sheds
    x = -50
    while x < PW:
        w = int(r.uniform(160, 260)); h = int(r.uniform(260, 420))
        pts = [[x, hz]]
        for k in range(3): pts += [[x + k * w // 3, hz - h], [x + (k + 1) * w // 3, hz - h + 60]]
        pts += [[x + w, hz]]
        cv2.fillPoly(sil, [np.array(pts, np.int32)], 1); x += w
    chim = [(260, 1050), (420, 880), (1020, 980)]
    for cx, top in chim:
        cv2.fillPoly(sil, [np.array([[cx - 34, hz], [cx - 22, top], [cx + 22, top], [cx + 34, hz]], np.int32)], 1)
        # smoke plume
        plume = np.zeros((PH, PW), np.float32)
        for k in range(30):
            yy = top - k * 30; xx = cx + k * k * 0.9 + 0
            cv2.circle(plume, (int(xx), int(yy)), int(30 + k * 9), 1, -1)
        plume = glow(plume, 40) * smoke * 1.6
        img = img * (1 - np.clip(plume, 0, 1)[..., None] * 0.6) + np.clip(plume, 0, 1)[..., None] * np.array([0.35, 0.22, 0.16]) * 0.7
    # gantry / pipes
    cv2.rectangle(sil, (600, 1180), (1404, 1215), 1, -1)
    for px in range(640, 1404, 120): cv2.line(sil, (px, 1215), (px + 60, hz), 1, 10)
    img = img * (1 - sil[..., None]) + sil[..., None] * np.array([0.015, 0.012, 0.015])
    # sodium lamps
    lamps = np.zeros((PH, PW), np.float32)
    for _ in range(26):
        cv2.circle(lamps, (int(r.uniform(0, PW)), int(r.uniform(hz - 380, hz - 20))), int(r.uniform(3, 7)), 1, -1, cv2.LINE_AA)
    img += lamps[..., None] * np.array([1, 0.7, 0.35]) * 1.5 + glow(lamps, 18)[..., None] * np.array([1, 0.55, 0.2]) * 1.2
    # wet ground with reflections
    ground = img[hz - (PH - hz):hz][::-1] * 0.4
    ground = cv2.GaussianBlur(ground, (0, 0), 4)
    img[hz:] = ground + 0.01
    img = img * 1.9 + 0.015
    img = bloom(img, 0.5)
    return img

# ------------------------------------------------------------------ 5. napkin close-up
def napkin(seed=5):
    r = np.random.default_rng(seed)
    wood = fbm(PH, PW, 6, 2, seed)
    grain = np.sin(np.arange(PW)[None, :] * 0.06 + wood * 30) * 0.5 + 0.5
    img = (np.array([0.16, 0.09, 0.05]) * (0.6 + 0.5 * grain[..., None] * wood[..., None])).astype(np.float32)
    # napkin square, slightly rotated
    M = np.zeros((PH, PW), np.float32)
    box = cv2.boxPoints(((PW / 2 + 20, PH / 2 + 30), (1250, 1250), -6)).astype(np.int32)
    cv2.fillPoly(M, [box], 1, cv2.LINE_AA)
    paper = np.array([0.93, 0.9, 0.82], np.float32) * (0.88 + 0.12 * fbm(PH, PW, 7, 16, seed + 1))[..., None]
    fib = fbm(PH, PW, 3, 120, seed + 2)
    paper *= (0.96 + 0.08 * fib)[..., None]
    # folds (crease shading)
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    for (a, b, c0) in [(0.995, -0.1, 1300), (0.1, 0.995, 1250)]:
        d = (a * xx + b * yy - c0) / 30
        paper *= (1 - 0.10 * np.exp(-d ** 2) * np.sign(d + 1e-3) - 0.03)[..., None]
    # embossed border pattern
    emb = np.zeros((PH, PW), np.float32)
    inner = cv2.boxPoints(((PW / 2 + 20, PH / 2 + 30), (1110, 1110), -6)).astype(np.int32)
    cv2.polylines(emb, [inner], True, 1, 3, cv2.LINE_AA)
    paper *= (1 - 0.08 * glow(emb, 2))[..., None]
    # coffee ring stain
    ring = np.zeros((PH, PW), np.float32); cv2.circle(ring, (980, 760), 190, 1, 10, cv2.LINE_AA)
    paper *= (1 - glow(ring, 6)[..., None] * np.array([0.25, 0.35, 0.5]))
    # pen strokes: loose handwriting-like scribbles, defocused (content not legible)
    ink = np.zeros((PH, PW), np.float32)
    for line in range(6):
        y0 = 900 + line * 110; x = 1150 - r.uniform(0, 60); xend = 380 + r.uniform(0, 160)
        while x > xend:
            wlen = r.uniform(60, 170); pts = []
            for k in range(int(wlen / 6)):
                xx_ = x - k * 6; yy_ = y0 + math.sin(k * r.uniform(0.6, 1.3)) * r.uniform(6, 22) + r.normal(0, 2)
                pts.append((xx_, yy_))
            cv2.polylines(ink, [np.round(np.array(pts) * 4).astype(np.int32)], False, 1, 4, cv2.LINE_AA, shift=2)
            x -= wlen + r.uniform(20, 45)
    sig = np.zeros((PH, PW), np.float32)
    pts = [(560 + k * 4, 1620 + 50 * math.sin(k * 0.21) * math.exp(-k / 120)) for k in range(140)]
    cv2.polylines(sig, [np.round(np.array(pts) * 4).astype(np.int32)], False, 1, 5, cv2.LINE_AA, shift=2)
    ink = np.clip(ink + sig, 0, 1)
    rot = cv2.getRotationMatrix2D((PW / 2, PH / 2), 6, 1); ink = cv2.warpAffine(ink, rot, (PW, PH))
    paper = paper * (1 - ink[..., None] * 0.85) + ink[..., None] * np.array([0.08, 0.12, 0.35])
    # shadow under napkin
    sh = glow(M, 30); img *= (1 - sh[..., None] * 0.6)
    img = img * (1 - M[..., None]) + paper * M[..., None]
    # spot light
    d = np.hypot(xx - PW * 0.55, yy - PH * 0.45) / 1300
    img *= np.clip(1.15 - d ** 1.6, 0.05, 1.2)[..., None]
    # shallow depth of field toward the bottom
    k = np.clip((yy - 1500) / 800, 0, 1)[..., None]
    img = img * (1 - k) + cv2.GaussianBlur(img, (0, 0), 10) * k
    return img

# ------------------------------------------------------------------ 6. doors closing corridor
def doors(seed=6):
    img = np.zeros((PH, PW, 3), np.float32) + 0.012
    # corridor walls in perspective
    vp = (PW // 2, 1150)
    for side in (-1, 1):
        wall = np.array([[vp[0] + side * 380, 700], [PW // 2 + side * 900, -200], [PW // 2 + side * 900, PH + 200], [vp[0] + side * 380, 1700]], np.int32)
        cv2.fillPoly(img, [wall], (0.045, 0.04, 0.038))
    # big double door at the end with bright light leaking through the gap
    cv2.rectangle(img, (vp[0] - 380, 700), (vp[0] + 380, 1700), (0.09, 0.06, 0.04), -1)
    for side in (-1, 1):
        for p in range(3):
            y0 = 760 + p * 320
            x0 = vp[0] + side * 40 if side > 0 else vp[0] - 340
            cv2.rectangle(img, (x0, y0), (x0 + 300, y0 + 270), (0.06, 0.04, 0.03), 6)
    gap = np.zeros((PH, PW), np.float32); cv2.rectangle(gap, (vp[0] - 6, 700), (vp[0] + 6, 1700), 1, -1)
    img += gap[..., None] * np.array([1, 0.9, 0.7]) * 2 + glow(gap, 25)[..., None] * np.array([1, 0.8, 0.5]) * 1.2
    # light spill on the floor
    spill = np.zeros((PH, PW), np.float32)
    cv2.fillPoly(spill, [np.array([[vp[0] - 8, 1700], [vp[0] + 8, 1700], [vp[0] + 260, PH], [vp[0] - 260, PH]], np.int32)], 1)
    img += glow(spill, 30)[..., None] * np.array([1, 0.8, 0.55]) * 0.35
    haze = fbm(PH, PW, 5, 3, seed)
    img += (haze * glow(gap, 200) * 3)[..., None] * np.array([0.5, 0.4, 0.3]) * 0.5
    return bloom(img, 0.6)

if __name__ == '__main__':
    import sys
    which = sys.argv[1:] or ['pitch_newells', 'pitch_river', 'pitch_old', 'city', 'syringe', 'factory', 'napkin', 'doors']
    for w in which:
        if w == 'pitch_newells': save(w, pitch(w, ((0.75, 0.08, 0.08), (0.04, 0.04, 0.04)), vintage=False, seed=1))
        if w == 'pitch_river': save(w, pitch(w, ((0.85, 0.1, 0.1), (0.9, 0.9, 0.9)), vintage=False, seed=7))
        if w == 'pitch_old': save(w, pitch(w, ((0.6, 0.5, 0.3), (0.3, 0.25, 0.2)), vintage=True, seed=3))
        if w == 'city': save(w, city())
        if w == 'syringe': save(w, syringe())
        if w == 'factory': save(w, factory())
        if w == 'napkin': save(w, napkin())
        if w == 'doors': save(w, doors())
