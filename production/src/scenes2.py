"""New full-screen B-roll scenes for v2 (original background kept on presenter shots)."""
from lib import *
import envs as E
from envs import CYAN, BLUE, ORANGE, RED, AMBER, SILVER, poly, line, polyline
from main import T3, LBL, AR, reveal, label

R2 = np.random.default_rng(11)

# ---------------------------------------------------------------- 700 humans collapse into one AI worker
GX, GY = np.meshgrid(np.arange(28), np.arange(25))
GX = GX.ravel()[:700].astype(np.float32); GY = GY.ravel()[:700].astype(np.float32)
GP = np.stack([(GX - 13.5) * 0.42, (12 - GY) * 0.6, np.zeros(700)], 1).astype(np.float32)
GJ = R2.random(700).astype(np.float32)
CENTER_I = int(np.argmin(np.abs(GP[:, 0]) + np.abs(GP[:, 1])))

def scene_icons(t):
    lt = t - 5.6
    cam = Cam((0, 0, -15 + 1.3 * lt), 0, 0, f=1300, cy=930)
    base = vgrad((0.01, 0.015, 0.035), (0.0, 0.0, 0.01))
    emis = np.zeros((H, W, 3), np.float32)
    k = eio((t - 6.45) / 0.8)
    P = GP.copy()
    stag = np.clip(k * 1.6 - GJ * 0.6, 0, 1)
    P = P * (1 - stag[:, None]) + GP[CENTER_I] * stag[:, None]
    P[:, 2] = -stag * 2.0 * np.sin(stag * np.pi)
    u, v, z = cam.proj(P)
    s = cam.f / z
    for i in range(700):
        if i == CENTER_I: continue
        a = (1 - stag[i] ** 2) * (0.75 + 0.25 * math.sin(t * 3 + GJ[i] * 30))
        if a < 0.02: continue
        col = tuple(float(c) for c in np.array([1.0, 0.82, 0.62]) * a * 0.9)
        r = max(1, int(s[i] * 0.07 * 4))
        cv2.circle(emis, (int(u[i] * 4), int((v[i] - s[i] * 0.12) * 4)), r, col, -1, cv2.LINE_AA, 2)
        cv2.ellipse(emis, (int(u[i] * 4), int((v[i] + s[i] * 0.09) * 4)), (int(r * 1.6), int(r * 1.3)), 0, 180, 360, col, -1, cv2.LINE_AA, 2)
    # the single AI worker
    i = CENTER_I
    g = 1 + 2.5 * k
    r = int(s[i] * 0.07 * 4 * g)
    col = tuple(float(c) for c in CYAN * (1.2 + k))
    cv2.circle(emis, (int(u[i] * 4), int((v[i] - s[i] * 0.12 * g) * 4)), r, col, -1, cv2.LINE_AA, 2)
    cv2.ellipse(emis, (int(u[i] * 4), int((v[i] + s[i] * 0.09 * g) * 4)), (int(r * 1.6), int(r * 1.3)), 0, 180, 360, col, -1, cv2.LINE_AA, 2)
    add_glow(emis, u[i], v[i], 120 + 380 * k, CYAN * (0.3 + 0.6 * k), 2)
    E.dust(emis, cam, t, amt=0.6)
    emis += god_rays(u[i], v[i], t, BLUE * 0.7, amt=0.2 + 0.3 * k, falloff=800, seed=31)
    img = base + bloom(emis, 1.0)
    label(img, LBL('700 PEOPLE', 40, (1.0, 0.88, 0.75), 18, 800), t, 5.75, 6.6, 540, 1640, slide=0)
    label(img, LBL('ONE AI SYSTEM', 40, (0.45, 0.88, 1.0), 18, 800), t, 6.7, 7.35, 540, 1640, slide=0)
    return img

# ---------------------------------------------------------------- market reaction (illustrative hologram chart)
CH = np.cumsum(R2.normal(0.06, 0.25, 90)).astype(np.float32)
CH = (CH - CH.min()) / (CH.max() - CH.min())

def scene_chart(t):
    lt = t - 12.95
    cam = Cam((-1.0 + 0.5 * lt, 0.6, -1.5 + 0.6 * lt), -0.12 + 0.05 * lt, -0.03, f=1300, cy=960)
    base = vgrad((0.01, 0.02, 0.05), (0.0, 0.005, 0.015))
    emis = np.zeros((H, W, 3), np.float32)
    X0, X1, Y0, Y1, Z = -3.2, 3.2, -2.2, 2.2, 9.0
    for x in np.linspace(X0, X1, 13):
        u, v, z = cam.proj([[x, Y0, Z], [x, Y1, Z]]); line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.12, 1)
    for y in np.linspace(Y0, Y1, 9):
        u, v, z = cam.proj([[X0, y, Z], [X1, y, Z]]); line(emis, (u[0], v[0]), (u[1], v[1]), BLUE * 0.12, 1)
    u, v, z = cam.proj([[X0, Y0, Z], [X1, Y0, Z], [X1, Y1, Z], [X0, Y1, Z]])
    polyline(emis, u, v, CYAN * 0.5, 2, True)
    # line grows, then crashes at 14.62
    n = int(np.clip((t - 13.0) / 1.5, 0.05, 1) * 70)
    ys = CH[:n].copy()
    crash = clamp((t - 14.62) / 0.4)
    m = 0
    if crash > 0:
        m = int(crash * 20)
        drop = np.linspace(ys[-1], 0.05, 21)[1:m + 1]
        ys = np.concatenate([ys, drop])
    xs = np.linspace(X0 + 0.2, X1 - 0.2, 90)[:len(ys)]
    P = np.stack([xs, Y0 + 0.3 + ys * (Y1 - Y0 - 0.6), np.full(len(ys), Z - 0.05)], 1)
    u, v, z = cam.proj(P)
    if len(u) > 1:
        polyline(emis, u[:n], v[:n], CYAN * 1.4, 3)
        if m > 0:
            polyline(emis, u[n - 1:], v[n - 1:], RED * 1.8, 4)
        add_glow(emis, u[-1], v[-1], 40, (RED if m else CYAN) * 1.4, 2)
        if m:
            ph = (t - 14.62) * 2 % 1
            cv2.circle(emis, (int(u[-1] * 4), int(v[-1] * 4)), int((10 + ph * 90) * 4), tuple(float(c) for c in RED * (1 - ph)), 3, cv2.LINE_AA, 2)
    E.dust(emis, cam, t, amt=0.6)
    img = base + bloom(emis, 1.0)
    glow = np.zeros_like(img)
    reveal(img, glow, T3('KLARNA', 150, tracking=6), t, 13.0, 15.3, 540, 380, 1.0)
    label(img, LBL('AI ASSISTANT ANNOUNCEMENT  ·  2024', 26, (0.75, 0.88, 1.0), 8, 600), t, 13.3, 15.3, 540, 540)
    if t > 14.62:
        label(img, LBL('MARKET SHOCK', 46, (1.0, 0.45, 0.3), 20, 800), t, 14.62, 15.3, 540, 1560, fi=0.05, slide=0)
    label(img, LBL('ILLUSTRATIVE', 18, (0.6, 0.7, 0.85), 6, 500), t, 13.0, 15.3, 1000, 1860, anchor='r', slide=0)
    return img + bloom(glow * 0.5, 1.0)

# ---------------------------------------------------------------- hiring pause: stack of applications + stamp
NCARD = 16
CARDS = np.stack([R2.normal(0, 0.35, NCARD), R2.normal(0, 0.35, NCARD), R2.normal(0, 0.25, NCARD)], 1).astype(np.float32)

def scene_files(t):
    lt = t - 30.9
    ang = 0.25 + 0.08 * lt
    dist = 7.2 - 0.5 * lt
    cam = Cam((dist * math.sin(ang), 5.2 - 0.3 * lt, -dist * math.cos(ang)), -ang, -0.62, f=1300, cy=960)
    base = vgrad((0.03, 0.02, 0.015), (0.01, 0.008, 0.008))
    emis = np.zeros((H, W, 3), np.float32)
    # desk surface glow
    u, v, z = cam.proj([0, 0, 0])
    add_glow(emis, u[0], v[0], 900, AMBER * 0.10, 1.5)
    # cards bottom -> top
    for k in range(NCARD):
        dx, dz, rot = CARDS[k]
        y = k * 0.025
        c, s = math.cos(rot), math.sin(rot)
        loc = np.array([[-1.05, -1.45], [1.05, -1.45], [1.05, 1.45], [-1.05, 1.45]], np.float32)
        def tp(pts, yy=y):
            pts = np.asarray(pts, np.float32)
            return np.stack([pts[:, 0] * c - pts[:, 1] * s + dx, np.full(len(pts), yy), pts[:, 0] * s + pts[:, 1] * c + dz], 1)
        u, v, z = cam.proj(tp(loc))
        shade = 0.55 + 0.35 * (k / NCARD)
        poly(base, np.stack([u, v], 1), np.array([0.86, 0.85, 0.82]) * shade)
        # photo block + text lines
        u2, v2, _ = cam.proj(tp([[-0.85, 0.75], [-0.35, 0.75], [-0.35, 1.25], [-0.85, 1.25]], y + 0.001))
        poly(base, np.stack([u2, v2], 1), np.array([0.45, 0.5, 0.58]) * shade)
        for j, ln in enumerate([0.9, 0.7, 0.95, 0.6, 0.85, 0.5, 0.9, 0.75]):
            yy_ = 0.35 - j * 0.24
            u3, v3, _ = cam.proj(tp([[-0.85, yy_], [-0.85 + 1.7 * ln, yy_]], y + 0.001))
            line(base, (u3[0], v3[0]), (u3[1], v3[1]), np.array([0.35, 0.36, 0.4]) * shade, 2)
        u4, v4, _ = cam.proj(tp([[-0.15, 1.1], [0.85, 1.1]], y + 0.001))
        line(base, (u4[0], v4[0]), (u4[1], v4[1]), np.array([0.15, 0.16, 0.2]) * shade, 4)
    E.dust(emis, cam, t, col=(1.0, 0.85, 0.65), amt=0.5)
    emis += god_rays(W * 0.2, -200, t, AMBER, amt=0.25, falloff=1300, seed=33, sharp=4)
    img = base + bloom(emis, 1.0)
    img *= 1 - 0.5 * env(t, 32.82, 34.0, 0.1, 0.3)  # darken around stamp
    glow = np.zeros_like(img)
    label(img, LBL('IBM  ·  BACK-OFFICE ROLES', 30, (1.0, 0.88, 0.75), 12, 700), t, 31.0, 33.9, 540, 260)
    if t >= 32.78:
        k = clamp((t - 32.78) / 0.14)
        sc = 2.2 - 1.2 * eout(k)
        draw_text3d(img, glow, T3('HIRING', 170, depth=14, red=True), 540, 900, k, sc, 0, 0, -0.18, 0, (1.0, 0.2, 0.1), 0.7)
        draw_text3d(img, glow, T3('PAUSED', 170, depth=14, red=True), 540, 1090, k, sc, 0, 0, -0.18, 0, (1.0, 0.2, 0.1), 0.7)
    return img + bloom(glow * 0.6, 1.0)

# ---------------------------------------------------------------- humans return (warm)
def scene_humans(t):
    lt = t - 49.9
    cam = Cam((0.4 * math.sin(lt * 0.4), 0.3, 1.5 + 0.5 * lt), 0, 0, f=1300, cy=980)
    base, emis = E.env_warm(t, cam, 1.0)
    E.figures(emis, cam, t, 1 - sstep(49.95, 52.0, t), warm=1.0, amt=1.0, scale=2.0)
    img = base + bloom(emis, 1.0)
    glow = np.zeros_like(img)
    label(img, LBL('KLARNA', 46, (1.0, 0.92, 0.82), 24, 800), t, 50.1, 52.6, 540, 1500)
    label(img, LBL('IS HIRING HUMANS AGAIN', 32, (1.0, 0.75, 0.45), 12, 700), t, 50.4, 52.6, 540, 1570)
    return img + bloom(glow, 1.0)

# ---------------------------------------------------------------- repetitive work: conveyor
def scene_conveyor(t):
    lt = t - 60.4
    cam = Cam((4.2 - 0.25 * lt, 2.6, -3.0 + 0.3 * lt), -0.42, -0.2, f=1250, cy=1000)
    base = vgrad((0.012, 0.016, 0.03), (0.004, 0.005, 0.01))
    emis = np.zeros((H, W, 3), np.float32)
    BY = -1.0; SP = 1.7; GAP = 2.2
    # belt surface + rails
    u, v, z = cam.proj([[-1.1, BY, 0.5], [1.1, BY, 0.5], [1.1, BY, 45], [-1.1, BY, 45]])
    poly(base, np.stack([u, v], 1), np.array([0.035, 0.04, 0.05]))
    for x in (-1.15, 1.15):
        u, v, z = cam.proj([[x, BY, 0.5], [x, BY, 45]]); line(emis, (u[0], v[0]), (u[1], v[1]), CYAN * 0.35, 2)
    off = (t * SP) % 0.6
    for zz in np.arange(0.5, 45, 0.6):
        z0 = zz - off
        if z0 < 0.5: continue
        u, v, z = cam.proj([[-1.1, BY, z0], [1.1, BY, z0]])
        line(base, (u[0], v[0]), (u[1], v[1]), np.array([0.08, 0.09, 0.11]) * math.exp(-z0 / 30), 1)
    # scanner gate
    GZ = 7.0
    u, v, z = cam.proj([[-1.6, BY, GZ], [-1.6, BY + 2.6, GZ], [1.6, BY + 2.6, GZ], [1.6, BY, GZ]])
    # boxes (identical, endlessly repeating)
    zs = sorted([((k * GAP - t * SP) % 44) + 0.8 for k in range(20)], reverse=True)
    near_gate = 0.0
    for zc in zs:
        s = 0.55
        P = E.CV * s + np.array([0, BY + s, zc], np.float32)
        uu, vv, zz = cam.proj(P)
        if zz.min() < 0.6: continue
        fog = math.exp(-zc / 28)
        for a, b, c, d in E.CF:
            n = np.cross(P[b] - P[a], P[d] - P[a]); nl = np.linalg.norm(n) + 1e-6
            sh = 0.10 + 0.12 * abs(n[1]) / nl + 0.05 * abs(n[0]) / nl
            poly(base, np.stack([uu[[a, b, c, d]], vv[[a, b, c, d]]], 1), np.array([0.62, 0.48, 0.32]) * sh * 3.6 * fog)
        for a, b in E.CE:
            line(emis, (uu[a], vv[a]), (uu[b], vv[b]), CYAN * 0.25 * fog, 1)
        near_gate = max(near_gate, math.exp(-((zc - GZ) / 0.5) ** 2))
    gc = CYAN * (0.6 + 1.4 * near_gate)
    polyline(emis, u, v, gc, 3)
    add_glow(emis, (u[1] + u[2]) / 2, (v[1] + v[2]) / 2, 200, CYAN * 0.25 * (0.5 + near_gate), 2)
    E.dust(emis, cam, t, amt=0.5)
    emis += god_rays(W * 0.5, -150, t, np.array([0.4, 0.6, 1.0]), amt=0.22, falloff=1300, seed=35, sharp=4)
    img = base + bloom(emis, 1.0)
    glow = np.zeros_like(img)
    reveal(img, glow, T3('REPETITIVE', 140, depth=22), t, 60.55, 63.9, 540, 260, 1.0)
    reveal(img, glow, T3('WORK', 140, depth=22), t, 60.8, 63.9, 540, 420, 1.0)
    n = 4807 + int((t * SP - 2.0) / GAP)
    label(img, text_flat(f'TASK #{n:,}  ·  SAME STEP  ·  AGAIN', 'mont', 28, 700, False, (0.45, 0.85, 1.0), 4), t, 61.0, 63.9, 540, 1720, slide=0)
    return img + bloom(glow * 0.5, 1.0)
