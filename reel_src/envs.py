"""3D environments. Each returns (base, emis) float32 HxWx3 in linear-ish 0..1 space."""
from lib import *

RNG = np.random.default_rng(7)
BLUE = np.array([0.25, 0.6, 1.0], np.float32)
CYAN = np.array([0.35, 0.85, 1.0], np.float32)
SILVER = np.array([0.8, 0.86, 0.95], np.float32)
ORANGE = np.array([1.0, 0.5, 0.15], np.float32)
RED = np.array([1.0, 0.22, 0.12], np.float32)
AMBER = np.array([1.0, 0.68, 0.35], np.float32)

def poly(img, pts, col):
    cv2.fillConvexPoly(img, np.round(np.asarray(pts) * 4).astype(np.int32), tuple(float(c) for c in col),
                       cv2.LINE_AA, 2)

def line(img, p, q, col, th=1):
    cv2.line(img, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)),
             tuple(float(c) for c in col), th, cv2.LINE_AA, 2)

def polyline(img, u, v, col, th=1, closed=False):
    pts = np.round(np.stack([u, v], 1) * 4).astype(np.int32)
    cv2.polylines(img, [pts], closed, tuple(float(c) for c in col), th, cv2.LINE_AA, 2)

# ---------------------------------------------------------------- dust particles (shared)
DUST = RNG.uniform([-30, -6, 0], [30, 30, 120], (2600, 3)).astype(np.float32)

def dust(emis, cam, t, col=(0.6, 0.75, 1.0), amt=1.0, drift=(0.15, 0.25, 0)):
    P = DUST.copy()
    P[:, 0] += t * drift[0]; P[:, 1] = (P[:, 1] + t * drift[1] + 6) % 36 - 6
    P[:, 2] = (P[:, 2] - cam.pos[2]) % 120 + cam.pos[2]
    u, v, z = cam.proj(P)
    ok = z > 0.5
    w = np.clip(6 / np.maximum(z, 0.5), 0, 1.5) * np.exp(-z / 70) * ok * amt
    add_points(emis, u, v, np.array(col, np.float32), w)

# ---------------------------------------------------------------- core (AI entity)
ICO_V = np.array([[-1, 1.618, 0], [1, 1.618, 0], [-1, -1.618, 0], [1, -1.618, 0], [0, -1, 1.618], [0, 1, 1.618],
                  [0, -1, -1.618], [0, 1, -1.618], [1.618, 0, -1], [1.618, 0, 1], [-1.618, 0, -1],
                  [-1.618, 0, 1]], np.float32) / 1.902
ICO_E = []
for i in range(12):
    for j in range(i + 1, 12):
        if abs(np.linalg.norm(ICO_V[i] - ICO_V[j]) - 1.0515) < 0.05: ICO_E.append((i, j))

def rotm(ax, ay):
    ca, sa, cb, sb = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
    return (np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]], np.float32) @
            np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]], np.float32))

def ai_core(base, emis, cam, c, r, t, col=CYAN, stab=1.0, amt=1.0):
    """abstract AI entity: nested rotating icosahedra, orbit rings, glowing heart"""
    c = np.array(c, np.float32)
    u0, v0, z0 = cam.proj(c)
    if z0[0] < 0.5: return
    pr = cam.f * r / z0[0]
    jit = (1 - stab)
    flick = 1.0 if stab > 0.95 else (0.55 + 0.45 * (math.sin(t * 37) > -0.3 + 0.8 * stab))
    add_glow(emis, u0[0], v0[0], pr * 3.2, col * 0.35 * amt * flick, 2.2)
    add_glow(emis, u0[0], v0[0], pr * 0.9, (col * 0.6 + 0.4) * 1.2 * amt * flick, 2.5)
    for k, (rr, sp) in enumerate([(1.0, 0.35), (0.62, -0.6)]):
        Rm = rotm(t * sp * 0.7 + k, t * sp)
        V = ICO_V @ Rm.T * r * rr
        if jit > 0: V = V + RNG.normal(0, jit * 0.25 * r, V.shape).astype(np.float32) * (math.sin(t * 23) > 0)
        u, v, z = cam.proj(V + c)
        for i, j in ICO_E:
            line(emis, (u[i], v[i]), (u[j], v[j]), col * (0.9 if k == 0 else 0.6) * amt * flick, 2)
        add_points(emis, u, v, (col * 0.5 + 0.5) * 2.0 * amt)
    # orbit rings
    th = np.linspace(0, 2 * np.pi, 160, dtype=np.float32)
    for k, (tilt, sp, rr) in enumerate([(1.2, 0.5, 1.7), (-0.9, -0.35, 2.05), (0.3, 0.25, 2.4)]):
        ring = np.stack([np.cos(th), np.zeros_like(th), np.sin(th)], 1) * r * rr
        if jit > 0:
            br = (np.sin(th * 3 + t * 9) > 0.2 + 0.6 * stab)
        Rm = rotm(tilt + jit * math.sin(t * 13 + k), t * sp + k)
        u, v, z = cam.proj(ring @ Rm.T + c)
        if jit > 0:
            seg = np.where(br)[0]
            add_points(emis, u[seg], v[seg], col * 1.4 * amt)
        else:
            polyline(emis, u, v, col * 0.45 * amt, 1, True)
            # travelling bead
            i = int((t * 30 * (k + 1)) % 160)
            add_glow(emis, u[i], v[i], 10 * cam.f / z0[0] * 0.05 + 8, col * 1.2 * amt, 2)

# ---------------------------------------------------------------- E1 : the machine (workstations)
ST = np.array([(x, z) for x in np.arange(-27, 28, 3.0) for z in np.arange(8, 100, 4.0)], np.float32)
ST_PH = RNG.random(len(ST)).astype(np.float32)
ST_LINK = RNG.choice(len(ST), 46, replace=False)

def env_machine(t, cam, core=(0, 6.5, 52), mood=1.0, hot=0.0):
    base = vgrad((0.01, 0.02, 0.05), (0.015, 0.03, 0.06))
    emis = np.zeros((H, W, 3), np.float32)
    # floor grid
    fy = -1.6
    for x in np.arange(-30, 31, 3.0):
        u, v, z = cam.proj([[x, fy, max(2, cam.pos[2] + 1)], [x, fy, 110]])
        line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.10, 1)
    for zz in np.arange(4, 110, 4.0):
        if zz < cam.pos[2] + 1: continue
        u, v, z = cam.proj([[-30, fy, zz], [30, fy, zz]])
        if z.min() < 0.5: continue
        line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.10 * math.exp(-zz / 60), 1)
    # stations (back to front)
    order = np.argsort(-ST[:, 1])
    cc = np.array(core, np.float32)
    for i in order:
        x, z = ST[i]
        P = np.array([[x - 0.7, -0.2, z], [x + 0.7, -0.2, z], [x + 0.7, 0.65, z], [x - 0.7, 0.65, z],
                      [x - 0.9, -0.75, z - 0.4], [x + 0.9, -0.75, z - 0.4], [x + 0.9, -0.75, z + 0.4], [x - 0.9, -0.75, z + 0.4]], np.float32)
        u, v, zz = cam.proj(P)
        if zz.min() < 0.6: continue
        fogk = math.exp(-zz[0] / 55)
        on = 0.55 + 0.45 * math.sin(t * 3 + ST_PH[i] * 20)
        col = (CYAN * (1 - hot) + ORANGE * hot) * (0.55 * on) * fogk * mood
        poly(base, np.stack([u[4:], v[4:]], 1), np.array([0.03, 0.04, 0.07]) * (0.5 + fogk))
        poly(emis, np.stack([u[:4], v[:4]], 1), col)
        # scanlines on screen
        if zz[0] < 30:
            for s in range(3):
                yy = 0.45 - s * 0.18
                q = cam.proj([[x - 0.55, yy, z - 0.01], [x - 0.55 + 0.9 * ((ST_PH[i] * 7 + s * 0.3 + t * 0.5) % 1), yy, z - 0.01]])
                line(emis, (q[0][0], q[1][0]), (q[0][1], q[1][1]), np.array([0.9, 0.97, 1.0]) * 0.5 * fogk * mood, 1)
    # data streams from core to stations
    for k, i in enumerate(ST_LINK):
        x, z = ST[i]
        a = cc; b = np.array([x, 0.7, z], np.float32)
        mid = (a + b) / 2 + np.array([0, 4, 0], np.float32)
        s = np.linspace(0, 1, 24, dtype=np.float32)[:, None]
        Pc = (1 - s) ** 2 * a + 2 * (1 - s) * s * mid + s * s * b
        u, v, zz = cam.proj(Pc)
        if zz.min() < 0.6: continue
        polyline(emis, u, v, CYAN * 0.12 * mood, 1)
        ph = (t * 0.6 + k * 0.137) % 1
        j = int(ph * 23)
        add_glow(emis, u[j], v[j], max(3, 220 / zz[j]), CYAN * 1.0 * mood, 2)
    ai_core(base, emis, cam, core, 3.0, t, CYAN, amt=mood)
    u, v, z = cam.proj(cc)
    rays = god_rays(u[0], v[0] - 80, t, BLUE * 0.6 + 0.1, amt=0.32 * mood, falloff=900, seed=3)
    rays += god_rays(W * 0.5, -300, t, np.array([0.55, 0.7, 1.0]), amt=0.22 * mood, falloff=1300, seed=5, sharp=4)
    emis += rays
    dust(emis, cam, t, amt=0.9)
    base += fog_layer(t, 2, 15, (0.2, 0.35, 0.6), 0.25)
    return base, emis

# ---------------------------------------------------------------- E2 : chat flow / fintech AI
def _bubble(kind):
    w, h = (300, 96) if kind == 0 else (340, 110)
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == 0:  # customer
        d.rounded_rectangle((10, 10, w + 10, h + 10), 30, fill=(225, 232, 245, 225))
        for i, ln in enumerate([0.8, 0.55]):
            d.rounded_rectangle((36, 34 + i * 30, 36 + int((w - 60) * ln), 48 + i * 30), 7, fill=(70, 85, 110, 255))
    elif kind == 1:  # AI
        d.rounded_rectangle((10, 10, w + 10, h + 10), 30, fill=(40, 130, 255, 230))
        d.ellipse((30, 34, 58, 62), fill=(220, 245, 255, 255))
        for i, ln in enumerate([0.75, 0.5, 0.62]):
            d.rounded_rectangle((74, 28 + i * 24, 74 + int((w - 100) * ln), 40 + i * 24), 6, fill=(215, 240, 255, 255))
    else:  # failed / unresolved
        d.rounded_rectangle((10, 10, w + 10, h + 10), 30, fill=(150, 30, 25, 220))
        d.ellipse((26, 30, 66, 70), outline=(255, 210, 200, 255), width=5)
        d.rectangle((44, 38, 48, 54), fill=(255, 210, 200, 255)); d.rectangle((44, 58, 48, 62), fill=(255, 210, 200, 255))
        for i, ln in enumerate([0.7, 0.45]):
            d.rounded_rectangle((84, 36 + i * 30, 84 + int((w - 110) * ln), 50 + i * 30), 7, fill=(255, 190, 180, 200))
    a = np.asarray(im, np.float32) / 255
    return a

BUB = [_bubble(0), _bubble(1), _bubble(2)]
NB = 64
BB = np.stack([RNG.choice([-1, 1], NB) * RNG.uniform(2.6, 7.5, NB), RNG.uniform(0, 1, NB),
               RNG.uniform(8, 34, NB), RNG.uniform(0.07, 0.13, NB), RNG.random(NB)], 1).astype(np.float32)

def env_chat(t, cam, core=(0, 4.2, 26), fail=0.0, mood=1.0, coreamt=1.0, warm=0.0):
    base = vgrad((0.01, 0.025, 0.06), (0.005, 0.01, 0.03))
    emis = np.zeros((H, W, 3), np.float32)
    # back wall hex/grid
    for y in np.arange(-2, 20, 1.6):
        u, v, z = cam.proj([[-40, y, 60], [40, y, 60]])
        line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.05, 1)
    for x in np.arange(-40, 41, 2.0):
        u, v, z = cam.proj([[x, -2, 60], [x, 20, 60]])
        line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.05, 1)
    for x in np.arange(-24, 25, 2.0):
        u, v, z = cam.proj([[x, -1.8, max(3, cam.pos[2] + 1)], [x, -1.8, 60]])
        line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.08, 1)
    cc = np.array(core, np.float32)
    cu, cv_, cz = cam.proj(cc)
    # bubbles rising on both sides, linked to core
    items = []
    for i in range(NB):
        x, y0, z, sp, ph = BB[i]
        y = -3 + ((y0 + t * sp) % 1.0) * 16
        P = np.array([x, y, z], np.float32)
        u, v, zz = cam.proj(P)
        if zz[0] < 1: continue
        items.append((zz[0], i, u[0], v[0], y))
    items.sort(reverse=True)
    for zz, i, u, v, y in items:
        x, y0, z, sp, ph = BB[i]
        kind = 0 if x < 0 else 1
        failed = fail > 0 and ph < fail
        if failed: kind = 2
        spr = BUB[kind]
        sc = cam.f * 0.0048 / zz * 1.0
        if sc < 0.08: continue
        hh, ww = int(spr.shape[0] * sc), int(spr.shape[1] * sc)
        if hh < 4: continue
        s2 = cv2.resize(spr, (ww, hh), interpolation=cv2.INTER_AREA)
        fogk = math.exp(-zz / 40) * min(1, (y + 3) / 2) * min(1, (13 - y) / 2)
        if fogk <= 0.01: continue
        s2 = s2.copy(); s2[:, :, 3] *= fogk * mood
        if zz > 14: s2 = blur(s2, (zz - 14) * 0.12)
        paste_over(base, s2, int(u - ww / 2), int(v - hh / 2))
        # link to core
        lk = (BLUE if kind == 1 else (SILVER * 0.6 if kind == 0 else RED)) * 0.25 * fogk * mood
        if failed:
            # broken link: only first fragment
            mx, my = u + (cu[0] - u) * 0.35, v + (cv_[0] - v) * 0.35
            line(emis, (u, v), (mx, my), RED * 0.5 * fogk, 1)
        else:
            line(emis, (u, v), (cu[0], cv_[0]), lk, 1)
            p = (t * 0.8 + ph) % 1
            add_glow(emis, u + (cu[0] - u) * p, v + (cv_[0] - v) * p, 8, (CYAN if kind else SILVER) * 0.9 * fogk * mood, 2)
    stab = 1 - fail
    ai_core(base, emis, cam, core, 2.0, t, CYAN * (1 - fail) + RED * fail, stab=stab, amt=coreamt)
    emis += god_rays(cu[0], cv_[0], t, BLUE * (1 - fail) + RED * fail * 0.8, amt=0.4 * coreamt, falloff=700, seed=9)
    dust(emis, cam, t, amt=0.7)
    base += fog_layer(t, 4, 12, (0.15, 0.3, 0.6), 0.22)
    return base, emis

# ---------------------------------------------------------------- E3 : city of towers
TW = []
for x in np.arange(-60, 61, 9.0):
    for z in np.arange(10, 200, 10.0):
        if abs(x) < 8: continue
        TW.append((x + RNG.uniform(-1.5, 1.5), z + RNG.uniform(-2, 2), RNG.uniform(3, 4.5), RNG.uniform(3, 4.5),
                   RNG.uniform(10, 46) * (1.3 if abs(x) < 20 else 1)))
TW = np.array(TW, np.float32)
# windows on the face pointing toward avenue (x=0) and front face (-z)
WIN = []; WIN_T = []
for i, (x, z, wx, wz, h) in enumerate(TW):
    sx = -np.sign(x)
    xf = x + sx * wx / 2
    for yy in np.arange(1.0, h - 0.5, 1.4):
        for zz in np.arange(z - wz / 2 + 0.6, z + wz / 2 - 0.4, 0.9):
            WIN.append((xf + sx * 0.02, yy, zz))
        for xx in np.arange(x - wx / 2 + 0.6, x + wx / 2 - 0.4, 0.9):
            WIN.append((xx, yy, z - wz / 2 - 0.02))
WIN = np.array(WIN, np.float32)
WIN_R = RNG.random(len(WIN)).astype(np.float32)
WIN_ON = WIN_R < 0.62

def env_city(t, cam, conv=0.0, mood=1.0):
    """conv: 0..1 fraction of human (warm) windows converted to machine (cold)"""
    base = vgrad((0.05, 0.015, 0.01), (0.01, 0.008, 0.012), gamma=0.7)
    emis = np.zeros((H, W, 3), np.float32)
    # horizon haze glow
    u, v, z = cam.proj([0, 0, 400])
    add_glow(emis, u[0], v[0], 1300, ORANGE * 0.09, 1.6)
    add_glow(emis, u[0], v[0] + 100, 700, RED * 0.12, 2.2)
    # towers back to front
    ord_ = np.argsort(-TW[:, 1])
    for i in ord_:
        x, z, wx, wz, h = TW[i]
        if z - cam.pos[2] < 1.5: continue
        x0, x1, z0, z1 = x - wx / 2, x + wx / 2, z - wz / 2, z + wz / 2
        P = np.array([[x0, 0, z0], [x1, 0, z0], [x1, h, z0], [x0, h, z0],
                      [x0, 0, z1], [x1, 0, z1], [x1, h, z1], [x0, h, z1]], np.float32)
        u, v, zz = cam.proj(P)
        if zz.min() < 0.5: continue
        fogk = math.exp(-(zz[0]) / 120)
        dark = np.array([0.04, 0.035, 0.04]) * fogk + np.array([0.09, 0.03, 0.02]) * (1 - fogk)
        poly(base, np.stack([u[[0, 1, 2, 3]], v[[0, 1, 2, 3]]], 1), dark)
        if x > 0: side = [0, 4, 7, 3]
        else: side = [1, 5, 6, 2]
        poly(base, np.stack([u[side], v[side]], 1), dark * 0.6)
        line(emis, (u[3], v[3]), (u[2], v[2]), ORANGE * 0.10 * fogk, 1)
        e = side
        line(emis, (u[e[2]], v[e[2]]), (u[e[3]], v[e[3]]), ORANGE * 0.08 * fogk, 1)
    # windows
    u, v, zz = cam.proj(WIN)
    ok = (zz > 1.2) & WIN_ON
    fogk = np.exp(-zz / 110)
    # conversion wave: windows switch from warm to cold in order of WIN_R
    cold = (WIN_R < conv * 0.62 * 1.02).astype(np.float32)[:, None]
    flick = (np.sin(t * 2 + WIN_R * 90) * 0.15 + 0.85)[:, None]
    col = (np.array([1.0, 0.62, 0.28]) * (1 - cold) + np.array([0.35, 0.7, 1.0]) * cold) * flick
    w = (np.clip(34 / np.maximum(zz, 1), 0, 2.6) * np.exp(-zz / 220)) * ok * mood
    add_points(emis, u, v, col.astype(np.float32), w)
    add_points(emis, u + 1, v, col.astype(np.float32), w * 0.8)
    add_points(emis, u, v + 1, col.astype(np.float32), w * 0.8)
    add_points(emis, u + 1, v + 1, col.astype(np.float32), w * 0.6)
    # street lines
    for x in (-6, -2, 2, 6):
        q = cam.proj([[x, 0.01, cam.pos[2] + 2], [x, 0.01, 220]])
        line(emis, (q[0][0], q[1][0]), (q[0][1], q[1][1]), ORANGE * 0.12, 1)
    dust(emis, cam, t, col=(1.0, 0.6, 0.4), amt=0.8)
    base += fog_layer(t, 6, 10, (0.5, 0.16, 0.08), 0.16)
    return base, emis

# ---------------------------------------------------------------- E4 : globe
def _land():
    gj = json.load(open(S + '/data/land.geojson'))
    m = np.zeros((360, 720), np.uint8)
    for f in gj['features']:
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for pl in polys:
            for ring in pl[:1]:
                a = np.array(ring, np.float32)
                pts = np.stack([(a[:, 0] + 180) * 2, (90 - a[:, 1]) * 2], 1).astype(np.int32)
                cv2.fillPoly(m, [pts], 255)
    n = 90000
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    lat = 90 - np.degrees(phi); lon = (np.degrees(th) % 360) - 180
    keep = m[np.clip(((90 - lat) * 2).astype(int), 0, 359), np.clip(((lon + 180) * 2).astype(int), 0, 719)] > 0
    return lat[keep].astype(np.float32), lon[keep].astype(np.float32), lat[~keep][::14].astype(np.float32), lon[~keep][::14].astype(np.float32)

LAT, LON, OLAT, OLON = _land()
def ll2xyz(lat, lon, r=1.0):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1).astype(np.float32) * r

CITIES = {'ny': (40.7, -74), 'sf': (37.7, -122.4), 'lon': (51.5, -0.1), 'sto': (59.3, 18.1), 'dub': (25.2, 55.3),
          'del': (28.6, 77.2), 'sin': (1.35, 103.8), 'tok': (35.7, 139.7), 'sao': (-23.5, -46.6), 'lag': (6.5, 3.4),
          'cai': (30, 31.2), 'syd': (-33.9, 151.2), 'man': (14.6, 121), 'mex': (19.4, -99.1), 'bei': (39.9, 116.4)}
ARCS = [('ny', 'lon'), ('lon', 'dub'), ('dub', 'del'), ('del', 'sin'), ('sin', 'tok'), ('ny', 'sao'), ('lon', 'lag'),
        ('sf', 'tok'), ('cai', 'dub'), ('sto', 'lon'), ('sin', 'syd'), ('mex', 'ny'), ('man', 'sin'), ('bei', 'tok'),
        ('lag', 'sao'), ('del', 'bei'), ('sto', 'ny'), ('cai', 'lag')]

def env_globe(t, cam, rot, prog=1.0, heat=1.0, center=(0, 0, 0), R=3.2):
    base = vgrad((0.01, 0.015, 0.035), (0.0, 0.0, 0.01))
    emis = np.zeros((H, W, 3), np.float32)
    c = np.array(center, np.float32)
    Rm = rotm(0.32, rot)
    P = ll2xyz(LAT, LON) @ Rm.T
    u, v, z = cam.proj(P * R + c)
    view = (cam.pos - c); view = view / np.linalg.norm(view)
    facing = P @ view
    w = np.clip(facing * 1.6 + 0.15, 0, 1) * 0.9
    lb = np.zeros_like(emis)
    add_points(lb, u, v, np.array([0.55, 0.78, 1.0], np.float32), w)
    emis += blur(lb, 0.9) * 2.6
    Po = ll2xyz(OLAT, OLON) @ Rm.T
    u2, v2, z2 = cam.proj(Po * R + c)
    add_points(emis, u2, v2, np.array([0.2, 0.35, 0.7], np.float32), np.clip(Po @ view, 0, 1) * 0.25)
    cu, cv_, cz = cam.proj(c)
    pr = cam.f * R / cz[0]
    # atmosphere rim
    ring = np.zeros((H, W, 3), np.float32)
    cv2.circle(ring, (int(cu[0] * 4), int(cv_[0] * 4)), int(pr * 4), (0.3, 0.6, 1.0), 6, cv2.LINE_AA, 2)
    emis += fastblur(ring, 14) * 1.6 + blur(ring, 2) * 0.4
    sph = np.zeros((H, W), np.float32)
    cv2.circle(sph, (int(cu[0]), int(cv_[0])), int(pr), 1.0, -1, cv2.LINE_AA)
    base = base * (1 - sph[:, :, None] * 0.6) + sph[:, :, None] * np.array([0.01, 0.025, 0.06])
    # arcs
    for k, (a, b) in enumerate(ARCS):
        pa = ll2xyz(*CITIES[a]); pb = ll2xyz(*CITIES[b])
        st = clamp(prog * len(ARCS) * 0.5 - k * 0.45)
        if st <= 0: continue
        s = np.linspace(0, 1, 40, dtype=np.float32)[:, None]
        om = math.acos(clamp(float(pa @ pb), -1, 1))
        p = (np.sin((1 - s) * om) * pa + np.sin(s * om) * pb) / math.sin(om)
        p = p * (1 + 0.28 * om * np.sin(np.pi * s)) @ Rm.T
        n = max(2, int(40 * min(1, st * 1.6)))
        uu, vv, zz = cam.proj(p[:n] * R + c)
        vis = (p[:n] @ view) > -0.15
        col = ORANGE * (1 - heat) * 0 + (ORANGE * 0.6 + RED * 0.4) * heat + CYAN * (1 - heat)
        seg = np.where(vis)[0]
        if len(seg) > 1:
            polyline(emis, uu[seg], vv[seg], col * 0.9, 2)
        j = int(((t * 0.7 + k * 0.17) % 1) * (n - 1))
        if vis[j]: add_glow(emis, uu[j], vv[j], 14, col * 1.5, 2)
    for nm, (la, lo) in CITIES.items():
        p = ll2xyz(la, lo) @ Rm.T
        if p @ view < 0.05: continue
        uu, vv, zz = cam.proj(p * R * 1.01 + c)
        ph = (t * 0.8 + hash(nm) % 10 / 10) % 1
        cv2.circle(emis, (int(uu[0] * 4), int(vv[0] * 4)), int((6 + ph * 40) * 4), tuple(float(x) for x in ORANGE * (1 - ph) * 0.7 * heat), 2, cv2.LINE_AA, 2)
        add_glow(emis, uu[0], vv[0], 16, (ORANGE * heat + CYAN * (1 - heat)) * 1.4, 2)
    dust(emis, cam, t, amt=0.6)
    emis += god_rays(cu[0], cv_[0] - pr * 1.4, t, np.array([0.4, 0.6, 1.0]), amt=0.18, falloff=900, seed=11)
    return base, emis

# ---------------------------------------------------------------- humans as point clouds
def _figure_pts():
    m = np.zeros((220, 140), np.uint8)
    cv2.circle(m, (70, 42), 26, 255, -1, cv2.LINE_AA)
    cv2.ellipse(m, (70, 168), (62, 70), 0, 180, 360, 255, -1, cv2.LINE_AA)
    cv2.rectangle(m, (60, 60), (80, 104), 255, -1)
    ys, xs = np.where(m > 128)
    idx = RNG.choice(len(xs), 3200, replace=False)
    P = np.stack([(xs[idx] - 70) / 100.0, (168 - ys[idx]) / 100.0], 1).astype(np.float32)
    return P

FIG = _figure_pts()
NF = 13
FIGPOS = np.array([(-7.5 + 15 * i / (NF - 1), 0, 14 + 3.5 * abs(i - (NF - 1) / 2) / ((NF - 1) / 2)) for i in range(NF)], np.float32)
FIG_RND = RNG.normal(0, 1, (NF, len(FIG), 3)).astype(np.float32)
FIG_DEL = RNG.random(NF).astype(np.float32)

def figures(emis, cam, t, dis, warm=0.0, amt=1.0, scale=1.6):
    """dis: 0 = intact, 1 = fully dissolved into data. per-figure staggered."""
    for i in range(NF):
        d = clamp((dis * 1.6 - FIG_DEL[i] * 0.6))
        loc = FIG * scale
        # dissolve from top to bottom
        local = np.clip(d * 1.5 - (1 - (loc[:, 1] / (scale * 1.7))) * 0.5, 0, 1)
        e = eio(1) if False else local ** 1.5
        P = np.stack([loc[:, 0], loc[:, 1] - 1.6, np.zeros(len(loc), np.float32)], 1) + FIGPOS[i]
        P = P + FIG_RND[i] * np.array([0.6, 0.3, 0.6], np.float32) * e[:, None] + \
            np.stack([np.zeros_like(e), e * 5.0, np.zeros_like(e)], 1)
        u, v, z = cam.proj(P)
        human = np.array([1.0, 0.82, 0.62], np.float32) if warm < 0.5 else AMBER
        human = human * (1 + warm * 0.3)
        col = human[None, :] * (1 - e[:, None]) + CYAN[None, :] * e[:, None]
        w = (1 - e ** 3) * amt * np.clip(9 / np.maximum(z, 1), 0, 1.2)
        add_points(emis, u, v, col * 0.8, w)
        add_points(emis, u + 1, v, col * 0.5, w)
        add_points(emis, u, v + 1, col * 0.5, w)

# ---------------------------------------------------------------- warm human environment
BOK = RNG.uniform([0, 0, 40, 0], [1, 1, 160, 1], (34, 4)).astype(np.float32)

def env_warm(t, cam, amt=1.0):
    base = vgrad((0.08, 0.04, 0.02), (0.02, 0.012, 0.01), gamma=0.8)
    emis = np.zeros((H, W, 3), np.float32)
    for x, y, r, ph in BOK:
        px = x * W + math.sin(t * 0.3 + ph * 6) * 40
        py = y * H * 0.75 + math.cos(t * 0.25 + ph * 6) * 30
        col = AMBER * (0.55 + 0.45 * ph) * 0.16 * amt
        add_glow(emis, px, py, r, col, 0.6)
    emis += god_rays(W * 0.15, -150, t, AMBER, amt=0.5 * amt, falloff=1400, seed=13, sharp=3.5)
    dust(emis, cam, t, col=(1.0, 0.8, 0.55), amt=0.8 * amt)
    base += fog_layer(t, 8, 10, (0.5, 0.3, 0.15), 0.25 * amt)
    return base, emis

# ---------------------------------------------------------------- ending studio + repetitive cubes
NC = 16
CUBES = np.stack([RNG.choice([-1, 1], NC) * RNG.uniform(2.2, 6.5, NC), RNG.uniform(-1.5, 7.5, NC),
                  RNG.uniform(7, 22, NC), RNG.uniform(0.45, 0.9, NC), RNG.random(NC)], 1).astype(np.float32)
CV = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], np.float32)
CE = [(i, j) for i in range(8) for j in range(i + 1, 8) if np.sum(np.abs(CV[i] - CV[j])) == 2]
CF = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]

def cubes(base, emis, cam, t, amt=1.0, pulse=0.0):
    if amt <= 0.01: return
    items = []
    for i in range(NC):
        x, y, z, s, ph = CUBES[i]
        items.append((z, i))
    items.sort(reverse=True)
    for z, i in items:
        x, y, z, s, ph = CUBES[i]
        # mechanical repetitive motion: 90-degree flips on a fixed beat, same every cycle
        beat = (t * 1.25 + ph * 0.3)
        k = math.floor(beat); f = beat - k
        ang = (k + eback(min(1, f * 2.2), 1.2)) * (math.pi / 2)
        Rm = rotm(0.5, ang + ph * 3)
        yy = y + math.sin(t * 0.6 + ph * 7) * 0.25
        P = CV @ Rm.T * s * 0.5 + np.array([x, yy, z], np.float32)
        u, v, zz = cam.proj(P)
        if zz.min() < 0.8: continue
        fogk = math.exp(-zz.mean() / 40) * amt
        pl = 1 + pulse * (0.6 if f < 0.15 else 0)
        for a, b, c, d in CF:
            pts = np.stack([u[[a, b, c, d]], v[[a, b, c, d]]], 1)
            n = np.cross(P[b] - P[a], P[d] - P[a])
            shade = 0.03 + 0.05 * abs(n[1]) / (np.linalg.norm(n) + 1e-6)
            poly(base, pts, np.array([shade * 0.7, shade * 0.9, shade * 1.4]) * fogk * 2)
        for a, b in CE:
            line(emis, (u[a], v[a]), (u[b], v[b]), CYAN * 1.1 * fogk * pl, 2)
        # loop glyph glow in center
        cu, cv_, cz = cam.proj(np.array([x, yy, z]))
        add_glow(emis, cu[0], cv_[0], cam.f * s * 0.5 / cz[0], CYAN * 0.25 * fogk * pl, 1.5)

def env_studio(t, cam, amt=1.0, warm=0.5):
    base = vgrad((0.015, 0.02, 0.04), (0.005, 0.006, 0.012))
    emis = np.zeros((H, W, 3), np.float32)
    c1 = np.array([0.35, 0.55, 1.0]) * (1 - warm * 0.5) + AMBER * warm * 0.5
    emis += god_rays(W * 0.62, 300, t * 0.6, c1, amt=0.38 * amt, falloff=1000, seed=17, sharp=3.2)
    emis += god_rays(W * 0.95, -200, t * 0.5, AMBER, amt=0.25 * amt * (0.4 + warm), falloff=1200, seed=19, sharp=4)
    dust(emis, cam, t, amt=0.7 * amt)
    base += fog_layer(t, 12, 8, (0.18, 0.25, 0.45), 0.3)
    return base, emis
